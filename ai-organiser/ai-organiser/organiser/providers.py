"""Thin wrappers around AI providers. Plain HTTP via `requests`, so there is no SDK to install
and no secret ever touches the repository: keys come from environment variables only."""
from __future__ import annotations

import os

import requests

TIMEOUT = 60


class ProviderError(RuntimeError):
    pass


def active_provider(force_offline: bool = False) -> str:
    if force_offline:
        return "offline"
    chosen = os.getenv("AI_PROVIDER", "").strip().lower()
    if chosen in {"gemini", "anthropic", "offline"}:
        return chosen
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    return "offline"


def complete_json(provider: str, system: str, user: str) -> str:
    """Ask the provider for a JSON answer and return the raw text."""
    try:
        if provider == "gemini":
            return _gemini(system, user)
        if provider == "anthropic":
            return _anthropic(system, user)
    except requests.RequestException as exc:
        raise ProviderError(f"{provider} request failed: {exc}") from exc
    raise ProviderError(f"unknown provider: {provider}")


def _gemini(system: str, user: str) -> str:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise ProviderError("GEMINI_API_KEY is not set")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    resp = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        json={
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        },
        timeout=TIMEOUT,
    )
    if resp.status_code != 200:
        raise ProviderError(f"gemini returned {resp.status_code}: {resp.text[:200]}")
    try:
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, ValueError) as exc:
        raise ProviderError("gemini response had an unexpected shape") from exc


def _anthropic(system: str, user: str) -> str:
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise ProviderError("ANTHROPIC_API_KEY is not set")
    model = os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5")
    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={
            "model": model,
            "max_tokens": 2000,
            "temperature": 0.1,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        },
        timeout=TIMEOUT,
    )
    if resp.status_code != 200:
        raise ProviderError(f"anthropic returned {resp.status_code}: {resp.text[:200]}")
    try:
        return resp.json()["content"][0]["text"]
    except (KeyError, IndexError, ValueError) as exc:
        raise ProviderError("anthropic response had an unexpected shape") from exc
