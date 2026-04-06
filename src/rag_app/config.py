from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["local", "dev", "staging", "prod"] = "local"
    app_name: str = "azure-pdf-rag"
    api_prefix: str = "/v1"

    azure_tenant_id: str | None = None
    azure_client_id: str | None = None
    azure_client_secret: str | None = None

    azure_storage_account: str = ""
    azure_storage_container_raw: str = "raw-pdfs"

    azure_service_bus_namespace: str = ""
    azure_service_bus_queue: str = "pdf-ingestion"

    azure_document_intelligence_endpoint: str = ""
    azure_document_intelligence_api_key: str | None = None

    azure_ai_search_endpoint: str = ""
    azure_ai_search_index: str = "pdf-chunks"
    azure_ai_search_api_key: str | None = None
    azure_ai_search_semantic_config: str = "default-semantic-config"
    azure_ai_search_vector_dimensions: int = 3072

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str | None = None
    azure_openai_chat_endpoint: str | None = None
    azure_openai_chat_api_key: str | None = None
    azure_openai_embedding_endpoint: str | None = None
    azure_openai_embedding_api_key: str | None = None
    azure_openai_api_version: str = "2024-12-01-preview"
    azure_openai_chat_deployment: str = "gpt-4o-mini"
    azure_openai_embedding_deployment: str = "text-embedding-3-large"

    azure_cosmos_endpoint: str = ""
    azure_cosmos_key: str | None = None
    azure_cosmos_database: str = "ragdb"
    azure_cosmos_container: str = "conversation_finals"
    azure_cosmos_default_ttl_seconds: int = Field(default=7_776_000, ge=-1)

    rag_chunk_size_tokens: int = Field(default=800, ge=100)
    rag_chunk_overlap_tokens: int = Field(default=120, ge=0)
    rag_top_k: int = Field(default=8, ge=1, le=50)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
