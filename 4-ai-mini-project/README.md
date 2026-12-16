# Online Course Recommender (AI-54)

T.I.M.E. Generative AI mini-project. A learner describes a goal ("become a data analyst in 3 months, 10 hours a week") and gets an **ordered course path** from a catalogue, with a weekly schedule and a reason for every course.

**Live app:**  https://gen-ai-course-recommender-44111166-hjqgbmjtl7e68aczsddzpj.streamlit.app

## 1. Problem and dataset source
Learners don't know which courses to take, in what order, or whether the path fits their time.
Dataset: `data/course_catalogue.csv` - **110 synthetic courses** (made by `scripts/generate_sample_data.py`, fictional providers). Columns: `course_id, title, provider, level, hours, skills_taught, prerequisite_id`. No real personal data.

## 2. AI workflow and prompts
1. **Upload + validate (pandas)** - required columns, clear errors for wrong/empty files; circular or missing prerequisites are excluded with a warning.
2. **AI call 1 - extract JSON** (goal, level, weekly hours, duration, target skills). Months -> weeks is converted in Python.
3. **pandas filter** - courses matching the skills/level plus their prerequisites. Only 6 columns of those rows go into the prompt, never the whole CSV.
4. **AI call 2 - ordered path** (course_ids + a reason each).
5. **Python validation, re-prompt on failure** - course exists, prerequisite appears earlier, no duplicates, every course explained, total hours <= weekly hours x weeks. Up to 3 attempts; the exact errors are sent back to the model.
6. **Display** - reasons, timeline chart, week-by-week schedule, total-vs-available hours check. If no valid path exists the app says why (including a pandas-computed "shortest relevant course needs X h").

All counts, totals, averages and filters are computed with pandas/numpy, never by the LLM.

| Prompt file | Purpose |
|---|---|
| `prompts/extract_goal_system.txt` | goal -> JSON (baseline, used in the app) |
| `prompts/extract_goal_system_v2.txt` | the ONE prompt change tested (made results worse, not used) |
| `prompts/build_path_system.txt` | path planner rules |
| `prompts/build_path_user.txt` | profile + candidate courses template |
| `prompts/retry_feedback.txt` | re-prompt template carrying validation errors |

## 3. Model
Groq API, **`openai/gpt-oss-120b`** (override with `GROQ_MODEL`). JSON mode, temperature 0.2. (`llama-3.3-70b-versatile`, used first, was retired by Groq and returned HTTP 404.)

## 4. Test results (details: `test-log.md`)
| Test set | Cases | Pass | Fail |
|---|---|---|---|
| Offline logic tests, fake LLM (`python -m pytest`) | 22 | 22 | 0 |
| Live Groq tests, baseline prompt | 12 | 11 | 1 |

The failure: "deep sea marine biologist" (not in the catalogue) returned an unrelated 84 h data path. Edge cases passed: goal needing more hours than available, and a circular prerequisite in the data.

## 5. Improvement and re-test
One change: a rule in the extraction prompt (skills must come from the learner's own field; if unsure return an empty list). Re-test: **5/12 vs baseline 11/12 - it did not help.** It fixed the marine-biologist case but made the model reject valid goals. Baseline prompt kept.

## 6. Responsible AI checks
- No invented courses: every course_id is validated against the catalogue and the candidate list; bad answers are rejected and re-prompted.
- The UI states the path is a suggestion, not a guarantee of a job or certificate.
- Synthetic data only; the UI warns not to upload personal or confidential data.
- API key from `st.secrets` or `.env` (git-ignored). Only `.env.example` is committed.
- API errors, empty results and invalid AI output show clear messages.
- Known limitation: the green "verified" check covers prerequisite order and hours, not topic relevance.

## 7. Run locally
```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # then put your real key in .env
streamlit run app.py
```
Tick **Use the bundled sample catalogue** and try: "I'm a beginner and want to become a data analyst in 3 months, 10 hours a week."

## 8. Deploy (Streamlit Community Cloud)
Main file path `4-ai-mini-project/app.py` (when inside the portfolio repo). App settings -> Secrets: `GROQ_API_KEY = "..."`.
