# Infrastructure

Azure Container Apps is the proof-of-concept hosting platform. The portal uses Bicep to deploy into an existing Container Apps environment.

## Portal deployment

- `portal-foundation.bicep` creates separate managed identities and grants each read access to its own repository in the existing ABAC-enabled container registry. It does not create an environment.
- `portal-apps.bicep` deploys the public HTTPS frontend and internal API into an existing environment, which can be in a different resource group within the same subscription. Verify that the environment has succeeded and supports the Consumption workload profile before deployment. Both apps use the environment's region.

## Environment boundaries

- **Portal:** runs the Build Studio user experience and its supporting services.
- **Preview:** runs each generated application temporarily as a separate container app in the portal's environment, without sharing portal identities, credentials, or data access. The proof-of-concept default lifetime is 24 hours, subject to policy; cleanup must be observable and retryable.
- **Published applications:** run in an Azure Container Apps environment separate from the portal and previews. Publication requires the relevant validation and approval, plus an owner and retirement process.

Generated applications must not inherit portal credentials or access to production data. A preview expiring must never remove or alter a published application. Access can be anonymous or authenticated only as approved for the application's audience and risk.

Add infrastructure code together with its deployment, access, cost, and cleanup expectations. Do not create empty environment folders or imply that a deployment exists before it has been implemented and verified.
