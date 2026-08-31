from __future__ import annotations

import json
from typing import Annotated
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm.deepseek import (
    DeepSeekClient,
    DeepSeekConfigurationError,
    DeepSeekError,
    PolishMode,
    normalize_change_notes,
)
from app.models import Passage


router = APIRouter(prefix="/api", tags=["polish"])
STYLE_PROFILE_PATH = Path(__file__).resolve().parents[3] / "data" / "zhuziqing" / "style-profile.json"


class PolishRequest(BaseModel):
    text: str = Field(max_length=3000)
    passageIds: list[Annotated[int, Field(gt=0)]] = Field(min_length=1, max_length=3)
    mode: PolishMode = "light"

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank")
        return value.strip()

    @field_validator("passageIds")
    @classmethod
    def passage_ids_must_be_unique(cls, value: list[int]) -> list[int]:
        if len(value) != len(set(value)):
            raise ValueError("passageIds must be unique")
        return value


class Source(BaseModel):
    id: int
    workTitle: str
    author: str
    sourceUrl: str


class PolishResponse(BaseModel):
    polishedText: str
    changeNotes: list[str]
    sources: list[Source]


def _load_style_profile() -> dict:
    return json.loads(STYLE_PROFILE_PATH.read_text(encoding="utf-8"))


@router.post("/polish", response_model=PolishResponse)
def polish(payload: PolishRequest, request: Request) -> PolishResponse:
    with Session(request.app.state.db_engine) as session:
        passages = session.scalars(
            select(Passage).where(Passage.id.in_(payload.passageIds))
        ).all()
    by_id = {passage.id: passage for passage in passages}
    if len(by_id) != len(set(payload.passageIds)):
        raise HTTPException(status_code=404, detail="One or more selected passages do not exist")
    selected = [by_id[passage_id] for passage_id in payload.passageIds]
    client = getattr(request.app.state, "deepseek_client", None) or DeepSeekClient()
    try:
        result = client.polish(
            payload.text, selected, _load_style_profile(), mode=payload.mode
        )
    except DeepSeekConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except DeepSeekError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    return PolishResponse(
        polishedText=result["polishedText"],
        changeNotes=normalize_change_notes(result["changeNotes"]),
        sources=[
            Source(
                id=passage.id,
                workTitle=passage.work_title,
                author=passage.author,
                sourceUrl=passage.source_url,
            )
            for passage in selected
        ],
    )
