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
