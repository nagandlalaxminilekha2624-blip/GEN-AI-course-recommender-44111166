"""Core logic for the Online Course Recommender (AI-54).

No Streamlit / Groq imports here, so everything can be unit-tested offline.
All counts, totals and filters are computed with pandas - never by the LLM.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "course_id", "title", "provider", "level", "hours", "skills_taught", "prerequisite_id",
]
TEXT_COLUMNS = [c for c in REQUIRED_COLUMNS if c != "hours"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]
LEVEL_RANK = {lvl: i for i, lvl in enumerate(LEVELS)}
WEEKS_PER_MONTH = 4.345
PROMPT_DIR = Path(__file__).parent / "prompts"
# Only these columns are ever sent to the LLM (never the whole CSV).
PROMPT_COLUMNS = ["course_id", "title", "level", "hours", "skills_taught", "prerequisite_id"]

ChatFn = Callable[[str, str], dict]  # (system_prompt, user_prompt) -> parsed JSON dict


class CatalogueError(Exception):
    """The uploaded CSV is empty, unreadable or has the wrong columns."""


class ProfileError(Exception):
    """The goal could not be turned into a usable learner profile."""


class NoCandidatesError(Exception):
    """No catalogue course matches the learner's goal."""


class LLMError(Exception):
    """The Groq API call failed (key, network, rate limit...)."""


class InvalidAIOutput(ValueError):
    """The model answered, but not with the JSON structure we asked for."""


# --------------------------------------------------------------------------- prompts
def load_prompt(name: str, prompt_dir: Path | str = PROMPT_DIR) -> str:
    return (Path(prompt_dir) / name).read_text(encoding="utf-8").strip()


def render(template: str, **values) -> str:
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", str(value))
    return template


# --------------------------------------------------------------------------- CSV handling
def read_catalogue(source) -> pd.DataFrame:
    """Read a CSV (path or file-like) with every cell as text; blank cells become ''."""
    try:
        return pd.read_csv(source, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise CatalogueError("The file is empty. Please upload a non-empty course_catalogue.csv.")
    except (pd.errors.ParserError, UnicodeDecodeError, ValueError) as exc:
        raise CatalogueError(f"This file could not be read as a CSV ({exc}).")


def _drop(df: pd.DataFrame, mask: pd.Series, message: str, notes: list[str]) -> pd.DataFrame:
    if mask.any():
        ids = df.loc[mask, "course_id"].replace("", "(blank id)").tolist()
        shown = ", ".join(ids[:8]) + (" ..." if len(ids) > 8 else "")
        notes.append(f"{message} - excluded {len(ids)} row(s): {shown}")
    return df[~mask]


def find_prereq_problems(df: pd.DataFrame) -> dict[str, str]:
    """Return {course_id: 'circular' | 'missing'} for courses whose prerequisite chain is broken."""
    prereq = dict(zip(df["course_id"], df["prerequisite_id"]))
    status: dict[str, str] = {}
    for start in prereq:
        walked, seen, cur = [], set(), start
        while True:
            if cur in status:
                result = status[cur]
                break
            if cur in seen:
                result = "circular"
                break
            seen.add(cur)
            walked.append(cur)
            nxt = prereq[cur]
            if nxt == "":
                result = "ok"
                break
            if nxt not in prereq:
                result = "missing"
                break
            cur = nxt
        for node in walked:
            status[node] = result
    return {cid: s for cid, s in status.items() if s != "ok"}


def clean_catalogue(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Validate columns and rows. Returns (clean_df, warnings). Raises CatalogueError."""
    df = raw.copy()
    df.columns = [str(c).strip() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise CatalogueError(
            f"Wrong file: missing required column(s): {', '.join(missing)}. "
            f"Expected: {', '.join(REQUIRED_COLUMNS)}."
        )
    if df.empty:
        raise CatalogueError("The file has the right columns but no data rows.")

    df = df[REQUIRED_COLUMNS].copy()
    for col in TEXT_COLUMNS:
        df[col] = df[col].astype(str).str.strip()
    df["level"] = df["level"].str.title()
    df["hours"] = pd.to_numeric(df["hours"], errors="coerce")

    notes: list[str] = []
    df = _drop(df, df["course_id"] == "", "Blank course_id", notes)
    df = _drop(df, df["course_id"].duplicated(keep="first"), "Duplicate course_id", notes)
    df = _drop(df, ~df["level"].isin(LEVELS), "Level must be Beginner/Intermediate/Advanced", notes)
    df = _drop(df, df["hours"].isna() | (df["hours"] <= 0), "Hours must be a positive number", notes)

    problems = find_prereq_problems(df)
    circular = [c for c, s in problems.items() if s == "circular"]
    missing_pre = [c for c, s in problems.items() if s == "missing"]
    if circular:
        notes.append(
            f"Circular prerequisite detected - excluded {len(circular)} course(s) "
            f"(in or depending on the loop): {', '.join(circular[:10])}"
        )
    if missing_pre:
        notes.append(
            f"Prerequisite points to a course that does not exist - excluded "
            f"{len(missing_pre)} course(s): {', '.join(missing_pre[:10])}"
        )
    df = df[~df["course_id"].isin(problems)]
    if df.empty:
        raise CatalogueError("No usable courses remain after validation.")
    return df.reset_index(drop=True), notes


# --------------------------------------------------------------------------- pandas filters
def filter_courses(df: pd.DataFrame, levels: list[str] | None = None,
                   skills: list[str] | None = None) -> pd.DataFrame:
    """Filter by level and by skill keyword(s) (matches skills_taught or title)."""
    out = df
    if levels:
        out = out[out["level"].isin(levels)]
    terms = [s.strip().lower() for s in (skills or []) if s.strip()]
    if terms:
        hay = (out["skills_taught"] + " " + out["title"]).str.lower()
        out = out[hay.apply(lambda h: any(t in h for t in terms))]
    return out


def _score(skills_taught: str, title: str, terms: list[str]) -> int:
    skills = [s.strip().lower() for s in skills_taught.split(";") if s.strip()]
    title = title.lower()
    score = 0
    for t in terms:
        if any(t == s or t in s or (len(s) >= 4 and s in t) for s in skills):
            score += 2
        elif t in title:
            score += 1
    return score


def prereq_chain(course_id: str, prereq_map: dict[str, str]) -> list[str]:
    """Ancestors of a course, root first (cleaned data has no loops; guard anyway)."""
    chain, cur, seen = [], prereq_map.get(course_id, ""), set()
    while cur and cur not in seen:
        chain.append(cur)
        seen.add(cur)
        cur = prereq_map.get(cur, "")
    return chain[::-1]


def candidate_courses(df: pd.DataFrame, target_skills: list[str], current_level: str,
                      max_core: int = 25) -> pd.DataFrame:
    """Courses relevant to the goal (+ all their prerequisites) - the only rows sent to the LLM."""
    terms = [t.strip().lower() for t in target_skills if str(t).strip()]
    if not terms:
        return df.iloc[0:0]
    scores = df.apply(lambda r: _score(r["skills_taught"], r["title"], terms), axis=1)
    rank = df["level"].map(LEVEL_RANK)
    allowed = rank >= LEVEL_RANK.get(current_level, 0)
    core = df[(scores > 0) & allowed].assign(_score=scores, _rank=rank)
    core = core.sort_values(["_score", "_rank"], ascending=[False, True]).head(max_core)
    if core.empty:
        return df.iloc[0:0]
    prereq_map = dict(zip(df["course_id"], df["prerequisite_id"]))
    ids = set(core["course_id"])
    for cid in list(ids):
        ids.update(prereq_chain(cid, prereq_map))
    out = df[df["course_id"].isin(ids)].assign(_rank=lambda d: d["level"].map(LEVEL_RANK))
    return out.sort_values(["_rank", "course_id"]).drop(columns="_rank").reset_index(drop=True)


# --------------------------------------------------------------------------- learner profile
def _positive_number(value) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if num > 0 else None


def parse_profile(raw: dict, default_weekly: float | None = None,
                  default_weeks: float | None = None) -> tuple[dict, list[str]]:
    """Validate the LLM's JSON and convert units in Python. Raises ProfileError."""
    if not isinstance(raw, dict):
        raise ProfileError("The AI did not return a JSON object.")
    notes: list[str] = []
    goal = str(raw.get("goal") or "").strip()
    skills_raw = raw.get("target_skills")
    skills = ([str(s).strip().lower() for s in skills_raw if str(s).strip()]
              if isinstance(skills_raw, list) else [])
    if not goal or not skills:
        raise ProfileError(
            "I couldn't find a learning goal in that text. Describe a skill or role, "
            "e.g. 'become a data analyst in 3 months, 10 hours a week'."
        )
    level = str(raw.get("current_level") or "").strip().title()
    if level not in LEVELS:
        level = "Beginner"
        notes.append("Current level not clear - assuming Beginner.")

    weekly = _positive_number(raw.get("weekly_hours"))
    if weekly is None:
        if default_weekly is None:
            raise ProfileError("Please mention how many hours per week you can study.")
        weekly = float(default_weekly)
        notes.append(f"Weekly hours not stated - using the sidebar default ({weekly:g} h/week).")

    duration = raw.get("duration") if isinstance(raw.get("duration"), dict) else {}
    value = _positive_number(duration.get("value"))
    unit = str(duration.get("unit") or "").lower()
    weeks = None
    if value is not None:
        if unit.startswith("week"):
            weeks = value
        elif unit.startswith("month"):
            weeks = value * WEEKS_PER_MONTH
        elif unit.startswith("year"):
            weeks = value * 52
        elif unit.startswith("day"):
            weeks = value / 7
    if weeks is None:
        if default_weeks is None:
            raise ProfileError("Please mention how long you have (e.g. '3 months').")
        weeks = float(default_weeks)
        notes.append(f"Time frame not stated - using the sidebar default ({weeks:g} weeks).")

    profile = {
        "goal": goal,
        "current_level": level,
        "weekly_hours": weekly,
        "duration_weeks": max(1, int(round(weeks))),
        "target_skills": skills,
    }
    return profile, notes


# --------------------------------------------------------------------------- path validation
def parse_path_response(data) -> list[tuple[str, str]]:
    items = data.get("path") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        raise InvalidAIOutput("expected a JSON object with a non-empty 'path' list")
    out = []
    for item in items:
        if not isinstance(item, dict) or "course_id" not in item:
            raise InvalidAIOutput("every path item needs a 'course_id'")
        out.append((str(item["course_id"]).strip(), str(item.get("reason") or "").strip()))
    return out


def validate_path(items: list[tuple[str, str]], df: pd.DataFrame,
                  candidate_ids: set[str], available_hours: float) -> list[str]:
    """Python-side checks of the critical rule: prerequisite order + time fit (+ no invented courses)."""
    ids = [cid for cid, _ in items]
    if not ids:
        return ["The path is empty."]
    errors: list[str] = []
    known = set(df["course_id"])
    for cid in dict.fromkeys(ids):
        if cid not in known:
            errors.append(f"{cid} does not exist in the catalogue (invented course).")
        elif cid not in candidate_ids:
            errors.append(f"{cid} is not in the candidate list you were given.")
    dups = [c for c in dict.fromkeys(ids) if ids.count(c) > 1]
    if dups:
        errors.append(f"Duplicate course(s) in the path: {', '.join(dups)}.")

    prereq = dict(zip(df["course_id"], df["prerequisite_id"]))
    pos = {}
    for i, cid in enumerate(ids):
        pos.setdefault(cid, i)
    for cid in dict.fromkeys(ids):
        pre = prereq.get(cid, "")
        if not pre:
            continue
        if pre not in pos:
            errors.append(f"{cid} needs prerequisite {pre}, which is missing from the path.")
        elif pos[pre] > pos[cid]:
            errors.append(f"{cid} appears before its prerequisite {pre}.")
    for cid, reason in items:
        if not reason:
            errors.append(f"No explanation given for {cid}.")

    total = float(df.loc[df["course_id"].isin(set(ids)), "hours"].sum())
    if total > available_hours + 1e-9:
        errors.append(
            f"Total hours {total:g} exceed the learner's available {available_hours:g} hours "
            f"(over by {total - available_hours:g})."
        )
    return errors


def build_schedule(path: pd.DataFrame, weekly_hours: float) -> pd.DataFrame:
    """Week-by-week timeline, computed with pandas/numpy."""
    s = path[["course_id", "title", "level", "hours"]].copy().reset_index(drop=True)
    s.insert(0, "order", range(1, len(s) + 1))
    s["cumulative_hours"] = s["hours"].cumsum()
    before = s["cumulative_hours"] - s["hours"]
    start = np.floor(before / weekly_hours + 1e-9).astype(int) + 1
    end = np.maximum(start, np.ceil(s["cumulative_hours"] / weekly_hours - 1e-9).astype(int))
    s["start_week"], s["end_week"] = start, end
    s["when"] = [f"Week {a}" if a == b else f"Weeks {a}-{b}" for a, b in zip(start, end)]
    return s


def time_fit(total_hours: float, available_hours: float, weekly_hours: float,
             duration_weeks: int) -> dict:
    return {
        "total_hours": total_hours,
        "available_hours": available_hours,
        "fits": total_hours <= available_hours + 1e-9,
        "weeks_needed": int(np.ceil(total_hours / weekly_hours - 1e-9)) if total_hours else 0,
        "weekly_hours_needed": float(np.ceil(total_hours / duration_weeks * 10) / 10) if total_hours else 0.0,
    }


# --------------------------------------------------------------------------- path builder
@dataclass
class PathResult:
    ok: bool
    path: pd.DataFrame
    schedule: pd.DataFrame
    errors: list[str]
    attempts: int
    fit: dict
    candidates: pd.DataFrame = field(default_factory=pd.DataFrame)


def _assemble(items, df, weekly_hours, duration_weeks, available, errors, attempts, candidates, ok):
    reasons = {}
    for cid, reason in items:
        reasons.setdefault(cid, reason)
    ids = [c for c in reasons if c in set(df["course_id"])]
    if ids:
        path = df.set_index("course_id").loc[ids].reset_index()
        path["reason"] = [reasons[c] for c in ids]
        schedule = build_schedule(path, weekly_hours)
        total = float(path["hours"].sum())
    else:
        path = pd.DataFrame(columns=list(df.columns) + ["reason"])
        schedule = pd.DataFrame()
        total = 0.0
    fit = time_fit(total, available, weekly_hours, duration_weeks)
    return PathResult(ok, path, schedule, errors, attempts, fit, candidates)


def build_learning_path(df: pd.DataFrame, profile: dict, chat_fn: ChatFn,
                        system_prompt: str, user_template: str, retry_template: str,
                        max_attempts: int = 3) -> PathResult:
    """Ask the LLM for a path, validate in Python, re-prompt with the errors if a check fails."""
    candidates = candidate_courses(df, profile["target_skills"], profile["current_level"])
    if candidates.empty:
        raise NoCandidatesError("No course in this catalogue matches the skills for your goal.")
    candidate_ids = set(candidates["course_id"])
    weekly, weeks = profile["weekly_hours"], profile["duration_weeks"]
    available = weekly * weeks

    payload = json.dumps(candidates[PROMPT_COLUMNS].to_dict("records"), ensure_ascii=False)
    base_prompt = render(
        user_template, goal=profile["goal"], current_level=profile["current_level"],
        weekly_hours=f"{weekly:g}", duration_weeks=weeks, available_hours=f"{available:g}",
        candidates=payload,
    )
    prompt, items, errors = base_prompt, [], []
    for attempt in range(1, max_attempts + 1):
        try:
            items = parse_path_response(chat_fn(system_prompt, prompt))
            errors = validate_path(items, df, candidate_ids, available)
        except InvalidAIOutput as exc:
            items, errors = [], [f"Invalid AI output: {exc}."]
        if not errors:
            return _assemble(items, df, weekly, weeks, available, [], attempt, candidates, True)
        prompt = base_prompt + "\n\n" + render(
            retry_template,
            errors="\n".join(f"- {e}" for e in errors),
            previous=json.dumps([c for c, _ in items]),
        )
    return _assemble(items, df, weekly, weeks, available, errors, max_attempts, candidates, False)
