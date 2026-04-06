from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from rag_app.api.deps import get_container
from rag_app.api.schemas import ConversationFinalResponse, ConversationListResponse
from rag_app.app_container import AppContainer
from rag_app.models import Citation

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/{session_id}/finals", response_model=ConversationListResponse)
def get_conversation_finals(
    session_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    container: AppContainer = Depends(get_container),
) -> ConversationListResponse:
    items = container.conversation_store.list_session_finals(session_id=session_id, limit=limit)

    mapped = [
        ConversationFinalResponse(
            id=item["id"],
            session_id=item["session_id"],
            user_query=item.get("user_query", ""),
            final_answer=item.get("final_answer", ""),
            citations=[Citation.model_validate(citation) for citation in item.get("citations", [])],
            retrieved_chunk_ids=item.get("retrieved_chunk_ids", []),
            model=item.get("model", ""),
            created_at=item.get("created_at", ""),
            latency_ms=int(item.get("latency_ms", 0)),
        )
        for item in items
    ]

    return ConversationListResponse(session_id=session_id, items=mapped)
