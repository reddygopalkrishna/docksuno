# Submission form answers

## Prototype brief

DockSuno is a voice workflow for warehouse receiving under PS 02. A clerk speaks counts, corrects them, hears the saved revision, taps confirmation and obtains separate supervisor approval before stock changes. Our example corrects five damaged tea cartons to two: 100 expected, 98 received, 96 saleable, two quarantined and two missing. Python ADK connects Gemini Live to guarded FastAPI services. Immutable revisions invalidate stale approvals. One Firestore transaction writes the receipt, stock movements, discrepancy case and audit; idempotent retries prevent duplicate stock. The responsive React interface supports phones and desktops, recounts and audited reversal. Native Developer API voice and the Firestore emulator sandbox are verified. Cloud Run, Google Cloud Live and Gemini Enterprise registration remain outstanding. Tests and limitations are documented in the public repository.

## Build journey

We built locally while billing was unavailable, starting with revision safety and atomic posting before native speech. Real Gemini sessions exposed duplicate transcript fragments, ambiguous counts, provider disconnections and a readback-busy race. We added evidence checks, saved-draft recovery and bounded retries while retaining human confirmation. The 6 December release passed 172 automated tests: 147 backend and 25 frontend. The original fixed English voice set remains 3/5 complete flows, with both provider disconnections retained as failures. The original four-locale matrix remains 2/4 complete: English and Kannada; Kannada required one repeat. A separate same-input Hindi retest after a fix passed with two explicit repeats. The original Telugu long correction failed safely, as did two separate short recovery attempts. A final short Telugu correction then recovered the original draft through native readback, simulated human confirmation and approval, posting, retry and reversal. These follow-ups do not change either original denominator or establish first-pass language accuracy. Cloud/Enterprise integration, field evaluation and measured economics remain pending.

## Verified link

GitHub: https://github.com/reddygopalkrishna/docksuno

[Video: 119-second demo with English captions](https://reddygopalkrishna.github.io/docksuno/). Anonymous playback was verified. No submission completion is claimed by these drafts.

Temporary review sandbox: https://gale-stewart-pole-creature.trycloudflare.com

This is the local Docker/Firestore emulator application through a temporary Cloudflare tunnel, with real Gemini Developer API voice. The host laptop must remain online. This is not Cloud Run, Vertex, Agent Runtime or Gemini Enterprise deployment. The [119-second edited demo with English captions](https://reddygopalkrishna.github.io/docksuno/) is publicly accessible; anonymous playback was verified.


Latest recorded demonstration: the 6 December English synthetic-audio capture completed native correction, exact readback, actual browser operator confirmation, separate demo supervisor approval, posting and duplicate-safe retry on RCV-51C51886DB. The test receipt was reversed afterward. This is separate from the original fixed-set denominator and is not a physical-microphone test.


[Public evaluation reports](https://github.com/reddygopalkrishna/docksuno/tree/main/docs/evidence): original five-case and four-locale summaries, separate Hindi retest, Telugu recovery attempts and recorded browser demo.
