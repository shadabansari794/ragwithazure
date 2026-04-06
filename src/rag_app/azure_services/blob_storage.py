from __future__ import annotations

from azure.storage.blob import BlobServiceClient

from rag_app.azure_services.identity import build_blob_account_url
from rag_app.models import IngestionMessage


class BlobStorageAdapter:
    def __init__(self, client: BlobServiceClient, raw_container: str) -> None:
        self._client = client
        self._container = raw_container

    def ensure_container(self) -> None:
        container_client = self._client.get_container_client(self._container)
        if not container_client.exists():
            container_client.create_container()

    def upload_pdf(self, document_id: str, filename: str, data: bytes, content_type: str = "application/pdf") -> str:
        blob_name = f"{document_id}/{filename}"
        blob = self._client.get_blob_client(container=self._container, blob=blob_name)
        blob.upload_blob(data, overwrite=True, content_type=content_type)
        return blob_name

    def download_blob_bytes(self, blob_name: str) -> bytes:
        blob = self._client.get_blob_client(container=self._container, blob=blob_name)
        return blob.download_blob().readall()

    def build_blob_uri(self, blob_name: str) -> str:
        return f"{self._client.url}/{self._container}/{blob_name}"


def create_blob_storage_adapter(account_name: str, credential: object, raw_container: str) -> BlobStorageAdapter:
    account_url = build_blob_account_url(account_name)
    client = BlobServiceClient(account_url=account_url, credential=credential)
    return BlobStorageAdapter(client=client, raw_container=raw_container)
