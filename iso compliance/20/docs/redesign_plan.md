# ISO Compliance redesign — plan

Owner, 2026-11-23: "start redesign phase where required".
Demo (12 screens + theme): https://claude.ai/artifact/CCeASeZ24iwyy1K9CpssAo · source `docs/ui_demo/iso_redesign_demo.html`
Before screenshots: `docs/screenshots/before_redesign/` (18 screens, demo data, 2026-11-23).
Modules: `tk_iso_compliance` (+ portal/public pages in the same module). Fresh install only: no migrations, no version bump.

Owner, same day: **"OK integrate these 7, keep Azure also 2,3,5,8"**: build R1, R2, R3, R5, R6, R7, R8 (document), R10, R11, R12, and the
nonconformity part of R4 (screen 3). Skipped: corrective action form (screen 4), management review (screen 9).
Backup before the redesign: `dev-apps/iso_compliance_backup_2026-11-23_redesign`.

Owner, 2026-11-23: "where Odoo's view is enough, skip it; we cannot update every form view". Short list proposed:
build R1 (theme, for the custom screens only), R2 dashboard, R6 audit runner, R7 readiness, R10 portal, R11 Speak Up,
R12 evidence page. Skip R3, R4, R5, R8, R9: standard Odoo kanban and forms stay (screens 2, 3, 4, 5, 8, 9 of the demo).

Scan (2026-11-23): 94 menu items, 34 view files, an OWL dashboard (`static/src/dashboard/`), heatmap and clause widgets
(`static/src/fields/`), portal pages for complaints, SCARs, certificates and evaluations (`views/portal_templates.xml`),
public Speak Up and auditor evidence pages.

Where a redesign is required (data hard to read or a step people miss) and where it is not: see demo screen 13.

Proposed decisions (to confirm with the OK):
- House palettes (Azure, Iris, Evergreen, Orchid, Graphite, Ember; light + dark) plus Custom, **Azure** as the ISO default.
  Odoo's own top bar and menus keep their colours. Status colours (ready/conform green, partial/due amber, gap/overdue red,
  info blue) never follow the palette. Soft motion on, off for "reduce motion".
- Same routes, buttons, signatures, workflow rules, access rules (D89) and test hooks: the views change, not the flow.
- The "next step" boxes list the same checks the workflow buttons already make (no new rules).

| # | Step | Demo screen | State |
|---|------|-------------|-------|
| R1 | Theme: Settings › ISO Compliance › Look (palette, Azure default, 5 more + Custom with readability check, Soft Motion); `models/iso_theme.py`, `static/src/backend/iso_theme.js` (session values for the back office), `static/src/scss/iso_ui.scss` (shared cards, chips, bars, rings, tiles, step box); portal pages get the light values as CSS values | 13 | ✅ |
| R2 | Dashboard: readiness ring per standard (+ next certification audit), four key figures (sparkline on nonconformities), NCR months stacked by severity, risks, cost of quality (cost roles), KPIs with the last 6 periods, side: Needs attention, Coming up (90 days), My work, Transitions. New server lists `_card_attention`, `_card_upcoming`, `_card_mine`, KPI history | 1 | ✅ |
| R3 | Nonconformity board: Odoo kanban + tiles of the day (= the search filters of the same name; 3 new filters), every open status as a column, cards with severity edge, next step, actions bar, days open, chips; `static/src/views/nc_board.*`, `models/operation/iso_nonconformity_ui.py` | 2 | ✅ |
| R4 | Nonconformity form header: step bar with the date each step was reached (audit trail), key figures, Next step box with the checks of the next button (same rules as the guards; a test keeps them in step) | 3 | ✅ (nonconformity only) |
| R5 | Risk register = the Risks kanban (opens first): matrix now / after treatment, list by score, card of the selected risk; opportunities keep their kanban | 5 | ✅ |
| R6 | Audit runner (Run Audit): clause list with progress and counts per score, question cards with one-tap score (same buttons), evidence note on the card, photos through the line form (scores offline) | 6 | ✅ |
| R7 | Readiness "Clauses" = the Readiness kanban (opens first): ring per standard, chapter bars, clause rows, Gaps first; list/pivot/graph kept | 7 | ✅ |
| R8 | Controlled document header: revision, next review countdown, read ring, copies to retrieve, approval steps of the version in progress, still to read | 8 | ✅ |
| R9 | Management review: § 9.3.2 inputs checklist with progress and figures, § 9.3.3 decisions, Hold waits for | 9 | skipped (owner) |
| R10 | Portal frame for suppliers and customers (partner card, menu with counts, contact); SCAR page with days left/late, problem card, stepper over the three answers, drop zone (all three boxes stay visible: the form needs them) | 10 | ✅ |
| R11 | Speak Up: promise chips, topic cards, report, follow-up code (no name box and no answer-time promise: neither exists in the app) | 11 | ✅ |
| R12 | Auditor evidence page: cover, ring, filter buttons, clauses by chapter with their shared records (records without a clause under "Other records") | 12 | ✅ |
| R13 | Tests (new + tours updated), Gate, isolation | | ✅ |
| R14 | Translations (de/fr/es/ar), after screenshots, manual figures and text | | ✅ |

## Result (2026-11-23)

Built and tested; summary, test counts and decisions in `PROGRESS.md` ▸ Redesign. After screenshots:
`docs/screenshots/after_redesign/`. Manual 1.2.0. **Waiting for the owner's OK.**
