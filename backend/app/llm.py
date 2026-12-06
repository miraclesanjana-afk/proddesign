"""Optional OpenAI-compatible LLM client.

The product works fully in mock mode with deterministic content generators.
When AGENTFORGE_LLM_MODE=live and a key is present, agents use this client to
enrich narrative sections; structural output is always validated locally.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from .config import Settings


@dataclass
class Usage:
    tokens_in: int = 0
    tokens_out: int = 0


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def live(self) -> bool:
        return self.settings.llm_live

    @property
    def mode(self) -> str:
        return "live" if self.live else "mock"

    async def narrate(
        self,
        system: str,
        instruction: str,
        context: str,
        fallback: str,
    ) -> tuple[str, Usage]:
        """Return an enriched narrative, or the deterministic fallback on any failure."""
        if not self.live:
            return fallback, Usage()
        payload = {
            "model": self.settings.openai_model,
            "temperature": 0.4,
            "max_tokens": 600,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": f"{instruction}\n\nContext:\n{context[:12000]}\n\nDraft to improve:\n{fallback}",
                },
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    f"{self.settings.openai_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.settings.openai_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
            text = (data["choices"][0]["message"]["content"] or "").strip()
            if not text:
                return fallback, Usage()
            raw_usage = data.get("usage") or {}
            return text, Usage(
                tokens_in=int(raw_usage.get("prompt_tokens") or 0),
                tokens_out=int(raw_usage.get("completion_tokens") or 0),
            )
        except Exception:
            # Network / quota / parsing failures degrade gracefully to mock content.
            return fallback, Usage()
