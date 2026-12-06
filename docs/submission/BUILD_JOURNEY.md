# Build journey draft

We built DockSuno around a receiving correction: “98 cartons received, five damaged. Wait, two damaged.” Understanding the words was only the first step. We needed to ensure the correction could not leave an old approval attached to the wrong stock quantities.

We started with immutable receipt revisions and required the readback, operator confirmation and supervisor decision to refer to the same revision. One Firestore transaction records the receipt, stock movements, discrepancy and audit. Retrying preserves the same result. A local Firestore emulator let development proceed while billing remained unavailable.

React and FastAPI provide the phone and desktop interfaces. Python ADK connects Gemini Live speech to guarded tools. Real native sessions exposed repeated transcript fragments, ambiguous item/count phrases, provider disconnects and a busy-readback race. We added product-and-field evidence checks, segmented transcripts, saved-draft recovery and bounded retries. Explicit human confirmation remained mandatory.

The current release passes **208 backend and 46 frontend tests (254 total)**. A new English native regression passed **5/5**. The latest prompt-fixed regional matrix passed **2/4**, English and Kannada, with one Kannada repeat. Hindi misrecognized the correction and Telugu initial counts remained ambiguous, so those flows stayed unposted. Historical cohorts and focused recovery passes remain separate. The original English 3/5 result is still retained. We do not claim broad language reliability or physical warehouse noise accuracy.

We then connected an optional private Odoo 18 warehouse. The browser now distinguishes internal posting from external synchronization, persists retry status and shows real transfer references. A full UI test posted a corrected receipt, synchronized it, retried with identical references, reversed the internal receipt and completed supervisor-only warehouse returns. An independent Odoo check confirmed all stock and reservations returned to zero. The connection uses synthetic stock, with separate transaction boundaries and reconciliation rather than a cross-system atomicity claim.

Resource accounting is similarly bounded. A separate nine-case native cohort estimates about **$0.0266 in audio-only list-price usage per completed flow**, including failed attempts. Full hosting, text/context, Enterprise and WMS costs remain unmeasured, as do labor savings and ROI. Google Cloud deployment and Gemini Enterprise registration remain outstanding.

The new119-second product demo and211-second walkthrough use actual captured UI interactions, generated-worker speech, real Gemini responses and natural synthetic narration. They show named login, correction, human confirmation, separate supervisor approval, posting and actual Odoo synchronization. The short film also includes a labeled historical regional excerpt. Selected scenes do not replace the complete evaluation denominators. Publication is pending review; the current public video page remains available.

- [Try the temporary sandbox](https://gale-stewart-pole-creature.trycloudflare.com) (host must remain online)
- [Watch the captioned demo](https://reddygopalkrishna.github.io/docksuno/)
- [Source and evidence](https://github.com/reddygopalkrishna/docksuno)

This is an unpublished build-post draft. The user has placed submission on hold. No organizer email or social post is authorized by this draft.
