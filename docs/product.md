# Product definition

## Purpose

KnowIt Build Studio helps an employee turn a business challenge into an application through a guided AI-assisted workflow. It combines natural-language discovery with approved technology profiles, independent validation, and governed delivery.

The employee begins with an idea, not a project name, framework choice, or deployment request. When there is enough context and the employee continues with a separate application, the agent suggests a project name; the employee can change it. Naming is not an entry requirement. The persistence contract must define when the conversation becomes a named project record.

Check for discoverable similar applications as early as the initial idea provides enough information, before spending tokens on an extended clarification conversation. If a relevant match is found, pause clarification and let the employee choose reuse or explain why a separate application is still needed. If the idea is too vague to search meaningfully, ask only the minimum clarification needed for that search.

When a separate application is needed, the agent helps identify the intended users, process, data, integrations, and constraints, then produces a structured brief for the employee to review and confirm.

## Core journey

1. **Sign in:** only authorized users can access the portal, using Microsoft Entra ID.
2. **Describe:** the employee explains the idea in a chat, without first filling in a project-name form.
3. **Check for similar projects early:** search authorized catalog entries from the initial idea, with only minimal clarification if needed. Pause further discovery when a relevant match is found. The employee chooses whether it meets the need or explains why a separate application is needed before continuing. Choosing reuse ends the new-application path; it does not automatically grant access to the existing app.
4. **Clarify:** when no relevant match is found or the employee has justified a separate application, the agent proposes an editable name, asks questions, and drafts a structured brief. It does not choose privileged infrastructure or approve its own work. Recheck similarity if the clarified scope materially changes, and before repository provisioning.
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
- Continuing after a similar-project suggestion requires the employee's explicit choice and reason. This discovery decision is separate from IT approval for persistent deployment.
- Instructions to an agent and checks stored in an application repository are not trusted enforcement controls.
- Preview cleanup and persistent application retirement are separate operations.

## Initial scope

Start with a documented, reviewable workflow and a small set of approved profiles. Do not claim real repository creation, validation, or deployment until the corresponding integrations and controls have been implemented and verified.

## Decisions still required

Before implementation depends on them, record decisions for the portal stack, profile toolchains, identity and hosting configuration, data handling, GitHub enforcement, IT administrator authorization, exceptions, and cost limits. Classify each deployment according to its actual use; "published" does not automatically mean production.

The post-brief development flow is not fully designed or implemented. Resolve these questions incrementally rather than assuming that a conversational agent can build and deploy by itself:

- Define the development handoff: the confirmed brief revision, acceptance criteria, platform profile revisions, and requested corporate capabilities.
- Establish the supported way to start the GitHub coding agent and track its actual execution, including licensing and identity requirements.
- Assign responsibility for reviewing and merging generated changes, handling failed checks, and limiting repair attempts.
- Define how a user-requested change returns from a preview to development, and which changes require a new scope confirmation.
- Define authorization and provisioning for application data stores and corporate bindings independently of the portal's own database.
