from __future__ import annotations

import json
import os
from typing import Any

import httpx

from app.models import Passage


class DeepSeekClient:
    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("DEEPSEEK_API_KEY")
        self.base_url = base_url or os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        self.model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

    def polish(
        self, text: str, passages: list[Passage], style_profile: dict[str, Any]
    ) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError("DEEPSEEK_API_KEY is not configured")

        references = [
            {"work": passage.work_title, "text": passage.text}
            for passage in passages
        ]
        prompt = {
            "task": "润色用户提供的中文随笔。",
            "constraints": [
                "保留人物、事实、时间、关系与情绪核心。",
                "参考语料的节制、细节与节奏，但不得复述、拼接或改写其中的具体句子。",
                "以当代自然中文输出，不虚构用户未提供的事实。",
                "只输出 JSON：polishedText 字符串与 changeNotes 字符串数组。",
            ],
            "style_profile": style_profile,
            "references": references,
            "user_text": text,
        }
        response = httpx.post(
            f"{self.base_url.rstrip('/')}/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "你是审慎的中文文学编辑。"},
                    {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
                ],
                "response_format": {"type": "json_object"},
            },
            timeout=60,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return json.loads(content)
