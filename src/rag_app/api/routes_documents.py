from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from rag_app.api.deps import get_container
from rag_app.api.schemas import DocumentStatusResponse, DocumentUploadResponse
from rag_app.app_container import AppContainer
from rag_app.models import IngestionMessage

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile = File(...),
    tenant_id: str | None = Form(default=None),
    container: AppContainer = Depends(get_container),
) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="File name is required.")

    content_type = file.content_type or "application/pdf"
    if content_type != "application/pdf" and not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    document_id = str(uuid4())
    payload = await file.read()
    blob_name = container.blob_storage.upload_pdf(
        document_id=document_id,
        filename=file.filename,
        data=payload,
        content_type="application/pdf",
    )

    container.document_status_store.set(document_id, "queued")

    msg = IngestionMessage(document_id=document_id, blob_name=blob_name, tenant_id=tenant_id)
    container.service_bus.enqueue_ingestion(msg)

    return DocumentUploadResponse(document_id=document_id, status="queued")


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
def get_document_status(document_id: str, container: AppContainer = Depends(get_container)) -> DocumentStatusResponse:
    status_obj = container.document_status_store.get(document_id)
    if not status_obj:
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentStatusResponse(document_id=document_id, status=status_obj.status, error=status_obj.error)
