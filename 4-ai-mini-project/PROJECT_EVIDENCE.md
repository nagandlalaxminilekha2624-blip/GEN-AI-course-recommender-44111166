# AI-54 Online Course Recommender - project evidence

## 1. Problem (one line)
Learners don't know which courses to take, in what order, or whether the path fits their available time.

## 2. Solution - what the AI does, step by step
1. **Upload + validate (pandas)** - 7 required columns; wrong/empty files show a clear error; circular or missing prerequisites are excluded with a warning.
2. **AI call 1 - extract (JSON)**: goal, level, weekly hours, duration, target skills. Prompt: `prompts/extract_goal_system.txt`. Python converts months to weeks.
3. **pandas filter**: candidate courses matching the skills and level, plus their prerequisites. Only 6 columns of those rows go to the model.
4. **AI call 2 - plan (JSON)**: ordered `course_id` list with a reason each. Prompts: `build_path_system.txt`, `build_path_user.txt`.
5. **Python validation + re-prompt**: course exists, prerequisite earlier, no duplicates, every course explained, total hours <= weekly hours x weeks. On failure the exact errors go back to the model (`retry_feedback.txt`), up to 3 attempts.
6. **Output**: reasons, timeline chart, weekly schedule, hours check.
Model: Groq `openai/gpt-oss-120b`. Stack: Streamlit, pandas, Groq API.

## 3. Working demo (real input -> useful output)
- **Input:** "I'm a beginner and want to become a data analyst in 3 months, 10 hours a week."
- **Output (real run):** 8 courses, **123 h within 130 h available** (10 h/week x 13 weeks), valid on attempt 1:
  Statistics Fundamentals (15 h) -> SQL for Beginners (12) -> Python Programming Basics (15) -> Python Functions and Modules (10) -> Data Analysis with Pandas (16) -> Data Visualization with Matplotlib (12) -> Exploratory Data Analysis in Practice (18) -> Data Analyst Capstone Portfolio (25). Each has a reason; Pandas needs Python Basics, the Capstone needs EDA.
- Screenshots: `evidence/demo_input_output.png`, `evidence/demo_weekly_schedule.png`

## 4. Testing
| Test set | Cases | Passed | Failed |
|---|---|---|---|
| Offline logic tests (fake LLM) | 22 | 22 | 0 |
| Live Groq tests, baseline prompt | 12 | 11 | 1 |
Includes 7 normal goals, missing weekly hours, gibberish, goal not in catalogue, and two edge cases (not enough hours; circular prerequisite). Full table: `test-log.md`.

## 5. Failure observations
- **Test 11 failed** - "deep sea marine biologist" (not in catalogue). Expected "no matching courses"; got an unrelated 84 h data path whose reasons invented a link ("organizing marine field data"). The green "verified" check covers prerequisite order and hours only, not relevance. Screenshot: `evidence/failure_goal_not_in_catalogue.png`. Possible fix: require a minimum number of matching skills before building a path.
- **Not enough hours (Java full stack, 1 week, 2 h/week)** - in the live test the model proposed 8 h in a 2 h window three times and the app refused. In the UI run the model returned an empty path and the message said "Invalid AI output", which was confusing (`evidence/edge_not_enough_hours.png`). I then added a clear message computed with pandas ("shortest relevant course needs 12 h, you have 2 h").
- **HTTP 404 from Groq** - the first model (`llama-3.3-70b-versatile`) had been retired; switched to `openai/gpt-oss-120b` (see `../2-ai-coding`).
- **Groq free-tier rate limit** was hit while re-running tests; wait and retry.
- Limitation: relevance is decided by keyword matching on skills.

## 6. Improvement and re-test (reported honestly)
- **One change:** a rule in the extraction prompt (`extract_goal_system_v2.txt`): skills must come from the learner's own field; if unsure, return an empty list.
- **Re-test:** v2 passed **5/12** vs baseline **11/12**. It fixed test 11 but made the model return empty skill lists for valid goals (tests 1, 2, 5, 7, 8, 9 and 12 failed; see `tests/live_results_v2.md`).
- **Conclusion:** the change did **not** help; baseline prompt kept. Caveat: one run per version at temperature 0.2.

## 7. Responsible AI
| Risk | Check applied |
|---|---|
| Invented courses | Every course_id validated against the catalogue and candidate list; rejected and re-prompted |
| Wrong arithmetic by the LLM | Totals, filters and week numbers computed in pandas/Python |
| Over-promising | UI says the path is a suggestion, not a guarantee of a job or certificate |
| Privacy | Synthetic data only; UI warns not to upload personal data; prompts hold only needed rows/columns |
| Secrets | Key from `st.secrets` / `.env`; `.env` is git-ignored; only `.env.example` is committed |
| Bad AI output / API errors | Clear UI messages; re-prompt on invalid JSON |
| Plausible but irrelevant paths | Known gap (test 11); documented |

## 8. My implementation explained (write in your own words - you will be asked)
- TODO: what `recommender.py` does (validation, filtering, path checks, schedule)
- TODO: how the re-prompt loop works
- TODO: which parts you wrote, which AI helped with, and what you tested/debugged yourself

## 9. How to run
See `README.md` in this folder.
## Screenshots
![Demo](evidence/demo_input_output.png)
![Weekly schedule](evidence/demo_weekly_schedule.png)
![Not enough hours](evidence/edge_not_enough_hours.png)
![Failure case](evidence/failure_goal_not_in_catalogue.png)