from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock

from rag_app.models import DocumentStatus


class DocumentStatusStore:
    """Simple in-memory status store for learning/demo flows."""

    def __init__(self) -> None:
        self._data: dict[str, DocumentStatus] = {}
        self._lock = Lock()

    def set(self, document_id: str, status: str, error: str | None = None) -> None:
        with self._lock:
            self._data[document_id] = DocumentStatus(
                document_id=document_id,
                status=status,
                error=error,
                updated_at=datetime.now(timezone.utc),
            )

    def get(self, document_id: str) -> DocumentStatus | None:
        with self._lock:
            return self._data.get(document_id)
