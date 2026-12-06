# Security and publication readiness — 6 December 2026

This review covers the explicitly labeled synthetic reviewer sandbox, not customer warehouse or enterprise identity readiness. The named-auth application proof passed 240 tests; the final published-source suite passed 208 backend and 46 frontend tests (254 total), including 14 additional offline harness checks, plus the frontend build. See [verification](VERIFICATION.md).

## Authentication and transaction controls

- Named users receive server-assigned operator/supervisor roles. Salted PBKDF2 password hashes, opaque expiring HttpOnly sessions, server-side logout revocation, strict Origin/CSRF checks and bounded login attempts replace browser role credentials. Public cookies are Secure/SameSite=Strict. Password rotation, account disablement and role changes invalidate sessions. Login validation never echoes rejected passwords.
- Legacy bearer auth is off by default and only available through an explicit isolated local harness flag; public/cloud mode rejects it. No credentials are embedded in the frontend. Shared reviewer accounts are named prototype identities, not verified employee identities or SSO.
- Voice checks session expiry in memory per audio frame, persisted identity before tools and revocation periodically. Models cannot perform human confirmation, approval or posting. Anonymous WebSocket attempts are rejected before consuming the public voice-start budget.
- Workflow tests prove stale approvals/confirmations cannot post, concurrent duplicate requests produce one stock update, transaction failure leaves no partial records, and invalid/incomplete/recount/reversal paths preserve receipt integrity.
- External Odoo synchronization is optional, explicit and separate from the Firestore transaction. It accepts only authorized committed/reversed synthetic revisions in isolated namespaces; source identity/payload hash protect retries. The UI shows persistent sync errors and actual transfer/return references. No cross-system atomicity is claimed.

## Public review bounds

Public mode requires local emulator data, a demo project and isolated `review_` collections. Limits are 180 API requests/minute, 32 KiB bodies, 2 concurrent voice sessions, 20 starts/process, 180 seconds/session, 64 KiB frames and 80 frames/second. A deliberate container replacement resets its process budget; these are usage bounds, not a measured money budget.

The nonroot/read-only container binds only host loopback 18080, with limited CPU/RAM/processes/capabilities. The tunnel exposes only the app. Odoo and Firestore remain on private Docker networks; the Odoo host port is loopback only. The optional Odoo mount contains only the dedicated synthetic sync credential, not its administrator credential. Server provider keys never enter the UI bundle.

Actual HTTPS verification covered Secure/HttpOnly/SameSite cookies, login/me/logout, revoked-cookie denial, role/CSRF/Origin rejection, persisted WMS history, and 21 anonymous WebSocket denials followed by one successful authenticated English native flow. That flow posted/retried and reversed both systems, leaving zero stock. [Public evidence](evidence/public-named-auth-release.json) records exact source hashes and the distinction between automated API review and actual browser taps.

## Publication scan and exclusions

The publication scan checks actual current private key/password values plus known Google/GitHub/private-key/OAuth patterns in publishable working files and all reachable Git blobs. It also extracts PPTX XML/relation members and PDF text. No actual credential was found in the current working source, generated artifacts or scanned history. A historical cloud runbook contains a support reference that was already published; that metadata has been removed from the current file. History has not been rewritten, and the credential-clean result must not be described as zero historical private metadata.

Private `.env`, `.local/`, dependency caches and the root `/submission/` editorial production directory are excluded from Git. Only curated files under `docs/submission/output/` are intended for publication. Docker and Cloud Build source exclude all docs/media and private/editorial directories; Dockerfile, backend/frontend source and lockfiles remain included. The latest local source-list check is recorded privately under `.local/publication/`; this check makes no cloud API call and performs no deployment.

Scans do not prove absence of every possible secret format or establish comprehensive dependency/security auditing. `git diff --check` is part of final readiness. Earlier npm audit results are historical; no new comprehensive dependency audit is claimed here.

## Remaining gates and user hold

The temporary URL depends on the laptop, Docker and cloudflared remaining online. Existing tunnel failures are retained; no uptime guarantee is claimed. Physical microphone/noise evaluation, managed organization identity/MFA/recovery, tenant-scoped authorization and production operational review remain outstanding.

Actual Cloud Run, Cloud Firestore, Google Cloud Live, Agent Runtime and Gemini Enterprise registration remain unverified while account setup/access is blocked. The configured provider is Gemini Developer API. Prepared deployment code, logs and SDK packaging are not cloud integration proof.

Named-auth source and final refreshed media are prepared for a coordinated commit/publication, not automatically published by this review. The prototype form is accessible but final submission is on the participant's explicit hold. No organizer message or submission is authorized by this document.
