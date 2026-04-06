from __future__ import annotations

from rag_app.models import RetrievedChunk


SYSTEM_PROMPT = """You are a grounded assistant. Answer using only provided context.\nIf unsure, say you do not have enough context.\nAlways cite source chunks inline as [n]."""


def build_user_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    context_parts: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"[{idx}] doc={chunk.document_id} page={chunk.page_number} source={chunk.source_uri}\n{chunk.content}"
        )
    context = "\n\n".join(context_parts)
    return f"Question:\n{question}\n\nContext:\n{context}\n\nAnswer with concise citations like [1], [2]."
