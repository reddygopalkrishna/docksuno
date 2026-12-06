# API contract v1

Base `/api`; JSON uses snake_case. The server owns the actor and role. Receipt mutations require the expected revision and return the complete receipt. Errors use `detail`: 401 for missing/expired authentication, 403 for role/CSRF/Origin rejection, 409 for stale/conflicting state, 422 for invalid values and 429 for bounded request/login limits. Reload after conflicts; never silently replay a mutation.

## Named authentication

| Route | Request | Result |
|---|---|---|
| `POST /auth/login` | `{username,password}` plus matching `Origin` | HttpOnly session cookie and `{user:{id,username,display_name,role},csrf_token,expires_at}` |
| `GET /auth/me` | Session cookie | Same identity/CSRF/expiry envelope, or 401 |
| `POST /auth/logout` | Session cookie, matching `Origin`, `X-CSRF-Token`; empty JSON object |204, cookie deletion and server-side revocation |

Browser requests use same-origin credentials. Every authenticated HTTP mutation requires the session's CSRF token and matching Origin. Public/cloud cookies are Secure and SameSite=Strict. Login never accepts a role; users are privately seeded by an administrator. Passwords/cookies/CSRF values never belong in logs or public evidence. See [authentication](AUTHENTICATION.md) for expiry, rotation and limits.

Legacy bearer tokens are only available with explicit `DOCKSUNO_DEV_AUTH=1` in local, **non-public** harness mode. They are off by default and rejected in cloud/public mode. They are not the browser authentication contract.

## Workflow

Both named roles may read orders, receipts, inventory and cases. Operator-only actions: create, edit counts, transcript, prepare/complete/interrupt readback, and confirm. Both roles may commit an already authorized revision. Supervisor-only actions: approve, return for recount and reverse.

| Route | Body / response |
|---|---|
| `GET /health` | Public `{status,database,voice_mode,demo_auth,auth_mode,dev_auth,public_sandbox,wms_enabled}`; capability flags, not provider/connectivity proof |
| `GET /orders` | PurchaseOrder list |
| `GET /receipts` | Receipt list, newest first |
| `POST /receipts` | `{po_id,delivery_id}` → revision 1, uncounted lines; stable delivery identity prevents duplicates |
| `GET /receipts/{id}` | Full receipt and audit history |
| `PATCH /receipts/{id}/lines` | `{expected_revision,lines:[{line_id,received,damaged}]}` → new immutable draft revision; partial list edits only those lines; invalid input rejects the entire edit |
| `POST /receipts/{id}/readback` | `{expected_revision}` → `readback:{token,text,completed:false}` |
| `POST /receipts/{id}/readback-complete` | `{expected_revision,token}` → completed readback |
| `POST /receipts/{id}/interrupt` | `{expected_revision}` → invalidated readback/confirmation/approval, incremented revision |
| `POST /receipts/{id}/confirm` | `{expected_revision,token}` → awaiting_approval for discrepancies, otherwise confirmed |
| `POST /receipts/{id}/approve` | `{expected_revision}` → approval bound to the reviewed revision |
| `POST /receipts/{id}/return` | `{expected_revision,reason}` → recount, authorization cleared, incremented revision |
| `POST /receipts/{id}/commit` | `{expected_revision,idempotency_key}` → `{receipt_number,case_id,movement_ids}` inside receipt result; receipt/stock/case/guard/audit share one Firestore transaction |
| `POST /receipts/{id}/reverse` | `{expected_revision,reason,idempotency_key}` → compensating movements exactly once, audit retained |
| `GET /inventory` | `[{sku,name,saleable,quarantined}]` |
| `GET /cases` | Discrepancy case list |

## Optional external WMS

`GET /receipts/{id}/wms` requires either named role. It returns `{enabled,state,source_revision,operation,attempts,message?,updated_at?,result?}`. `operation` is `post` or `reverse`; state is `disabled`, `ineligible`, `not_synced`, `pending`, `retry_required` or `synced`. The optional result exposes only `{state,picking_names,reversal_names}`, not credentials or raw provider errors.

`POST /receipts/{id}/wms-sync` requires `{expected_revision}`. Operators or supervisors may synchronize an already committed receipt; only supervisors may synchronize its reversal. The service rechecks revision and state before external effects. Disabled/ineligible/stale cases cannot change external stock. An active in-process sync returns 409; a persisted pending attempt may be retried after checking status.

Sync is disabled unless `DOCKSUNO_WMS_ENABLED=1`, local mode uses a permitted `wms_`/`review_` namespace, and the delivery begins `WMS-SYNTH-`. Credentials and Odoo URL are server-side. Odoo deduplicates by `docksuno:<receipt_id>:<revision>` plus payload hash, rejects mismatches and records durable transfers/returns. Posting and external sync are separate transactions; errors remain visible and retryable. See [WMS integration](WMS_INTEGRATION.md).

## Voice

- `POST /receipts/{id}/transcript` with `{expected_revision,text}` → `{receipt,interpretation:{message,changed_lines},latency_ms}`. This is explicit text/replay input, not measured recognition.
- `GET /voice/status` → configured provider/model/mode and supported locale metadata; availability must still be demonstrated.
- `WS /voice/live/{receipt_id}` requires the named operator's HttpOnly cookie and matching Origin. First frame: `{type:"auth",csrf_token:"…",locale:"en-IN"}`. Locale options: `en-IN`, `hi-IN`, `te-IN`, `kn-IN`; English is the primary verified path, regional locales remain experimental.
- Subsequent frames include `{type:"audio",data:"base64 PCM16 mono 16kHz"}`, `{type:"text",text:"…"}`, readback requests/playback acknowledgement and `{type:"end"}`. Native audio output is PCM 24kHz. Server events include `audio`, `transcript`, `receipt`, `metrics`, `tool_outcome`, `interrupted`, `error` and `status`; the frontend's `voice.ts` implements playback/acknowledgement.
- Session expiry is checked in memory per input frame, persisted session/current role before tool actions, and persisted revocation on a five-second heartbeat. Authentication failure sends `auth_required` and closes the connection. Voice cannot confirm, approve or commit stock. Public unauthenticated handshakes are rejected before the voice-start budget.

Backend hooks: `get_service()`, HTTP dependency `get_actor`, synchronous `authenticate_websocket(websocket,auth)` and `validate_actor_session(actor,persisted=False)`. Persisted checks run off the event loop. Actors carry a server-bound public identity plus private session metadata; service audit records only actor ID and role.

## Seeded sandbox

PO 4821, supplier Deccan Distribution: tea /TEA-100 expected 100 and biscuits /BIS-040 expected 40. PO 4822 supplies a clean rice receipt. Seeding is idempotent and never resets inventory. Named auth seeding is separate: `uv run --project backend python scripts/seed_review_users.py --prefix ''`; review deployments use `--prefix review_`.
