from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from rag_app.api.routes_chat import router as chat_router
from rag_app.api.routes_conversations import router as conversations_router
from rag_app.api.routes_documents import router as documents_router
from rag_app.app_container import AppContainer
from rag_app.config import get_settings


def create_app(container: AppContainer | None = None) -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.container = container or AppContainer(settings=settings)
        app.state.container.warm_up()
        yield

    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(documents_router, prefix=settings.api_prefix)
    app.include_router(chat_router, prefix=settings.api_prefix)
    app.include_router(conversations_router, prefix=settings.api_prefix)
    return app


app = create_app()
