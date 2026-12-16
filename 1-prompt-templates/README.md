# 1 - Prompt templates (five best prompts)
Earlier class work (PDFs): https://github.com/nagandlalaxminilekha2624-blip/my_ai_portfolio_44111166/tree/main/1-prompt_templates%2805-12-2026%29


For each prompt: the original weak prompt, the improved prompt, and a **measured** result (say how you measured: e.g. "ran both on 5 inputs, counted correct answers").

## Prompt 1 - Goal extraction (from my mini-project) - REAL MEASURED RESULT
- **Task:** turn "I'm a beginner and want to become a data analyst in 3 months, 10 hours a week" into JSON (goal, level, weekly hours, duration, target skills).
- **Original prompt:** `4-ai-mini-project/prompts/extract_goal_system.txt` (baseline: asks for one JSON object with fixed keys, forbids inventing numbers).
- **"Improved" prompt:** `4-ai-mini-project/prompts/extract_goal_system_v2.txt` (baseline + a rule: skills must come from the learner's own field; if unsure return an empty list).
- **How measured:** the same 12 live test inputs through the full app pipeline, counting inputs that behaved as expected.
- **Result:** baseline **11/12**, v2 **5/12**. The "improvement" made it worse (it fixed one case but made the model reject valid goals). Baseline kept. Details: `4-ai-mini-project/test-log.md`.

## Prompt 2 - Summary in 3 bullets
- Task: summarise a short text in exactly 3 short bullets
- Original (weak) prompt: `Summarize this text.`
- Improved prompt: `Summarise the text below in exactly 3 bullet points, each under 15 words. Use only facts from the text.`
- How measured: each prompt run in ChatGPT, every run in a new chat, on the same 3 paragraphs. Pass = exactly 3 bullets, each under 15 words, no outside facts. Score out of 3.
- Test inputs:
  1. "Streamlit is an open-source Python library for building web apps. A developer writes a normal Python script and Streamlit turns it into an interactive page. It is popular for data dashboards and machine learning demos. Apps can be deployed for free on Streamlit Community Cloud."
  2. "Pandas is a Python library for working with tables of data. Its main object, the DataFrame, stores rows and columns. Analysts use it to clean data, filter rows and calculate totals. It is often used together with NumPy."
  3. "An API key is a secret code that identifies an application when it calls a service. If the key leaks, other people can use the service and the owner may be charged. Keys should be stored in environment variables or secrets, not in public code."
- Result: - Result: not measured (time limit); only Prompts 1 and 4 were tested.

## Prompt 3 - Email classifier
- Task: classify a customer email into one category
- Original (weak) prompt: `Classify this email.`
- Improved prompt: `Classify the email into exactly one of: Billing, Technical, General. Reply with only JSON: {"category": "...", "reason": "<=15 words"}`
- How measured: each prompt run in a new chat on 3 emails. Pass = only valid JSON with the correct category. Score out of 3.
- Test inputs (expected category):
  1. "I was charged twice for my course fee this month." (Billing)
  2. "The app crashes whenever I click the Build button." (Technical)
  3. "What are your office hours on Saturday?" (General)
- Result: - Result: not measured (time limit); only Prompts 1 and 4 were tested.

## Prompt 4 - Action items as JSON
- Task: extract action items from meeting notes
- Original (weak) prompt: `Extract action items from these notes.`
- Improved prompt: `Extract action items as a JSON list [{"task","owner","deadline"}]. Use null if the owner or deadline is not stated. Do not invent names or dates. Output only JSON.`
- How measured: each prompt run in a new chat on 3 notes. Pass = only JSON, correct number of items, no invented owner or date. Score out of 3.
- Test inputs:
  1. "Ravi will send the sales report by Friday. We need to fix the login bug. Priya to book the demo room next Monday." (3 items; login bug has null owner and deadline)
  2. "Asha will update the slides tomorrow. Someone needs to confirm the venue." (2 items; venue owner null)
  3. "No decisions were taken today. Next meeting on Tuesday." (empty list)
- - Result: weak 0/2, improved 3/3 (weak prompt tested on inputs 1 and 3: returned tables/prose and invented dates; improved prompt returned only JSON on all 3 inputs).

## Prompt 5 - Explain code to a beginner
- Task: explain a Python function to a beginner
- Original (weak) prompt: `Explain this code.`
- Improved prompt: `Explain this code to a beginner in exactly 3 numbered steps, no jargon, and include one small example input and output.`
- How measured: each prompt run in a new chat on 3 functions from `4-ai-mini-project/recommender.py` (`filter_courses`, `time_fit`, `build_schedule`). Pass = exactly 3 numbered steps and one example input/output. Score out of 3.
- Result: - Result: not measured (time limit); only Prompts 1 and 4 were tested.
