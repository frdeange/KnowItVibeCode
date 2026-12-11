# KnowIt Build Studio

An enterprise-governed application creation portal: an employee describes a workplace challenge, an AI scope assistant clarifies it, and an isolated development agent builds a reviewable application using organizational standards.

> **Pilot in progress, not an end-to-end product.** A real, multi-turn scoping conversation now calls a versioned Microsoft Foundry Prompt Agent. Application creation, employee history, duplicate detection, quotas, live GitHub integration, previews and approval are not yet integrated.

Generated MVP repositories are intended to be **public**. Only publish explicitly confirmed, public-safe challenge material; keep portal drafts and confidential information private. The [central platform repository](https://github.com/frdeange/KnowItVibeCode-Platform) contains the initial engineering baseline; GitHub-side bootstrap and the coding-agent flow are not active.

## Documentation

- [Product vision, experience and acceptance criteria](docs/product.md)
- [Architecture and delivery boundaries](docs/architecture.md)
- [Azure infrastructure and secure shared-resource contract](docs/azure-infrastructure.md)
- [Roadmap and implementation status](docs/roadmap.md)
- [How to run the portal and local chat](apps/portal/README.md)
- [Application starter and checks](https://github.com/frdeange/KnowItVibeCode-Platform/tree/06013a73cc6c3d47840641a67cba01c19386f93c/templates/internal-web)
- [Platform-owned GitHub gate design](https://github.com/frdeange/KnowItVibeCode-Platform/blob/06013a73cc6c3d47840641a67cba01c19386f93c/platform/github/README.md)
- [Cube pilot acceptance criteria](platform/cube-demo.md)

The [issue tracker](https://github.com/frdeange/KnowItVibeCode/issues) is the actionable backlog; this documentation records product intent and architecture decisions. Project content is English.

## Repository boundaries

- `apps/portal/`: Build Studio's frontend and API, including the scope chat. This is the authoring product, not code that gets copied into generated apps.
- `platform/`: pilot acceptance criteria. The starter, profile and draft GitHub gate are maintained in the [central platform repository](https://github.com/frdeange/KnowItVibeCode-Platform), not in the portal repository.
- `docs/`: product, architecture, infrastructure and delivery roadmap.

This repository did not provision Azure infrastructure. A versioned Prompt Agent exists in the existing USPO Foundry project and has been exercised locally with Entra; the deployed portal identity and its role assignment are not configured or verified. No GitHub ruleset is active merely because workflow files exist.

## Project CI

[Project CI](.github/workflows/project-ci.yml) validates the starter profile and runs portal lint, types, tests and builds on pull requests and pushes to `main`. It is separate from the independent gate planned for generated application repositories.

The platform job checks out an immutable commit of the central repository with read-only permissions. Review and update that pin when adopting a new baseline. This verifies the selected baseline; it does not initialize generated repositories or enforce their merge rules.

The portal jobs require the GitHub Actions repository variables `CI_PYPI_INDEX_URL` and `CI_NPM_REGISTRY`. Use approved, credential-free HTTPS proxies that are reachable from GitHub-hosted runners and safe to disclose in a public repository. If no such proxy is available, the portal jobs report a configuration failure; they do not fall back to another package source. Keep private mirror URLs, credentials, Azure identities and deployment environments out of pull request CI. Do not attach this public PR workflow to a runner with access to private systems.

After confirming the checks run on GitHub, a repository administrator can require the appropriate jobs on `main`. This does not activate the organization-owned gate for generated applications.

This repository is public. The local source video and environment files are excluded from Git. Do not commit access codes, tokens, credentials, private customer data, deployment-specific configuration or generated application contents.
