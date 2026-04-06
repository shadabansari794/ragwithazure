using './main.bicep'

param prefix = 'ragpdf'
param location = 'eastus2'

param apiImage = 'myregistry.azurecr.io/azure-pdf-rag-api:latest'
param workerImage = 'myregistry.azurecr.io/azure-pdf-rag-worker:latest'
param uiImage = 'myregistry.azurecr.io/azure-pdf-rag-ui:latest'

param serviceBusQueueName = 'pdf-ingestion'
param searchIndexName = 'pdf-chunks'
param cosmosDatabaseName = 'ragdb'
param cosmosContainerName = 'conversation_finals'
param cosmosDefaultTtl = 7776000
