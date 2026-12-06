# Temporary public reviewer sandbox

This fallback serves the packaged DockSuno interface and API from a local Docker container through a Cloudflare Quick Tunnel. It uses **synthetic Firestore emulator data** and the separately configured **Gemini Developer API**, not Cloud Run, production Firestore, Vertex Gemini, Agent Runtime or Gemini Enterprise. Google integration requirements remain outstanding while billing is unavailable.

The public URL is temporary, changes after tunnel recreation, has no uptime guarantee, and requires this computer, Docker, the container and the tunnel process to stay online. Check `.local/review/url.txt` and test the URL before sharing. Do not use real warehouse data.

## Bounds

- `DOCKSUNO_PUBLIC_SANDBOX=1` requires local mode, a `demo-` project and separate `review_` collection names. It cannot target live Firestore.
- Privately provisioned named operator/supervisor accounts have server-enforced roles, expiring opaque sessions and logout revocation. No credentials are embedded in the UI. These shared reviewer identities are not employee SSO; see [authentication](../docs/AUTHENTICATION.md).
- Global API rate limit: 180 requests/minute; body limit: 32 KiB. The health endpoint remains available.
- Same-origin browser mutations and WebSockets only. Protected HTTP actions require the named session cookie, matching Origin and CSRF token. Legacy bearer access is disabled, including for command-line clients.
- Voice: 2 concurrent sockets; 20 starts per process; unauthenticated/missing-session attempts are rejected before consuming that budget; 180 seconds per session; 64 KiB per frame and 80 frames/second. This is a finite usage bound, not a measured currency budget. Deliberate container restart resets the process counter.
- Container binds only `127.0.0.1:18080`, runs nonroot with read-only filesystem, dropped capabilities, 128 process limit, 1 CPU and 1 GiB RAM. It connects to the emulator only through the Docker compose network.
- The server receives only explicitly selected Gemini environment values from private `.env`; temporary mode 0600 env files are removed after container creation. Credentials never enter the JavaScript bundle or source repository.

## Start the packaged app

```sh
uv sync --project backend --python 3.12 --frozen
docker compose up -d --wait firestore
uv run --project backend python scripts/seed_review_users.py --prefix review_
uv run --project backend python scripts/review_sandbox.py --start --build --existing-emulator
curl http://127.0.0.1:18080/api/health
```

Provisioning creates private `.local/auth/reviewer-credentials.json`; share it only with intended reviewers. Native Developer API configuration must already exist in private `.env`. Login uses Secure cookies and therefore must be tested through the HTTPS tunnel; loopback HTTP health is only a connectivity check. Add `--with-wms` only after the separate Odoo sandbox is initialized; it attaches the private network and read-only sync credential without exposing Odoo.

The script refuses to replace an existing review container. Inspect it before explicitly stopping/removing it and resetting its voice budget.

## Tunnel lifecycle

Cloudflared is installed from the official Cloudflare release with its published SHA256 verified. Start only the app endpoint:

```sh
cloudflared tunnel --no-autoupdate --url http://127.0.0.1:18080 --protocol http2
```

The active process PID and output are recorded under `.local/review/`. A process-scoped `caffeinate -i -w <tunnel-pid>` prevents idle system sleep only while the tunnel runs; it does not change permanent power settings. Stop the recorded tunnel process and run `docker stop docksuno-review` to end reviewer access.

Before sharing verify anonymous HTML/health, protected mutations 401, third-party-origin mutations 403 and rejected foreign-origin WebSockets. Native tests must state whether input was text, synthetic audio or a physical microphone. Reverse any test receipt that was posted; preserve audit history. A transport failure must not be reported as a successful workflow.

[Cloudflare Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

## Current named-auth release verification

[Public named-auth evidence](../docs/evidence/public-named-auth-release.json) records the latest release: Secure/HttpOnly/SameSite cookies, role/CSRF/Origin rejection, logout revocation, existing WMS history, 21 anonymous WebSocket rejections followed by one successful authenticated native English workflow, and zero stock after Odoo reversal. The input was unchanged synthetic WAVs; API actions simulated the human review roles. First greeting audio was 1394.3 ms. No reconnect or clarification retry occurred.

## Earlier verification on 6 December 2026

The replacement tunnel passed anonymous HTML/health, 401 unauthenticated mutation, 403 foreign-origin mutation, and foreign-origin WebSocket rejection. Ten configuration/bounds tests passed. The installed container voice source matched the current source SHA256.

At 04:13:40 UTC the public URL completed an English synthetic-audio Gemini Developer API `gemini-4-live` test: 98 received/5 damaged, corrected to 98/2; native exact readback; API-simulated human confirmation and supervisor approval; posting; duplicate retry; audited reversal to restore inventory. First greeting audio arrived in 1405.7 ms for this one run; 2,790,728 audio bytes were received. This is not a population latency estimate or physical microphone/noise test. Evidence remains private at `.local/review/native-audio-smoke.json`.

An earlier tunnel lost connectivity and became invalid during a text-input smoke test. That failed attempt is retained at `.local/review/native-smoke.json`; its URL must not be shared. The successful replacement is still temporary, not an uptime commitment.
