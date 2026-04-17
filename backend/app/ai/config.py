from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMSettings:
    provider: str = os.getenv("LLM_PROVIDER", "").strip().lower()
    api_key: str = os.getenv("LLM_API_KEY", "").strip()
    model: str = os.getenv("LLM_MODEL", "").strip() or "fallback"
    base_url: str = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")

    @property
    def enabled(self) -> bool:
        return bool(self.provider and self.api_key and self.model and self.base_url)


llm_settings = LLMSettings()
