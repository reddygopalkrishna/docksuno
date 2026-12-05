# Google deployment execution guide

These scripts are prepared and locally tested. They have not deployed cloud resources merely by existing. They default to dry-run. Do not run `--apply` until the selected project, billing, permissions and intended public access have been checked.

## 1. Cloud Run and Firestore

Prerequisites: official `gcloud` authenticated to the selected account, an active billing association, deployment/API-enable/IAM permissions, Cloud Build availability, and a Google Cloud Live model supported in the selected region.

```sh
python3 scripts/deploy_cloud.py --project YOUR_PROJECT --region us-central1 --live-model YOUR_VERIFIED_LIVE_MODEL
```

Review that plan. Add `--apply` to execute. Add `--public` only when an unauthenticated HTTPS interface is intended; without it Cloud Run IAM protects the entire service. Application APIs still require non-demo role credentials in public mode.

The script first checks billing. It reuses an existing default Firestore Native database and never changes its location; it creates a missing database with delete protection. A Datastore-mode default database stops the deployment. Cloud collections use `docksuno_` to avoid colliding with existing project data.

Dedicated identities:

| Identity | Grants |
|---|---|
| `docksuno-runtime` | `roles/datastore.user`, `roles/aiplatform.user`, `roles/logging.logWriter`; accessor on the two role secrets only |
| `docksuno-build` | `roles/run.builder` |
| `docksuno-supervisor` | `roles/datastore.viewer`, `roles/aiplatform.user`, `roles/logging.logWriter` |

These are predefined service roles in the selected project, not Owner/Editor. Use a dedicated hackathon project because Firestore IAM permissions cover the project database. The deployer also needs `iam.serviceAccounts.actAs` on the selected runtime/build identities; the script does not grant the deployer new personal permissions or create downloadable service-account keys.

Operator and supervisor secrets are generated in memory and sent through stdin to Secret Manager only when no enabled version exists. Existing enabled versions are reused without rotation or value retrieval. Cloud Run references numbered versions, not values. The script prints no role credential. Obtain/distribute reviewer credentials through a separately approved private mechanism; never publish them in the repository, demo video, build logs or frontend bundle.

Deployment limits are one Cloud Run instance, 16 concurrent HTTP requests, two native voice sessions per process, five minutes per voice session and a ten-minute HTTP timeout. `/api` bodies are capped at 32 KiB. Cloud HTTP rate limiting is 180 requests/minute per client address per instance, with a health-check exemption. This is a small-demo abuse bound, not a globally distributed quota or billing cap.

Record actual URL/revision from `.local/cloud/deployment.json`, then test:
- Unauthenticated API calls get 401; default demo tokens fail.
- Valid operator/supervisor credentials can complete the seeded synthetic multi-line workflow.
- Native audio connects to the recorded exact model and corrects a saved revision.
- Firestore receipt/stock/case/audit records agree; duplicate post returns unchanged IDs.
- Cloud Logging records actions/latency without role secrets or raw audio.

## 2. Supervisor Agent Runtime

Install the optional deployment dependencies with `uv sync --project backend --extra deploy`. The implementation was inspected against `google-cloud-aiplatform==2.11.0` and `google-adk==2.1.0`, locked in the project. The source deployment uses the same operation schema as that installed ADK CLI and validates it with `vertexai.types.AgentEngineConfig`.

```sh
uv run --project backend --extra deploy python scripts/deploy_supervisor.py --project YOUR_PROJECT --public-url https://YOUR_VERIFIED_CLOUD_RUN_URL --prepare
```

`--prepare` packages source in a temporary directory, exports pinned dependencies and validates the SDK configuration, imports the staged package with network access blocked, and builds/checks the actual SDK source archive locally. It makes no cloud request. Omit `--prepare` for a human-readable dry-run; use `--apply` to deploy only when ready.

The runtime uses the dedicated `docksuno-supervisor` service account, `DOCKSUNO_AGENT_READ_ONLY=1`, and the same `docksuno_` collection prefix. It receives no operator/supervisor HTTP token and has no stock-write IAM role. Its tools list/inspect receipts and return a review URL bound to the receipt revision. The actual human action still requires authenticated supervisor access in the web app.

An existing `.local/cloud/runtime.json` prevents accidental second creation. For an update pass the exact returned `--existing-engine projects/PROJECT_NUMBER/locations/REGION/reasoningEngines/ID` explicitly. Project-ID aliases are also accepted; a read-only project lookup verifies that numeric resources belong to the selected project before any update. Runtime identity/deployment requires the corresponding Agent Platform APIs, quotas and deployer actAs permissions. If the platform service agent is not provisioned, initialize it through the documented service-identity setup; do not grant broad Owner/Editor as a workaround.

After deployment run a genuine runtime query to list pending receipts and inspect a known current revision. A successful deployment resource alone does not verify tool access or model response.

## 3. Gemini Enterprise registration

Requires an existing Enterprise app, Gemini Enterprise Admin access, Discovery Engine API, an existing Agent Runtime resource and agent-creation quota from eligible Standard/Plus licenses. A Cloud Billing credit does not itself establish these prerequisites.

```sh
uv run --project backend python scripts/register_enterprise.py --project YOUR_PROJECT --location global --app YOUR_ENTERPRISE_APP_ID --runtime projects/YOUR_PROJECT/locations/us-central1/reasoningEngines/YOUR_RUNTIME_ID
```

Dry-run prints the official REST request shape only. `--apply` uses ADC, lists agents to avoid duplicate registration, creates only if absent, and GET-verifies that the returned agent points to the requested runtime. Matching display names with different runtimes stop for review rather than overwriting an existing registration. Runtime project-ID aliases and numeric project resource names are normalized after a read-only Resource Manager lookup. The runtime resource is GET-verified before registration. Cross-project runtime registration is intentionally not automated. Global registrations use the canonical `discoveryengine.googleapis.com` host; US/EU use their regional hosts.

Then open the actual Enterprise app as an authorized supervisor, ask to review the discrepancy, inspect exact counts/revision and follow the review link. Complete human approval on that revision and verify the receiving screen can post once. Record this interaction before marking Enterprise integration complete.

## Prototype authentication limitation

The web app currently uses separate shared role credentials for a synthetic demonstration. It is not employee SSO, per-person RBAC or production warehouse access. Enterprise registration does not convert this into SSO. The supervisor agent is read-only, and its link conveys no approval credential. Do not connect real warehouse data until identity mapping, credential distribution/rotation and per-user audit attribution are implemented.

## Official sources

- [Cloud Run source deployment](https://docs.cloud.google.com/run/docs/deploying-source-code)
- [Cloud Run deployment flags](https://docs.cloud.google.com/sdk/gcloud/reference/run/deploy)
- [Cloud Run service identity](https://docs.cloud.google.com/run/docs/configuring/services/service-identity)
- [Cloud Run Secret Manager integration](https://docs.cloud.google.com/run/docs/configuring/services/secrets)
- [Cloud Run builder roles](https://docs.cloud.google.com/run/docs/reference/iam/roles)
- [Firestore database provisioning](https://docs.cloud.google.com/sdk/gcloud/reference/firestore/databases/create)
- [Agent Runtime setup](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/runtime/setup)
- [Enterprise ADK registration](https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent)
