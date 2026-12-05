# DockSuno design system

## Product intent

DockSuno is an operational receiving tool. A receiving clerk should be able to see the current delivery, speak a correction, read the resulting counts and understand the next safe action. Supervisor review makes the exact receipt revision visible. Inventory views show recorded outcomes instead of illustrative metrics.

The receiving experience is phone/tablet-first; supervisor review works on desktop, tablet and phone. Desktop also supports receiving. This is a responsive web prototype, not a native mobile application. These device priorities are product assumptions based on the warehouse use case; customer interviews and physical-device testing remain pending.

## Direction: Graphite with blue accents

Selected after comparing Graphite, Midnight console and Warm stone/forest previews. The user explicitly chose Graphite while preserving the warm white/beige canvas. The app uses a light appearance even when the host system is dark: graphite is navigation, not a dark workspace theme.

The design separates brand/action colour from operational meaning. Blue identifies the microphone, current step and primary action; green identifies completed steps, approved/posted outcomes and saleable quantities. Amber identifies shortages, damage and pending review. Labels and icons accompany colour.

## Color tokens

Implemented as semantic CSS custom properties in `frontend/src/styles.css`.

| Token | Value | Application |
|---|---|---|
| `--canvas` | `#f4f3ef` | Preserved warm beige workspace |
| `--surface` | `#ffffff` | White receipt, review and form cards |
| `--surface-subtle` | `#f7f7f5` | Summary and secondary surfaces |
| `--nav` | `#20242d` | Graphite desktop sidebar / phone navigation |
| `--nav-active` | `#343b4b` | Active navigation |
| `--nav-text` | `#b9c1d0` | Supporting text on graphite |
| `--ink` | `#202632` | Neutral headings, body and numeric text |
| `--muted` | `#5d6572` | Supporting copy |
| `--line` | `#e1e4e8` | Neutral separators |
| `--input-line` | `#c8cfd8` | Editable field borders |
| `--brand` | `#355de5` | Primary actions and microphone |
| `--brand-hover` | `#294bc2` | Hover and blue text |
| `--brand-soft` | `#edf1ff` | Voice workspace and selected rows |
| `--brand-line` | `#cbd6fb` | Selected/voice surface separation |
| `--positive` / `--positive-soft` | `#23634c` / `#edf6f0` | Saleable, approved and posted outcomes |
| `--warning` / `--warning-soft` | `#885610` / `#fff5e6` | Discrepancies, pending review and reversals |
| `--error` / `--error-soft` | `#9a3c35` / `#fff1ef` | Errors and reversal action |
| `--focus` | `#6d8df0` | Visible keyboard focus |

A green quantity does not communicate authorization by itself. Environmental labels derive from backend health; a cloud connection is not labeled LOCAL. Native voice is only described as connected after a connection event, and browser speech remains explicitly labeled.

## Typography

- Body: DM Sans with system sans-serif fallback; root font size 16px and line-height 1.5.
- Headings: Manrope with sans-serif fallback.
- Primary page heading: 35px desktop, 40px wide desktop, 31–33px phone/tablet; weight 650, line-height 1.3.
- Panel headings: 19–21px; receipt identifier 26px.
- Form fields and transcript: 15–16px desktop, at least 16px on phones; voice panel copy 14–16px.
- Readback content: 15px, line-height 1.85–1.9.
- Count summaries: 34px desktop, 37px phone, 39px wide desktop.
- Context and audit copy: primarily 12–13px. Compact uppercase section labels are at least 11px; they never carry the only copy of a required instruction.
- Numeric quantities use tabular alignment. IDs use a monospace font.

Fonts currently load from Google Fonts. Layout remains functional with system fallbacks when that request is unavailable.

## Layout and spacing

- Desktop navigation width: 232px, expanding to 250px on large screens.
- Workspace padding: 32px desktop, 40px wide desktop, 15–20px phone.
- Main desktop grid: flexible workflow column plus 280px contextual column; 22px gap. The contextual column moves below the workflow at widths ≤1180px.
- Saved receipt totals appear before input controls in both visual and DOM reading order. The aggregate saleable value includes all PO lines; per-line quantities remain in the table/cards.
- At ≥1100px, voice controls and transcript share a two-column workspace. They stack sequentially on narrower screens.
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

The original green design underwent a targeted text contrast correction. The Graphite migration replaces its scattered green shades with neutral semantic tokens and retains state-specific positive/warning/error colours. A fresh computed-colour check on the actual receiving screen found no failing enabled text instances at the tested laptop viewport. Phone and supervisor checks are recorded in VERIFICATION.md. These targeted checks do not establish complete WCAG conformance, assistive-technology behavior or physical-device readability.

## Voice mode defaults and provider identity

When native Gemini credentials are configured, Gemini is the initial voice mode unless the user explicitly selected another mode in this browser session. Explicit choices are stored in sessionStorage; automatic defaults are not stored as user choices. Mode changes are disabled while recording or playing readback, and background configuration updates cannot switch an active session.

The session note distinguishes **Gemini Developer API** from **Google Cloud (Vertex AI)** using the backend provider value. A configured provider is not labeled connected until the live connection event arrives. Developer API sessions explicitly state that they do not verify Google Cloud or Gemini Enterprise integration. Interface tests cover these distinctions and preservation of an explicit browser-voice choice after remount.

## Telugu saved-count review

Selecting Telugu adds a bilingual written summary when canonical readback exists. Quantities come directly from the same saved revision; no model translation changes counts. The panel explicitly states that spoken readback remains English. Phone390px layout and separate human review/confirmation were browser-checked. Full interface localization and spoken Telugu readback remain pending.
