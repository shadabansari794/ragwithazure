@description('Name prefix for resources. Must be lowercase alphanumeric.')
param prefix string = 'ragpdf'

@description('Deployment location')
param location string = resourceGroup().location

@description('Container image for API service')
param apiImage string

@description('Container image for ingestion worker service')
param workerImage string

@description('Container image for Streamlit UI service')
param uiImage string

@description('Queue name for ingestion jobs')
param serviceBusQueueName string = 'pdf-ingestion'

@description('Search index name used by the app')
param searchIndexName string = 'pdf-chunks'

@description('Cosmos SQL database name')
param cosmosDatabaseName string = 'ragdb'

@description('Cosmos container name for final conversation records')
param cosmosContainerName string = 'conversation_finals'

@description('TTL for final conversations in seconds. -1 disables TTL.')
param cosmosDefaultTtl int = 7776000

var suffix = toLower(substring(uniqueString(resourceGroup().id), 0, 6))
var storageName = toLower(substring('${prefix}st${suffix}', 0, 24))
var serviceBusName = toLower(substring('${prefix}sb${suffix}', 0, 50))
var searchName = toLower(substring('${prefix}srch${suffix}', 0, 60))
var openAIName = toLower(substring('${prefix}openai${suffix}', 0, 24))
var docIntelName = toLower(substring('${prefix}docint${suffix}', 0, 24))
var cosmosName = toLower(substring('${prefix}cosmos${suffix}', 0, 44))
var keyVaultName = toLower(substring('${prefix}kv${suffix}', 0, 24))
var workspaceName = '${prefix}-law-${suffix}'
var appInsightsName = '${prefix}-appi-${suffix}'
var managedEnvName = '${prefix}-cae-${suffix}'
var apiAppName = '${prefix}-api-${suffix}'
var workerAppName = '${prefix}-worker-${suffix}'
var uiAppName = '${prefix}-ui-${suffix}'

resource logWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: workspaceName
  location: location
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    features: {
      searchVersion: 1
    }
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logWorkspace.id
    IngestionMode: 'LogAnalytics'
  }
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }
}

resource rawContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  name: '${storage.name}/default/raw-pdfs'
  properties: {
    publicAccess: 'None'
  }
}

resource serviceBus 'Microsoft.ServiceBus/namespaces@2022-10-01-preview' = {
  name: serviceBusName
  location: location
  sku: {
    name: 'Standard'
    tier: 'Standard'
  }
  properties: {
    minimumTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
  }
}

resource ingestionQueue 'Microsoft.ServiceBus/namespaces/queues@2022-10-01-preview' = {
  name: '${serviceBus.name}/${serviceBusQueueName}'
  properties: {
    lockDuration: 'PT5M'
    maxDeliveryCount: 10
    deadLetteringOnMessageExpiration: true
    defaultMessageTimeToLive: 'P7D'
  }
}

resource aiSearch 'Microsoft.Search/searchServices@2023-11-01' = {
  name: searchName
  location: location
  sku: {
    name: 'basic'
  }
  properties: {
    hostingMode: 'default'
    publicNetworkAccess: 'enabled'
    semanticSearch: 'standard'
    replicaCount: 1
    partitionCount: 1
  }
}

resource openAI 'Microsoft.CognitiveServices/accounts@2023-10-01-preview' = {
  name: openAIName
  location: location
  sku: {
    name: 'S0'
  }
  kind: 'OpenAI'
  properties: {
    publicNetworkAccess: 'Enabled'
    customSubDomainName: openAIName
  }
}

resource docIntel 'Microsoft.CognitiveServices/accounts@2023-10-01-preview' = {
  name: docIntelName
  location: location
  sku: {
    name: 'S0'
  }
  kind: 'FormRecognizer'
  properties: {
    publicNetworkAccess: 'Enabled'
    customSubDomainName: docIntelName
  }
}

resource cosmos 'Microsoft.DocumentDB/databaseAccounts@2024-05-15' = {
  name: cosmosName
  location: location
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    publicNetworkAccess: 'Enabled'
    enableFreeTier: false
    locations: [
      {
        locationName: location
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
    capabilities: [
      {
        name: 'EnableServerless'
      }
    ]
    disableLocalAuth: false
  }
}

resource cosmosDb 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2024-05-15' = {
  parent: cosmos
  name: cosmosDatabaseName
  properties: {
    resource: {
      id: cosmosDatabaseName
    }
  }
}

resource conversationContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-05-15' = {
  parent: cosmosDb
  name: cosmosContainerName
  properties: {
    resource: {
      id: cosmosContainerName
      partitionKey: {
        paths: [
          '/session_id'
        ]
        kind: 'Hash'
      }
      defaultTtl: cosmosDefaultTtl
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  properties: {
    tenantId: tenant().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enabledForTemplateDeployment: true
    publicNetworkAccess: 'Enabled'
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
  }
}

resource containerEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: managedEnvName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logWorkspace.properties.customerId
        sharedKey: listKeys(logWorkspace.id, '2023-09-01').primarySharedKey
      }
    }
  }
}

resource apiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: apiAppName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8000
      }
    }
    template: {
      containers: [
        {
          name: 'api'
          image: apiImage
          env: [
            { name: 'APP_ENV'; value: 'prod' }
            { name: 'AZURE_STORAGE_ACCOUNT'; value: storage.name }
            { name: 'AZURE_STORAGE_CONTAINER_RAW'; value: 'raw-pdfs' }
            { name: 'AZURE_SERVICE_BUS_NAMESPACE'; value: serviceBus.name }
            { name: 'AZURE_SERVICE_BUS_QUEUE'; value: serviceBusQueueName }
            { name: 'AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT'; value: docIntel.properties.endpoint }
            { name: 'AZURE_AI_SEARCH_ENDPOINT'; value: 'https://${aiSearch.name}.search.windows.net' }
            { name: 'AZURE_AI_SEARCH_INDEX'; value: searchIndexName }
            { name: 'AZURE_OPENAI_ENDPOINT'; value: openAI.properties.endpoint }
            { name: 'AZURE_OPENAI_API_VERSION'; value: '2024-12-01-preview' }
            { name: 'AZURE_OPENAI_CHAT_DEPLOYMENT'; value: 'gpt-4o-mini' }
            { name: 'AZURE_OPENAI_EMBEDDING_DEPLOYMENT'; value: 'text-embedding-3-large' }
            { name: 'AZURE_COSMOS_ENDPOINT'; value: cosmos.properties.documentEndpoint }
            { name: 'AZURE_COSMOS_DATABASE'; value: cosmosDatabaseName }
            { name: 'AZURE_COSMOS_CONTAINER'; value: cosmosContainerName }
            { name: 'AZURE_COSMOS_DEFAULT_TTL_SECONDS'; value: string(cosmosDefaultTtl) }
            { name: 'AZURE_AI_SEARCH_SEMANTIC_CONFIG'; value: 'default-semantic-config' }
            { name: 'AZURE_AI_SEARCH_VECTOR_DIMENSIONS'; value: '3072' }
            { name: 'RAG_TOP_K'; value: '8' }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 3
      }
    }
  }
}

resource workerApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: workerAppName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {}
    template: {
      containers: [
        {
          name: 'worker'
          image: workerImage
          env: [
            { name: 'APP_ENV'; value: 'prod' }
            { name: 'AZURE_STORAGE_ACCOUNT'; value: storage.name }
            { name: 'AZURE_STORAGE_CONTAINER_RAW'; value: 'raw-pdfs' }
            { name: 'AZURE_SERVICE_BUS_NAMESPACE'; value: serviceBus.name }
            { name: 'AZURE_SERVICE_BUS_QUEUE'; value: serviceBusQueueName }
            { name: 'AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT'; value: docIntel.properties.endpoint }
            { name: 'AZURE_AI_SEARCH_ENDPOINT'; value: 'https://${aiSearch.name}.search.windows.net' }
            { name: 'AZURE_AI_SEARCH_INDEX'; value: searchIndexName }
            { name: 'AZURE_OPENAI_ENDPOINT'; value: openAI.properties.endpoint }
            { name: 'AZURE_OPENAI_API_VERSION'; value: '2024-12-01-preview' }
            { name: 'AZURE_OPENAI_CHAT_DEPLOYMENT'; value: 'gpt-4o-mini' }
            { name: 'AZURE_OPENAI_EMBEDDING_DEPLOYMENT'; value: 'text-embedding-3-large' }
            { name: 'AZURE_AI_SEARCH_SEMANTIC_CONFIG'; value: 'default-semantic-config' }
            { name: 'AZURE_AI_SEARCH_VECTOR_DIMENSIONS'; value: '3072' }
            { name: 'RAG_TOP_K'; value: '8' }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 3
      }
    }
  }
}

resource uiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: uiAppName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8501
      }
    }
    template: {
      containers: [
        {
          name: 'ui'
          image: uiImage
          env: [
            { name: 'API_BASE_URL'; value: 'https://${apiApp.properties.configuration.ingress.fqdn}/v1' }
          ]
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 2
      }
    }
  }
}

resource cosmosDataContributorDef 'Microsoft.DocumentDB/databaseAccounts/sqlRoleDefinitions@2024-05-15' existing = {
  name: '${cosmos.name}/00000000-0000-0000-0000-000000000002'
}

resource apiCosmosDataContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-05-15' = {
  name: '${cosmos.name}/${guid(cosmos.id, apiApp.identity.principalId, 'cosmos-data-contributor')}'
  properties: {
    roleDefinitionId: cosmosDataContributorDef.id
    principalId: apiApp.identity.principalId
    scope: cosmos.id
  }
}

resource storageBlobDataContributorRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, apiApp.identity.principalId, 'blob-data-contributor-api')
  scope: storage
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
    principalId: apiApp.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource storageBlobDataContributorRoleWorker 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, workerApp.identity.principalId, 'blob-data-contributor-worker')
  scope: storage
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
    principalId: workerApp.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

output apiUrl string = 'https://${apiApp.properties.configuration.ingress.fqdn}'
output uiUrl string = 'https://${uiApp.properties.configuration.ingress.fqdn}'
output storageAccountName string = storage.name
output serviceBusNamespace string = serviceBus.name
output searchServiceName string = aiSearch.name
output cosmosAccountName string = cosmos.name
output cosmosDatabase string = cosmosDatabaseName
output cosmosContainer string = cosmosContainerName
output keyVaultName string = keyVault.name

