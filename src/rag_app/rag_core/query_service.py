from __future__ import annotations

import time
from typing import Protocol
from uuid import uuid4

from pydantic import BaseModel

from rag_app.config import Settings
from rag_app.models import Citation, ConversationFinalRecord, RetrievedChunk
from rag_app.rag_core.prompting import SYSTEM_PROMPT, build_user_prompt


class OpenAIAdapter(Protocol):
    chat_deployment: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...

    def chat_completion(self, system_prompt: str, user_prompt: str, temperature: float = 0.0, max_tokens: int = 800) -> str: ...


class VectorStore(Protocol):
    def search(
        self,
        question: str,
        question_vector: list[float],
        top_k: int = 8,
        document_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]: ...


class ConversationStore(Protocol):
    def save_final(self, record: ConversationFinalRecord) -> str: ...


class QueryResult(BaseModel):
    answer: str
    citations: list[Citation]
    conversation_record_id: str


class QueryService:
    def __init__(
        self,
        settings: Settings,
        openai_adapter: OpenAIAdapter,
        vector_store: VectorStore,
        conversation_store: ConversationStore,
    ) -> None:
        self._settings = settings
        self._openai = openai_adapter
        self._vector_store = vector_store
        self._conversation_store = conversation_store

    def answer_query(self, question: str, session_id: str | None = None, document_ids: list[str] | None = None) -> QueryResult:
        started = time.perf_counter()
        use_session_id = session_id or str(uuid4())

        question_vector = self._openai.embed_texts([question])[0]
        chunks = self._vector_store.search(
            question=question,
            question_vector=question_vector,
            top_k=self._settings.rag_top_k,
            document_ids=document_ids,
        )

        prompt = build_user_prompt(question=question, chunks=chunks)
        answer = self._openai.chat_completion(system_prompt=SYSTEM_PROMPT, user_prompt=prompt)

        citations = [
            Citation(
                chunk_id=chunk.chunk_id,
                source_uri=chunk.source_uri,
                page_number=chunk.page_number,
                snippet=chunk.content[:240],
                score=chunk.score,
            )
            for chunk in chunks
        ]

        latency_ms = int((time.perf_counter() - started) * 1000)
        record = ConversationFinalRecord(
            session_id=use_session_id,
            user_query=question,
            final_answer=answer,
            citations=citations,
            retrieved_chunk_ids=[chunk.chunk_id for chunk in chunks],
            model=self._openai.chat_deployment,
            latency_ms=latency_ms,
        )
        record_id = self._conversation_store.save_final(record)

        return QueryResult(answer=answer, citations=citations, conversation_record_id=record_id)
