"""
agents/llm_client.py

Single shared entry point for talking to an LLM. Every agent calls
`ask()` instead of hitting an API directly, so:
  - the API provider can be swapped in one place
  - every agent automatically gets a graceful offline fallback
    when no GROQ_API_KEY is configured (or the request fails),
    so the app never crashes during a demo.

Groq is used because it has a genuinely free tier (no credit card),
an OpenAI-compatible /chat/completions endpoint, and fast inference
on Llama models -- a good fit for a student multi-agent project.
Get a key at: https://console.groq.com/keys
"""
import requests
from config import GROQ_API_KEY, GROQ_MODEL

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def is_live() -> bool:
    """Whether a real API key is configured."""
    return bool(GROQ_API_KEY)


def ask(system_prompt: str, user_prompt: str, max_tokens: int = 500,
        temperature: float = 0.4) -> str:
    """
    Send a chat completion request to Groq.
    Returns the model's text reply, or raises RuntimeError on failure
    (callers should catch this and fall back to offline logic).
    """
    if not GROQ_API_KEY:
        raise RuntimeError("No GROQ_API_KEY configured")

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }

    resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


def safe_ask(system_prompt: str, user_prompt: str, fallback: str,
             max_tokens: int = 500, temperature: float = 0.4) -> str:
    """
    Same as ask(), but never raises. Returns `fallback` text on any
    failure (missing key, network error, rate limit, etc). This is
    what agents should call in almost all cases.
    """
    try:
        return ask(system_prompt, user_prompt, max_tokens, temperature)
    except Exception:
        return fallback
