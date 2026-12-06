# DockSuno submission package

## Reviewable deliverables

- `output/DockSuno_Final_Deck.pdf`: 12-page submission deck using the actual organizer template, 4,157,331 bytes (below the 5,000,000-byte limit).
- `output/DockSuno_Final_Deck.pptx`: editable source deck. Text, quantities and diagrams remain editable; organizer backgrounds and real UI screenshots are images.
- `output/DockSuno_Prototype_Brief.pdf`: one-page product and evidence brief.
- `PROTOTYPE_BRIEF.md`: full written brief.
- `BUILD_JOURNEY.md`: unpublished build-journey draft.
- `SUBMISSION_ANSWERS.md`: shorter form answers and verified repository link.

## Evidence status

The 6 December release passed 172 automated tests: 147 backend and 25 frontend. The original fixed English voice set remains 3/5 complete flows, with both provider disconnections retained as failures. The original four-locale matrix remains 2/4 complete: English and Kannada; Kannada required one repeat. A separate same-input Hindi retest after a fix passed with two explicit repeats. The original Telugu long correction failed safely, as did two separate short recovery attempts. A final short Telugu correction then recovered the original draft through native readback, simulated human confirmation and approval, posting, retry and reversal. These follow-ups do not change either original denominator or establish first-pass language accuracy.

[Public evidence reports](https://github.com/reddygopalkrishna/docksuno/tree/main/docs/evidence). No human warehouse/noise accuracy claim is made.

Verified public repository: https://github.com/reddygopalkrishna/docksuno

Temporary prototype: https://gale-stewart-pole-creature.trycloudflare.com (local sandbox through Cloudflare; host must stay online). The [video page with English captions](https://reddygopalkrishna.github.io/docksuno/) is live and anonymous playback was verified. Google Cloud deployment and Gemini Enterprise registration remain explicit unverified milestones. Nothing in this folder establishes that Hack2skill received the final submission or that a LinkedIn post was published.

## Template and validation

Source: `/Users/reddygopalkrishna/code/Hack2Skill/template/template.pptx`. Preserved all 12 section roles, organizer header/footer/cover/closing artwork and slide dimensions (10 × 5.625 inches). Replaced content with DockSuno and removed old Munshi wording. Body layouts use Graphite/blue for readability.

The presentation skill first routed to Spaces. The source transfer exceeded its 8MB result limit; subsequent saved batches experienced a timeout and a viewer-flush failure. The final deliverable therefore uses the permitted local PPTX fallback. The incomplete cloud draft is not the final deck.

The local Artifact Tool finalizer passed slide count, package integrity, geometry, font policy, heading punctuation and reimport checks. Every final PDF page was rendered and visually inspected. Google Sans font names remain in the editable source. The PDF uses the checked Artifact Tool slide renders to preserve consistent sans-serif appearance across viewers; PDF pages are rasterized and do not offer selectable slide text. The editable PPTX and Markdown provide editable/searchable content. Native PowerPoint rendering was not tested.

Private builder, renders and validation receipt are in `.build/`. The PDF export is below 4.5MB; recheck size after any content changes. Use the PDF, PPTX, brief and demo MP4 in `output/` as deliverables, not intermediate drafts.


Demo: `output/DockSuno_Demo.mp4`, 119.018 seconds, 1920 × 1080 H.264 30fps/AAC, 8,852,964 bytes. Actual edited app captures and generated-worker/native-Gemini audio; not physical microphone footage. Source `.local/demo-video/`; measured/audio/visual review in its `REVIEW.md`. Latest source receipt RCV-51C51886DB passed through actual demo role sessions, posting and duplicate-safe retry, then test reversal.

Optional captions: `output/DockSuno_Demo.en.vtt` contains only the actual included speech, with approximate sentence-level timings. Captions include preserved proof speech, labeled English translations for regional speech and the added synthetic narrator.

The 119-second requirement-audit revision adds a separate Kannada clarification response and separate Telugu worker/native recovery exchange, with labeled translations. It displays the English single-run 1,772 ms greeting metric and the actual receipt audit trail. These scenes preserve the original failures and denominators; they do not establish physical-microphone or broad regional accuracy.

The guided video adds offline macOS Rishi narration only between proof-audio clips, smooth crops of real app screenshots and explicitly labeled illustrative click cues. These are editorial additions, not a continuous screen recording or recorded UI clicks.
