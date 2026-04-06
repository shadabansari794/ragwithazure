# Azure PDF RAG (Azure AI Search + Cosmos DB)

End-to-end Azure-native RAG pipeline for PDFs:

- Upload PDFs to Blob Storage.
- Queue async ingestion in Service Bus.
- Extract text (including scanned PDFs) via Document Intelligence.
- Chunk + embed content with Azure OpenAI.
- Store vectors in Azure AI Search.
- Query with hybrid retrieval + semantic rerank.
- Persist final conversation response + citations in Cosmos DB.
- LLM + embeddings are powered by LangChain (`AzureChatOpenAI`, `AzureOpenAIEmbeddings`).

## Architecture

- API: FastAPI (`src/rag_app/main.py`)
- Worker: ingestion runner (`src/rag_app/functions_ingest/worker.py`)
- UI: Streamlit (`src/rag_app/ui_streamlit/app.py`)
- Azure adapters: `src/rag_app/azure_services`
- Core RAG logic: `src/rag_app/rag_core`
- Infrastructure as Code: `infra/bicep`

## Quickstart

1. Create a virtualenv and install dependencies:

```bash
pip install -e ".[dev]"
```

2. Copy `.env.example` to `.env` and fill Azure values.

   For your deployed Azure OpenAI setup, make sure at least these are set:
   - `AZURE_OPENAI_ENDPOINT=https://<your-resource>.cognitiveservices.azure.com/`
   - `AZURE_OPENAI_API_KEY=<your-key>`
   - `AZURE_OPENAI_API_VERSION=2024-12-01-preview`
   - `AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4o-mini`
   - `AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-large`
   - Optional split config if chat/embeddings are in different resources:
   - `AZURE_OPENAI_CHAT_ENDPOINT` / `AZURE_OPENAI_CHAT_API_KEY`
   - `AZURE_OPENAI_EMBEDDING_ENDPOINT` / `AZURE_OPENAI_EMBEDDING_API_KEY`

3. Start API:

```bash
uvicorn rag_app.main:app --reload
```

4. Start worker (poll mode):

```bash
python -m rag_app.functions_ingest.worker
```

5. Start UI:

```bash
streamlit run src/rag_app/ui_streamlit/app.py
```

## API

- `POST /v1/documents/upload`
- `GET /v1/documents/{document_id}/status`
- `POST /v1/chat/query`
- `GET /v1/conversations/{session_id}/finals`

## Notes

- Managed identity is preferred in Azure; API keys are fallback for local dev.
- Cosmos DB stores final answer records only, not full transcripts.
- Azure OpenAI API version default is `2024-12-01-preview` (matches your deployed example style).
