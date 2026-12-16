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
