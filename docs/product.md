# Product definition

## Purpose

KnowIt Build Studio helps an employee turn a business challenge into an application through a guided AI-assisted workflow. It combines natural-language discovery with approved technology profiles, independent validation, and governed delivery.

The employee begins with a challenge, not a framework choice or deployment request. The agent helps identify the intended users, process, data, integrations, and constraints, then produces a structured brief for the employee to review and confirm.

## Core journey

1. **Sign in:** only authorized users can access the portal, using Microsoft Entra ID.
2. **Describe:** the employee explains the challenge in their own words.
3. **Clarify:** the agent asks questions and drafts a structured brief; it does not choose privileged infrastructure or approve its own work.
4. **Check for similar projects:** the portal suggests how to use a relevant existing project, or lets the employee explain why the proposed application is different.
5. **Confirm:** the employee reviews exactly what may be shared. Draft conversation remains private.
6. **Select:** deterministic platform logic chooses a supported profile combination. Unsupported needs require an explicit review or exception.
7. **Create:** a limited service creates a separate application repository from an immutable profile revision and sends only confirmed content.
8. **Build and validate:** an agent contributes through a branch or pull request; trusted platform checks validate the candidate independently of editable repository instructions.
9. **Preview:** the employee can inspect a temporary deployment in the portal's Azure Container Apps environment. It runs as a separate app. The proof-of-concept default lifetime is 24 hours, subject to policy.
10. **Publish:** a separate request must be approved by an authorized IT administrator before the validated application is deployed to a separate Azure Container Apps environment.

## Persistent deployment approval

The approval for a persistent deployment is independent of the preview: an employee can review a temporary preview without this approval. The intended experience is to notify an IT administrator in Teams and allow them to approve or reject directly from a message card.

The request should show the project description, creator, estimated costs, and any requested application lifetime or retirement date. The administrator should also be able to inspect the relevant project information before deciding. Estimates are indicative, and unavailable information must be shown as such.

An approval authorizes the requested deployment; it does not automatically grant access to corporate resources. The detailed approval workflow, Teams integration, cost estimation, and treatment of requests without a specified lifetime remain to be designed.

## Product boundaries

- Build Studio's monorepo contains the portal, platform, infrastructure definitions, and documentation. Each generated application is a separate repository.
- Repository visibility and deployed-application access are separate decisions. The proof of concept assumes generated repositories are public; this does not make the portal conversation public or imply anonymous access to the deployed app.
- Authentication is selected for each application's audience and risk. It is not assumed that every application uses one identity scheme or that a database alone provides suitable authentication.
- A similar prior request is a signal for review, not proof that the request is a duplicate. Search failures must be visible rather than represented as successful results.
- Instructions to an agent and checks stored in an application repository are not trusted enforcement controls.
- Preview cleanup and persistent application retirement are separate operations.

## Initial scope

Start with a documented, reviewable workflow and a small set of approved profiles. Do not claim real repository creation, validation, or deployment until the corresponding integrations and controls have been implemented and verified.

## Decisions still required

Before implementation depends on them, record decisions for the portal stack, profile toolchains, identity and hosting configuration, data handling, GitHub enforcement, IT administrator authorization, exceptions, and cost limits. Classify each deployment according to its actual use; "published" does not automatically mean production.
