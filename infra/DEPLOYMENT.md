# Google deployment execution guide

These scripts are prepared and locally tested. They have not deployed cloud resources merely by existing. They default to dry-run. Do not run `--apply` until the selected project, billing, permissions and intended public access have been checked.

## 1. Cloud Run and Firestore

Prerequisites: official `gcloud` authenticated to the selected account, an active billing association, deployment/API-enable/IAM permissions, Cloud Build availability, and a Google Cloud Live model supported in the selected region.

```sh
python3 scripts/deploy_cloud.py --project YOUR_PROJECT --region us-central1 --live-model YOUR_VERIFIED_LIVE_MODEL
```

Review that plan. Add `--apply` to execute. Add `--public` only when an unauthenticated HTTPS interface is intended; without it Cloud Run IAM protects the entire service. Application APIs still require named-user sign-in in public mode; legacy bearer-role authentication is disabled.

The script first checks billing. It reuses an existing default Firestore Native database and never changes its location; it creates a missing database with delete protection. A Datastore-mode default database stops the deployment. Cloud collections use `docksuno_` to avoid colliding with existing project data.

Dedicated identities:

| Identity | Grants |
|---|---|
| `docksuno-runtime` | `roles/datastore.user`, `roles/aiplatform.user`, `roles/logging.logWriter`; accessor on the two role secrets only |
| `docksuno-build` | `roles/run.builder` |
| `docksuno-supervisor` | `roles/datastore.viewer`, `roles/aiplatform.user`, `roles/logging.logWriter` |

These are predefined service roles in the selected project, not Owner/Editor. Use a dedicated hackathon project because Firestore IAM permissions cover the project database. The deployer also needs `iam.serviceAccounts.actAs` on the selected runtime/build identities; the script does not grant the deployer new personal permissions or create downloadable service-account keys.

Named-user credentials are stored as salted password hashes in Firestore; opaque expiring sessions are stored separately. The Cloud Run script does not create obsolete role-token secrets and explicitly sets DOCKSUNO_DEV_AUTH=0. An authorized administrator must provision named users in the real cloud namespace before sharing the service. See [Authentication](../docs/AUTHENTICATION.md). Never publish passwords, session cookies or CSRF tokens in the repository, demo video, build logs or frontend bundle.

Deployment limits are one Cloud Run instance, 16 concurrent HTTP requests, two native voice sessions per process, five minutes per voice session and a ten-minute HTTP timeout. `/api` bodies are capped at 32 KiB. Cloud HTTP rate limiting is 180 requests/minute per client address per instance, with a health-check exemption. This is a small-demo abuse bound, not a globally distributed quota or billing cap.

Record actual URL/revision from `.local/cloud/deployment.json`, then test:
- Unauthenticated API calls get 401; default demo tokens fail.
- Valid operator/supervisor credentials can complete the seeded synthetic multi-line workflow.
- Native audio connects to the recorded exact model and corrects a saved revision.
- Firestore receipt/stock/case/audit records agree; duplicate post returns unchanged IDs.
- Cloud Logging records actions/latency without role secrets or raw audio.

The API enable plan includes the documented Runtime dependencies: storage, logging, monitoring, trace and telemetry, in addition to application services. No APIs are enabled during dry-run.

## 2. Supervisor Agent Runtime

Use an isolated dependency environment while the local server is running: `uv run --isolated --project backend --extra deploy ...`. This leaves the active backend virtual environment unchanged. The implementation was inspected against `google-cloud-aiplatform==2.11.0` and `google-adk==2.1.0`, locked in the project. The source deployment uses the same operation schema as that installed ADK CLI and validates it with `vertexai.types.AgentEngineConfig`.

```sh
uv run --isolated --project backend --extra deploy python scripts/deploy_supervisor.py --project YOUR_PROJECT --public-url https://YOUR_VERIFIED_CLOUD_RUN_URL --prepare
```

`--prepare` packages source in a temporary directory, exports pinned dependencies and validates the SDK configuration, imports the staged package with network access blocked, and builds/checks the actual SDK source archive locally. It makes no cloud request. Omit `--prepare` for a human-readable dry-run; use `--apply` to deploy only when ready.

The supervisor deployment defaults to `gemini-3.8-flash`. The former `gemini-2.5-flash` default retired on 20 October 2026 according to the current Cloud lifecycle table. Model availability and an actual response still need verification in the selected project. The live receiving model remains separately configured as `gemini-3.8-live`; a successful Developer API `gemini-4-live` run is not proof of Cloud access.

The runtime uses the dedicated `docksuno-supervisor` service account, `DOCKSUNO_AGENT_READ_ONLY=1`, and the same `docksuno_` collection prefix. It receives no operator/supervisor HTTP token and has no stock-write IAM role. Its tools list/inspect receipts and return a review URL bound to the receipt revision. The actual human action still requires authenticated supervisor access in the web app.

The generated Runtime entrypoint installs structured tool callbacks: every completed/rejected/failed tool records its name, outcome and elapsed milliseconds to stdout. Arguments, results, exception messages, credentials and transcripts are excluded. Callback returns preserve the original tool behavior. Cloud Run already writes structured HTTP outcome/latency and workflow events to its captured stdout/stderr; actual entries in Cloud Logging remain a deployment verification step.

An existing `.local/cloud/runtime.json` prevents accidental second creation. For an update pass the exact returned `--existing-engine projects/PROJECT_NUMBER/locations/REGION/reasoningEngines/ID` explicitly. Project-ID aliases are also accepted; a read-only project lookup verifies that numeric resources belong to the selected project before any update. Runtime identity/deployment requires the corresponding Agent Platform APIs, quotas and deployer actAs permissions. If the platform service agent is not provisioned, initialize it through the documented service-identity setup; do not grant broad Owner/Editor as a workaround.

After deployment run a genuine runtime query to list pending receipts and inspect a known current revision. A successful deployment resource alone does not verify tool access or model response.

## 3. Gemini Enterprise registration

Requires an existing Enterprise app, Gemini Enterprise Admin access, Discovery Engine API, an existing Agent Runtime resource and agent-creation quota from an eligible Standard/Plus or Pay-as-you-go edition. A Cloud Billing credit does not itself establish these prerequisites.

```sh
uv run --project backend python scripts/register_enterprise.py --project YOUR_PROJECT --location global --app YOUR_ENTERPRISE_APP_ID --runtime projects/YOUR_PROJECT/locations/us-central1/reasoningEngines/YOUR_RUNTIME_ID
```

Dry-run prints the official REST request shape only. `--apply` uses ADC, lists agents to avoid duplicate registration, creates only if absent, and GET-verifies that the returned agent points to the requested runtime. Matching display names with different runtimes stop for review rather than overwriting an existing registration. Runtime project-ID aliases and numeric project resource names are normalized after a read-only Resource Manager lookup. The runtime resource is GET-verified before registration. Cross-project runtime registration is intentionally not automated. Global registrations use the canonical `discoveryengine.googleapis.com` host; US/EU use their regional hosts.

Then open the actual Enterprise app as an authorized supervisor, ask to review the discrepancy, inspect exact counts/revision and follow the review link. Complete human approval on that revision and verify the receiving screen can post once. Record this interaction before marking Enterprise integration complete.

## Prototype authentication limitation

The web app uses named credential-based identities and server-enforced operator/supervisor roles, with revocable expiring sessions. The provisioned reviewer accounts are shared synthetic-demo accounts, not verified employee identities or organization SSO. Enterprise registration does not convert this into SSO. The supervisor agent is read-only, and its review link conveys no approval credential. Do not connect customer warehouse data until organization identity, membership, MFA/recovery and tenant authorization are implemented.

## Official sources

- [Cloud Run source deployment](https://docs.cloud.google.com/run/docs/deploying-source-code)
- [Cloud Run deployment flags](https://docs.cloud.google.com/sdk/gcloud/reference/run/deploy)
- [Cloud Run service identity](https://docs.cloud.google.com/run/docs/configuring/services/service-identity)
- [Cloud Run Secret Manager integration](https://docs.cloud.google.com/run/docs/configuring/services/secrets)
- [Cloud Run builder roles](https://docs.cloud.google.com/run/docs/reference/iam/roles)
- [Firestore database provisioning](https://docs.cloud.google.com/sdk/gcloud/reference/firestore/databases/create)
- [Agent Runtime setup](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/runtime/setup)
- [Enterprise ADK registration](https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent)

- [Current Cloud model lifecycle](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/model-versions)
- [Cloud Run structured logging](https://docs.cloud.google.com/run/docs/logging)
- [ADK callback contracts](https://github.com/google/adk-docs/blob/main/docs/callbacks/types-of-callbacks.md)
- [Enterprise agent creation quotas](https://docs.cloud.google.com/gemini/enterprise/docs/workflow-builder/quotas-and-limits)
