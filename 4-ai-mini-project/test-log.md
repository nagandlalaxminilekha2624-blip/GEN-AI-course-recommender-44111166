# Test log - AI-54 Online Course Recommender

## A. Offline logic tests (fake LLM, no API key) - `python -m pytest -v`
**22 passed, 0 failed.**

| # | Test | Result |
|---|------|--------|
| 1 | Sample catalogue has >=100 rows, no prerequisite problems | PASS |
| 2 | Wrong columns -> clear error | PASS |
| 3 | Empty (0-byte) file -> clear error | PASS |
| 4 | Header-only file -> clear error | PASS |
| 5 | **Circular prerequisite** in data: loop, dependants and orphan excluded with warning | PASS |
| 6 | pandas filter by level + skill | PASS |
| 7 | Candidate list always includes prerequisites | PASS |
| 8 | Valid path accepted (31 h fits in 40 h) | PASS |
| 9 | Course before its prerequisite -> rejected | PASS |
| 10 | Prerequisite missing from path -> rejected | PASS |
| 11 | Invented course id -> rejected | PASS |
| 12 | Total hours above available -> rejected | PASS |
| 13 | Wrong order, then re-prompt fixes it (2 attempts) | PASS |
| 14 | Invalid AI output, then re-prompt fixes it | PASS |
| 15 | **Goal needing more hours than available** -> gives up after 3 attempts, reports the gap | PASS |
| 16 | Goal matching nothing -> `NoCandidatesError` | PASS |
| 17 | API error is surfaced, not swallowed | PASS |
| 18 | Prompt never contains the whole CSV / provider column | PASS |
| 19 | Months converted to weeks in Python (3 months = 13 weeks) | PASS |
| 20 | Missing hours/duration use sidebar defaults; unusable goal -> error | PASS |
| 21 | Weekly schedule arithmetic | PASS |
| 22 | Streamlit app loads and shows catalogue metrics (AppTest) | PASS |

## B. Live tests with the real Groq model (`openai/gpt-oss-120b`)
Command: `python tests/run_live_tests.py --label baseline`

### Live run `baseline` - model `openai/gpt-oss-120b` - extract prompt `prompts/extract_goal_system.txt`

| # | Input | Expected | Got | Result | Details |
|---|---|---|---|---|---|
| 1 | Data analyst, beginner, 3 months, 10 h/week | valid | valid | PASS | 123h of 130h, 1 attempt(s) |
| 2 | Python basics in 4 weeks | valid | valid | PASS | 15h of 24h, 1 attempt(s) |
| 3 | ML engineer, intermediate | valid | valid | PASS | 297h of 312h, 1 attempt(s) |
| 4 | MERN full stack | valid | valid | PASS | 94h of 176h, 1 attempt(s) |
| 5 | Cybersecurity analyst | valid | valid | PASS | 65h of 80h, 1 attempt(s) |
| 6 | Generative AI apps | valid | valid | PASS | 51h of 54h, 1 attempt(s) |
| 7 | UI/UX designer | valid | valid | PASS | 50h of 65h, 1 attempt(s) |
| 8 | EDGE: needs more hours than available | not_fit | not_fit | PASS | 8h of 2h, 3 attempt(s) |
| 9 | Weekly hours missing (uses default) | valid | valid | PASS | 70h of 72h, 1 attempt(s) |
| 10 | Gibberish goal | handled | handled | PASS | I couldn't find a learning goal in that text. Describe a skill or role  |
| 11 | Goal not in catalogue | handled | valid | FAIL | 84h of 130h, 1 attempt(s) |
| 12 | EDGE: circular prerequisite in data | valid | valid | PASS | 36h of 130h, 2 attempt(s) |

**11/12 passed; total AI attempts used: 14** (fewer attempts = fewer re-prompts).

**Result: 11/12 passed.** Test 11 failed: for "Become a deep sea marine biologist" the app returned an unrelated 84 h data path (Excel, Python, Pandas...) instead of "no matching courses". Cause (supported by section C): the extraction step added generic data skills that match unrelated catalogue courses. The AI's reasons even invented a link to marine research. The "verified" check only covers prerequisites and hours, not relevance.

## C. ONE prompt change + re-test
Change under test: ONE change to the goal-extraction prompt. `prompts/extract_goal_system_v2.txt` = baseline `extract_goal_system.txt` + one rule: "target_skills must come from the learner's OWN field. Do not add generic skills unless the goal is about data or programming. If you are unsure, return an empty array."

Run: `$env:EXTRACT_PROMPT="extract_goal_system_v2.txt"; python tests/run_live_tests.py --label v2`

### Live run `v2` - model `openai/gpt-oss-120b` - extract prompt `prompts/extract_goal_system_v2.txt`

| # | Input | Expected | Got | Result | Details |
|---|---|---|---|---|---|
| 1 | Data analyst, beginner, 3 months, 10 h/week | valid | handled | FAIL | I couldn't find a learning goal in that text. Describe a skill or role  |
| 2 | Python basics in 4 weeks | valid | handled | FAIL | I couldn't find a learning goal in that text. Describe a skill or role  |
| 3 | ML engineer, intermediate | valid | valid | PASS | 308h of 312h, 1 attempt(s) |
| 4 | MERN full stack | valid | valid | PASS | 82h of 176h, 1 attempt(s) |
| 5 | Cybersecurity analyst | valid | handled | FAIL | I couldn't find a learning goal in that text. Describe a skill or role  |
| 6 | Generative AI apps | valid | valid | PASS | 51h of 54h, 1 attempt(s) |
| 7 | UI/UX designer | valid | handled | FAIL | I couldn't find a learning goal in that text. Describe a skill or role  |
| 8 | EDGE: needs more hours than available | not_fit | handled | FAIL | I couldn't find a learning goal in that text. Describe a skill or role  |
| 9 | Weekly hours missing (uses default) | valid | handled | FAIL | I couldn't find a learning goal in that text. Describe a skill or role  |
| 10 | Gibberish goal | handled | handled | PASS | I couldn't find a learning goal in that text. Describe a skill or role  |
| 11 | Goal not in catalogue | handled | handled | PASS | I couldn't find a learning goal in that text. Describe a skill or role  |
| 12 | EDGE: circular prerequisite in data | valid | handled | FAIL | I couldn't find a learning goal in that text. Describe a skill or role  |

**5/12 passed; total AI attempts used: 3** (fewer attempts = fewer re-prompts).

**Result:** v2 passed 5/12; baseline passed 11/12. **The change made things worse.**
It fixed test 11 (goal not in catalogue), but the model became too cautious and returned an empty skill list for many valid goals, so the app wrongly replied "I couldn't find a learning goal" (tests 1, 2, 5, 7, 8, 9 and 12 failed).

**Conclusion:** the change did NOT help overall; the baseline prompt stays in the app. Caveat: one run per version at temperature 0.2, so small differences may be noise, but 11 vs 5 is a large gap. A future idea: a milder rule without the "if unsure, return empty" sentence.

## D. Notes
- After these live runs I changed one UI message only: when the model returns no usable path, the app now says "Not enough time: even the shortest relevant course (with its prerequisites) needs 12 h but you only have 2 h" (computed with pandas) instead of "Invalid AI output". The 22 offline tests were re-run after the change and pass. The live tests were not re-run because the Groq free-tier rate limit was reached.
## E. Deployed app checks (Streamlit Cloud, 16 Dec 2026, model openai/gpt-oss-120b)
Manual checks on the live app after the final UI change. All 10 cases behaved correctly on the hard rules (prerequisite order, hours fit).

| # | Input | Result | Details |
|---|-------|--------|---------|
| 1 | Data analyst, 3 months, 10 h/week | PASS | 123 h fits in 130 h |
| 2 | circular_prereq.csv | PASS | X001, X002, X003 excluded with warning |
| 3 | ML engineer, 1 month, 5 h/week | PASS | 15 h fits in 20 h (no "needs more time" warning shown) |
| 4 | wrong_columns.csv | PASS | Missing columns listed |
| 5 | empty.csv | PASS | "Right columns but no data rows" |
| 6 | "asdfgh qwerty" | PASS | "I couldn't find a learning goal" |
| 7 | Web developer, 2 months, 8 h/week | PASS | 72 h fits in 72 h |
| 8 | Knows Python, deep learning, 2 months, 10 h/week | PASS | 85 h fits in 90 h; Python Basics still included because Pandas requires it |
| 9 | Cybersecurity, 6 months, 12 h/week | PASS | 60 h fits in 312 h |
| 10 | Catalogue with unrelated courses only | PASS | "No course matches your goal" |

Known limitations: a learner cannot skip a prerequisite they already know; the timeline chart sorts bars alphabetically (the table below it is in the correct order).