# Security and publication readiness — 6 December 2026

The release is suitable for the explicitly labeled **synthetic reviewer sandbox** described in [REVIEW_SANDBOX.md](../infra/REVIEW_SANDBOX.md). This review does not establish production warehouse or enterprise identity readiness.

## Checked controls

- Backend bearer authentication distinguishes operator and supervisor roles; service methods enforce authorization and expected revisions. Voice tools cannot perform human confirmation, approval or posting.
- Tests cover stale confirmations/approvals, concurrent duplicate posting, failed transaction rollback, incomplete and invalid quantities, rejection/recount and audited reversal. The final combined test count is **172: 147 backend + 25 frontend**.
- Public mode requires a `demo-` project, local emulator and isolated `review_` collections. Public mutations require API authentication. Browser-origin checks reject cross-origin writes and WebSockets. API keys remain server-only.
- Public app limits are global 180 API requests/minute, 32 KiB body size, 2 concurrent voice sockets, 20 starts/process, 180 seconds/session, 64 KiB frames and 80 frames/second. Deliberate container replacement resets the process counter; these are usage bounds, not a measured money budget.
- The container listens only on host loopback 18080; the tunnel forwards only that app. It runs nonroot with a read-only filesystem and resource/capability restrictions. Firestore is reached through the private Docker network.
- `.env`, private logs/audio and local state are excluded from Git and Cloud upload. A gcloud source-list check included Dockerfile/lockfile and excluded private environment/dependency data. Client Firestore rules deny direct access; backend service-account IAM remains the intended Cloud authorization layer.
- Scan of four reachable commits and 148 publishable working-tree paths (including 14 allowlisted evidence reports and their export script) found zero known Google/GitHub/private-key/OAuth credential patterns or credential filenames. A separate scan of 225 decompressed PPTX XML/relation entries also found none. No publishable file exceeded 10 MiB. This is a known-pattern scan rather than a guarantee about arbitrary secret formats.
- `git diff --check` passed. Production-only npm audit reported zero known vulnerabilities; Python/development dependency auditing was outside this check.

## Limits and remaining gates

Reviewer operator/supervisor credentials are shared demonstration identities. Both roles are intentionally accessible for synthetic evaluation. Named user identity, real-warehouse authorization and a production operations review remain separate work.

The temporary URL requires the laptop, Docker and cloudflared to remain running. Its prior tunnel loss is recorded, and no uptime guarantee is claimed. Actual Cloud Run, live Firestore, Vertex Gemini and Agent Runtime/Gemini Enterprise deployment remain blocked by billing/authentication prerequisites. Native evidence currently uses Gemini Developer API; automated audio fixtures and simulated API approvals are labeled separately from physical microphone or real-user testing.

## Artifact publication preparation

The public source repository and final video/artifacts were published at commit `6cb8880` after the checks above. The static GitHub Pages player and linked MP4/VTT/PDF assets were anonymously verified. The private deck `.build/` directory and all local source reports/credentials remain excluded from Git; only final deliverables and allowlisted synthetic evidence were published. Later documentation/link updates do not imply Cloud deployment.

GitHub Release assets are the simplest available public file delivery path: the authenticated account can publish to the existing public repository, and no separate sharing identity is needed. Each asset must be under 2 GiB. This gives a download URL, not a guaranteed inline video player. The Drive connector supports upload but its sharing tool covers named users or the company, so anonymous Drive playback would require an additional browser sharing step. [GitHub release asset limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)
