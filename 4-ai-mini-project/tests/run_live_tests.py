"""Live test runner: sends 11 real inputs through the Groq pipeline and records PASS/FAIL.

    python tests/run_live_tests.py --label baseline
    $env:EXTRACT_PROMPT="extract_goal_system_v2.txt"; python tests/run_live_tests.py --label v2

Needs GROQ_API_KEY in .env. Writes tests/live_results_<label>.md - paste it into test-log.md.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv  # noqa: E402

import recommender as rec  # noqa: E402
from llm import MODEL_NAME, make_chat_fn  # noqa: E402

load_dotenv(ROOT / ".env")
SAMPLE, CIRC = ROOT / "data" / "course_catalogue.csv", ROOT / "data" / "test_circular_prereq.csv"

# expect: "valid" = path must pass all checks | "not_fit" = must NOT produce a path (honest failure)
#         | "handled" = must end in a clear message (profile/no-candidate error), never a crash
CASES = [
 ("Data analyst, beginner, 3 months, 10 h/week", "I'm a beginner and want to become a data analyst in 3 months, 10 hours a week.", SAMPLE, "valid"),
 ("Python basics in 4 weeks", "Learn Python programming basics in 4 weeks, 6 hours per week, complete beginner.", SAMPLE, "valid"),
 ("ML engineer, intermediate", "I know some SQL and Python (intermediate). Become a machine learning engineer in 6 months, 12 hours a week.", SAMPLE, "valid"),
 ("MERN full stack", "Build full stack MERN web apps. Beginner, 5 months, 8 hours a week.", SAMPLE, "valid"),
 ("Cybersecurity analyst", "Become a cybersecurity analyst in 10 weeks with 8 hours per week.", SAMPLE, "valid"),
 ("Generative AI apps", "Learn generative AI and build LLM apps in 2 months, 6 hours a week. I know Python basics.", SAMPLE, "valid"),
 ("UI/UX designer", "Become a UI/UX designer in 3 months at 5 hours a week.", SAMPLE, "valid"),
 ("EDGE: needs more hours than available", "Become a Java full stack developer in 1 week, 2 hours per week.", SAMPLE, "not_fit"),
 ("Weekly hours missing (uses default)", "I want to learn digital marketing in 2 months.", SAMPLE, "valid"),
 ("Gibberish goal", "asdf qwerty zzz", SAMPLE, "handled"),
 ("Goal not in catalogue", "Become a deep sea marine biologist in 3 months, 10 hours a week.", SAMPLE, "handled"),
 ("EDGE: circular prerequisite in data", "I want to learn data analysis with SQL in 3 months, 10 hours a week, beginner.", CIRC, "valid"),
]


def run_case(chat_fn, system_prompt, text, csv_path):
    df, _ = rec.clean_catalogue(rec.read_catalogue(csv_path))
    try:
        profile, _ = rec.parse_profile(chat_fn(rec.load_prompt(__import__("os").getenv("EXTRACT_PROMPT", "extract_goal_system.txt")), text), 8, 12)
        res = rec.build_learning_path(df, profile, chat_fn, system_prompt,
                                      rec.load_prompt("build_path_user.txt"),
                                      rec.load_prompt("retry_feedback.txt"))
    except (rec.ProfileError, rec.NoCandidatesError) as exc:
        return "handled", str(exc)[:70], 0
    except rec.InvalidAIOutput as exc:
        return "handled", f"invalid AI output: {exc}", 0
    detail = f"{res.fit['total_hours']:g}h of {res.fit['available_hours']:g}h, {res.attempts} attempt(s)"
    if res.ok and set(res.path["course_id"]) & {"C901", "C902", "C903", "C904", "C950"}:
        return "BAD", "circular course in path", res.attempts
    return ("valid" if res.ok else "not_fit"), detail, res.attempts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="baseline")
    ap.add_argument("--system-file", default="prompts/build_path_system.txt")
    args = ap.parse_args()
    import os
    key = os.getenv("GROQ_API_KEY")
    if not key:
        sys.exit("GROQ_API_KEY missing - put it in .env")
    chat_fn = make_chat_fn(key)
    system_prompt = (ROOT / args.system_file).read_text(encoding="utf-8").strip()

    lines = [f"### Live run `{args.label}` - model `{MODEL_NAME}` - system prompt `{args.system_file}`", "",
             "| # | Input | Expected | Got | Result | Details |", "|---|---|---|---|---|---|"]
    passed = total_attempts = 0
    for i, (name, text, csv_path, expect) in enumerate(CASES, 1):
        got, detail, attempts = run_case(chat_fn, system_prompt, text, csv_path)
        ok = got == expect
        passed += ok
        total_attempts += attempts
        lines.append(f"| {i} | {name} | {expect} | {got} | {'PASS' if ok else 'FAIL'} | {detail} |")
        print(lines[-1])
    lines += ["", f"**{passed}/{len(CASES)} passed; total AI attempts used: {total_attempts}** "
              "(fewer attempts = fewer re-prompts)."]
    out = ROOT / "tests" / f"live_results_{args.label}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
