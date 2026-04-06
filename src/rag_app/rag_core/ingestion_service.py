from __future__ import annotations

from typing import Protocol

from rag_app.config import Settings
from rag_app.models import IndexedChunk, IngestionMessage, PageText
from rag_app.rag_core.chunking import chunk_pages
from rag_app.rag_core.status_store import DocumentStatusStore


class BlobStorage(Protocol):
    def download_blob_bytes(self, blob_name: str) -> bytes: ...

    def build_blob_uri(self, blob_name: str) -> str: ...


class DocumentIntelligence(Protocol):
    def extract_pages(self, pdf_bytes: bytes) -> list[PageText]: ...


class OpenAIEmbeddings(Protocol):
    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


class VectorStore(Protocol):
    def ensure_index(self) -> None: ...

    def upsert_chunks(self, chunks: list[IndexedChunk]) -> None: ...


class IngestionService:
    def __init__(
        self,
        settings: Settings,
        blob_storage: BlobStorage,
        doc_intelligence: DocumentIntelligence,
        openai_adapter: OpenAIEmbeddings,
        vector_store: VectorStore,
        status_store: DocumentStatusStore,
    ) -> None:
        self._settings = settings
        self._blob_storage = blob_storage
        self._doc_intelligence = doc_intelligence
        self._openai = openai_adapter
        self._vector_store = vector_store
        self._status_store = status_store

    def process_message(self, message: IngestionMessage) -> None:
        self._status_store.set(message.document_id, "processing")
        try:
            pdf_bytes = self._blob_storage.download_blob_bytes(message.blob_name)
            pages = self._doc_intelligence.extract_pages(pdf_bytes)
            chunks_raw = chunk_pages(
                pages,
                chunk_size_tokens=self._settings.rag_chunk_size_tokens,
                overlap_tokens=self._settings.rag_chunk_overlap_tokens,
            )

            texts = [chunk_text for _, chunk_text in chunks_raw]
            embeddings = self._openai.embed_texts(texts)

            chunks: list[IndexedChunk] = []
            source_uri = self._blob_storage.build_blob_uri(message.blob_name)
            for (page_number, chunk_text), vector in zip(chunks_raw, embeddings, strict=True):
                chunks.append(
                    IndexedChunk(
                        document_id=message.document_id,
                        content=chunk_text,
                        content_vector=vector,
                        page_number=page_number,
                        source_uri=source_uri,
                        metadata={"blob_name": message.blob_name},
                    )
                )

            self._vector_store.ensure_index()
            self._vector_store.upsert_chunks(chunks)
            self._status_store.set(message.document_id, "indexed")
        except Exception as exc:  # pragma: no cover - tests cover behavior-level outcomes.
            self._status_store.set(message.document_id, "failed", error=str(exc))
            raise

    @staticmethod
    def parse_message(raw_payload: str) -> IngestionMessage:
        return IngestionMessage.model_validate_json(raw_payload)

    @staticmethod
    def serialize_message(message: IngestionMessage) -> str:
        return message.model_dump_json()
