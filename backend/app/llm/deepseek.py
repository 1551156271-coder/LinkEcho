from __future__ import annotations

import json
import os
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.models import Passage


PolishMode = Literal["light", "deep", "rewrite"]
MAX_CHANGE_NOTES = 3
REDUNDANT_CHANGE_NOTE_MARKERS = (
    "保留",
    "未作改动",
    "未改动",
    "没有改动",
    "无需修改",
    "无实质修改",
)

MODE_CONSTRAINTS: dict[PolishMode, list[str]] = {
    "light": [
        "轻度润色：仅修正明显的病句、重复、歧义和衔接问题。",
        "尽量保留原文的段落、句子结构与叙述顺序；不要重写已有的有效表达。",
    ],
    "deep": [
        "深度润色：保留原文的段落顺序、叙事结构、人物关系、事实与情感核心。",
        "必须对措辞、句式、节奏和段落衔接做明显润色，使文字更凝练、自然、有画面感。",
        "短文本的“深度”指表达更准确、节奏更妥帖，不指扩写内容。",
    ],
    "rewrite": [
        "完全改写：保留故事完整、人物关系、关键事实与情感核心即可。",
        "允许重组句子、段落和叙述顺序。以具有鲜明朱自清散文特征的现代白话重写：语言平易清澈，以日常细节承载情感，节奏舒缓而有层次，收束克制并留有余味；避免仿古腔、堆砌辞藻及复用具体名句。",
        "当原文是短句、片段或一句情感表达时，朱自清风格只能体现在措辞和节奏中；不得为了体现风格把它扩展成完整场景、回忆或抒情段落。",
    ],
}


class DeepSeekError(RuntimeError):
    """A safe, user-facing failure from the DeepSeek integration."""


class DeepSeekConfigurationError(DeepSeekError):
    pass


class DeepSeekResponse(BaseModel):
    polishedText: str = Field(min_length=1)
    changeNotes: list[str]


def normalize_change_notes(notes: list[str]) -> list[str]:
    """Keep the short, substantive edit summary shown to the user."""
    normalized: list[str] = []
    for note in notes:
        cleaned = note.strip()
        if (
            not cleaned
            or any(marker in cleaned for marker in REDUNDANT_CHANGE_NOTE_MARKERS)
            or cleaned in normalized
        ):
            continue
        normalized.append(cleaned)
        if len(normalized) == MAX_CHANGE_NOTES:
            break
    return normalized


def _length_guidance(text: str) -> str:
    character_count = len(text.strip())
    if character_count <= 30:
        return (
            "篇幅规则：原文不超过 30 字，保持单句或原有段落数；"
            "只调整用词、语序、标点与节奏，不得新增场景、人物、经历、"
            "心理活动、比喻或解释性句子。"
        )
    if character_count <= 300:
        return (
            "篇幅规则：原文为 31～300 字，保留段落数和信息密度；"
            "润色稿通常不超过原文的 1.2 倍。"
        )
    return (
        "篇幅规则：原文超过 300 字，可为了节奏调整句子和段内顺序，"
        "但不得通过新增情节或抒情来拉长篇幅。"
    )


def build_polish_prompt(
    text: str,
    passages: list[Passage],
    style_profile: dict[str, Any],
    *,
    mode: PolishMode,
) -> dict[str, Any]:
    references = [
        {"work": passage.work_title, "text": passage.text}
        for passage in passages
    ]
    return {
        "task": "润色用户提供的中文随笔。",
        "rewriteMode": mode,
        "constraints": [
            "保留人物、事实、时间、关系与情绪核心。",
            "参考语料的节制、细节与节奏，但不得复述、拼接或改写其中的具体句子。",
            "以当代自然中文输出，不虚构用户未提供的事实。",
            _length_guidance(text),
            *MODE_CONSTRAINTS[mode],
            "changeNotes 仅列 1～3 条真正影响表达的修改；没有实质修改时返回空数组。"
            "禁止写“保留”“未改动”“未作改动”，也不要逐句列出没有修改的内容。"
            "除非影响理解，不要说明纯标点、全半角或引号等机械调整。",
            "只输出 JSON：polishedText 字符串与 changeNotes 字符串数组。",
        ],
        "style_profile": style_profile,
        "references": references,
        "user_text": text,
    }


class DeepSeekClient:
    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("DEEPSEEK_API_KEY")
        self.base_url = base_url or os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        self.model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

    def polish(
        self,
        text: str,
        passages: list[Passage],
        style_profile: dict[str, Any],
        *,
        mode: PolishMode = "light",
    ) -> dict[str, Any]:
        if not self.api_key:
            raise DeepSeekConfigurationError("DEEPSEEK_API_KEY is not configured")

        prompt = build_polish_prompt(text, passages, style_profile, mode=mode)
        try:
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
            result = DeepSeekResponse.model_validate_json(content)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, ValidationError) as error:
            raise DeepSeekError("DeepSeek returned an invalid response") from error
        return {
            "polishedText": result.polishedText,
            "changeNotes": normalize_change_notes(result.changeNotes),
        }
