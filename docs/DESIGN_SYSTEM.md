# DockSuno design system

## Product intent

DockSuno is an operational receiving tool. A receiving clerk should be able to see the current delivery, speak a correction, read the resulting counts and understand the next safe action. Supervisor review makes the exact receipt revision visible. Inventory views show recorded outcomes instead of illustrative metrics.

The receiving experience is phone/tablet-first; supervisor review works on desktop, tablet and phone. Desktop also supports receiving. This is a responsive web prototype, not a native mobile application. These device priorities are product assumptions based on the warehouse use case; customer interviews and physical-device testing remain pending.

## Color tokens

Values below are implemented in `frontend/src/styles.css`.

| Token / role | Value | Application |
|---|---|---|
| Primary action | `#25664d` | Confirm, approve, post, microphone |
| Primary hover | `#194d39` | Hover on enabled primary actions |
| Deep emerald | `#132e2a` | Persistent desktop navigation |
| Navigation accent | `#d9e7bc` | Active section on dark sidebar |
| Canvas | `#f4f3ef` | Warm neutral workspace background |
| Panel | `#ffffff` | Receipts, approvals, activity and forms |
| Main text | `#243c33` | Body copy and inputs |
| Heading text | `#203d30` | Main page heading |
| Muted base | `#52664f` | Supporting information |
| Standard border | `#dfe5dc` | Panel separation |
| Editable input border | `#cad5c8` | Form fields |
| Voice surface | `#edf3e2` | Microphone and voice controls |
| Saleable stock | `#2f7846` | Valid saleable quantities |
| Discrepancy amount | `#8b5b13` | Missing and quarantined counts |
| Pending approval | `#fff2d9` / `#805412` | Background / text |
| Approved or posted | `#e8f2df` / `#3c622b` | Background / text |
| Reversed | `#f9eee4` / `#825230` | Background / text |
| Error surface | `#fff3e8` / `#955c32` | Background / text |
| Keyboard focus | `#9ac18c` | 3px visible button/link focus outline |

Color is accompanied by labels, icons and state text. A green quantity alone does not communicate authorization. Environmental labels derive from the backend health response; a cloud connection is not labeled LOCAL. Native voice is only described as connected after a connection event, and browser speech remains explicitly labeled.

## Typography

- Body: DM Sans with system sans-serif fallback; root font size 16px and line-height 1.5.
- Headings: Manrope with sans-serif fallback.
- Primary page heading: 35px desktop, 40px wide desktop, 31–33px phone/tablet; weight 700, line-height 1.3.
- Panel headings: 19–21px; receipt identifier 26px.
- Form fields and transcript: 15–16px; voice panel copy 14–16px.
- Readback content: 15px, line-height 1.85–1.9.
- Count summaries: 34px desktop, 37px phone, 39px wide desktop.
- Context and audit copy: primarily 12–13px. Compact uppercase section labels are 9–11px; they never carry the only copy of a required instruction.
- Numeric quantities use tabular alignment. IDs use a monospace font.

Fonts currently load from Google Fonts. Layout remains functional with system fallbacks when that request is unavailable.

## Layout and spacing

- Desktop navigation width: 232px, expanding to 250px on large screens.
- Workspace padding: 32px desktop, 40px wide desktop, 15–20px phone.
- Main desktop grid: flexible workflow column plus 280px contextual column; 22px gap. The contextual column moves below the workflow at widths ≤1180px.
- Panels: 14px radius, thin solid border, restrained shadow.
- Panel content padding: generally 23–28px; 19–23px on phones.
- Spacing rhythm: 4–8px within labels, 12–16px within groups, 20–28px between groups, 30–40px between major sections.
- At ≤760px, desktop navigation becomes a top navigation strip. Connection settings stay in the top bar; they do not depend on the hidden sidebar footer.
- At ≤600px, line-item tables become SKU cards with named Expected, Received, Damaged, Saleable and Missing values. The clerk can edit counts without horizontal scrolling. Desktop retains the comparative table.
- Phone action groups stack vertically. Summary counts form a 2×2 grid. Long IDs wrap or truncate only where the full receipt remains available.

## Controls and interaction states

- Standard primary actions are at least 47px tall; phone confirmation/review/approval actions are 48px tall.
- Top-bar icon controls are at least 44×44px on phones. Editable mobile count inputs are 48px tall.
- The microphone has a large circular target. Listening uses explicit text, a stop icon, and an animated waveform; reduced-motion preferences suppress animation.
- Every asynchronous mutation exposes a busy state. Errors remain visible, explain the request failure and preserve the saved receipt.
- Unsaved visible count edits disable readback, confirmation and posting. The user must save the changed counts first.
- Spoken readback and visual review are explicit alternatives. Visual review requires a separate “I reviewed the written counts” action before Confirm becomes available.
- An interrupted readback cannot authorize confirmation. Corrections invalidate previous confirmation and supervisor approval.
- A stale supervisor link names the old and current revisions. Approval remains disabled until the current revision has been explicitly reviewed.
- Settings is an accessible dialog with labeled fields, keyboard focus trapping, Escape dismissal, and focus restoration to its trigger.

## State language

| Backend state | User-facing state |
|---|---|
| `draft` | Counting |
| `readback_ready` | Review quantities |
| `confirmed` | Ready to post |
| `awaiting_approval` | Needs supervisor |
| `approved` | Approved to post |
| `committed` | Posted to inventory |
| `reversed` | Receipt reversed |

Avoid claiming that stock changed before a confirmed backend posting. An approved receipt is not yet posted. Reversal preserves the original record and explains compensating inventory movements.

## Verification and remaining work

Automated interface tests cover unsaved-count gating, stale review links, separate visual-review/confirmation steps, environment labels and settings keyboard behavior. TypeScript and production builds verify integration. Browser verification covers desktop and phone viewport layouts, with actual receipts in the Firestore emulator.

Physical phone/tablet microphone behavior, screen-reader testing, dock-noise recognition and outdoor readability have not yet been validated. Automated viewport checks do not establish those results. Real native Gemini audio, model latency and Enterprise registration remain independently verified integration gates.

## Contrast audit follow-up

A browser audit of the first redesign found 54 low-contrast text instances, including metadata, placeholder text and mobile SKU labels. Supporting text was consolidated to `#52664f`, placeholders to `#5f7058`, and amber/reversal badges were darkened. Calculated contrast for the muted token is 5.61:1 on the warm canvas, 5.49:1 on the voice surface and 5.76:1 on the summary surface. Placeholder text is 5.32:1 on white. These calculations and targeted browser checks are not a complete WCAG conformance audit. Disabled controls, all state combinations, assistive technology and physical-device conditions still need a full accessibility review.

## Voice mode defaults and provider identity

When native Gemini credentials are configured, Gemini is the initial voice mode unless the user explicitly selected another mode in this browser session. Explicit choices are stored in sessionStorage; automatic defaults are not stored as user choices. Mode changes are disabled while recording or playing readback, and background configuration updates cannot switch an active session.

The session note distinguishes **Gemini Developer API** from **Google Cloud (Vertex AI)** using the backend provider value. A configured provider is not labeled connected until the live connection event arrives. Developer API sessions explicitly state that they do not verify Google Cloud or Gemini Enterprise integration. Interface tests cover these distinctions and preservation of an explicit browser-voice choice after remount.
