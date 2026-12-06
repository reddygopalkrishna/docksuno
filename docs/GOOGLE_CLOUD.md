# Google Cloud deployment and verification

Status: deployment configuration only. No live deployment or Enterprise registration is implied by this runbook. Billing is not needed for local development.

## Access check on 5 December
The signed-in account's three Cloud billing accounts were all shown as closed. Billing Support has acknowledged review; restoration is not confirmed. No active Cloud billing/project authentication or Gemini Enterprise app access has been established for deployment. The hackathon credit email provides coupon-redemption instructions, not a provisioned Enterprise application.

An existing Developer API key was configured privately on the local server. Real `gemini-4-live` audio input/output, ADK count tools, native readback and synthetic interruption tests now work on that separate provider. This keeps prototype development moving but does not complete the promised Google Cloud/Enterprise milestones. Deployment scripts are prepared and their dry-run, package and configuration checks are covered in `infra/DEPLOYMENT.md`.

## Credit retry on 6 December

Retried the user-provided redemption link in the signed-in Google Cloud console. The promotion dialog requires an active billing account before redemption; Continue was disabled. All three visible billing accounts remained closed. No credit balance, completed redemption or account restoration was established, and no new billing account or payment agreement was created. Account setup remains under support review; no activation or credit balance is confirmed. A separately authorized project with active billing would be another deployment prerequisite path. Private support references and payment/account information are deliberately omitted.

## Components promised in the submitted idea
1. Google Cloud Gemini Live for native bidirectional audio.
2. Python ADK tools for receiving and supervisor assistance.
3. Cloud Run for web/API and audio relay.
4. Firestore for atomic receiving/stock/discrepancy records.
5. Agent Runtime for the supervisor ADK agent, registered in Gemini Enterprise.
6. Cloud Logging via structured server stdout.

## Cloud Run and Firestore
Use the reviewed Google project and region. Enable Cloud Run, Artifact Registry/build dependencies, Firestore and the applicable Gemini/Agent Platform APIs. Create a Firestore Standard Native database in a supported location. Configure a dedicated runtime service account with the least required Firestore and model invocation permissions.

Build the root Dockerfile. It serves the built React interface and FastAPI from one origin and contains no emulator. Set `DOCKSUNO_MODE=cloud`, real `GOOGLE_CLOUD_PROJECT`, model/location configuration, and `DOCKSUNO_DEV_AUTH=0`. Provision named user password hashes and revocable sessions in the intended Firestore namespace through an authorized administrator. Leave `FIRESTORE_EMULATOR_HOST` unset. Never embed credentials in frontend bundles, image layers or source control. Named prototype login is not verified employee identity or enterprise SSO; see [authentication](AUTHENTICATION.md).

The live WebSocket needs a sufficiently long Cloud Run request timeout; clients must recover from disconnects without bypassing receipt revision checks. Keep bounded max instances and concurrency for the demo, and record the chosen settings/cost assumptions.

Verify actual Firestore transaction behavior in the cloud: emulator passes do not establish production IAM, index or concurrency parity. Test one clean receipt and the corrected discrepancy receipt with synthetic data, then confirm duplicate requests return the same identifiers.

## Gemini Live
Use the configured exact model supported by the selected Google Cloud endpoint. The initial target from the checked Cloud documentation is `gemini-3.8-live`; verify model access with a real audio session. Documentation and model availability can change. Record model ID, provider, region, timestamp, interruption behavior, tool outcomes and audio latency from that session. A successful local transcript test does not satisfy this gate.

## Gemini Enterprise supervisor
Prerequisites: an existing Gemini Enterprise app, administrator access, Discovery Engine API, appropriate licensing/quota, and the ADK supervisor hosted on Agent Runtime. Register that hosted agent in the Enterprise app following the official guide. Service-account access does not automatically authorize a human supervisor: bind the verified Enterprise user to the permitted role, and keep human confirmation tied to the current receipt revision.

Use the local ADK module as the behavior source; package it for Agent Runtime with dependencies and service configuration. The agent may list/review pending discrepancies and prepare a review link. Approval must come from the authenticated human review action; language-model assertions of approval are never sufficient. Capture an actual Enterprise review of the current receipt before marking this integration verified.

## Evidence checklist
- [ ] HTTPS prototype loads for a reviewer without owner cloud permissions.
- [ ] Demo access does not expose privileged runtime credentials.
- [ ] Real native voice and interruption are recorded with exact model.
- [ ] Receipt, movements, case and audit agree in actual Firestore.
- [ ] Retry does not increase stock twice.
- [ ] Enterprise app invokes the registered supervisor agent.
- [ ] Confirmed human approval is tied to the expected revision.
- [ ] Cloud Logging contains correlation IDs and measured latencies, not secrets/raw audio.

Sources checked during planning:
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/live-api/get-started-adk
- https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent
- https://firebase.google.com/docs/emulator-suite/connect_firestore
