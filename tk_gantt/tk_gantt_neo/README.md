# Gantt Master | TechKhedut

*The scheduling engine Odoo Project never had.*

Gantt Master adds a critical-path scheduler and a fast Gantt chart to Odoo Project (Odoo 18,
Community and Enterprise). Tasks get scheduled dates from their links, durations, constraints
and working calendars; you see their float, the critical path, the workload of people and
equipment in hours, and how the plan moved since you signed it off.

This file is for the people who install, configure and extend Gantt Master. End users start from
the **Gantt Master** menu.

---

## What it does

| Area | What you get |
|---|---|
| Scheduling | Critical path method on working calendars (time off and public holidays included). Links of the four types (FS, SS, FF, SF) with lag or lead in hours, days, weeks or % of the predecessor. Eight constraint types, deadlines, auto or manual scheduling per task. The whole project reschedules when something changes. |
| Analysis | Total float and free float on every task, critical path, negative float, the driving path of any task, a project summary (finish, slip, progress against plan, risks, next milestones). |
| Gantt chart | Canvas renderer for 10,000 tasks: zoom from hours to years, drag to move or resize, draw links, keyboard editing, undo / redo, conflict handling when two people edit the same task. Right-to-left languages. |
| Resources | Assignments of people and equipment with units; workload in hours against each resource's own calendar, net of time off and of their work in other projects; resource levelling with a preview; effort-driven durations. |
| Baselines | Capture the plan, see ghost bars and the variance in working days, task by task. |
| Earned value | Hourly and fixed costs, cost baselines, PV / EV / AC, SV / CV, SPI / CPI, EAC / ETC / VAC / TCPI, weekly snapshots and the S-curve. With Odoo Timesheets, the timesheets are the actual cost. |
| Exports | PDF (A3 / A4, paged, with the project's figures), PNG, SVG, Excel workbook (tasks, links, resources, baseline). |
| Audit | Every schedule change in a change log, per action: who, when, what, from the Gantt, a form or the scheduler. |
| Themes | Nine themes (Sky is the default), editable and extendable as records. All of them meet WCAG 2.2 AA; High Contrast meets AAA. |
| Languages | English, Spanish, French, Arabic, Portuguese, German. |

Odoo's own fields stay the source of truth: **Blocked By** dependencies, the **Deadline**, the
**Assignees** and **Allocated Time** are kept in sync both ways. On Enterprise, the bridge
module makes Gantt Master write the very same planned dates the native Gantt uses.

---

## Requirements

- Odoo 18.0, Community or Enterprise. Odoo.sh and on-premise. (Odoo Online does not run
  custom Python apps.)
- Python dependencies: none beyond Odoo's own (lxml, xlsxwriter).
- PDF export: `wkhtmltopdf` 0.12.6 (the version Odoo recommends for its reports).
- PostgreSQL as Odoo 18 requires it (developed and tested on 14).

## Install

Put `tk_gantt_neo` (and on Enterprise also `tk_gantt_neo_enterprise`) in your addons path,
update the apps list, install **Gantt Master**. The bridge installs itself when Project Enterprise
is present.

Coming from Microsoft Project or Primavera P6? Install **Gantt Master – MS Project & Primavera**
(`tk_gantt_neo_exchange`) to import your plans.

---

## Configuration

**Gantt Master → Configuration → Settings**

| Setting | Meaning | Default |
|---|---|---|
| Reschedule Automatically | Reschedule the project when a task, a link or a calendar changes | on |
| Honor Constraint Dates | On: a *Must start / finish on* or *… no later than* date holds even when the links would push the task later; the conflict shows as negative float (as in MS Project). Off: the links win | on |
| Critical Float (days) | Tasks with this much total float or less are critical | 0 |
| Lag Calendar | Which working time counts a lag: successor, predecessor, project or 24 hours | successor |
| Hours per Day / Days per Week | For tasks without a working calendar | 8 / 5 |
| Baselines per Project | How many baselines a project keeps (MS Project: Baseline and Baseline 1–10) | 11 |
| Undo Steps | Undo history in the Gantt | 100 |
| Keep Change Log (days) | 0 = forever | 0 |
| Default Theme | The theme new users see | Sky |

**Calendars.** A task uses its own calendar, else its project's (*Scheduling Calendar* on the
project), else the company's. People and equipment use their resource calendar and time off.

**Access rights** (*Settings → Users → Gantt Master*):

| Group | Can |
|---|---|
| Viewer | Open the Gantt, the summary and the exports of projects they can see |
| Planner | Edit the schedule, links, assignments; capture baselines |
| Administrator | Everything, plus levelling, settings, themes and grid columns |

Viewer includes Project / User. At install the administrator gets **Administrator**; give the
other groups to your users.

**Themes, grid columns, saved views** are records under *Configuration*: edit a theme's colour
tokens or add your own theme; choose which columns the grid offers. Whatever colours you pick,
the chart keeps text readable (4.5:1) and lines visible (3:1): it adjusts colours that are too
close to the background and outlines pale bars.

---

## Using it

- **Gantt Master → Gantt**, or the **Gantt** button on a project.
- Keyboard: arrows select and move tasks, Shift + arrows change the duration, `L` links, Enter
  opens the details, Delete removes a link, `T` goes to today, `+` / `-` zoom, Ctrl + F finds a
  task, Ctrl + Z / Ctrl + Shift + Z undo and redo.
- Toolbar: zoom levels and Fit; Critical Path, Links, Baseline, Float, Workload and Driving Path;
  the Unscheduled inbox, the Summary and the task Details panels; Reschedule and Level (for
  administrators); the Export menu with baselines.

The browser shows the result of an edit at once (its own scheduler); the server saves it,
reschedules the project and corrects the screen if it saw something the browser did not.

---

## Earned value

### Setting it up

1. **Hourly costs.** On each resource (*Settings → Technical → Resources*, or the equipment's
   form): **Hourly Cost**. With Odoo Timesheets, an employee's *Hourly Cost* (HR) is used when the
   resource has none. An assignment can carry its own rate (*Hourly Cost* on the assignment).
2. **Fixed costs.** On a task, *Schedule* tab, section *Cost*: **Fixed Cost** for materials,
   subcontracts, equipment hire. It is spread over the task like its work.
3. **The budget.** Capture a baseline of type **Schedule + Cost** (project form or the Gantt's
   export menu). Its tasks' costs are the budget (BAC). Make it the active baseline.
4. **Progress and spending.** Keep each task's *% Complete* up to date; record costs outside
   timesheets in **Other Actual Cost**. Set the project's **Status Date** when you report (else
   today counts).
5. Read the result on the project, tab **Earned Value**, or in the Gantt's **Summary** panel
   (card *Earned value*, link *S-curve*).

Every week a scheduled action records each project's figures (*Gantt Master → Schedule → Earned
Value*); planners can record them at any time (*Record Earned Value Now*). The snapshots draw the
earned value and actual cost curves of the S-curve: progress and costs as they were cannot be
computed again later.

Timesheets are optional: Gantt Master does not install them. When Odoo Timesheets is installed,
the timesheets' cost counts as actual cost and the employee's hourly cost as the rate, with
nothing to set up.

### The figures

| Figure | Definition |
|---|---|
| BAC | Budget at completion: the cost of all tasks in the cost baseline |
| PV | Planned value at the status date: each task's budget spread over its baseline working time on its calendar (milestones: at their date) |
| EV | Earned value: each task's budget × its % complete (finished: 100 %) |
| AC | Actual cost by the status date: timesheets (with Odoo Timesheets) + other actual costs |
| SV, CV | EV − PV, EV − AC (negative: behind schedule, over budget) |
| SPI, CPI | EV / PV, EV / AC (below 1: behind, over budget) |
| EAC, ETC, VAC | BAC / CPI (BAC before any cost), EAC − AC, BAC − EAC |
| TCPI | (BAC − EV) / (BAC − AC): the cost efficiency the remaining work needs |

The arithmetic is in `models/engine/evm.py` (plain Python, unit-tested against hand-computed
numbers).

### Access and grid columns

| Group | Can |
|---|---|
| Gantt Master Viewer | See costs, figures, S-curve and snapshots of the projects they can see |
| Gantt Master Planner | Record a snapshot |
| Gantt Master Administrator | Delete snapshots |

Cost fields are hidden from users without Gantt Master rights. *Gantt Master → Configuration → Grid
Columns* lists *Planned Cost*, *Actual Cost*, *Earned Value*, *Cost Variance* and *Fixed Cost*
(hidden by default): make them visible to see them in the Gantt.

---

## Scale

Measured on 10,000 tasks and 25,000 links (Apple M-series, PostgreSQL 14):

| Operation | Time |
|---|---|
| Open the Gantt (data for the screen) | ~0.8 s |
| Schedule the whole network (engine only) | ~0.35 s |
| Save one edit, reschedule, answer the screen | ~1 s |
| First schedule of an imported plan (every task gets dates) | ~7 s |
| An edit that moves every task | ~6 s |
| Draw a frame while panning or zooming (p95) | ~3 ms |

The scheduler writes its results in bulk SQL (dates, float, critical path, schedule versions,
change log), then lets Odoo recompute what depends on them. Other modules' `write()` overrides do
not run for the scheduler's own moves; your edits go through `write()` as usual (see
*Extending*).

---

## Extending

- **Fields.** `_tk_gantt_date_fields()`, `_tk_gantt_version_fields()`, `_tk_gantt_logged_fields()`
  and `_tk_gantt_log_aliases()` on `project.task` say where the schedule lives; the Enterprise
  bridge overrides them. Override them in your own bridge rather than hard-coding field names.
- **Scheduler output.** `tk.gantt.scheduler._tk_apply()` writes a run's results. Override it (call
  `super()`) to react to the scheduler's moves, for example to sync an external system.
- **KPIs.** `tk.gantt.kpi._tk_kpis(project)` returns the summary figures as a plain dict (the
  earned value under `evm`).
- **Costs.** `tk.gantt.assignment._tk_hourly_rates()` gives the rate of each assignment,
  `project.task._tk_planned_costs()` the planned cost of each task. `tk.gantt.evm._tk_actual_costs(tasks,
  until)` and `_tk_actual_cost_series(project, tasks, moments)` say where actual costs come from
  (timesheets override both; a purchase or expense bridge would too); `tk.gantt.evm._tk_measure(project)`
  returns every earned value figure as a dict.
- **RPC.** The screen talks to `tk.gantt.payload` (`gantt_neo_payload`, `gantt_neo_write`),
  `tk.gantt.kpi` and `tk.gantt.export`; all check access rights and record rules.

## Tests

```bash
# all tests (Python, browser unit tests, tours), Community; the timesheet tests run when the
# database has Odoo Timesheets (hr_timesheet), and are skipped otherwise
./odoo-bin -d DB --addons-path=addons,PATH -u tk_gantt_neo --test-tags /tk_gantt_neo --stop-after-init
# Enterprise: add the bridge
./odoo-bin -d DB --addons-path=addons,enterprise,PATH -u tk_gantt_neo,tk_gantt_neo_enterprise \
  --test-tags /tk_gantt_neo,/tk_gantt_neo_enterprise --stop-after-init
# performance budgets (10,000 tasks; a few minutes)
./odoo-bin -d DB --addons-path=addons,PATH --test-tags tk_gantt_perf --stop-after-init
```

## Support

TechKhedut Inc. — <https://www.techkhedut.com>. License: OPL-1.
