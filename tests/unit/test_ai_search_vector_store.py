from rag_app.azure_services.ai_search_vector_store import build_search_document, map_search_result_to_chunk
from rag_app.models import IndexedChunk


def test_build_search_document_serializes_metadata_json() -> None:
    chunk = IndexedChunk(
        chunk_id="c1",
        document_id="d1",
        content="hello world",
        content_vector=[0.1, 0.2],
        page_number=2,
        source_uri="https://example/doc.pdf",
        metadata={"blob_name": "d1/doc.pdf"},
    )

    doc = build_search_document(chunk)

    assert doc["chunk_id"] == "c1"
    assert doc["document_id"] == "d1"
    assert doc["metadata"] == '{"blob_name": "d1/doc.pdf"}'


def test_map_search_result_to_chunk_parses_metadata_json() -> None:
    result = {
        "chunk_id": "c2",
        "document_id": "d2",
        "content": "chunk text",
        "page_number": 5,
        "source_uri": "https://example/2.pdf",
        "metadata": '{"k": "v"}',
        "@search.score": 1.23,
    }

    chunk = map_search_result_to_chunk(result)

    assert chunk.chunk_id == "c2"
    assert chunk.page_number == 5
    assert chunk.metadata == {"k": "v"}
    assert chunk.score == 1.23
