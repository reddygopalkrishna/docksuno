# Native voice reliability regression

## Implemented safeguards and interaction

- Bind quantities to named PO products and to received/damaged fields, rather than accepting any number appearing anywhere in the utterance.
- Use PO names/SKUs/explicit aliases. A narrowly scoped observed `T98` transcription is interpreted as `Tea 98` only when this PO contains the tea item. Unnamed leading counts on multi-item POs require clarification.
- Preserve final input transcript segments and replace partial fragments without doubling their text. Reset an ambiguity latch for a genuinely new utterance, including finished-only transcript events.
- Respect explicit negation and correction wording. Unsupported phrases and embedded unknown products ask for a repeat; they do not weaken count validation.
- Configure native speech start/end detection and keep the prerecorded harness streaming silence long enough for turn ending. Browser microphone streaming stays continuous.
- Show PO product names beside the microphone, distinguish connection from readiness, and cue speaking after initial greeting playback.
- Keep the full operator/assistant conversation visible. Untouched native conversation cannot be reapplied through the typed-count API; deliberate editing is required.
- Human confirmation, supervisor identity/revision checks and atomic/idempotent posting remain mandatory.

## Fixed regression protocol

Before execution, the five cases were written to `.local/voice-reliability/protocol.json`. Each uses the configured real Gemini model and Firestore emulator, with generated 16kHz PCM input:

1. Explicit product names: initial tea98/5 and biscuits40/0, correction tea98/2.
2. Repeat the same speech in a fresh session.
3. Repeat again in a fresh session.
4. Original short-name speech; if first turn is unclear, one explicit full-name spoken clarification, then correction.
5. Explicit-name speech with correction while the assistant is speaking; require an actual provider interruption event.

Every completed case must validate native readback, simulate separate operator confirmation/supervisor approval, post, retry with identical IDs and reverse its synthetic stock contribution. All failures remain in the report. Case4 records first-turn correctness separately from recovery. This is a small synthetic regression set, not the planned 24-case acoustic pilot, human microphone testing or a warehouse accuracy estimate.

## Browser verification

`VOICE-REPAIRED-BROWSER-01` used sample transcript input and actual native Gemini readback. After browser playback completed, stopping the microphone enabled the explicit confirmation. Supervisor approval, posting, retry and audited reversal passed for `RCV-9898ABD65A` / `CASE-9898ABD65A`. Console errors: none observed. This browser run does not establish acoustic recognition accuracy.

## Evidence

Raw per-case reports and fixture hashes are retained in `.local/voice-reliability/`, with aggregate results in `summary.json`. Exact measured results are appended after the fixed set finishes. Earlier five exploratory failures/successes remain separately recorded in VERIFICATION.md.

## Fixed-set measured results

| Case | Result | Receipt | Note |
|---|---|---|---|
| explicit-1 | PASS | `RCV-B31E4AC303` | Full native flow through audited reversal |
| explicit-2 | PASS | `RCV-E81A68A6EB` | Full native flow through audited reversal |
| explicit-3 | PASS | `RCV-03066C19CD` | Full native flow through audited reversal |
| short-name-recovery | FAIL | `4502b2103a7643db95f487066c2588fc` | Initial and corrected counts saved; provider internal1011 disconnected before readback |
| barge-in | FAIL | `ebc0f8abe7e246218f2d609b30f74fd8` | Provider internal1011 disconnected during greeting; interruption not evaluated |

The fixed set completed **3/5 full flows**, with all three explicit-name repetitions passing. The short-name case recognized its first input correctly, so the optional clarification branch was not exercised. Its correction was saved at revision3 before disconnection. The other failed session never reached count input. These failures must remain in the denominator. Both logs show provider1011 internal errors; no inventory was posted by either failed session. Recovery/retest results are separate evidence and do not turn this set into5/5.

## Provider-disconnection recovery

The API now distinguishes temporary provider failures (including observed websocket1011) from missing credentials. It returns a sanitized retryable message telling the worker that saved counts remain available and to restart voice. No raw provider exception or credential reaches the UI. The smoke harness supports `--resume-receipt` only for unconfirmed synthetic LIVE-SMOKE receipts matching the corrected scenario.

The separate recovery run reconnected to receipt `4502b2103a7643db95f487066c2588fc` from the failed fixed-set case, verified saved98/2 and40/0 counts, completed native readback, confirmation, supervisor approval, posting, duplicate retry and reversal. Evidence: `.local/voice-reliability/resume-short-name.json`. This proves recovery from the preserved draft; it does not erase the original failure or represent a new recognition test.

## Interruption/readback queue race

The first separate barge-in retest observed a real interruption and saved correct counts, but an intermediate provider turn-complete event caused readback to be requested while correction speech was still active. The server rejected it safely; the client/harness initially lost the request. That failed retest remains in `barge-in-retest.json`.

The server now marks this condition `readback_busy`. The browser retains the exact pending revision until `readback_start`, permits at most two retries after a later turn-complete event, cancels on interruption/revision change/stop, and acknowledges playback once per token. The harness records retries separately. The final full barge-in run passed with one actual interruption and one busy retry, then native exact readback, separate confirmation/approval, commit, identical retry and reversal. Receipt: `16bbdc67b8d147c7981a0595e6cb4501`. Evidence: `.local/voice-reliability/barge-in-final.json`.

## Sarvam decision

Sarvam speech recognition is a possible optional regional input adapter, not a required dependency or a verified improvement. Its official speech documentation lists Telugu/Hindi, code-mixed speech and key-term prompting: https://www.sarvam.ai/apis/speech-to-text . Compare the same recorded product/count/correction utterances before choosing; report item/count errors, clarification rate, complete-flow success, latency and cost. Do not claim better warehouse accuracy from vendor capability descriptions. Keep the submitted Gemini Live path and Gemini/ADK/Enterprise commitments explicit. The current Gemini provider1011 disconnections and client readback queue race are separate from speech-recognition accuracy and would not be solved merely by changing transcription providers.

## Regional shorthand and written review follow-up

The first completed post-fix Telugu mixed test failed safely (`telugu-mixed-final.json`, receipt `46e1ae6d82284f868a846ec5c6dab4ec`). Its transcript named both products and their counts but omitted the received/arrived verb. An earlier run of the same fixture had included `వచ్చాయి` (arrived). This exposed both transcription variability and an overly narrow accepted receiving phrase. The earlier failure remains preserved.

A subsequent scoped grammar addition accepts a named item with exactly one leading unit-qualified total and one explicit damaged quantity, for example “Assam Tea98 cartons,5 cartons damaged.” Both quantities must be spoken; extra numbers/fields, unknown nouns, unsupported units and ambiguous negation still require clarification. Known negation may retain a previously saved received total, never infer a new one. Telugu carton units, observed product aliases and known save phrases are included. Attached known names such as Tea98 are accepted without matching unrelated names like teapot.

Selecting Telugu adds a bilingual written review of the exact saved receipt revision. It shows received, damaged, saleable, quarantined and missing quantities and clearly states that spoken readback remains English. Browser verification on `TELUGU-REVIEW-UI-01` displayed98/2/96/2/2 for tea and40/0/40/0/0 for biscuits. Confirmation stayed disabled until a separate review action. Desktop and390px phone layouts were inspected; no horizontal overflow was observed. Evidence: `.local/voice-reliability/telugu-review.jpg`.

The unchanged Telugu mixed fixture and one English regression are rerun separately after this grammar addition. Results below must remain separate from the earlier fixed set and its failures.

## Final regional follow-up outcome

After the shorthand/units feature, the unchanged mixed Telugu fixture exposed a different recognition error: intended98 was transcribed as90, and the draft became90 received/5 damaged (biscuits40/0). The validator can enforce agreement with a transcript but cannot prove that ASR heard the correct number. This draft was never confirmed or posted. The failed initial-count predicate and raw transcripts remain in `regional-telugu-regression.json`; no fixture was adapted to make the run pass.

This remaining number-recognition error is a reason to compare Sarvam and Gemini on identical human Telugu recordings, not evidence that Sarvam is already better. Localized written review does not establish regional speech accuracy. The English control and exact final per-run status are recorded alongside this report.

The final English control passed the entire native flow through reversal on receipt `5e43adaf127c44fc890a4455228b927d`. The final Telugu failure is receipt `88945f95d9574350a2ae74a573b47de5`, draft revision2, with null confirmation, approval and result. Release checks:125 backend tests and25 frontend tests passed, plus TypeScript/Vite and Docker builds.
