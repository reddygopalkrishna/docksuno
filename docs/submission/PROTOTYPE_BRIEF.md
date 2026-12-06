# DockSuno prototype brief

DockSuno helps warehouse receiving clerks speak carton counts, correct mistakes and obtain approval before inventory changes. It addresses PS 02, Voice-Driven Agentic Workflow Automation. Receiving works on a phone, tablet or shared computer; supervisors can review discrepancies on a larger screen.

For 100 expected tea cartons, the worker records 98 received and five damaged, then corrects damage to two. DockSuno saves **96 saleable, two quarantined and two missing**, alongside a second purchase-order line.

Python ADK connects native Gemini Live speech to guarded FastAPI tools. Each correction creates an immutable revision and invalidates earlier readback, confirmation and approval. Named accounts use expiring HttpOnly sessions, CSRF protection and server-enforced roles. The operator explicitly confirms the reviewed revision, and a separate supervisor approves discrepancies or requests a recount. One Firestore transaction records the receipt, inventory movements, supplier discrepancy and audit event. Stable delivery identities protect retries. Audited reversal preserves the original history.

The optional Odoo 18 bridge now performs real stock transfers against a private synthetic warehouse. Its authenticated UI shows source revision, durable pending/retry/synced status and actual transfer references. Repeating a sync retains the same warehouse transfer IDs. Reversal creates warehouse returns and requires the supervisor role. Internal Firestore posting and external Odoo synchronization are separate transactions, with explicit reconciliation after failures. No customer WMS connection is claimed.

The 6 December release passes **254 automated tests: 208 backend and 46 frontend**. The new native English regression completes **5/5** synthetic flows. The latest prompt-fixed four-language matrix completes **2/4**, English and Kannada. Kannada needs one repeat; Hindi correction ASR and Telugu initial-count ASR failures remain unposted. Original cohorts, including the original English 3/5, and historical focused regional recoveries retain their own denominators.

Actual browser evidence verifies confirmation, separate named supervisor approval, posting, Odoo sync and retry, then reversal and warehouse return. Independent reconciliation confirms zero remaining stock and reservations. These tests use synthetic data and quiet prerecorded speech where applicable. Physical warehouse microphones and noise performance remain unmeasured.

A separate nine-case cohort estimates **$0.026592 audio-only list-price cost per completed synthetic flow**, allocating all nine attempts over seven completions. Text/context usage, hosting, Enterprise allocation, Odoo operations and ROI remain unmeasured. See [economics methodology](../ECONOMICS.md).

The verified runtime uses Gemini Developer API, React/TypeScript, FastAPI and a persistent Firestore emulator. Google Cloud Live, Cloud Run, Cloud Firestore, Cloud Logging and the Agent Runtime supervisor registered in Gemini Enterprise remain pending verification.

- [Temporary review sandbox](https://gale-stewart-pole-creature.trycloudflare.com): local host must remain online.
- [Public repository](https://github.com/reddygopalkrishna/docksuno)
- [119-second demo with captions](https://reddygopalkrishna.github.io/docksuno/)
- [Evidence reports](https://github.com/reddygopalkrishna/docksuno/tree/main/docs/evidence)

Prepared for review. Submission is on hold at the user's instruction.
