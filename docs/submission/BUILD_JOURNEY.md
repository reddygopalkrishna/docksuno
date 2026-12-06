# Build journey draft

We built DockSuno around a receiving task that changes in the middle of a sentence: “98 cartons received, five damaged. Wait, two damaged.”

The first job was making the correction safe. A language model could understand the sentence and still leave an old approval attached to the wrong quantities. We gave each receipt an immutable revision and required the readback, operator confirmation and supervisor decision to refer to that same revision. Posting writes the receipt, inventory movements, discrepancy case and audit together. Retrying retains the same result.

We started locally with a persistent Firestore emulator so billing setup would not stop development. React and FastAPI provide the receiving and supervisor interfaces. Python ADK connects Gemini Live speech to guarded tools. The phone layout puts large count controls beside a clear microphone state; desktop review shows the quantities and audit trail.

Real native voice tests exposed problems that typed demos hid. Partial and final transcript events repeated words. Product names sometimes merged with numbers. Provider disconnections interrupted otherwise valid drafts. A readback request could arrive while Gemini was still finishing a response. We added segmented transcripts, product-and-field evidence checks, preserved-draft recovery and bounded readback retries. None of those changes removed human confirmation.

The first Telugu number-recognition failure stayed unconfirmed and inventory did not change. We added bilingual written review and kept testing; recognition and correction still required explicit review and repeats. All failed runs remain recorded.

The 6 December release passed 172 automated tests: 147 backend and 25 frontend. The original fixed English voice set remains 3/5 complete flows, with both provider disconnections retained as failures. The original four-locale matrix remains 2/4 complete: English and Kannada; Kannada required one repeat. A separate same-input Hindi retest after a fix passed with two explicit repeats. The original Telugu long correction failed safely, as did two separate short recovery attempts. A final short Telugu correction then recovered the original draft through native readback, simulated human confirmation and approval, posting, retry and reversal. These follow-ups do not change either original denominator or establish first-pass language accuracy. Human warehouse recordings, noise evaluation, measured economics and Google Cloud/Gemini Enterprise verification remain pending.

Repository: https://github.com/reddygopalkrishna/docksuno

This is a draft for the submission form or a public build post. No post has been published. Refresh test counts and integration status after the final release verification.

Temporary review sandbox: https://gale-stewart-pole-creature.trycloudflare.com

This is the local Docker/Firestore emulator application through a temporary Cloudflare tunnel, with real Gemini Developer API voice. The host laptop must remain online. This is not Cloud Run, Vertex, Agent Runtime or Gemini Enterprise deployment. The [116-second edited demo with English captions](https://reddygopalkrishna.github.io/docksuno/) is publicly accessible; anonymous playback was verified.


Latest recorded demonstration: the 6 December English synthetic-audio capture completed native correction, exact readback, actual browser operator confirmation, separate demo supervisor approval, posting and duplicate-safe retry on RCV-51C51886DB. The test receipt was reversed afterward. This is separate from the original fixed-set denominator and is not a physical-microphone test.


[Public evaluation reports](https://github.com/reddygopalkrishna/docksuno/tree/main/docs/evidence): original five-case and four-locale summaries, separate Hindi retest, Telugu recovery attempts and recorded browser demo.
