# Native voice reliability regression

Current measured status: the most recent five-case English set passed **5/5**. The latest full four-language set passed **2/4** (English and Kannada); Hindi correction recognition and ambiguous Telugu numbers remain unresolved in that set. All earlier failures and separately assisted successes are retained below. Current validation: **193 tests and production build passed**. See [the latest matrix](#repeat-instruction-alignment-and-one-new-matrix) for exact outcomes and limitations.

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

The final English control passed the entire native flow through reversal on receipt `5e43adaf127c44fc890a4455228b927d`. The final Telugu failure is receipt `88945f95d9574350a2ae74a573b47de5`, draft revision2, with null confirmation, approval and result. Release checks:125 backend tests and 25 frontend tests passed, plus TypeScript/Vite and Docker builds.

## Selected-language integration and measured recovery (6 December)

The language selector now reaches the native WebSocket session as a validated `locale` (`en-IN`, `hi-IN`, `te-IN`, `kn-IN`). It previously affected only browser recognition. Native sessions condition their prompt and supported speech-language setting on the selected language. The Developer API does **not** receive `input_audio_transcription.language_codes`, because the installed SDK rejects that field for this provider; the Vertex path configures those hints separately. See the official [Live voice/language documentation](https://aistudio.google.com/docs/live-api/capabilities#change-voice-and-language) and [Google Cloud language configuration](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/live-api/configure-language-voice).

Hindi, Telugu and Kannada remain labeled **experimental**. New received totals in these selected locales require matching values across two distinct worker utterances before being saved. A model tool retry is not a second utterance; conflicting 90 then 98 requires a further 98, and a concurrent revision change discards provisional evidence. This prevents saving a single provisional number, but repeated ASR mistakes remain possible. It does not replace exact receipt review, human confirmation or supervisor approval. Already-saved received totals may be retained during an explicit damage-only correction.

The fixed four-case protocol was saved before execution in `.local/locale-matrix/protocol.json`. All cases used actual Gemini Developer API `gemini-4-live`, quiet synthetic 16kHz PCM, 3s trailing silence, the Firestore emulator, and automatic API actions simulating separate operator/supervisor review. Hindi/Kannada fixtures came from macOS voices Lekha/Soumya; their exact text, hashes and 600ms leading silence are recorded in `.local/audio/regional-v2/manifest.json`. Telugu used the unchanged earlier mixed-language fixture. These are **not** human warehouse/noise tests. Reports and native audio are retained under `.local/locale-matrix/`.

| Selected language | Fixed-case result | Receipt | Actual observation |
|---|---|---|---|
| English | PASS | `50175c2ff9b44d80ab108fd68af9db6f` | Initial98/5+40/0, correction98/2, exact native readback, confirmation/approval, post/retry/reversal |
| Hindi | FAIL | `c31085d8ca3142b6b1534bcf93c33079` | ASR counts correct, but exact trailing command `यह गिनती सेव करो` was not accepted; all three bounded utterances remained unsaved |
| Kannada | PASS | `50b92855dd7e4c7f83e8978f32a5867a` | Correct counts saved after one explicit repeat, damaged5→2, native readback and full workflow through reversal |
| Telugu | FAIL | `afce49c9fe134c7f9864af28a641ae36` | Correct initial 98/5+40/0 after one repeat; complex correction ASR included unknown `టైప్ కాదు`, so correction was rejected and nothing posted |

The original selected-language matrix remains **2/4 complete flows**. A regional `first_turn_counts_correct:false` can mean the repetition safeguard intentionally withheld a correctly recognized first count; it is not an ASR accuracy score. Every report includes raw transcripts and explicit repeat attempts.

### Separate fixes and recovery runs

- **Hindi exact-command fix:** added only the known `यह गिनती सेव करो` variant. Tests continue rejecting unknown product nouns and embedded extra counts. The unchanged Hindi WAV retest passed the full flow after two explicit repeats, receipt `2576b526efac40858dbc1febe537c8a3`. Evidence: `hindi-command-fix-retest.json`. The original failed Hindi case stays in the fixed denominator.
- **Telugu clarification:** the original ambiguous correction remains rejected. A new, clearly labeled Geeta synthetic utterance says only `Assam Tea రెండు డ్యామేజ్.`; provenance/hash is in `.local/audio/regional-v2/te-IN-short-correction-manifest.json`. Two recovery attempts failed before mutation: one exposed the legitimate ASR spelling `డ్యామేజ్డ్`, and the next exposed a native instruction that still unnecessarily requested both quantities. Both reports remain (`telugu-short-correction-recovery.json`, `telugu-short-alias-fix-recovery.json`).
- **Final Telugu recovery:** added the exact damaged-word alias and fixed the actual native instruction to fetch/preserve an already-saved received total during damage-only corrections. Guard tests still reject unknown `టైప్ కాదు`, invented received totals and damage-only input when no received total exists. The same short WAV then corrected the **original failed draft**, retaining 98 received and setting 2 damaged. A second native connection completed exact canonical readback, simulated operator confirmation/supervisor approval, posting, duplicate retry and reversal (`RCV-AFCE49C9FE`). Evidence: `telugu-short-native-instruction-recovery.json` and its `-workflow.json`. This proves explicit recovery, not first-attempt Telugu success.

Native greeting/clarification responses were observed in the selected Hindi, Kannada and Telugu languages. Canonical spoken receipt readback and approval labels remain English; the Telugu written count-review panel is separate. One synthetic case per language and these recorded recovery attempts cannot establish broad regional-language or acoustic accuracy. No Sarvam/other vendor integration was added. The planned 24-case acoustic evaluation remains outstanding.

Final voice-focused checks: 104 backend voice tests passed, including mocked ADK Runner assertions on the actual native instruction/configuration, distinct-utterance repetition, locale validation, exact regional terms and revision/approval guards. Frontend 25 tests and production build passed for language-selector/session plumbing; the broader release checks are maintained in VERIFICATION.md.

The verified native audio covers count/correction conversation and canonical receipt readback. After posting, App.commit() announces the receipt result with browser speech synthesis (`speakReadback`); this remains a labeled development aid, not a verified native Gemini receipt announcement.

## Fresh post-fix regressions and focused regional fixes

A new protocol was declared before execution at `.local/postfix-regression-20261206/protocol.json`, recording source hashes, unchanged fixture hashes, a maximum of two concurrent native sessions, no harness provider reconnects, and at most two readback-busy retries. The five English cases ran before the fresh four-language matrix. Previous results above were not overwritten.

**The new English set passed 5/5 complete flows.** All five saved the expected initial and corrected counts on the first spoken attempt. The barge-in case observed one actual interruption and one bounded readback-busy retry; the other cases needed no retry or spoken clarification. All completed canonical native readback, simulated separate human-role review, posting, duplicate retry and audited reversal.

| New English case | Receipt | Spoken assistance / runtime retry |
|---|---|---|
| Explicit1 | `9cec16fbd1b34104b225bbe77ecc0272` | None |
| Explicit2 | `2ba4649b1e184ac4886b0584f8b3a878` | None |
| Explicit3 | `82d5e81f32f94a2dab7640bdc76c7455` | None |
| Original short-name input | `df0dffac724d4a0b8e845f1c2a5fadcf` | Optional clarification not needed |
| Barge-in | `5785fa275b0441fd89a0dd1712acd295` | One actual interruption; one readback-busy retry |

**The fresh four-language set completed 2/4 flows**, retained separately from both the earlier 2/4 and subsequent focused fixes:

| Fresh locale case | Result | Receipt | Observation |
|---|---|---|---|
| English | PASS | `f84e93ff10eb43cc8de18ac40bcc6d23` | First-attempt initial and correction; full flow |
| Hindi | PASS | `2a2d441d4a544cde8d0ef8eeab0749a6` | Two explicit initial repeats; correction first attempt; full flow |
| Kannada | FAIL | `aa74e8fc5bdf47f0b3e29df23a31fa02` | Counts were transcribed correctly, but known biscuit-name spelling `ಬಿಸ್ಕೆತ್ತುಗಳು` was outside the exact alias vocabulary; no counts saved |
| Telugu | FAIL | `6937971cd35c4845b370423ae30bfafd` | Three correct count transcripts did not produce a saved initial revision within the bounded two repeats; correction and its optional clarification were never reached |

### Runtime and vocabulary corrections

The regional repeat tracker previously recorded evidence only when the model invoked a count tool. That made progress depend on tool timing: a conversational request to repeat could occur before any provisional quantity was recorded. The tracker now independently records strictly parsed completed worker utterances, without writing a receipt. Tool calls still validate named products, exact fields, revision and the latest utterance before any draft mutation. Duplicate events in one utterance do not count twice; conflicting values and revision changes reset confirmation evidence. Mocked native-runtime tests cover a model that calls immediately and one that waits until after the second worker utterance. This is a demonstrated design flaw; the old failed Telugu session lacked tool diagnostics, so it cannot establish the sole cause of that particular failure.

Native count tools now emit sanitized outcome/reason/worker-utterance diagnostics to structured logs and the test harness. The model is instructed not to claim counts are saved before a successful tool response. These changes do not confer operator confirmation, supervisor approval or inventory posting rights.

Kannada fixes remain narrowly scoped: exact known biscuit and carton spellings, plus the Kannada plural suffix `ಗಳು` only immediately after a known PO alias. Attached suffix removal is limited to ASCII/code-switched names; native names require a separated suffix so existing Kannada names are preserved. Unknown product names, longer suffix words, extra quantities and altered counts remain rejected. The suffix regression tests caught an overly broad first implementation before any provider execution; it was corrected before the separate retest.

### Separately declared outcomes after those fixes

| Protocol / case | Result | Receipt | Recorded assistance |
|---|---|---|---|
| `regional-repeat-retest-20261206` / Kannada | FAIL | `e6545cb66471453986436bded69a21b8` | Two repeats exhausted; observed carton spelling `ಕಾರಟನ್` required an exact unit alias; no counts saved |
| Same protocol / Telugu | PASS | `07004dfbb84d45d88ec7260705af6359` | Two initial repeats, then one predeclared short damaged-only clarification after rejecting the ambiguous long correction; full flow/reversal |
| Same protocol / English control | PASS | `30910b9fa9364d598b121c8f6c8f4b24` | First-attempt counts/correction; full flow/reversal |
| `kannada-unit-retest-20261206` | FAIL | `d500621bbaf2457c8e1c379a0de135eb` | First two transcripts had `Butter Biscuits ಗಳು`; the third was clear but provided only one accepted total observation; no counts saved |
| `kannada-plural-retest-20261206` | PASS | `21743d766c614ab892589bc25e5f8398` | One required initial repeat; correction first attempt; native readback and full flow/reversal |

Each protocol and per-attempt report is under the corresponding `.local/` directory, with raw transcripts, tool outcomes where available, fixture hashes and native/input audio. There were no harness provider reconnects in these sets. The Telugu focused pass used its declared short correction; the original ambiguous utterance was never silently accepted. The final Kannada case used the original unchanged Kannada WAVs.

The separate successes show that each tested language has completed a synthetic flow with the stated assistance. **They must not be merged into a claimed 4/4 result for either failed four-language matrix.** A regional first-turn save withheld by the repetition policy is not an ASR accuracy estimate. These small quiet synthetic tests still do not establish human warehouse/noise performance, full localization or the planned 24-case acoustic evaluation.

Final checks after the scoped fixes: **158 backend tests, 25 frontend tests (183 total), and the production frontend build passed**. The supervisor-agent fallback was separately updated to the current configured deployment model family (`gemini-3.8-flash`); native Developer API test sessions continued using `gemini-4-live`. No cloud/Enterprise deployment is established by these local tests.

## Final frozen-source four-language matrix

The final full matrix was declared before execution in `.local/final-locale-matrix-20261206/protocol.json`. All four cases used the exact frozen voice/agent/harness source hashes, the original unchanged WAV hashes, one native session per case, the existing bounded initial-repeat policy and the predeclared short Telugu correction clarification. No case was rerun. This is a new complete matrix, not a combination of earlier focused successes.

**Actual result: 2/4 complete flows.**

| Language | Result | Receipt | Assistance and outcome |
|---|---|---|---|
| English | PASS | `6d0def4b1c224ce188c8b1847d3dda48` | Initial counts and correction first attempt; native readback, separate API role review, post/retry/reversal |
| Hindi | FAIL | `a7a44382315d4d9589a4b4dc2462433b` | Two explicit initial repeats exhausted; no counts saved |
| Kannada | PASS | `ceed7392225c4f118c43731b99841169` | One required initial repeat; correction first attempt; native readback and full workflow/reversal |
| Telugu | FAIL | `579d4657963b4ef08148447c7d972788` | Two explicit initial repeats exhausted; no counts saved; correction and its optional short clarification were not reached |

The Hindi and Telugu failures have a specific remaining interaction mismatch. All three worker transcripts correctly contain 98 received/5 damaged and 40 received/0 damaged. The first count tool returns the required-repeat warning, but the model then insists that the worker say individual digits such as “nine eight” and “four zero.” The unchanged prerecorded repeats say the whole numbers again. Diagnostics show **no subsequent count-tool invocation**, even though the server repeat tracker accepts matching values across distinct utterances. This is model enforcement of a stricter repeat format than the backend requires, not an observed ASR number error or provider disconnection in these two cases.

Both failed receipts were checked directly after the run: draft revision 1, all counts null, confirmation/approval/result null. No inventory was posted. There were no harness provider reconnects or readback-busy retries in this final matrix. Raw transcripts, tool outcomes, audio and all failures remain under `.local/final-locale-matrix-20261206/`.

A future change should align the spoken repeat request with the server contract (matching repeated totals, with digit spelling as a fallback), or test an explicitly digit-spelled clarification as a separately declared assistance protocol. Neither change was made during or after this final matrix. The current evidence supports the new English 5/5 regression and the separately recorded regional successes, but **does not support a 4/4 final language claim**. No further test-until-green runs were performed.

## Repeat-instruction alignment and one new matrix

The concrete format mismatch above was corrected in one scoped change: the actual native regional prompt, tool repeat message and UI hint now accept matching totals in ordinary number speech. Individual digits are an optional clarification aid, not a new requirement. The agent is explicitly told to call the count tool after each new valid count utterance and let the backend enforce the repetition rule. Numeric evidence, distinct-utterance handling, revision checks and human approval rules were unchanged. Native Runner tests assert the composed prompt and the tool message; the UI test checks the matching hint.

One new full four-language protocol was declared at `.local/normal-repeat-locale-matrix-20261206/protocol.json`. It reused the original WAV hashes and exactly the same bounded initial-repeat/optional Telugu correction policy. Each case ran once. Source hashes were checked again after completion and remained unchanged.

**Measured result: 2/4 complete flows.** The original format mismatch no longer blocked the Hindi ordinary-number repeat, but this run exposed different recognition errors.

| Language | Result | Receipt | Actual observation |
|---|---|---|---|
| English | PASS | `71442e0c73f642acbcb43f5540987b42` | Initial/correction first attempt; native readback, review, post/retry/reversal |
| Hindi | FAIL | `94beafd27526490a8512e7e918600fe4` | Ordinary initial repeat saved correctly after one repeat. Correction WAV intended 2 damaged, but ASR transcribed 5; saved draft stayed 98/5 rather than 98/2. Assistant conversation incorrectly claimed 2. Harness detected the saved-count mismatch before readback/confirmation/posting. |
| Kannada | PASS | `bb6cf1b3831445f8be766745ddfd94fd` | One required initial repeat; correction first attempt; native readback and full workflow/reversal |
| Telugu | FAIL | `2007cf72d6cd44d48a9418083ee6a65a` | All three initial attempts produced ambiguous extra/split numbers: tea “90,8” and biscuits “40,3.” The strict evidence guard rejected them; correction was not reached. |

Direct receipt checks confirmed Hindi remained an unconfirmed/unapproved draft at revision 3 with 98/5 and 40/0; Telugu remained draft revision 1 with all counts null. Both had null posting results. No inventory was posted by either failed case. No harness reconnects or readback-busy retries were used. Every transcript, tool outcome, fixture hash and audio artifact remains in the new directory; no failed case was rerun.

The remaining demonstrated issue is variable regional speech recognition and disagreement between conversational speech and saved counts. A correct-looking spoken response is not proof of a successful correction. Canonical revision-bound readback, displayed quantities and human confirmation/approval therefore remain necessary. Do not coerce “90,8” into 98 or discard an unexplained 3 to make a test pass. These outcomes do not establish 4/4 regional reliability; earlier successful focused runs remain separate evidence. No further test-until-green loop followed this matrix.

Validation for this exact prompt/UI change: **168 backend tests and 25 frontend tests (193 total) passed, plus the production frontend build**. Cloud/Enterprise completion and human/noise evaluation are separate gates.
