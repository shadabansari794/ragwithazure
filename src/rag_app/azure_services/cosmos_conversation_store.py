from __future__ import annotations

from typing import Any

try:
    from azure.cosmos import CosmosClient, PartitionKey

    AZURE_COSMOS_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover
    CosmosClient = Any  # type: ignore[assignment]
    PartitionKey = Any  # type: ignore[assignment]
    AZURE_COSMOS_AVAILABLE = False

from rag_app.models import ConversationFinalRecord


def build_conversation_item(record: ConversationFinalRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "session_id": record.session_id,
        "user_query": record.user_query,
        "final_answer": record.final_answer,
        "citations": [citation.model_dump(mode="json") for citation in record.citations],
        "retrieved_chunk_ids": record.retrieved_chunk_ids,
        "model": record.model,
        "created_at": record.created_at.isoformat(),
        "latency_ms": record.latency_ms,
    }


class CosmosConversationStore:
    def __init__(
        self,
        client: CosmosClient,
        database_name: str,
        container_name: str,
        default_ttl_seconds: int,
    ) -> None:
        self._client = client
        self._database_name = database_name
        self._container_name = container_name
        self._default_ttl_seconds = default_ttl_seconds
        self._container = None

    def ensure_container(self) -> None:
        if not AZURE_COSMOS_AVAILABLE:
            raise RuntimeError("azure-cosmos package is not installed")

        db = self._client.create_database_if_not_exists(id=self._database_name)
        self._container = db.create_container_if_not_exists(
            id=self._container_name,
            partition_key=PartitionKey(path="/session_id"),
            default_ttl=self._default_ttl_seconds,
        )

    @property
    def container(self):
        if self._container is None:
            self.ensure_container()
        return self._container

    def save_final(self, record: ConversationFinalRecord) -> str:
        item = build_conversation_item(record)
        self.container.upsert_item(item)
        return record.id

    def list_session_finals(self, session_id: str, limit: int = 50) -> list[dict[str, Any]]:
        query = (
            "SELECT * FROM c WHERE c.session_id = @session_id "
            "ORDER BY c.created_at DESC OFFSET 0 LIMIT @limit"
        )
        params = [
            {"name": "@session_id", "value": session_id},
            {"name": "@limit", "value": limit},
        ]
        items = self.container.query_items(
            query=query,
            parameters=params,
            partition_key=session_id,
            enable_cross_partition_query=False,
        )
        return list(items)


def create_cosmos_store(
    endpoint: str,
    database_name: str,
    container_name: str,
    default_ttl_seconds: int,
    credential: object,
) -> CosmosConversationStore:
    if not AZURE_COSMOS_AVAILABLE:
        raise RuntimeError("azure-cosmos package is required to create CosmosConversationStore")

    client = CosmosClient(url=endpoint, credential=credential)
    return CosmosConversationStore(
        client=client,
        database_name=database_name,
        container_name=container_name,
        default_ttl_seconds=default_ttl_seconds,
    )
