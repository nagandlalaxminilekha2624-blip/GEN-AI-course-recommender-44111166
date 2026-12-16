# 5 - Reflection

(Draft from real events in this project - rewrite in your own words and add your own experiences.)

## What AI did well
- Produced the whole app structure quickly: Streamlit UI, pandas validation, Groq calls, tests, a 110-course sample catalogue.
- Respected the critical rule once it was checked in Python: 11 of 12 live tests passed, including "not enough hours" and "circular prerequisite".

## Where AI failed
- Used a Groq model that had already been retired (HTTP 404); I had to check the provider's docs.
- For "deep sea marine biologist" the app returned an unrelated data path instead of saying no course matches.
- My "improvement" to the prompt made results worse (5/12 vs 11/12).

## What I learned
- Never trust LLM output without checks: prerequisites, hours and course ids are validated in Python.
- Measure every prompt change; an idea that sounds good can be worse.
- Keep API keys in `.env`/secrets and out of git; read error messages (401 = key, 404 = model).
- TODO: add what you personally learned (Streamlit, Git, debugging...).

## What I will do differently
- Check model names and library versions against current docs first.
- Write the tests before changing prompts, and keep one change per experiment.
- TODO: add your own.
