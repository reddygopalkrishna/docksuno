# PS 02 capability and evidence map

Checked against the user's pasted full **PS 02 — Voice-Driven Agentic Workflow Automation** modal and the [official event page](https://hack2skill.com/event/buildwithgemini/#problems), 6 December 2026. This table distinguishes implemented prototype behavior from unverified field performance and external deployment gates. Backend mocks are acceptable in PS02; Gemini Enterprise remains an overall programme requirement and 25% judging criterion.

Target: a receiving clerk at a warehouse dock, using a phone/tablet or shared computer. Friction: transcribing carton counts and damage, checking PO lines, obtaining approval and posting consistent stock/discrepancy records. Core transaction: 100 tea cartons expected, 98 received, damage corrected5→2, yielding96 saleable/2 quarantined/2 missing; a second biscuit line demonstrates multi-line handling.

| PS02 capability / demonstration | Actual implementation and evidence | Status / remaining proof |
|---|---|---|
| Native real-time audio input/output | Python ADK with real Developer API `gemini-4-live`; retained native PCM, transcripts and receipt revisions; [voice report](VOICE_RELIABILITY.md), [browser report](evidence/browser-demo.json) | **Verified synthetic native voice**; Google Cloud provider still unverified |
| Natural turns, interruption and correction | Saved damage correction5→2; real provider interruption and bounded busy-readback retry in barge-in run | **Verified bounded case**; broad conversational resilience unmeasured |
| Sub-second responses / visible latency | Native greeting metric in UI; fresh nine-session median1509.2ms, range1262.8–2013.4ms; [resource evidence](evidence/economics-resources.json) | **Measured; sub-second target not achieved**. Metric is greeting latency, not all turn responses |
| Indic / code-switched input and local terminology | Locale-conditioned sessions en/hi/te/kn; repeat verification of regional received counts; retained regional speech and explicit recovery evidence | **Partial / experimental**. Fresh selected-language set2/4 complete (English/Hindi); earlier set2/4 (English/Kannada). Separate Telugu recovery is not first-attempt success |
| Tool/API calls and connected backend action | ADK PO/receipt tools call guarded FastAPI service; Firestore emulator writes; separate authenticated connector creates actual Odoo stock pickings/moves | **Verified synthetic backend plus real self-hosted Odoo WMS**; [integration evidence](WMS_INTEGRATION.md). No customer WMS or deployed cloud integration |
| Multi-step orchestration / contextual next action | PO lookup → counts → correction → exact revision readback → tap confirmation → supervisor approval → atomic post → receipt result; incomplete/ambiguous inputs request clarification | **Verified workflow**; approvals deliberately remain separate human actions |
| Exceptions and uncertainty | Unknown items/counts rejected; stale revision/permission failures; duplicates return same IDs; disconnect recovery preserves draft | **Verified targeted tests and retained failures**. Transcript validation cannot prove ASR heard the spoken number correctly |
| Human approval and authorization | Operator confirmation and supervisor review tied to exact revision; browser demo uses separate role sessions | **Verified demo authorization**; shared role credentials are not employee SSO or per-person audit identity |
| Confirmation, correction and undo | Native exact readback precedes explicit confirmation; corrections invalidate approvals; one transaction posts; audited reversal restores synthetic stock | **Verified emulator tests/native+browser flow**, including duplicate retry |
| Workflow visibility | Visible transcript, agent action timeline, saved counts/revision, review and result; backend structured outcome/latency logs | **Verified local UI/logs**; Cloud Logging query and hosted Runtime logs not verified |
| Voice confirmation of final outcome | Browser speech synthesis announces posted receipt; native Gemini handles count conversation and canonical pre-post readback | **Partial**: post-result speech is a development aid, not verified native Gemini outcome announcement |
| Acoustic/field resilience | Quiet generated audio fixtures; language/phrase safeguards and bounded clarification | **Outstanding**: human microphone, regional accents/local dialects, calibrated dock noise and planned24-case acoustic evaluation |
| Measurable commercial viability | Fresh nine-case cohort7 complete/reversed; full failed-attempt resource accounting, official exact-model prices and transparent allocations in [economics](ECONOMICS.md) | **Partial**: audio-only estimate, no invoice, human baseline, paid adoption, field error reduction or ROI measurement |
| Working prototype / demo | Actual local sandbox and public temporary tunnel; responsive app; edited film uses synthetic worker speech and actual Gemini audio | **Available with local-host dependency**; edited runtime is not labor handling time; tunnel is not Cloud Run |
| Google stack and Enterprise commitment | Cloud deployment dry-runs; pinned Runtime package/schema/import validation; dedicated read-only supervisor tools and registration request verification prepared | **External gate**: active billing/auth, actual Cloud deployment/Live query, existing Enterprise app/admin/quota, Runtime registration and in-app review. [Audit](GOOGLE_INTEGRATION_AUDIT.md) |

## Shortlist reviewer feedback

The approval feedback specifically recognized revision safety and duplicate protection, then requested the following follow-ups. This paraphrase excludes private mail and credit details.

| Feedback | Current response |
|---|---|
| Name the exact Gemini Live model | Verified Developer API `gemini-4-live`; targeted Cloud `gemini-3.8-live` is explicitly separate |
| Support the ₹2.50 net-savings claim with shrinkage and seat costs | [Economics](ECONOMICS.md) includes failed attempts, hosting and license allocation; shrinkage benefit is zero until evidenced; ₹2.50 remains unproven |
| Multi-line POs and a real WMS integration | **Verified** separate private Odoo18 Community Inventory API: real96-saleable/2-quarantine tea and40-biscuit moves, duplicate/payload/failure-retry checks and reversal net-zero. Synthetic data, explicit worker sync, no live customer installation; [evidence](evidence/wms-integration.json) |
| Tap-to-confirm safeguard for noisy conditions | Explicit confirmation after exact readback; correction invalidates old confirmation/approval; does not establish acoustic robustness |
| Telugu-English dock-noise tests | Regional synthetic quiet tests and recovery retained; human dock-noise evaluation remains outstanding |

The optional multi-audience content transformation extension was not implemented. The focused value is a reviewable warehouse transaction with correction and approval safety. No untested language, noise robustness, cloud integration or commercial result is presented as complete.
