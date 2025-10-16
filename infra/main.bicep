@description('The name of the MCPHub application')
param appName string = 'mcphub'

@description('The location for all resources')
param location string = resourceGroup().location

@description('The environment (dev, staging, prod)')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('The SKU for the App Service Plan')
@allowed(['B1', 'B2', 'S1', 'S2', 'P1v3', 'P2v3'])
param appServicePlanSku string = 'B1'

@description('The SKU for the MariaDB server')
@allowed(['B_Gen5_1', 'B_Gen5_2', 'GP_Gen5_2', 'GP_Gen5_4'])
param databaseSku string = 'B_Gen5_1'

@description('MariaDB administrator login name')
param databaseAdminLogin string = 'mcphubadmin'

@description('MariaDB administrator password')
@secure()
param databaseAdminPassword string

@description('Allowed IP ranges for database access (CIDR format)')
param allowedIpRanges array = []

// Variables
var resourcePrefix = '${appName}-${environment}'
var tags = {
  Application: appName
  Environment: environment
  ManagedBy: 'Bicep'
}

// Key Vault for secure configuration
resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: '${resourcePrefix}-kv'
  location: location
  tags: tags
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: tenant().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    enablePurgeProtection: false
    accessPolicies: []
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
}

// MariaDB Database Server
resource databaseServer 'Microsoft.DBforMariaDB/servers@2018-06-01' = {
  name: '${resourcePrefix}-db'
  location: location
  tags: tags
  sku: {
    name: databaseSku
    tier: startsWith(databaseSku, 'B_') ? 'Basic' : (startsWith(databaseSku, 'GP_') ? 'GeneralPurpose' : 'MemoryOptimized')
    capacity: int(last(split(databaseSku, '_')))
    family: contains(databaseSku, 'Gen5') ? 'Gen5' : 'Gen4'
  }
  properties: {
    administratorLogin: databaseAdminLogin
    administratorLoginPassword: databaseAdminPassword
    version: '10.3'
    sslEnforcement: 'Enabled'
    minimalTlsVersion: 'TLS1_2'
    storageProfile: {
      storageMB: 51200
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
      storageAutogrow: 'Enabled'
    }
    createMode: 'Default'
  }
}

// Database firewall rules
resource databaseFirewallRuleAzure 'Microsoft.DBforMariaDB/servers/firewallRules@2018-06-01' = {
  parent: databaseServer
  name: 'AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource databaseFirewallRules 'Microsoft.DBforMariaDB/servers/firewallRules@2018-06-01' = [for (ipRange, i) in allowedIpRanges: {
  parent: databaseServer
  name: 'AllowedRange${i}'
  properties: {
    startIpAddress: split(ipRange, '/')[0]
    endIpAddress: split(ipRange, '/')[0]
  }
}]

// MCPHub Database
resource database 'Microsoft.DBforMariaDB/servers/databases@2018-06-01' = {
  parent: databaseServer
  name: 'mcphub'
  properties: {
    charset: 'utf8mb4'
    collation: 'utf8mb4_unicode_ci'
  }
}

// App Service Plan
resource appServicePlan 'Microsoft.Web/serverfarms@2023-01-01' = {
  name: '${resourcePrefix}-asp'
  location: location
  tags: tags
  sku: {
    name: appServicePlanSku
    tier: startsWith(appServicePlanSku, 'B') ? 'Basic' : (startsWith(appServicePlanSku, 'S') ? 'Standard' : 'PremiumV3')
  }
  kind: 'linux'
  properties: {
    reserved: true
  }
}

// Application Insights
resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${resourcePrefix}-ai'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    Request_Source: 'rest'
  }
}

// Log Analytics Workspace for Application Insights
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${resourcePrefix}-law'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

// Storage Account for file MCP servers and logs
resource storageAccount 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: replace('${resourcePrefix}storage', '-', '')
  location: location
  tags: tags
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    accessTier: 'Hot'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: true
    encryption: {
      services: {
        blob: {
          enabled: true
        }
        file: {
          enabled: true
        }
      }
      keySource: 'Microsoft.Storage'
    }
    networkAcls: {
      defaultAction: 'Allow'
    }
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
  }
}

// Blob container for file storage
resource blobContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-01-01' = {
  name: '${storageAccount.name}/default/mcpfiles'
  properties: {
    publicAccess: 'None'
  }
}

// Web App (Backend)
resource webApp 'Microsoft.Web/sites@2023-01-01' = {
  name: '${resourcePrefix}-backend'
  location: location
  tags: tags
  kind: 'app,linux,container'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    serverFarmId: appServicePlan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'DOCKER|mcr.microsoft.com/appsvc/python:3.11'
      alwaysOn: true
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      appSettings: [
        {
          name: 'WEBSITES_ENABLE_APP_SERVICE_STORAGE'
          value: 'false'
        }
        {
          name: 'FLASK_ENV'
          value: environment
        }
        {
          name: 'DATABASE_URL'
          // NOTE: Embedding the administrator password directly is acceptable for PoC but should
          // be replaced by a Key Vault reference in production, e.g.:
          // value: '@Microsoft.KeyVault(SecretUri=${databasePasswordSecret.properties.secretUriWithVersion})'
          // Corrected connection string format: mysql+pymysql://user:password@host:port/db
          value: 'mysql+pymysql://${databaseAdminLogin}:${databaseAdminPassword}@${databaseServer.properties.fullyQualifiedDomainName}:3306/mcphub'
        }
        {
          name: 'AZURE_KEY_VAULT_URL'
          value: keyVault.properties.vaultUri
        }
        {
          name: 'AZURE_MANAGED_IDENTITY_CLIENT_ID'
          value: webApp.identity.principalId
        }
        {
          name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
          value: appInsights.properties.ConnectionString
        }
        {
          name: 'CORS_ORIGINS'
          value: 'https://${resourcePrefix}-frontend.azurewebsites.net'
        }
        {
          name: 'ENABLE_METRICS'
          value: 'true'
        }
        {
          name: 'ENABLE_TRACING'
          value: 'true'
        }
      ]
    }
  }
}

// Frontend Web App (OpenMcpUI)
resource frontendWebApp 'Microsoft.Web/sites@2023-01-01' = {
  name: '${resourcePrefix}-frontend'
  location: location
  tags: tags
  kind: 'app,linux'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    serverFarmId: appServicePlan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'NODE|18-lts'
      alwaysOn: true
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      appSettings: [
        {
          name: 'REACT_APP_API_BASE_URL'
          value: 'https://${webApp.properties.defaultHostName}/api/v1'
        }
        {
          name: 'NODE_ENV'
          value: 'production'
        }
      ]
    }
  }
}

// Key Vault access policy for Web App
resource keyVaultAccessPolicy 'Microsoft.KeyVault/vaults/accessPolicies@2023-07-01' = {
  name: 'add'
  parent: keyVault
  properties: {
    accessPolicies: [
      {
        tenantId: tenant().tenantId
        objectId: webApp.identity.principalId
        permissions: {
          secrets: ['get', 'list']
        }
      }
    ]
  }
}

// Store database password in Key Vault
resource databasePasswordSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'database-password'
  properties: {
    value: databaseAdminPassword
    attributes: {
      enabled: true
    }
  }
}

// Store Flask secret key in Key Vault
resource flaskSecretKeySecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'flask-secret-key'
  properties: {
    value: uniqueString(resourceGroup().id, appName, environment)
    attributes: {
      enabled: true
    }
  }
}

// Role assignment for Web App to access Storage Account
resource storageRoleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storageAccount.id, webApp.id, 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
  scope: storageAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe') // Storage Blob Data Contributor
    principalId: webApp.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

// Outputs
output webAppUrl string = 'https://${webApp.properties.defaultHostName}'
output frontendUrl string = 'https://${frontendWebApp.properties.defaultHostName}'
output databaseServerName string = databaseServer.properties.fullyQualifiedDomainName
output keyVaultUrl string = keyVault.properties.vaultUri
output storageAccountName string = storageAccount.name
output applicationInsightsName string = appInsights.name