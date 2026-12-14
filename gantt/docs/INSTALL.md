# Installing Gantt Master

For: Odoo administrators. About 15 minutes, plus the time to review your first schedule.

## 1. Before you start

- **Odoo 19.0**, Community or Enterprise, on **Odoo.sh** or **on-premise**. Odoo Online (SaaS)
  cannot run custom apps.
- **Project** installed (Gantt Master installs it if it is not).
- **PDF export** needs `wkhtmltopdf` 0.12.6, the build Odoo itself recommends for its reports.
  Odoo.sh has it. On your own server, check with `wkhtmltopdf --version`.
- No extra Python packages.
- Take a **database backup**: Gantt Master adds fields to tasks and, on Enterprise, moves its dates
  into the Enterprise planned dates (step 4).

## 2. Put the modules in your addons path

You get two modules:

| Module | Install it on | What it is |
|---|---|---|
| `tk_gantt_neo` | Community and Enterprise | The app |
| `tk_gantt_neo_enterprise` | Enterprise only | A bridge: Gantt Master and the Enterprise Gantt share the same dates. Installs itself |

**Odoo.sh** — add both folders to your repository (at its root, or in the folder your branch uses
for custom addons), commit and push. Odoo.sh rebuilds the branch.

**On-premise** — copy both folders into a custom addons folder, list that folder in `addons_path`
(in `odoo.conf` or with `--addons-path`), and restart Odoo.

## 3. Install

1. Turn on developer mode (*Settings → Activate the developer mode*).
2. *Apps → Update Apps List*.
3. Search **Gantt Master**, click **Install**.

On Enterprise the bridge installs with it (it depends on Project Enterprise and installs itself).

To try it on a copy of your database with sample projects first, create a database with demo data:
Gantt Master then adds three projects (a construction tower, an ERP roll-out, a product launch) with
people, a crane, holidays, time off and a signed baseline.

## 4. What the installation does to your data

- Every **Blocked By** pair becomes a Finish-to-Start link; the two stay in sync from now on.
- Every **assignee** becomes a 100 % assignment on their resource; the two stay in sync.
- **Enterprise:** the Enterprise planned dates *are* Gantt Master's scheduled dates.
  - Tasks you already planned in the Enterprise Gantt keep their dates and become *manually
    scheduled*: the scheduler will not move them until you switch them to *Auto Scheduled*.
  - Enterprise uses the task **Deadline** field as the planned end, so the deadlines you had are
    copied into **Committed Deadline** first. Finishing after it shows as negative float.
- Nothing is rescheduled at install. A project is scheduled the first time something in it
  changes, or when you press **Reschedule**.

## 5. Give people access

*Settings → Users*, on each user, section **Gantt Master**:

| Group | Can |
|---|---|
| Viewer | Open the Gantt, the summary and the exports of the projects they can see |
| Planner | Edit the schedule, links and assignments; capture baselines |
| Administrator | Everything, plus reschedule and level projects, settings, themes, grid columns |

The administrator account is a Gantt Master Administrator from the start.

## 6. Set up your first project

1. On the project, set the **Scheduling Calendar** (else the company's working hours are used)
   and a **start date**.
2. Give people and equipment their own **working calendars** and record **time off** as usual in
   Odoo: the scheduler and the workload use them.
3. Open the project's **Gantt**. Press **Reschedule**, read the preview (which tasks move, the new
   finish, the critical tasks) and apply.
4. When the plan is agreed, **Export → Capture baseline…** to keep it for comparison.

Settings: *Gantt Master → Configuration → Settings* (automatic rescheduling, constraint handling,
critical float threshold, lag calendar, default theme, change-log retention…).

## 7. Languages

Gantt Master ships in English, Spanish, French, Arabic, Portuguese and German. Activate a language
in *Settings → Languages*; its translation is loaded with it. To load it again later (after an
update): *Settings → Translations → Load a Translation*, or update the module. Arabic is shown
right to left, the chart included.

## 8. PDF export troubleshooting

The PDF is printed by Odoo's report engine. If **Export → PDF** fails while other Odoo PDFs work,
update the module. If no Odoo PDF works:

- check `wkhtmltopdf --version` (0.12.6 "with patched qt");
- behind a reverse proxy or in Docker, set the system parameter `report.url` to an address the
  Odoo server can reach itself on (for example `http://localhost:8069`).

PNG, SVG and Excel exports do not use wkhtmltopdf.

## 9. Updates

Replace the module folders with the new version and update the module (*Apps → Gantt Master →
Upgrade*, or `-u tk_gantt_neo` on the command line). Data migrations run by themselves. Themes
you edited are left as you edited them.

## 10. Uninstalling

- **Community:** scheduled start and finish, links' type and lag, float, baselines, the change
  log and themes are Gantt Master's own data and are removed. *Blocked By*, deadlines, assignees
  and allocated time are Odoo's and stay.
- **Enterprise:** the planned dates stay in the Enterprise fields (they are Odoo's). The
  *Committed Deadline* goes with the bridge: copy it back into *Deadline* first if you need it.

Back up before you uninstall.
