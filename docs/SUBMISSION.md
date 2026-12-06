# Submission checklist

Deadline: 6 December 2026, 11:59 PM IST.

- [x] Local complete correction/approval flow, automated tests and browser verification (transcript input and browser readback; see VERIFICATION.md).
- [x] Separate Gemini Developer API native audio/tools/readback smoke tests, including one real synthetic barge-in; exact model `gemini-4-live`. This does not complete the Cloud requirement below.
- [x] Responsive receiving cards, desktop review, design tokens and targeted contrast/browser checks.
- [ ] Predefined 24-case human/noise evaluation and measured economics. Exploratory multilingual fixtures include failures; report them honestly.
- [ ] Actual Google Cloud Gemini Live audio session with exact model recorded.
- [ ] Cloud Run prototype URL and Cloud Firestore smoke test.
- [ ] ADK supervisor hosted on Agent Runtime and registered in Gemini Enterprise.
- [x] Public GitHub repository with setup, synthetic evidence and integration limitations: https://github.com/reddygopalkrishna/docksuno
- [x] Guided, captioned 119-second edited video showing English correction, tap confirmation, supervisor approval, posting/retry, actual Kannada clarification and Telugu code-switched correction/reply: https://reddygopalkrishna.github.io/docksuno/ . Camera zooms, synthetic narration and illustrative click cues are labeled. Actual synthetic interruption is verified separately in the evidence reports.
- [x] Final PDF deck, prototype brief and public build journey in `docs/submission/`; no social-media post has been published.
- [x] Anonymous video playback, caption track and PDF links tested. Interactive prototype remains a temporary laptop-hosted sandbox.
- [ ] Hack2skill prototype round enabled and final submission visibly confirmed. The signed-in dashboard currently shows no Ongoing or Upcoming round; the past submitted idea is not proof of prototype submission.

Keep implemented-local, configured-but-unverified and deployed-and-verified components separate. Local warehouse is a sandbox. Use synthetic data only. Cloud components and external publication are not completed by creating these files.
