from __future__ import annotations

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential

from rag_app.models import PageText


class DocumentIntelligenceAdapter:
    def __init__(self, client: DocumentIntelligenceClient) -> None:
        self._client = client

    def extract_pages(self, pdf_bytes: bytes) -> list[PageText]:
        poller = self._client.begin_analyze_document(model_id="prebuilt-read", body=pdf_bytes)
        result = poller.result()
        pages: list[PageText] = []
        for page in result.pages:
            lines = [line.content for line in (page.lines or [])]
            pages.append(PageText(page_number=page.page_number, text="\n".join(lines)))
        return pages


def create_document_intelligence_adapter(endpoint: str, credential: object) -> DocumentIntelligenceAdapter:
    client = DocumentIntelligenceClient(endpoint=endpoint, credential=credential)
    return DocumentIntelligenceAdapter(client=client)


def build_document_intelligence_credential(api_key: str | None, token_credential: object) -> object:
    if api_key:
        return AzureKeyCredential(api_key)
    return token_credential
