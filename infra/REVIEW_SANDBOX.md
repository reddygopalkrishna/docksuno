# Temporary public reviewer sandbox

This fallback serves the packaged DockSuno interface and API from a local Docker container through a Cloudflare Quick Tunnel. It uses **synthetic Firestore emulator data** and the separately configured **Gemini Developer API**, not Cloud Run, production Firestore, Vertex Gemini, Agent Runtime or Gemini Enterprise. Google integration requirements remain outstanding while billing is unavailable.

The public URL is temporary, changes after tunnel recreation, has no uptime guarantee, and requires this computer, Docker, the container and the tunnel process to stay online. Check `.local/review/url.txt` and test the URL before sharing. Do not use real warehouse data.

## Bounds

- `DOCKSUNO_PUBLIC_SANDBOX=1` requires local mode, a `demo-` project and separate `review_` collection names. It cannot target live Firestore.
- Shared operator/supervisor demo credentials remain distinct and server-enforced. Reviewers can exercise both roles; these are demonstration identities, not named enterprise users.
- Global API rate limit: 180 requests/minute; body limit: 32 KiB. The health endpoint remains available.
- Same-origin browser mutations and WebSockets only. Command-line HTTP clients still require normal bearer authentication for protected routes.
- Voice: 2 concurrent sockets; 20 starts per process, including failed authentication; 180 seconds per session; 64 KiB per frame and 80 frames/second. This is a finite usage bound, not a measured currency budget. Deliberate container restart resets the process counter.
- Container binds only `127.0.0.1:18080`, runs nonroot with read-only filesystem, dropped capabilities, 128 process limit, 1 CPU and 1 GiB RAM. It connects to the emulator only through the Docker compose network.
- The server receives only explicitly selected Gemini environment values from private `.env`; temporary mode 0600 env files are removed after container creation. Credentials never enter the JavaScript bundle or source repository.

## Start the packaged app

```sh
backend/.venv/bin/python scripts/review_sandbox.py --start --build
curl http://127.0.0.1:18080/api/health
```

The script refuses to replace an existing review container. Inspect it before explicitly stopping/removing it and resetting its voice budget.

## Tunnel lifecycle

Cloudflared is installed from the official Cloudflare release with its published SHA256 verified. Start only the app endpoint:

```sh
cloudflared tunnel --no-autoupdate --url http://127.0.0.1:18080 --protocol http2
```

The active process PID and output are recorded under `.local/review/`. A process-scoped `caffeinate -i -w <tunnel-pid>` prevents idle system sleep only while the tunnel runs; it does not change permanent power settings. Stop the recorded tunnel process and run `docker stop docksuno-review` to end reviewer access.

Before sharing verify anonymous HTML/health, protected mutations 401, third-party-origin mutations 403 and rejected foreign-origin WebSockets. Native tests must state whether input was text, synthetic audio or a physical microphone. Reverse any test receipt that was posted; preserve audit history. A transport failure must not be reported as a successful workflow.

[Cloudflare Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

## Verification on 6 December 2026

The replacement tunnel passed anonymous HTML/health, 401 unauthenticated mutation, 403 foreign-origin mutation, and foreign-origin WebSocket rejection. Ten configuration/bounds tests passed. The installed container voice source matched the current source SHA256.

At 04:13:40 UTC the public URL completed an English synthetic-audio Gemini Developer API `gemini-4-live` test: 98 received/5 damaged, corrected to 98/2; native exact readback; API-simulated human confirmation and supervisor approval; posting; duplicate retry; audited reversal to restore inventory. First greeting audio arrived in 1405.7 ms for this one run; 2,790,728 audio bytes were received. This is not a population latency estimate or physical microphone/noise test. Evidence remains private at `.local/review/native-audio-smoke.json`.

An earlier tunnel lost connectivity and became invalid during a text-input smoke test. That failed attempt is retained at `.local/review/native-smoke.json`; its URL must not be shared. The successful replacement is still temporary, not an uptime commitment.
