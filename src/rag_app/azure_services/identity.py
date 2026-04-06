from __future__ import annotations

from typing import Any

from azure.core.credentials import AzureKeyCredential, TokenCredential
from azure.identity import ClientSecretCredential, DefaultAzureCredential

from rag_app.config import Settings


def get_token_credential(settings: Settings) -> TokenCredential:
    """Managed identity / workload identity first, explicit secret fallback for local use."""
    if settings.azure_client_id and settings.azure_client_secret and settings.azure_tenant_id:
        return ClientSecretCredential(
            tenant_id=settings.azure_tenant_id,
            client_id=settings.azure_client_id,
            client_secret=settings.azure_client_secret,
        )

    return DefaultAzureCredential(exclude_interactive_browser_credential=True)


def get_key_credential(key: str | None) -> AzureKeyCredential | None:
    if not key:
        return None
    return AzureKeyCredential(key)


def require_value(name: str, value: str | None) -> str:
    if not value:
        raise ValueError(f"Missing required configuration: {name}")
    return value


def build_blob_account_url(account_name: str) -> str:
    return f"https://{account_name}.blob.core.windows.net"


def build_service_bus_fqdn(namespace: str) -> str:
    return f"{namespace}.servicebus.windows.net"


def to_dict(model: Any) -> dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json")
    raise TypeError("Expected a pydantic model with model_dump")
