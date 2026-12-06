# Synthetic voice evidence

These allowlisted JSON reports make the demo claims inspectable without publishing private server configuration. They contain synthetic PO/receipt identifiers, generated speech transcripts, fixture hashes, observed outcomes and measured session metrics. They do not establish physical microphone, warehouse noise or population accuracy.

- `original-five-case-summary.json` preserves the original fixed set: three complete flows and two failures. Later recovery runs do not replace those failures.
- `original-four-locale-summary.json` preserves the separately fixed English/Hindi/Kannada/Telugu matrix: two complete flows and two failures. Regional cases can require explicit repeated speech before saving a new received total.
- Named retest/recovery files show subsequent changes separately. A report is successful only when `verified` is true and `stage` is `complete`; a partial or timed-out file remains a failure/incomplete run.
- `browser-demo.json` corresponds to the recorded receipt: generated worker WAV input, actual Gemini audio, then actual browser confirmation, supervisor approval, posting and retry in separate demo role sessions. Synthetic stock was reversed after capture. This is an edited demonstration, not a continuous human microphone recording.

The model/provider/database fields identify the environment actually tested. Gemini Developer API plus a Firestore emulator does not verify Google Cloud deployment or Gemini Enterprise registration. A first-audio measurement applies to that session's greeting only, not total handling time or a general latency estimate. No measured cost or warehouse savings claim is made.

`scripts/export_evidence.py` exports explicit fields from the retained private reports and records source hashes. It omits authentication, headers, readback authorization tokens, private paths and raw audio. Private source reports and most generated recordings remain in ignored `.local/`. The two exact synthetic English inputs for the named-cookie proof are now intentionally published under `fixtures/voice/`, with hashes and provenance, and work with `scripts/verify_live.py --credentials-file`. Other regional/private recordings are not supplied by those two fixtures. The visible demo video includes the English test speech.

See [voice reliability](../VOICE_RELIABILITY.md), [verification](../VERIFICATION.md) and the [evaluation protocol](../EVALUATION.md) for scope and remaining human/noise evaluation.

## Named authentication and real synthetic WMS

- `named-auth-verification.json` records 240 automated checks and independent stock reconciliation after the actual named-role browser flow.
- `auth-browser-integration.json` records operator/supervisor login handoff, revision-safe post/retry and real Odoo synchronization/return in the browser.
- `public-named-auth-release.json` records actual HTTPS cookie/CSRF/Origin/role checks and one unchanged English native WAV flow through the public URL, including Odoo duplicate-safe sync and reversal. Automated API review actions are labeled separately from browser taps.
- `wms-integration.json`, `wms-http-integration.json` and the browser WMS reports cover actual self-hosted Odoo stock transfers, failures, retry and reversal with synthetic products. They do not claim customer integration or cross-system atomicity.
- `economics-resources.json` contains measured resource units and transparent estimates, not an invoice or proven warehouse ROI. The independent audio-verifier probe/diagnostic reports are feasibility experiments and do not replace failed Live tests.
- `product-film-review.json` records the two product films, source provenance, file hashes, visual checks and measured audio levels.
- `release-publication.json` records the published source revision, public media checks and the continuing hold on Hack2skill submission.

Private session cookies, CSRF tokens, passwords, billing/support details and raw provider account responses are excluded.
