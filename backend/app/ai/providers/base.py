from __future__ import annotations

from dataclasses import dataclass


@dataclass
class LLMGenerationResult:
    text: str
    source: str
    model_name: str
    fallback_in_use: bool


class LLMProvider:
    def generate(self, system_prompt: str, user_prompt: str) -> LLMGenerationResult:
        raise NotImplementedError
