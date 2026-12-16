# Decision 0003: Fabric SQL Database for portal data

- **Status:** Accepted for the pilot
- **Decision:** Use the existing transactional Fabric SQL Database for operational project records and future confirmed-project search data. Keep those data sets in separate tables; do not use the SQL analytics endpoint for application writes.

## Context

The pilot already provisions a Fabric SQL Database for project similarity work. Fabric SQL Database is the operational transactional item, while its SQL analytics endpoint is a separate read-only analytical copy. A second database would add operational and access-management overhead without a current isolation requirement.

## Consequences

- Project data includes an owner identifier and an explicit lifecycle status. APIs must return and mutate only records owned by the authenticated employee.
- Draft and unconfirmed content remains private and is not embedded or included in similarity search. Index only content the employee explicitly confirms may be shared.
- Keep operational project records and search embeddings in separate tables so their retention, indexing, and access policies can evolve independently within the same database.
- Connect to the `SQLDatabase` item using Microsoft Entra authentication. Local development uses the repository-isolated Azure CLI profile; a hosted API will use a narrowly scoped managed identity.
- Reconsider a separate database only if workload scale, access boundaries, retention, or operational ownership later require it.
