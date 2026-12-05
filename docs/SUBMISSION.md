# Submission checklist

Deadline: 6 December 2026, 11:59 PM IST.

- [x] Local complete correction/approval flow, automated tests and browser verification (transcript input and browser readback; see VERIFICATION.md).
- [x] Separate Gemini Developer API native audio/tools/readback smoke tests, including one real synthetic barge-in; exact model `gemini-4-live`. This does not complete the Cloud requirement below.
- [x] Responsive receiving cards, desktop review, design tokens and targeted contrast/browser checks.
- [ ] Predefined 24-case human/noise evaluation and measured economics. Exploratory multilingual fixtures include failures; report them honestly.
- [ ] Actual Google Cloud Gemini Live audio session with exact model recorded.
- [ ] Cloud Run prototype URL and Cloud Firestore smoke test.
- [ ] ADK supervisor hosted on Agent Runtime and registered in Gemini Enterprise.
- [ ] Public GitHub repository with setup and integration limitations.
- [ ] Accessible 1–2 minute video showing interruption, corrected quantities, tap confirmation, supervisor approval, posting and duplicate protection.
- [ ] Final PDF deck, prototype brief and public build journey.
- [ ] All reviewer links tested without owner permissions.

Keep implemented-local, configured-but-unverified and deployed-and-verified components separate. Local warehouse is a sandbox. Use synthetic data only. Cloud components and external publication are not completed by creating these files.
