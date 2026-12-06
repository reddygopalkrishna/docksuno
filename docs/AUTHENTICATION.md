# Named-user prototype authentication

DockSuno now requires a named operator or supervisor account. The server assigns the role; choosing a workspace never changes permission. These are credential-based prototype identities, not verified email identities, Google sign-in, Firebase Authentication or Gemini Enterprise SSO.

Passwords are provisioned privately, hashed with a random salt and PBKDF2-HMAC-SHA256 at 600,000 iterations, and compared with constant-time comparison. Password inputs are bounded. There is no public signup, role assignment, password-reset endpoint or embedded reviewer password. Private bootstrap credentials live in the ignored `.local/auth/reviewer-credentials.json` file (directory 0700, file 0600).

After sign-in, a random 256-bit opaque token is placed in an HttpOnly, SameSite=Strict cookie. Public/cloud deployments require Secure cookies. Only the SHA256 digest of the cookie is the Firestore session identifier. Sessions expire after 2 hours (configurable 900–28,800 seconds), are revoked on logout, and become invalid if the user is disabled, their role changes, or their password/authentication version is rotated. Authentication records use the same isolated collection namespace as the warehouse sandbox.

`GET /api/auth/me` returns the current public identity, expiry and CSRF token. Mutating requests require that token in `X-CSRF-Token` and an exact matching Origin. Login also requires a matching Origin. WebSockets authenticate with the HttpOnly cookie and a CSRF token in their first frame; the server checks expiry in memory for each incoming audio frame, rereads persisted session/current role before tool actions, and checks revocation periodically. Logout or expiry closes the voice session. CSRF values, cookies, passwords and raw authentication exceptions are not logged.

Login attempts are bounded per account (5/5min), per peer IP (15/5min), and per process (30/5min), with at most 2 concurrent password checks. These are deliberately single-instance bounds. Behind the temporary tunnel, the peer can represent a shared proxy, making the IP limit conservative. This is a reviewer prototype, not an identity service for a public multi-tenant warehouse.

## Provision and rotate locally

```sh
uv run --project backend python scripts/seed_review_users.py --prefix review_ --prefix ''
# Explicitly rotate both passwords and invalidate their existing sessions:
uv run --project backend python scripts/seed_review_users.py --prefix review_ --prefix '' --rotate
```

The script prints usernames, role and the private file path, never passwords. The two demo identities are `reviewer.operator` and `reviewer.supervisor`. Share credentials separately with intended reviewers. Both accounts act only on synthetic warehouse data. Named shared reviewer accounts do not establish the real-world identity of whoever uses them.

Existing deterministic local harness tests can opt into `DOCKSUNO_DEV_AUTH=1`. This accepts legacy role tokens only when mode is local and public sandbox is off; default is off, and cloud/public deployments ignore it. The browser UI has no token settings or default credentials. The published `scripts/verify_live.py --run --credentials-file .local/auth/reviewer-credentials.json` uses named cookie sessions, Origin and CSRF for HTTP/WS. Add the two `fixtures/voice/english-*.wav` input flags to measure synthetic audio rather than text. Optional `--wms` checks real synthetic Odoo. The legacy harness path additionally requires explicit `--dev-auth`, a loopback target, server development mode and both token environment variables; it cannot target the public sandbox. `--check` makes no provider call, and existing report files cannot be overwritten.

## Remaining production identity work

Before customer use: integrate an organization identity provider with MFA and verified membership; add managed account recovery, account administration/audit, session cleanup/TTL policy, distributed abuse controls, and organization/warehouse authorization. Current Firestore permissions are server-side IAM; clients never receive direct database credentials. Cloud deployment now explicitly disables the legacy harness and does not create or attach obsolete bearer-role secrets. Named-user provisioning in a real cloud database must be separately performed by an authorized administrator; deployment alone does not prove it happened.

## Verification for this revision

The application deployment proof passed 194 backend tests and 46 frontend tests (240 total). After adding 14 offline tests for the reusable named-cookie harness, the final full backend suite passed 208 tests and the unchanged frontend 46/build passed (254 total); no additional provider session was opened for that harness-only change. Tests cover password bounds, HttpOnly/SameSite/Secure cookies, CSRF and Origin rejection, client role spoofing, logout/revoked-cookie reuse, expiry, user disablement, password rotation, role change, login limits, and voice session revocation before tool actions. Unauthenticated WebSocket attempts cannot consume the public 20-start voice budget.

An actual isolated browser run signed in with both named roles, corrected 5 damaged to 2, explicitly confirmed, handed off for approval, posted/retried, synchronized to Odoo, and reversed both systems. Independent read-only reconciliation confirmed both named audit actors and zero remaining stock/reservations. This run made no provider calls; the subsequent native-cookie provider smoke and public Secure-cookie rollout are recorded below. See [structured evidence](evidence/named-auth-verification.json).

## Public HTTPS release verification

The temporary review URL now serves named login. Actual HTTPS responses confirmed Secure, HttpOnly and SameSite=Strict cookies, server roles, CSRF/Origin rejection, logout revocation, and rejection of legacy bearer credentials. After 21 rejected anonymous WebSocket handshakes, exactly one authenticated English fixture session completed through the same public URL: 98/5 corrected to 98/2, second line 40/0, canonical native readback, automated separate-role confirmation/approval, posting and duplicate retry, real Odoo sync/retry, reversal and logout. The first greeting audio arrived after 1394.3 ms; this is greeting latency, not correction latency or a sub-second result. No reconnect or clarification retry was used.

Independent reconciliation found zero remaining core/Odoo stock and reservations. The public test simulates human button actions over authenticated APIs; the separate browser evidence records actual role handoff. This remains synthetic data on a laptop-backed temporary tunnel and Gemini Developer Live, not Cloud Run, Cloud Live or Gemini Enterprise registration. See [public release evidence](evidence/public-named-auth-release.json).
