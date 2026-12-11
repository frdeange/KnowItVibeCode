# KnowIt Build Studio

An enterprise-governed application creation portal: an employee describes a workplace challenge, an AI scope assistant clarifies it, and an isolated development agent builds a reviewable application using organizational standards.

> **Pilot in progress, not an end-to-end product.** A real, local multi-turn scoping conversation runs against an Azure Foundry model. Application creation, employee history, duplicate detection, quotas, live GitHub integration, previews and approval are not yet integrated.

## Documentation

- [Product vision, experience and acceptance criteria](docs/product.md)
- [Architecture and delivery boundaries](docs/architecture.md)
- [Azure infrastructure and secure shared-resource contract](docs/azure-infrastructure.md)
- [Roadmap and implementation status](docs/roadmap.md)
- [How to run the portal and local chat](portal/README.md)
- [Approved application starter and checks](templates/internal-web/README.md)
- [Platform-owned GitHub gate](platform/github/README.md)
- [Cube pilot acceptance criteria](platform/cube-demo.md)

The [issue tracker](https://github.com/frdeange/KnowItVibeCode/issues) is the actionable backlog; this documentation records product intent and architecture decisions. Project content is English.

## Repository boundaries

- `portal/`: portal frontend and API; the Foundry scope chat is separate from the planned development executor.
- `templates/internal-web/`: versioned application starter and developer checks.
- `platform/`: engineering profile, policy validator and proposed independently owned GitHub workflow.
- `docs/`: product, architecture, infrastructure and delivery roadmap.

No Azure resources are deployed by this repository. A test Foundry model is used only for the local scope-chat proof of concept; its suitability as a shared pilot dependency is unapproved. No GitHub ruleset is active merely because workflow files exist.

This repository is public. The local source video and environment files are excluded from Git. Do not commit access codes, tokens, credentials, private customer data, deployment-specific configuration or generated application contents.
