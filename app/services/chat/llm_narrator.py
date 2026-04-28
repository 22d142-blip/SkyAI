from __future__ import annotations

from typing import Any

import httpx


class LLMNarrator:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self._api_key = api_key
        self._model = model

    async def narrate(self, question: str, metrics: dict[str, Any], caveats: list[str]) -> str | None:
        if not self._api_key:
            return None

        prompt = (
            "You are a founder-facing BI analyst. "
            "Answer briefly in 4-6 lines: business insight first, then risks, then action. "
            "Use INR format and mention caveats when relevant.\n\n"
            f"Question: {question}\n"
            f"Metrics: {metrics}\n"
            f"Caveats: {caveats}\n"
        )

        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": "You provide concise executive-level business analysis."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
                response.raise_for_status()
                body = response.json()
            return body["choices"][0]["message"]["content"].strip()
        except Exception:
            return None
