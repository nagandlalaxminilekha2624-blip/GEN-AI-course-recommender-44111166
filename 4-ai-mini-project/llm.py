"""Groq API wrapper. The LLM is only ever called through Groq."""
import json
import os

from groq import (APIConnectionError, APIStatusError, AuthenticationError, Groq,
                  RateLimitError)

from recommender import ChatFn, InvalidAIOutput, LLMError

MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def make_chat_fn(api_key: str, model: str = MODEL_NAME, temperature: float = 0.2) -> ChatFn:
    client = Groq(api_key=api_key)

    def chat(system_prompt: str, user_prompt: str) -> dict:
        try:
            resp = client.chat.completions.create(
                model=model,
                temperature=temperature,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except AuthenticationError:
            raise LLMError("Groq rejected the API key. Check GROQ_API_KEY in your secrets / .env.")
        except RateLimitError:
            raise LLMError("Groq rate limit reached. Please wait a moment and try again.")
        except APIConnectionError:
            raise LLMError("Could not reach the Groq API. Check your internet connection.")
        except APIStatusError as exc:
            raise LLMError(f"Groq API error (HTTP {exc.status_code}). Please try again.")
        text = (resp.choices[0].message.content or "").strip()
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            raise InvalidAIOutput("the reply was not valid JSON")
        if not isinstance(data, dict):
            raise InvalidAIOutput("the reply was not a JSON object")
        return data

    return chat
