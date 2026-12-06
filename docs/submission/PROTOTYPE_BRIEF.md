# DockSuno prototype brief

DockSuno helps a warehouse receiving clerk speak incoming carton counts, correct mistakes and obtain approval before inventory changes. It addresses PS 02, Voice-Driven Agentic Workflow Automation.

The responsive web application supports receiving on a phone or tablet and supervisor review on a larger screen. On the demo purchase order, 100 tea cartons are expected. The worker records 98 received and five damaged, then corrects damage to two. DockSuno shows 96 saleable, two quarantined and two missing. It handles a second purchase-order line in the same receipt.

Python ADK orchestrates native Gemini Live speech and tools. Every correction creates a new receipt revision and invalidates earlier readback, confirmation and approval. Exact readback must finish before the operator taps confirmation. A separate supervisor reviews the same revision, approves it or requests a recount. One Firestore transaction writes the receipt, stock movements, supplier discrepancy and audit event. A stable delivery identity and idempotency key protect retries. An audited reversal preserves the original history.

The verified prototype uses Gemini Developer API, FastAPI, React/TypeScript and a persistent Firestore emulator sandbox. It has no live customer warehouse connection. Google Cloud Live, Cloud Run, Cloud Firestore and the Agent Runtime supervisor registered in Gemini Enterprise are submitted integration targets that remain unverified. A local supervisor screen does not establish Enterprise integration.

The 6 December release passed 172 automated tests: 147 backend and 25 frontend. The original fixed English voice set remains 3/5 complete flows, with both provider disconnections retained as failures. The original four-locale matrix remains 2/4 complete: English and Kannada; Kannada required one repeat. A separate same-input Hindi retest after a fix passed with two explicit repeats. The original Telugu long correction failed safely, as did two separate short recovery attempts. A final short Telugu correction then recovered the original draft through native readback, simulated human confirmation and approval, posting, retry and reversal. These follow-ups do not change either original denominator or establish first-pass language accuracy. Human warehouse recordings, noise evaluation, measured economics and Google Cloud/Gemini Enterprise verification remain pending.

Public repository: https://github.com/reddygopalkrishna/docksuno

[Watch the 116-second demo with English captions](https://reddygopalkrishna.github.io/docksuno/) — anonymous playback verified.

Temporary review sandbox: https://gale-stewart-pole-creature.trycloudflare.com

This is the local Docker/Firestore emulator application through a temporary Cloudflare tunnel, with real Gemini Developer API voice. The host laptop must remain online. This is not Cloud Run, Vertex, Agent Runtime or Gemini Enterprise deployment. The [116-second edited demo with English captions](https://reddygopalkrishna.github.io/docksuno/) is publicly accessible; anonymous playback was verified.


Latest recorded demonstration: the 6 December English synthetic-audio capture completed native correction, exact readback, actual browser operator confirmation, separate demo supervisor approval, posting and duplicate-safe retry on RCV-51C51886DB. The test receipt was reversed afterward. This is separate from the original fixed-set denominator and is not a physical-microphone test.


[Public evaluation reports](https://github.com/reddygopalkrishna/docksuno/tree/main/docs/evidence): original five-case and four-locale summaries, separate Hindi retest, Telugu recovery attempts and recorded browser demo.
