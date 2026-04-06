from __future__ import annotations

from typing import Sequence

from azure.identity import get_bearer_token_provider
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings

from rag_app.config import Settings


class AzureOpenAIAdapter:
    def __init__(
        self,
        chat_llm: AzureChatOpenAI,
        embeddings: AzureOpenAIEmbeddings,
        chat_deployment: str,
    ) -> None:
        self._chat_llm = chat_llm
        self._embeddings = embeddings
        self._chat_deployment = chat_deployment

    @property
    def chat_deployment(self) -> str:
        return self._chat_deployment

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        return self._embeddings.embed_documents(list(texts))

    def chat_completion(self, system_prompt: str, user_prompt: str, temperature: float = 0.0, max_tokens: int = 800) -> str:
        bind_kwargs: dict[str, object] = {"temperature": temperature}
        if max_tokens:
            bind_kwargs["max_completion_tokens"] = max_tokens

        llm = self._chat_llm.bind(**bind_kwargs)
        response = llm.invoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]
        )
        if isinstance(response.content, str):
            return response.content
        if isinstance(response.content, list):
            parts = [part.get("text", "") for part in response.content if isinstance(part, dict)]
            return "".join(parts)
        return ""


def _build_auth_kwargs(api_key: str | None, token_credential: object) -> dict[str, object]:
    if api_key:
        return {"openai_api_key": api_key}
    token_provider = get_bearer_token_provider(token_credential, "https://cognitiveservices.azure.com/.default")
    return {"azure_ad_token_provider": token_provider}


def create_azure_openai_adapter(settings: Settings, token_credential: object) -> AzureOpenAIAdapter:
    chat_endpoint = settings.azure_openai_chat_endpoint or settings.azure_openai_endpoint
    embedding_endpoint = settings.azure_openai_embedding_endpoint or settings.azure_openai_endpoint

    chat_api_key = settings.azure_openai_chat_api_key or settings.azure_openai_api_key
    embedding_api_key = settings.azure_openai_embedding_api_key or settings.azure_openai_api_key

    if not chat_endpoint:
        raise ValueError("Missing Azure OpenAI chat endpoint configuration")
    if not embedding_endpoint:
        raise ValueError("Missing Azure OpenAI embedding endpoint configuration")

    chat_llm = AzureChatOpenAI(
        deployment_name=settings.azure_openai_chat_deployment,
        azure_endpoint=chat_endpoint,
        openai_api_version=settings.azure_openai_api_version,
        temperature=0.0,
        **_build_auth_kwargs(chat_api_key, token_credential),
    )
    embeddings = AzureOpenAIEmbeddings(
        deployment=settings.azure_openai_embedding_deployment,
        model=settings.azure_openai_embedding_deployment,
        azure_endpoint=embedding_endpoint,
        openai_api_version=settings.azure_openai_api_version,
        **_build_auth_kwargs(embedding_api_key, token_credential),
    )

    return AzureOpenAIAdapter(
        chat_llm=chat_llm,
        embeddings=embeddings,
        chat_deployment=settings.azure_openai_chat_deployment,
    )
