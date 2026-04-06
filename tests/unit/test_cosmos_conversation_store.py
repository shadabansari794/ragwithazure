from datetime import datetime, timezone

from rag_app.azure_services.cosmos_conversation_store import build_conversation_item
from rag_app.models import Citation, ConversationFinalRecord


def test_build_conversation_item_shape() -> None:
    record = ConversationFinalRecord(
        id="r1",
        session_id="s1",
        user_query="What is this document?",
        final_answer="This is a policy document.",
        citations=[
            Citation(
                chunk_id="c1",
                source_uri="https://blob/doc.pdf",
                page_number=1,
                snippet="policy starts here",
                score=0.91,
            )
        ],
        retrieved_chunk_ids=["c1"],
        model="gpt-4o-mini",
        created_at=datetime(2026, 3, 29, tzinfo=timezone.utc),
        latency_ms=123,
    )

    item = build_conversation_item(record)

    assert item["id"] == "r1"
    assert item["session_id"] == "s1"
    assert item["retrieved_chunk_ids"] == ["c1"]
    assert item["citations"][0]["chunk_id"] == "c1"
    assert item["created_at"].startswith("2026-03-29")
