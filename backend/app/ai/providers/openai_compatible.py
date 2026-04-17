from __future__ import annotations

import json
import urllib.request

from app.ai.config import llm_settings
from app.ai.providers.base import LLMGenerationResult, LLMProvider
from app.core.exceptions import AppError


class OpenAICompatibleProvider(LLMProvider):
    REQUEST_TIMEOUT_SECONDS = 90

    def __init__(self) -> None:
        if not llm_settings.enabled:
            raise AppError(500, "LLM_NOT_CONFIGURED", "LLM provider is not configured.")

    def _build_payload(self, system_prompt: str, user_prompt: str) -> dict:
        payload = {
            "model": llm_settings.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if not (
            llm_settings.provider == "openai_compatible"
            and llm_settings.base_url == "https://api.moonshot.cn/v1"
            and llm_settings.model == "kimi-k2.5"
        ):
            payload["temperature"] = 0.2
        return payload

    def generate(self, system_prompt: str, user_prompt: str) -> LLMGenerationResult:
        payload = self._build_payload(system_prompt, user_prompt)
        request = urllib.request.Request(
            url=f"{llm_settings.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {llm_settings.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.REQUEST_TIMEOUT_SECONDS) as response:
                body = json.load(response)
        except Exception as exc:
            raise AppError(502, "LLM_REQUEST_FAILED", "LLM request failed.", {"error": str(exc)}) from exc

        try:
            text = str(body["choices"][0]["message"]["content"]).strip()
        except Exception as exc:
            raise AppError(502, "LLM_INVALID_RESPONSE", "LLM returned an invalid response.", body) from exc

        return LLMGenerationResult(
            text=text,
            source="model",
            model_name=llm_settings.model,
            fallback_in_use=False,
        )
