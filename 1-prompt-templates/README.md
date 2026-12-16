# 1 - Prompt templates (five best prompts)
Earlier class work (PDFs): https://github.com/nagandlalaxminilekha2624-blip/my_ai_portfolio_44111166/tree/main/1-prompt_templates%2805-12-2026%29


For each prompt: the original weak prompt, the improved prompt, and a **measured** result (say how you measured: e.g. "ran both on 5 inputs, counted correct answers").

## Prompt 1 - Goal extraction (from my mini-project) - REAL MEASURED RESULT
- **Task:** turn "I'm a beginner and want to become a data analyst in 3 months, 10 hours a week" into JSON (goal, level, weekly hours, duration, target skills).
- **Original prompt:** `4-ai-mini-project/prompts/extract_goal_system.txt` (baseline: asks for one JSON object with fixed keys, forbids inventing numbers).
- **"Improved" prompt:** `4-ai-mini-project/prompts/extract_goal_system_v2.txt` (baseline + a rule: skills must come from the learner's own field; if unsure return an empty list).
- **How measured:** the same 12 live test inputs through the full app pipeline, counting inputs that behaved as expected.
- **Result:** baseline **11/12**, v2 **5/12**. The "improvement" made it worse (it fixed one case but made the model reject valid goals). Baseline kept. Details: `4-ai-mini-project/test-log.md`.

## Prompt 2 - TODO
- Task:
- Original (weak) prompt:
- Improved prompt:
- How measured:
- Result:

## Prompt 3 - TODO
(same fields)

## Prompt 4 - TODO
(same fields)

## Prompt 5 - TODO
(same fields)

Ideas: summarising a text in exactly 3 bullets, classifying customer emails, extracting action items as JSON, explaining code to a beginner.
