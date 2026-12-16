# 2 - AI coding: code written by AI, one bug, the fix


## Code written by AI
`4-ai-mini-project/llm.py` - the Groq API wrapper, written with AI help. The relevant line **before the fix**:

```python
MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
```

## The bug
After the API key was accepted, clicking **Build my learning path** showed: *"Groq API error (HTTP 404). Please try again."*

## How I found it
The AI wrote the model name llama-3.3-70b-versatile in llm.py. It looked fine, but the app showed HTTP 404. I realised 404 means "not found", so I checked Groq's docs and saw the model was retired. I changed it to openai/gpt-oss-120b in both llm.py and .env.

## The fix
```python
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
```
and `GROQ_MODEL=openai/gpt-oss-120b` in `.env`. README updated with the new model name.

## Checked afterwards
Re-ran the 12 live tests: 11/12 passed (see `4-ai-mini-project/test-log.md`).

## What I learned
AI-written code can use model names or APIs that were valid in its training data but are retired today. Keep the model name configurable, surface the HTTP status in error messages, and check the provider's current docs.
