from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class IngestionMessage(BaseModel):
    document_id: str
    blob_name: str
    content_type: str = "application/pdf"
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tenant_id: str | None = None


class DocumentStatus(BaseModel):
    document_id: str
    status: str
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error: str | None = None


class PageText(BaseModel):
    page_number: int
    text: str


class IndexedChunk(BaseModel):
    chunk_id: str = Field(default_factory=lambda: str(uuid4()))
    document_id: str
    content: str
    content_vector: list[float]
    page_number: int
    source_uri: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    content: str
    page_number: int
    source_uri: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    score: float | None = None


class Citation(BaseModel):
    chunk_id: str
    source_uri: str
    page_number: int
    snippet: str
    score: float | None = None


class ConversationFinalRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    session_id: str
    user_query: str
    final_answer: str
    citations: list[Citation] = Field(default_factory=list)
    retrieved_chunk_ids: list[str] = Field(default_factory=list)
    model: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    latency_ms: int
