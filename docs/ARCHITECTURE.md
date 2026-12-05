# Architecture

React/TypeScript/Vite → FastAPI → deterministic workflow service → Firestore. Python ADK tools and the Gemini Live bridge call the same service. The browser never writes Firestore directly.

## Development and cloud
Use Firestore Standard emulator with project `demo-docksuno`, port 8085. API listens on 8000; Vite on 5173. Emulator state is exported on graceful stop and imported on restart. No SQLite database is introduced. Cloud deployment replaces emulator configuration with Google project credentials. The same receipt transaction code is used in both environments.

The pinned official Google emulator container bundles Java 25, Google Cloud CLI 594.0.1 and Firestore emulator 1.23.0. This avoids changing the host Java setup. `GEMINI_CLOUD_PROJECT` can identify the real model project independently of the demo Firestore project, so native audio can later be tested while the warehouse remains local.

Native Gemini audio uses Google ADK `Runner.run_live` and `LiveRequestQueue` with a server-side Google GenAI client, 16 kHz PCM input and 24 kHz PCM output. The receiving agent calls the validated workflow service. Structured JSON logs are suitable for Cloud Logging. Deployment target is Cloud Run; supervisor agent target is Agent Runtime registered in Gemini Enterprise.

## Receipt state
`draft → readback_ready → confirmed/awaiting_approval → approved → committed → reversed`

Each edit increments the receipt revision and clears approval and readback. Readback preparation produces a token tied to the current revision; completion is recorded explicitly. An interruption invalidates that token. Corrections after commit require reversal and a new receipt; no historic snapshot is edited.

## Atomicity and authorization
Receipt revisions, stock movements, discrepancy cases, delivery uniqueness and audit events are transactional Firestore documents. All reads precede writes. Stock is keyed by SKU. Delivery identity is warehouse + PO + delivery reference. Commit retries return the existing result for the same receipt/key; conflicting keys/payloads cannot authorize a second posting. Firestore retries are free of external effects.

Operator and supervisor tokens are distinct server-configured credentials. Default demo tokens are restricted to emulator mode and clearly labeled. Supervisor actions check the server role; a model tool cannot invent a supervisor. Cloud mode requires explicit non-default tokens. Native voice tools may only propose corrections and request readback, never confirm or approve.

## Data
PurchaseOrder: id, supplier, lines[{id,sku,name,expected,unit}]. Receipt: id, po_id, delivery_id, revision, status, lines[{line_id,sku,name,expected,received,damaged,saleable,missing}], readback, confirmed_revision, approved_revision, result, audit. IDs use safe generated/hash identifiers; arbitrary delivery input never becomes a Firestore path.
