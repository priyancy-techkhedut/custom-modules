# Gantt Master – MS Project & Primavera | TechKhedut

Bring plans from MS Project and Primavera P6 into Gantt Master (Odoo 19, Community and
Enterprise), and send them back to MS Project. Milestones go to Outlook, Google and Apple
calendars.

Requires **Gantt Master** (`tk_gantt_neo`).

## Import a plan

*Gantt Master → Schedule → Import & Export → New*, or *Import MS Project / Primavera…* in the
Gantt's export menu (Gantt Master administrators who may create projects).

1. **Upload** the file and say which time zone its dates are in.
   * MS Project: *File → Save As → XML Format* (every version since 2002). Binary `.mpp`
     files are not read: save them as XML.
   * Primavera P6: *File → Export → Primavera PM (XER)*. A file with several projects:
     pick the one to import.
2. **Map**
   * each calendar of the file to one of your working times, or let the import create it
     (its working week and its days off);
   * each resource to a user (matched by e-mail, then by name), to one of your resources,
     to a new resource (person or equipment), or leave it out. Materials and cost
     resources are left out by default: they are not planned in working time.
3. **Preview.** The whole import runs, the scheduler included, and is rolled back. The
   result shows what the import creates, how many tasks get the same dates in Gantt Master
   as in the file, the tasks that move (shift in working days), and what did not come
   across as is.
4. **Import.** A new project is created, all or nothing: an error rolls everything back
   and the job keeps the message. **Undo Import** deletes the project, and the working
   times and resources the import created that nothing else uses.

### What comes across

| | MS Project XML | Primavera XER |
|---|---|---|
| Outline | Summary tasks (outline levels) | WBS elements become summary tasks; empty ones are left out |
| Tasks | Duration and its unit, milestones, manual tasks, effort driven | Activities: original duration, finish and start milestones |
| Links | FS / SS / FF / SF, lag in its unit, elapsed lags, % lags, links on summary tasks | FS / SS / FF / SF with lag; one link per task pair (the largest lag stays, the others are noted) |
| Constraints | All eight, deadline | Primary constraint (mandatory ones become Must Start / Finish On) |
| Progress | % complete, actual start and finish, status date | Duration % complete (so the remaining duration stays), actual dates, data date as status date |
| Calendars | Working week, days off, shorter days; resource days off | Working week, days off, shorter days |
| Resources | Work resources, rates (with Earned Value), e-mail | Labour and equipment, rates |
| Baseline | Baseline 0: start, finish, duration, work, cost | — |

Noted and left out: recurring calendar exceptions (add those days off by hand), working
weeks that change during the year, extra working days, inactive and external tasks,
links to other projects, secondary constraints, assignments on summary tasks. Elapsed
task durations become the working time between their dates.

Gantt Master schedules the imported plan with its own engine, like MS Project and P6:
unfinished work does not start before the status date (P6's data date), links on summary
tasks reach their sub-tasks.

## Export

From the Gantt's export menu (every Gantt Master user, for the projects they see):

* **MS Project (XML)**: tasks and outline, durations, links with lags, constraints,
  deadlines, progress, calendars with their days off, resources with their own days off,
  assignments, the active baseline. Open it in MS Project with *File → Open*.
* **Milestones (iCal)**: the project's milestones as all-day events.

**Milestone calendar feed.** On the project form (*Settings* tab), a Gantt Master
administrator can publish the milestones at a secret address to subscribe to in a
calendar app; the events follow the schedule. *New Address* replaces it, *Stop
Publishing* removes it. Anyone with the address sees the milestone names and dates.

Every import and export is listed in *Import & Export*.

## Round trip

The tests import an MS Project file, export the project and compare both files task by
task (dates within a minute, links with their lags, calendars and their days off,
assignments, baseline): the only differences are what the import leaves out on purpose.
The dates of the two sample files (`tests/fixtures`) are worked out by hand with MS
Project's and P6's rules, and the import finds every one.

## Extending

* `models/formats/`: plain Python, no Odoo. `mspdi.read()` / `write()`, `xer.read()`,
  `ical.write()`, `compare.compare()` on a neutral `Plan`.
* `tk.gantt.exchange.job._tk_create(plan)`: the records of an import;
  `_tk_task_values()` the values of one task.
* `tk.gantt.exchange._tk_plan(project)`: a project as a `Plan`, for another writer.

## Tests

```bash
./odoo-bin -d DB --addons-path=addons,PATH -i tk_gantt_neo_exchange --test-tags /tk_gantt_neo_exchange --stop-after-init
# 2,000 tasks: preview and import timed
./odoo-bin -d DB --addons-path=addons,PATH --test-tags tk_gantt_perf/tk_gantt_neo_exchange --stop-after-init
```

TechKhedut Inc. — <https://www.techkhedut.com>. License: OPL-1.
