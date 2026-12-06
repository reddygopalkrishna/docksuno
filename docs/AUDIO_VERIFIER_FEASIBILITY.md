# Independent Google audio verification probe

Latest separate diagnostic: **3/4 usable responses**, including count interpretations that differ from the retained Live Hindi correction and Telugu initial errors. One call returned HTTP504, and measured latency was 37–59 seconds. This is limited feasibility evidence, **not production integration or a change to native Live accuracy results**.

**6 December 2026 — feasibility not established.** This was a separate four-file experiment, not a production change, fallback integration or replacement for the retained native Live2/4 result.

Google documents `gemini-3.8-flash` as accepting audio and supporting structured text output. A read-only SDK model lookup using the existing private Google key confirmed `models/gemini-3.8-flash` and `generateContent` support. [Official model capabilities](https://aistudio.google.com/docs/models/gemini-3.8-flash)

Before execution, the protocol fixed four unchanged WAVs: original Hindi initial/correction and Telugu mixed initial/correction. The same prompt supplied only the two product names, count-field schema, instructions to preserve corrections and return null for unclear counts. It supplied **no expected quantities, existing receipt state or filename hint**. Each file had one GenerateContent invocation; SDK retry attempts were set to1, meaning no retries. No Live session, receipt write or approval occurred.

| File | Outcome | Elapsed time |
|---|---|---:|
| Hindi initial | Usable structured output; tea98 received/5 damaged and biscuits40/0 agree with the retained TTS provenance |5267.7ms |
| Hindi correction | TypeError caught; no usable output retained |8001.8ms |
| Telugu initial | TypeError caught; no usable output retained |4471.3ms |
| Telugu correction | TypeError caught; no usable output retained |4899.3ms |

The successful response returned model version `gemini-3.8-flash`, raw Hindi transcription and usage:381 prompt tokens (169 text,212 audio),213 candidate tokens and194 thinking tokens;788 total. These are provider-reported units for **that response only**, not full-probe cost or invoice data.

**Logging limitation:** the original harness attempted JSON parsing before retaining the full response envelope, usage and traceback. For the three TypeError failures we cannot determine whether the SDK call or subsequent processing failed, nor recover the generated count interpretation. They are unknown outcomes, not proven recognition errors. All four attempts remain recorded; no file was retried to replace a failure.

The evidence therefore does **not** show that this approach catches the observed Hindi correction or Telugu numeric discrepancies. One matched initial utterance cannot establish improvement, latency suitability or robustness. The result remains1 usable response out of 4 attempts, with insufficient evidence for the key correction cases. No numbers were coerced to the fixture targets and native Live failures remain unchanged.

[Protocol, exact prompt/schema, WAV hashes, raw successful output, usage and all failures](evidence/audio-verifier-probe.json) are retained. A separately authorized follow-up would first capture raw response/usage/finish reason **before parsing**, distinguish SDK from parser failures, and repeat a newly declared bounded set. Any future product design must compare independent evidence, reject disagreements and request human clarification; it must not use fixture targets as a correction rule. No such feature is currently implemented.

## Separately authorized diagnostic cohort

The follow-up repaired instrumentation **before** another provider call. 21 deterministic offline tests exercised empty/None candidate shapes, missing text, malformed JSON/schema, thought-only parts, `MAX_TOKENS` (including syntactically valid but truncated output), parser exceptions, and SDK 429 with exactly one HTTP request. The HTTP response hook persists the raw body before SDK/candidate parsing; a second checkpoint stores the SDK envelope, usage and finish reason before extracting JSON. A parser failure therefore cannot erase the response. The old three TypeErrors remain unknown outcomes; reproducing `json.loads(None)` does not prove that was their cause.

The new protocol was declared in `.local/audio-verifier-diagnostic-20261206/protocol.json` with the **same four WAV hashes and exact original prompt/schema**, one call per file and zero retries. No expected quantities, filename, prior transcript or receipt state were sent. The configuration retained temperature 0 and `LOW` thinking, made the output budget explicit at 4096 tokens and requested one candidate. Google documents `LOW` as the lowest supported level for 3.8 Flash; `MINIMAL` is unsupported. The explicit budget is within its documented 65,536 output limit. The old response envelopes were absent, so this change must not be described as proof that the original failures were truncation. [Official model limits and thinking support](https://aistudio.google.com/docs/models/gemini-3.8-flash), [thinking-level guidance](https://aistudio.google.com/docs/thinking).

| Diagnostic file | Actual result | Elapsed time |
|---|---|---:|
| Hindi initial | Usable, `STOP`; tea98/5 and biscuits40/0 match retained Hindi TTS provenance |37,356.0ms |
| Hindi correction | Usable, `STOP`; tea98/2 and biscuits40/0 match retained Hindi TTS provenance |55,100.0ms |
| Telugu initial | Usable, `STOP`; tea98/5 and biscuits40/0 match the declared fixture scenario |57,456.5ms |
| Telugu correction | HTTP504 `DEADLINE_EXCEEDED`; raw error body retained, no output/usage returned |58,924.0ms |

This separate cohort produced **3 usable responses out of 4 attempts**. The three usable outputs match their known scenarios. For Hindi, exact source text and hashes are retained in the TTS manifest. The original Telugu TTS source-text manifest is unavailable, so its comparison is explicitly against the previously declared intended scenario and unchanged audio hash, not a newly invented verbatim source script.

The Hindi correction file is byte-identical to the one that Live transcribed as 5 damaged in the retained failure; this separate call returned 2. The Telugu initial file is byte-identical to the one that Live transcribed with ambiguous extra numbers 90,8 and 40,3; this separate call returned 98 and 40. That is limited positive evidence that another Google audio interpretation **can supply disagreement evidence on these examples**. It is not proof of statistical independence, universal improvement, or a safe rule to substitute one model's numbers for another's. A future verifier should flag disagreements for explicit review, never silently repair them or confer approval.

Feasibility remains limited by the observed 37–59 second elapsed times, the failed Telugu correction call, the tiny synthetic sample and the absence of an implemented integration. The provider reported 1,169 prompt tokens, 626 candidate tokens and 184 thought tokens across the three successful responses, totaling 1,979 tokens. Two successful responses omitted the separate thinking-token field. The failed call returned no usage; it is not counted as zero cost. No invoice/cost estimate is established by these token totals.

**No production voice, receipt, approval, Firestore or deployment code changed for this probe.** The native Live results remain unchanged. No diagnostic file was retried after a failure. The old 1/4 and new 3/4 cohorts remain separate.

[New protocol, exact prompt/schema/configuration, outputs, usage, fixture comparisons and failed attempt](evidence/audio-verifier-diagnostic.json) are retained as a sanitized artifact. Full raw HTTP bodies, SDK envelopes, tracebacks and offline tests remain privately under `.local/audio-verifier-diagnostic-20261206/`.
