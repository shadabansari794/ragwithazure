from __future__ import annotations

from fastapi import APIRouter, Depends

from rag_app.api.deps import get_container
from rag_app.api.schemas import ChatQueryRequest, ChatQueryResponse
from rag_app.app_container import AppContainer

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/query", response_model=ChatQueryResponse)
def query_chat(payload: ChatQueryRequest, container: AppContainer = Depends(get_container)) -> ChatQueryResponse:
    result = container.query_service.answer_query(
        question=payload.question,
        session_id=payload.session_id,
        document_ids=payload.document_ids,
    )
    return ChatQueryResponse(
        answer=result.answer,
        citations=result.citations,
        conversation_record_id=result.conversation_record_id,
    )
