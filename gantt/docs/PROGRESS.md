# Gantt Master — Progress Tracker

> **Read this file first** when starting a new session. It says where we are, what is done, and what is next.
> Plan: `tk_gantt_neo_architecture.md` (v1.1, in this folder)

## Quick status

| Item | Value |
|------|-------|
| Current phase | **All planned phases done on 19.0** — backports dropped by the user (2026-10-02) |
| Phase state | ✅ Done — the remaining items are outside the code (see Phase 7 *to do outside the code*) |
| Last updated | 2026-10-28 |
| Modules | `tk_gantt_neo` (core, with earned value; timesheet costs when Odoo Timesheets is installed), `tk_gantt_neo_enterprise` (auto-install bridge), `tk_gantt_neo_exchange` (MS Project & Primavera add-on), `tk_gantt_neo_ai` (AI Planner add-on, with its AI setup). Until 2026-10-27 earned value, the timesheet bridge and the AI core were separate modules (`tk_gantt_neo_evm`, `tk_gantt_neo_timesheet`, `tk_ai_core`); the 18.0 tree still has them |
| Test databases | `19_gantt_neo_p5` (Community + demo, rebuilt for Phase 5, used for Phase 6 too), `19_gantt_neo_nodemo`, `19_gantt_neo_ee_p5` (Enterprise + demo, rebuilt), `19_gantt_neo_ee_nodemo`; the older `19_gantt_neo_1` / `19_gantt_neo_ee_1` are kept as they were (Phase 4 demo staffing); Odoo 18: `18_gantt_neo_p5` (Community + demo), `18_gantt_neo_nodemo`, `18_gantt_neo_ee_p5`, `18_gantt_neo_ee_nodemo`, reference `18_gantt_ref_ee` (standard modules only) |
| Addons path | Community `addons,dev-19/tk_gantt` · Enterprise `addons,ent_19,dev-19/tk_gantt` · Odoo 18 (in `/Users/apple/Workspace/odoo-18.0`): Community `addons,dev-19/tk_gantt` · Enterprise `addons,e_18,ai_apps/tk_gantt` |
| Tests | 19.0 and 18.0 alike: Community 291/291 · Enterprise 297/297 (core + bridges + EVM, Exchange and AI add-ons), with and without demo — incl. Hoot unit tests, tours, the prediction check (192/192 on CE and EE), workload parity, memory, accessibility and translation tests · perf tests (tagged) green (engine 324 ms alone, one edit 1.0 s, render p95 ~3 ms) |
| Rule | Stop after each phase and wait for user OK |

## How to run

```bash
cd /Users/apple/Workspace/odoo-19.0
# Community: update + all tests
./odoo-bin -d 19_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt \
  -u tk_gantt_neo --test-tags /tk_gantt_neo --stop-after-init --http-port=8097
# The whole suite (update EVERY module, or the others' install-time tests do not run)
./odoo-bin -d 19_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt \
  -u tk_gantt_neo,tk_gantt_neo_exchange,tk_gantt_neo_ai \
  --test-tags /tk_gantt_neo,/tk_gantt_neo_exchange,/tk_gantt_neo_ai --stop-after-init --http-port=8097
# Enterprise: update + all tests (core tests must pass on Enterprise too)
./odoo-bin -d 19_gantt_neo_ee_p5 --addons-path=addons,ent_19,dev-19/tk_gantt \
  -u tk_gantt_neo,tk_gantt_neo_enterprise --test-tags /tk_gantt_neo,/tk_gantt_neo_enterprise \
  --stop-after-init --http-port=8097
# Performance budgets (tagged -standard, run on purpose), 10k tasks / 25k links:
# engine < 500 ms, payload < 1.5 s, render frame p95 < 16 ms (takes ~3 min: it creates the 10k tasks)
./odoo-bin -d 19_gantt_neo_nodemo --addons-path=addons,dev-19/tk_gantt \
  --test-tags tk_gantt_perf --stop-after-init --http-port=8097
# Screenshots of the demo tower, every zoom, LTR + RTL (tagged -standard): PNGs land in DIR,
# with the PDF the export makes (DIR/export_ltr.pdf, export_rtl.pdf)
./odoo-bin -d 19_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt \
  --test-tags tk_gantt_screens --screenshots=DIR --stop-after-init --http-port=8096
# Prediction check only (demo database, ~1 min): the browser's guess against the server's answer
./odoo-bin -d 19_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt \
  --test-tags /tk_gantt_neo:TestPrediction --stop-after-init --http-port=8097
# After changing tests/fixtures/*.json, regenerate the browser copy (a test fails until you do):
#   ./odoo-bin shell -d 19_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt
#   >>> from odoo.addons.tk_gantt_neo.models.engine import fixtures; fixtures.write_js()
# Hoot unit tests only (they also run inside the full suite): open in the browser
#   http://127.0.0.1:8099/web/tests?tag=tk_gantt_neo
# Try it in the browser (8069 is used by another Odoo on this Mac)
./odoo-bin -d 19_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt --http-port=8099 --db-filter='^19_gantt_neo_p5$'
# open http://127.0.0.1:8099  (use 127.0.0.1, not localhost: cookies clash with the 8069 Odoo)
# Render bench, no login, 10k synthetic tasks (add ?rtl=1, ?frame=1&zoom=day for a still frame)
#   http://127.0.0.1:8099/tk_gantt_neo/static/tests/bench/render_bench.html
# Store images (Phase 7): capture on the demo DB, then annotate into static/description/
./odoo-bin -d 19_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt \
  --test-tags tk_gantt_store --screenshots=DIR --stop-after-init --http-port=8096
#   python3 dev-19/tk_gantt/tools/store_assets.py DIR PDF_PAGE.png DIR/19_gantt_neo_p5/screenshots/ar_summary_*.png
# Translations: after changing strings, export the template, then merge it into the .po files
./odoo-bin --addons-path=addons,dev-19/tk_gantt i18n export -d 19_gantt_neo_nodemo tk_gantt_neo
# Exchange add-on (Phase 9): its tests; the 2,000-task import timing; its store images
./odoo-bin -d 19_gantt_neo_nodemo --addons-path=addons,dev-19/tk_gantt \
  -u tk_gantt_neo_exchange --test-tags /tk_gantt_neo_exchange --stop-after-init --http-port=8097
./odoo-bin -d 19_gantt_neo_nodemo --addons-path=addons,dev-19/tk_gantt \
  --test-tags tk_gantt_perf/tk_gantt_neo_exchange --stop-after-init --http-port=8097
./odoo-bin -d 19_gantt_neo_nodemo --addons-path=addons,dev-19/tk_gantt \
  --test-tags tk_gantt_store/tk_gantt_neo_exchange --screenshots=DIR --stop-after-init --http-port=8096
#   python3 dev-19/tk_gantt/tools/store_assets.py exchange DIR
# Odoo 18 backport (After launch): same commands from /Users/apple/Workspace/odoo-18.0, 18_* databases;
# update EVERY module of the suite, or the others' install-time tests do not run
cd /Users/apple/Workspace/odoo-18.0
caffeinate -i ./odoo-bin -d 18_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt \
  -u tk_gantt_neo,tk_gantt_neo_evm,tk_gantt_neo_timesheet,tk_gantt_neo_exchange,tk_ai_core,tk_gantt_neo_ai \
  --test-tags /tk_gantt_neo,/tk_gantt_neo_evm,/tk_gantt_neo_timesheet,/tk_gantt_neo_exchange,/tk_ai_core,/tk_gantt_neo_ai \
  --stop-after-init --http-port=8188
# Enterprise: addons,e_18,ai_apps/tk_gantt and add tk_gantt_neo_enterprise to -u and --test-tags
# Translations on 18: --i18n-export=FILE.pot --modules=MODULE (no "i18n export" subcommand before 19)
./odoo-bin -d 18_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt --i18n-export=tk_gantt_neo.pot \
  --modules=tk_gantt_neo --stop-after-init
# Try 18 in the browser
./odoo-bin -d 18_gantt_neo_p5 --addons-path=addons,dev-19/tk_gantt --http-port=8098 --db-filter='^18_gantt_neo_p5$'
cd /Users/apple/Workspace/odoo-19.0
# Live demo rebuild (see docs/DEMO_INSTANCE.md)
#   ODOO_BIN=./odoo-bin ADDONS=addons,dev-19/tk_gantt ADMIN_PASSWORD=... dev-19/tk_gantt/tools/demo_instance.sh
```

Logins (demo DBs): `admin` / `admin`, and the demo users (password = login):
`gantt.manager` (Aarav Shah, Gantt Administrator), `gantt.planner` (Diya Patel, Planner),
`gantt.kabir`, `gantt.rohan` (Planners), `gantt.viewer` (Meera Joshi, Viewer).

Demo data: **Riverside Office Tower** (construction, Mon–Sat site calendar, crane), **ERP Rollout –
Phase 2** and **Product Launch Q1** (office calendar). 117 tasks, 4 outline levels, 92 links (70 FS,
17 SS, 4 FF, 1 SF, a lead, elapsed curing lags), a public holiday, 3 days of time off for Kabir. Since
Phase 2 the **scheduler** lays the plan out; work before today is done / under way (status date =
install day); the *Contract Baseline* is captured; then the crane arrives 2 working days late (SNET on
Formwork L1): the slip runs down the critical path and Practical Completion misses its deadline by
2 days (negative float). Dates follow the install day.

---

## Phases overview

| Phase | Weeks (plan) | State |
|-------|--------------|-------|
| 0 — Spikes | 1 | Field spike ✅ · calendar spike ✅ (kept as `test_calendar_matches_odoo`) · canvas spike ✅ (kept as the bench page + `tk_gantt_perf`) |
| 1 — Data layer | 2 | ✅ Done |
| 2 — Scheduling engine | 3 | ✅ Done |
| 3 — Renderer | 4 | ✅ Done |
| 4 — Interaction | 3 | ✅ Done |
| 5 — Resources, workload, levelling | 3 | ✅ Done |
| 6 — Analysis, baselines, export (**MVP**) | 3 | ✅ Done |
| 7 — Hardening + launch | 3 | ✅ Done |
| 8 — EVM addon | 2 | ✅ Done |
| 9 — Exchange addon | 2 | ✅ Done |
| 10 — AI addon | 2 | ✅ Done (waiting for OK) |

---

## Phase 1 — Skeleton and data layer ✅

Exit criteria: *installs and upgrades cleanly on 19 Community and Enterprise, with and without demo data;
all models CRUD-able from the UI; all tests green; ACLs and rules verified per group.*

| # | Task | State | Files |
|---|------|-------|-------|
| 1.1 | Plan v1.1: all review fixes + ADR-001…007 | ✅ | `tk_gantt_neo_architecture.md` |
| 1.2 | Manifest, icon, app menu | ✅ | `__manifest__.py`, `static/description/icon.png`, `views/menu_views.xml` |
| 1.3 | Security: privilege, Viewer / Planner / Administrator, ACLs, multi-company rules, visibility rules that restate core (a link needs **both** tasks visible) | ✅ | `security/` |
| 1.4 | Task schedule fields, `_tk_gantt_date_fields()` hook, schedule version (SQL counter), payload version per project, change log on every schedule change, no chatter tracking on engine fields | ✅ | `models/project_task.py`, `models/project_project.py` |
| 1.5 | Links: FS/SS/FF/SF, lag/lead, one per pair, loop check with path, **two-way sync with "Blocked By"**, copies keep type/lag | ✅ | `models/tk_gantt_link.py` |
| 1.6 | Assignments on `resource.resource` (people + equipment), **two-way sync with assignees**, planned hours on the task calendar | ✅ | `models/tk_gantt_assignment.py` |
| 1.7 | Baselines: capture, one active per project, limit, variance in working days, full (cost) baselines | ✅ | `models/tk_gantt_baseline*.py` |
| 1.8 | Themes (8, CSS-injection-safe tokens), grid columns (22), saved views, append-only change log + retention cron | ✅ | `models/tk_gantt_theme*.py`, `tk_gantt_column.py`, `tk_gantt_view_config.py`, `tk_gantt_change_log.py`, `data/` |
| 1.9 | Install hook: existing "Blocked By" and assignees adopted | ✅ | `__init__.py` |
| 1.10 | Views for every model, task form **Schedule** page, project form fields + Baselines button, Settings app | ✅ | `views/` |
| 1.11 | Demo generator (deterministic, relative dates) | ✅ | `models/tk_gantt_demo.py`, `demo/tk_gantt_demo.xml` |
| 1.12 | Enterprise bridge: dates = native planned dates, `tk_deadline`, install migration | ✅ | `tk_gantt_neo_enterprise/` |
| 1.13 | Tests: 73 core + 6 bridge; matrix CE/EE × demo/no demo; Community → Enterprise migration checked on a copy | ✅ | `tests/` |

### Found and fixed while building
- **Odoo 19 core bug:** copying a task with sub-tasks pairs copies by position (`_create_task_mapping`) and
  swaps equal siblings, so core copies "Blocked By" onto the wrong tasks. Gantt Master pairs by creation
  order and repairs both the links and "Blocked By". Test: `test_copy_keeps_links_on_the_right_tasks`.
- Partial unique indexes ("one active baseline", "one default theme") need the old row flushed first.
- The Settings menu needs `base.group_system`, otherwise a Gantt Administrator gets a failing menu.

### What the user can try now (Phase 1)
1. Gantt Master → Schedule → **Dependencies**: all links, grouped by project; filter by type, lag, cross-project.
2. Open a task → **Schedule** tab: dates, duration, constraint, progress, predecessors/successors, resources.
   Add a predecessor there, then open the **Blocked By** tab: it is there too (and the other way round).
3. Add an assignee on a task → a 100 % assignment appears; add the crane as a resource → assignees unchanged.
4. Riverside Office Tower → **Baselines** button → *Contract Baseline* → Pile driving / Pile caps are 2 days late.
5. Gantt Master → **Change Log**: every date change, who, when, from where.
6. Configuration → Themes / Grid Columns / Saved Views / Settings.
7. Log in as `gantt.viewer`: everything is read-only in Gantt Master; no Change Log, no Configuration.

### Known limits (planned, not bugs)
- No scheduler yet: editing a start date does not move the finish or the successors (Phase 2).
- No Gantt chart yet: the root menu opens Dependencies (Phase 3 switches it to the Gantt).
- Task copies get 100 % assignments (units are not copied yet).
- Enterprise recomputes Allocated Time from the planned dates; that is Enterprise behaviour, kept as is.

---

## Phase 2 — Scheduling engine ✅

Exit criteria: *tests green; 10k-node network in < 500 ms; floats match MS Project on 3 real projects.*
→ Green on CE/EE × demo/no demo; 10k tasks / 25k links in ~340 ms (`tk_gantt_perf`);
**MS Project cross-check still open** — needs 3 real MS Project `.xml` exports from you.

| # | Task | State | Files |
|---|------|-------|-------|
| 2.1 | Calendar spike → `CalendarIndex`: bisect over merged intervals, finish/start semantics, lazy horizon both ways, DST, holidays; Odoo intervals cached per 3-month block (`ormcache`), cleared when working time changes | ✅ | `models/engine/calendar.py`, `models/resource_calendar.py` |
| 2.2 | Engine types (frozen inputs) | ✅ | `models/engine/types.py` |
| 2.3 | Network: summary links pushed down to leaves, Kahn order, loop with its path | ✅ | `models/engine/network.py` |
| 2.4 | CPM: status date + actuals (done / started / not started), forward, backward, ALAP (within free float), total + free float per link type, driving links, summary roll-up (dates, float, weighted progress) | ✅ | `models/engine/cpm.py` |
| 2.5 | All 8 constraints; honor constraint dates on (negative float) or off; deadlines drive float | ✅ | `models/engine/constraints.py` |
| 2.6 | Service: builds from Odoo, writes dates as the user (clear error if not allowed), float by bulk SQL, driving flags, cross-project cascade, run once at commit (`cr.precommit`) | ✅ | `models/engine/service.py` |
| 2.7 | Typed dates like MS Project: start → SNET (finish follows), finish → duration; also on create and from the Enterprise Gantt | ✅ | `models/project_task.py` |
| 2.8 | **Reschedule** button (Gantt administrators) → preview (moves, finish slip, critical, negative float; other status date) → Apply | ✅ | `wizard/tk_gantt_reschedule_wizard*.py/xml` |
| 2.9 | Nightly float + critical cron (no dates moved, no version bump) | ✅ | `data/ir_cron_data.xml` |
| 2.10 | Settings: reschedule automatically, honor constraint dates | ✅ | `views/res_config_settings_views.xml` |
| 2.11 | Links: a task cannot be linked to its own parent; one loop check per batch | ✅ | `models/tk_gantt_link.py` |
| 2.12 | Demo rebuilt on the scheduler (plan → actuals → baseline → late crane → negative float) | ✅ | `models/tk_gantt_demo.py` |
| 2.13 | Enterprise: plans made in the native Gantt before install stay manual; native fields written directly | ✅ | `tk_gantt_neo_enterprise/` |
| 2.14 | Fixture corpus: **50 named networks** (38 textbook on 24 h, 12 on working calendars); JSON, shared with the JS preview later | ✅ | `tests/fixtures/*.json`, `models/engine/fixtures.py` |
| 2.15 | Tests: calendar, engine, fixtures, scheduler service, wizard, performance (39 new) | ✅ | `tests/` |

### Found and fixed while building
- Core Odoo drops a project's **start date** when it has no **end date** (one range): the engine then
  planned from "now". Tests and demo set both; noted as pitfall 22.
- `cr.flush()` and savepoints run precommit hooks too: test setup left a queued reschedule behind.
- On Enterprise a typed start bumped the schedule version twice (related-field nested writes): native
  fields are now written directly.
- A typed start later than the old finish was refused before the scheduler could move the finish:
  the finish now follows the start.
- Speed: first write of 1,000 tasks 5.0 s → 1.9 s (one log create, one version update, bulk SQL for
  float); 2,000 links 33 s → 11 s (one loop check per batch).

### What the user can try now (Phase 2)
1. Riverside Office Tower → a task → **Schedule** tab: early/late dates, total/free float, critical.
   Dependencies list: the **Driving** column shows which link sets each start.
2. Change a task's duration and save → the successors move (look at their dates / the change log:
   source *Scheduler*).
3. Type a new Start on an auto task → it gets *Start No Earlier Than* and keeps its duration.
4. Riverside Office Tower → **Reschedule** (as admin / `gantt.manager`): preview, change the status
   date, *Preview Again*, *Apply*.
5. Practical Completion shows **−2 days** of float: the late crane (Formwork L1, SNET) against the
   deadline. Remove the constraint on Formwork L1 and save → float comes back to 0.
6. Settings → Gantt Master: turn *Reschedule Automatically* off, or *Honor Constraint Dates* off.

### Known limits (planned, not bugs)
- ~~Still no Gantt chart~~ → Phase 3.
- Resource levelling moved to Phase 5 (next to the workload).
- Bulk link creation still writes core "Blocked By" per successor (~5 ms/link); a bulk path comes with
  MS Project / XER import (Phase 9).
- ALAP means "as late as possible without delaying any successor" (MS Project), so ALAP tasks usually
  show 0 float and critical.

---

## Phase 3 — Renderer ✅

Exit criteria: *demo data renders at all zoom levels in LTR and RTL; 60fps pan and zoom on the 10k synthetic
project; SVG and Canvas output visually identical.*
→ All met. Demo tower checked by screenshot at every zoom in LTR and RTL. 10k tasks / 25k links: worst frame
p95 **2.7–3.5 ms** inside Odoo (budget 16 ms). Canvas vs SVG of the same scene: **< 2 %** of pixels differ
(text anti-aliasing).

| # | Task | State | Files |
|---|------|-------|-------|
| 3.1 | Canvas spike: 10k rows, 25k links, labels, year zoom, layered canvases, LTR + RTL → p95 2.4 ms (5.4 ms with forced raster) | ✅ | `static/tests/bench/render_bench.html`, `static/tests/helpers/synthetic.js` |
| 3.2 | Payload RPC: named positional columns, flags bitmask, outline + WBS, one SQL read (record rules via `search`), visible extra columns only, calendars, baseline, themes, saved view, `{'unchanged': true}` on same versions | ✅ | `models/tk_gantt_payload.py` |
| 3.3 | Client action `tk_gantt_neo.gantt` (`/odoo/gantt-neo`), root menu → Gantt, **Gantt** button on the project form, breadcrumbs (`Layout`) | ✅ | `static/src/action/`, `views/tk_gantt_client_action.xml`, `views/menu_views.xml` |
| 3.4 | Store: plain JS + revision counter, outline rows, expand / collapse | ✅ | `static/src/core/gantt_store.js` |
| 3.5 | Time scale: Hour / Day / Week / Month / Quarter / Year, two tiers, ISO weeks, labels shortened to fit | ✅ | `static/src/utils/time_scale.js` |
| 3.6 | Viewport: px ↔ time **LTR and RTL**, zoom at pointer, fit, row maths, RTL `scrollLeft` | ✅ | `static/src/core/viewport.js` |
| 3.7 | Scene builder → display list: ruler, non-working shading (calendar), guides (project start/finish, status date, today), bars, progress, summary brackets, milestones, manual / critical / late / negative float, deadline, float bar, baseline ghost, labels, hover + selection, hit test | ✅ | `static/src/render/scene_builder.js`, `display_list.js` |
| 3.8 | Canvas target: 4 layered canvases (ruler, background, bars, overlay), DPR, repaint only changed layers | ✅ | `static/src/render/canvas_target.js`, `components/timeline/` |
| 3.9 | Grid: DOM, visible rows only, columns from *Grid Columns*, resizable columns + splitter, outline tree, synced scroll, avatars | ✅ | `static/src/components/grid/` |
| 3.10 | Link router: FS / SS / FF / SF orthogonal paths, arrows, driving links stronger, mirrored in RTL | ✅ | `static/src/render/link_router.js` |
| 3.11 | Themes: tokens → CSS variables and canvas colours; Odoo dark mode picks a dark theme | ✅ | `static/src/render/theme.js` |
| 3.12 | SVG target: same display list → SVG, pixel-diff test against the canvas | ✅ | `static/src/render/svg_target.js` |
| 3.13 | Toolbar: project, zoom, today, fit, critical / links / baseline / float, expand / collapse, theme, Reschedule, reload | ✅ | `static/src/components/toolbar/` |
| 3.14 | Saved view per user and project: zoom, toggles, theme, grid and column widths, collapsed rows, scroll date (saved on leave) | ✅ | `models/tk_gantt_payload.py` (`gantt_neo_save_view`), action |
| 3.15 | Tests: 10 payload, 27 Hoot unit tests (run from Python), tours LTR + RTL; tagged: screenshots, render bench, payload perf | ✅ | `tests/test_payload.py`, `tests/test_gantt_ui.py`, `static/tests/` |

Measured (10k tasks / 25k links, this Mac):

| What | Result | Budget |
|------|--------|--------|
| Engine | ~340–350 ms | 500 ms |
| One edit saved (write + whole-project reschedule + answer), Phase 4 | ~4.2 s | 10 s (test) |
| Levelling 9,000 staffed tasks, 40 people, Phase 5 | ~10 s first, ~3 s cached | — |
| Payload (server) | ~0.9 s, 2.3 MB JSON, 0.33 MB gzipped | 1.5 s (test) |
| Frame p95, bench page | 2.4 ms (5.4 ms forced raster) | 16 ms |
| Frame p95, inside Odoo | 2.7–3.5 ms | 16 ms |

Screenshots: `docs/screenshots/p3_*.png` (fit, hour, day, year zoom LTR; month zoom and baseline + float RTL).
Phase 5: `docs/screenshots/p5_*.png` (workload pane LTR / RTL, one person's tasks outlined).
Phase 4: `docs/screenshots/p4_*.png` (details and inbox panels LTR / RTL, keyboard link mode).

### Found and fixed while building
- Payload v1 read tasks through the ORM: 2.2 s and 3.8 MB for 10k tasks. Now `search()` for the record rules,
  one SQL read for the fixed columns, only visible extra columns: ~0.9 s, 2.3 MB.
- **OWL:** a getter named `window` cannot be used in a template (browser global) → "Invalid loop expression".
- **v19:** a client action has no breadcrumbs without `Layout` + `env.config`; the saved view must be written
  in `beforeLeave` and the promise returned, or the next open reads the old one.
- RTL: dates in grid cells were reordered (`30/09/2026` → mixed) → `unicode-bidi: plaintext`.
- Ruler went blank at Day zoom (12 h ticks too narrow for labels) → minimum width per tick unit; noisy
  weekend stripes at Quarter / Year → shading only from 5 px per day.
- Zoom buttons could land on an empty area → zoom keeps the selected bar in place, else scrolls to the
  first task of the visible rows.
- The Enterprise payload test used `date_deadline`; the deadline field comes from `_tk_gantt_date_fields()`.

### What the user can try now (Phase 3)
1. **Gantt Master** (root menu) opens the Gantt; or Riverside Office Tower → **Gantt** button.
2. Zoom: the Hour … Year buttons, `+` / `−`, or **Ctrl + wheel** on the chart (zooms at the pointer).
   **Today** and **Fit** move the view.
3. Toggles: **Critical** (red path to Practical Completion), **Links**, **Baseline** (Contract Baseline
   ghosts: Pile driving / Pile caps 2 days late), **Float** (bars after each task; −2 days at the end).
4. Grid: collapse a phase with ▸, drag column edges and the splitter, click a row (the chart scrolls to the
   bar), double-click a row or a bar → task form; save → the chart reloads.
5. Hover a bar: tooltip with dates, duration, float, progress.
6. Theme menu (8 themes); switch Odoo to dark mode → a dark theme by default.
7. Leave with the breadcrumb and come back: zoom, theme, collapsed rows, widths and position are kept
   (per user, per project).
8. **RTL:** set your language to Arabic or Hebrew, or in the browser console:
   `localStorage.setItem('tk_gantt_neo.direction', 'rtl')` then reload (`removeItem` to go back).
9. As `gantt.viewer`: everything shows, no Reschedule button.
10. Bench page (see *How to run*): 10k tasks, frame times in the page.

### Known limits (planned, not bugs)
- **Read-only chart:** no drag, resize, link drawing, inline edit or undo yet — Phase 4.
- Long links run along row borders instead of around other bars; routing polish in Phase 4.
- No column picker on the screen yet: columns come from Configuration → Grid Columns (only visible columns
  are sent).
- The toolbar wraps to two lines on a 1366 px wide screen.
- No workload / capacity (Phase 5), no PDF / SVG / PNG export button (Phase 6; the SVG target is ready).
- MS Project cross-check (Phase 2) still needs 3 real `.xml` exports from you.

---

## Phase 4 — Interaction ✅

Exit criteria: *every edit round-trips correctly; optimistic prediction matches the server result on 95%+ of drags
on the demo data; two-browser conflict test behaves per section 6.6; keyboard-only move and link work.*
→ All met. The browser's guess matched the server on **196 of 196** edits (100 %) on the three demo projects.
Tests: Community 143/143 and Enterprise 149/149, each with and without demo data.

| # | Task | State | Files |
|---|------|-------|-------|
| 4.1 | Write RPC `gantt_neo_write`: batch of commands in one transaction, rows locked and versions compared (conflict names who), scheduler run in the call, answer = every changed task and link, `reload` when someone else changed the project | ✅ | `models/tk_gantt_write.py` |
| 4.2 | Payload for the browser scheduler: hours, actual dates, version per task; link lag mode; tasks of other projects linked to these (fixed); calendars with hours per week and a wider range; schedule start and settings | ✅ | `models/tk_gantt_payload.py` |
| 4.3 | Browser scheduler: calendar maths, network, CPM — a line-by-line port; **50/50 fixtures** give the server's answers | ✅ | `static/src/engine/{calendar_index,network,cpm}.js`, `static/tests/helpers/cpm_fixtures.js` (generated) |
| 4.4 | Preview of an edit: the same input as the server builds; whole project up to 3,000 tasks (float and critical path at once), successors only above | ✅ | `static/src/engine/cpm_preview.js` |
| 4.5 | Commands (move, start, finish, progress, schedule, fields, links) with undo; command bus: optimistic, one call at a time, reconcile + amber flash, conflict pause, 100 undo steps, quick repeats merged | ✅ | `static/src/core/commands.js`, `core/command_bus.js` |
| 4.6 | Drag: move (with calendar snapping per zoom), start and finish edges, progress handle, link handle onto another task (FS / FF, invalid targets in red, loops refused at once), marquee, bulk move, Space + drag to pan, auto-scroll, Escape cancels; DOM handles on the selected bar | ✅ | `static/src/components/timeline/`, `render/scene_builder.js` (overlay) |
| 4.7 | Keyboard: ↑ ↓ select, ← → move (mirrored in RTL), Shift + ← → duration, L link mode, Enter details, Delete link, Ctrl + Z / Y, Ctrl + F find, + / − zoom, T today; `aria-live` announcements | ✅ | `static/src/action/gantt_neo_action.js` |
| 4.8 | Inspector: name, mode, start, finish, duration, % complete, constraint, deadline, float; predecessors / successors with type and lag; link editor | ✅ | `static/src/components/inspector/` |
| 4.9 | Unscheduled inbox: drag onto the chart or "schedule today" | ✅ | `static/src/components/unscheduled/` |
| 4.10 | Conflict bar (Reload / Keep mine), saving indicator, undo / redo / link / find / panels in the toolbar | ✅ | action, `components/toolbar/` |
| 4.11 | Link routing: detours run just inside the row, not on the row border (Phase 3 known limit) | ✅ | `render/link_router.js` |
| 4.12 | Tests: 15 server write tests; 14 new Hoot tests (41 in all) (JS engine on the corpus, commands, command bus with a fake server, editing overlay); edit tour LTR (63 steps) + RTL; prediction check on demo data | ✅ | `tests/test_write.py`, `static/tests/`, `tests/test_gantt_ui.py` |

### Found and fixed while building
- **Saving one edit on a 10,000-task project took 40 s** (and the payload 20 s in the perf test): one link
  search "successor in these tasks OR predecessor in these tasks" let PostgreSQL pick a very bad plan. Two
  indexed searches instead (`tk.gantt.link._tk_touching`, also used by the scheduler and task copies):
  **~4 s** per save, payload back under 1.5 s. The perf test now guards both.
- **% complete was rounded in the payload** (83.33 instead of 83.333): the browser finished a started task 6 s later,
  which pushed it and its successors a working day. Found by the prediction check on the ERP demo project.
- Resizing to 13 h gave a 1.63-day duration (rounded to 2 decimals): durations now keep 4 decimals.
- OWL: template variables named like a component getter break rendering (`task`, `link` in the inspector).
- A quick second move of the same task merged into one undo step: a refused (conflicting) edit must also leave
  that merged step.
- The conflict bar's buttons took the keyboard focus with them: the focus goes back to the chart.
- Odoo's date input showed seconds even with minute rounding: it needs an explicit format.
- RTL: numbers and dates in the side panel were reordered ("2-", "AM 02:30"): kept left to right.

### What the user can try now (Phase 4)
1. Open the Gantt (Riverside Office Tower). Click a bar: handles appear. Drag it, or drag its ends, the
   small triangle under it (progress) or the circle at its finish corner onto another task (link).
   The successors move at once; "Saving…" then "Saved" in the toolbar.
2. Keyboard only: click a row, then ↑ ↓, ← → (one working day; one hour at Hours zoom), Shift + → (longer),
   L then ↓ and Enter (link), Ctrl + Z / Ctrl + Shift + Z, Delete on a selected link, Enter for the details.
3. Toolbar: undo / redo, link, find a task (Ctrl + F), the **details** panel and the **unscheduled** inbox.
4. Details panel: rename, change the duration, the constraint, a deadline; change a link's type or lag.
5. Two browsers (or two users): move the same task in both. The second gets the conflict bar with the other
   person's name: *Keep mine* or *Reload*.
6. Ctrl + click or drag on empty space to select several tasks, then drag one of them or press →: all move.
7. As `gantt.viewer`: no handles, arrows only scroll; the server refuses writes anyway.

### Known limits (planned, not bugs)
- A summary bar cannot be dragged (moving all its children) and a started task cannot be moved (only made longer).
- Snapping follows the task calendar, not the assigned people's time off (Phase 5, with the workload).
- `gantt_neo_simulate` (what-if) is not built: the levelling preview (Phase 5) is its first user.
- Above 3,000 tasks the preview moves dates only; float and critical path wait for the server.
- On a 10,000-task project a save takes ~4 s on the server (the screen is instant; "Saving…" shows until it is
  done, and edits made meanwhile go together in the next call). The scheduler reads the tasks through the ORM;
  a bulk SQL read (as the payload does) should bring it under 1 s — planned for Phase 7 (hardening).
- Touch: dragging works with a pen or mouse; on touch screens the chart scrolls instead.
- MS Project cross-check (Phase 2) still needs 3 real `.xml` exports.

---

## Phase 5 — Resources, workload, levelling ✅

Exit criteria: *heatmap numbers reconcile to the hour against a manually computed spreadsheet for a 5-person,
40-task project including a Time Off record.*
→ Met on the server (every person × day against the spreadsheet arithmetic, to the hour) and in the browser (the
heatmap's hours equal the server's for each person).
Tests: Community 170/170 and Enterprise 176/176, each with and without demo data; the browser still predicts every
edit of the rebuilt demo exactly (192/192).

| # | Task | State | Files |
|---|------|-------|-------|
| 5.1 | Capacity and demand: assignments, each resource's calendar and its time off (as gaps in the calendar), its work in other projects (dates and units only) in the payload; `_tk_workload` on the server, per local day | ✅ | `models/tk_gantt_resources.py`, `models/tk_gantt_payload.py` |
| 5.2 | Workload pane: one row per person / machine, day / week / month cells by zoom, green to full, red above, hours in the cell, tooltip with available / planned / load / other projects / tasks; over-allocated hours per person; click a person to outline their tasks on the chart; resizable, saved in the view; follows every drag at once | ✅ | `static/src/core/workload.js`, `render/workload_builder.js`, `components/workload/` |
| 5.3 | Leveller: serial placement by priority, float, start; waits for room day by day (time off included, other projects counted); reports what waiting cannot solve; stored as a levelling delay the scheduler keeps (`tk_level_start`) | ✅ | `models/engine/leveller.py`, `models/engine/cpm.py`, `models/engine/service.py` |
| 5.4 | Level Resources wizard: preview (tasks that wait, finish slip, float lost, over-allocations left, with the resources behind each), Only Within Float, Apply, Clear Levelling; button on the project and in the Gantt toolbar | ✅ | `wizard/tk_gantt_level_wizard*`, `views/project_project_views.xml` |
| 5.5 | Assignments from the details panel: add a person or equipment, units %, remove; undo; saved through `gantt_neo_write` | ✅ | `components/inspector/`, `core/commands.js`, `models/tk_gantt_write.py` |
| 5.6 | Effort-driven durations (work stays: more people, shorter task), on the server and in the browser preview | ✅ | `models/tk_gantt_assignment.py`, `core/commands.js` |
| 5.7 | The scheduler and the browser engine know the levelling delay; 2 new fixtures (52 in all, both engines) | ✅ | `models/engine/`, `static/src/engine/cpm.js`, `tests/fixtures/` |
| 5.8 | Demo: people on their own calendars (site crew six days, office five), paperwork on the office calendar | ✅ | `models/tk_gantt_demo.py` |
| 5.9 | Tests: workload reconciliation + parity, 12 leveller, 7 wizard, effort-driven, assignments through the write call, 6 Hoot tests, workload tour | ✅ | `tests/test_workload.py`, `test_leveller.py`, `test_level_wizard.py`, `static/tests/workload.test.js` |

### Found and fixed while building
- **The Reschedule button inside the Gantt (Phase 3) did not open**: an action returned through an RPC needs
  `views` (a button gets them filled in, an RPC does not). Found by the new tour; fixed for both wizards.
- The site calendar works Saturdays, the people did not: levelling "waited" for a Saturday that never comes.
  A day a person never works is now reported (waiting cannot help); only time off is waited for.
- The demo crew had the company (office) calendar: the heatmap showed them over-allocated every Saturday.
  The demo now gives people their own calendars.
- Effort-driven round trips drifted (2 → 1.3333 → 1.9999 days): 6 decimals for those durations.

### What the user can try now (Phase 5)
Use the rebuilt demo database `19_gantt_neo_p5` (see *How to run*; same logins).
1. Gantt → **Workload** (chart icon in the toolbar): one row per person and the crane under the chart.
   Red = over-allocated; the badge is the extra hours over the plan. Hover a cell: hours, load, other projects,
   which tasks. Change the zoom: cells become weeks, then months.
2. Click **Kabir Mehta** in the workload: his tasks are outlined on the chart.
3. Drag one of Kabir's tasks: his row changes at once.
4. Details panel → **Resources**: add someone (or the crane), set 50 %, remove; tick **Effort driven** and add a
   second person: the task gets shorter.
5. **Level** (toolbar, Gantt administrators) or **Level Resources** on the project: the preview lists the tasks
   that must wait and why; try *Only Within Float*; **Apply**; the tasks move and keep their delay when you
   reschedule; **Clear Levelling** puts everything back.
6. Riverside Office Tower: *Commissioning* stays over-allocated: Diya (office, Mon–Fri) is planned on the site
   calendar (Mon–Sat). The preview says so instead of delaying the project for ever.

### Known limits (planned, not bugs)
- Levelling compares days, not hours within a day; a task waits for its people rather than being split around
  their time off.
- Each project is levelled on its own (other projects' work is counted, not moved).
- No costs yet (rates, cost per task): Phase 8 (EVM).
- Scale (10,000 tasks / 25,000 links): levelling 9,000 staffed tasks with 40 people takes ~10 s the first time
  (loading calendars), ~3 s after; the first schedule of an imported project takes ~1 min and an edit that moves
  many tasks ~10 ms per moved task (dates are written through the ORM, one task at a time). A bulk write is
  planned for Phase 7 (hardening).
- The demo is heavily over-allocated on purpose (the same five people on three projects): levelling it slips the
  ERP and launch projects by about two months.

---

## Phase 6 — Analysis, baselines, export ✅ — the MVP line

Exit criteria: *this is the sellable MVP* (plan §12).
→ Met: every Phase 6 item is in, the PDF / PNG / SVG / Excel exports work from the Gantt, the server checks
everything the browser sends for printing, and the KPIs are checked against hand-computed values.
Tests: Community 180/180 and Enterprise 186/186, each with and without demo data.

| # | Task | State | Files |
|---|------|-------|-------|
| 6.1 | Driving path: select a task, toolbar **Driving Path** — what sets its start, back to the start of the plan, outlined on the chart (critical path, float bars and negative float were in since Phase 3) | ✅ | `action/gantt_neo_action.js` (`drivingPath`), `render/scene_builder.js` (overlay) |
| 6.2 | **Capture Baseline** wizard (name, schedule / full, make current) from the project and the Gantt's export menu; **Baseline Variance** (the current baseline's lines) | ✅ | `wizard/tk_gantt_baseline_wizard*`, `models/project_project.py` |
| 6.3 | KPI service `tk.gantt.kpi`: finish, slip against the baseline (working days), progress, planned progress, schedule index, critical / negative float / late / overdue, next milestones, over-allocated people | ✅ | `models/tk_gantt_kpi.py` |
| 6.4 | **Summary** side panel: the KPIs as cards and lists, refreshed after edits; click a milestone to select it, a person to open the workload on them | ✅ | `components/summary/` |
| 6.5 | Print scene from the screen's display lists: task table + chart, every visible row, the whole span fitted, layers clipped, pages of rows with the ruler and header repeated | ✅ | `render/print_builder.js` |
| 6.6 | Exports: **PDF A3 / A4** (server report, KPIs on top, compact header, page n / m), **PNG** (2×), **SVG**, **Excel** (Tasks, Links, Resources, Baseline sheets) | ✅ | `models/tk_gantt_export.py`, `report/tk_gantt_report.xml`, `components/toolbar/` |
| 6.7 | The server checks every SVG (whitelist of elements, attributes, values; no entities, no network) before the report engine sees it (ADR-011) | ✅ | `models/tk_gantt_export.py` (`clean_svg`) |
| 6.8 | **History** of the selected task in the details panel (from the change log written per batch since Phase 4) | ✅ | `components/inspector/`, `models/tk_gantt_write.py` (`gantt_neo_history`) |
| 6.9 | New default theme **Sky** (light blue + yellow); canvas text sharp at any browser zoom | ✅ | `data/tk_gantt_theme_data.xml`, `render/canvas_target.js`, `components/timeline/` |
| 6.10 | Tests: 3 KPI (hand-computed), 6 export (11 hostile SVGs, real two-page PDF, report pages, workbook + access, capture, history), 4 Hoot (print, pages, cut / RTL, driving path), the report tour, Phase 6 screenshots | ✅ | `tests/test_kpi.py`, `tests/test_export.py`, `static/tests/print.test.js`, `static/tests/tours/` |

### Found and fixed while building
- **Blurred chart text** (most visible at browser zoom 110–125 %): text was drawn on a transparent canvas (grey
  anti-aliasing only), the backing store was a fraction of a pixel off its CSS size at non-integer pixel ratios,
  and baselines fell between device pixels. Now one opaque chart canvas, pixel-exact backing store, text snapped
  to device pixels, the stage aligned to whole pixels. Before / after: `docs/screenshots/text_sharpness_before_after.png`.
- **The PDF had no chart**: wkhtmltopdf's old WebKit draws an inline SVG scaled to the page as nothing. Each page
  is now an image (data URI) of the checked SVG.
- The company address ran into the PDF title (the full company header needs a 52 mm top margin): the PDF uses
  Odoo's one-line internal header (date, company, page n / m).
- The first week label of the ruler printed over the Finish column, and the last bar labels were cut: each print
  layer is clipped to its area, and room is kept after the last bar.
- A long plan on one PDF page would be unreadable: rows are cut into pages (A3: 59 rows, A4: 38), each with the
  ruler and the table header, on one time scale.
- Phase 5 leftovers: the side panel jumped to the first column of the screen (CSS grid); a person's tasks stayed
  outlined after the workload was closed; in right-to-left, "+260 h", "-2 d" and "2 working days late" came out
  in the wrong order (plain-text bidi now).

### What the user can try now (Phase 6)
Use the demo database `19_gantt_neo_p5` (see *How to run*; same logins).
1. Gantt → **Summary** (dashboard icon next to the details button): finish date and slip against the *Contract
   Baseline*, progress against plan, risks, next milestones, who is over-allocated. Click *Kabir Mehta*: the
   workload opens on him.
2. Select *Foundation inspection* → toolbar **Driving Path** (fork icon): the chain of tasks that sets its date is
   outlined.
3. Export menu (download icon): **PDF (A3)** / **PDF (A4)** — the chart with the task table and the KPIs; collapse
   the outline to print only the summary tasks; turn on Baseline / Float first to print them. **Image (PNG)**,
   **Vector (SVG)**, **Excel** (four sheets).
4. Export menu → **Capture baseline…** (planners): name it, keep *Make it the current baseline*; the summary now
   compares with it. **Baseline variance**: task by task, start / finish / duration against the baseline.
5. Select a task → details panel → **History**: every change, who, when, from the Gantt or the scheduler.
6. The project form has a **Capture Baseline** button too.
7. Theme menu: **Sky** is the new default (Light, Dark, High Contrast and the others are still there). Zoom the
   browser to 110 % or 125 %: the chart text stays sharp.

Screenshots: `docs/screenshots/p6_summary_driving_ltr.png`, `p6_summary_driving_rtl.png`, `p6_export_menu_ltr.png`,
`p6_pdf_a3_ltr.png`, `p6_pdf_a3_rtl.png`, `p6_pdf_a4_two_pages_ltr.png` (all the earlier ones are refreshed with the
Sky theme).

### Known limits (planned, not bugs)
- PDF: rows are paged, the time axis is fitted to the page width (no sideways tiling of long timelines: v1.1).
  Up to 600 rows are printed (a warning says so); collapse the outline for more. The PDF needs wkhtmltopdf on the
  server, as every Odoo report does.
- One baseline is compared at a time (multi-baseline compare: v1.1); no KPI dashboard outside the Gantt.
- KPIs are computed on demand (one project, < 1 s on the demo); not stored, not on a cron (the AI addon, Phase 10,
  will read the same service).
- Saving many moved tasks still costs ~10 ms per task on the server (Phase 5 note): bulk write in Phase 7.

---

## Phase 7 — Hardening + launch ✅

Exit: the product is ready to list (plan §12). → Met, except hosting the live demo, which needs a server and a
domain: the kit is ready and tested (`docs/DEMO_INSTANCE.md`).
Tests: Community 186/186 and Enterprise 192/192, each with and without demo data.

| # | Task | State | Files |
|---|------|-------|-------|
| 7.1 | Scheduler: one SQL read per project, one bulk UPDATE per run (dates, float, versions), change log in one INSERT, then Odoo recomputes what depends on the dates (ADR-012). Fresh planner statistics when a big transaction created the tasks | ✅ | `models/engine/service.py`, `models/tk_gantt_change_log.py` |
| 7.2 | Assignment hours through the engine's calendar index (one per calendar) | ✅ | `models/tk_gantt_assignment.py` |
| 7.3 | Perf tests: first schedule of an imported plan, an edit that moves every task, an edit that moves the finish (10k / 25k), with budgets; vacuum before the run | ✅ | `tests/test_performance.py` |
| 7.4 | Memory: nothing piles up over 24 project switches; timers cancelled when the Gantt closes; late answers for another project dropped | ✅ | `tests/test_gantt_ui.py` (`TestGanttMemory`), `action/`, `components/summary/` |
| 7.5 | Accessibility: readable colours in every theme (text 4.5:1, lines and focus 3:1, outlines for pale bars, readable text on coloured cells) (ADR-013); High Contrast AAA; names for every control | ✅ | `render/theme.js`, `render/scene_builder.js`, `render/workload_builder.js`, `tests/test_accessibility.py`, `TestGanttAccessibility` |
| 7.6 | Translations: Spanish, French, Arabic, Portuguese, German (641 terms + 8 for the Enterprise bridge), with a test | ✅ | `i18n/`, `tk_gantt_neo_enterprise/i18n/`, `tests/test_i18n.py` |
| 7.7 | Arabic RTL pass: dates and numbers in the user's language, signed numbers, spacing without rtlcss | ✅ | `utils/locale.js`, `utils/time_scale.js`, `action/gantt_neo_action.scss` |
| 7.8 | Live demo kit: nightly rebuild script (neutralized, visitor login, atomic swap) and deployment guide | ✅ (to host) | `tools/demo_instance.sh`, `docs/DEMO_INSTANCE.md` |
| 7.9 | Store listing: page, banner, 18 annotated screenshots, 3 recordings; capture test and annotation tool | ✅ | `static/description/`, `tests/test_store_screens.py`, `tools/store_assets.py` |
| 7.10 | README, install guide, migration guide; manifest summary and description | ✅ | `README.md`, `docs/INSTALL.md`, `docs/MIGRATION.md`, `__manifest__.py` |

Measured on 10,000 tasks / 25,000 links (Phase 6 → Phase 7):

| Operation | Before | Now |
|---|---|---|
| Open the Gantt (payload) | 0.9–1.4 s | ~0.8 s |
| One edit saved and rescheduled | ~4 s | 1–1.3 s |
| First schedule of an imported plan (every task gets dates) | 84 s | ~7.4 s |
| An edit that moves every task | 78 s | 6–7 s |
| An edit that moves the finish (every float changes) | 10 s | ~3.5 s |

### Found and fixed while building
- **The scheduler wrote each task through the ORM** (~10 ms each) and updated the same rows two or three times per
  run, each pass slower than the last (PostgreSQL keeps the old row versions until commit). Now one write per row.
- **PostgreSQL traps:** `NOT x = ANY(big array)` and `id = ANY(array)` inside an expression scan the array for every
  row (1.3 s and 3 s); rows created in the same transaction get every foreign key checked again on update, and with
  the statistics of an almost empty table the parent-task check scanned the whole table (25 s instead of 0.1 s).
- **The perf test measured leftovers**: each run left 69,000 dead rows behind; it vacuums first now.
- **Assignment hours** were computed with a full Odoo calendar call each (~3 ms).
- **Timers after closing**: the view-saving and summary refresh timers could fire after the Gantt was closed; a
  slow answer for the previous project could land on the new one.
- **Contrast**: white figures on the workload's red cells (2.3:1), dark active-button text in two themes, Sky's
  muted text at 4.3:1, pale bars / links / focus ring under 3:1. Fixed for every theme at drawing time.
- **Date fields in the details panel had no label** for screen readers.
- **Untranslatable text**: labels built from English strings in templates, "W"/"Q" on the ruler, "Start" used for
  two things, a field labelled "Tk Can Plan".
- **Arabic**: English dates (the browser's language was used, not the user's), "2-" for "-2", icons touching their
  labels where rtlcss is not installed.

### What the user can try now (Phase 7)
Server: `http://127.0.0.1:8099`, database `19_gantt_neo_p5` (see *How to run*).
1. **Speed**: open Riverside Office Tower, drag tasks, reschedule: saves are back in about a second.
2. **Arabic**: *Settings → Languages* → activate Arabic, switch your user to it, open the Gantt: everything mirrors,
   dates in Arabic, "-2 ي" badges. The same for French, Spanish, German, Portuguese.
3. **Themes**: switch to High Contrast, or create a theme with very pale colours in *Configuration → Themes*: text
   stays readable, pale bars get an outline.
4. **Keyboard / screen reader**: Tab to the chart, arrows to move, `L` to link, Enter for the details.
5. **Store page**: open `tk_gantt_neo/static/description/index.html` in a browser (images next to it).
6. **Docs**: `tk_gantt_neo/README.md`, `docs/INSTALL.md`, `docs/MIGRATION.md`, `docs/DEMO_INSTANCE.md`.

### Known limits / to do outside the code
- **The live demo is not hosted yet**: it needs a server, a domain and a TLS certificate (the kit is ready). Then put
  its address in the manifest (`live_test_url`) and on the store page.
- The store page mentions the planned add-ons (EVM, Exchange, AI) under *On the roadmap*, without prices: remove it
  if you prefer not to announce them.
- Translations were written by AI translators with project-management glossaries and checked automatically
  (complete, placeholders, markup); a native-speaker review before launch is recommended (their notes on
  terminology choices are in the Phase 7 report).
- Grid columns are chosen in *Configuration → Grid Columns* (no column chooser in the grid yet: v1.1).
- The MS Project cross-check with three real project files is still open (needs the `.xml` exports).
- Scheduler moves no longer go through `write()`: another module that reacts to task date changes in `write()`
  does not see the scheduler's moves (it does see people's edits); `_tk_apply` is the hook (ADR-012).

---

## Phase 8 — EVM addon ✅

Plan §12: cost fields on assignments and tasks, cost baselines, the snapshot cron at the status date, PV / EV / AC,
SPI / CPI / CV / SV / EAC / VAC, an S-curve, and the timesheet bridge feeding actual cost. → All built.
Tests: Community 204/204 and Enterprise 210/210, each with and without demo data (the EVM add-on and the timesheet bridge
installed in all four databases).

| # | Task | State | Files |
|---|------|-------|-------|
| 8.1 | Core hooks: an assignment's hourly rate, a task's planned cost (baseline capture and cost variance use them); money format for grid columns, the project currency in the payload | ✅ | `tk_gantt_neo/models/tk_gantt_assignment.py`, `tk_gantt_baseline*.py`, `tk_gantt_payload.py`, `components/grid/` |
| 8.2 | The arithmetic (ADR-014): PV over working calendars, EV, AC to the status date, SV, CV, SPI, CPI, EAC, ETC, VAC, TCPI, the PV curve | ✅ | `tk_gantt_neo_evm/models/evm.py` |
| 8.3 | Costs: hourly cost on resources, fixed cost and other actual cost on tasks; planned cost, actual cost, earned value, cost variance per task | ✅ | `models/resource_resource.py`, `project_task.py`, `tk_gantt_assignment.py` |
| 8.4 | Figures from records (`tk.gantt.evm`), S-curve series, KPIs and PDF lines | ✅ | `models/tk_gantt_evm.py`, `tk_gantt_kpi.py` |
| 8.5 | Snapshots: one per project and status date, weekly cron, *Record Earned Value Now*, list / graph / pivot | ✅ | `models/tk_gantt_evm_snapshot.py`, `views/`, `data/ir_cron_data.xml` |
| 8.6 | Screens: *Earned Value* tab with the S-curve on the project, card + S-curve dialog in the Gantt summary, cost columns | ✅ | `static/src/components/scurve/`, `static/src/summary/`, `data/tk_gantt_column_data.xml` |
| 8.7 | Timesheet bridge: actual cost from timesheets (dated), employee hourly cost | ✅ | `tk_gantt_neo_timesheet/` |
| 8.8 | Demo: rates, materials, cost baselines, spending, weekly history; the tower behind and over budget | ✅ | `models/tk_gantt_evm_demo.py` |
| 8.9 | Tests: engine (4, hand-computed), ORM (8, hand-computed), browser (form + Gantt), Hoot (3), translations; bridge (3) | ✅ | `tk_gantt_neo_evm/tests/`, `tk_gantt_neo_timesheet/tests/` |
| 8.10 | Store page, banner, 3 screenshots; README; translations (es, fr, ar, pt, de) | ✅ | `tk_gantt_neo_evm/static/description/`, `README.md`, `i18n/` |

### Found and fixed while building
- **Actual cost after the status date**: a timesheet logged the day after the status date counted in that date's
  report (lowering the CPI). Costs now stop at the status date.
- The demo tower showed SPI exactly 1.0 (the demo marks past work done on plan, the crane delay is in the future).
  A first fix cut the progress of the work under way and rescheduled: that broke a link of the core demo (a
  "finish no later than" milestone held while its predecessor moved) and the core's demo test said so. Now the
  add-on only adds to the core demo: the signed baseline planned the work under way two working days earlier
  (SPI 0.94), the live schedule is the core's.
- The engine perf test (pure Python) took 709 ms once while the Mac was busy (budget 500 ms); alone, 324 ms.
- A three-week S-curve had no month inside it, so no time labels: weekly labels on short charts.

### What the user can try now (Phase 8)
Server `http://127.0.0.1:8099`, database `19_gantt_neo_p5` (the add-on and its demo are installed there).
1. **Projects → Riverside Office Tower → tab Earned Value**: the S-curve (planned value to the budget line, earned
   value and actual cost up to today, the dashed forecast to EAC), the figures: SPI 0.94, CPI 0.91, EAC above budget.
2. **Gantt → Summary**: the *Earned value* card; click **S-curve**.
3. **Gantt Master → Schedule → Earned Value**: the weekly snapshots of the three projects (list, graph, pivot).
4. Change a task's **% Complete** or **Other Actual Cost** (task, tab *Schedule*, section *Cost*), then
   **Record Earned Value Now** on the project: the figures move.
5. Resources: give the crane another **Hourly Cost**; *Configuration → Grid Columns*: show *Planned Cost* and
   *Earned Value* in the Gantt.
6. With **Timesheets** installed, the bridge installs itself: log time on a tower task, the actual cost follows.

### Known limits (planned, not bugs)
- One currency per project (the company's); costs in other currencies are not converted.
- Progress from timesheets (`% Complete` = hours spent / allocated) is not a progress mode yet (v1.1); progress
  stays what planners enter.
- Fixed costs are spread over the task like its work (no "at start" / "at end" accrual yet).
- The S-curve's earned value and actual cost before the first snapshot are not known (the demo reconstructs them).

---

## Phase 9 — Exchange addon ✅

Plan §8 / §12: MSPDI (MS Project XML) import then export (round-trip the same file and diff), XER (Primavera)
import, the mapping wizard, a dry-run diff, and rollback. → All built, plus the iCal milestone export and feed.
Tests: Community 253/253 and Enterprise 259/259, each with and without demo data (the add-on installed in all four
databases; 49 of its own). 2,000-task import (tagged): ~17 s for the preview and ~17 s for the import.

| # | Task | State | Files |
|---|------|-------|-------|
| 9.1 | Neutral plan model in plain Python (tasks, outline, links, calendars with exceptions, resources, assignments, baseline, notes); one link per pair (largest lag wins, the rest noted), links in dependency order | ✅ | `tk_gantt_neo_exchange/models/formats/plan.py` |
| 9.2 | MS Project XML reader (safe parser: no entities, DTD or network) and writer in schema order (SaveVersion 14): durations, units and elapsed units, lags in tenths of a minute, % lags, constraints, deadlines, manual tasks, progress and actuals, calendars (week, exceptions old and new style, resource calendars on a base), resources, assignments, baseline 0, costs in cents | ✅ | `models/formats/mspdi.py` |
| 9.3 | Primavera XER reader: tables, the project with most activities (or the one chosen), WBS → summary tasks, activities (duration % complete so the remaining duration stays), milestones, constraints, P6 calendar data (nested format), resources and rates, assignments, data date → status date | ✅ | `models/formats/xer.py` |
| 9.4 | Import job: upload → read (projects in the file, counts, notes) → mapping (calendars: create or existing; resources: user by e-mail then name, resource, new resource, leave out) → preview (the whole import + scheduler in a savepoint, rolled back) → import (all or nothing, errors kept on the job) → undo | ✅ | `models/tk_gantt_exchange_job.py`, `tk_gantt_exchange_mapping.py`, `views/` |
| 9.5 | Report: what the import creates, tasks on the file's dates, shifts in working days (top 50), what did not come across (with examples) | ✅ | `views/tk_gantt_exchange_templates.xml` |
| 9.6 | MS Project XML export (calendars with every differing day, resource calendars with their time off, assignments, active baseline), iCal milestones, a secret milestone feed (`/gantt_neo/milestones/<id>/<key>.ics`); every export logged | ✅ | `models/tk_gantt_exchange.py`, `models/project_project.py`, `controllers/main.py` |
| 9.7 | Gantt export menu: MS Project (XML), Milestones (iCal), Import MS Project / Primavera… (administrators) | ✅ | `static/src/export/` |
| 9.8 | Tests (48): formats (24, no database), import (14), export and round trip (6), browser (export menu, report) and feed (3), translations; 2,000-task timing (tagged `tk_gantt_perf`), store images (tagged `tk_gantt_store`) | ✅ | `tests/` |
| 9.9 | Store page, banner, 3 screenshots; README; translations (es, fr, ar, pt, de: 192 terms) | ✅ | `static/description/`, `README.md`, `i18n/` |

### Found and fixed while building
- **Core makes the creator an assignee of every new task**: imported tasks got the importing user on all of
  them (22 assignments instead of 7). Tasks are created with an empty assignee list — an empty list, not a
  "clear" command, which core reads as "assigned now" and then computes the elapsed working time of each task.
- **Long dependency chains overflow Python's stack**: core computes a task's state ("waiting") from its "Blocked
  By" tasks recursively; 2,000 new links in one chain at once hit the recursion limit. The import inserts the
  core pairs in one statement and lets core compute the states in dependency order, 40 tasks at a time.
- **Writing "Blocked By" task by task cost minutes**: each write runs core's own loop check, which walks the
  whole chain (O(n²)). The links already passed Gantt Master's loop check, so the core relation is filled in bulk.
  2,000 tasks: 107 s → 17 s per run (preview or import).
- **Undo must delete time off before its calendar or resource**: a leave left without either becomes time off
  for the whole company.
- The preview result sat in a tab that was not open after clicking Preview: it now shows above the tabs.
- `_()` inside lambdas finds no language (no `self` in the frame): `self.env._` there.
- The report first split sentences around numbers ("of", "in the file,"): untranslatable; the sentences are now
  built whole with placeholders.
- The Mac restarted during the phase: PostgreSQL would not start (stale `postmaster.pid` pointing at a macOS
  process); the lock was moved aside and the service restarted, recovery was clean. `/private/tmp` (the
  scratchpad) is emptied by a restart.

### What the user can try now (Phase 9)
Server `http://127.0.0.1:8099`, database `19_gantt_neo_p5` (the add-on is installed there). Sample files:
`tk_gantt_neo_exchange/tests/fixtures/office_fitout.xml` (MS Project) and `pipeline_station.xer` (Primavera).
1. **Gantt Master → Schedule → Import & Export → New** (or the Gantt's *Export* menu → *Import MS Project /
   Primavera…*): upload `office_fitout.xml`, time zone *Europe/Paris*, **Read the File**.
2. Tabs *Calendars* and *Resources*: map *Scissor Lift* as *Material*, map a person to one of your users.
3. **Preview**: 12 of 12 tasks on the file's dates, what will be created, and the notes (a yearly holiday, an
   inactive task, a material left out). Nothing is saved yet.
4. **Import**, then **Open in Gantt**. Try **Undo Import** on a second import.
5. Same with `pipeline_station.xer`: two projects in the file (pick one), WBS as summary tasks, the data date.
6. In any project's Gantt: *Export → MS Project (XML)* (opens in MS Project), *Milestones (iCal)*.
7. Project form, tab *Settings*: **Publish Milestones** gives an address to subscribe to in a calendar app.

### Known limits (planned, not bugs)
- Imports create a new project; re-importing a file to update an existing project (merge) is v1.1.
- `.mpp` (binary) is out of scope (plan §8): MS Project saves XML. XER export is out of scope too.
- Recurring calendar exceptions (yearly holidays), working weeks that change during the year and extra working
  days are noted, not imported. Elapsed task durations become working time.
- MS Project cost units (cents) and % lag units follow MPXJ's reading of the format; the round trip is checked,
  the cross-check against files saved by MS Project itself still needs real customer files.
- Excel import (plan §8 table) is not built: the Excel export has no calendars; MSPDI covers the round trip.
- An import of 2,000 tasks takes ~17 s per run (preview, then import): core creates and subscribes each task.

---

## Phase 10 — AI addon ✅

Plan §7 / §12: `tk_ai_core` first (provider, model registry, prompt template, token log, budget engine, chat
mixin, tool-call hook; reuse Enterprise `ai` provider config when present), then `tk_gantt_neo_ai` consuming it.
→ All built. Tests: Community 291/291 and Enterprise 297/297, each with and without demo data (both AI modules installed in all four databases).

| # | Task | State | Files |
|---|------|-------|-------|
| 10.1 | Provider adapters in plain Python: Claude through Anthropic's official SDK (system prompt cached, structured outputs, strict tools, effort, server-side refusal fallbacks on the current models), OpenAI Chat Completions and Gemini generateContent over HTTPS, OpenAI-compatible endpoints; one Reply shape (text, tool calls, tokens, cache reads, refusals) | ✅ | `tk_ai_core/models/providers/` |
| 10.2 | Providers (key stored, Odoo Enterprise AI settings, or server environment; keys for administrators only, never sent to the browser), model registry with list prices, *Test Connection* | ✅ | `models/tk_ai_provider.py` |
| 10.3 | Prompt templates as records (`{placeholders}`, model, effort, max output), shipped by apps with `noupdate` | ✅ | `models/tk_ai_prompt.py` |
| 10.4 | Budget engine: monthly caps per company and per user, the call refused before it is sent when its maximum cost could pass a cap, warning threshold; cost estimate (typical / at most) before every call | ✅ | `models/tk_ai_budget.py`, `models/tk_ai_client.py` |
| 10.5 | Client: model choice, budget check every round, tool-call loop, structured answers, refusals and cut-off answers handled; usage logged per round in its own transaction | ✅ | `models/tk_ai_client.py`, `models/tk_ai_usage.py` |
| 10.6 | Conversation mixin (messages read through their record) | ✅ | `models/tk_ai_thread.py` |
| 10.7 | Facts for the model, computed by Gantt Master: KPIs, float statistics, critical path, negative float, late and overdue tasks, milestones, over-allocated people, baseline variance, earned value; every task and person under a reference (`[T12]`, `[R4]`) | ✅ | `tk_gantt_neo_ai/models/tk_gantt_ai_analytics.py` |
| 10.8 | Float-aware risk: Monte Carlo on the engine (remaining work varies, spread from the schedule index or SPI), P50 / P80 / P95, chance of the target (latest task deadline, else project end, else baseline finish), criticality of each task | ✅ | `models/analytics/risk.py` |
| 10.9 | What-if tool `gantt_neo_simulate` (duration, more people, later start, link removed), nothing saved | ✅ | `models/tk_gantt_ai_analytics.py` |
| 10.10 | Delay narrative facts from the change log since the active baseline | ✅ | `models/tk_gantt_ai_analytics.py` |
| 10.11 | Reports: status, risk, delay narrative, question; sections grounded (invented references removed), figures from the facts, follow-up questions, exports PDF / Excel / Markdown; written from templates when no provider is ready | ✅ | `models/tk_gantt_ai_report.py`, `views/`, `report/` |
| 10.12 | Ask dialog with the estimate and the budget; *AI* in the Gantt's toolbar, *Ask the AI* and *AI Reports* on the project | ✅ | `wizard/`, `static/src/gantt/` |
| 10.13 | Demo: a status report and a risk analysis of the tower (from templates) | ✅ | `models/tk_gantt_ai_demo.py` |
| 10.14 | Tests: core 25 (adapters on faked transports, Claude down to the SDK's HTTP layer; client; budgets; keys), add-on 15 (facts, Monte Carlo, every what-if worked out by hand, grounding, tool call, follow-ups, rights, exports, delay facts, browser), translations | ✅ | `tk_ai_core/tests/`, `tk_gantt_neo_ai/tests/` |
| 10.15 | Store pages, banners, 3 screenshots, READMEs; translations (es, fr, ar, pt, de) | ✅ | `static/description/`, `README.md`, `i18n/` |

### Found and fixed while building
- A monetary field rounds to the currency (cents): a single call costs a fraction of a cent, so prices and costs
  are plain decimals in US dollars.
- `limit` is an SQL keyword: the budget's field is `monthly_limit`.
- Odoo transactions read a snapshot: a cost logged by another cursor during the same request is not visible to
  the budget check, so the client adds the cost of the request's earlier rounds itself.
- The risk first measured the chance against the project's end date (the demo tower: "100 %", 22 Feb 2027) while
  the tower already misses Practical Completion's deadline. The target is now the latest deadline of an open
  task, measured on that task (0 % for the tower), else the project's end date, else the baseline finish.
- The delay facts compared the baseline's wall-clock capture time with the log's transaction time: changes in
  the same transaction were left out. The baseline's `create_date` (same clock) is used.
- Simulated finishes landed on odd minutes (15:59): drawn durations are rounded to the quarter hour.
- Template sentences repeated the task's name after its link, split sentences around numbers ("Done (",
  "% planned)"), and one report-name expression (`object.name`) ended up translatable: all reworked.
- No Anthropic key or login on this Mac: no live call was made. The Anthropic adapter is tested down to the
  SDK's HTTP layer (a mock transport): the real SDK builds the request (fallback beta header, `output_config`,
  strict tools) and reads a realistic response.

### What the user can try now (Phase 10)
Server `http://127.0.0.1:8099`, database `19_gantt_neo_p5` (both modules and the demo reports are installed).
1. **Gantt Master → AI Reports**: the tower's *Status Report* and *Risk Analysis*, written from the figures (no key
   yet): the chance that Practical Completion meets its deadline, P50 / P80 finishes, what drives the finish,
   alerts with links to the tasks and people; *PDF*, *Excel*, *Markdown*.
2. **Settings → TechKhedut AI → Providers → Claude**: paste an Anthropic API key, **Test Connection** (a fraction
   of a cent). (`pip install anthropic` is done on this Mac.)
3. In the Gantt, **AI**: the dialog shows the model, the estimate and the month's budget; *Write the Report* (a
   few cents). Ask a *Question* such as "What if the structural works get two more people?": the answer quotes
   the scheduler's recomputed finish.
4. On a report, ask a follow-up question at the bottom.
5. **Settings → TechKhedut AI → Usage / Budgets**: every call with its tokens and cost; lower the budget to see
   the hard stop.

### Known limits (planned, not bugs)
- No live call was made during the build (no key on this Mac): the first real report is the end-to-end check.
- Prices in the model registry are list prices of 2026-09: keep them up to date.
- Reports are written once (no streaming); a large project's report takes the model's time (typically seconds).
- The what-if tool changes durations, people, starts and links; it does not add tasks or change calendars.
- Monte Carlo spread is a triangular rule (5 % faster to 25-100 % slower), not per-task three-point estimates.

## After launch — fixes and the user guide

- **2026-10-02, user guide.** *Gantt Master — Complete User Guide (Odoo 19)*, a shared Claude Doc (18 sections,
  every feature with what triggers it and an example on the demo database, two diagrams):
  https://claude.ai/code/artifact/92dbe7fc-28cc-47ad-8bac-abb3e96db2de . Fact-checked against the code; keep it
  in step when behaviour changes. Markdown copy: `docs/USER_GUIDE.md` (diagrams as Mermaid); export it again
  after editing the shared version.
- **2026-10-02, bug: the Float toggle drew nothing.** `scene_builder.js` compared the late finish with `task.ef`,
  which neither the payload nor the browser scheduler sets. It now compares with the bar's finish; Hoot test
  "float: a line from the finish to the late finish, only with Float on" added (19 and the kept 18 tree, both
  green). The store image `03_float_bars.png` had been captured with the bug: recaptured.
- Found while writing the guide, left as they are for the user to decide: the *Undo Steps* setting is not read
  (the Gantt keeps 100 steps; the guide says so); a saved view's Group By / Filter fields are not applied; the
  what-if tool compares with the project's end date, not a task deadline as the risk analysis does (the guide
  says so).

- **2026-10-16, details panel (user report "task card: lists not aligned").** Resources, Predecessors and
  Successors were three auto-sized tables, so their boxes sat at different places (each sized to its own names;
  `max-width` on a cell is ignored in an automatic table layout). Now one fixed layout for all three (colgroup:
  name, 72 px, 64 px, 24 px), names cut with "…". Same panel, Dark theme: the name box, the assign list and the
  link boxes printed dark text on the dark panel (Odoo's field styles are made for a light page): form fields
  in Gantt Master now take the theme's colours, and a light drop-down arrow on dark themes (`data-dark` on the
  root). Checked by screenshot in Sky, Dark, right to left and with long names; tours, Hoot, accessibility
  (contrast in every theme) and memory tests green. Not carried to the unused 18 tree.
- **2026-10-19, dropdowns in the Gantt (user report).** The Export menu stayed white with Odoo's colours on
  every theme: Odoo draws dropdown menus in a layer outside the Gantt, where the theme's CSS variables do not
  reach. The client action now keeps a `<style id="o_gantt_neo_menu_theme">` giving the current theme's
  variables to `.o_gantt_neo_export_menu` (removed when the Gantt closes), and the menu, its items, icons, hover
  and divider use them (add-on items included). Also: Bootstrap's `.text-muted` grey and Odoo's purple links
  follow the theme on dark themes, and the dark flag is now `data-dark="1"`/`"0"`: with `null` Owl wrote
  `data-dark="null"`, so the dark-only rules (light arrows) also hit light themes. Checked in Sky, Forest and
  Dark; Gantt, Exchange and AI browser tests green (four needed a second run: Chrome 155 is slow to start).
- **2026-10-19, user issues 3–6.**
  3. *"Under way" always 0 in the summary.* Only % complete or an actual start counted, and nothing sets them
     on its own; the Odoo ways (card moved past the project's first stage, hours logged) did not count. Now a
     task that is not done is under way with any of the four (a folded stage does not count; Odoo's own
     `state` cannot tell, every new task is "In Progress" there). The AI facts use the same figure. Test.
  4. *New sub-task missing from Predecessors / Successors on the task form.* A sub-task added in the same form
     exists only once the form is saved; the picker offered "Create …" instead (a duplicate task). Widget
     `tk_gantt_links`: "Add a line" saves the task first; the pickers have no Create. Checked in the browser.
  5. *New calendar missing from Scheduling Calendar / Task Calendar.* The field domain "the record's company or
     none" became "no company" on shared projects (no company, common in Odoo 19), hiding every calendar with
     a company. Now the user's allowed companies when the project has none (`CALENDAR_DOMAIN`).
  6. *Actual start / finish change the scheduled dates.* Intended (MS Project, P6: the scheduled dates become
     the actual ones, the agreed plan stays in the baseline) and explained to the user. The real defect: the
     duration stayed (6 days for a 1-day bar); with both actual dates the duration is now the working time
     between them, in the task's unit. Test.
- **2026-10-27, user issues (PDF, levelling, AI usage, viewers).**
  - *PDF report: the project details were cramped* under the page header and against the chart. Title and
    figures are now a padded, bordered panel (`.o_tk_gantt_details`) with room between figures and before
    the chart (A3 and A4 checked).
  - *Levelling wizard listed the same tasks again after Apply.* The preview compared with the plan without
    any levelling. It now compares with what is applied: only new or changed delays, delays that can go
    (reason "No longer needs to wait") and what waiting cannot solve; already applied ones are counted
    (`kept_count`, "Levelling is up to date"). "Start Now" / "Moves (days)" and the finish slip are measured
    from the current plan. Test (after Apply: 0 new, 1 kept, no line; delay that can go).
  - *Settings → TechKhedut AI → Usage: "Function.prototype.apply was called on undefined".* The default
    "This Month" filter used `context_today().replace(day=1)`; the browser's Python (py.js) dates have no
    `replace`. Now `context_today() + relativedelta(day=1)`. List, pivot and graph checked in the browser.
  - *Viewers could create tasks and sub-tasks* (the role includes Project / User, and access rules only
    add). `project.task._check_access('create')` refuses Gantt Master Viewers without Planner: no "New", no
    "Add a line" in Sub-tasks, no duplicate, a clear message otherwise. Plain Project users without a Gantt
    Neo role keep creating. Test; checked in the browser as gantt.viewer and gantt.planner.
  - *The full test run hung for hours in the PDF tests.* wkhtmltopdf loads the report stylesheets from
    `web.base.url`; on these databases it named a stopped server, the test server cannot answer while
    modules load, and the macOS wkhtmltopdf 0.12.6 then waits forever (no timeout in Odoo). The two tests
    that render real PDFs call `GanttNeoCase.render_pdf_offline()` (empty report URL: links stay relative
    and are refused at once). Both now pass in seconds.
- **2026-10-27, four modules.** At the user's request earned value (`tk_gantt_neo_evm`) and the
  timesheet bridge (`tk_gantt_neo_timesheet`) went into `tk_gantt_neo` (19.0.1.2.0), the AI core
  (`tk_ai_core`) into `tk_gantt_neo_ai` (19.0.1.1.0, needs only Gantt Master). Timesheets stay optional:
  `models/*_timesheet.py` check at run time for the employee hourly cost and task timesheets, and their
  tests skip without `hr_timesheet`. `tk_gantt_neo/upgrade.py` `merge_modules()` (pre-migrate of both)
  hands the old modules' XML ids over and leaves them uninstalled; checked on a copy (views, menus, crons
  and columns counted the same before and after) and run on p5, nodemo, ee_p5, ee_nodemo (copies kept as
  `*_premerge`). Translations merged into the two .pot/.po sets (12 new terms translated); READMEs,
  store pages, user guide (doc + `docs/USER_GUIDE.md`) and `tools/store_assets.py` updated; the
  exchange add-on no longer checks whether the cost fields exist. Full suite: fresh CE with Timesheets
  293, upgraded copy 293, CE without Timesheets 290 (3 skipped), all pass (browser tests re-run alone
  after Chrome start-up timeouts); Enterprise bridge + EVM + timesheet + AI client 37 pass. Backup of
  the folder before the merge: `dev-19/tk_gantt_premerge_2026-10-27.tar.gz`.
- The add-ons folder moved on 2026-10-14: Gantt Master is loaded from `dev-19/tk_gantt` (addons path
  `addons,dev-19/tk_gantt`); `ai_apps/` now holds other apps. A server started with the old path loads the
  database without Gantt Master and the Gantt screen stays empty.
- After changing JS, XML templates or SCSS, restart the server: it serves the old bundle until then.

## After launch — Backport 18.0 ✅ (kept, not used)

> **2026-10-02: the user decided backports are not required.** The 18.0 tree and its databases are kept as
> they are, unused (no server running); the 17.0 backport was stopped at its start and its leftovers deleted
> (copy, Python environment, reference database). Gantt Master ships for Odoo 19 only.

Plan §12 *After launch — backports*: 18.0 first, then 17.0. The 18.0 suite lives in
`/Users/apple/Workspace/odoo-18.0/ai_apps/tk_gantt/` (the same seven modules, versions `18.0.x`), next to
Odoo 18 Community (`addons`) and Enterprise (`e_18`). Like the 19 suite it is not in git: the app-store repo's
`18.0` branch is untouched until you decide to publish there.
→ All built. Tests: Community 291/291 and Enterprise 297/297, each with and without demo data — the same
tests as on 19, none skipped or weakened; performance budgets met.

| # | Change for Odoo 18 | State | Files (18 tree) |
|---|------|-------|-------|
| B18.1 | Versions `18.0.x`; the 19.0.1.1.0 migration dropped (no earlier 18 release to migrate) | ✅ | `*/__manifest__.py` |
| B18.2 | `models.Constraint` → `_sql_constraints` (12 models); `models.UniqueIndex` (partial unique indexes: one active baseline, one default theme, one saved view per user and project) → created in `init()` | ✅ | `tk_gantt_neo/tools.py`, models |
| B18.3 | Groups: no `res.groups.privilege` on 18 → an `ir.module.category` *Gantt Master* under Services; no group `sequence`; `users` / `groups_id` instead of 19's `user_ids` / `group_ids` | ✅ | `security/tk_gantt_neo_security.xml`, demo, tests |
| B18.4 | `resource.calendar.hours_per_week` (19's resource module) added by Gantt Master, computed the same way | ✅ | `models/resource_calendar.py` |
| B18.5 | No project / task templates on 18 (`is_template`): those filters removed (searches and the scheduler's SQL) | ✅ | 7 files |
| B18.6 | Copy: 18 has no `_resolve_copied_dependencies`; the link repair (ADR-002) runs from `copy()` | ✅ | `models/project_task.py` |
| B18.7 | 18's `DateTimeInput` has no `class` / `disabled` props → `GanttDateTimeInput` (18's input + both props); the inspector's template is unchanged | ✅ | `components/inspector/date_time_input.*` |
| B18.8 | Tests: `registry.enter_test_mode` instead of `registry_enter_test_mode`; Hoot prints "test suite succeeded" (lower case) on 18; the real-PDF test shares the test cursor; the screenshot test renders its PDF after the browser is done | ✅ | tests |
| B18.9 | TechKhedut AI Core: Odoo 18 has no Enterprise AI app → the *Odoo AI Settings* key source removed (selection, install hook, test replaced by a server-environment key test, README, store page and banner) | ✅ | `tk_ai_core/` |
| B18.10 | Translations: templates exported from 18; the JavaScript terms 18's extractor misses kept from 19 (the web client needs them); 13 new terms (demo names, *Hours per Week*, …) in the five languages | ✅ | `*/i18n/` |
| B18.11 | READMEs, store pages and banners say Odoo 18; all store images (18 + 3 recordings for the core, 3 per add-on, 5 banners) captured on Odoo 18 and checked by eye; `store_assets.py ai_core` draws AI Core's banner | ✅ | `README.md`, `static/description/`, `tools/store_assets.py` |

Unchanged: the engine, the payload, the renderer, every component but the date input, the reports, the
exchange formats, the AI layer's adapters. Every JavaScript import (module and name) was checked against
Odoo 18's sources: all exist (Owl 2, Hoot, `rpc`, `user`, …).

Performance on 18 (`tk_gantt_perf`, 10k tasks / 25k links): engine 433 ms (budget 500), payload 1.24 s
(budget 1.5), render frame p95 2.9 ms (budget 16), one edit saved and rescheduled 1.4 s (19: 1.0 s),
2,000-task MS Project import 24 s (19: ~17 s).

### Found and fixed while porting
- Odoo 18 has no `_resolve_copied_dependencies`: our override was never called, copied sub-tasks lost their
  links' type and lag. The link test caught it.
- A real PDF in a `TransactionCase` hangs on 18: wkhtmltopdf asks the server for the report assets, which were
  generated in the test's own transaction, and both wait forever. The test now puts the registry in test mode.
- Hoot's success line is "[HOOT] test suite succeeded" on 18 ("Test suite" on 19): the runner waited for its
  timeout.
- 18's term extractor reads `<option value="…">` as text and `t-attf-aria-label`, but misses `_t()` inside
  template literals and objects: the templates are 18's export plus 19's JavaScript terms. The four option
  values keep their own text as "translation" (18 does not translate `value` at runtime; nothing changes).
- Running the tests with `-u` of one module skips the install-time tests of the others (`tk_ai_core` ran 0):
  update every module of the suite.
- The Mac went to sleep during a test run and froze it for 12 minutes: long runs go under `caffeinate -i`.
- The screenshot test's PDF export deadlocked on 18 (the same cursor wait as above, inside a browser request),
  and its left-to-right half was *skipped* (Chrome did not start in 10 s), not passed: read "skipped" in the
  log. The browser now gets the HTML export, the test renders the PDF itself afterwards.
- The browser capture tests (`tk_gantt_screens`, `tk_gantt_store`, the render benchmark) ran at install time
  with a warning, on 19 too: now `post_install` in both trees (test tags only).
- `sips` turns the PDF page into a transparent, 72 dpi PNG (black once pasted): `qlmanage -t -s 2400`, then
  flattened on white.
- The demo is built relative to its install day: on the 18 database (installed a day later) Ground beams and
  the foundation inspection are already done, so the store images show them blue, not critical. Same dates,
  same scheduler.

### What the user can try now (18.0)
Server (start it to try: see *How to run*) `http://127.0.0.1:8098`, database `18_gantt_neo_p5` (Odoo 18 Community + demo, all modules), same
logins as on 19 (`admin` / `admin`, `gantt.manager`, `gantt.planner`, `gantt.viewer`, password = login).
1. **Project → Riverside Office Tower → Gantt Master**: the same chart, tools and panels as on 19.
2. Task details (click a bar): the Start / Finish / Deadline pickers (the one component rebuilt for 18).
3. Copy a task with sub-tasks: the copies keep their links, type and lag.
4. **Settings → TechKhedut AI → Providers**: *API Key From* offers *Key Stored Here* and *Server Environment*.
5. Enterprise: database `18_gantt_neo_ee_p5` (addons path `addons,e_18,ai_apps/tk_gantt`): Gantt Master and the
   Odoo Enterprise Gantt show the same bars.

### Known limits (planned, not bugs)
- 18.0 has no project templates, so neither has Gantt Master on 18.
- No AI-key reuse from Odoo on 18 (19 Enterprise only).
- 17.0: not done (backports dropped).

## After launch — Renamed to Gantt Master, per-app user manuals (2026-10-28)

- **Rename.** The user renamed the product: *Gantt Neo* is now **Gantt Master** in every user-visible text
  (manifests, menus, roles, labels, messages, translations, store pages, READMEs, docs, tests). Technical
  names did not change: modules `tk_gantt_neo*`, XML ids, fields, CSS classes and `--gantt-neo-*` variables,
  the `/odoo/gantt-neo` path, the `/gantt_neo/milestones/` feed route, JS class names. Backup of the tree
  before the rename: `dev-19/tk_gantt_prerename_2026-10-28.tar.gz`.
- Versions: core 19.0.1.2.1, AI Planner 19.0.1.1.1, MS Project & Primavera 19.0.1.0.1, Enterprise Bridge
  19.0.1.0.1. noupdate data keeps its old text on upgrade, so `upgrade.rename_product()` plus post-migrate
  scripts rename the three scheduled actions (core), the two shipped prompts (AI, a customer's own wording
  stays) and the Import / Export record rule (exchange). Checked on a copy of the EE demo: no "Gantt Neo" left
  in menus, views, groups, crons, rules, prompts or module names.
- Tests after the rename (copies `19_gantt_rename_ce` / `_ee`): every non-browser test passes (285/293 CE,
  290/299 EE). The 8 / 9 errors are browser tests whose Chrome never answers its first DevTools call
  (`Network.setCookie` time-out); the pre-rename code fails the same way on `19_gantt_prerename_check`, so it
  is the machine's test Chrome today, not the rename. Re-run them when Chrome starts normally again (check for
  a macOS prompt). The store images (banners, `exchange_03_gantt` caption) still read "Gantt Neo": regenerate
  them with the `tk_gantt_store` tests and `tools/store_assets.py` once the test browser works.
- **User manuals**, one per app, in `docs/manuals/` (Word + Markdown source + Screenshot_Checklist.xlsx + PDF
  proof), built by `docs/manuals/_build/build.sh`; screenshots retaken by `_build/capture_all.sh` against the
  database `19_gantt_neo_ee_manual` (fresh copy of `19_gantt_neo_ee_p5`, server on port 8099).
- Found while writing the manuals (not fixed): unticking *Reschedule Automatically* / *Honor Constraint Dates*
  deletes the parameter and the code reads it as on; AI report Excel/Markdown export fails for Viewers (needs
  write access for the attachment); imports write no Change Log rows; *Undo Steps* has no effect; saved-view
  Group By / Filter are ignored.
