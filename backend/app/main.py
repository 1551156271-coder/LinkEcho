from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.engine import Engine

from app.config import load_project_env
from app.db import create_db_engine
from app.embeddings import BGEEmbeddingClient, EmbeddingClient
from app.routes.polish import router as polish_router
from app.routes.retrieve import router as retrieve_router


def create_app(
    db_engine: Engine | None = None,
    *,
    embedding_client: EmbeddingClient | None = None,
) -> FastAPI:
    load_project_env()
    app = FastAPI(title="LinkEcho RAG Service", version="0.1.0")
    app.state.db_engine = db_engine or create_db_engine()
    app.state.embedding_client = embedding_client
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=False,
        allow_methods=["POST", "GET", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(retrieve_router)
    app.include_router(polish_router)
    return app


app = create_app(embedding_client=BGEEmbeddingClient())
