"""Provider adapter. Swap provider by implementing LLMClient.complete(). Keys come from env only."""
from __future__ import annotations
import json, os, time, urllib.request, urllib.error
from typing import Protocol


class LLMClient(Protocol):
    model: str
    def complete(self, system: str, user: str) -> str: ...


class GeminiClient:
    """Gemini REST API (free tier). Env: GEMINI_API_KEY, GEMINI_MODEL. Check current free-tier limits."""
    def __init__(self, api_key: str | None = None, model: str | None = None,
                 max_output_tokens: int = 4096, max_retries: int = 4, timeout: int = 60):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY not set (put it in .env, never commit it)")
        self.max_output_tokens, self.max_retries, self.timeout = max_output_tokens, max_retries, timeout

    def complete(self, system: str, user: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = json.dumps({
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.0,
                                 "maxOutputTokens": self.max_output_tokens},
        }).encode()
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        for attempt in range(self.max_retries + 1):
            try:
                req = urllib.request.Request(url, data=body, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    data = json.loads(r.read())
                return data["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 503) and attempt < self.max_retries:
                    time.sleep(10 * (attempt + 1)); continue
                raise RuntimeError(f"Gemini HTTP {e.code}") from None  # no key/body in message
            except (urllib.error.URLError, TimeoutError):
                if attempt < self.max_retries:
                    time.sleep(10 * (attempt + 1)); continue
                raise RuntimeError("Gemini network error") from None
        raise RuntimeError("unreachable")


def load_env(path: str = ".env") -> None:
    """Tiny .env loader (no extra dependency). Does not override existing env vars."""
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
