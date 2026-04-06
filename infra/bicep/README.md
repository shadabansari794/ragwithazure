# Bicep Deployment

Deploy from an Azure-authenticated shell:

```bash
az deployment group create \
  --resource-group <rg-name> \
  --template-file infra/bicep/main.bicep \
  --parameters infra/bicep/main.bicepparam
```

## What this provisions

- Blob Storage + `raw-pdfs` container
- Service Bus + `pdf-ingestion` queue
- Azure AI Search service
- Azure OpenAI account
- Azure Document Intelligence account
- Cosmos DB (NoSQL Serverless) with:
  - SQL database: `ragdb`
  - Container: `conversation_finals` (partition key `/session_id`)
- Key Vault
- Log Analytics + Application Insights
- Container Apps environment + API/Worker/UI apps
- Cosmos data-plane role assignment for API app identity
