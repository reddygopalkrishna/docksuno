# Submission form answers

Status: prepared for review. **HOLD: do not submit or send organizer email.**

Prototype Development form: https://hack2skill.com/event/buildwithgemini/dashboard/submissions/6ae9ccaffd4f449accffac88

## Prototype brief (995 characters, limit 1,024)

DockSuno automates warehouse receiving for PS 02. A clerk speaks carton counts, corrects mistakes, reviews the saved revision and taps confirmation. A separate supervisor approves discrepancies before posting. Our tea example corrects five damaged cartons to two: 98 received, 96 saleable, two quarantined and two missing. Python ADK connects Gemini Live to guarded FastAPI tools. Immutable revisions invalidate stale approvals; one Firestore transaction records the receipt, stock, discrepancy and audit. Safe retries preserve the result. Named operator/supervisor sign-ins enforce roles. Optional Odoo 18 sync creates synthetic stock transfers and audited warehouse returns. The responsive phone/desktop prototype uses Gemini Developer API and a Firestore emulator. Cloud Run, Google Cloud Live and Gemini Enterprise deployment remain pending. The release passes 254 automated tests. Latest native English regression: 5/5; latest four-language matrix: 2/4, with Hindi/Telugu failures retained.

## Build journey (1021 characters, limit 1,024)

We built receipt safety before speech: immutable revisions, explicit human confirmation, supervisor approval, atomic posting and duplicate protection. Real Gemini tests exposed fragmented transcripts, ambiguous counts, disconnects and readback races. We added evidence checks, saved-draft recovery, bounded retries and named role-bound login with CSRF protection. The release passes 208 backend and 46 frontend tests. A new English native regression passed 5/5. The latest prompt-fixed language matrix passed 2/4: English and Kannada; Hindi and Telugu ASR failures remained unposted. Historical cohorts remain separate. We then connected a private Odoo 18 warehouse, verified real transfers, identical retry references and supervisor returns, and independently checked stock returned to zero. A separate nine-case resource cohort yields about $0.0266 audio-only estimated cost per completion, including failed attempts; full costs and ROI remain unmeasured. Google Cloud and Gemini Enterprise verification remain pending.

## Separate link fields

- Prototype: https://gale-stewart-pole-creature.trycloudflare.com
- Public GitHub: https://github.com/reddygopalkrishna/docksuno
- Demo video, 119 seconds with captions: https://reddygopalkrishna.github.io/docksuno/
- PDF upload: `output/DockSuno_Final_Deck.pdf` (12 organizer-template sections, under 5 MB).

The prototype is a temporary local Docker/Firestore emulator sandbox through Cloudflare. The host laptop must stay online. The Odoo 18 bridge uses private synthetic stock. No customer WMS or Google Cloud/Enterprise deployment is claimed. The edited video uses actual app captures, generated worker audio, real native Gemini responses and labeled synthetic narration. It is not a continuous physical-microphone recording.

Evidence: https://github.com/reddygopalkrishna/docksuno/tree/main/docs/evidence
