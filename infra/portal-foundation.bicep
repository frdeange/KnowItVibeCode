targetScope = 'resourceGroup'

param location string = resourceGroup().location
param registryName string
param frontendIdentityName string = 'vibeforge-portal-frontend'
param backendIdentityName string = 'vibeforge-portal-backend'
param frontendRepository string = 'vibeforge-portal'
param backendRepository string = 'vibeforge-portal-api'

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' existing = {
  name: registryName
}

resource frontendIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: frontendIdentityName
  location: location
}

resource backendIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: backendIdentityName
  location: location
}

// The registry uses ABAC repository permissions, for which AcrPull is not supported.
var repositoryReaderRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b93aa761-3e63-49ed-ac28-beffa264f7ac')
var identityIds = [frontendIdentity.id, backendIdentity.id]
var principalIds = [frontendIdentity.properties.principalId, backendIdentity.properties.principalId]

resource imageReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (repository, index) in [frontendRepository, backendRepository]: {
  name: guid(registry.id, identityIds[index], repositoryReaderRoleId, repository)
  scope: registry
  properties: {
    principalId: principalIds[index]
    principalType: 'ServicePrincipal'
    roleDefinitionId: repositoryReaderRoleId
    conditionVersion: '2.0'
    condition: replace('''
      (
        (!(ActionMatches{'Microsoft.ContainerRegistry/registries/repositories/content/read'})
          AND !(ActionMatches{'Microsoft.ContainerRegistry/registries/repositories/metadata/read'}))
        OR @Request[Microsoft.ContainerRegistry/registries/repositories:name] StringEqualsIgnoreCase '__REPOSITORY__'
      )
      ''', '__REPOSITORY__', repository)
  }
}]

output frontendIdentityId string = frontendIdentity.id
output backendIdentityId string = backendIdentity.id
output backendIdentityClientId string = backendIdentity.properties.clientId
output backendIdentityPrincipalId string = backendIdentity.properties.principalId
