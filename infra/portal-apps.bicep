targetScope = 'resourceGroup'

@description('Azure region of the existing Container Apps environment.')
param location string
param environmentName string
param environmentResourceGroupName string
param frontendName string = 'vibeforge-portal'
param backendName string = 'vibeforge-portal-api'
param frontendIdentityName string = 'vibeforge-portal-frontend'
param backendIdentityName string = 'vibeforge-portal-backend'
param registryName string
param frontendImage string
param backendImage string
param tenantId string
param portalClientId string
param apiClientId string
param pilotGroupId string
param fabricSqlServer string
param fabricSqlCatalog string

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' existing = {
  name: registryName
}

resource environment 'Microsoft.App/managedEnvironments@2025-01-01' existing = {
  name: environmentName
  scope: resourceGroup(environmentResourceGroupName)
}

resource frontendIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: frontendIdentityName
}

resource backendIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: backendIdentityName
}

resource backend 'Microsoft.App/containerApps@2025-01-01' = {
  name: backendName
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${backendIdentity.id}': {}
    }
  }
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        targetPort: 8000
        allowInsecure: false
        transport: 'auto'
      }
      registries: [
        {
          server: registry.properties.loginServer
          identity: backendIdentity.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'api'
          image: backendImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'AZURE_TENANT_ID'
              value: tenantId
            }
            {
              name: 'ENTRA_API_CLIENT_ID'
              value: apiClientId
            }
            {
              name: 'ENTRA_PORTAL_CLIENT_ID'
              value: portalClientId
            }
            {
              name: 'VIBEFORGE_PORTAL_PILOT_GROUP_ID'
              value: pilotGroupId
            }
            {
              name: 'FABRIC_SQL_SERVER'
              value: fabricSqlServer
            }
            {
              name: 'FABRIC_SQL_CATALOG'
              value: fabricSqlCatalog
            }
            {
              name: 'FABRIC_SQL_MANAGED_IDENTITY_CLIENT_ID'
              value: backendIdentity.properties.clientId
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 3
      }
    }
  }
}

resource frontend 'Microsoft.App/containerApps@2025-01-01' = {
  name: frontendName
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${frontendIdentity.id}': {}
    }
  }
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8080
        allowInsecure: false
        transport: 'auto'
      }
      registries: [
        {
          server: registry.properties.loginServer
          identity: frontendIdentity.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'frontend'
          image: frontendImage
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            {
              name: 'API_UPSTREAM'
              value: backend.properties.configuration.ingress.fqdn
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 3
      }
    }
  }
}

output frontendUrl string = 'https://${frontend.properties.configuration.ingress.fqdn}'
output backendInternalFqdn string = backend.properties.configuration.ingress.fqdn
