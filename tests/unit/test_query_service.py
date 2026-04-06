from rag_app.config import Settings
from rag_app.models import RetrievedChunk
from rag_app.rag_core.query_service import QueryService


class FakeOpenAI:
    chat_deployment = "gpt-test"

    def embed_texts(self, texts):
        return [[0.2, 0.3] for _ in texts]

    def chat_completion(self, system_prompt, user_prompt, temperature=0.0, max_tokens=800):
        return "Grounded answer [1]"


class FakeVectorStore:
    def search(self, question, question_vector, top_k, document_ids=None):
        return [
            RetrievedChunk(
                chunk_id="chunk-1",
                document_id="doc-1",
                content="This is source content.",
                page_number=3,
                source_uri="https://blob/doc-1.pdf",
                metadata={},
                score=1.0,
            )
        ]


class FakeConversationStore:
    def __init__(self):
        self.saved = []

    def save_final(self, record):
        self.saved.append(record)
        return record.id


def test_query_service_builds_citations_and_saves_record() -> None:
    store = FakeConversationStore()
    service = QueryService(
        settings=Settings(),
        openai_adapter=FakeOpenAI(),
        vector_store=FakeVectorStore(),
        conversation_store=store,
    )

    result = service.answer_query(question="What does it say?", session_id="session-1")

    assert result.answer == "Grounded answer [1]"
    assert len(result.citations) == 1
    assert result.citations[0].chunk_id == "chunk-1"
    assert len(store.saved) == 1
    assert store.saved[0].session_id == "session-1"
