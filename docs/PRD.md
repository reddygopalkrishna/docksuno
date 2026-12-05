# DockSuno PRD

## Purpose
Help a warehouse receiving clerk speak counts in English, Hinglish or Telugu-English, correct them, confirm an exact receipt revision and obtain supervisor approval before inventory is posted. This implements the submitted PS 02 idea.

## First complete journey
PO 4821 has 100 cartons of tea and 40 cartons of biscuits. A clerk records 98 tea cartons, initially five damaged, then corrects damage to two. Biscuits are received intact. The system reads back 96 saleable tea cartons, two quarantined and two missing. A tap confirms this revision. A separate supervisor session approves it. Posting creates one receipt, inventory movements and a supplier discrepancy case together. Retrying does not repeat stock movements.

## Users and devices
The primary user is the receiving clerk beside arriving goods. Design receiving for a phone or tablet first: a prominent microphone control, readable counts, large touch targets, explicit stop/correction controls and deliberate tap confirmation. A shared dock computer with a microphone is also supported. Voice reduces typing but does not remove human review.

The warehouse supervisor primarily reviews discrepancies on a laptop or desktop, with responsive phone access for quick reviews and recount requests. Inventory and operations managers use the larger-screen receipt, stock and audit views. These are product assumptions for the prototype, not findings from customer interviews.

Ship one responsive web application; a separate installed native mobile application is outside this prototype. Cloud microphone access needs HTTPS and browser permission. Test the receiving journey at phone width and the supervisor journey at desktop width; physical-device microphone and audio tests remain separate from viewport simulation. Do not claim offline operation or universal mobile browser compatibility without verification.

## Language and adoption
English proficiency must not be an adoption requirement for receiving staff. The intended interaction uses the worker's warehouse language, including Telugu-English and Hindi-English. Owners/managers are beneficiaries; the person counting incoming goods is the primary interaction user. The hackathon's India-only eligibility does not imply that all warehouse staff share a language.

The current interface and canonical verified spoken readback remain mainly English. Selecting Telugu now adds a deterministic bilingual saved-count review panel for the same revision; it does not translate the full interface or audio. Regional voice input has exploratory evidence and known failures; this is not a completed regional-language user experience. Full localized labels, comprehensible localized readback, human-language testing and noisy-dock validation are remaining acceptance gaps. Do not label an English-only recording as proof of regional usability.

## Required behavior
- Voice input with an explicit browser-speech development mode; transcript entry and labeled scenario replay remain available when microphone recognition is unavailable.
- Native Gemini Live adapter with server-only credentials and explicit connection/error state. Local mode is never represented as verified Gemini voice.
- Multiple PO lines; uncounted lines block confirmation. Integers only, with 0 <= damaged <= received <= expected.
- Corrections create immutable snapshots and invalidate confirmation, readback and approval.
- Readback must complete before tap confirmation. Interruption immediately invalidates readback.
- Every discrepancy requires a supervisor; clean receipts may post after operator confirmation.
- Return-for-recount, duplicate protection, concurrent revision checks, audited reversal and activity history.
- Clear mode labels, large touch targets, keyboard access, visible actual timings and useful recovery messages.

## Scope and honesty
The warehouse integration is a persistent local sandbox. No real customer warehouse is connected. Cloud Run, real Firestore, Gemini Live and Gemini Enterprise integration are submission gates, not claims of local completion. A local supervisor screen is not Gemini Enterprise. No raw microphone recording is retained by default.

## Acceptance
Workflow tests must prove correction, stale approval rejection, permissions, concurrent duplicate commits, no partial writes, multi-line receipt handling and reversal. Language evaluation distinguishes transcript fixtures from live microphone/noise evidence. Accuracy, cost and latency targets are not reported as measurements without tests.
