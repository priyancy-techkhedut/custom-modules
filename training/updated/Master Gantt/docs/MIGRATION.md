# Moving your plans to Gantt Master

For: project managers and Odoo administrators who already plan somewhere else. Pick your
starting point below. Whatever the source, finish with [After the move](#after-the-move).

## From the Odoo Enterprise Gantt

Nothing to move. With the Enterprise bridge, Gantt Master's scheduled dates *are* the planned dates
of the Enterprise Gantt, and **Blocked By** becomes Gantt Master links at install. Your existing
plans stay where they are: they are marked *manually scheduled*, so the scheduler does not move
them. Switch a task (or select them all in the list view) to **Auto Scheduled** when you want the
scheduler to place it from its links.

## From Odoo Project without a Gantt

Also nothing to move: dependencies (**Blocked By**), deadlines, assignees and allocated time are
read as they are. Add durations and links where you have none (in the Gantt, or in the task list
with the Gantt Master columns), press **Reschedule** and review the preview.

## From another Gantt app for Odoo

Many Gantt apps keep their dates and links in fields of their own, which Odoo and Gantt Master do
not know. Move them once with Odoo's standard export and import:

1. In the other app's task list, **export** (Action → Export) the task, its project, its start
   and finish, its duration if it has one, and its dependencies.
2. **Tasks:** in *Project → Tasks*, list view, *Favorites → Import records*. Match the columns
   to the Gantt Master fields (table below). Choose *Update* on the existing tasks (match on the
   task ID from your export), not *Create*.
3. **Links:** in *Gantt Master → Schedule → Dependencies*, import a file with one row per link:
   *Predecessor*, *Successor*, *Type*, *Lag*, *Lag Unit* (table below).
4. Uninstall the other app once you have checked the result (keep a backup).

If the other app already used Odoo's **Blocked By** for dependencies, skip step 3: Gantt Master has
them already.

## From Microsoft Project, Primavera or a spreadsheet

A direct MS Project (XML) and Primavera (XER) importer is planned as a separate add-on. Until
then, use Excel:

1. From MS Project: *File → Save As → Excel Workbook*, with the task name, WBS, outline level,
   duration, start, finish and constraint. Export the links to a second sheet with predecessor,
   successor, type and lag.
2. Create the project in Odoo and import the tasks into it (*Project → Tasks → Favorites →
   Import records*). To keep the outline, import summary tasks first, then their sub-tasks with
   the **Parent Task** column.
3. Import the links into *Gantt Master → Schedule → Dependencies*.

Gantt Master's own **Export → Excel** has the same columns: export a project to see the layout it
expects.

## Field names for imports

**Tasks** (*project.task*)

| Column in Odoo | What to put in it |
|---|---|
| Title | The task name |
| Project | The project name |
| Parent Task | The summary task it belongs to (empty at the top level) |
| Scheduled Start / Scheduled Finish | Dates and times, in the importing user's time zone |
| Duration / Duration Unit | A number and *Hours*, *Days* or *Weeks* (working time) |
| Schedule Mode | *Auto Scheduled* (placed by its links) or *Manually Scheduled* (stays where you put it) |
| Constraint / Constraint Date | *As Soon As Possible*, *Start No Earlier Than*… and its date |
| Deadline (*Committed Deadline* on Enterprise) | The promised date: finishing later shows as negative float |
| Schedule Milestone | Yes for zero-duration events |
| % Complete | 0 to 100 |

**Links** (*Gantt Master → Schedule → Dependencies*)

| Column | What to put in it |
|---|---|
| Predecessor / Successor | The two tasks (by name, or by ID for duplicates) |
| Type | *Finish to Start*, *Start to Start*, *Finish to Finish* or *Start to Finish* |
| Lag / Lag Unit | A number (negative for a lead) and *Hours*, *Days*, *Weeks* or *% of Predecessor Duration* |

## After the move

1. On the project: set the **Scheduling Calendar** and the **start date**.
2. Check people's and equipment's calendars and time off (Odoo *Employees* / *Resources*).
3. Open the **Gantt**, press **Reschedule**, read the preview: tasks that move, the new finish,
   the critical path. Apply.
4. Compare with your old plan. Differences usually come from calendars (holidays, half days),
   lags counted in working versus elapsed time (*Lag Counts* on each link), or constraints.
5. **Export → Capture baseline…**: the plan as agreed. From now on the summary and the variance
   show what moved since.
