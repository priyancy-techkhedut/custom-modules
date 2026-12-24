# tk_gantt_neo — Architecture & Build Plan

**Product:** Gantt Master | TechKhedut
**Technical name:** `tk_gantt_neo`
**Target:** Odoo 19.0 (primary) · 18.0 · 17.0 backports
**Edition:** Community + Enterprise
**License:** OPL-1
**Author:** TechKhedut Inc.
**Doc version:** 1.1 (review fixes applied 2026-09-30)
**Status:** Phases 1–10 built and tested on 19.0 (2026-10-01). Backports dropped by the user (2026-10-02): the 18.0 tree, already built and tested, is kept unused; 17.0 not done. See `PROGRESS.md`.

---

## 0.0 What changed in v1.1

A review against the real Odoo 19 source (`addons/` Community, `ent_19/` Enterprise)
found wrong assumptions and code that does not run on v19. Every fix below is
applied in the section it belongs to. Decisions are recorded as ADRs in
section 17.

| # | Area | v1.0 said | v1.1 decision |
|---|---|---|---|
| 1 | Dates | Bind start/end to `planned_date_begin` / `date_deadline` at runtime | Own stored `tk_start` / `tk_end` in core. Enterprise bridge makes them related to `planned_date_begin` / `date_deadline`. `date_deadline` is a **deadline** in Community, never overwritten (ADR-001) |
| 2 | Odoo Online | "Must install on Odoo Online" | Wrong: Odoo Online does not run custom Python apps. Target is Odoo.sh + on-premise |
| 3 | v19 API | `_sql_constraints`, `group_operator`, `_rec_name='display_name'` | `models.Constraint`, `aggregator`, `_compute_display_name` |
| 4 | Baselines | Monetary fields with no `currency_id` | `currency_id` added on both models |
| 5 | P1 duplicates | New effort, assignee and link stores | Effort = core `allocated_hours`; assignments synced with core `user_ids`; links synced two-way with core `depend_on_ids` (ADR-002, ADR-003) |
| 6 | Resources | Assignments on `res.users` | Assignments on `resource.resource` (people **and** equipment/crews), user optional (ADR-003) |
| 7 | Concurrency | `write_date > client_ts` | Integer `tk_schedule_version` per task. `write_date` is the transaction *start* time, so it misses real conflicts (ADR-004) |
| 8 | Chatter noise | `tracking=True` on schedule fields | No tracking on engine-written fields; engine writes use `tracking_disable`; history goes to `tk.gantt.change.log` |
| 9 | Progress | Not modelled | Actual start/finish on tasks, status date on projects (ADR-005) |
| 10 | Caches | `ormcache` on payload and calendars | Payload cache removed (it ignored the user → record-rule leak). Calendar cache invalidated by leave changes |
| 11 | Deferred engine | "Context flag at end of request" | `self.env.cr.precommit.add()` |
| 12 | Security | Viewer implies project user; link rule on successor only | Viewer is read-only *in Gantt Master* (documented); link rules check **both** tasks; `company_id` + multi-company rules on every model |
| 13 | Worker | Worker globbed into `web.assets_backend` | No worker in v1. Preview runs on the main thread; worker only if measured |
| 14 | Timeline | 20 weeks, Phase 10 = 1 week | 26 weeks, MVP narrowed, RTL + keyboard moved into Phases 3–4, backports after launch |
| 15 | Pricing | à la carte $426 | $455 (AI addon needs `tk_ai_core`) |

---

## 0. Executive summary

`tk_gantt_neo` is a planning engine for Odoo Project, not a Gantt widget. The
market's paid Gantt apps (echoBitz `eb_project_gantt` at $204.55 + $29.06 AI
base, Cybrosys/Probuse variants at $50–150) all ship the same thing: a pretty
timeline with drag-and-drop, themes, and a task-count "workload" panel. None of
them ship a **scheduler**.

Gantt Master's wedge is the three things planners actually pay for and nobody in
the Odoo store has:

1. **A real CPM engine** — FS/SS/FF/SF links with lag and lead, calendar-aware
   date arithmetic, total float and free float, constraint types (ASAP, ALAP,
   SNET, FNLT, MSO, MFO), and auto-scheduling.
2. **Hour-based capacity** against `resource.calendar` net of Time Off — not a
   count of task bars per day.
3. **Cost + schedule baselines with EVM** (PV / EV / AC, SPI / CPI, S-curve) and
   MS Project / Primavera round-trip.

Everything the competition has — drag/drop, minimap, themes, inspector, AI
narration, critical path highlighting — is table stakes we match, not the pitch.

**Second-order goal:** the render engine and the schedule engine are written as
reusable, model-agnostic libraries so they can be dropped into
`tk_construction_management`, `rental_management`, MRP, and Field Service
without a rewrite. Gantt Master is an asset, not a one-off app.

---

## 1. Competitive baseline

Verified from a frame-by-frame teardown of `eb_project_gantt` v19 (14,003 LOC,
2 store purchases, single 19.0.1.0.0 release, Calendly link instead of a runbot
demo).

| Capability | eb_project_gantt | tk_gantt_neo |
|---|---|---|
| Drag/resize/reschedule | Yes | Yes |
| Successor cascade on drag | Yes | Yes, calendar-aware |
| Dependency types | Own model with Type + Lag (days) | FS/SS/FF/SF, lag **and** lead, hours or days |
| Auto-scheduling | `Schedule Mode: Manual` only observed | Manual / Auto per task, project-wide reflow |
| Constraint types | None | ASAP, ALAP, SNET, FNLT, MSO, MFO |
| Critical path | Highlight only | Highlight + **Total Float / Free Float columns** |
| Working calendar | Opt-in toggle in More menu | Default on, `resource.calendar` + leaves + per-resource calendars |
| Workload | **Count of assignments/day** | **Hours vs capacity**, net of Time Off, over/under % |
| Resource levelling | No | Yes (heuristic, priority + float ordered) |
| Baselines | Schedule only, ghost bars | Schedule **and cost**, variance table, multi-baseline compare |
| EVM | No | PV/EV/AC, SPI/CPI/CV/SV, S-curve, cron snapshots |
| MS Project / Primavera | No | MSPDI XML in/out, XER import |
| Export | CSV (labelled "Excel"), PDF | True XLSX, vector PDF, PNG, MSPDI, iCal |
| AI | Good: KPI compute + LLM narration + grounded record links | Same pattern + token budget caps + scenario simulation |
| Date storage | Own `gantt_start`/`gantt_end` fields — Gantt is an island | Enterprise: same fields as the native Gantt. Community: own scheduled dates **plus** core deadline, effort, assignees and dependencies kept in sync |
| Themes | 7 presets | Data-driven themes (`tk.gantt.theme` records, user-creatable) |
| Undo/redo | Yes | Yes, command-bus with server reconcile |
| Scale demonstrated | 76 tasks | Budget: 10,000 tasks at 60fps pan |

The "Date storage" line is the strategic one. echoBitz stores schedule dates
in private fields, so Odoo's list, kanban, calendar, deadline logic,
Timesheets and Enterprise Gantt never see them.

Honest scope (verified on v19): Community `project.task` has **no** planned
start field — only `date_deadline`. So on Community our scheduled start/finish
are our own fields, like every other Gantt app. What we do differently: we
never hide or overwrite the core fields. Deadline, allocated hours, assignees
and "Blocked By" dependencies stay the source of truth and stay in sync. On
Enterprise we write the very same fields the native Gantt uses.

Enterprise also ships a native Gantt, Planning (hour-based capacity) and an
`ai` module. Our Enterprise pitch is the CPM engine, float, baselines and
MS Project exchange — not the timeline or the workload.

---

## 2. Design principles

These are non-negotiable. Every architectural choice below traces to one.

**P1 — One source of truth.**
Where Odoo already has a field for something, that field wins: deadline
(`date_deadline`), planned effort (`allocated_hours`), assignees (`user_ids`),
dependencies (`depend_on_ids`), and on Enterprise the planned dates
(`planned_date_begin` / `date_deadline`). Our models add what core lacks
(link type, lag, units, constraints, float) and stay in sync with core.

**P2 — Compute on the server, render on the client.**
The CPM engine is Python, unit-testable, and callable from cron, wizards, and
other modules. The browser gets a schedule payload and renders it. The client
has a *mirror* of the engine for optimistic preview only — the server is
authoritative and reconciles.

**P3 — Render target abstraction.**
The scene is described once as a display list. `CanvasTarget` paints it to
screen; `SvgTarget` emits vector for PDF/print. No duplicated drawing code, no
"the export looks different from the screen" bugs.

**P4 — Everything virtualized.**
Rows, columns, links, and heatmap cells are all windowed. Nothing renders that
isn't in the viewport plus one overscan band.

**P5 — Commands, not mutations.**
Every user edit is a `Command` object with `apply()` / `invert()`. That gives
undo/redo, batch RPC, optimistic UI, and a clean audit trail for free.

**P6 — Zero mandatory pip dependencies.**
Must install on Odoo.sh and on-premise without `pip install`. (Odoo Online
does not run custom Python apps at all, so it is not a target.) `lxml`,
`xlsxwriter`, `Pillow` and `reportlab` ship with Odoo. Anything else is
imported in a try/except and degrades gracefully.

**P7 — Layered modules, laddered price.**
Core engine sells standalone. AI, EVM, and Exchange are separate purchasable
addons. Vertical bridges are free glue that pull people into our verticals.

**P8 — Nothing hardcoded.**
Themes, columns, KPI thresholds, calendar defaults, AI prompts — all records or
`ir.config_parameter`. Per TechKhedut standard rule 6.

---

## 3. Module suite

> **2026-10-27, four modules.** Earned value (`tk_gantt_neo_evm`) and the timesheet bridge
> (`tk_gantt_neo_timesheet`) were merged into `tk_gantt_neo`; the AI core (`tk_ai_core`) into
> `tk_gantt_neo_ai`, which now needs only Gantt Master. The suite is `tk_gantt_neo`,
> `tk_gantt_neo_enterprise` (auto-install bridge), `tk_gantt_neo_exchange` and `tk_gantt_neo_ai`.
> The timesheet part has no dependency on `hr_timesheet`: it checks at run time that the employee
> hourly cost and the task timesheets exist. Upgrade scripts (`tk_gantt_neo` 19.0.1.2.0,
> `tk_gantt_neo_ai` 19.0.1.1.0) hand the old modules' records over (same XML ids) and leave the old
> modules uninstalled. The plan below is the original one.

```
tk_gantt_neo                 Core engine + UI + scheduler          $189
├── tk_gantt_neo_evm         Cost baselines, EVM, S-curve          $89
├── tk_gantt_neo_exchange    MSPDI XML in/out, XER in, iCal         $69
├── tk_gantt_neo_ai          AI planner (needs tk_ai_core)         $79
├── tk_ai_core               Shared LLM provider layer             $29  (new shared asset)
└── bridges (free, auto_install)
    ├── tk_gantt_neo_enterprise     → project_enterprise (dates = native Gantt fields)
    ├── tk_gantt_neo_construction   → tk_construction_management
    ├── tk_gantt_neo_rental         → rental_management
    ├── tk_gantt_neo_mrp            → mrp
    ├── tk_gantt_neo_fsm            → industry_fsm / field service
    └── tk_gantt_neo_timesheet      → hr_timesheet (actual cost feed for EVM)
```

**Suite bundle** `tk_gantt_neo_suite` at $349 (vs $455 à la carte — the AI
addon cannot be bought without `tk_ai_core`).

**Odoo 19 Enterprise already has an `ai` module** (`ent_19/ai`: agents,
topics, composer). `tk_ai_core` must detect it and reuse its provider setup on
Enterprise instead of asking for a second API key. Decide in Phase 9.

`tk_ai_core` is a deliberate copy of echoBitz's `eb_ai_base` play and should be
built first as a **company-wide asset** — every future TechKhedut AI app
(helpdesk copilot, OCR capture, CRM scoring) depends on it. One provider config,
one token log, one budget engine, reused across 95+ apps.

### 3.1 Core manifest

```python
{
    'name': 'Gantt Master | TechKhedut',
    'version': '19.0.1.0.0',
    'category': 'Services/Project',
    'summary': 'CPM scheduling engine, calendar-aware Gantt, '
               'hour-based workload, float analysis and baselines '
               'for Odoo Project.',
    'description': """
Gantt Master
=========
A critical-path scheduling engine for Odoo Project.
    """,
    'author': 'TechKhedut Inc.',
    'website': 'https://www.techkhedut.com',
    'license': 'OPL-1',
    'depends': ['project', 'resource', 'web', 'mail'],
    'data': [
        'security/tk_gantt_neo_security.xml',
        'security/ir.model.access.csv',
        'data/tk_gantt_theme_data.xml',
        'data/tk_gantt_column_data.xml',
        'data/ir_config_parameter_data.xml',
        'data/cron_data.xml',
        'wizard/tk_gantt_baseline_wizard_views.xml',
        'wizard/tk_gantt_level_wizard_views.xml',
        'wizard/tk_gantt_reschedule_wizard_views.xml',
        'views/tk_gantt_link_views.xml',
        'views/tk_gantt_baseline_views.xml',
        'views/tk_gantt_theme_views.xml',
        'views/tk_gantt_view_config_views.xml',
        'views/project_project_views.xml',
        'views/project_task_views.xml',
        'views/res_config_settings_views.xml',
        'views/tk_gantt_client_action.xml',
        'views/menu_views.xml',
        'report/tk_gantt_schedule_templates.xml',
        'report/tk_gantt_schedule_reports.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_gantt_neo/static/src/**/*.scss',
            'tk_gantt_neo/static/src/**/*.js',
            'tk_gantt_neo/static/src/**/*.xml',
        ],
        'web.assets_unit_tests': [
            'tk_gantt_neo/static/tests/**/*.test.js',
        ],
    },
    'demo': ['demo/tk_gantt_demo.xml'],
    'installable': True,
    'application': True,
    'auto_install': False,
    'images': ['static/description/icon.png'],
}
```

No Web Worker bundle in v1 (see 6.1). Every file under `static/src/` is an
Odoo ES module; a worker cannot load those, and nothing in Odoo's own `web`
or `web_gantt` uses a worker, so there is no pattern to follow.

The manifest `data` list grows phase by phase. Only files that exist are
listed — audit `ls` against `data` before every delivery (pitfall 7).

---

## 4. Data architecture

### 4.1 Entity map

```
project.project ──1:N── project.task ──1:N── tk.gantt.assignment ──N:1── resource.resource ──N:1── res.users (optional)
      │                     │  │  │                                          (people, equipment, crews)
      │                     │  │  └── depend_on_ids (core M2M) ◄══ two-way sync ══► tk.gantt.link
      │                     │  └──1:N── tk.gantt.link (as predecessor / successor)
      │                     └──N:1── resource.calendar (task, else project, else company)
      │
      ├──1:N── tk.gantt.baseline ──1:N── tk.gantt.baseline.line ──N:1── project.task
      ├──1:N── tk.gantt.evm.snapshot          (tk_gantt_neo_evm)
      └──1:N── tk.gantt.change.log

res.users ──1:N── tk.gantt.view.config ──N:1── tk.gantt.theme ──1:N── tk.gantt.theme.token
tk.gantt.column   (grid column registry, data records)
```

Core fields reused instead of duplicated (P1):

| Need | Core field used | Notes |
|---|---|---|
| Deadline | `project.task.date_deadline` | Never written by the engine on Community |
| Planned effort | `project.task.allocated_hours` | No `tk_effort_hours` field |
| Assignees | `project.task.user_ids` | Kept in sync with `tk.gantt.assignment` |
| Dependencies exist | `project.task.depend_on_ids` | Kept in sync with `tk.gantt.link` |
| Project start | `project.project.date_start` | No new field |
| Actual finish hint | `project.task.date_end` | Core sets it when a task is closed |

`tk_is_milestone` (a zero-duration schedule event, as in MS Project) is **not**
the same thing as core `project.milestone` (a goal with a deadline that tasks
point to). Both stay; the task form labels ours "Schedule Milestone".

### 4.2 Dates — decision (ADR-001)

Verified on v19:

| Field on `project.task` | Community | Enterprise |
|---|---|---|
| `date_deadline` (Datetime, tracked) | yes | yes — native Gantt uses it as the **bar end** |
| `planned_date_begin` | **no** | yes — native Gantt bar start |
| `planned_date_end`, `date_start` | no | no |

Decision:

- **Core module:** own stored fields `tk_start` / `tk_end` (Scheduled Start /
  Finish). `date_deadline` stays the customer's committed deadline. The
  engine reads it (late flag, negative float) and never writes it.
- **`tk_gantt_neo_enterprise` bridge** (`auto_install` with
  `project_enterprise`): redefines `tk_start` / `tk_end` as stored related
  fields (`readonly=False`) on `planned_date_begin` / `date_deadline`. Our
  Gantt and Odoo's native Gantt then show the same bars. Because Enterprise
  already uses `date_deadline` as the planned end, the bridge adds
  `tk_deadline` (Committed Deadline) and copies the old deadlines into it at
  install.
- **Field names are asked, never hardcoded**, through one method that the
  bridge overrides:

```python
# models/project_task.py (core)
@api.model
def _tk_gantt_date_fields(self):
    """Which fields hold the schedule. Bridges override this."""
    return {'start': 'tk_start', 'end': 'tk_end', 'deadline': 'date_deadline'}

# tk_gantt_neo_enterprise/models/project_task.py
tk_start = fields.Datetime(related='planned_date_begin', readonly=False, store=True)
tk_end = fields.Datetime(related='date_deadline', readonly=False, store=True)
tk_deadline = fields.Datetime(string='Committed Deadline', copy=False)

@api.model
def _tk_gantt_date_fields(self):
    return dict(super()._tk_gantt_date_fields(), deadline='tk_deadline')
```

The v1.0 runtime resolver (`tk.gantt.binding` + config parameters) is
dropped: a field's `related` is fixed when the class is built, so it cannot
come from a cached lookup, and switching columns on a live database needs a
data migration anyway. The bridge's `pre_init_hook` / `post_init_hook` do
that migration.

### 4.3 `project.task` extension

```python
class ProjectTask(models.Model):
    _inherit = 'project.task'

    # --- Schedule (see 4.2). Written by the engine: no chatter tracking ---
    tk_start = fields.Datetime(string='Scheduled Start', index=True, copy=False)
    tk_end = fields.Datetime(string='Scheduled Finish', index=True, copy=False)
    tk_duration = fields.Float(string='Duration', help='Working time, in the unit below.')
    tk_duration_uom = fields.Selection(
        [('hour', 'Hours'), ('day', 'Days'), ('week', 'Weeks')],
        default='day', required=True)
    tk_duration_hours = fields.Float(
        compute='_compute_tk_duration_hours', store=True,
        help='Duration in working hours on the effective calendar. The engine uses this.')
    # Planned effort = core allocated_hours (no new field)

    # --- Scheduling behaviour (user choices: tracked) ---
    tk_schedule_mode = fields.Selection(
        [('auto', 'Auto Scheduled'), ('manual', 'Manually Scheduled')],
        default='auto', required=True, tracking=True)
    tk_constraint_type = fields.Selection(
        [('asap', 'As Soon As Possible'), ('alap', 'As Late As Possible'),
         ('snet', 'Start No Earlier Than'), ('snlt', 'Start No Later Than'),
         ('fnet', 'Finish No Earlier Than'), ('fnlt', 'Finish No Later Than'),
         ('mso', 'Must Start On'), ('mfo', 'Must Finish On')],
        default='asap', required=True, tracking=True)
    tk_constraint_date = fields.Datetime()
    tk_effort_driven = fields.Boolean(default=False)
    tk_locked = fields.Boolean(help='Excluded from auto-reschedule and levelling.')

    # --- Links ---
    tk_predecessor_link_ids = fields.One2many('tk.gantt.link', 'successor_task_id')
    tk_successor_link_ids = fields.One2many('tk.gantt.link', 'predecessor_task_id')

    # --- Calendar: task, else project, else company ---
    tk_calendar_id = fields.Many2one('resource.calendar')
    tk_calendar_effective_id = fields.Many2one(
        'resource.calendar', compute='_compute_tk_calendar_effective_id', store=True)

    # --- Network analysis (engine output, stored, not tracked) ---
    tk_early_start / tk_early_finish / tk_late_start / tk_late_finish = fields.Datetime(readonly=True)
    tk_total_float_hours = fields.Float(readonly=True, index=True)   # working hours, signed
    tk_free_float_hours = fields.Float(readonly=True)
    tk_total_float_days = fields.Float(compute=...)   # display: hours / hours_per_day
    tk_is_critical = fields.Boolean(readonly=True, index=True)

    # --- Structure ---
    tk_wbs_code = fields.Char(compute=...)       # outline number "1.2.3", NOT stored
    tk_level = fields.Integer(compute=...)       # outline level, NOT stored
    tk_is_summary = fields.Boolean(compute=..., store=True)   # has sub-tasks
    tk_is_milestone = fields.Boolean(string='Schedule Milestone')

    # --- Progress and actuals (ADR-005) ---
    tk_progress = fields.Float(string='% Complete', aggregator='avg')
    tk_progress_mode = fields.Selection([('manual', ...), ('subtask', ...)])  # timesheet bridge adds 'timesheet'
    tk_actual_start = fields.Datetime(copy=False)
    tk_actual_finish = fields.Datetime(copy=False)

    # --- Resources ---
    tk_assignment_ids = fields.One2many('tk.gantt.assignment', 'task_id')

    # --- Housekeeping ---
    tk_color_override = fields.Char(string='Bar Colour')
    tk_schedule_version = fields.Integer(readonly=True, copy=False)   # ADR-004
```

Changes from v1.0 and why:

- **WBS is not stored.** A stored, recursive outline number recomputes every
  sibling on each kanban reorder, and sorts wrongly as text ("1.10" < "1.2").
  The payload builds it in one O(n) pass; the form computes it on demand.
- **Float in signed working hours.** A "day" means different hours on
  different calendars. Days are a display conversion only.
- **No `tracking=True` on engine-written fields.** One reschedule would post
  a chatter message per task. The engine writes with
  `tracking_disable=True`. History goes to `tk.gantt.change.log`.
- **`tk_schedule_version`** is bumped by SQL on every change of start, end
  or duration. It replaces `write_date` for conflict checks (ADR-004).

**Index discipline.** `tk_start`, `tk_end`, `tk_total_float_hours` and
`tk_is_critical` are indexed. Do not add `index=True` anywhere else without a
measured query.

### 4.4 `tk.gantt.link` (ADR-002)

```python
class TkGanttLink(models.Model):
    _name = 'tk.gantt.link'
    _description = 'Gantt Dependency Link'
    _order = 'successor_task_id, predecessor_task_id'

    predecessor_task_id = fields.Many2one('project.task', required=True, ondelete='cascade', index=True)
    successor_task_id = fields.Many2one('project.task', required=True, ondelete='cascade', index=True)
    link_type = fields.Selection([('fs', ...), ('ss', ...), ('ff', ...), ('sf', ...)], default='fs', required=True)
    lag_value = fields.Float(help='Positive delays the successor, negative overlaps (lead).')
    lag_uom = fields.Selection([('hour', 'Hours'), ('day', 'Days'), ('week', 'Weeks'),
                                ('percent', '% of Predecessor Duration')], default='day', required=True)
    lag_calendar_mode = fields.Selection([('working', ...), ('elapsed', ...)], default='working', required=True)
    project_id = fields.Many2one(related='successor_task_id.project_id', store=True, index=True)
    predecessor_project_id = fields.Many2one(related='predecessor_task_id.project_id', store=True)
    company_id = fields.Many2one(related='successor_task_id.company_id', store=True, index=True)
    is_cross_project = fields.Boolean(compute=..., store=True)
    is_driving = fields.Boolean(readonly=True)

    _unique_pair = models.Constraint(
        'UNIQUE(predecessor_task_id, successor_task_id)',
        'These two tasks are already linked.')
    _no_self_link = models.Constraint(
        'CHECK(predecessor_task_id != successor_task_id)',
        'A task cannot depend on itself.')

    def _compute_display_name(self): ...   # "Excavation → Footings (FS +2d)"
```

- **One link per task pair**, like MS Project and like core `depend_on_ids`.
  XER files can hold several links per pair; the importer keeps the one with
  the largest lag and logs the rest.
- **Two-way sync with `depend_on_ids`.** Creating or deleting a link adds or
  removes the pair in core. Editing "Blocked By" (or "Blocking") in the core
  task form creates FS/0 links or deletes links. All link types sync — any
  type means "blocked by". The sync uses a `tk_gantt_syncing` context guard.
  At install, a `post_init_hook` creates a link for every existing core pair.
- **Rights.** The core side of the sync runs as the current user, so you can
  only link a task you are allowed to edit. The mirror of a core edit into
  `tk.gantt.link` runs as `sudo()`, because a plain Project user who edits
  "Blocked By" must not be stopped by Gantt Master rights.
- **Cycles.** `@api.constrains` walks successor links with an explicit stack
  (never recursion) from the new successor, and shows the cycle path in the
  error. Core's own `_has_cycle('depend_on_ids')` check runs as well.
- **Cross-project links** are allowed (core allows them). Links across
  companies are refused.
- The v1.0 `active` field is dropped: an archived link that still blocks in
  core is two truths.

### 4.5 `tk.gantt.assignment` — the workload differentiator (ADR-003)

The competitor counts task bars per day. We model allocation — for people
**and** for equipment and crews.

```python
class TkGanttAssignment(models.Model):
    _name = 'tk.gantt.assignment'
    _description = 'Gantt Resource Assignment'
    _order = 'task_id, resource_id'

    task_id = fields.Many2one('project.task', required=True, ondelete='cascade', index=True)
    resource_id = fields.Many2one('resource.resource', required=True, ondelete='restrict', index=True)
    resource_type = fields.Selection(related='resource_id.resource_type', store=True)
    user_id = fields.Many2one(related='resource_id.user_id', store=True, index=True)
    units = fields.Float(string='Units (%)', default=100.0)
    planned_hours = fields.Float(compute=..., store=True,
        help='Units % x working hours of the task window on the task calendar.')
    cost_rate = fields.Monetary(currency_field='currency_id')
    currency_id = fields.Many2one(related='company_id.currency_id')
    company_id = fields.Many2one(related='task_id.company_id', store=True, index=True)
    project_id = fields.Many2one(related='task_id.project_id', store=True, index=True)

    _unique_task_resource = models.Constraint('UNIQUE(task_id, resource_id)', ...)
    _units_positive = models.Constraint('CHECK(units > 0)', ...)
```

- **Sync with core `user_ids`.** Adding a user to a task creates a 100 %
  assignment on that user's resource (created if the user has none, as `hr`
  does). Removing the user removes it. Adding or removing an assignment for a
  *person* updates `user_ids`. Equipment never touches `user_ids`. Only tasks
  in a project are synced (private to-dos are left alone).
- **Hourly cost** falls back to `hr.employee.hourly_cost` in the timesheet
  bridge. Core does not depend on `hr`.

Capacity for a resource over a window:

```
capacity(r, d)  = working hours of r.calendar on day d, minus r's leaves
                  and global leaves (resource.calendar.leaves)
demand(r, d)    = SUM over assignments overlapping d of
                  (units/100) * working_hours(task_calendar, d)
load(r, d)      = demand / capacity          -> 0.0 .. n
```

**As built (Phase 5).** Days are local days (the project calendar's time zone
on the server, the browser's on screen). The payload sends the assignments,
each resource's calendar, and its time off as *gaps*: the calendar's working
time minus what Odoo's `_work_intervals_batch` gives for the resource (a
resource in another time zone than its calendar gets its own intervals
instead). Demand also counts the resource's work in other projects (dates and
units only, sudo, no names). The browser computes the same numbers
(`core/workload.js`) so the heatmap follows every drag; the server has
`_tk_workload` for reports and tests. Both match a hand-made spreadsheet to
the hour (5 people, 40 tasks, a day and a half-day off) and each other.
A resource without a calendar has no limit (no colour scale).

**Effort-driven** tasks (`tk_effort_driven`) keep their work: work = duration ×
total units; adding a person or units shortens the task, removing lengthens
it. The first assignment sets the work; removing the last leaves the
duration. 6 decimals, so add-then-remove gives the first duration back.

### 4.6 Baselines

```python
class TkGanttBaseline(models.Model):
    _name = 'tk.gantt.baseline'
    _order = 'capture_date desc, id desc'

    name = fields.Char(required=True)
    project_id = fields.Many2one('project.project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='company_id.currency_id')          # v1.0 forgot this
    capture_date = fields.Datetime(default=fields.Datetime.now, readonly=True)
    captured_by_id = fields.Many2one('res.users', default=lambda s: s.env.user, readonly=True)
    baseline_type = fields.Selection([('schedule', ...), ('full', ...)], default='schedule', required=True)
    is_current = fields.Boolean(string='Active Baseline')
    line_ids = fields.One2many('tk.gantt.baseline.line', 'baseline_id')
    bl_start / bl_finish / bl_cost = rollups (stored computes)

    _one_current_per_project = models.UniqueIndex(
        '(project_id) WHERE is_current IS TRUE', 'A project has only one active baseline.')


class TkGanttBaselineLine(models.Model):
    _name = 'tk.gantt.baseline.line'
    baseline_id, task_id, company_id, currency_id (related)
    bl_start, bl_end, bl_duration_hours, bl_effort_hours, bl_cost, bl_progress
    var_start_days, var_finish_days, var_cost   # computed against the live task, not stored
    _unique_task = models.Constraint('UNIQUE(baseline_id, task_id)', ...)
```

Up to N baselines per project (`tk_gantt_neo.max_baselines`, default 11 to match
MS Project's Baseline + Baseline1..10). Ghost bars render the *current* baseline;
the variance table can compare any two. Variance is in **working days** on the
task's calendar (positive = later than the baseline).

### 4.7 Supporting models

| Model | Purpose |
|---|---|
| `tk.gantt.theme` + `tk.gantt.theme.token` | Data-driven palettes. Tokens are CSS custom properties, so themes ship as XML data records and customers can add their own. Token names must match `[a-z0-9-]+` and values may not contain `;{}<>\` or `url(` — user-made themes are injected into CSS, so this blocks CSS injection. |
| `tk.gantt.view.config` | Per-user, per-project saved view: zoom, scale, grouping, visible columns, filters, theme, panel visibility. Restores on reopen. |
| `tk.gantt.column` | Registry of grid columns (field, label, width, formatter, group). Lets a bridge module add "Cost Code" without touching core JS. |
| `tk.gantt.change.log` | Append-only audit: who moved what, from when to when, which command, which batch, from which source (Gantt, form, engine, import). Keeps a task-name snapshot so the entry survives task deletion. Written only through `sudo()`. Retention: `tk_gantt_neo.change_log_retention_days` (0 = keep forever). Required for construction claims and delay analysis. |
| `tk.gantt.evm.snapshot` | (evm addon) Weekly PV/EV/AC per project for the S-curve. |
| `tk.gantt.exchange.job` | (exchange addon) Import/export run with mapping, log and rollback. |
| `tk.gantt.ai.report` | (ai addon) Persisted analysis with sections, KPI snapshot, token cost, and grounded record links. |

---

## 5. The scheduling engine

This is the heart of the product. It lives at
`models/engine/` as plain Python with **no ORM calls inside the hot loop** — it
takes dataclasses in and returns dataclasses out, so it is unit-testable in
milliseconds and reusable from anywhere.

```
models/engine/
├── __init__.py
├── types.py          # TaskNode, LinkEdge, ScheduleResult dataclasses
├── calendar.py       # CalendarIndex — working-time arithmetic
├── network.py        # graph build, topological order, cycle detection
├── cpm.py            # forward pass, backward pass, float
├── constraints.py    # ASAP/ALAP/SNET/FNLT/MSO/MFO application
├── leveller.py       # resource levelling heuristic
└── service.py        # ORM <-> engine adapter (the only file that knows Odoo)
```

### 5.1 CalendarIndex — working-time arithmetic

Every date operation in the engine goes through this. It is built once per
scheduling run and cached.

```python
@dataclass
class CalendarIndex:
    """Precomputed working intervals for one resource.calendar.

    Built from resource.calendar._work_intervals_batch() over the
    scheduling horizon, then flattened into a sorted list of
    (start_ts, end_ts) UTC epoch pairs plus a prefix-sum array of
    cumulative working seconds.

    That gives O(log n) for every operation below via bisect:
      add_working(dt, seconds)     -> dt
      working_between(dt1, dt2)    -> seconds
      snap_forward(dt)             -> next working instant
      snap_backward(dt)            -> previous working instant
      is_working(dt)               -> bool
    """
    intervals: list[tuple[int, int]]
    cumsum: list[int]
    tz: str
```

Built from `resource.calendar._work_intervals_batch()` so it inherits Odoo's
own handling of attendance lines, global leaves, and per-resource leaves —
including approved `hr.leave` records, which surface as
`resource.calendar.leaves`. This is exactly what the competitor's task-counting
heatmap cannot do.

Horizon is `min(task starts) - 30d` to `max(task ends) + 365d` (config
parameters `tk_gantt_neo.horizon_days_before` / `_after`), expanded lazily
if the schedule runs past it.

**Cache invalidation.** v1.0 keyed the cache on the calendar's `write_date`.
That misses the common case: approving Time Off creates a
`resource.calendar.leaves` row and never touches the calendar. The cache key
is `(calendar_id, resource_id, horizon)` and the registry cache is cleared on
every create/write/unlink of `resource.calendar`,
`resource.calendar.attendance` and `resource.calendar.leaves`.

Serialized to the client as a compact interval array so drag snapping and
duration preview are calendar-correct **without an RPC per mouse move**.

### 5.2 CPM forward and backward pass

```
build_network(tasks, links):
    nodes  = {task_id: TaskNode}
    edges  = adjacency built from links, driving flag cleared
    order  = kahn_topological_sort(nodes, edges)
    if order is None: raise CycleError(cycle_path)

forward_pass(order):
    for node in order:                        # predecessors first
        candidates = [project_start_snapped]
        for edge in node.incoming:
            p = nodes[edge.predecessor]
            lag = resolve_lag(edge, p, node.calendar)
            if edge.type == 'fs':  t = cal.add(p.early_finish, lag)
            if edge.type == 'ss':  t = cal.add(p.early_start,  lag)
            if edge.type == 'ff':  t = cal.sub_dur(
                                         cal.add(p.early_finish, lag),
                                         node.duration)
            if edge.type == 'sf':  t = cal.sub_dur(
                                         cal.add(p.early_start, lag),
                                         node.duration)
            candidates.append(t)
        es = max(candidates)
        es = apply_constraint(node, es)        # SNET/MSO/... clamp
        node.early_start  = cal.snap_forward(es)
        node.early_finish = cal.add_working(node.early_start,
                                            node.duration)

backward_pass(reversed(order)):
    project_finish = max(n.early_finish)
    for node in reversed(order):               # successors first
        if not node.outgoing:
            node.late_finish = project_finish
        else:
            node.late_finish = min(
                constraint_bound(node),
                *[bound_from_successor(edge) for edge in node.outgoing]
            )
        node.late_start = cal.sub_working(node.late_finish, node.duration)

floats():
    total_float = working_between(early_start, late_start)
    free_float  = min over successors of
                  working_between(early_finish, succ.early_start) - lag
    is_critical = total_float <= float_threshold   # config, default 0
```

**Notes that matter in practice:**

- **Progress and actuals (ADR-005).** Before the forward pass, tasks are
  split by the project's **status date** (`project.project.tk_status_date`):
  - finished tasks (`tk_actual_finish` set) are fixed at their actual dates;
  - started tasks (`tk_actual_start` set) keep their actual start, and their
    remaining duration `(1 - % complete) x duration` is scheduled from
    `max(status date, predecessors)`;
  - not-started tasks cannot start before the status date.
  Without this, the forward pass moves work that was done last month. EVM
  needs the same status date.
- **All eight constraint types** are handled: SNET/FNET/MSO/MFO clamp the
  forward pass; SNLT/FNLT/MSO/MFO bound the backward pass. When a hard
  constraint breaks a link, the task honours the constraint and gets
  **negative float** (MS Project "tasks will always honor their constraint
  dates" = on). Negative float is flagged, never hidden.
- **Free float per link type**, not only FS:
  FS `ES(s) - (EF(p) + lag)`, SS `ES(s) - (ES(p) + lag)`,
  FF `EF(s) - (EF(p) + lag)`, SF `EF(s) - (ES(p) + lag)`;
  free float = the minimum over successors, and never more than total float.
- **Float is signed working hours** on the task's calendar. Days are a display
  conversion (`hours / calendar.hours_per_day`).
- **Lag calendar:** working lags use the *successor's* calendar by default
  (`tk_gantt_neo.lag_calendar` = `successor` | `predecessor` | `project` |
  `24h`, like Primavera's setting). `elapsed` lags ignore calendars. Percent
  lags use the predecessor's duration.
- **Links on summary tasks** (common in MS Project files) are expanded: a link
  *to* a summary applies to its first-level children with no other driver; a
  link *from* a summary uses the summary's derived finish. Summary tasks still
  never get their own duration.
- **Cross-project predecessors** outside the scheduled scope are read as fixed
  external dates, never rescheduled by this run.
- **Deadline** (`_tk_gantt_date_fields()['deadline']`) caps late finish only
  when the project option "deadlines drive float" is on (default on).

- Every `max()` / `min()` compares UTC epoch integers, never `datetime` objects.
  Timezone conversion happens once at the boundary.
- `is_driving` is set on the edge that produced the winning candidate. That is
  what lets the UI highlight *why* a task can't move earlier — a feature no
  competitor has and planners immediately notice.
- Summary (parent) tasks are **derived**, not scheduled: start = min(children
  start), finish = max(children finish). They never participate in CPM as nodes.
- Milestones are zero-duration nodes; snapping rules differ (a milestone lands
  on the instant, not the next working second).
- ALAP tasks are scheduled in the backward pass and pinned to late dates.
- Float threshold configurable (`tk_gantt_neo.critical_float_days`, default 0)
  — some contractors call anything under 5 days critical.

**Complexity:** O(V + E) per pass. 10,000 tasks with 25,000 links runs in
roughly 250–400 ms in CPython including calendar lookups. Acceptable for a
button; too slow for every keystroke — hence the client-side preview mirror.

### 5.3 Resource levelling

Heuristic, not an optimiser. Optimal levelling is NP-hard and nobody needs it.

```
level(tasks, window, resources):
    order = tasks sorted by (priority desc, total_float asc,
                             early_start asc, duration desc)
    for task in order:
        if task.locked or task.schedule_mode == 'manual': continue
        for each candidate start from task.early_start forward:
            if all assignments fit under capacity for the whole window:
                place task, commit demand, break
            else:
                candidate = next day with free capacity
        if placed_start > task.late_start:
            record delay, flag task as levelling-delayed
    return LevellingResult(moves, delays, new_project_finish)
```

Always runs in a **preview wizard** first, showing "12 tasks moved, project
finish slips 6 days, 3 tasks lose all float" with a diff table and Apply /
Discard. Never silently rewrites someone's plan.

**As built (Phase 5)** — `engine/leveller.py`, pure Python:
- Serial placement: a task is placed only after all its predecessors; among
  the ready tasks: higher priority (the task's star), less total float,
  earlier start, longer, lower id.
- A task waits until the next working moment after the first day where one
  of its resources lacks room (its working time, time off included, minus
  what is already placed, other projects included). Days are compared, not
  hours (MS Project's default "day by day").
- Not helped by waiting, so reported instead: a task that alone overloads a
  resource (200 %, or work on a day the person never works — a site calendar
  with Saturdays for an office worker), a task a constraint holds, and with
  *Only Within Float* a wait past the late start.
- The result is a **levelling delay** per task (`tk_level_start`, ADR-010):
  the scheduler treats it like a start bound after the links and before the
  constraints, so the next reschedule keeps the levelling. Typing or dragging
  a start drops it; *Clear Levelling* removes all.
- 18–60 ms on the demo projects (calendars cached).

### 5.4 When the engine runs

| Trigger | Scope | Mode |
|---|---|---|
| Drag / resize in UI | Affected subgraph only | Optimistic client, server confirms |
| Link created / deleted | Successor closure | Server, immediate |
| "Reschedule Project" button | Whole project | Server, wizard preview |
| Task write of a scheduling field | Successor closure | Server, deferred to commit (`cr.precommit`) |
| Nightly cron | All active projects | Server, recompute float + critical only; does **not** bump `tk_schedule_version` |
| Import (MSPDI/XER) | Whole project | Server, inside the import transaction |

**Never** run the engine inside a compute method. Compute methods fire
unpredictably during ORM cascades and you get O(n²) reschedules.

A context flag cannot queue work — context is not shared between calls. The
write override collects dirty task ids in `self.env.cr.cache` and registers
one callback with `self.env.cr.precommit.add(...)` (verified in v19
`odoo/sql_db.py`). The callback runs the engine once per transaction, just
before commit, with `tk_gantt_engine=True` in context so its own writes do
not re-queue.

**Enterprise native Gantt.** `web_gantt_reschedule` in Enterprise writes the
same fields with its own FS-only logic. When a task is auto-scheduled, our
precommit pass runs after it and re-applies CPM; the native drag result is
kept only for manually scheduled tasks. The Enterprise bridge shows this as a
notice on first use so planners are not surprised.

### 5.5 What a typed date means (as in MS Project)

Auto-scheduling moves tasks, so a date a person types must survive the next
run. Built in Phase 2, used by the Gantt drag in Phase 4:

| The person changes | On an auto-scheduled task | On a manual task |
|---|---|---|
| Start only | Start No Earlier Than that date; the finish moves with it (duration kept) | Finish moves with it |
| Finish only | Duration changes (like dragging the end of the bar) | Duration changes |
| Both | SNET on the start, duration from the two dates | Duration from the two dates |

A finish before the start is refused with a clear message before any database
check. Summary tasks are never edited directly: their dates are rolled up.

### 5.6 How the service writes (measured)

* Dates are written through the ORM as the current user (rights, Enterprise
  side effects, assignment hours), with `tracking_disable`; the change-log rows
  and version bumps of one run are collected and written **once**.
* Float, late dates and the critical flag are derived data nobody depends on:
  one bulk SQL `UPDATE ... FROM (VALUES ...)` per 1,000 tasks; driving flags
  are one SQL update. No version bump, no log (ADR-004).
* On Enterprise the native fields (`planned_date_begin`, `date_deadline`) are
  written directly: a related field with `readonly=False` would write each
  date in its own nested write (two version bumps, two log rows).

Measured on this Mac (CPython 3.12, Odoo 19):

| What | Time |
|---|---|
| Engine only, 10,000 tasks / 25,000 links, working calendar | ~340 ms (budget 500 ms, test `tk_gantt_perf`) |
| Service, 1,000 tasks / 2,000 links, first run (every task written) | 1.9 s |
| Service, same project, nothing changed | 0.15 s |
| One edit that moves most of a 1,000-task project, at commit | 1.1 s |
| Creating 2,000 links in one batch | 11 s (per-successor core "Blocked By" writes; bulk path for imports in Phase 9) |

---

## 6. Frontend architecture

### 6.1 Layer stack

```
┌─────────────────────────────────────────────────────────┐
│ GanttNeoAction  (client action, OWL 2 root)             │
├─────────────────────────────────────────────────────────┤
│ Toolbar │ Grid │ Timeline │ Inspector │ Workload │ Map   │  components
├─────────────────────────────────────────────────────────┤
│ GanttStore   (plain JS + revision counter)              │
│ CommandBus   (execute / undo / redo / batch)            │
│ Selection · Viewport · Hover                            │
├─────────────────────────────────────────────────────────┤
│ SceneBuilder → DisplayList                              │  pure functions
├─────────────────────────────────────────────────────────┤
│ RenderTarget  ├── CanvasTarget (screen, DPR-aware)      │
│               └── SvgTarget    (export / print)         │
├─────────────────────────────────────────────────────────┤
│ SchedulePreview (main thread: JS mirror of the CPM)     │
├─────────────────────────────────────────────────────────┤
│ GanttRpc  (payload fetch, delta write, reconcile)       │
└─────────────────────────────────────────────────────────┘
```

**No Web Worker in v1.** A drag cascades only the successor closure of one
task — a few hundred nodes at most, well under 5 ms on the main thread. A
worker would need its own copy of the graph, serialization on every drag, and
a non-module script (every file under `static/src/` becomes an Odoo module,
which a worker cannot load). Add a worker only if Phase 4 measures a preview
slower than 8 ms.

**One fixture corpus, two engines.** The JS preview is a second
implementation of the forward pass, so it will drift. The `tests/fixtures/`
networks are exported as JSON and run against both the Python engine and
the JS mirror (hoot test). A mismatch fails the build.

**Direction and keyboard from day one.** Viewport maths (`px <-> time`) takes a
`direction` (`ltr` / `rtl`) in Phase 3, and the timeline has a focus model
(focused row, focused bar, arrow keys) in Phase 4. Bolting either on at the
end means rewriting the viewport and every hit test.

### 6.2 File layout

```
static/src/
├── action/
│   ├── gantt_neo_action.js        # client action registration
│   ├── gantt_neo_action.xml
│   └── gantt_neo_action.scss
├── components/
│   ├── toolbar/                   # scales, zoom, toggles, menus
│   ├── grid/                      # virtualized column grid + resizer
│   ├── timeline/                  # canvas host, ruler, guides
│   ├── inspector/                 # side panel, editors
│   ├── workload/                  # capacity heatmap + tooltip
│   ├── minimap/
│   ├── unscheduled/               # inbox drawer
│   └── dialogs/                   # baseline, levelling, theme, export
├── core/
│   ├── gantt_store.js             # reactive state, single source
│   ├── command_bus.js             # execute/undo/redo, batching
│   ├── commands/                  # MoveTask, ResizeTask, LinkAdd, ...
│   ├── selection.js
│   ├── viewport.js                # scroll, zoom, px<->time mapping
│   └── rpc.js
├── engine/
│   ├── calendar_index.js          # client mirror of CalendarIndex
│   └── cpm_preview.js             # subgraph-only forward pass (main thread)
├── render/
│   ├── scene_builder.js           # model -> display list
│   ├── display_list.js
│   ├── canvas_target.js
│   ├── svg_target.js
│   ├── link_router.js             # orthogonal path routing + avoidance
│   └── theme.js                   # token resolution
└── utils/
    ├── time_scale.js              # tick generation per zoom level
    ├── geometry.js
    └── format.js
```

Phase 3 built `action/`, `components/{toolbar,grid,timeline}`,
`core/{gantt_store,viewport}.js`, `engine/calendar_index.js`, all of
`render/` and `utils/time_scale.js`. Geometry lives in `scene_builder.js`
(`rowGeometry`, `taskBox`) and formatting in the grid; split them out when a
second user appears. Render modules are pure ES modules with no Odoo import,
so the bench page loads them straight from `static/src` with an import map.

### 6.3 Rendering strategy

**Canvas for the timeline, DOM for everything interactive.**

The timeline canvas paints: background grid, non-working shading, today line,
project guides, bars, progress fills, baseline ghosts, link paths, labels.
That's one `requestAnimationFrame` draw call, not 10,000 DOM nodes.

A thin absolutely-positioned DOM overlay carries only: the hover tooltip, the
selection handles, the active inline editor, and the drag ghost. Typically
0–3 elements.

**Why not pure SVG:** at 10k bars plus 25k link paths, SVG hits layout cost on
every scroll. Canvas doesn't.

**Why not pure Canvas:** text selection, accessibility, and vector export all
need real geometry. Hence `SvgTarget` — the same `DisplayList` re-emitted as SVG
for export and print. One scene description, two painters, guaranteed identical
output. This is the same multi-emitter pattern used in `tk_label_studio`.

**Frame budget.** 16 ms. Breakdown target on a 10k-task project:

| Stage | Budget |
|---|---|
| Viewport cull (bisect on sorted rows) | 0.5 ms |
| Scene build (visible rows only, ~60) | 2 ms |
| Link routing (visible + one-hop) | 3 ms |
| Canvas paint | 6 ms |
| DOM overlay reconcile | 1 ms |
| Headroom | 3.5 ms |

**Layered canvases.** Three stacked `<canvas>` elements: static (grid, shading,
guides — repaints only on zoom/scroll), content (bars, links — repaints on data
change), interaction (drag ghost, marquee — repaints per frame during
interaction). Most frames only touch layer 3.

**As built (Phase 3).** Four canvases: ruler (its own strip, sticky on top),
background, bars, overlay (hover + selection). The canvases sit in a
**sticky stage** inside a native scroll container whose content box has the
full chart size: the browser does the scrolling (scrollbars, touchpad
inertia, keyboard) and each `scroll` event only sets the viewport and
schedules one `requestAnimationFrame` paint. Each layer has a signature
(scroll, zoom, size, revision, toggles, hover, selection); a frame repaints
only the layers whose signature changed, so hover repaints the overlay only.
In RTL `scrollLeft` runs from 0 to negative; `Viewport.toScrollLeft` /
`fromScrollLeft` hide that. The grid is DOM, but only the visible rows (plus
overscan) exist.

**Changed (Phase 6): one opaque chart canvas, text on device pixels.** Bar
labels looked blurred, most at browser zooms like 110 % or 125 %. Four causes,
four fixes (`render/canvas_target.js`, before / after in
`docs/screenshots/text_sharpness_before_after.png`):
- Text on a transparent canvas gets grey anti-aliasing only; an opaque canvas
  (`getContext("2d", {alpha: false})`) gets the sharper sub-pixel kind. The
  background and the bars are now painted on **one opaque `chart` canvas**
  (background first, then the content, each still built from its own display
  list); the overlay stays transparent on top. Three canvases in all.
- A non-integer device pixel ratio (browser zoom) made the backing store a
  fraction of a pixel off its CSS size, so the browser resampled it. The
  backing store is `floor(css × dpr)` and the CSS size is set back to
  `backing / dpr`: one canvas pixel per device pixel.
- Text baselines and filled rectangles fell between device pixels: they are
  snapped to `1 / dpr` steps (strokes keep their half-pixel positions).
- The sticky stage and the ruler could sit at a sub-pixel offset of the page:
  they are translated by that offset, scroll positions are rounded, and a
  `matchMedia("(resolution: …dppx)")` watcher repaints when the window moves
  to another screen or the zoom changes.

Measured on the 10k tasks / 25k links synthetic project (Apple M-series,
Chrome, 1600×900, DPR 2), p95 per frame, worst of pan hour/day/week/year,
zoom sweep and hover, LTR and RTL:

| Where | p95 |
|---|---|
| Render modules alone (bench page, main thread) | 2.4 ms |
| Same, forced raster (`getImageData` each frame) | 5.4 ms |
| Inside Odoo (`tk_gantt_perf` browser test) | 3.5 ms |

The frame budget table above holds with room to spare; no worker or
`OffscreenCanvas` is needed.

### 6.4 Command bus

Every mutation is a command. Nothing writes to the store directly.

```javascript
class MoveTaskCommand {
    constructor(taskId, newStart, newEnd, prevStart, prevEnd) { ... }

    apply(store)  { store.patchTask(this.taskId, {
                        start: this.newStart, end: this.newEnd }); }
    invert()      { return new MoveTaskCommand(this.taskId,
                        this.prevStart, this.prevEnd,
                        this.newStart, this.newEnd); }
    toRpc()       { return ['move', this.taskId,
                            this.newStart, this.newEnd]; }
}
```

Interaction flow for a drag:

```
1. pointerdown   -> begin transient drag (no command yet)
2. pointermove   -> viewport maths + calendar snap, paint layer 3 only
3. pointerup     -> build MoveTaskCommand
4. bus.execute() -> apply to store  (optimistic, UI updates instantly)
5. preview(subgraph)        -> cascade successors locally, repaint
6. rpc.batchWrite([cmd])    -> server runs the authoritative engine
7. server returns ScheduleDelta
8. store.reconcile(delta)   -> if it differs from the optimistic guess,
                               patch and flash the corrected bars amber
9. on error  -> bus.undo() silently, toast the reason
```

Steps 4–5 are why it feels instant. Steps 6–8 are why it's correct. The
competitor does 4 and 6 and nothing else, which is why their cascade sometimes
disagrees with a page refresh.

Undo/redo stacks are capped at 100 commands and cleared on project switch.
Consecutive commands on the same task within 400 ms coalesce into one, so
undoing a resize doesn't take eight presses.

**As built (Phase 4).** `core/commands.js` has MoveTask, ResizeTask,
SpanTask (start edge), SetProgress, ScheduleTask (inbox), SetTask (inspector
fields; `raw` for undo), AddLink, RemoveLink, UpdateLink. Each `apply()`
changes the store the way the server will write it — the same "typed date"
meaning as `project_task._tk_date_vals` (a new start on an auto task is
*Start No Earlier Than* and the finish follows; a new finish is a new
duration, 4 decimals). An undo is a `raw` SetTask of the values captured
before: written as they are, no typed-date meaning, so it puts back the
constraint too. `core/command_bus.js` runs one server call at a time; edits
made meanwhile wait and go together in the next call. Links made in the
browser have negative ids until the server answers (`link_refs`); an alias
map follows a link through undo and redo, where the server gives it a new id
each time. A plain `core/rpc.js` was not needed: the action's `sendCommands`
is the only caller.

Step 5 (the preview) is `engine/cpm.js` + `engine/network.js`, a line-by-line
port of the Python engine, and `engine/cpm_preview.js`, which builds the same
input as `service._tk_build` from the store (scope, project start, externals,
calendars, settings). Up to 3,000 tasks it schedules the whole project
(float and critical path update at once); above, only the successors of the
change get new dates. Measured: **196 of 196** edits on the three demo
projects (move and lengthen each movable task, each undone) predicted to the
minute; the amber flash is for the rare miss.

### 6.5 RPC contract

Three endpoints. That's all.

```python
# GET payload -- one call, everything needed to render
@api.model
def gantt_neo_payload(self, project_ids, options):
    """
    Returns:
    {
      'tasks': [[id, parent, wbs, name, start, end, dur, prog,
                 flags_bitmask, color_idx, user_ids, tf, ff], ...],
      'links': [[id, pred, succ, type, lag, lag_uom, driving], ...],
      'calendars': {cal_id: {'tz':..., 'intervals': [[s,e],...]}},
      'capacity': {user_id: [[day_ts, hours], ...]},
      'demand':   {user_id: [[day_ts, hours], ...]},
      'baseline': [[task_id, bl_start, bl_end], ...],
      'meta': {'project_start':..., 'project_deadline':...,
               'critical_ids': [...], 'server_ts':...},
      'schema': 1
    }
    """
```

Design notes:

- **Positional arrays, not dicts.** A 10k-task payload as dicts is ~9 MB; as
  positional arrays it's ~1.6 MB. Parse cost drops accordingly.
- **Bitmask flags** (`is_summary | is_milestone | is_critical | is_late |
  is_unscheduled | is_locked | manual_mode`) instead of seven booleans.
- **Epoch seconds**, UTC, integers. No ISO strings, no timezone strings per row.
- **Demand** is one `_read_group` over assignments (public `read_group` is
  deprecated in v19) to get the assignment rows, then spread per day over
  working intervals in Python. **Capacity** is not a query at all — it comes
  from each resource's `CalendarIndex`. Never a query per user.
- **No server-side payload cache.** v1.0 put the payload in `ormcache` keyed on
  `(project_ids, max(write_date), options)`. That key has no user, so a user
  with narrower record rules would get someone else's payload — a data
  leak. It also missed deletions and link, assignment and leave changes.
  Instead each project carries `tk_payload_version` (bumped on any schedule,
  link, assignment or baseline change); the client sends it back and gets
  `304 Not Modified`-style `{'unchanged': true}` when nothing changed.
- `schema` version so old browser sessions fail loudly instead of subtly.
- **As built (Phase 3):** the payload names its columns (`task_columns`,
  `link_columns`) and the client decodes by name, so a column can be added
  without breaking an open tab. Visible grid columns that are not in the
  fixed set go in one positional `extra` array per task (`extra_columns`
  names them); only visible columns are sent. Tasks are found with
  `search()` (record rules apply) and then read with **one SQL query** for
  the fixed columns — no ORM field access per task. Assignees come from the
  relation table, the outline (`wbs`) is built in Python. Also sent: user
  names, grid columns, themes (tokens), the saved view, calendar intervals
  for the span, the active baseline and `meta` (project span, status date,
  now, rights, the deadline field). 10k tasks / 25k links: ~0.9 s, 2.3 MB
  (0.33 MB gzipped). v1.0 through the ORM took 2.2 s and 3.8 MB.
- Phase 5 adds `resources`, `assignments` (positional, named columns),
  `resource_times` (time off as gaps) and `other_load`; the task row gets
  `level_start` and the flag `effort` (1024). The write call takes
  `assign_add` / `assign_update` / `assign_remove` and answers with the
  assignments of every task whose staffing changed.

```python
def gantt_neo_write(self, commands, versions): ...
    """Apply a batch of commands, run the engine on the affected
    subgraph, return a ScheduleDelta of every task whose dates,
    float or critical flag changed. `versions` = {task_id:
    tk_schedule_version the client last saw}. Raises a structured
    conflict error if any target task has a higher version now.
    Also checks Gantt Master rights: viewers get an AccessError."""

# As built (Phase 4): gantt_neo_write(project_ids, commands, options)
#   commands: [{op: move|span|resize|progress|schedule|set|link_add|link_update|link_remove, ...}]
#   options:  {versions: {task: schedule version seen}, payload_versions, touched: [ids], force}
#   answer:   {tasks: rows (TASK_COLUMNS, wbs None = unchanged), links, removed_links,
#              link_refs: {browser id: new id}, versions, reload}
#          or {conflict: {tasks, gone, gone_links, users}, tasks: current rows}
# The scheduler runs inside the call (_tk_run_queue), so the answer carries every
# task it moved. gantt_neo_simulate is not built yet: the levelling preview (Phase 5)
# is its first user.

def gantt_neo_simulate(self, project_ids, scenario): ...
    """Run the engine on an in-memory copy and return the delta
    without writing. Powers 'what if' mode and the levelling
    preview wizard."""
```

`gantt_neo_simulate` is worth calling out: it makes scenario planning a
first-class feature ("what if Design slips 2 weeks?") with no extra engine code,
because the engine never touched the ORM in the first place. That falls straight
out of principle P2.

### 6.6 Conflict handling

Two planners on one project is normal. Every write sends the
`tk_schedule_version` the client last saw for each target task; the server
compares it after locking the rows (`SELECT ... FOR UPDATE`). v1.0 compared
`write_date` with a client timestamp, which fails: `write_date` is the
transaction's *start* time, so a long engine run that commits late gets an
older `write_date` than a payload read in between, and the conflict is
missed. Integer versions have no clock. On conflict the
server returns the current state of the contested tasks and the client shows a
non-blocking bar: *"Rahul moved 3 of these tasks. [Reload] [Keep mine]"*. No
silent overwrite, no modal that loses work.

**As built (Phase 4).** The payload carries each task's `version`. A write
locks the target rows (`SELECT … FOR UPDATE`); a version that moved, or a
task or link that is gone, returns the conflict without applying anything
and names the people behind the last change of each task (change log). The
bar pauses the command bus: *Keep mine* sends the same batch again with
`force` (only the fields of my commands are written, so their other changes
stay), *Reload* drops the batch and reloads. Separately, when the project's
payload version moved under an edit that did not conflict (someone changed
other tasks), the answer says `reload` and the screen catches up after
applying it. Tested with two planners on the server (`test_write.py`) and in
the browser (the edit tour changes a task "in another tab").

---

## 7. AI layer (`tk_gantt_neo_ai`)

Copy the structural pattern echoBitz got right, then fix what they left out.

**What they got right and we adopt:** compute KPIs deterministically in Python,
hand the numbers to the LLM for narration only, and ground every claim in a
clickable record chip. The model never invents a number.

**Report sections:** Answer · KPIs · Analytics · Alerts · Forecast ·
Recommendations · Records · Conversation. Export as Markdown / XLSX / PDF.

**What we add:**

1. **Token budget enforcement.** `tk_ai_core` ships a budget engine — monthly
   caps per company and per user, hard stop with a clear message, and cost
   estimate shown before the call. echoBitz explicitly ship "no budget engine",
   which is an enterprise blocker.
2. **Scenario simulation.** The AI can call `gantt_neo_simulate` as a tool. "What
   happens if we add two more engineers to Structural Works?" returns an actual
   recomputed schedule, not a guess. This is only possible because the engine is
   ORM-free and side-effect-free.
3. **Float-aware risk.** Their delay-risk number is velocity-based. Ours uses
   total float distribution, near-critical path count, and calendar-adjusted
   remaining effort — a materially better forecast.
4. **Delay narrative for claims.** Reads `tk.gantt.change.log` and drafts a
   dated delay narrative from baseline to current. In construction this is
   billable work product.

**KPI service** (`models/tk_gantt_kpi.py`) is pure Python returning a dict, and
is exposed independently of the AI addon so the dashboard and PDF report can use
the same numbers.

```python
KPIS = [
    'health_score', 'completion_pct', 'tasks_total', 'tasks_done',
    'tasks_late', 'tasks_unscheduled', 'critical_count',
    'near_critical_count', 'float_p50', 'float_min',
    'velocity_30d', 'velocity_90d', 'remaining_effort_h',
    'forecast_finish', 'deadline_slip_days', 'delay_risk_pct',
    'overallocated_resources', 'peak_load_pct',
    'spi', 'cpi', 'bac', 'eac', 'etc', 'vac',      # with evm addon
]
```

---

## 8. Exchange (`tk_gantt_neo_exchange`)

| Format | Direction | Library | Notes |
|---|---|---|---|
| MS Project MSPDI (.xml) | Import + Export | `lxml` (bundled) | Full fidelity: tasks, WBS, links with type+lag, calendars, constraints, assignments, baselines. This is the enterprise unlock. |
| Primavera P6 (.xer) | Import | stdlib | Tab-delimited tables. Import only — XER export is a support liability. |
| XLSX | Export (import: v1.1) | `xlsxwriter` (bundled) | Real workbook: schedule sheet, float sheet, workload sheet, variance sheet. Not CSV. Export built in Phase 6; import not built (the workbook has no calendars: MSPDI is the round trip). |
| PDF | Export | QWeb + inline SVG | Vector via `SvgTarget`. Raster fallback via canvas PNG when wkhtmltopdf misbehaves. |
| PNG | Export | client canvas | For decks and WhatsApp. |
| iCal | Export | stdlib | Milestones as all-day events: a download, and a feed at a secret address (Phase 9). |

Import runs through `tk.gantt.exchange.job` with a mapping step (their calendar
→ our `resource.calendar`, their resources → `res.users`), a dry-run diff, and a
transaction-scoped rollback. Never import straight into a live project.

`.mpp` (binary) is explicitly **out of scope** — it needs a licensed library and
is the single biggest source of "it didn't import correctly" tickets. Tell
customers to Save As XML. Every version of MS Project can do it.

---

## 9. Security

```
group_gantt_viewer    Open Gantt Master read-only. For clients and execs.
group_gantt_planner   Move tasks, edit links and assignments, capture baselines.
group_gantt_manager   Level resources, reschedule project, import/export,
                      configure themes and columns, delete baselines.
```

Privilege "Gantt Master" under `base.module_category_services` (the v19
`res.groups.privilege` model, like Project). Hierarchy: `manager` implies
`planner` implies `viewer` implies `project.group_project_user`.

**What "viewer" means — stated honestly.** A viewer is a Project user, and
core Project lets Project users edit tasks. So "read-only" holds **inside
Gantt Master**: the viewer has read-only ACLs on every `tk.gantt.*` model and
`gantt_neo_write` refuses them. It does not take away core Project rights on
the task form. A true read-only stakeholder should be a portal user or an
internal user without Project rights, viewing a shared PDF/PNG export.

**Access rights (ACL).**

| Model | Viewer | Planner | Manager |
|---|---|---|---|
| `tk.gantt.link`, `tk.gantt.assignment` | R | RWCD | RWCD |
| `tk.gantt.baseline`, `.line` | R | RWC | RWCD |
| `tk.gantt.theme`, `.token`, `tk.gantt.column` | R | R | RWCD |
| `tk.gantt.view.config` | RWCD (own) | RWCD (own) | RWCD (all) |
| `tk.gantt.change.log` | — | R | R |

**Record rules** (a rule domain is evaluated as superuser, so a rule cannot
"inherit" task visibility through a relation — it must state it):

- **Multi-company** on every model that has `company_id` (link, assignment,
  baseline, baseline line, change log, theme with optional company).
- **Visibility** for internal users restates core's
  `task_visibility_rule` for each task the record points to. A link is
  visible only if **both** the predecessor and the successor are visible — v1.0
  checked only the successor's project, which leaks the other side of a
  cross-project link. Baselines follow `project_public_members_rule`.
- **Project Administrators** see everything (mirrors core's manager rules).
- **Saved views** are own-only; Gantt managers see all.

Portal users have no ACL on any `tk.gantt.*` model, so a portal user with a
task link cannot read the network (the v1.0 concern is handled by ACLs, not
rules).

**Writes that cross models.**
- Link → core `depend_on_ids`: runs as the **current user**, so you can only
  link a task you may edit.
- Core `depend_on_ids` / `user_ids` → our links / assignments: runs as
  `sudo()`. A Project user editing "Blocked By" has already passed core
  checks and must not be blocked by Gantt Master rights. (Comment in code, per
  standard rule 5.)
- Engine cascades into tasks the user cannot write (cross-project
  successor): refused with a clear error naming the task, never `sudo()`.

`tk.gantt.change.log` is read-only to everyone including managers — it's an
audit trail. No write/unlink ACL at all; only the ORM writes it via `sudo()`.

AI provider API keys live on `tk_ai_core` provider records, server-side only,
never serialized into any RPC response or OWL prop.

**Theme tokens are injected into CSS.** Names must match `[a-z0-9-]+`;
values may not contain `; { } < > \` or `url(`. Enforced by
`@api.constrains`, tested.

---

## 10. Extensibility

The point of building this properly is reuse. Hook points:

| Hook | Purpose |
|---|---|
| `project.task._tk_gantt_date_fields()` | Which fields hold start / end / deadline. The Enterprise bridge overrides it. |
| `_tk_gantt_task_domain()` | Bridge modules restrict or widen which records appear. |
| `_tk_gantt_extra_fields()` | Add fields to the payload without touching `gantt_neo_payload`. |
| `tk.gantt.column` records | Add grid columns from XML data, no JS. |
| `_tk_gantt_bar_decoration(task)` | Return colour/pattern overrides per record. |
| `registry.category('gantt_neo_panels')` | Register extra side panels (JS). |
| `registry.category('gantt_neo_commands')` | Register custom commands. |
| `_tk_gantt_engine_hook_pre/post()` | Inject constraints before/after CPM. |
| `tk_progress_mode` `selection_add` | The timesheet bridge adds "From Timesheets". |

`tk_gantt_neo_construction` then becomes ~600 lines: map WBS to cost codes, add
a Contract Milestone column, feed actual cost from purchase orders into EVM,
add a delay-claim PDF. Not a second product.

---

## 11. File tree

```
tk_gantt_neo/
├── __init__.py                       # imports + post_init_hook
├── __manifest__.py
├── README.md                         # Phase 7: for administrators and integrators
├── controllers/                      # none needed: exports are RPC methods (Phase 6)
├── data/
│   ├── cron_data.xml                 # Phase 2: nightly float recompute
│   ├── ir_config_parameter_data.xml
│   ├── tk_gantt_column_data.xml
│   └── tk_gantt_theme_data.xml       # 9 themes as records (Sky, the default since Phase 6)
├── demo/
│   └── tk_gantt_demo.xml             # calls the demo generator
├── i18n/                             # Phase 7: tk_gantt_neo.pot, es fr ar pt de
├── migrations/19.0.1.1.0/            # Phase 7: Sky's muted text, darker (contrast)
├── models/
│   ├── __init__.py
│   ├── engine/                       # Phase 2
│   │   ├── __init__.py
│   │   ├── calendar.py
│   │   ├── constraints.py
│   │   ├── cpm.py
│   │   ├── leveller.py
│   │   ├── network.py
│   │   ├── service.py
│   │   └── types.py
│   ├── project_project.py
│   ├── project_task.py
│   ├── res_config_settings.py
│   ├── tk_gantt_assignment.py
│   ├── tk_gantt_baseline.py
│   ├── tk_gantt_baseline_line.py
│   ├── tk_gantt_change_log.py
│   ├── tk_gantt_column.py
│   ├── tk_gantt_demo.py              # deterministic demo generator
│   ├── tk_gantt_export.py            # Phase 6: PDF (checked SVG), XLSX
│   ├── tk_gantt_kpi.py               # Phase 6
│   ├── tk_gantt_link.py
│   ├── tk_gantt_theme.py
│   ├── tk_gantt_theme_token.py
│   └── tk_gantt_view_config.py
├── report/                           # Phase 6: tk_gantt_report.xml (A3 / A4 landscape)
├── security/
│   ├── ir.model.access.csv
│   └── tk_gantt_neo_security.xml
├── static/
│   ├── description/
│   │   ├── icon.png
│   │   └── index.html                # Phase 10
│   ├── src/                          # Phase 3+, see 6.2
│   └── tests/                        # hoot tests
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_dates.py
│   ├── test_links.py
│   ├── test_assignments.py
│   ├── test_baseline.py
│   ├── test_config_models.py
│   ├── test_security.py
│   ├── test_install_hooks.py
│   ├── test_demo.py
│   ├── fixtures/                     # Phase 2: named CPM networks (JSON)
│   ├── test_calendar_index.py        # Phase 2
│   ├── test_cpm_*.py                 # Phase 2
│   └── test_performance.py           # Phase 2, tagged -standard
├── views/
│   ├── menu_views.xml
│   ├── project_project_views.xml
│   ├── project_task_views.xml
│   ├── res_config_settings_views.xml
│   ├── tk_gantt_assignment_views.xml
│   ├── tk_gantt_baseline_views.xml
│   ├── tk_gantt_change_log_views.xml
│   ├── tk_gantt_column_views.xml
│   ├── tk_gantt_link_views.xml
│   ├── tk_gantt_theme_views.xml
│   └── tk_gantt_view_config_views.xml
└── wizard/                           # Phase 2+ (reschedule, level, baseline)

# earned value (Phase 8), merged into tk_gantt_neo on 2026-10-27:
#   models/engine/evm.py (the arithmetic, plain Python), models/tk_gantt_evm.py (figures and S-curve),
#   models/tk_gantt_evm_snapshot.py (weekly history + cron), models/*_evm.py (fields on tasks,
#   projects, assignments, KPIs), models/*_timesheet.py (with Odoo Timesheets: actual cost, rates),
#   static/src/components/scurve/ (S-curve), static/src/components/summary/summary_evm.* (the card)
# the AI core (Phase 10), merged into tk_gantt_neo_ai on 2026-10-27:
#   models/providers/ (Claude through the official SDK, OpenAI, Gemini, compatible endpoints),
#   models/tk_ai_client.py (model choice, estimate, budget check, tool loop, usage log),
#   models/tk_ai_{provider,prompt,usage,budget,thread}.py

tk_gantt_neo_ai/                      # Phase 10: AI Planner add-on
├── models/analytics/risk.py          # Monte Carlo on the engine, plain Python
├── models/tk_gantt_ai_analytics.py   # facts with references, delay facts, what-if (gantt_neo_simulate)
├── models/tk_gantt_ai_report.py      # reports: generation, grounding, templates, follow-ups, exports
├── wizard/                           # Ask the AI: estimate and budget first
└── static/src/gantt/                 # AI button in the Gantt's toolbar

tk_gantt_neo_exchange/                # Phase 9: MS Project & Primavera add-on
├── models/formats/                   # plain Python: plan.py (neutral Plan), mspdi.py, xer.py, ical.py, compare.py
├── models/tk_gantt_exchange_job.py   # import job: read, map, preview (savepoint), import, undo, report
├── models/tk_gantt_exchange_mapping.py  # projects in the file, calendar and resource mapping lines
├── models/tk_gantt_exchange.py       # exports: project -> Plan -> MS Project XML, iCal
├── models/project_project.py         # milestone feed key
├── controllers/main.py               # /gantt_neo/milestones/<id>/<key>.ics
├── static/src/export/                # export menu entries (patch of the Gantt action)
└── tests/fixtures/                   # office_fitout.xml, pipeline_station.xer (dates worked out by hand)

docs/                                 # Phase 7: INSTALL, MIGRATION, DEMO_INSTANCE, screenshots
tools/                                # Phase 7: store_assets.py, demo_instance.sh

tk_gantt_neo_enterprise/              # auto_install bridge (Phase 1)
├── __init__.py                       # pre/post init hooks: move dates
├── __manifest__.py
├── models/project_task.py            # related tk_start/tk_end + tk_deadline
├── views/project_task_views.xml
└── tests/test_enterprise_dates.py
```

---

## 12. Step-by-step development process

**Team assumption:** one senior Odoo developer full-time on backend + engine,
one senior JS developer from Phase 3, part-time QA from Phase 4. With one
person only, multiply Phases 3–6 by 1.6.

**Rule (TechKhedut workflow):** stop at the end of every phase, update
`PROGRESS.md`, and wait for an OK before starting the next one.

### Phase 0 — Spikes and foundations (Week 1)

1. **Field binding spike — DONE in review (2026-09-30).** Community has only
   `date_deadline`; Enterprise adds `planned_date_begin`; the native Gantt uses
   `planned_date_begin` → `date_deadline`. Decision: ADR-001.
2. **Canvas perf spike.** Standalone HTML with *realistic* load: ~60 visible
   rows virtualised out of 10,000, links to off-screen rows, labels drawn with
   `fillText` (text is the expensive part), zoomed-out year view, layered
   canvases. Measure frame time on a mid-range laptop. If it doesn't hold
   16 ms, the render architecture changes now, not in week 9.
3. **Calendar spike.** `resource.calendar._work_intervals_batch(start_dt,
   end_dt, resources=None, domain=None, tz=None, compute_leaves=True)` (v19
   signature, verified) for a 12-month horizon with leaves and time off;
   flatten; verify `add_working` / `working_between` against hand-computed
   cases including a DST change.

**Exit criteria:** spike reports 2 and 3, ADR-001 accepted, render approach
confirmed.

### Phase 1 — Skeleton and data layer (Weeks 2–3)

Build order **matters** — each step must install cleanly before the next:

1. `__manifest__.py` + icon. Install it. It must show in Apps.
2. `security/`: privilege, three groups. Each new model's ACL line and record
   rules go in the same step as the model — never later.
3. `models/project_task.py` + `project_project.py`: schedule fields,
   `_tk_gantt_date_fields()`, schedule version, change-log hook.
4. `models/tk_gantt_link.py`: constraints, cycle check, two-way
   `depend_on_ids` sync.
5. `models/tk_gantt_assignment.py`: resource-based, two-way `user_ids` sync.
6. `models/tk_gantt_baseline.py` + `_line.py`: capture method, one active
   baseline, max count, variance.
7. `models/tk_gantt_theme.py`, `_token.py`, `tk_gantt_column.py`,
   `tk_gantt_view_config.py`, `tk_gantt_change_log.py`.
8. `post_init_hook`: links from existing core dependencies, assignments from
   existing assignees.
9. Views for every model (`<list>`, never `<tree>`), task form "Schedule"
   page, project form fields, settings block, menus.
10. `data/`: 8 themes, default grid columns, config parameters.
11. Demo: 3 projects, 117 tasks, 4 outline levels, 92 links of all four
    types (with a lead and elapsed curing lags), 2 calendars + a holiday + one
    person's time off, 5 users, one crane (equipment), 1 baseline with a
    2-day slip. Generated by a deterministic Python
    method called from `demo/tk_gantt_demo.xml`, so dates are relative to
    install day. **Build this now** — every later phase tests against it.
12. `tk_gantt_neo_enterprise` bridge + its hooks.
13. Tests for all of the above.

**Exit criteria:** installs and upgrades cleanly on 19 Community and
Enterprise, with and without demo data; all models CRUD-able from the UI;
all tests green; ACLs and rules verified by tests per group and by logging in.

### Phase 2 — Scheduling engine (Weeks 4–6)

Pure Python, TDD, no UI. This is the phase where quality is decided.

1. `engine/types.py` — dataclasses, frozen where possible.
2. `engine/calendar.py` — `CalendarIndex`. Test first: `test_calendar_index.py`
   with hand-computed cases across DST boundaries, half-days, leaves.
3. `engine/network.py` — graph build, Kahn topological sort, iterative cycle
   detection with the cycle path in the error; summary-link expansion.
4. `engine/cpm.py` — status-date split (ADR-005), forward pass, backward
   pass, floats per link type. Test each link type separately before
   combining.
5. `engine/constraints.py` — all eight constraint types, negative float.
6. `engine/service.py` — the ORM adapter (only this file imports Odoo);
   precommit queue; writes with `tracking_disable`.
7. `wizard/tk_gantt_reschedule_wizard.py` — first UI touchpoint: a button on
   the project form that runs the engine and shows a diff.
8. Nightly cron (float + critical only).

Levelling moves to Phase 5, next to the workload it depends on.

**Test corpus:** `tests/fixtures/` — ~30 named networks as JSON with expected
results, including textbook CPM examples with known answers. The same JSON
feeds the JS preview tests in Phase 4. Add every bug found later as a fixture.

**Exit criteria:** tests green; 10k-node synthetic network schedules in
under 500 ms; float values match an MS Project export of the same network on
at least three real projects.

**Result (2026-09-30):** tests green on Community and Enterprise, with and
without demo; 50 fixtures (38 textbook networks on a 24 h calendar, 12 on
working calendars incl. holiday, elapsed lag, DST, two calendars); 10k/25k
in ~340 ms. **Open:** the MS Project cross-check needs three real `.xml`
exports from the user; until then the textbook fixtures stand in.

### Phase 3 — Renderer (Weeks 7–10)

1. `action/gantt_neo_action.js` — client action shell, registered in
   `views/tk_gantt_client_action.xml`; the root menu switches to it.
2. `core/gantt_store.js` — reactive state, loaded from a JSON fixture first.
3. `utils/time_scale.js` — tick generation for Hour/Day/Week/Month/Quarter/Year.
4. `core/viewport.js` — px↔time mapping **with `ltr` / `rtl` direction**,
   zoom, scroll.
5. `render/scene_builder.js` + `display_list.js`.
6. `render/canvas_target.js` — layered canvases, DPR handling.
7. `components/timeline/` — canvas host, ruler, guides, non-working shading.
8. `components/grid/` — virtualized rows, resizable columns, outline tree
   expand/collapse, synced vertical scroll with the timeline.
9. `render/link_router.js` — orthogonal routing with row-crossing avoidance.
10. `render/theme.js` — token resolution from `tk.gantt.theme`.
11. `render/svg_target.js` — prove parity by rendering the same fixture to both
    targets and diffing.

Theme editor dialog and minimap move to v1.1.

**Exit criteria:** demo data renders at all zoom levels in LTR and RTL; 60fps
pan and zoom on the 10k synthetic project; SVG and Canvas output visually
identical.

**Result (2026-09-30):** all three met.
- Demo tower rendered and checked by screenshot at Hour / Day / Week / Month
  / Quarter / Year and Fit, in LTR and RTL, with baseline and float
  (`tk_gantt_screens` test).
- 10k/25k: worst p95 3.5 ms per frame inside Odoo (budget 16 ms,
  `tk_gantt_perf`).
- Hoot test paints one scene on canvas and as SVG and compares the pixels:
  < 2 % differ (text anti-aliasing).
- Tours (LTR and RTL) click every zoom, fit, critical, select, theme,
  collapse, leave by breadcrumb and come back to the saved view.

Built beyond the list: the payload read side (6.5), per-user saved views
(zoom, toggles, theme, column widths, collapsed rows, scroll date), the
project form **Gantt** button, and a standalone bench page
(`static/tests/bench/render_bench.html`). The root menu now opens the Gantt.

Not done here: golden SVG files (the canvas/SVG pixel test covers parity;
goldens come with the export in Phase 6), link routing around other bars
(long links run along row borders; polish in Phase 4).

### Phase 4 — Interaction (Weeks 11–13)

1. `core/command_bus.js` + `core/commands/`.
2. Drag to move, with calendar-aware snapping from the client `CalendarIndex`.
3. Resize left/right edge; separate progress-handle drag.
4. Link draw mode with valid-target highlighting and instant cycle rejection.
5. `engine/cpm_preview.js` on the main thread; parity tests on the shared
   fixture corpus.
6. `core/rpc.js` — `gantt_neo_payload`, `gantt_neo_write` with
   `tk_schedule_version`, reconcile, conflict banner.
7. Undo/redo with coalescing; keyboard focus model and key map (arrows, Del,
   Ctrl+Z/Y, Ctrl+F, Space to pan, `+`/`-` zoom); `aria-live` on commit.
8. `components/inspector/` — selection panel and inline editors.
9. `components/unscheduled/` — inbox drawer with drop-to-schedule.
10. Multi-select: marquee, shift-click, bulk move.

**Exit criteria:** every edit round-trips correctly; optimistic prediction
matches the server result on 95%+ of drags on the demo data; two-browser
conflict test behaves per section 6.6; keyboard-only move and link work.

**Result (2026-09-30):** all met.
- Round trip: `test_write.py` (15 server tests: every command, undo, links,
  loops, conflicts, access) and the edit tour (keyboard move, undo, redo,
  resize, drag of the finish handle, keyboard link, pointer link, inspector
  edit, inbox, reload, bulk move): the database is checked at the end.
- Prediction: **100 %** (196 of 196 answers) on the three demo projects,
  `TestPrediction` (standard suite, demo databases). The first run found a
  real bug: the payload rounded % complete to 2 decimals, so a started task
  finished 6 s later in the browser and its successors a day later.
- Conflict: two planners on the server; Keep mine and Reload in the browser.
- Keyboard: arrows select and move (RTL: left is later), Shift + arrows
  change the duration, L then arrows and Enter link, Ctrl + Z / Y, Delete a
  selected link, Enter opens the details, Ctrl + F finds, + / - zoom, T today;
  Space + drag pans. An `aria-live` region announces each change.
- The JS engine passes the whole fixture corpus (50 networks, hoot).

Not built: marquee and bulk move are in, but not a drag of a summary (moves
its children) or of started tasks; resource-aware snapping (Phase 5);
`gantt_neo_simulate` (Phase 5).

Scale: one save on 10,000 tasks / 25,000 links takes ~4.2 s on the server
(it took 40 s until an OR search over links was split, pitfall 38). The screen
does not wait for it. The rest is `_tk_build` reading tasks through the ORM;
a bulk SQL read like the payload's is planned for Phase 7 (target < 1 s).

### Phase 5 — Resources, workload, levelling (Weeks 14–16)

1. Capacity from `CalendarIndex`, demand from one `_read_group` + day spread,
   in `gantt_neo_payload`.
2. `components/workload/` — per-resource rows (people and equipment),
   hours-based heat cells, over/under colouring, tooltip with hours and
   named tasks.
3. `engine/leveller.py` + `wizard/tk_gantt_level_wizard.py` with preview diff.
4. Assignment editing from the inspector (units %, add/remove resource).
5. Effort-driven duration recalculation.

**Exit criteria:** heatmap numbers reconcile to the hour against a manually
computed spreadsheet for a 5-person, 40-task project including a Time Off
record.

**Result (2026-10-01):** met, twice over: `test_workload.py` checks every
person × day of a 5-person, 40-task plan with a day and a half-day of time
off against the spreadsheet arithmetic, to the hour; `TestWorkloadParity`
opens the same plan in the browser and the heatmap's hours equal the
server's for each person (96 / 124 h, 88 / 110 h, 92 / 66 h …).
- Levelling: 12 engine tests (who waits, half-time sharing, links, time
  off, never-working days, alone, constraint, within float, other projects,
  priority, from scratch) and 7 wizard tests (preview, apply, kept by the
  scheduler, clear, a typed start drops it, buttons).
- Effort-driven durations: server and browser, undo included.
- The demo's people now have their own calendars (site crew six days, office
  five) and levelling them shows real over-allocations across the three
  projects.

Not built: levelling by hour slices within a day, splitting tasks around time
off (they wait instead), resource rates and cost (Phase 8, EVM).

### Phase 6 — Analysis, baselines, export (Weeks 17–19)

1. Critical path toggle, float columns, driving-link highlight, negative
   float flag.
2. Baseline capture wizard, ghost bars, variance table. (Multi-baseline
   compare → v1.1.)
3. `models/tk_gantt_kpi.py` — the KPI service (pure Python dict), used by the
   dashboard, the PDF and later the AI addon.
4. PDF export via `SvgTarget` for one page (page tiling for long timelines →
   v1.1); PNG export.
5. XLSX export (real workbook, four sheets).
6. `tk.gantt.change.log` written on every applied command batch, with batch id.

**Exit criteria — this is the sellable MVP.** Ship to the store at the end of
this phase. Everything after is a paid addon or a version bump.

**Result (2026-10-01):** built; feature-complete for the store listing that
Phase 7 prepares.
1. Critical path, float bars, negative float and the critical flag were in
   since Phase 3. New: **Driving Path** — select a task and the toolbar
   toggle outlines what sets its start: its driving predecessors, theirs,
   and so on back to the start of the plan (overlay layer, flash colour).
2. **Capture Baseline** wizard (name, schedule or full, make it the current
   one) from the project form and the Gantt's export menu; ghost bars since
   Phase 3; **Baseline Variance** opens the current baseline's lines (task
   by task start / finish / duration variance).
3. `tk.gantt.kpi` — one dict per project: finish, slip against the current
   baseline in working days, progress weighted by duration, planned progress
   at the status date, schedule index, critical / negative float / late /
   overdue counts, next milestones with their float, people over-allocated
   from the status date to the finish (from the Phase 5 workload). Every
   figure is defined once in the module docstring; tests check them against
   hand-computed values. Shown in the **Summary** side panel (cards and
   lists, refreshed after edits) and on top of the PDF.
4. **Export**: PDF A3 / A4, PNG, SVG, all drawn by the browser from the
   same display lists as the screen (`render/print_builder.js`): every
   visible row with the task table (WBS, task, start, finish), the whole
   span fitted to the width with room for the last labels, each layer
   clipped to its area. The PDF is cut into pages of rows (each repeats the
   ruler and the table header, one time scale for all); PNG and SVG are one
   picture. The server checks every SVG against a whitelist before the
   report engine sees it (ADR-011) and puts each page in the report as an
   image. Odoo's compact `internal_layout` header (date, company, page n / m)
   leaves the page to the chart.
5. **XLSX**: a real workbook (xlsxwriter, shipped with Odoo): Tasks (WBS,
   dates, duration, % complete, float, critical, mode, constraint, deadline,
   assignees), Links, Resources (assignments, units, hours), Baseline
   (baseline against current dates); dates in the user's time zone, real
   date and number cells, a filter on each sheet.
6. The change log (written per batch since Phase 4) now shows in the details
   panel: **History** of the selected task (who, when, field, old → new,
   from the Gantt or the scheduler).

Also: the **Sky** theme (light blue and yellow) is the default, and canvas
text is sharp at any zoom (see 6.3, *Changed (Phase 6)*).

Tests: `test_kpi.py` (3, hand-computed), `test_export.py` (6: the SVG check
against 11 hostile variants, a real two-page PDF, the report's pages and
KPIs, the workbook and its access check, capture from the project, history),
4 Hoot tests (print scene, pages, collapsed / cut / RTL, driving path), the
report tour (summary, capture, driving path, all four exports with baseline
and float bars on, variance, history) and Phase 6 screenshots.

Not built: tiling long timelines across pages sideways (rows are paged, the
time axis is fitted to the width), multi-baseline compare, a KPI dashboard
outside the Gantt (the summary panel is in it) — v1.1.

### Phase 7 — Hardening and launch (Weeks 20–22)

1. Performance pass against 10k/25k, memory profile, leak check on repeated
   project switches.
2. Accessibility audit (the work itself was done in Phases 3–4): focus ring,
   High Contrast theme at WCAG AAA (7:1).
3. i18n: extract `.pot`, translate to ES / FR / AR / PT / DE.
4. RTL visual pass in Arabic (the maths was built in Phase 3).
5. **Runbot-style live demo instance** with the demo data. Non-negotiable.
6. Store listing: hero, feature grid, 3 screen recordings (scheduling,
   workload, baselines), 16 annotated screenshots, FAQ, cross-sell strip.
7. `README.md`, install guide, migration-from-competitor note.

**Result (2026-10-01):** all seven items built; the live demo is ready to deploy
(it needs a server and a domain: `docs/DEMO_INSTANCE.md`).
1. **Performance.** The scheduler reads a project in one SQL query and writes
   its results in one bulk UPDATE per run (dates, float, critical path,
   versions, `write_date`), the change log in one INSERT, then `modified()`
   recomputes what depends on the dates (ADR-012). On 10,000 tasks / 25,000
   links: one edit saved and rescheduled ~1 s (was ~4 s); first schedule of an
   imported plan ~7 s (84 s); an edit that moves every task ~6 s (78 s); an
   edit that moves the finish ~3.4 s (10 s). Three PostgreSQL traps on the way
   (pitfalls 46–48). Assignment hours use the engine's calendar index (they
   cost ~3 ms each through Odoo's calendar). **Memory:** no list, map or set of
   the Gantt's components grows over 24 project switches with every panel
   opened and closed; the page keeps its elements; heap drift after a full
   collection 3–21 KB a switch (test limit 64 KB). Two timers that fired after
   the Gantt closed and two answers that could land on the wrong project are
   fixed.
2. **Accessibility.** Readable colours are the renderer's job (ADR-013): text
   reaches 4.5:1 on its backgrounds, lines and focus rings 3:1, pale bars get
   an outline, text on coloured cells picks a readable colour; for every
   theme, shipped or customer-made. All nine shipped themes pass AA as data,
   High Contrast AAA (7:1); a browser test checks every control has a name,
   icons are silent or named, the chart is reachable and announces changes,
   and the colours as rendered in every theme.
3. **i18n.** 641 terms in `es`, `fr`, `ar`, `pt`, `de` (and the bridge's 8),
   checked by a test (complete, placeholders and markup kept, French loads).
   Six untranslatable spots fixed: dynamic labels built from English strings,
   one msgid used in two senses (pitfall 51), "W"/"Q" prefixes, a field
   without a label.
4. **RTL in Arabic.** Dates and numbers follow the Odoo user's language
   (pitfall 52), signed numbers keep their sign in front, spacing uses logical
   margins so it holds without rtlcss (pitfall 50).
5. **Live demo kit.** `tools/demo_instance.sh` rebuilds a neutralized demo
   database with a visitor login and swaps it in; tested twice end to end.
6. **Store listing.** `static/description/index.html`, `banner.png`, 18
   annotated screenshots (16 scenes, Arabic, the PDF), 3 animated recordings;
   captured by `tk_gantt_store` and built by `tools/store_assets.py`.
7. **Docs.** `README.md` (module), `docs/INSTALL.md`, `docs/MIGRATION.md`,
   `docs/DEMO_INSTANCE.md`.

Not done: hosting the demo (needs a server), a column chooser in the grid
(columns are records today), the MS Project cross-check with real files (needs
the customer's `.xml` exports).

### Phase 8 — EVM addon (Weeks 23–24)

`tk_gantt_neo_evm`: cost fields on assignments and tasks, cost baselines,
`tk.gantt.evm.snapshot` cron (uses the project status date), PV/EV/AC,
SPI/CPI/CV/SV/EAC/VAC, an OWL S-curve chart, and a `tk_gantt_neo_timesheet`
bridge feeding actual cost.

**Result (2026-10-01):** built, both modules.
- **Costs.** Hourly cost on resources (equipment and people), on assignments
  (overrides), from the employee with timesheets; fixed cost per task. Two core
  hooks carry them: `_tk_hourly_rates()` and `_tk_planned_costs()`; the core's
  "Schedule + Cost" baseline and its cost variance go through them.
- **Figures.** `models/evm.py`, plain Python (ADR-014): PV spread over each
  task's baseline working time on its calendar, EV from % complete, AC up to
  the status date; SV, CV, SPI, CPI, EAC (= BAC / CPI), ETC, VAC, TCPI.
  `tk.gantt.evm` builds them from the active cost baseline at the project's
  status date.
- **Snapshots.** `tk.gantt.evm.snapshot`, one per project and status date
  (taken again the same day: updated), weekly cron, *Record Earned Value Now*
  for planners; list, graph and pivot views.
- **Screens.** Project form tab *Earned Value* (S-curve widget and figures),
  an *Earned value* card in the Gantt's summary with the S-curve in a dialog,
  five cost columns for the grid (money format in the core), SPI / CPI and EAC
  on the PDF.
- **Timesheet bridge** (auto-install): actual cost = timesheet cost (Odoo's
  `amount`) + other actual costs; the S-curve's actual cost follows the
  timesheet dates; the employee's hourly cost as the last fallback rate.
- **Demo.** Rates for the crew and the crane, material costs on the tower, the
  Contract Baseline costed (and planning the work under way two working days
  earlier), budgets for the ERP roll-out and the launch, actual costs, weekly
  history reconstructed back to the start: the tower is behind (SPI 0.94) and
  over budget (CPI 0.91, EAC 746k for a 681k budget). The add-on's demo never
  changes the core demo's schedule (its tests check every link holds).
- Tests: engine against hand-computed numbers (4), ORM figures, baselines,
  snapshots, KPIs, PDF lines, S-curve series and access (8), browser (S-curve
  on the form, card and dialog in the Gantt), Hoot (S-curve geometry, 3),
  translations; bridge (3). Translated into the five languages of the core.

Not built: cost by resource over time (a cost histogram), multi-currency
projects (one currency per project, the company's), progress from timesheets
(`tk_progress_mode` "From Timesheets": v1.1), earned schedule.

### Phase 9 — Exchange addon (Weeks 25–26)

MSPDI import then export (round-trip the same file and diff), XER import, the
mapping wizard, dry-run diff, and rollback.

**Result (2026-10-01):** built (`tk_gantt_neo_exchange`).
- **Formats** in plain Python (`models/formats/`) around a neutral `Plan`:
  MSPDI read and write (schema order, SaveVersion 14; safe parser), XER read
  (one project of a file; WBS → summary tasks; P6 calendar data), iCal write,
  and `compare()` for the round trip. One link per task pair: the largest lag
  stays, the others are noted.
- **Import job** (`tk.gantt.exchange.job`, ADR-015): upload → read → map
  (calendars: create from the file or use one; resources: a user by e-mail then
  name, a resource, a new resource, or leave out) → preview → import → undo.
  Every import creates a new project. The report: what is created, how many
  tasks get the file's dates, the shifts in working days, and every note of
  what did not come across as is.
- **Fidelity.** The two sample files' dates were worked out by hand with MS
  Project's and P6's rules; the import gets all of them (12 / 12 and 7 / 7):
  links on summary tasks, % and elapsed lags, a half day, a six-day calendar,
  a Start No Earlier Than, the status date / data date, a started task.
- **Round trip.** Import the MS Project file, export the project, compare the
  two files task by task: the only differences are what the import leaves out
  on purpose (a material resource).
- **Exports** from the Gantt's menu: MS Project XML (calendars with every day
  that differs from their week, resources with their own time off, the active
  baseline) and iCal milestones; a milestone feed per project at a secret
  address; every export is logged.
- **Speed.** 2,000 tasks in ~17 s per run (preview or import) after two fixes
  (pitfalls 58, 59); it was 107 s.
- Tests: formats (24), import (14), export (6), browser and feed (3),
  translations; the timing (tagged). Translated into the five languages.

Not built: Excel import (the export has no calendars), re-import into an
existing project (merge), recurring calendar exceptions, `.mpp`. The cross-check
against files saved by MS Project itself still needs real customer files.

### Phase 10 — AI addon (Weeks 27–28)

`tk_ai_core` first (provider, model registry, prompt template, token log,
**budget engine**, chat mixin, tool-call hook; reuse Enterprise `ai` provider
config when present), then `tk_gantt_neo_ai` consuming it. KPI service exists
since Phase 6.

**Result (2026-10-01):** both modules built (ADR-016).
- **`tk_ai_core`.** Providers: Claude through Anthropic's official SDK (system
  prompt cached, structured outputs, strict tools, effort, server-side refusal
  fallbacks on the current models; default model Claude Opus 5.5), OpenAI and
  Gemini over HTTPS as Odoo Enterprise does, OpenAI-compatible endpoints. On
  Enterprise the keys of the AI app (`ai.openai_key`, `ai.google_key`) are
  reused (decision deferred from Phase 9). Model registry with list prices;
  prompts as records; budgets per company and user with a hard stop before the
  call; estimate before every call; usage logged per round in its own
  transaction; conversation mixin; tool-call loop.
- **`tk_gantt_neo_ai`.** Facts computed by Gantt Master with references; float-aware
  risk by Monte Carlo on the engine (P50/P80/P95, chance of the latest task
  deadline, criticality index); `gantt_neo_simulate` what-if tool; delay facts
  from the change log; reports (status, risk, delay narrative, question) with
  grounded sections, figures from the facts, follow-ups, PDF / Excel / Markdown;
  written from templates when no provider is ready (the demo has two).
- No live model call was made (no key on the build machine): the Claude adapter
  is tested down to the SDK's HTTP layer with a mock transport.

Not built: streaming answers, per-task three-point estimates for the Monte
Carlo, tools that add tasks or change calendars, scheduled (cron) reports.

### After launch — backports

18.0 then 17.0, each on its own branch. Known differences: 17 needs `<tree>`
and QUnit (Hoot is 18+); 17/18 need `_sql_constraints` instead of
`models.Constraint`; `aggregator` vs `group_operator` on 17; groups use
`category_id` instead of `privilege_id` before 19. Budget 2 weeks each.

**Result 18.0 (2026-10-02):** `odoo-18.0/ai_apps/tk_gantt/`, the seven modules
at `18.0.x`, the same 291 / 297 tests green on Community and Enterprise with
and without demo, performance budgets met (ADR-017). Beyond the known
differences, 18 lacked: `models.UniqueIndex` (partial unique indexes now made
in `init()`), `resource.calendar.hours_per_week` (Gantt Master adds it, computed
as 19 does), project templates (`is_template`), `_resolve_copied_dependencies`
(the link repair runs from `copy()`), the `class` / `disabled` props of
`DateTimeInput` (a small component on 18's date picker), and the Enterprise AI app
(TechKhedut AI Core drops the "Odoo AI Settings" key source). JavaScript
needed nothing else: every import exists in 18. Pitfalls 67–73.

### Timeline summary

| Phase | Weeks | Cumulative | Milestone |
|---|---|---|---|
| 0 Spikes | 1 | 1 | Risks retired |
| 1 Data layer | 2 | 3 | Installs clean, CE + EE |
| 2 Engine | 3 | 6 | CPM correct |
| 3 Renderer | 4 | 10 | It draws (LTR + RTL) |
| 4 Interaction | 3 | 13 | It edits (mouse + keyboard) |
| 5 Resources + levelling | 3 | 16 | Real workload |
| 6 Analysis + export | 3 | 19 | **Sellable MVP** |
| 7 Hardening + launch | 3 | 22 | **Launch** |
| 8 EVM | 2 | 24 | Addon 1 |
| 9 Exchange | 2 | 26 | Addon 2 |
| 10 AI | 2 | 28 | Addon 3 |
| Backports 18, 17 | 4 | 32 | Older versions |

v1.0 said 20 weeks to everything. The honest number is 22 weeks to launch
with the team above, and 28 weeks to all three addons.

Estimated LOC at v1.0: Python ~6,500, JS ~9,000, XML ~2,500 — about 18,000
across the suite. The extra volume vs the competitor is the engine and the
exchange formats, which is exactly where the defensibility sits.

---

## 13. Testing strategy

| Layer | Approach |
|---|---|
| Engine | Pure `unittest` on dataclasses, no DB. Fastest loop, highest coverage. Target 95%. |
| Fixtures | 30+ named networks (JSON) with known answers, including three real projects cross-checked against MS Project. **Same files run against the JS preview.** |
| ORM | `TransactionCase` — dates, link and assignment sync, baseline capture, ACLs and rules per group, install hooks. |
| Payload | Snapshot test on a fixture project with **fixed** dates (demo dates move with the install day, so they cannot be a snapshot). |
| Performance | `test_performance.py` generates 10k tasks; asserts engine < 500 ms and payload < 1.5 s (measured ~0.9 s); `TestRenderPerformance` runs the bench page in Chrome and asserts frame p95 < 16 ms. Tagged `-standard, tk_gantt_perf` so it does not run on every customer's `--test-enable`; runs in our CI. |
| Frontend | Odoo Hoot for time scale, viewport, store, link router, scene builder, the JS scheduler on the fixture corpus, commands, the command bus with a fake server (tag `tk_gantt_neo`, run from Python by `test_hoot_unit_tests`). Browser tours: open, zoom, fit, select, theme, collapse, saved view (LTR + RTL); the edit round trip (keyboard, drag, links, details, inbox, conflict, bulk move) and an RTL edit. |
| Prediction | `TestPrediction`: every movable demo task moved and lengthened with the keyboard, each time undone; the browser's guess must match 95 %+ of the server's answers (measured 100 %). |
| Workload | `test_workload.py`: 5 people × 19 days against spreadsheet arithmetic, to the hour; `TestWorkloadParity`: the browser heatmap's hours equal the server's; levelling engine and wizard tests. |
| Visual | Hoot pixel diff canvas vs SVG of one scene (< 2 %). Screenshot test `tk_gantt_screens` (tagged `-standard`) saves the demo tower at every zoom in LTR and RTL for review, and since Phase 6 the summary, the export menu and the PDF the export makes. No golden SVG files: they break on every visual change and prove little; the contract that matters is that the server accepts everything the browser draws, and the report tour exports a PDF with every layer on (baseline, float, critical, links). |
| Export | `test_export.py`: hostile SVGs refused, a real PDF (wkhtmltopdf, `force_report_rendering`), one PDF page per page of rows, the workbook's sheets and access; `test_kpi.py`: every KPI against hand-computed values. |
| Memory | `TestGanttMemory`: 24 project switches with every panel; no map, set or array of the components grows, the page keeps its elements, heap drift after `gc()` < 64 KB a switch. |
| Accessibility | `test_accessibility.py`: shipped themes AA, High Contrast AAA (data); `TestGanttAccessibility`: names of all controls, silent icons, landmarks, contrast as rendered in every theme; Hoot: the `Theme` corrections hold for any colour. |
| Translations | `test_i18n.py`: every term of the `.pot` translated in the five languages, placeholders and markup kept; French loads (a field label, a message). |
| Store | `tk_gantt_store` (tagged `-standard`): the store screenshots and recordings, LTR and Arabic; `tools/store_assets.py` annotates them. |
| Install | 19 × Community/Enterprise × with/without demo × fresh-install/upgrade, every release. Backport branches add their own rows. |

---

## 14. Known Odoo pitfalls to design around

From the TechKhedut engineering log plus the v1.1 review.

1. `<list>` not `<tree>` on 18/19. `view_mode` uses `list`.
2. `post_init_hook(env)` — single argument. The old `(cr, registry)` signature
   crashes on install.
3. Monetary fields need an explicit `currency_field='currency_id'` **and** a
   `currency_id` field on the same model, including on inherited models.
4. Every field referenced in an `invisible` / `readonly` / `required` expression
   must be declared in that same view — add `invisible="1"` if not rendered.
5. Verify every `xpath` target against the actual upstream view source before
   writing it. XML that parses is not XML that installs.
6. Never invent `res.config.settings` block IDs — grep the real
   `<block id="...">` values.
7. Audit `ls wizard/` against the manifest `data` list before every delivery.
8. `resource.calendar` API signatures have changed across 17/18/19 — confirm
   on the target version.
9. `_has_cycle(field_name)` only works on a many2one/many2many **to the same
   model** (v19 checks this). `tk.gantt.link` is a separate model, so it needs
   its own iterative check.
10. **v19:** `_sql_constraints` is silently ignored (only a log warning). Use
    `models.Constraint` / `models.UniqueIndex`.
11. **v19:** `group_operator` is deprecated — use `aggregator`.
12. **v19:** public `read_group` is deprecated — use `_read_group`.
13. **v19:** groups use `privilege_id` (`res.groups.privilege`), not
    `category_id`.
14. Do not set `_rec_name = 'display_name'`; override `_compute_display_name`.
15. `write_date` is the transaction *start* time — never use it for
    optimistic locking.
16. Record-rule domains run as superuser: `('task_id', 'any', [])` does **not**
    apply task rules. Restate visibility.
17. `ondelete='cascade'` is done by PostgreSQL: our `unlink()` overrides do
    not run on cascaded rows. Never put sync logic only in `unlink()`.
18. **v19 core bug:** `project.task._create_task_mapping()` pairs sub-task
    copies by position in `child_ids`, sorted `id desc` last — equal siblings
    come out swapped and core copies "Blocked By" onto the wrong copies. We
    pair by creation order (`_tk_copy_mapping`) and repair the links.
19. A "one active" flag with a partial `UniqueIndex`: clear the old row and
    **flush** before setting the new one — writes are delayed, INSERTs are not.
20. **v19:** `ir.actions.act_window.target = 'inline'` no longer exists.
    Settings menus need `groups="base.group_system"`; app groups alone give
    a menu that fails.
21. **v19:** a task created without a project in `default_get` context gets
    the creating user as default assignee. Tests create tasks with explicit
    `user_ids`.
22. **v19:** `project.project.write` drops `date_start` when the project has no
    end date (`date`): start and end are one range. Write both.
23. `cr.flush()` and every `cr.savepoint()` run the precommit hooks, not only
    the commit. Class-level test setup leaves a queued reschedule behind that a
    later savepoint would run: tests clear it in `setUp`.
24. A stored related field with `readonly=False` writes its target in a nested
    write per field. When several targets change together, write the targets.
25. **OWL:** a component getter named `window` (or another browser global) is
    not reached from a template — `t-foreach="window.rows"` fails with
    "Invalid loop expression". Name it something else (`visibleWindow`).
26. **v19:** a client action has no control panel or breadcrumbs unless it
    renders `Layout` and sets `env.config` (`getDefaultConfig()`); leaving
    it with the breadcrumb needs `useSetupAction({ beforeLeave })` to save
    state first (return the promise).
27. **v19:** `ir.actions.client` has a `path` field (`/odoo/gantt-neo`); the
    action name is the breadcrumb label, `params` carry the project.
28. RTL: `scrollLeft` is 0 at the right edge and negative to the left in
    Chrome, Firefox and Safari. Dates inside RTL cells need
    `unicode-bidi: plaintext` or "30/09/2026 10:00" is reordered.
29. `browser_js` ready checks go over CDP: a DOM element is not truthy there.
    Use `!!document.querySelector(...)`.
30. Hoot `mockTimeZone("Europe/London")` gives a fixed offset, no DST. Test
    DST in Python (`CalendarIndex`) and only offsets in Hoot.
31. **OWL:** a template variable (`t-set`, `t-foreach … t-as`) must not have
    the name of a component getter: the scope is a child of the component,
    and assigning over a getter throws ("has only a getter") or reads null.
    The inspector's getters are `currentTask` / `currentLink` for that reason.
32. Hoot test files must not `export` anything ("error while registering
    suite"); shared helpers go under `static/tests/helpers/`.
33. `setPointerCapture` throws for synthetic pointer events (tests): wrap it.
34. Tours: `:contains()` works in triggers only, not in `querySelector`;
    hoot `edit` on `<input type=number>` fires no `change` until blur; a
    Ctrl + click needs a real `MouseEvent` with `ctrlKey`.
35. A button that removes itself (a conflict bar) takes the keyboard focus
    with it: put the focus back on the chart, or the next key goes nowhere.
36. `DateTimeInput` shows seconds unless given a `format` (`rounding` only
    changes the picker); take `localization.dateTimeFormat` without `:ss`.
37. Anything the browser scheduler reads must be sent unrounded: 83.33 %
    instead of 83.333 % moved a finish into the next day.
38. Never search `['|', ('a', 'in', ids), ('b', 'in', ids)]` with thousands of
    ids: PostgreSQL may plan it badly (30 s instead of 50 ms on 10k tasks /
    25k links, inside a transaction with fresh rows). Two searches on the
    indexed columns, then `|` the recordsets (`tk.gantt.link._tk_touching`).
39. A window action returned to the browser through an RPC (`orm.call`) needs
    `views`; a button gets them from `clean_action`, an RPC does not
    (`TypeError … reading 'map'` in `_preprocessAction`).
40. `_work_intervals_batch(resources=r)` uses the **resource's** time zone for
    attendances: a resource in another zone than its calendar works other
    hours. Compare both before sending time off as gaps.
41. In tests, `ir.actions.report._render_qweb_pdf` returns **HTML**, not a PDF,
    unless the context has `force_report_rendering=True`.
42. wkhtmltopdf (0.12.6, an old WebKit) draws an inline `<svg>` sized with
    `width: 100%; height: auto` as **nothing**, and a fixed-size one without
    its clip paths. An `<img src="data:image/svg+xml;base64,…">` is drawn
    right, as vectors. A string passed to QWeb `t-out` is escaped (`Markup`
    for markup, or better no markup at all).
43. `web.external_layout` puts the company address in the header; with a small
    `margin_top` it runs into the page. Use the paper format's defaults
    (52 mm), or `web.internal_layout` (one line) for a chart.
44. Odoo serves `/static/` files with `Cache-Control: max-age=604800`: a test
    page opened in your own browser keeps the old file for a week. Use a
    fresh profile (`--user-data-dir`) or a cache-busting query.
45. Canvas text is blurred on a transparent canvas, at a non-integer device
    pixel ratio (browser zoom), and at fractional positions: see 6.3,
    *Changed (Phase 6)*.
46. PostgreSQL 14 hashes `col = ANY(array)` in a `WHERE`, but not
    `NOT col = ANY(array)` nor `id = ANY(array)` inside an expression (`SET x =
    (id = ANY(...))`): each row scans the whole array — 1.3 s and 3 s on 25,000
    links. Join an `unnest()` of the values, or filter in Python.
47. PostgreSQL checks every foreign key again when a row **created in the same
    transaction** is updated (keys unchanged or not). If the planner statistics
    still describe a nearly empty table (an import, a copied project, the demo),
    the parent-task check scans the table for each row: 25 s instead of 0.1 s
    for 10,000 tasks. `ANALYZE` the table when `pg_class.reltuples` is below
    the number of rows about to change (`_tk_fresh_statistics`).
48. Updating the same rows several times in one transaction gets slower each
    time (the dead versions cannot be pruned before commit; every non-HOT
    update also inserts into all 19 indexes of `project_task`, a trigram one
    included). Write each row once per run.
49. In Odoo's test browser a view you leave stays in memory (Odoo's own list
    and kanban views too), so "the closed Gantt is freed" cannot be tested with
    a `WeakRef`. Test that nothing piles up instead: the sizes of the
    components' maps, sets and arrays, and the heap after `gc()`.
50. Odoo mirrors Bootstrap's physical margins (`ms-1`, `me-1`) for
    right-to-left languages with `rtlcss`; without it installed they stay on
    the wrong side and icons touch their labels. Restate them with logical
    properties (`margin-inline-start/end`) inside the component.
51. One English term used in two senses gets one translation: "Start" was the
    task's start and a text alignment ("Comienzo" for both in Spanish). Word
    each sense differently ("Text Start").
52. The browser's language and `document.documentElement.lang` are not the
    Odoo user's language: format dates and numbers with `user.lang`
    (`@web/core/user`), as Odoo's own fields do.
53. Odoo's demo data already has a user with the login `demo` (Marc Demo).
54. `odoo-bin -i X --test-tags /Y` runs the post-install tests of the modules
    installed in that run only: Y's tests do not run unless Y is installed (or
    updated with `-u`) too.
55. Hoot's `toBeCloseTo(expected, { digits })` takes an options object, not a
    number; `/web/tests?filter=@module` matches by prefix, so the core's filter
    `@tk_gantt_neo` also runs `@tk_gantt_neo_evm` tests.
56. Odoo stores a timesheet's cost as a **negative** `amount` on
    `account.analytic.line`; and actual cost must stop at the status date, or a
    timesheet logged the next morning lowers the CPI of today's report.
57. Core `project.task.create()` makes the creator an assignee when no
    `user_ids` is given, and stamps `date_assign` when `user_ids` is truthy —
    `[Command.clear()]` is truthy — which computes each task's elapsed working
    hours on the calendar (7 ms a task). Create imported tasks with
    `user_ids: []`.
58. Core computes `project.task.state` from `depend_on_ids.state`
    recursively: thousands of new "Blocked By" pairs in one chain, computed at
    once, overflow Python's recursion limit. Compute in dependency order, a few
    dozen tasks at a time (`_recompute_recordset(['state'])`).
59. Writing `depend_on_ids` task by task runs core's `_has_cycle` check, which
    walks the whole chain each time (O(n²): 51 s for 2,000 tasks). When the
    links already passed Gantt Master's loop check, fill the relation in one SQL
    insert and call `modified()`.
60. A leave (`resource.calendar.leaves`) left with no calendar and no resource
    is time off for the whole company: delete leaves before the calendar or
    resource they belong to (`ondelete` is `set null`).
61. `_()` finds the language from `self`/`env` in the calling frame: inside a
    lambda there is none (a warning, no translation). Bind `_ = self.env._`.
    And a translatable sentence must not be split by QWeb around numbers.
62. macOS empties `/private/tmp` on restart, and a crash can leave
    PostgreSQL's `postmaster.pid` naming a PID that a system process now owns:
    the server will not start until the stale lock is moved away.
63. A `Monetary` field rounds to its currency (cents): an AI call costs a
    fraction of a cent; keep per-call costs and per-token prices as `Float`.
64. Odoo transactions read a snapshot (repeatable read): a row committed by
    another cursor during the request is invisible to it. Log costs in their
    own cursor, but count the request's own earlier rounds in memory.
65. `fields.Datetime.now()` is the wall clock, `create_date` the transaction's
    start: within one transaction a record created later can carry an earlier
    `create_date` than a `now()` stored before it. Compare create dates.
66. `_()` with keyword values and `%%`: a message with a literal percent sign
    must write `%%` once it takes named values; and Odoo's `TransactionCase`
    does not wrap a second cursor: enter the registry's test mode in tests of
    code that opens one.
67. Backporting to 18: compare the two versions' fields on a database built
    with the same standard modules (`ir_model_fields`, 19 vs 18) instead of
    fixing one install error at a time; and check every JavaScript import
    (module and exported name) against the older sources. A method that only
    exists in 19 (`_resolve_copied_dependencies`) fails silently: the override
    is never called, only a behaviour test finds it.
68. On 18 a real PDF in a `TransactionCase` hangs: wkhtmltopdf fetches the
    report assets from the test server, whose bundles were generated in the
    test's uncommitted transaction. Put the registry in test mode
    (`registry.enter_test_mode(cr)`) for that test. In an `HttpCase` the
    browser's request holds the test cursor itself: render the PDF from the
    test after the browser is done.
69. Hoot prints "[HOOT] test suite succeeded" on 18 and "Test suite succeeded"
    on 19: a wrong `success_signal` waits for the whole timeout, then errors.
70. 18's term extractor differs from 19's: it reads `<option value>` and
    `t-attf-aria-label`, and misses `_t()` inside template literals and object
    arguments. Build an older version's templates from its own export plus the
    JavaScript terms of 19 (the web client still looks them up).
71. `-u one_module --test-tags /a,/b` runs only the post-install tests of the
    other modules: update every module of the suite for a full run.
72. macOS idle sleep freezes a long test run (browser and server alike): run
    matrices under `caffeinate -i`.
73. A browser test that cannot start Chrome in 10 s is *skipped*, and the run
    still reports "0 failed": count the tests and grep "skipped". Tag every
    `HttpCase` `post_install`, also the `-standard` ones.

---

## 15. Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| Canvas perf misses budget at 10k tasks | ~~High~~ Low | Spike done; p95 3.5 ms in Odoo at 10k/25k; `tk_gantt_perf` guards it |
| Deadline semantics confuse Enterprise users | Medium | `tk_deadline` in the bridge; notice on first use |
| CPM correctness disputed by a planner | High | Fixture corpus cross-checked against MS Project; float columns make the maths auditable |
| Two schedulers (native EE Gantt + ours) fight | Medium | Precommit re-apply for auto tasks only; documented |
| Two-way sync loops or drifts (links, assignees) | High | Context guard, install hook, tests for every direction |
| Odoo 20 breaks the client action | Medium | Renderer isolated behind `RenderTarget`; only the action shell touches Odoo web APIs |
| JS preview diverges from server | ~~Medium~~ Low | Shared fixture corpus (50/50 in JS); reconcile + amber flash; `TestPrediction` 100 % on demo data |
| Saves slow on very large projects (10k tasks: ~4 s) | Medium | The screen never waits (preview); edits batch while a save runs; bulk SQL build in Phase 7; `tk_gantt_perf` guards < 10 s |
| Levelling produces plans people dislike | Medium | Preview-only, never auto-apply |
| LLM cost surprises a customer | Medium | Budget engine in `tk_ai_core`, pre-call estimate |
| Thin market (competitor: 2 sales) | High | Business case is reuse in our verticals (construction first); price ladder |
| Scope creep into a full PM suite | High | Phase 6 is the ship line. Everything after is a separately priced addon. |

---

## 16. Positioning and pricing

**Name:** Gantt Master | TechKhedut
**Tagline:** *The scheduling engine Odoo Project never had.*

Lead the **core** listing with what the $189 core really contains:

1. Total float and free float on every task — screenshot of the columns.
2. Workload in hours against real working calendars, for people and
   equipment — side-by-side with a task-count heatmap.
3. Baselines with variance — "what moved since the plan was signed".

MS Project round-trip leads the **Exchange addon** and the **suite** listing,
not the core listing (v1.0 advertised it on the core, which doesn't ship it).

Themes, minimap and AI go **below the fold**. They're parity features; leading
with them puts you in a feature war you don't need to fight.

Store price $189 core, $349 suite ($455 à la carte). Undercut the competitor's
effective $233.61 for the Gantt + AI base at the entry point while charging
more for the full stack, and back it with a live demo they don't have.

Enterprise customers already have a native Gantt and Planning. For them the
pitch is CPM, float, baselines and MS Project exchange on top of the Gantt
they already use (same dates, via the bridge).

---

## 17. Architecture decision records

**ADR-001 — Dates.** Core: own `tk_start` / `tk_end`; `date_deadline` stays a
deadline and is never written. Enterprise bridge: `tk_start` / `tk_end`
related to `planned_date_begin` / `date_deadline` (same bars as native
Gantt), old deadlines copied to `tk_deadline`. Field names come from
`_tk_gantt_date_fields()`. *Why:* Community has no planned start field;
Enterprise already treats `date_deadline` as the planned end.

**ADR-002 — Dependencies.** `depend_on_ids` decides whether a dependency
exists; `tk.gantt.link` adds type and lag. One link per pair. Two-way sync,
install hook for existing pairs. *Why:* core "Blocked By", kanban badges and
the Enterprise Gantt must keep working, and edits made there must not be lost.

**ADR-003 — Assignments.** Keyed on `resource.resource`, synced with core
`user_ids` for people. *Why:* one assignee list, and construction needs
equipment and crews.

**ADR-004 — Concurrency.** Integer `tk_schedule_version` per task (bumped by
SQL on start/end/duration change) and `tk_payload_version` per project. *Why:*
`write_date` is the transaction start time and misses real conflicts; the
nightly float cron must not look like a user edit.

**ADR-005 — Progress.** `tk_actual_start`, `tk_actual_finish`, `tk_progress`
per task and `tk_status_date` per project; the engine splits done / started /
not started around the status date. *Why:* a scheduler that moves finished
work is not a scheduler, and EVM needs a status date.

**ADR-006 — No payload cache on the server.** Version check instead. *Why:*
`ormcache` is shared by all users and ignores record rules.

**ADR-007 — No Web Worker in v1.** *Why:* the drag cascade is small; a worker
cannot load Odoo modules; add one only on measured need.

**ADR-008 — Native scroll, sticky canvases, plain store.** The timeline is a
native scroll container with the full chart size; the canvases stay in a
sticky stage and paint what the scroll position shows. The store is plain
JS with a revision counter, not OWL reactive state. *Why:* native scrolling
gives scrollbars, inertia, keyboard and RTL for free; 10k tasks as reactive
proxies cost memory and time on every read in the paint loop. Components
re-render on the revision number only.

**ADR-009 — The browser predicts, the server decides.** Every edit is
applied at once in the browser by a port of the server engine run on the
same input, then saved; the server's answer replaces the guess. Undo is a
raw write of the values from before. *Why:* instant feedback without a
second source of truth: the server's rows always win, and a miss only costs
an amber flash. The shared fixture corpus and `TestPrediction` keep the two
engines together.


**ADR-010 — Levelling is a stored delay, not new dates.** A levelled task
gets `tk_level_start`, a lower bound the scheduler applies after the links
and before the constraints. *Why:* auto-scheduled dates are recomputed on
every change; writing levelled dates directly would be undone by the next
reschedule, and a constraint would hide why the task waits. A separate field
is visible, survives rescheduling, and *Clear Levelling* removes it in one go.

**ADR-011 — The browser draws the PDF; the server checks every element.** The
PDF, PNG and SVG come from the same display lists as the screen, written by
`SvgTarget`; the server never draws the chart again. *Why:* one drawing code
path means the print looks like the screen and needs no second renderer in
Python. The price is that the server receives markup from the browser and
hands it to wkhtmltopdf, which would fetch URLs or run what it finds. So
`clean_svg` parses it (lxml, no entities, no network, no DTD) and allows only
the elements, attributes and value shapes `SvgTarget` writes (shapes, text,
`translate`, numbered clip paths, colours, numbers); anything else — a script,
an image, a link, a style, an event handler, a `url()` other than `#cN`, an
entity — refuses the whole export. Size and page count are capped. Then each
page is base64-encoded into an `<img>` (pitfall 42), which also keeps any SVG
from running in the report page.

**ADR-014 — Earned value is computed, history is recorded.** PV, EV and AC are
computed whenever they are asked for, from the active cost baseline, today's %
complete and costs, at the project's status date; the snapshots only keep what
was true each week. PV spreads each task's budget over its baseline working
time on its own calendar (a straight line in working hours, not in days), EAC
is BAC / CPI (the "typical" estimate), and AC stops at the status date. *Why:*
the figures always match the plan on screen, nothing to keep in sync; but
progress and costs as they were last month cannot be computed again, so the
EV and AC curves of the S-curve need the weekly record. A calendar-aware PV
means a task over a holiday earns nothing that day, as it does in the
schedule.

**ADR-015 — Imports run twice: once to look, once to keep.** The preview of
an import runs exactly the code of the import — calendars, resources, the
project, its tasks and links, assignments, the baseline, then the scheduler —
inside a savepoint, compares the scheduled dates with the file's, and rolls
the savepoint back (then clears the caches, as Odoo's own test import does).
The import runs it again and keeps it; any error rolls it back and is kept on
the job. Every import creates a new project. *Why:* a separate "simulate"
code path would drift from the real one, and the dates only exist once Gantt
Neo's scheduler has run on the records: comparing them with MS Project's or
P6's is the check that matters to a planner. A live project is never touched,
so "rollback" is the savepoint before the import and Undo after it. *The
price:* a large file is imported twice (2,000 tasks: ~17 s each).

**ADR-016 — The model narrates, Gantt Master counts.** Every figure in an AI
report is computed by Gantt Master (KPIs, float, critical path, baseline variance,
workload, earned value, the Monte Carlo risk) and frozen with the report as
facts; tasks and people carry references (`[T12]`); the model writes only from
the facts, cites the references, and calls `gantt_neo_simulate` for what-ifs;
any reference not in the facts is removed before display. The cost goes through
one place (`tk.ai.client`): estimate, budget check (a hard stop before the
call), usage logged in its own transaction. *Why:* a schedule report is only
worth reading if its dates are the scheduler's; grounding is checkable, a
"don't invent numbers" instruction alone is not; and customers buy AI features
only when the bill cannot surprise them. *The price:* the report is as good as
the facts we hand over; questions outside them get "not known".

**ADR-017 — One tree per Odoo version, 19 is the source.** The 18.0 (and
later 17.0) suite is a copy of the 19.0 suite with a short, listed set of
changes (PROGRESS.md, *Backport 18.0*), not one code base full of version
checks. Where 18 lacks a 19 field the code relies on, the backport adds it
with 19's computation (`hours_per_week`) instead of rewriting the callers.
*Why:* Odoo's app store ships one branch per version; customers on 18 get code
that reads like Odoo 18; the list of changes is short enough to replay on the
next 19 fix. *The price:* a fix is made on 19 first, then carried to 18 (and
17) by hand, and each tree runs its own test matrix.

**ADR-012 — The scheduler's results are written in bulk SQL.** One run reads
the project's tasks and links in a few queries and writes every changed row in
one `UPDATE … FROM unnest(…)`: scheduled dates (and the native planned dates on
Enterprise), float and critical path, the schedule version, `write_date`; the
change log in one `INSERT`. Then `modified()` marks what depends on the dates
for recompute (assignment hours; Enterprise's allocated hours), as `write()`
would. Write access is still checked first, with the same message. *Why:* an
ORM `write()` per task cost ~10 ms (80 s for 10,000 tasks), and updating each
row two or three times per run made PostgreSQL slower at each pass (pitfall
48). The scheduler's dates are derived data, like the float since Phase 2. *The
price:* other modules' `write()` overrides do not run for the scheduler's own
moves (they still run for every edit a person makes); `_tk_apply` is the hook
to override.

**ADR-013 — Readable colours are the renderer's job.** Themes are records that
customers edit; a palette chosen for its looks can put pale text or pale bars
on a white background. The `Theme` class therefore moves text colours towards
the text colour until they reach 4.5:1 on every background they sit on, lines
and the focus ring until 3:1, picks the most readable colour for text on a
coloured cell, and gives pale bars and milestones an outline in a stronger
shade instead of changing their fill. *Why:* WCAG 2.2 AA for every theme,
without asking theme authors to compute contrast ratios, and without changing
the look of a light palette (the default Sky theme keeps its light blue and
yellow). High Contrast is AAA in its own data.
---

## Appendix A — Naming conventions

```
Module          tk_gantt_neo[_<addon>]
Display name    Gantt Master | TechKhedut
Models          tk.gantt.<entity>
Python files    tk_gantt_<entity>.py
Views XML ID    tk_gantt_neo_<model>_view_<type>
Actions         tk_gantt_neo_<model>_action
Menus           tk_gantt_neo_menu_<name>
Groups          tk_gantt_neo.group_gantt_<role>
Config params   tk_gantt_neo.<snake_case_key>
JS components   GanttNeo<PascalCase>
JS files        <snake_case>.js
CSS root class  .o_gantt_neo
CSS tokens      --gantt-neo-<token>
```

## Appendix B — Glossary

| Term | Meaning |
|---|---|
| CPM | Critical Path Method — forward/backward pass yielding early/late dates and float |
| Total float | Days a task can slip without moving the project finish |
| Free float | Days a task can slip without moving any successor |
| Driving link | The predecessor relationship that currently determines a task's early start |
| Lag / Lead | Delay (positive) or overlap (negative) applied to a dependency |
| ASAP / ALAP | Schedule as early / as late as the network allows |
| SNET / FNLT | Start No Earlier Than / Finish No Later Than date constraints |
| Baseline | Frozen snapshot of the plan used for variance measurement |
| PV / EV / AC | Planned Value / Earned Value / Actual Cost |
| SPI / CPI | Schedule and Cost Performance Index (EV/PV, EV/AC) |
| MSPDI | Microsoft Project Data Interchange — the .xml Project format |
| XER | Primavera P6 export format |
| Levelling | Shifting tasks so resource demand fits capacity |

---

*TechKhedut Inc. — Odoo Ready Partner · OCA Member*
*Rajkot · Dubai · Kigali · https://www.techkhedut.com*
