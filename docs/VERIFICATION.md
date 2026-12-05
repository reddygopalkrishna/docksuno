# Verification — 5 December 2026

## Automated checks
- 84 Python tests passed against the real Firestore emulator or explicitly mocked voice transport, including deployment preparation, request bounds, multi-line voice tools and transcript-evidence safeguards.
- 14 frontend tests passed, covering interface safeguards, settings keyboard access, actual environment labels, native readback routing, stale callbacks, voice cleanup and provider-mode preference handling.
- TypeScript and Vite production build passed.
- Root Docker image built with the locked Python dependencies and compiled frontend. Local container smoke check serves both the interface and API.
- npm audit reported no vulnerabilities at verification time.

The Python run emits an upstream Starlette/AnyIO deprecation warning and an ADK experimental function-schema warning; no test failures.

## Browser journey observed
Used the actual local interface and real backend with synthetic delivery `DOCK-DEMO-001` on PO 4821.

1. Initial transcript set tea to 98 received, 5 damaged; biscuits to 40 received, 0 damaged.
2. Correction “Wait, tea two damaged” created revision 3: tea 96 saleable, 2 quarantined, 2 missing.
3. Interrupted readback. The backend created revision 4 and the confirmation button remained disabled.
4. Repeated spoken readback. The browser's completion callback marked the current readback reviewed.
5. Tapped confirmation. The screen showed supervisor required and inventory unchanged.
6. Switched to the separately authenticated supervisor demo session and approved revision 4.
7. Posted receipt `RCV-8FBB8FEB05` and case `CASE-8FBB8FEB05`.
8. Retried posting. Same receipt/case identifiers, one posting, tea balance 96 saleable/2 quarantined and biscuit balance 40 saleable/0 quarantined.

Observed transcript processing times of 11–14 ms in this single local browser journey. These are backend transcript-processing observations, not Gemini response latency or a benchmark.

Desktop and phone layouts were inspected. Following the redesign, product rows become labeled count cards at phone width instead of requiring horizontal panning. Approval/recount buttons are 48 pixels tall and settings controls are at least 44 pixels. The browser's zoom resulted in effective CSS widths of 354 and 1309 pixels during the 390/1440 viewport checks; neither tested page overflowed horizontally. A targeted computed-colour audit initially found 54 small-text contrast issues on the receiving screen. After darkening shared muted-text colours, the same audit found zero. This was a targeted check, not a complete WCAG conformance audit. No browser console errors were observed after the final journey.

An additional actual browser journey used `PHONE-RECOUNT-E2E-01`: correction to two damaged cartons, visual review and confirmation, supervisor return-for-recount, native audio playback and interruption (revision 4 to 5), explicit visual fallback review after a native-transcript validation defect, confirmation, supervisor approval, posting, retry and audited reversal. Receipt `RCV-4C339A6A54` and case `CASE-4C339A6A54` retained their identifiers on retry. Reversal restored prior inventory balances (tea 96 saleable/2 quarantine and biscuits 40/0 from the earlier retained demo receipt). The native validation defect is being repaired and requires a fresh live test before claiming native completion.

## Persistence and startup
Created a synthetic persistence-check receipt, stopped the actual emulator container, exported data, restarted/imported and verified the same receipt ID and content. An initial shutdown-export issue was found and fixed using an explicit Firestore export call before JVM termination. Graceful shutdown is tested; abrupt power loss remains outside the emulator's durability guarantee.

## Real Gemini Live — first successful provider test
At 12:06 UTC on 5 December, the server connected through Python ADK to the Gemini Developer API model `gemini-4-live` (`v1beta`) using server-only credentials. The automated smoke test supplied text inputs and received 1,592,644 bytes of native audio. Connection-to-first-audio was 1,828.1 ms for the session greeting; this single observation exceeds the submitted sub-second target and is not a latency distribution.

Gemini invoked tools to record tea 98 received/5 damaged and biscuits 40/0, then corrected tea damage to 2. The resulting tea quantities were 96 saleable, 2 quarantined and 2 missing. Automated API review/confirmation/supervisor approval posted `RCV-D68B6997EF` with case `CASE-D68B6997EF`; retry preserved identifiers and an audited reversal restored the stock contribution. The synthetic delivery is `LIVE-SMOKE-1dc625034350`.

This proves a real provider audio-output/tool session. It does not prove microphone recognition, acoustic noise handling, native readback completion, Google Cloud Vertex access, Enterprise integration or human usability. Firestore remained the local emulator. The updated native readback path requires a further test.

### Native browser readback retest
The first native readback attempt exposed ADK's partial-transcript plus final-full-transcript event shape: appending both duplicated the count sequence and incorrectly rejected correct speech. A regression test now reproduces this provider behavior and the accumulator treats the finished transcription as the final segment.

The repaired path passed in the actual browser on receipt `7b6266d02e3b406283b88099df3994ac`, revision 3: canonical native readback completed at 17:52:38 IST, after exact speech validation and browser playback completion. Connection-to-first-greeting-audio was 1307 ms. Confirmation remained disabled while the microphone was active. Stopping the microphone enabled the separate tap, and tapping confirmation at 17:53:21 sent the exact revision to supervisor review. This reused the draft from the failed WAV attempt; its later manually seeded counts must not be attributed to that failed audio-input test.

The prerecorded audio-input attempt initially timed out with no input transcript or count changes. ADK routed the newer model through the legacy media field. A per-session explicit-audio adapter corrected this while retaining ADK orchestration. The next test exposed concurrent single-line updates against the same revision; the second was safely rejected. An atomic multi-line count tool now applies one utterance in one service update. Failed-attempt diagnostic reports remain in `.local/`; no inventory was posted by those failed attempts.

### Successful PCM input and interruption tests
The full synthetic English audio flow passed on `LIVE-SMOKE-736a73fc60e2` / `RCV-4512244CBD`: two-line spoken counts, correction from 5 damaged to 2, exact native readback, simulated review/confirmation/approval, atomic posting, duplicate retry and reversal. Connection-to-first-greeting-audio was 1562.8 ms; 2,744,650 audio bytes were returned. Evidence: `.local/live-audio-result.json`.

A separate synthetic barge-in test passed with one actual provider interruption, correct final counts, native readback and the same complete workflow through reversal. Receipt ID `f687d7a877ca492588d9b9fac333c85c`; first greeting audio 1309.5 ms and 1,558,084 output audio bytes. Evidence: `.local/live-barge-in-result.json`.

These are generated speech fixtures sent as 16 kHz mono PCM, not recordings from a human microphone or warehouse. A first synthetic Telugu test failed initial recognition: expected 98 tea cartons, but the draft became 95; it remained unconfirmed and inventory was unchanged. That failure is retained in `.local/live-telugu-result.json` and must be included in evaluation reporting.

A second, clearer Telugu-English fixture passed all stages through reversal on `RCV-F3E857C65D` (1204.8 ms to greeting audio). This was a changed exploratory fixture, not a rerun establishing accuracy on the failed original. Report: `.local/live-telugu-mixed-result.json`.

The unsupported Telugu proposal motivated a pre-tool evidence guard: changed quantities must appear in the latest operator transcript, and an unsupported proposal requires a new worker utterance before further mutation. A final English native regression with the guard active passed all stages, including reversal, on receipt `a88cb5155c5f4024af2f180ae676fe25` (1270.6 ms to greeting audio). Report: `.local/live-guarded-english-result.json`.

A Hinglish synthetic fixture with the guard active still failed recognition: intended 98 was transcribed/proposed as 90. Since 90 appeared in the transcript, this illustrates the guard's boundary: it can reject unsupported model quantities, but cannot establish that speech recognition itself is correct. The receipt remained an unconfirmed draft and inventory was unchanged. Report: `.local/live-hinglish-result.json`. A human count review remains mandatory.

These exploratory tests were adapted during debugging and do not constitute the predefined 24-case acoustic evaluation. Do not infer an accuracy rate from the subset of successful runs. No latency distribution, labor-time comparison or full usage/hosting/seat cost has been measured.

## Not yet verified
- Real microphone recognition or dock-noise speech performance.
- Google Cloud Gemini Live access through the submitted Cloud provider; the Developer API test above is a distinct integration.
- The 24-case acoustic pilot, labor savings or per-receipt cost.
- Cloud Run deployment, live Cloud Firestore IAM/behavior or Gemini Enterprise registration.
- A real external WMS integration; local warehouse records are a persistent sandbox.

These pending gates are listed in SUBMISSION.md and must not be described as completed in the final deck or video.
