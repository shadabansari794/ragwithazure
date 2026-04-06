from __future__ import annotations

from fastapi import Request

from rag_app.app_container import AppContainer


def get_container(request: Request) -> AppContainer:
    return request.app.state.container
