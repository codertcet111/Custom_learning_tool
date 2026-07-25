"""Shared Groq LLM clients (lazy init)."""

from __future__ import annotations

from functools import lru_cache

from langchain_groq import ChatGroq

from config import GROQ_API_KEY, GROQ_MODEL, groq_configured


def require_groq() -> None:
    if not groq_configured():
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add a real key to your .env file."
        )


@lru_cache(maxsize=1)
def get_llm_creative() -> ChatGroq:
    require_groq()
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL,
        temperature=0.55,
        max_tokens=2048,
    )


@lru_cache(maxsize=1)
def get_llm_strict() -> ChatGroq:
    require_groq()
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL,
        temperature=0.0,
        max_tokens=1024,
    )


def invoke_text(llm: ChatGroq, system: str, user: str) -> str:
    msg = llm.invoke(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
    )
    content = msg.content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and "text" in block:
                parts.append(str(block["text"]))
            else:
                parts.append(str(block))
        return "\n".join(parts).strip()
    return str(content or "").strip()
