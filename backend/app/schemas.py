from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class RetrieveRequest(BaseModel):
    text: str = Field(max_length=3000)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


class Candidate(BaseModel):
    id: int
    workTitle: str
    author: str
    excerpt: str
    sourceUrl: str
    sourceLine: int | None
    reason: str


class RetrieveResponse(BaseModel):
    candidates: list[Candidate]
