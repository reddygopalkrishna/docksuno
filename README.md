# DockSuno

Voice-assisted warehouse receiving with revision-bound confirmation, supervisor approval and atomic Firestore posting. Built for Build with Google Gemini, PS 02.

[Open the reviewer sandbox](https://gale-stewart-pole-creature.trycloudflare.com) · [Watch the published demo and open the deck](https://reddygopalkrishna.github.io/docksuno/) · [Verification](docs/VERIFICATION.md)

The interactive sandbox requires a named account supplied privately by the workspace administrator. It uses synthetic warehouse data, a local Firestore emulator, real self-hosted Odoo Inventory and Gemini Developer Live. Its temporary tunnel depends on the host computer staying online. Google Cloud hosting and Gemini Enterprise registration remain outstanding.

## Run locally with named login

Requirements: Docker Desktop running, Node.js 22+ with npm, Python and [uv](https://docs.astral.sh/uv/). The pinned Google emulator container supplies Java; host Java/Firebase CLI and Cloud Billing are not required.

```sh
git clone https://github.com/reddygopalkrishna/docksuno.git
cd docksuno
./scripts/dev.sh
```

Keep that terminal running. Once it reports ready, use a second terminal in the repository to provision the local synthetic reviewer accounts:

```sh
uv run --project backend python scripts/seed_review_users.py --prefix ''
```

Open **http://localhost:5173**. Sign in with `reviewer.operator` or `reviewer.supervisor` and the corresponding generated password from the private `.local/auth/reviewer-credentials.json` file. The script prints the file path, never passwords. The file is ignored by Git, mode 0600 inside a mode 0700 directory; do not copy it into the frontend, repository, video or public submission. There is no self-signup or client-side role assignment. These are named prototype accounts, not verified employee identities or Google SSO. See [authentication](docs/AUTHENTICATION.md).

The launcher installs locked dependencies, starts Firestore on localhost:8085, API on localhost:8000 and UI on localhost:5173. Ctrl+C stops the services and exports emulator state. Logs and exports are under ignored `.local/`. Export-on-stop protects graceful restarts, not machine/container failure. Provisioning is idempotent; an explicit `--rotate` replaces passwords and invalidates old sessions.

If configuring native voice, copy `.env.example` to a private `.env` only when `.env` does not already exist. Keep `DOCKSUNO_DEV_AUTH=0` and `GOOGLE_CLOUD_PROJECT=demo-docksuno` for local data. Native provider credentials stay server-side. The browser has no direct database credentials.

## Try the complete flow

1. Sign in as the named operator and open a new delivery for PO 4821.
2. Count **“For Assam Tea, received 98 cartons, 5 damaged. For Butter Biscuits, received 40 cartons, 0 damaged.”** Use ordinary speech; the explicit product names are the tested English fixture phrasing.
3. Correct it: **“For Assam Tea, damaged 2 cartons.”** Prior confirmation and approval are invalidated. The complete tea line must show **96 saleable, 2 quarantined, 2 missing**.
4. Complete readback, review every line, stop the microphone and tap confirmation for that revision.
5. Sign out and sign in with the named supervisor. Open the same receipt, review its exact revision and approve, or return it for recount.
6. Sign back in as operator, post and retry posting. The receipt IDs and stock contribution must stay unchanged.
7. When the optional Odoo sandbox is enabled, manually synchronize the posted revision. Its separate status shows actual transfer references and retry outcomes.
8. A supervisor can reverse a committed receipt, then synchronize the separate Odoo return. Audit history remains visible.

Navigation does not change the signed-in account's permissions. The model cannot perform the human confirmation or approval. The local Firestore posting and external WMS synchronization are separate transactions; external failures are visible and retryable.

## Voice modes and evidence

**English is the verified primary demo path. Hindi/Hinglish, Telugu-English and Kannada remain experimental.** Successful regional examples and recoveries exist, but the latest frozen four-locale regression completed 2/4 flows; retained failures include incorrect or extra ASR numbers safely blocked from posting. This is not a 24-case human dock-noise evaluation. See [voice reliability](docs/VOICE_RELIABILITY.md).

- **Gemini Live:** the separately verified Developer route uses `GEMINI_LIVE_PROVIDER=developer`, `GEMINI_LIVE_MODEL=gemini-4-live`, `GEMINI_LIVE_API_VERSION=v1beta` and a private `GEMINI_API_KEY`. Restart the local launcher after changing configuration. Native readback waits for actual playback completion before human confirmation. Public HTTPS named-cookie native correction/readback/post/retry/Odoo reversal passed in one declared synthetic-audio run; microphone/noise performance is a separate measurement.
- **Browser speech:** a labeled development aid using browser recognition/synthesis where available. Recognition may use the browser vendor's network service; microphone permission is required.
- **Transcript/scenario replay:** runs real validation and transaction logic without native audio. It does not measure speech recognition or noise accuracy.

Check configuration without a provider call:

```sh
uv run --project backend python scripts/verify_live.py --check
```

Run a deliberate native test against your already configured local server using the published unchanged synthetic English WAVs:

```sh
DOCKSUNO_BASE_URL=http://127.0.0.1:8000 uv run --project backend python scripts/verify_live.py --run \
  --credentials-file .local/auth/reviewer-credentials.json \
  --initial-audio fixtures/voice/english-initial.wav \
  --correction-audio fixtures/voice/english-correction.wav
```

This opens one real provider session and exercises synthetic correction/readback/review/post/retry/reversal. It defaults to API-simulated human actions; `--browser-approval` instead waits for actual browser confirmation/approval/posting, then performs automated cleanup. Add `--wms` only for a configured isolated Odoo-enabled server; otherwise Odoo is not required. For a remote server, use its HTTPS origin and privately provisioned credentials. See [fixture provenance](fixtures/voice/manifest.json) and [verification](docs/VERIFICATION.md).

Reports default to a unique ignored `.local/live-smoke-*.json` path. Explicit `--report` paths must be new: old failed reports are never overwritten. Test sessions are revoked on exit. No `--run` occurs without a credentials file or explicit `--dev-auth`; `--check` uses only status GETs and no login/provider call.

Legacy bearer harness authentication is **off by default**. It requires `DOCKSUNO_DEV_AUTH=1` on an isolated local server plus the harness's explicit `--dev-auth` option and both token environment variables. Public sandbox and cloud mode reject it even if the flag is set. Do not enable it on a public endpoint.

## Optional real Odoo sandbox

Odoo 18 Community Inventory and Postgres 17 run on private Docker resources with synthetic data. Start/setup details and exact opt-in configuration are in [WMS integration](docs/WMS_INTEGRATION.md). Only synthetic `WMS-SYNTH-` deliveries in the permitted `wms_` or `review_` local namespaces can synchronize; the ordinary default local namespace intentionally cannot. Odoo credentials remain server-side, its web port binds loopback, and its port is never tunneled. This is real WMS software with demo stock, not a customer integration.

For the bounded packaged review deployment, provision named accounts in the review namespace before starting it:

```sh
uv run --project backend python scripts/seed_review_users.py --prefix review_
```

Follow [review sandbox setup](infra/REVIEW_SANDBOX.md) for the container/tunnel and optional WMS attachment. It limits voice to 20 starts per process, 2 concurrent sessions and 180 seconds per session. These are demo bounds, not an availability commitment.

## Tests and project map

```sh
./scripts/test.sh
```

The final source passed **208 backend tests and 46 frontend tests (254 total)**, plus the production frontend build. This includes 14 offline tests for the reusable named-cookie smoke harness, added after the 240-test application deployment proof. Tests use isolated Firestore prefixes and do not reset interactive data. See [verification](docs/VERIFICATION.md).

- `frontend/`: login, receiving, supervisor, inventory, WMS status and activity.
- `backend/docksuno/`: session auth, validated APIs, Firestore transactions, ADK/Live and optional Odoo adapter.
- `backend/tests/`: meaningful workflow, permissions, session, concurrency, voice and integration tests.
- `docs/`: PRD, architecture, contracts, measured evidence, economics and submission runbook.
- `infra/`, `compose.yaml`, `Dockerfile`: local emulator/WMS and Google deployment preparation.

## Google and submission status

The submitted target stack is Google Cloud Gemini Live + Python ADK + Cloud Run + Firestore + Agent Runtime/Gemini Enterprise + Cloud Logging. Developer API native audio, ADK orchestration, emulator transactions, named web supervision and self-hosted Odoo are demonstrated. Actual Cloud Live, Cloud Run/Cloud Firestore and Gemini Enterprise registration are not demonstrated; account setup remains blocked. Local substitutes do not complete those commitments.

The prototype submission form is accessible. **Final submission is on hold at the participant's request**; no final submission or organizer message is implied by these files. See [submission checklist](docs/SUBMISSION.md), [Google integration audit](docs/GOOGLE_INTEGRATION_AUDIT.md) and [economics](docs/ECONOMICS.md). The original ₹2.50 net-saving claim is unproven; measured resource units, retry-inclusive estimates and seat/hosting sensitivity are separated from unmeasured human baseline and shrinkage assumptions.

Never commit private credentials, coupon/account details or real warehouse information. Publish only curated synthetic evidence and final media exports.
