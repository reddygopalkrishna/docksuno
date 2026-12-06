# DockSuno

Voice-assisted warehouse receiving with revision-bound confirmation, supervisor approval and atomic Firestore posting. Built for Build with Google Gemini, PS 02.

[Watch the guided, captioned 119-second demo and open the deck](https://reddygopalkrishna.github.io/docksuno/). It combines actual app captures, smooth zooms, synthetic narration, labeled click cues and real Gemini English/Kannada/Telugu audio. See [published synthetic evidence](docs/evidence/README.md) and [verification](docs/VERIFICATION.md) for the released automated tests and the separately reported voice failures/recoveries.

[Open the temporary reviewer sandbox](https://gale-stewart-pole-creature.trycloudflare.com). It contains synthetic data, uses the Gemini Developer API and depends on the host computer staying online. This is not a Cloud Run or Gemini Enterprise deployment.

## Run locally

Requirements: Docker Desktop running, Node.js 22+ with npm, Python and [uv](https://docs.astral.sh/uv/). The Google emulator container includes its required Java runtime; no host Java/Firebase CLI installation or Cloud Billing is needed.

```sh
git clone https://github.com/reddygopalkrishna/docksuno.git
cd docksuno
./scripts/dev.sh
```

Open **http://localhost:5173**. The script installs locked dependencies, starts Firestore on localhost:8085, starts the API on localhost:8000 and serves the interface on localhost:5173. Ctrl+C stops the services and exports emulator state. Logs are in `.local/logs/`; exported data is in `.local/firestore/`. Export-on-stop protects graceful restarts, not unexpected machine/container failure.

For native voice configuration, create a private `.env` from `.env.example` only if it does not already exist; the launcher reads it for the backend. Keep `GOOGLE_CLOUD_PROJECT=demo-docksuno` for local warehouse data and use `GEMINI_CLOUD_PROJECT` for a separate authenticated Google Cloud model project. Browser voice and transcript mode need no Gemini key.

The container uses Google's official pinned emulator image. Database writes go through the Python Firestore server client. The browser has no direct database access. Local data is a synthetic warehouse sandbox, not a customer WMS.

## Try the complete flow

1. Create a new delivery for PO **4821**.
2. Enter or speak **“Tea 98 received, five damaged.”**
3. Correct it with **“Tea two damaged.”** The previous confirmation/approval is cleared.
4. Count the other line with **“Biscuits 40 received, zero damaged.”**
5. Read back and review the quantities. Tea must show **96 saleable, 2 quarantined, 2 missing**.
6. Tap to confirm this revision. Open the supervisor review and approve it.
7. Post the receipt, inspect stock and the discrepancy case, then retry posting. The receipt IDs and stock balances must remain unchanged.
8. Try returning a discrepancy for recount, or reverse a committed receipt with a supervisor reason.

Both demo roles are intentionally available for local testing. Their credentials are separate and the API enforces their permissions. They are not production identity management. Cloud mode rejects the default tokens.

## Voice modes

- **Local browser speech** uses browser recognition and speech synthesis where supported. Recognition may need a browser vendor's network service. Use Chrome when the embedded browser does not expose speech recognition. Microphone permission is required.
- **Transcript/scenario mode** runs the real backend validation and transaction flow using text. It is labeled as development replay and does not establish audio/noise accuracy.
- **Gemini Live** requires a configured real provider connection. Credentials stay server-side. Availability, exact model and verification status must be checked separately; local operation does not mean native Gemini audio has been verified.

For the separately verified Developer API route, set `GEMINI_LIVE_PROVIDER=developer`, `GEMINI_LIVE_MODEL=gemini-4-live`, `GEMINI_LIVE_API_VERSION=v1beta` and `GEMINI_API_KEY` in the private `.env`, then restart the launcher. This does not establish Google Cloud or Gemini Enterprise integration. Configured Gemini becomes the default unless a mode was explicitly selected for the browser session. Native readback waits for audio playback to finish; stop the microphone, then tap confirmation. No model tool can perform human confirmation or approval.

`backend/.venv/bin/python scripts/verify_live.py --check` checks configuration without a provider call. `--run` deliberately opens a real provider session with synthetic data, tests the workflow and reverses its stock contribution. WAV fixtures and `--barge-in` test synthetic audio separately from a physical microphone. See the script help and verification report for limitations.

## Tests

```sh
./scripts/test.sh
```

The workflow tests use the real Firestore emulator and isolated collection prefixes. They should never reset the interactive demo data. See `docs/VERIFICATION.md` for recorded outcomes when available.

## Project map

- `frontend/` — receiving, supervisor, inventory and activity interface.
- `backend/docksuno/` — validated APIs, Firestore transactions, voice adapter and ADK tools.
- `backend/tests/` — workflow, permissions, concurrency and transcript tests.
- `docs/` — PRD, architecture, API contract, evaluation, build plan and submission runbook.
- `infra/`, `compose.yaml`, `Dockerfile` — local emulator and Google deployment preparation.

## Google submission status

The intended submission stack is Google Cloud Gemini Live + Python ADK + Cloud Run + Firestore + Agent Runtime/Gemini Enterprise + Cloud Logging. Real Developer API audio output, ADK count corrections and native browser readback have been observed; see `docs/VERIFICATION.md` for exact evidence and remaining audio-input checks. Local Firestore and the supervisor test screen are development implementations. Cloud model access, Cloud Run deployment and Gemini Enterprise registration remain outstanding. See `docs/GOOGLE_CLOUD.md`, `infra/DEPLOYMENT.md` and `docs/SUBMISSION.md`.

A bounded temporary public review sandbox can serve the packaged app while billing is unavailable. It uses isolated emulator records and the Developer API; it does not complete Google Cloud hosting or Gemini Enterprise integration. Its URL depends on this computer staying online. See [review sandbox setup and limits](infra/REVIEW_SANDBOX.md).

Never commit `.env` files, cloud credentials or real warehouse information. Provider/model/hosting/seat costs and accuracy targets are not measured results until the evaluation is run.
