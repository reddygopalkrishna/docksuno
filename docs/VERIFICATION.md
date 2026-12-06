# Verification — 6 December 2026

## Current published-source checks — 254 automated tests

The final full backend suite passed **208 tests in 19.92 seconds**; the unchanged frontend passed 46 tests and its production build, totaling 254. This includes 14 offline tests for the published named-cookie smoke harness (credentials/roles, HTTP/WS headers, cleanup, report preservation and explicit local-only legacy mode), with no extra provider calls. The deployed application proof previously passed 240 tests (194+46); its production code is unchanged by the harness-only addition. Login 422 responses are sanitized so rejected passwords are never echoed. Historical counts below describe earlier releases.

Actual named-role browser receiving→correction→confirmation→supervisor handoff→posting/retry→Odoo synchronization/reversal passed. The temporary HTTPS application was then rebuilt without restarting Firestore or Odoo. Secure/HttpOnly/SameSite cookies, CSRF/Origin rejection, server roles, logout revocation and legacy bearer rejection passed. After 21 rejected anonymous WebSocket attempts, one declared English fixture session completed native correction, canonical readback, automated separate-role review, stock posting/retry and Odoo reversal; first greeting audio arrived after 1394.3 ms. No provider reconnect or clarification retry was used. Independent reconciliation confirmed zero core/Odoo stock and reservations.

Evidence: [named authentication](evidence/named-auth-verification.json), [actual browser role flow](evidence/auth-browser-integration.json), [public HTTPS/native release](evidence/public-named-auth-release.json). These are synthetic results, not physical-microphone/noise accuracy, employee SSO or Google Cloud/Enterprise proof. The latest regional regression remains 2/4; failures and recoveries remain separate in [voice reliability](VOICE_RELIABILITY.md).

After the normal local development restart, named login/me/logout and 64 retained receipts were verified on port 8000 without provider calls or inventory writes. The public app remained healthy; this check also confirmed the emulator export/import retained seeded identities and receipts.

The named-auth repository/artifact update is currently prepared for coordinated publication. Earlier published commit references below remain historical. Final Hack2skill submission is on user hold even though the form is now accessible.

## Public artifacts and final local restart

Published source and artifacts to the public repository at commit `6cb8880`. GitHub Pages built successfully at https://reddygopalkrishna.github.io/docksuno/ . Anonymous browser playback advanced normally, reporting 116.01 seconds, decoded-ready state, no media error and the English captions track showing. Anonymous HTTP checks returned 200 for the page, MP4, VTT, final deck and one-page brief, with the expected media types. This static page remains available independently of the laptop-hosted interactive sandbox.

Restarted the normal local development services after the final source freeze. Local and public health checks passed; the recorded local and public smoke receipts remained reversed at revision 3 after emulator export/import. The public application source had already been refreshed to the final voice implementation. This restart did not verify any Google Cloud or Enterprise integration.

## Final source checks — 6 December 2026, 10:03 IST

**172 tests passed: 147 backend and 25 frontend.** The final regional correction regressions and actual native Runner instruction assertion are included. The complete frozen backend suite passed in 7.60 seconds: 104 voice, 22 workflow, 9 deployment, 6 sandbox/request bounds, 4 configuration and 2 API tests. The frontend source did not change after its successful 25-test/build run. The final Docker build passed.

The public app container was rebuilt while preserving the same tunnel URL and Firestore data. Installed `voice.py` and `agents.py` SHA256 values exactly matched the frozen source (`96b6274c…` and `28402a1b…`). Public HTML, health and authenticated orders returned 200; unauthenticated mutation returned 401; foreign-origin mutation returned 403. This deliberate replacement reset the documented process voice budget to 20 starts; no provider session was opened during the refresh. Evidence: `.local/review/final-container-check.json`.

The expanded source scan covered 148 publishable paths, including 14 allowlisted `docs/evidence/` JSON reports and `scripts/export_evidence.py`, with zero known credential patterns. The four-commit history scan was also clean. A separate scan of 225 decompressed XML/relation members in the generated PPTX found none. See [security and publication readiness](SECURITY_READINESS.md) for scope and remaining integration gates.

## Static video page verification — 6 December 2026

`docs/index.html` uses no JavaScript dependencies or analytics and points to the final 116.01-second MP4, deck and brief. Five local asset links resolved. Chrome loaded the video with native controls, decoded-ready state and no media error. Desktop and a 390-pixel mobile viewport were visually inspected; the mobile document width was exactly 390 pixels with no horizontal overflow. The temporary viewport override was reset afterward. The default English caption track loaded and an actual caption was visibly rendered at 00:12 during native browser playback; playback was paused after verification. Caption timing is explicitly labeled approximate. The page explicitly labels synthetic worker speech, actual Gemini responses, local hosting dependency and pending Google Cloud integrations. `docs/.nojekyll` is ready for publication from the main branch's `/docs` folder; this verification did not enable GitHub Pages.

## Release checks — 6 December 2026, 09:53 IST

The current source, including the Hindi damaged-count synonym and public-sandbox guards, passed **144 backend tests and 25 frontend tests**. The backend breakdown is 101 voice, 22 workflow, 9 deployment, 6 request/sandbox bounds, 4 configuration and 2 API tests. TypeScript compilation and the Vite production build passed. These checks used the existing Firestore emulator with test-specific collection prefixes; they did not restart services or open provider sessions.

Commands used: `GOOGLE_CLOUD_PROJECT=demo-docksuno FIRESTORE_EMULATOR_HOST=127.0.0.1:8085 backend/.venv/bin/python -m pytest backend/tests -q`, then `npm test` and `npm run build` in `frontend/`. Only the existing upstream Starlette/AnyIO deprecation and ADK experimental-schema warnings were emitted. `npm audit --omit=dev` reported zero known vulnerabilities in production dependencies at this check; this does not cover Python or development dependencies.

A publication scan covered all four reachable commits and 125 tracked/untracked publishable paths. It found no Google API-key, GitHub-token, private-key or OAuth-refresh-token patterns and no credential filenames. No publishable file exceeded 10 MiB. `git diff --check` passed. This is a known-pattern scan, not proof against every possible secret format. Private `.env`, `.local/`, provider recordings/logs and dependency directories remain excluded.

The temporary public URL returned healthy emulator/demo status without authentication. Complete container logs showed two accepted voice sessions, leaving an inferred 18 of the fixed 20 starts; no new voice session was opened for this check. Its earlier English synthetic-audio workflow passed through exact native readback, simulated approval, posting/retry and audited reversal. See [temporary sandbox evidence](../infra/REVIEW_SANDBOX.md). The latest narrow Hindi synonym change had not yet been rebuilt into that container at this check; deployment source equality must be rechecked after the coordinated image refresh.


## Voice reliability update — 5 December 2026

Product/field evidence validation, segmented transcripts, readiness cues, temporary-provider recovery and bounded readback-busy retries are implemented. The final release checks passed **125 backend tests and25 frontend tests**, TypeScript/Vite build and Docker build. The original fixed native set remains **3/5 complete flows**, with two provider1011 disconnections retained as failures. Separate preserved-draft recovery and final actual-barge-in/busy-readback tests passed through posting/retry/reversal. Telugu unit/shorthand support and a bilingual written review panel were added subsequently; the same regional recording still exposed90-versus98 ASR confusion and remained unconfirmed. See [VOICE_RELIABILITY.md](VOICE_RELIABILITY.md) for all attempts, exact limits and regional-language findings.

## Graphite release verification — 18:47 IST

The user-selected Graphite/blue direction is applied to the actual React application. The beige canvas remains `#f4f3ef`, cards stay white, navigation is `#20242d`, and primary actions are `#355de5`. Success/approval remains green; discrepancies remain amber. Saved totals now precede input controls in DOM order, laptop voice/transcript sections share a workspace, and phone navigation/headers/count cards reflow without hiding required actions.

### Regression checks

- 84 backend tests and 14 frontend tests passed; final TypeScript/Vite production build passed.
- Browser viewports requested: 320, 390, 768 and 1440 pixels. With the browser's existing zoom, effective CSS widths were 291, 354, 698 and 1309. No page-wide horizontal overflow at these widths. The narrowest phone workflow labels were adjusted to wrap and the PO header no longer splits its identifier.
- Fresh targeted computed-colour audits found zero failing enabled-text instances on laptop and narrow-phone receiving screens. This excludes disabled controls and is not a complete accessibility audit.
- Phone approval controls and numeric fields measured approximately 48px tall; count field text is 17px. Mobile selectors/text fields are at least 16px to avoid automatic iOS focus zoom. Physical iOS behavior is still unverified.
- Unsaved count edits blocked readback and confirmation. Restoring the saved value restored readback availability. Settings opened and closed with Escape, returning focus to its trigger.
- No browser console errors observed. Browser automation had a selector-focus failure pressing Escape on the nonfocusable dialog itself; ordinary keyboard Escape closed it correctly. This was an automation issue, not an application error.

### Actual browser workflow

Synthetic delivery `GRAPHITE-LAPTOP-E2E-01`, receipt `3644f048b9af4c78b7fd7f3a92002561`:

1. Transcript sample buttons recorded tea 98/5 and biscuits 40/0, then corrected tea damage to 2 (revision 3). Tea showed 96 saleable, 2 quarantined, 2 missing; aggregate saleable was 136 including biscuits.
2. Real Gemini native readback was interrupted. Revision advanced to 4 and confirmation remained blocked.
3. Repeated native readback completed through actual browser playback at 18:40:59 IST. Confirmation remained disabled while the microphone session was active. Stopping it enabled the separate confirmation tap.
4. Supervisor returned revision 4 for recount. Revision 5 required fresh readback and confirmation; the prior review did not authorize approval.
5. Native readback completed again, followed by explicit operator confirmation and supervisor approval of revision 5 on the phone layout.
6. Posting produced `RCV-3644F048B9` / `CASE-3644F048B9`. Retry retained the same IDs and quantities.
7. Audited reversal restored the prior balances: tea 96 saleable/2 quarantined, biscuits 40/0, rice 0/0. These prior balances belong to an earlier retained demo receipt; this test made no net stock contribution.

Evidence: `.local/graphite-browser-e2e.json`, `.local/design/graphite-laptop.jpg`, `.local/design/graphite-phone.jpg`. The UI remains on unconfirmed draft `GRAPHITE-PHONE-REVIEW-01` with corrected counts and microphone stopped. This browser journey used sample transcript input plus real native output; it is not a human-microphone recognition test.

### Real PCM speech regression and harness correction

Five exploratory provider sessions were run after the theme change. Preserve the failures alongside the success:

| Input/control | Outcome | Evidence |
|---|---|---|
| Original short-name English fixture | Initial product name missed; proposed line swap rejected; draft unchanged | `graphite-live-english-result.json` |
| Same fixture, fresh session | Same safe failure; no stock posting | `graphite-live-english-retry.json` |
| Original speech plus 800ms leading silence | Transcript fused name/count as `T98`; evidence guard rejected unsupported numeric interpretation | `graphite-live-onset800-result.json` |
| Explicit full product names, original 1s trailing silence | No input transcription before bounded timeout | `graphite-live-clarified-result.json` |
| Same explicit-name speech, 3s trailing silence | Complete native correction/readback/confirmation/approval/post/retry/reversal | `graphite-live-clarified-longtail-result.json` |

The successful run posted and reversed `RCV-C325A625E8` (receipt `c325a625e8ba4bffa193aef533212888`). It returned 2,579,044 audio bytes; connection-to-first-greeting-audio was 1521.4ms. Native readback and final 98 received/2 damaged tea counts were verified. This was **1 complete flow in 5 adaptive exploratory sessions**, not an accuracy estimate or the planned 24-case evaluation.

The controlled long-tail run supports a fixture turn-end sensitivity: the harness stopped sending audio after only one second of silence, whereas the browser microphone streams continuously. `verify_live.py` now exposes bounded `--audio-tail-ms`, defaults to 3000, and records it in future reports; `--audio-tail-ms 1000` reproduces the old setting. The successful controlled run predates that reporting field and used WAVs containing an additional 2s tail plus the old harness's 1s. Its payload was checked byte-for-byte against unextended fixtures plus the new default. Exact experiment metadata is in `.local/graphite-clarified-longtail-experiment.json`.

No backend approval, transaction, voice transport or evidence safeguards were weakened. Short/ambiguous item-name recognition is still unreliable. Human microphone/noise testing, the 24-case pilot, Google Cloud deployment and Gemini Enterprise integration remain outstanding.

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
