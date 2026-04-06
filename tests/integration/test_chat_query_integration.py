from fastapi.testclient import TestClient

from rag_app.config import Settings
from rag_app.models import RetrievedChunk
from rag_app.rag_core.query_service import QueryService


class FakeOpenAI:
    chat_deployment = "gpt-test"

    def embed_texts(self, texts):
        return [[0.1, 0.2] for _ in texts]

    def chat_completion(self, system_prompt, user_prompt, temperature=0.0, max_tokens=800):
        return "answer with citation [1]"


class FakeVectorStore:
    def search(self, question, question_vector, top_k, document_ids=None):
        return [
            RetrievedChunk(
                chunk_id="ck-1",
                document_id="doc-1",
                content="Important section content",
                page_number=4,
                source_uri="https://blob/doc-1.pdf",
                metadata={},
                score=0.99,
            )
        ]


class FakeConversationStore:
    def __init__(self):
        self.saved = []

    def save_final(self, record):
        self.saved.append(record)
        return record.id

    def list_session_finals(self, session_id, limit=50):
        return []


class FakeContainer:
    def __init__(self):
        self.conversation_store = FakeConversationStore()
        self.query_service = QueryService(
            settings=Settings(),
            openai_adapter=FakeOpenAI(),
            vector_store=FakeVectorStore(),
            conversation_store=self.conversation_store,
        )

    def warm_up(self):
        return None


def test_chat_query_persists_exactly_one_final_record() -> None:
    from rag_app.main import create_app

    container = FakeContainer()
    app = create_app(container=container)

    with TestClient(app) as client:
        response = client.post(
            "/v1/chat/query",
            json={"question": "What is in this PDF?", "session_id": "s-123"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"] == "answer with citation [1]"
    assert len(payload["citations"]) == 1
    assert len(container.conversation_store.saved) == 1
    assert payload["conversation_record_id"] == container.conversation_store.saved[0].id
