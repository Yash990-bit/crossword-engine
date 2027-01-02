from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from agents.llm.base import LLMAuthError, LLMConfig, LLMError, LLMProvider, LLMRateLimitError


class GeminiLLMProvider(LLMProvider):
    name = "gemini"

    def __init__(self, config: LLMConfig | None = None, opener=None) -> None:
        self.config = config or LLMConfig()
        self._opener = opener or urllib.request.urlopen

    def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
        api_key = self.config.api_key
        if not api_key:
            raise LLMAuthError(
                f"Missing LLM API key in environment variable {self.config.api_key_env_var}"
            )

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.config.model}:generateContent?key={api_key}"
        )
        gen_cfg: dict = {
            "responseMimeType": "application/json",
            "temperature": 0.2,
        }
        if self.config.model.startswith("gemini-3-flash"):
            gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_cfg,
        }
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        last_err: Exception | None = None
        rate_limit_attempts = 0
        max_rate_limit_retries = 5
        attempt = 0
        while True:
            try:
                with self._opener(req, timeout=self.config.timeout_seconds) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                candidates = payload.get("candidates") or []
                if not candidates:
                    raise LLMError("Gemini response contained no candidates")
                parts = candidates[0].get("content", {}).get("parts") or []
                if not parts or "text" not in parts[0]:
                    raise LLMError("Gemini response missing text part")
                return parts[0]["text"]
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403):
                    raise LLMAuthError(f"Gemini API auth failed: HTTP {exc.code}") from exc
                if exc.code == 429:
                    if rate_limit_attempts >= max_rate_limit_retries:
                        raise LLMRateLimitError("Gemini API rate limit exceeded (HTTP 429)") from exc
                    wait_s = min(45.0, 5.0 * (2**rate_limit_attempts))
                    rate_limit_attempts += 1
                    time.sleep(wait_s)
                    last_err = exc
                    continue
                if exc.code >= 500 and attempt < self.config.max_retries:
                    attempt += 1
                    time.sleep(1.5 * (2**attempt))
                    last_err = exc
                    continue
                raise LLMError(f"Gemini API HTTP error: {exc.code}") from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                last_err = exc
                if attempt < self.config.max_retries:
                    attempt += 1
                    time.sleep(1.5 * (2**attempt))
                    continue
                raise LLMError(f"Gemini API request failed: {exc}") from exc
