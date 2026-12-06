# Real Odoo WMS integration with synthetic data

**Verified 6 December 2026:** DockSuno's optional connector calls the authenticated stock API of **self-hosted Odoo18 Community Inventory**, backed by a separate PostgreSQL database. This is actual WMS software creating completed stock transfers; it is not a mocked HTTP endpoint. All products, receipts and role actions are synthetic. No customer warehouse or unowned public demo system was accessed.

## Evidence

The [retained integration report](evidence/wms-integration.json) records source receipt `3066414ee9e24100af4532760798cf12`, revision3, and Odoo transfers **WH/IN/00003**, **WH/IN/00004**:

| Check | Observed result |
|---|---|
| Multi-line receiving after correction |96 tea cartons to Stock,2 tea cartons to DockSuno Quarantine,40 biscuit cartons to Stock;3 real `stock.move` records in `done` state |
| Shortage |2 missing tea cartons retained in the source receipt/bridge payload; absent stock is not manufactured in Odoo |
| Duplicate retries |4 concurrent retries returned the same picking IDs and unchanged stock |
| Changed payload with same source key |Rejected; stock unchanged |
| WMS unavailable |Stopped only the private Odoo container; persistent sync record showed `retry_required`/`ConnectionRefusedError`, while DockSuno remained committed |
| Recovery |Restarted Odoo, retried the same key, imported once and recorded `synced` |
| Lost acknowledgement |Simulated a connection failure after a real successful import; subsequent same-key retry returned existing transfers without another stock change |
| Odoo partial failure |Deliberately invalidated a later product mapping; the earlier stock transfer in that RPC transaction rolled back, leaving no picking for the failed source key |
| Reversal |Separate return transfers **WH/OUT/00003**, **WH/OUT/00004**; repeated reversal returned same IDs; both Firestore and Odoo stocks returned exactly to their pre-test baselines |

The first verification attempt found that Odoo returned many-to-many transfer IDs in a different order after reload; actual IDs/quantities were unchanged. The bridge now sorts results consistently. That first synthetic receipt was separately reversed before the final successful run; its history remains in both private systems. The final report above does not count that earlier attempt as a success.

## Transaction boundary and failure model

DockSuno's existing Firestore transaction still commits its receipt, stock, case, duplicate guard and audit atomically. **It does not atomically commit Odoo.** No external network call was added inside that transaction.

The explicit sync worker scans committed/reversed receipts in the isolated `wms_demo_` namespace. This catch-up scan avoids relying on an in-memory enqueue that could be lost after commit. Each operation persists `pending`, attempt count, source revision, sanitized failure or `synced` and actual WMS picking IDs in `wms_sync`. `--status` makes retry/error state observable. A service restart or lost acknowledgement can safely repeat the same Odoo key.

Odoo checks `docksuno:<receipt_id>:<revision>` plus a canonical payload hash. A database advisory lock and unique source constraint guard creation; pickings, stock changes and the bridge record share the **Odoo transaction**. A different payload for an existing source is rejected. A receipt reversed before initial synchronization is imported under its original key and then reversed; these are two separate Odoo RPC transactions. If reversal fails after import, the worker remains retryable and may require manual reconciliation. If another WMS operation consumed stock, reversal refuses to silently drive inventory negative.

This is asynchronous reconciliation, not distributed exactly-once delivery or cross-system atomicity. The connector deliberately polls current receipt state again on each invocation. A concurrent internal reversal can briefly leave WMS stock ahead until the next sync; operators must inspect synchronization status. Sync is explicit through the optional authenticated API or CLI; internal posting never silently calls Odoo. Browser controls are tracked separately from the verified API evidence.

## Authenticated app integration

- `GET /api/receipts/{id}/wms`: existing operator/supervisor authentication; default `enabled:false,state:disabled`. Configured states include `ineligible`, `not_synced`, `pending`, `retry_required`, `synced`, with exact `source_revision`, operation and attempt count. Only safe transfer names/status are returned, never Odoo credentials or fault traces.
- `POST /api/receipts/{id}/wms-sync` with `{expected_revision:number}`: stale/unposted receipts rejected; already approved/posted synthetic receipt can be synced by either role, but a **reversed receipt requires supervisor**. A second state check rejects a racing reversal before the worker reads it. Same-key retry of uncertain pending work is safe; an actively executing request returns409 to a concurrent API trigger.
- All internal confirmation, supervisor approval and commit gates remain unchanged. A WMS failure returns visible `retry_required`; it does not roll back or relabel the internal transaction.

[Real HTTP integration evidence](evidence/wms-http-integration.json) exercised these routes through FastAPI TestClient against the actual Odoo service: completed transfer, repeat with same result, operator reversal403, supervisor reversal success. This report uses simulated role HTTP actions and no model call; it is not browser-click evidence.

The feature is **disabled by default**. For an isolated local `wms_`/`review_` namespace, set `DOCKSUNO_WMS_ENABLED=1`, `DOCKSUNO_WMS_URL=http://127.0.0.1:18069` and a private `DOCKSUNO_WMS_CREDENTIALS_FILE` pointing to `.local/wms/sync_credentials.json`. Other local namespaces and all Cloud mode configurations are rejected by this synthetic adapter. Only `WMS-SYNTH-` deliveries qualify.

The packaged review launcher supports explicit `--with-wms` when the Odoo sandbox already exists. It mounts only the sync credential (not the admin credential), read-only, and attaches the application container to the dedicated WMS Docker network. Odoo remains loopback/private; no browser credential or Odoo port is published. `--with-wms` is off by default and does not restart an existing review container.

## Run the private sandbox

```sh
python3 scripts/start_wms.py
uv run --no-sync --project backend python scripts/verify_wms.py
uv run --no-sync --project backend python scripts/sync_wms.py --status
uv run --no-sync --project backend python scripts/sync_wms.py
```

The verification exercises real WMS APIs and the core workflow service, simulates the explicit operator/supervisor actions and makes **no model call**. Native voice evidence remains in [VOICE_RELIABILITY.md](VOICE_RELIABILITY.md); this WMS test does not claim another speech test. It stops/restarts only its own Odoo container for the outage case. It never restarts the app, public tunnel or Firestore emulator.

- Odoo web interface: `http://127.0.0.1:18069`, bound to loopback only. No public port for PostgreSQL.
- Dedicated Docker Compose project/network/volumes: `docksuno-wms`; database `docksuno_wms`.
- Generated sync/admin credentials and database secret remain under ignored `.local/wms/`, directory mode0700. Do not copy them into screenshots, public docs or source control.
- Odoo and PostgreSQL images are pinned by verified digest in [compose.yaml](../infra/wms/compose.yaml).
- The bridge is restricted to this database, known synthetic SKUs and `WMS-SYNTH-` deliveries. The sync worker requires local emulator mode and a `wms_` or `review_` namespace. The connector permits only loopback or the exact dedicated Docker Odoo hostname/port. The Odoo identity has Inventory Manager rights only within this isolated synthetic installation; no elevated cloud role or service-account key was created.
- Stop without deleting retained data: `docker compose -f infra/wms/compose.yaml stop`.

## Deliberate limits

The products represent cartons as individual inventory units. There is no live supplier/customer data, Odoo Purchase Order reconciliation, lot/serial/expiry handling, customer UoM mapping, financial valuation, automated discrepancy settlement or production identity mapping. Source shortage/discrepancy records stay authoritative in DockSuno. A production connector needs tenant-scoped credentials, explicit source authentication/trust, warehouse/SKU/UoM mappings, monitored retry scheduling, dead-letter/manual reconciliation and end-to-end audits. The local trusted connector verifies revision-bound approval before export; the WMS does not independently contact DockSuno to attest approval.

Ten connector/API tests cover destination restrictions, draft/unapproved/non-synthetic refusal, isolated namespace enforcement, private-error redaction, stale revisions, role authorization, retry state and a racing reversal. The integration reports cover actual Odoo stock behavior. Additional WMS hosting/database/operations costs are explicitly outstanding in [economics](ECONOMICS.md).

Official basis: [Odoo maintained Docker image](https://hub.docker.com/_/odoo), [Odoo18 stock move implementation](https://github.com/odoo/odoo/blob/18.0/addons/stock/models/stock_move.py). This separate addon uses normal Odoo models/API and declares LGPL-3 licensing.
