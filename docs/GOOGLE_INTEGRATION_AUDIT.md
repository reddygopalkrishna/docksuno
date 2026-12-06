# Google integration audit — 6 December 2026

The local integration package is validated. Cloud Run deployment, Cloud Firestore operation, Cloud-native voice verification, hosted Agent Runtime queries and Gemini Enterprise registration are **not yet demonstrated**. The public temporary prototype is a local sandbox exposed through a tunnel; it is not Cloud Run.

## Work completed without billing

| Check or change | Evidence |
|---|---|
| Cloud deployment prerequisites | Dry-run includes the official Runtime storage, logging, monitoring, trace and telemetry dependencies. No APIs were enabled. |
| Separate service identities | Deployment plan uses runtime, build and read-only supervisor identities; no Owner/Editor grant, personal permission escalation or downloadable service-account key. |
| Runtime source packaging | Isolated preparation with locked `google-cloud-aiplatform==2.11.0` and `google-adk==2.1.0` validated the SDK configuration, imported staged source with networking blocked and validated the SDK source archive. Cloud calls: **0**. |
| Runtime interfaces | Package exposes the installed ADK session/query operation schema. Supervisor tool set is exactly `list_pending_receipts`, `inspect_receipt`, `open_revision_review`; there is no approval or posting tool. |
| Current model configuration | Hosted supervisor deployment default changed from the retired `gemini-2.5-flash` to `gemini-3.8-flash`. Selected-project model access and a real response remain unverified. Receiving voice configuration is separate. |
| Cloud Logging preparation | Generated Runtime entrypoint emits structured tool outcome and latency events. Callbacks omit arguments, results, transcripts, credentials and exception messages and preserve original tool/error behavior. Existing API workflow and HTTP logs already use structured stdout. |
| Enterprise request schema | Current public Discovery Engine v1alpha discovery schema validates the nested `adkAgentDefinition.provisionedReasoningEngine.reasoningEngine` fields. Script uses the canonical global host, verifies the actual Runtime resource and normalizes project ID/number before an apply. No app or Runtime identifier was invented. |
| Targeted regression tests | **13 passed**: 11 deployment tests plus 2 observability tests. Tests include true-origin review URLs, dependency API coverage, interleaved tool calls, unchanged read-only tool set and sensitive-content omission. |

The package preparation used a temporary review origin only to validate local configuration. A real deployment must use its verified Cloud Run origin. `--prepare` does not deploy or prove remote permissions.

## Observed access blockers

The signed-in Google Cloud console was checked for the actual user-selected project. Opening Gemini Enterprise Apps redirected to a billing prerequisite page displaying **“No active billing accounts”**. No billing, plan, permission or account-setting action was taken. Private account and payment details are intentionally excluded from this document.

Local CLI inspection found no authenticated gcloud account and no Application Default Credentials. A read-only project describe command therefore stopped before retrieving project metadata. The credit approval email supplies coupon redemption instructions; it does not supply an Enterprise app URL, license, administrator invitation or Runtime resource. Focused mail searches did not reveal an existing Enterprise app invitation. These observations do not establish that no eligible app exists anywhere; they establish that none is currently verified and accessible through the checked path.

## Gates required for real completion

1. An authenticated deployer and a confirmed project with active billing, relevant quotas and scoped deployment permissions.
2. Actual Cloud Run and protected Firestore deployment, with authenticated correction, approval, posting, duplicate retry and reversal verified against cloud records.
3. A successful native audio session on the configured Cloud Live model, recording the exact returned model and latency.
4. Hosted supervisor Runtime query proving model response and read-only Firestore access; actual structured log entries visible in Cloud Logging.
5. A confirmed Enterprise app, eligible agent-creation quota and administrator access; register the actual Runtime and test a supervisor review through that app.

An existing eligible Enterprise app in a different project could be a separate access path, but it needs verified resource identifiers and permissions. Current scripts intentionally do not automate cross-project registration. Cloud credits alone do not create Enterprise access. See [the execution guide](../infra/DEPLOYMENT.md) for prepared dry-run and apply commands.

## Official references checked

- [Agent Runtime setup and required services](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/runtime/setup)
- [Register an ADK agent in Gemini Enterprise](https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent)
- [Cloud model lifecycle](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/model-versions)
- [Cloud Run structured logging](https://docs.cloud.google.com/run/docs/logging)
- [ADK callback contracts](https://github.com/google/adk-docs/blob/main/docs/callbacks/types-of-callbacks.md)
- [Enterprise agent-creation quota by edition](https://docs.cloud.google.com/gemini/enterprise/docs/workflow-builder/quotas-and-limits)
- [Discovery Engine v1alpha schema](https://discoveryengine.googleapis.com/$discovery/rest?version=v1alpha)
