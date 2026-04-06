from __future__ import annotations

from pydantic import BaseModel, Field

from rag_app.models import Citation


class DocumentUploadResponse(BaseModel):
    document_id: str
    status: str


class DocumentStatusResponse(BaseModel):
    document_id: str
    status: str
    error: str | None = None


class ChatQueryRequest(BaseModel):
    question: str = Field(min_length=1)
    session_id: str | None = None
    document_ids: list[str] | None = None


class ChatQueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    conversation_record_id: str


class ConversationFinalResponse(BaseModel):
    id: str
    session_id: str
    user_query: str
    final_answer: str
    citations: list[Citation]
    retrieved_chunk_ids: list[str]
    model: str
    created_at: str
    latency_ms: int


class ConversationListResponse(BaseModel):
    session_id: str
    items: list[ConversationFinalResponse]
