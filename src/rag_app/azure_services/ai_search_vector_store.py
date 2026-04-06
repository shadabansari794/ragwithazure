from __future__ import annotations

import json
from typing import Any

try:
    from azure.core.credentials import AzureKeyCredential
    from azure.search.documents import SearchClient
    from azure.search.documents.indexes import SearchIndexClient
    from azure.search.documents.indexes.models import (
        HnswAlgorithmConfiguration,
        SearchField,
        SearchFieldDataType,
        SearchIndex,
        SearchableField,
        SemanticConfiguration,
        SemanticField,
        SemanticPrioritizedFields,
        SemanticSearch,
        SimpleField,
        VectorSearch,
        VectorSearchProfile,
    )
    from azure.search.documents.models import QueryType, VectorizedQuery

    AZURE_SEARCH_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover - exercised in minimal local envs
    AzureKeyCredential = Any  # type: ignore[assignment]
    SearchClient = Any  # type: ignore[assignment]
    SearchIndexClient = Any  # type: ignore[assignment]
    QueryType = Any  # type: ignore[assignment]
    VectorizedQuery = Any  # type: ignore[assignment]
    HnswAlgorithmConfiguration = Any  # type: ignore[assignment]
    SearchField = Any  # type: ignore[assignment]
    SearchFieldDataType = Any  # type: ignore[assignment]
    SearchIndex = Any  # type: ignore[assignment]
    SearchableField = Any  # type: ignore[assignment]
    SemanticConfiguration = Any  # type: ignore[assignment]
    SemanticField = Any  # type: ignore[assignment]
    SemanticPrioritizedFields = Any  # type: ignore[assignment]
    SemanticSearch = Any  # type: ignore[assignment]
    SimpleField = Any  # type: ignore[assignment]
    VectorSearch = Any  # type: ignore[assignment]
    VectorSearchProfile = Any  # type: ignore[assignment]
    AZURE_SEARCH_AVAILABLE = False

from rag_app.models import IndexedChunk, RetrievedChunk


def build_search_document(chunk: IndexedChunk) -> dict[str, Any]:
    return {
        "chunk_id": chunk.chunk_id,
        "document_id": chunk.document_id,
        "content": chunk.content,
        "content_vector": chunk.content_vector,
        "page_number": chunk.page_number,
        "source_uri": chunk.source_uri,
        "metadata": json.dumps(chunk.metadata, ensure_ascii=True),
    }


def map_search_result_to_chunk(result: dict[str, Any]) -> RetrievedChunk:
    raw_metadata = result.get("metadata") or "{}"
    metadata = json.loads(raw_metadata) if isinstance(raw_metadata, str) else raw_metadata
    return RetrievedChunk(
        chunk_id=result["chunk_id"],
        document_id=result["document_id"],
        content=result.get("content", ""),
        page_number=int(result.get("page_number", 0)),
        source_uri=result.get("source_uri", ""),
        metadata=metadata,
        score=result.get("@search.score"),
    )


class AzureAISearchVectorStore:
    def __init__(
        self,
        search_client: SearchClient,
        index_client: SearchIndexClient,
        index_name: str,
        semantic_config_name: str,
        vector_dimensions: int,
    ) -> None:
        self._search_client = search_client
        self._index_client = index_client
        self._index_name = index_name
        self._semantic_config_name = semantic_config_name
        self._vector_dimensions = vector_dimensions

    def ensure_index(self) -> None:
        if not AZURE_SEARCH_AVAILABLE:
            raise RuntimeError("azure-search-documents package is not installed")

        existing_names = {name.lower() for name in self._index_client.list_index_names()}
        if self._index_name.lower() in existing_names:
            return

        index = SearchIndex(
            name=self._index_name,
            fields=[
                SimpleField(name="chunk_id", type=SearchFieldDataType.String, key=True, filterable=True),
                SimpleField(name="document_id", type=SearchFieldDataType.String, filterable=True, facetable=True),
                SearchableField(name="content", type=SearchFieldDataType.String),
                SearchField(
                    name="content_vector",
                    type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    vector_search_dimensions=self._vector_dimensions,
                    vector_search_profile_name="rag-vector-profile",
                ),
                SimpleField(name="page_number", type=SearchFieldDataType.Int32, filterable=True, sortable=True),
                SimpleField(name="source_uri", type=SearchFieldDataType.String, filterable=True),
                SearchableField(name="metadata", type=SearchFieldDataType.String),
            ],
            vector_search=VectorSearch(
                algorithms=[HnswAlgorithmConfiguration(name="rag-hnsw")],
                profiles=[
                    VectorSearchProfile(
                        name="rag-vector-profile",
                        algorithm_configuration_name="rag-hnsw",
                    )
                ],
            ),
            semantic_search=SemanticSearch(
                configurations=[
                    SemanticConfiguration(
                        name=self._semantic_config_name,
                        prioritized_fields=SemanticPrioritizedFields(
                            title_field=None,
                            content_fields=[SemanticField(field_name="content")],
                            keywords_fields=[SemanticField(field_name="metadata")],
                        ),
                    )
                ]
            ),
        )
        self._index_client.create_index(index)

    def upsert_chunks(self, chunks: list[IndexedChunk]) -> None:
        if not chunks:
            return
        docs = [build_search_document(chunk) for chunk in chunks]
        self._search_client.merge_or_upload_documents(documents=docs)

    def search(
        self,
        question: str,
        question_vector: list[float],
        top_k: int = 8,
        document_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        if not AZURE_SEARCH_AVAILABLE:
            raise RuntimeError("azure-search-documents package is not installed")

        vector_query = VectorizedQuery(vector=question_vector, k_nearest_neighbors=top_k, fields="content_vector")
        search_filter = None
        if document_ids:
            escaped = [doc_id.replace("'", "''") for doc_id in document_ids]
            filters = [f"document_id eq '{doc_id}'" for doc_id in escaped]
            search_filter = " or ".join(filters)

        results = self._search_client.search(
            search_text=question,
            vector_queries=[vector_query],
            top=top_k,
            query_type=QueryType.SEMANTIC,
            semantic_configuration_name=self._semantic_config_name,
            filter=search_filter,
        )
        return [map_search_result_to_chunk(item) for item in results]


def create_ai_search_vector_store(
    endpoint: str,
    index_name: str,
    semantic_config_name: str,
    vector_dimensions: int,
    credential: object,
    api_key: str | None = None,
) -> AzureAISearchVectorStore:
    """
    Creates an instance of AzureAISearchVectorStore.

    Args:
        endpoint (str): The endpoint of the Azure Search service.
        index_name (str): The name of the index to use.
        semantic_config_name (str): The name of the semantic configuration to use.
        vector_dimensions (int): The number of dimensions of the vectors in the index.
        credential (object): The credential to use for authentication.
        api_key (str, optional): The API key to use for authentication. Defaults to None.

    Returns:
        AzureAISearchVectorStore: An instance of AzureAISearchVectorStore.

    Raises:
        RuntimeError: If the azure-search-documents package is not installed.
    """
    
    if not AZURE_SEARCH_AVAILABLE:
        raise RuntimeError("azure-search-documents package is required to create AzureAISearchVectorStore")

    auth = AzureKeyCredential(api_key) if api_key else credential
    search_client = SearchClient(endpoint=endpoint, index_name=index_name, credential=auth)
    index_client = SearchIndexClient(endpoint=endpoint, credential=auth)
    return AzureAISearchVectorStore(
        search_client=search_client,
        index_client=index_client,
        index_name=index_name,
        semantic_config_name=semantic_config_name,
        vector_dimensions=vector_dimensions,
    ) 
