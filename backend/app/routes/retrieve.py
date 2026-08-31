from __future__ import annotations

from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from app.retrieval import retrieve_candidates
from app.schemas import RetrieveRequest, RetrieveResponse


router = APIRouter(prefix="/api", tags=["retrieval"])


@router.post("/retrieve", response_model=RetrieveResponse)
def retrieve(payload: RetrieveRequest, request: Request) -> RetrieveResponse:
    with Session(request.app.state.db_engine) as session:
        candidates = retrieve_candidates(
            session, payload.text, getattr(request.app.state, "embedding_client", None)
        )
    return RetrieveResponse(candidates=candidates)
