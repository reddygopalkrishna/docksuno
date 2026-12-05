# Build plan

1. Documents and shared API contract.
2. Firestore emulator, FastAPI domain transactions and meaningful tests.
3. Receiving/supervisor/inventory UI and labeled browser voice/transcript mode.
4. Native Gemini Live transport, ADK tools and interruption coordination.
5. Run workflow and browser checks, fix integration failures, persist emulator state.
6. Produce README, evaluation results, demo script and cloud deployment/runbook.

Definition of local completion: a browser user can create a delivery, capture counts, correct five damaged to two, complete all PO lines, hear/review readback, confirm, approve with a separate supervisor session, post and retry without duplicate stock; rejection and reversal are visible. Tests must run against the real Firestore emulator.

Cloud gates: valid project/billing and service access, native Live smoke test, Cloud Run reachable URL, Firestore deployed smoke test, Agent Runtime deployment, Gemini Enterprise registration and authenticated supervisor review. Never mark these gates complete based on source code alone.
