"""Offline tests: all logic is exercised with a FAKE LLM (no network, no API key)."""
import io
from pathlib import Path

import pandas as pd
import pytest

import recommender as rec

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "course_catalogue.csv"
CIRC = ROOT / "data" / "test_circular_prereq.csv"
SYS = rec.load_prompt("build_path_system.txt")
USR = rec.load_prompt("build_path_user.txt")
RETRY = rec.load_prompt("retry_feedback.txt")
PROFILE = dict(goal="become a data analyst", current_level="Beginner",
               weekly_hours=10.0, duration_weeks=4, target_skills=["python", "pandas"])


class FakeChat:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def __call__(self, system, user):
        self.calls.append(user)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.fixture(scope="module")
def cat():
    df, notes = rec.clean_catalogue(rec.read_catalogue(SAMPLE))
    assert notes == []
    return df


def cid(df, title):
    return df.loc[df["title"] == title, "course_id"].iloc[0]


def path_reply(*ids):
    return {"path": [{"course_id": i, "reason": f"Because {i} supports the goal."} for i in ids]}


def run(df, replies, profile=PROFILE, attempts=3):
    chat = FakeChat(replies)
    return rec.build_learning_path(df, profile, chat, SYS, USR, RETRY, max_attempts=attempts), chat


# ---- CSV handling -------------------------------------------------------------
def test_sample_catalogue_valid(cat):
    assert len(cat) >= 100 and rec.find_prereq_problems(cat) == {}


def test_wrong_columns_rejected():
    raw = rec.read_catalogue(io.StringIO("a,b\n1,2\n"))
    with pytest.raises(rec.CatalogueError, match="missing required column"):
        rec.clean_catalogue(raw)


def test_empty_file_rejected():
    with pytest.raises(rec.CatalogueError, match="empty"):
        rec.read_catalogue(io.BytesIO(b""))


def test_header_only_rejected():
    raw = rec.read_catalogue(io.StringIO(",".join(rec.REQUIRED_COLUMNS) + "\n"))
    with pytest.raises(rec.CatalogueError, match="no data rows"):
        rec.clean_catalogue(raw)


def test_circular_and_missing_prerequisites_excluded():
    df, notes = rec.clean_catalogue(rec.read_catalogue(CIRC))
    assert set(df["course_id"]) == {"C101", "C102", "C103"}
    text = " ".join(notes)
    assert "Circular" in text and "C901" in text and "C904" in text and "C950" in text


# ---- pandas filters -----------------------------------------------------------
def test_filter_by_level_and_skill(cat):
    out = rec.filter_courses(cat, ["Beginner"], ["sql"])
    assert len(out) > 0 and set(out["level"]) == {"Beginner"}
    assert out["skills_taught"].str.contains("sql").all()


def test_candidates_include_prerequisites(cat):
    cand = rec.candidate_courses(cat, ["pandas"], "Beginner")
    assert cid(cat, "Python Programming Basics") in set(cand["course_id"])


# ---- path validation (critical AI rule) --------------------------------------------
def test_valid_path_passes(cat):
    res, chat = run(cat, [path_reply(cid(cat, "Python Programming Basics"), cid(cat, "Data Analysis with Pandas"))])
    assert res.ok and res.attempts == 1 and res.fit["total_hours"] == 31 and res.fit["fits"]


def test_prerequisite_order_enforced(cat):
    py, pd_ = cid(cat, "Python Programming Basics"), cid(cat, "Data Analysis with Pandas")
    cand = set(rec.candidate_courses(cat, ["python", "pandas"], "Beginner")["course_id"])
    errs = rec.validate_path([(pd_, "x"), (py, "x")], cat, cand, 100)
    assert any("before its prerequisite" in e for e in errs)


def test_missing_prerequisite_rejected(cat):
    pd_ = cid(cat, "Data Analysis with Pandas")
    cand = set(cat["course_id"])
    errs = rec.validate_path([(pd_, "x")], cat, cand, 100)
    assert any("missing from the path" in e for e in errs)


def test_invented_course_rejected(cat):
    errs = rec.validate_path([("C999", "x")], cat, set(cat["course_id"]), 100)
    assert any("invented" in e for e in errs)


def test_hours_over_limit_rejected(cat):
    py, pd_ = cid(cat, "Python Programming Basics"), cid(cat, "Data Analysis with Pandas")
    errs = rec.validate_path([(py, "x"), (pd_, "x")], cat, {py, pd_}, 20)
    assert any("exceed" in e for e in errs)


# ---- re-prompt loop -----------------------------------------------------------
def test_reprompt_fixes_wrong_order(cat):
    py, pd_ = cid(cat, "Python Programming Basics"), cid(cat, "Data Analysis with Pandas")
    res, chat = run(cat, [path_reply(pd_, py), path_reply(py, pd_)])
    assert res.ok and res.attempts == 2 and "rejected by automatic checks" in chat.calls[1]


def test_reprompt_fixes_invalid_ai_output(cat):
    py = cid(cat, "Python Programming Basics")
    res, _ = run(cat, [{"oops": 1}, path_reply(py)])
    assert res.ok and res.attempts == 2


def test_gives_up_after_max_attempts_when_goal_needs_more_hours(cat):
    big = [cid(cat, t) for t in ("Python Programming Basics", "Data Analysis with Pandas",
                                 "Machine Learning Fundamentals")]
    prof = dict(PROFILE, weekly_hours=2.0, duration_weeks=1, target_skills=["machine learning"])
    res, chat = run(cat, [path_reply(*big)], profile=prof)
    assert not res.ok and res.attempts == 3 and len(chat.calls) == 3
    assert not res.fit["fits"] and res.fit["weekly_hours_needed"] > 2


def test_no_candidates(cat):
    with pytest.raises(rec.NoCandidatesError):
        rec.build_learning_path(cat, dict(PROFILE, target_skills=["marine biology"]),
                                FakeChat([{}]), SYS, USR, RETRY)


def test_llm_error_propagates(cat):
    with pytest.raises(rec.LLMError):
        run(cat, [rec.LLMError("rate limit")])


def test_prompt_never_contains_whole_csv(cat):
    _, chat = run(cat, [path_reply(cid(cat, "Python Programming Basics"))])
    assert "provider" not in chat.calls[0] and "SampleLearn" not in chat.calls[0]
    assert chat.calls[0].count('"course_id"') < len(cat)


# ---- profile + schedule -------------------------------------------------------
def test_profile_months_converted_in_python():
    p, _ = rec.parse_profile({"goal": "g", "current_level": "beginner", "weekly_hours": 10,
                              "duration": {"value": 3, "unit": "months"}, "target_skills": ["SQL"]})
    assert p["duration_weeks"] == 13 and p["target_skills"] == ["sql"] and p["current_level"] == "Beginner"


def test_profile_defaults_and_errors():
    p, notes = rec.parse_profile({"goal": "g", "weekly_hours": None, "duration": {"value": None, "unit": None},
                                  "target_skills": ["sql"]}, 8, 12)
    assert p["weekly_hours"] == 8 and p["duration_weeks"] == 12 and len(notes) >= 2
    with pytest.raises(rec.ProfileError):
        rec.parse_profile({"goal": "", "target_skills": []})
    with pytest.raises(rec.ProfileError):
        rec.parse_profile({"goal": "g", "target_skills": ["sql"]})  # no defaults and nothing stated


def test_schedule_weeks():
    path = pd.DataFrame({"course_id": ["A", "B", "C"], "title": ["a", "b", "c"],
                         "level": ["Beginner"] * 3, "hours": [10.0, 15.0, 5.0]})
    s = rec.build_schedule(path, 10)
    assert s["start_week"].tolist() == [1, 2, 3] and s["end_week"].tolist() == [1, 3, 3]


# ---- UI smoke test ------------------------------------------------------------
def test_app_loads_without_error():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception
    at.checkbox[0].check().run()
    assert not at.exception and any("Courses" in m.label for m in at.metric)
