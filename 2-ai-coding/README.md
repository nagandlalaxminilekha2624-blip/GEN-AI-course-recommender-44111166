# 2 - AI coding: code written by AI, one bug, the fix

(Rewrite the explanation in your own words before submitting.)

## Code written by AI
`4-ai-mini-project/llm.py` - the Groq API wrapper, written with AI help. The relevant line **before the fix**:

```python
MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
```

## The bug
After the API key was accepted, clicking **Build my learning path** showed: *"Groq API error (HTTP 404). Please try again."*

## How I found it
1. The earlier error was "Groq rejected the API key"; that was gone, so the key was fine. HTTP 404 means "not found", which pointed at the model name.
2. I checked Groq's official deprecation page: `llama-3.3-70b-versatile` was retired on 16 August 2026, and Groq recommends `openai/gpt-oss-120b` instead.
3. A `GROQ_MODEL` line in `.env` overrides the default in the code, so the name had to be changed in both places.

## The fix
```python
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
```
and `GROQ_MODEL=openai/gpt-oss-120b` in `.env`. README updated with the new model name.

## Checked afterwards
Re-ran the 12 live tests: 11/12 passed (see `4-ai-mini-project/test-log.md`).

## What I learned
AI-written code can use model names or APIs that were valid in its training data but are retired today. Keep the model name configurable, surface the HTTP status in error messages, and check the provider's current docs.
