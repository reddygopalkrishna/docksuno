# Synthetic voice evidence

These allowlisted JSON reports make the demo claims inspectable without publishing private server configuration. They contain synthetic PO/receipt identifiers, generated speech transcripts, fixture hashes, observed outcomes and measured session metrics. They do not establish physical microphone, warehouse noise or population accuracy.

- `original-five-case-summary.json` preserves the original fixed set: three complete flows and two failures. Later recovery runs do not replace those failures.
- `original-four-locale-summary.json` preserves the separately fixed English/Hindi/Kannada/Telugu matrix: two complete flows and two failures. Regional cases can require explicit repeated speech before saving a new received total.
- Named retest/recovery files show subsequent changes separately. A report is successful only when `verified` is true and `stage` is `complete`; a partial or timed-out file remains a failure/incomplete run.
- `browser-demo.json` corresponds to the recorded receipt: generated worker WAV input, actual Gemini audio, then actual browser confirmation, supervisor approval, posting and retry in separate demo role sessions. Synthetic stock was reversed after capture. This is an edited demonstration, not a continuous human microphone recording.

The model/provider/database fields identify the environment actually tested. Gemini Developer API plus a Firestore emulator does not verify Google Cloud deployment or Gemini Enterprise registration. A first-audio measurement applies to that session's greeting only, not total handling time or a general latency estimate. No measured cost or warehouse savings claim is made.

`scripts/export_evidence.py` exports explicit fields from the retained private reports and records source hashes. It omits authentication, headers, readback authorization tokens, private paths and raw audio. The source reports and generated WAV fixtures remain in the ignored `.local/` workspace. Exact fixture hashes allow the local operator to check unchanged inputs; the public repository alone cannot reproduce those private recordings. The visible demo video includes the English test speech.

See [voice reliability](../VOICE_RELIABILITY.md), [verification](../VERIFICATION.md) and the [evaluation protocol](../EVALUATION.md) for scope and remaining human/noise evaluation.
