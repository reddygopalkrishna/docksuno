# API contract v1

Base `/api`. Requests use `Authorization: Bearer operator-demo` or `supervisor-demo` in emulator mode. Server owns actor identity. JSON errors use `{detail: string}` with 409 for stale revisions, 403 for role violations and 422 for invalid values. JSON uses snake_case. Every successful receipt mutation returns the full receipt. UI should always reload state after conflicts.

- `GET /health` → `{status, database, voice_mode, demo_auth}` (public; avoid secret values).
- `GET /orders` → list of PurchaseOrder.
- `GET /receipts` → list of Receipt, newest first.
- `POST /receipts` `{po_id,delivery_id}` → Receipt with revision 1 and uncounted lines.
- `GET /receipts/{id}` → Receipt including audit list.
- `PATCH /receipts/{id}/lines` `{expected_revision,lines:[{line_id,received,damaged}]}` → new draft revision. Partial list edits only these lines. Invalid input rejects the entire request.
- `POST /receipts/{id}/readback` `{expected_revision}` → Receipt with `readback:{token,text,completed:false}` and status readback_ready.
- `POST /receipts/{id}/readback-complete` `{expected_revision,token}` → Receipt, completed true.
- `POST /receipts/{id}/interrupt` `{expected_revision}` → Receipt, invalidates readback and any confirmation/approval, increments revision.
- `POST /receipts/{id}/confirm` `{expected_revision,token}` → Receipt, status awaiting_approval if discrepancy else confirmed.
- `POST /receipts/{id}/approve` `{expected_revision}` → Receipt, supervisor only.
- `POST /receipts/{id}/return` `{expected_revision,reason}` → Receipt, supervisor only, clears authorization and increments revision.
- `POST /receipts/{id}/commit` `{expected_revision,idempotency_key}` → Receipt with result `{receipt_number,case_id,movement_ids}`.
- `POST /receipts/{id}/reverse` `{expected_revision,reason,idempotency_key}` → Receipt, supervisor only, compensating movements once.
- `GET /inventory` → list `[{sku,name,saleable,quarantined}]`.
- `GET /cases` → list of discrepancy cases.
- `POST /receipts/{id}/transcript` `{expected_revision,text}` → `{receipt,interpretation:{message,changed_lines},latency_ms}`. Voice agent owns parser and route; backend owns safe application of parsed line patches.
- `GET /voice/status` → `{configured,provider,model,mode}`.
- `WS /voice/live/{receipt_id}` → first JSON `{type:"auth",token:"..."}`, then `{type:"audio",data:"base64 PCM"}` / `{type:"text",text:"..."}` / `{type:"end"}`. Server emits `audio`, `transcript`, `receipt`, `interrupted`, `error`, `status` events. Authenticate before provider connection. Tool calls carry session receipt revision and are validated.

Backend integration hooks for voice: `service.get_receipt(receipt_id)`, `service.update_lines(receipt_id,expected_revision,lines,actor)`. Actor is `{id,role}`. Export `get_service()` and `get_actor` from `docksuno.dependencies`. Main includes `voice.router` if present. Shared types should be exported from UI api.ts.

## Seed
PO `4821`, supplier Deccan Distribution; line `tea` SKU `TEA-100`, expected 100; line `biscuits` SKU `BIS-040`, expected 40. A second PO `4822` supports clean receipts. Seed is idempotent and never resets inventory.
