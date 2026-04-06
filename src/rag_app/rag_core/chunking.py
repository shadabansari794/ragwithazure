from __future__ import annotations

from rag_app.models import PageText


def _word_tokens(text: str) -> list[str]:
    return text.split()


def chunk_pages(
    pages: list[PageText],
    chunk_size_tokens: int,
    overlap_tokens: int,
) -> list[tuple[int, str]]:
    """Return list of tuples: (page_number, chunk_text)."""
    chunks: list[tuple[int, str]] = []
    step = max(1, chunk_size_tokens - overlap_tokens)

    for page in pages:
        tokens = _word_tokens(page.text)
        if not tokens:
            continue
        for start in range(0, len(tokens), step):
            end = start + chunk_size_tokens
            part = tokens[start:end]
            if not part:
                continue
            chunks.append((page.page_number, " ".join(part)))
            if end >= len(tokens):
                break
    return chunks
