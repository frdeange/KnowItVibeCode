# GitHub pilot: required platform checks

This is a transitional snapshot. The [central platform repository](https://github.com/frdeange/KnowItVibeCode-Platform) is the intended source for future baseline changes. The workflow below remains a draft and is not active.

Apply these settings only to an authorized test repository using `internal-web@1`; generated MVP repositories are public and must contain only public-safe material. The template's `Application CI` is developer feedback. The organization ruleset, not a check name or a copy in the generated repository, establishes the trusted source.

## Set up the gate

1. Publish the contents of `platform/` at that path in the platform-owned repository. Protect its default branch so generated-repository contributors and agents cannot modify the policy. Configure Actions access from private repositories in the same organization so the runner can download the profile action without any PAT or checkout secret. Do not share a platform repository that contains sensitive material.
2. In the platform repository, copy [required-internal-web.yml](required-internal-web.yml) to `.github/workflows/required-internal-web.yml`. Replace `platform-owner/platform-repository` and the zero SHA with the platform repository and the full SHA of the reviewed commit from step 1. Do not publish the placeholder. This workflow checks out the application's candidate revision and uses the pinned [platform action](../action.yml) for policy inputs.
3. Configure an organization branch ruleset targeting the test repository's default branch. Require a pull request, block force pushes, and enable **Require workflows to pass before merging** from the platform repository and protected workflow ref in step 2. Use no agent or application-admin bypass. Use the merge queue if the pilot has concurrent PRs, and verify its combined revision runs the same workflow. Without that ruleset feature, stop and validate a check bound to an independently owned GitHub App instead; do not substitute the generated workflow.
4. Require the actual platform team to approve the sensitive path patterns in the template's `CODEOWNERS` using organization-level **Required reviewers**. Dismiss stale approvals when new commits are pushed. Render `CODEOWNERS` with the real team for review routing; the ruleset enforces the review. The workflow selects the checked configurations explicitly so routine dependency updates need not change protected tool settings. An out-of-profile upgrade fails the central checker and needs a platform-owned policy revision or approved exception before it can proceed.
5. Use clean GitHub-hosted runners for this workflow. The jobs require only checkout read access; do not attach environment, deployment, package-mirror, or Azure credentials to candidate jobs. If the partner requires a private package source, approve an isolated runner and a credential-free mirror path before enabling the gate there.

## Validate in the authorized test repository

| Case | Expected result |
|---|---|
| In-profile change with passing tests | Required workflow passes for the candidate revision; no platform review for routine application paths. |
| Dependabot patch/minor PR | Opens using the configured ecosystem; the same workflow runs and an in-profile change may merge. |
| Failing backend or browser test; stale lockfile; out-of-profile runtime/dependency | Required workflow fails and GitHub blocks merge. |
| Edited or removed template workflow | Central workflow still runs; a sensitive-path change also requires platform-team approval. |
| Scanner fixture or sanitized report with HIGH/CRITICAL severity | Workflow fails; lower severities are reported without blocking by themselves. A scan error also fails. |
| New commit after approval, direct push, or attempt to report a similarly named check | A stale review or result cannot authorize the new candidate; direct pushes and untrusted check substitutes cannot merge. |

Record the ruleset ID and active state, platform workflow revision, application commit, required workflow run and merge result for each case. The merge gate scans a local candidate image. The delivery workflow must separately scan and record the published digest before exposing an Azure preview.

References: [Ruleset workflows](https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#require-workflows-to-pass-before-merging), [private Actions sharing](https://docs.github.com/en/actions/how-tos/reuse-automations/share-with-your-organization), [team-specific required reviews](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#required-reviewers).
