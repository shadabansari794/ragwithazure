from __future__ import annotations

from rag_app.config import Settings, get_settings
from rag_app.rag_core.ingestion_service import IngestionService
from rag_app.rag_core.query_service import QueryService
from rag_app.rag_core.status_store import DocumentStatusStore


class AppContainer:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

        from rag_app.azure_services.azure_openai import create_azure_openai_adapter
        from rag_app.azure_services.blob_storage import create_blob_storage_adapter
        from rag_app.azure_services.cosmos_conversation_store import create_cosmos_store
        from rag_app.azure_services.document_intelligence import (
            build_document_intelligence_credential,
            create_document_intelligence_adapter,
        )
        from rag_app.azure_services.identity import get_token_credential
        from rag_app.azure_services.service_bus_queue import create_service_bus_adapter
        from rag_app.azure_services.ai_search_vector_store import create_ai_search_vector_store

        token_credential = get_token_credential(self.settings)

        self.blob_storage = create_blob_storage_adapter(
            account_name=self.settings.azure_storage_account,
            credential=token_credential,
            raw_container=self.settings.azure_storage_container_raw,
        )

        self.service_bus = create_service_bus_adapter(
            namespace=self.settings.azure_service_bus_namespace,
            credential=token_credential,
            queue_name=self.settings.azure_service_bus_queue,
        )

        doc_credential = build_document_intelligence_credential(
            api_key=self.settings.azure_document_intelligence_api_key,
            token_credential=token_credential,
        )
        self.document_intelligence = create_document_intelligence_adapter(
            endpoint=self.settings.azure_document_intelligence_endpoint,
            credential=doc_credential,
        )

        self.openai = create_azure_openai_adapter(settings=self.settings, token_credential=token_credential)

        self.vector_store = create_ai_search_vector_store(
            endpoint=self.settings.azure_ai_search_endpoint,
            index_name=self.settings.azure_ai_search_index,
            semantic_config_name=self.settings.azure_ai_search_semantic_config,
            vector_dimensions=self.settings.azure_ai_search_vector_dimensions,
            credential=token_credential,
            api_key=self.settings.azure_ai_search_api_key,
        )

        cosmos_credential: object = self.settings.azure_cosmos_key or token_credential
        self.conversation_store = create_cosmos_store(
            endpoint=self.settings.azure_cosmos_endpoint,
            database_name=self.settings.azure_cosmos_database,
            container_name=self.settings.azure_cosmos_container,
            default_ttl_seconds=self.settings.azure_cosmos_default_ttl_seconds,
            credential=cosmos_credential,
        )

        self.document_status_store = DocumentStatusStore()

        self.ingestion_service = IngestionService(
            settings=self.settings,
            blob_storage=self.blob_storage,
            doc_intelligence=self.document_intelligence,
            openai_adapter=self.openai,
            vector_store=self.vector_store,
            status_store=self.document_status_store,
        )

        self.query_service = QueryService(
            settings=self.settings,
            openai_adapter=self.openai,
            vector_store=self.vector_store,
            conversation_store=self.conversation_store,
        )

    def warm_up(self) -> None:
        self.blob_storage.ensure_container()
        self.vector_store.ensure_index()
        self.conversation_store.ensure_container()
