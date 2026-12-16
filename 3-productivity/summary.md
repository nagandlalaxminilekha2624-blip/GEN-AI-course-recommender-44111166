# AI-made summary

**Source summarised:** the README of my Online Course Recommender project.
**Prompt used:** "Summarise this README in 5 bullet points for a non-technical reader."

**Summary (AI-written, edited by me):**
- Learners type a goal such as "become a data analyst in 3 months, 10 hours a week".
- The app picks matching courses from a catalogue (110 sample courses) and puts them in a sensible order.
- A course only appears after the course it depends on, and the total hours must fit the learner's time. Python checks this, not the AI; if a check fails, the AI is asked again.
- If no valid plan exists (for example, not enough hours), the app says so instead of guessing.
- The plan is a suggestion only, not a promise of a job or certificate.

## What I verified
- [ yes] Course count (110) matches `data/course_catalogue.csv`
- [ yes] The prerequisite and hours rules match `recommender.py`
- [ yes] No claim in the summary goes beyond the README
