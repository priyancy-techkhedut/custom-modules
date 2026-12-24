# Gantt Master — Complete User Guide (Odoo 19)

TechKhedut · last updated 2 October 2026 · shared version (with comments): <https://claude.ai/code/artifact/92dbe7fc-28cc-47ad-8bac-abb3e96db2de>

## 1. About this guide

This guide explains every feature of Gantt Master for Odoo 19: what it does, what triggers it, and a worked example you can repeat on the demo database. It is written for planners, project managers, administrators and testers.

Each feature section follows the same pattern: **What it is**, **How it is triggered** (the user action or the automatic event), **Example** (steps on the demo data and the result you should see).

### The modules

| Module | What it adds | Installed how |
| --- | --- | --- |
| Gantt Master (`tk_gantt_neo`) | The scheduling engine, the Gantt chart, workload, levelling, baselines, earned value (budgets, cost baselines, SPI, CPI, estimate at completion, S-curve), summary and exports. With Odoo *Timesheets* installed, actual cost also comes from the timesheets | Install it from Apps; needs Project (Timesheets is optional) |
| Gantt Master – Enterprise Bridge (`tk_gantt_neo_enterprise`) | One set of planned dates shared with the Odoo Enterprise Gantt | Installs by itself when Gantt Master and Project Enterprise are both present |
| Gantt Master – MS Project & Primavera (`tk_gantt_neo_exchange`) | Import from MS Project and Primavera P6, export to MS Project, calendar feeds | Add-on, installed on purpose |
| Gantt Master – AI Planner (`tk_gantt_neo_ai`) | AI status reports, risk analysis, delay narratives, what-if questions; its own AI setup: providers and keys, prices, monthly budgets, usage log | Add-on, installed on purpose; needs only Gantt Master |

### The demo database used in the examples

Open `http://127.0.0.1:8099`, database `19_gantt_neo_p5`. Every demo user's password is the same as the login.

| Login | Person | Gantt Master role |
| --- | --- | --- |
| `admin` | Mitchell Admin | Administrator |
| `gantt.manager` | Aarav Shah | Administrator |
| `gantt.planner` | Diya Patel | Planner |
| `gantt.kabir` | Kabir Mehta | Planner |
| `gantt.rohan` | Rohan Desai | Planner |
| `gantt.viewer` | Meera Joshi | Viewer |

The demo holds three projects with 117 tasks and 92 links:

- **Riverside Office Tower**: construction on a Monday–Saturday site calendar, with a tower crane as a resource. Most examples use this project.
- **ERP Rollout – Phase 2** and **Product Launch Q1**: office projects on a Monday–Friday calendar.
- A public holiday and three days of time off for Kabir Mehta, so calendars and workload have something to show.

The demo plan is built relative to the day the module was installed, so your dates differ from the dates in this guide. The relationships between tasks stay the same.

## 2. Roles and access rights

Gantt Master has three roles, each including the one before it. A user with none of them cannot open the Gantt at all.

| What you can do | Viewer | Planner | Administrator |
| --- | --- | --- | --- |
| Open the Gantt, the summary, the workload; export PDF, PNG, SVG, Excel | Yes | Yes | Yes |
| Move tasks, change dates, durations, progress, constraints | No | Yes | Yes |
| Add, change and remove links and assignments | No | Yes | Yes |
| Capture baselines, make one active | No | Yes | Yes |
| See the Change Log and the History in the details panel | No | Yes | Yes |
| Ask the AI (it has a cost) | No | Yes | Yes |
| Reschedule and Level Resources | No | No | Yes |
| Delete baselines and AI reports | No | No | Yes |
| Themes, Grid Columns, Saved Views of others; Settings (also needs Odoo Settings rights) | No | No | Yes |
| Import MS Project / Primavera files, publish a milestone calendar | No | No | Yes |

Viewer includes the Project *User* right. Odoo's normal project rules still apply: you only see tasks and projects you could see in Project, and a link is visible only when both of its tasks are.

**How to assign a role.** *Settings → Users →* open the user → in the access rights, find **Gantt Master** (Services section) and pick *Viewer*, *Planner* or *Administrator*. The *admin* user is an Administrator from the start.

**Example.** Log in as `gantt.viewer` (Meera Joshi) and open the tower's Gantt: the bars have no handles and the details panel cannot be edited. Pressing ← scrolls the chart instead of moving the task. Log in as `gantt.planner` (Diya Patel): the same bar can be dragged, but the **Reschedule** and **Level** buttons are missing, because they are for Administrators.

| Message | Trigger |
| --- | --- |
| “You need Gantt Master access (Viewer or more) to open the Gantt.” | A user without any Gantt Master role opens the Gantt or an export |
| “You need Gantt Master Planner rights to change the schedule.” | A viewer's change reaches the server |
| “You cannot open this project in Gantt Master.” | The project is not visible to the user |

## 3. Opening Gantt Master and the screen

Open a project and click **Gantt** at the top of the form, or use the menu **Gantt Master → Gantt** and pick the project in the switcher at the top left.

### 3.1 Where things are

| Place | What is there |
| --- | --- |
| Project form, header | **Gantt** (Viewer), **Capture Baseline** (Planner), **Reschedule** and **Level Resources** (Administrator); smart button **Baselines** |
| Project form, *Settings* tab, group *Scheduling (Gantt Master)* | **Scheduling Calendar**, **Status Date**, **Deadlines Drive Float**, **Active Baseline** |
| Task form, tab **Schedule** | Dates, Constraint, Progress, Analysis (float, critical), Predecessors, Successors, Resources |
| Menu **Gantt Master** | Gantt · Schedule (Dependencies, Assignments, Baselines) · Change Log (Planner) · Configuration (Administrator: Themes, Grid Columns, Saved Views; Settings also needs Odoo Settings rights). Schedule also holds Earned Value; the add-ons add Schedule → Import & Export and AI Reports |

### 3.2 The toolbar, left to right

| Control | What it does |
| --- | --- |
| Project switcher | Changes the project shown |
| Undo (Ctrl+Z), Redo (Ctrl+Shift+Z), Link (L) | Editing (Link is for planners); see section 5 |
| “Saving…” / “Saved” | Whether your last change reached the server |
| Hours, Days, **Weeks** (default), Months, Quarters, Years | The time scale |
| Zoom out / Zoom in | ×1.5 per step (also − and +); Ctrl + mouse wheel zooms smoothly |
| Today, Fit | Scroll to today; show the whole project |
| Critical Path and Links (both on by default), Baseline, Float, Workload, Driving Path | Display toggles; see sections 6, 7 and 8 |
| Expand all / Collapse all | The outline of summary tasks |
| Find a task… (Ctrl+F) | Enter jumps to the next match, Escape clears |
| Unscheduled tasks (count), Project summary, Task details (Enter) | The side panels |
| Theme | The colours of the chart |
| Reschedule, Level | Administrators only; sections 4.9 and 7.3 |
| AI | With the AI Planner, planners and administrators; section 15 |
| Export | PDF (A3), PDF (A4), Image (PNG), Vector (SVG), Excel; with the Exchange add-on MS Project (XML), Milestones (iCal) and Import MS Project / Primavera… (administrators); then Capture baseline… (planners) and Baseline variance |
| Reload | Loads the plan again from the server |

The screen has the **grid** (task table) on the left and the **chart** on the right, with a splitter between them. The **Workload** panel opens under the chart; the **summary**, **details** and **unscheduled** panels open on the right.

### 3.3 Saved views

**How it is triggered.** Automatically, about 0.8 seconds after you change the zoom, a toggle, the theme, the grid or column widths, the workload height or collapsed rows; the date you scrolled to is stored with the next save or when you leave. Each user has one saved view per project, created the first time they change something there. Driving Path is not saved.

**Example.** As Diya, switch to *Months*, turn on *Float* and collapse *Pre-Construction*. Close the browser and open the tower again: it opens on Months, Float on, Pre-Construction collapsed. Meera's view of the same project is unchanged.

### 3.4 Grid columns, themes and settings

- **Grid columns** (*Configuration → Grid Columns*, Administrator): 22 columns ship (27 with Earned Value); WBS, Task, Start, Finish, Duration, % Complete, Assignees and Total Float are shown by default. Tick *Visible by Default* to show more for everyone. Column widths are dragged in the grid and saved per user.
- **Themes** (*Configuration → Themes*): nine themes ship: Sky (default), Light, Dark, High Contrast, Ocean, Forest, Sunset, Slate and Construction Site. All meet WCAG 2.2 AA; High Contrast meets AAA. **Make Default** on a theme sets it for everyone; each user can still pick another in the toolbar.
- **Settings** (*Configuration → Settings*, needs Odoo Settings rights):

| Setting | Default | Effect |
| --- | --- | --- |
| Critical Path (Critical Float, days) | 0 | Tasks with this much total float or less are critical |
| Reschedule Automatically | On | Off: nothing moves until an administrator presses Reschedule |
| Honor Constraint Dates | On | On: a Must or No Later Than date wins over links and the conflict shows as negative float. Off: links win |
| Lag Calendar | Successor Calendar | Which calendar counts working-time lags: successor, predecessor, project or 24-hour |
| Working Time Without a Calendar | 8 h a day, 5 days a week | Converts days and weeks when no calendar applies |
| Baselines per Project | 11 | The maximum number of baselines a project keeps |
| Default Theme | Sky | The theme for users who have not picked one |
| Keep Change Log | 0 (forever) | Days to keep schedule changes; older entries are purged nightly |

*Undo Steps* also appears in Settings, but the Gantt always keeps 100 steps whatever its value.

## 4. Scheduling: what moves tasks, and when

Gantt Master computes every task's dates from its duration, its links, its constraints and its working calendar (critical path method). You change the inputs; the scheduler moves the dates.

### 4.1 How a reschedule runs

- It runs **once, just before your change is saved**, in the same request: when the form or the Gantt says “Saved”, the plan is already up to date. It is not a background job.
- It schedules the **whole project**, then the other projects that hold successors of the tasks that moved.
- Every date it moves is logged in the Change Log with source *Scheduler*.
- It writes as you. If it must move a task you are not allowed to edit, your change is refused: “Gantt Master needs to move “Task” (Project), but you are not allowed to edit it. Ask a project manager to reschedule.”
- With **Reschedule Automatically** off (Settings), nothing moves, not even with levelling's Apply or Clear Levelling, until an administrator presses **Reschedule** (4.9).

```mermaid
flowchart TD
    A["You save a change"] --> B{"A schedule input?"}
    B -- no --> X["Saved; nothing moves"]
    B -- yes --> C{"Reschedule Automatically on?"}
    C -- no --> Y["Saved; dates wait for the Reschedule button (admin)"]
    C -- yes --> D["Scheduler recomputes the project and linked projects"]
    D --> E{"Allowed to edit every task it moves?"}
    E -- no --> Z["Refused: nothing is saved"]
    E -- yes --> F["Saved and shown in the Gantt; moves logged as Scheduler"]
```

Only the bottom path moves dates, and it does so inside your save; each exit on the right is a case where nothing more moves.

### 4.2 What triggers a reschedule

| You change… | Reschedules? | Example on the demo tower |
| --- | --- | --- |
| A task's start, finish, duration or duration unit | Yes | Add one day to Roof structure's duration: it is critical, so every task after it moves one working day and Practical completion finishes one day later |
| Schedule mode, constraint or constraint date, % complete, actual start or finish, Locked, levelling delay | Yes | Give Roof structure “Start No Earlier Than” a week later: the roof and everything after it move |
| Task calendar, milestone flag, parent task, project, archived, state (done, cancelled), deadline, *Blocked By* | Yes | Mark Ground beams done: it is fixed at its dates and no longer counts as critical |
| Creating or deleting a task | Yes | Delete a task: its successors no longer wait for it |
| Creating, editing or deleting a link (type, lag, lag unit, lag counting) | Yes, both projects of the link | Change Concrete pour L3 → Roof structure from FS +3 d to FS +5 d: Roof structure and everything after it start two working days later |
| The project's Scheduling Calendar, Status Date, Start Date, Deadlines Drive Float or company | Yes | Move the Status Date one week ahead: tasks not started cannot start before it |
| Working hours of a calendar (attendances, time zone, two-week mode, flexible hours) | Yes, every project using that calendar | Make the site calendar Monday–Friday: every tower task gets longer in calendar days |
| A public holiday (time off with no resource) | Yes, every project on that calendar | Add a holiday next Tuesday on *Construction Site (Mon–Sat)*: tasks running over that day finish one working day later |
| A person's time off | **No** | Kabir's three days off change his capacity in the workload, not task dates |
| Assignments: adding a person, units, hourly cost | **No**, except on Effort Driven tasks | Add Rohan to Formwork L1: nothing moves. Tick *Effort driven* first: the task gets shorter |
| Name, stage, tags, description (assignees count as assignments, above) | **No** |  |
| Settings, capturing a baseline | **No**; they apply at the next reschedule |  |
| Levelling *Apply* or *Clear Levelling* | Yes, at once | Section 7.3 |

A nightly job also recomputes float and the critical path of every project; it never moves dates (section 16).

### 4.3 Auto and manual scheduling

**Schedule Mode** is *Auto Scheduled* (default) or *Manually Scheduled*.

- **Auto:** the scheduler places the task as early as its links, constraints and calendar allow.
- **Manual:** a task with both dates keeps them; its successors still follow it. A manual task missing a date is scheduled like an auto task.
- **Locked:** “Excluded from auto-reschedule and levelling”. The task keeps its dates and cannot be edited in the Gantt.

**Typing a start on an auto task** (form, drag or details panel) does four things: it adds the constraint **Start No Earlier Than** on that date (unless you set a constraint in the same change), it clears any levelling delay, it keeps the duration and moves the finish with it. Typing a finish changes the duration instead. A finish before the start is refused.

**Example.** Drag Formwork L3 three days to the right. Its details now show *Start No Earlier Than* on the new date. Links can still push it later, but it will not start earlier unless you set the constraint back to *As Soon As Possible*.

### 4.4 Link types

| Type | Meaning | Demo example |
| --- | --- | --- |
| FS Finish to Start (default) | The successor starts after the predecessor finishes | Concrete pour L3 → Roof structure, FS +3 days |
| SS Start to Start | The successor starts after the predecessor starts | Bulk excavation → Dewatering, SS +2 days |
| FF Finish to Finish | The successor finishes after the predecessor finishes | Dewatering → Pile driving, FF |
| SF Start to Finish | The successor finishes after the predecessor starts | Go-live → Legacy system shutdown (ERP), SF +1 day |

Links are refused when they would make a loop (“This link would create a loop: A → B → A”), link a task to itself or to its own parent, duplicate an existing pair, or join tasks of different companies. A link to a summary task applies to its sub-tasks.

**Cross-project links** are flagged *Cross-Project*. The other project's task is read as fixed and never moved by your project; when your task moves, the other project is rescheduled after yours.

**Odoo's Blocked By.** Gantt Master links and the task's *Blocked By* field stay in sync. Adding a predecessor in *Blocked By* creates an FS link with no lag; removing it deletes the link, whatever its type.

### 4.5 Lag and lead

- **Lag** delays the successor; a negative lag (a **lead**) overlaps it. Demo: Pile driving → Pile caps is FS −2 days, so Pile caps starts two days before pile driving ends.
- **Lag Unit:** Hours, Days (default), Weeks or *% of Predecessor Duration*. Days and weeks use the hours per day and per week of the lag calendar.
- **Lag Counts:** *Working Time* (default) or *Elapsed Time* (24/7, weekends and holidays included). Demo: Concrete pour L1 → Formwork L2 is FS +7 days elapsed: concrete cures on Sundays too.
- Which calendar counts a working-time lag is set in Settings → *Lag Calendar* (the successor's by default).

### 4.6 Constraints

| Constraint | Effect | Demo example |
| --- | --- | --- |
| As Soon As Possible (default) | No date; earliest the links allow | Most tasks |
| As Late As Possible | As late as possible without delaying a successor (auto tasks only) |  |
| Start No Earlier Than | Never starts before the date; links may push it later | Environmental clearance; Go-live (ERP) |
| Finish No Earlier Than | Never finishes before the date |  |
| Start No Later Than | Pulls the task back to start by the date |  |
| Finish No Later Than | Pulls the task back to finish by the date | Foundation inspection |
| Must Start On | Pins the start | Final load (ERP); Launch day |
| Must Finish On | Pins the finish |  |

Every constraint except the first two needs a **Constraint Date** (“Task “X”: the constraint “Start No Earlier Than” needs a constraint date.”). Switching back to ASAP or ALAP clears the date.

With **Honor Constraint Dates** on (default, as in MS Project), Must and No Later Than dates win over links; when a link cannot be met, the path into that task gets **negative float**. With it off, links win and Must constraints act as “no earlier than”.

**Example.** In the demo, Formwork L1 has *Start No Earlier Than* two working days late (the crane arrives late). Everything after it is two days later, Practical completion misses its deadline and shows −2 days of float. Set Formwork L1 back to *As Soon As Possible*: the float returns to 0 and the deadline is met.

### 4.7 Deadlines, milestones, summaries and progress

- **Deadline** never moves a task. With the project option **Deadlines Drive Float** (on by default) it caps the task's late finish, so missing it shows as negative float. Whatever that option says, a task finishing after its deadline is flagged *Late* (finish after deadline).
- **Schedule Milestone** forces the duration to 0. It is a schedule event, not an Odoo project milestone. Demo: Practical completion, Foundation inspection, Go-live.
- **Summary tasks** (tasks with sub-tasks) start at their earliest child and finish at their latest. Their float is the smallest of their children's, they are critical if any child is, and their % complete is the duration-weighted average of their leaves when *Progress From* is *Rolled up from Sub-tasks*.
- **Done tasks** (state Done, or an Actual Finish) are fixed at their actual or planned dates, have no float and are never critical.
- **Started tasks** (Actual Start set, not done) keep their actual start. Their remaining work, (100 − % complete) of the duration, resumes at the latest of: when the work done would end, the predecessors, and the **Status Date**. % complete alone does not make a task started.
- **Auto-scheduled tasks not started never begin before the project's Status Date (an honoured Must or No Later Than date can pull one earlier).**
- Cancelled and archived tasks are ignored.

### 4.8 Calendars, holidays and time off

A task works on the first of: its own **Task Calendar** → the project's **Scheduling Calendar** → the company's working time. People's calendars are not used for task dates; they set capacity in the workload and levelling. With no calendar at all, time is 24/7 and days are converted with *Working Time Without a Calendar*.

- **Public holiday** (time off with no resource): moves tasks on that calendar. Demo: *Public Holiday* on both calendars in the tower's third week.
- **A person's time off**: never moves tasks; reduces their capacity. Demo: *Kabir – Time Off*, three days in week 4.
- **Task calendar override.** Demo: Building permit submission and Environmental clearance use the *Office (Mon–Fri)* calendar inside the tower project, which uses *Construction Site (Mon–Sat)*.

### 4.9 Reschedule with a preview

**How it is triggered.** An administrator clicks **Reschedule** (toolbar or project). It works even when automatic rescheduling is off.

The window *Reschedule ‹project›* lets you change the **Status Date**, then lists the tasks that move, with Start Now, New Start, New Finish, **Moves (days)**, Total Float (d) and Critical, plus the finish before and after. Messages: “The schedule is up to date: nothing moves.”, “N task(s) move. The project finish moves by N working day(s).”, “N task(s) have negative float: a constraint or a deadline cannot be met.” Buttons: **Apply** (also saves the status date), **Preview Again**, **Discard**. Result: “Riverside Office Tower rescheduled — N task(s) moved.”

### 4.10 Scheduling messages

| Message | Cause |
| --- | --- |
| “Gantt Master cannot schedule ‹project›: the dependencies form a loop (…).” | A loop through a summary task: a link on a summary applies to all its sub-tasks |
| “Gantt Master cannot schedule ‹project›: The working calendar has no working time after ‹date›.” | No working time found within about 4 years: a calendar without working hours |
| “Task “X”: the scheduled finish is before the scheduled start.” | A typed finish before the start |
| “The duration cannot be negative.” / “The % complete must be between 0 and 100.” | Invalid values |

## 5. Editing in the Gantt

Planners edit with the mouse, the keyboard or the details panel. The chart shows the result at once (the browser predicts the new schedule); the server's answer then replaces the prediction.

### 5.1 With the mouse

| Action | How |
| --- | --- |
| Move a task | Drag the bar (“Drag to move”). Dragging one bar of a multi-selection moves them all |
| Change the start or finish | Drag the left or right end of the bar (6 px handles, 9 px on the selected bar) |
| Change % complete | Drag the progress handle; steps of 5 % |
| Link two tasks | Drag the round handle onto another bar: dropped on its first half makes FS, on its second half FF |
| Open the task form | Double-click a bar or a row |
| Pan / zoom | Space + drag; Ctrl (Cmd) + mouse wheel zooms at the pointer |
| Cancel a drag | Escape |

Drags snap to 15 minutes when a day is 200 px wide or more (Hours zoom), to the hour from 40 px, otherwise to whole days; then to working time.

### 5.2 With the keyboard

| Key | Action |
| --- | --- |
| ↑ / ↓ (Shift to extend) | Select rows |
| ← / → | Move the selected tasks one working day (one hour when a day is 200 px or wider); mirrored in Arabic |
| Shift + ← / → | Change the finish |
| Enter | Open the details panel on the task's name |
| L | Link mode: choose the successor with ↑ / ↓, Enter creates an FS link, Escape cancels |
| Delete / Backspace | Remove the selected link |
| Ctrl+Z / Ctrl+Shift+Z or Ctrl+Y | Undo / redo |
| Ctrl+F | Find a task |
| + / − | Zoom in / out |
| T | Today |
| Escape | Clear the selection |

**Example.** Select Roof structure, press → twice: it moves two working days (the site calendar skips Sundays), gets *Start No Earlier Than*, and every later task follows. Press Ctrl+Z twice: everything returns.

### 5.3 The details panel

Open it with **Task details** or Enter. For a task it shows badges (Critical, Negative float, Late, Done, Started, Locked, Unscheduled) and Mode, Start, Finish, Duration and unit, % Complete, Constraint and date, Deadline, Total float; then **Resources** (“Add a person or equipment…”, Units %, *Effort driven*), **Predecessors** and **Successors** (type and lag per row), **History** (the last 6 changes, planners) and **Open the task**.

For a link it shows Type, Lag and unit, *Counts* (Working time / Elapsed time), *Driving* (“Yes: it sets the successor's start” or “No”) and **Remove the link**.

### 5.4 What can be edited

| Task | Allowed in the Gantt |
| --- | --- |
| Summary task | Links only (its dates come from its sub-tasks) |
| Done task | Links only on the chart; the details panel still edits its name, deadline, resources and links |
| Locked task | Nothing on the chart; the details panel still edits its name, deadline, resources and links |
| Started task | Finish and progress; not the start |
| Milestone | Move and link; no finish handle, no progress |
| Unscheduled task | Schedule it or link it |
| Any task, as a Viewer | Nothing |

### 5.5 Unscheduled tasks

Tasks without dates wait in the **Unscheduled** panel (“Drag a task onto the chart, or schedule it today.”). Drag one onto the chart, or press **Schedule today**: it starts at the latest of now, the project start and the status date, with a duration of 1 in its own unit if it had none. An auto task also gets *Start No Earlier Than*. When every task has dates the panel says “Every task has dates.”

### 5.6 Undo and redo

The Gantt keeps 100 steps per project. Repeating the same change on the same task within 0.4 s (holding an arrow key) counts as one step. An undo is saved like any other change. Switching project clears the history.

### 5.7 Two people editing the same plan

**How it is triggered.** You save a change to tasks that someone else changed since you opened the plan.

A bar appears: “Aarav Shah changed 3 of these tasks since you opened the plan. Your change was not saved yet.” (“Someone” when the name is unknown). Choose **Reload** to drop your change and see theirs, or **Keep mine** to save yours over theirs. If something you changed was deleted meanwhile: “Some of what you changed was deleted meanwhile. Your change was not saved.”, with Reload only. Nothing can be edited while the bar is shown.

**Example.** Open the tower as Diya in one browser and as Aarav in another. Aarav moves Rebar L2. Diya, without reloading, moves Rebar L2 too: Diya sees the conflict bar.

### 5.8 When the prediction differs

The browser runs the same scheduler as the server (whole project up to 3,000 tasks; above that it moves successors only). If the server's dates differ by more than a minute, the affected bars flash amber for 1.6 seconds. When someone else changed the project meanwhile, the plan reloads after your save.

### 5.9 Editing messages

| Message | Cause |
| --- | --- |
| “A task cannot depend on itself.” | In link mode (L), the task itself chosen as successor (a link dropped on its own bar is ignored) |
| “These two tasks are already linked.” | The pair (in either direction) already has a link |
| “This link would create a loop.” / “…through a summary task.” | The new link closes a loop |
| “A task cannot be linked to its own parent task.” | Link between a task and its summary |
| “Select the predecessor first.” | L pressed with no task selected (read out by screen readers) |
| “The change was not saved” + the server's reason | The server refused the change; the plan reloads |
| “No task matches “xyz”.” | Find found nothing (read out by screen readers) |

## 6. Critical path, float and driving path

Float says how much a task can slip; the critical path is the chain of tasks with no float left. Both update on every reschedule, at once in the browser's preview, and every night (section 16).

| Figure | Definition in Gantt Master |
| --- | --- |
| Total float | Signed working time the task can slip without moving the project finish (or a deadline it must meet). Shown in days: hours ÷ the calendar's hours per day |
| Free float | Working time the task can slip without moving any successor; never more than total float and never below 0 |
| Critical | Total float ≤ the *Critical Float* setting (0 days by default). There is no separate near-critical setting |
| Negative float | Total float below 0: a constraint or deadline cannot be met. Red outline on the bar, “Negative float” badge, bold red float in the details |
| Driving link | The link that sets the successor's earliest start. Ties are all driving; a link is not driving when a constraint or a levelling delay sets the date instead |
| Project finish | The latest finish of any task |

Done tasks have no float and are never critical. Summary tasks show the smallest float of their sub-tasks.

### 6.1 Worked example

A plan of four tasks on a Monday–Friday calendar, 8 hours a day: A (2 days) → B (3 days) → C (1 day), and D (1 day) with no links.

| Task | Start | Finish | Total float | Free float | Critical |
| --- | --- | --- | --- | --- | --- |
| A | Day 1 | Day 2 | 0 d | 0 d | Yes |
| B | Day 3 | Day 5 | 0 d | 0 d | Yes |
| C | Day 6 | Day 6 | 0 d | 0 d | Yes |
| D | Day 1 | Day 1 | 5 d | 5 d | No |

Lengthen D to 3 days: nothing else moves and its float drops to 3 days. Lengthen B to 5 days: C and the project finish move 2 days and D's float grows to 7 days.

### 6.2 Negative float on the demo

Practical completion has a deadline. Formwork L1 is held two working days late by *Start No Earlier Than* (the crane arrives late), so the critical chain from Formwork L1 to Practical completion shows **−2.0 days** of float, red outlines, and the summary counts them under *with negative float*.

### 6.3 On the chart

- **Critical Path** toggle: critical bars are red.
- **Float** toggle: a thin line from each bar's finish to its late finish.
- The deadline is a small triangle above the bar, red when the task finishes after it.
- Dashed lines mark the project start and finish and the status date; a solid line marks today.
- Manually scheduled bars are drawn 75 % opaque with a muted outline.

### 6.4 Driving path

**How it is triggered.** Select a task, then turn on **Driving Path**. Gantt Master follows the driving links back from that task and outlines the chain that sets its date.

**Example.** Select the milestone Practical completion and turn on Driving Path: the chain back to Formwork L1 is outlined. It stops there because Formwork L1's date comes from its constraint, not from a link. The link panel of any outlined link says *Driving: Yes*.

## 7. Resources, workload and levelling

Gantt Master plans people and equipment in hours against their own working calendars, and can make tasks wait until their resources are free.

### 7.1 Assignments

**What it is.** A resource (a person or a piece of equipment such as *Tower Crane TC-1*) on a task, with **Units (%)** (100 by default), **Planned Hours** and an optional **Hourly Cost**.

- Planned Hours = Units % × the working hours of the task on its calendar, holidays excluded. Example: Kabir at 100 % on a 10-day task at 8 h a day = 80 h; at 50 % = 40 h.
- Assigning a person also adds them to Odoo's task **Assignees**, and the other way round. At install, existing assignees became 100 % assignments.
- Assign in the details panel (“Add a person or equipment…”), the task form (*Schedule* tab, Resources) or *Gantt Master → Schedule → Assignments*.
- Assignments never move dates, except on **Effort Driven** tasks: the work stays fixed, so more people or more units make the task shorter. Example: an effort-driven 4-day task with one person at 100 %; add a second person at 100 % and it becomes 2 days, and its successors move up.

| Message | Cause |
| --- | --- |
| “This resource is already assigned to the task.” | The same resource twice on one task |
| “Units must be greater than 0 %.” | Units of 0 or less |
| “X belongs to another company than the task Y.” | Resource and task in different companies |

### 7.2 The Workload panel

**How it is triggered.** Turn on **Workload** in the toolbar. One row per resource assigned in the plan, people first.

- **Capacity** = the resource's own calendar minus holidays and their time off. **Demand** = Units % × the task's working time, plus their work in other projects.
- Cells follow the zoom: days at Hours, Days and Weeks; weeks at Months and Quarters; months at Years. Green up to full, red above; hours are printed when the cell is wide enough.
- A red **+N h** badge on a row: hours over capacity in the whole plan (“Over-allocated by N h in this plan”).
- Hover a cell: Available, Planned, Load %, Other projects and up to 6 tasks.
- Click a person: their tasks are outlined on the chart (“Kabir Mehta: N task(s) outlined on the chart.”). Click again to clear.
- Drag the panel's edge to resize it.

**Example.** Open the workload on the tower at *Months* zoom (one cell per week) and click **Kabir Mehta**. In week 4 (Thursday to Saturday) his available hours are three days lower because of his time off, while no task moved; work planned on those days shows as over-allocation. Commissioning needs Kabir at 100 % and Diya at 50 %; Diya works the office calendar, so she stays over-allocated there.

### 7.3 Levelling

**What it is.** Levelling makes tasks wait until their people and equipment are free. It never splits a task and never changes durations.

**How it is triggered.** An administrator clicks **Level** (toolbar) or **Level Resources** (project). It always opens on a preview.

1. Choose **Only Within Float** to delay tasks only as far as their float allows (the finish never moves), then press Preview Again.
2. Read the preview: the banner says how many tasks wait, how far the finish moves, how many tasks lose all their float and which over-allocations remain; one line per task with its **Outcome**, Start Without Levelling, Start, Waits (days), Total Float.
3. Press **Apply**, **Preview Again**, **Clear Levelling** or **Discard**.

| Outcome | Meaning |
| --- | --- |
| Waits for its resources | It now starts later, when its resources are free |
| Over-allocates on its own | It needs more than the resource has (for example 200 % units, or work on a day the person never works); waiting does not help |
| Held by a constraint | A constraint stops it from moving |
| Would delay the project | Blocked by *Only Within Float* |
| No room found | It would have to wait more than 3 years |

**Order.** Higher Odoo task priority (star) first, then less float, earlier start, longer duration.

**What it moves.** Only auto-scheduled tasks that are not done, not started, not manual or locked, and have assignments and a duration. Work in other projects is counted but not moved. It compares whole days, not hours.

**What it changes.** Each waiting task gets a **Levelling Delay Until** date that later reschedules keep. Moving the task by hand removes its delay; **Clear Levelling** removes all of them. Results: “Riverside Office Tower levelled — N task(s) wait for their resources.”, “No task needs to wait: nobody is over-allocated.”, “Levelling cleared.”

**Example.** Level the tower without *Only Within Float*. Tasks of over-allocated people wait until they are free, and the preview shows how many working days the finish slips. Diya's over-allocation on Commissioning stays: levelling lists it under Over-allocations Left instead of solving it, because her office calendar does not match the site calendar.

## 8. Baselines, variance and the change log

A baseline freezes the plan you agreed; variance shows how far each task has moved since; the change log records who moved what.

### 8.1 Capturing a baseline

**How it is triggered.** A planner clicks **Capture Baseline** on the project, or **Export → Capture baseline…** in the Gantt. Capturing never moves a task.

| Field | Meaning |
| --- | --- |
| Name | Default “Baseline YYYY-MM-DD” |
| Keep | *Schedule (dates and durations)* or *Full (with effort and cost)*. On the baseline record these read *Schedule Only* and *Schedule + Cost*. Earned Value needs *Full* |
| Make It the Active Baseline | On by default |

Press **Capture**: “Baseline captured — Sign-off: N task(s) frozen.” Each task's start, finish, duration, effort and % complete are stored, and its cost for a Full baseline.

- A project has **one active baseline** at a time; make another active with **Make Active Baseline** on its form.
- A project keeps at most 11 baselines (Settings): “Riverside Office Tower already has 11 baselines (the limit is 11). Delete an old one first.”
- Only administrators delete baselines.

### 8.2 Variance

- **Baseline** toggle in the toolbar: a thin ghost bar under each task shows where the active baseline had it.
- **Export → Baseline variance** opens *Variance: ‹baseline›*, one line per task: Baseline Start and Finish, Current Start and Finish, **Start Variance (d)** and **Finish Variance (d)** in working days on the task's calendar. Positive = later than the baseline; late rows red, early rows green. With no active baseline it opens the Baselines list instead.
- The summary's **Finish** card compares the project finish with the baseline's finish (section 9).

**Example.** The demo's *Contract Baseline* was captured before the crane delay. Open *Baseline variance*: Formwork L1, Roof structure and Practical completion show **+2.0** days of finish variance (shown as 2.00), and the summary says “2 working days late”.

### 8.3 Change log

**What is logged.** Every change to a task's start, finish, duration and unit, schedule mode, constraint and date, % complete, actual dates, Locked and levelling delay; and every link added, changed or removed (field *Dependency*). One Gantt save shares one **Batch**.

| Source | Meaning |
| --- | --- |
| Gantt | A change made in the Gantt |
| Form / List | A change in a task form or list |
| Scheduler | A date the scheduler or levelling moved |
| Import | Created by an MS Project / Primavera import |
| Core Sync | A link created or removed through *Blocked By* |
| System | Other automatic changes |

**Where.** Menu **Gantt Master → Change Log** (planners): When, User, Project, Task Name, Changed, Before, After, Source; filters *Date Changes*, *Dependencies*, *Today*; group by Project, User or Batch. The details panel's **History** shows a task's last 6 changes. The task name is kept after the task is deleted.

**Append-only.** Nobody can create, edit or delete an entry by hand (“The Gantt change log is an audit trail: entries cannot be changed.”). Only the nightly purge removes entries older than *Keep Change Log*, which is 0 (keep forever) by default.

**Example.** As Diya, drag Formwork L3 two days later. The change log shows one batch: Diya, Gantt, *Scheduled Start* and *Scheduled Finish* before and after, plus *Constraint* changed from *As Soon As Possible* to *Start No Earlier Than*, and Constraint Date; then, in a batch of their own, rows with source *Scheduler* for every successor that moved.

## 9. Summary panel and KPIs

The **Project summary** panel shows the project's health in four cards (Finish, Progress, Tasks, Risks) and two lists shown when not empty (Next milestones, Over-allocated from now), computed on demand from the plan. Every figure counts leaf tasks only (not summaries), without cancelled tasks, at the project's **Status Date** (or now when it is empty).

| Card | Figure | Definition |
| --- | --- | --- |
| Finish | Date + “N working days late / early”, “on the baseline” or “No active baseline” | Latest finish of the dated tasks; slip = working days between the active baseline's finish and today's planned finish |
| Progress | Done % and “Planned X % · on pace (index)” or “behind (index)” | Done % = % complete weighted by duration (done tasks count 100 %). Planned % = how much should be done by the status date according to the baseline dates (the current dates when there is no baseline). Index = done ÷ planned: 0.98 or more is *on pace*; below 0.9 shows red |
| Tasks | “D / T done”, “N under way”, “M unscheduled” | Under way = actual start set or % complete above 0 |
| Risks | critical, with negative float, past their deadline, overdue | Open tasks only. *Past their deadline* = planned finish after the deadline. *Overdue* = planned finish before the status date and not done |
| Next milestones | Up to 5 open milestones by date | A red “−N d” badge when the milestone has negative float; click to select it |
| Over-allocated from now | Up to 5 people or equipment with “+N h” | Hours over capacity from the status date to the finish, 0.5 h or more; click to open the workload on that person |

When the project has an active *Schedule + Cost* baseline, a fifth card, after Risks, shows SPI, CPI and the estimate at completion (section 12).

**When it changes.** Each time the panel is opened or the plan reloads after a change. A changed Status Date changes Planned %, Overdue and Over-allocated from now.

**Worked example.** Six tasks, one done and two under way. Progress 50.4 % against 49.4 % planned gives an index of 1.02: *on pace*. One task finishes after its deadline (*past their deadline*: 1) and one should have finished before the status date but is not done (*overdue*: 1). The welder is booked 16 h more than he can work: *Over-allocated from now* shows “Welder +16 h”.

**Demo.** On the tower the Finish card reads “2 working days late” against *Contract Baseline*, Risks counts the tasks with negative float from the crane delay, and Practical completion appears under Next milestones with a red “−2 d”.

The PDF export repeats some of them: status date, finish, against baseline, progress, critical tasks and late / overdue (section 10).

## 10. Exports, themes and languages

Anyone with Viewer rights can export what they can see from the **Export** menu. (Rescheduling with a preview is in section 4.9.)

### 10.1 Export formats

| Format | What you get | File name |
| --- | --- | --- |
| PDF (A3) / PDF (A4) | Landscape pages with your company header, the project title, one line of figures (Status date, Finish, Against baseline, Progress, Critical tasks, Late / overdue; with a cost baseline also SPI / CPI and Estimate at completion), then the task table and chart split over pages: 59 rows per A3 page, 38 per A4 page | `Riverside_Office_Tower_2026-10-02.pdf` |
| Image (PNG) | The whole plan with the task table, 2,400 px wide | `Riverside_Office_Tower.png` |
| Vector (SVG) | The whole plan with the task table, as a vector drawing | `Riverside_Office_Tower.svg` |
| Excel | Sheets *Tasks* (WBS, task, dates, duration, % complete, total and free float, critical, mode, constraint, deadline, assignees), *Links*, *Resources*, *Baseline* | `Riverside_Office_Tower_2026-10-02.xlsx` |

The PDF prints what the toolbar shows: critical path, baseline ghost bars, float lines and links appear only when their toggle is on. Collapsed summary tasks print collapsed.

**Limits.** At most 600 rows in PDF, PNG and SVG (Excel has every row) (“The first 600 rows are exported: collapse the outline to export the rest.”) and 100 PDF pages. For security the server accepts only the shapes the chart itself draws: scripts, links, images and external references are refused (“The chart to print …”). A failed export shows “The export failed”.

**Example.** On the tower turn on Baseline and Float, then *Export → PDF (A3)*: one or two A3 pages with the figures line, ghost bars under every task and float lines after the bars.

### 10.2 Themes

Pick a theme in the toolbar's theme list; it is saved in your view. Administrators change the default (*Make Default*) and the colours of each theme (*Configuration → Themes*, one token per colour). Gantt Master keeps text readable whatever colours you choose.

### 10.3 Languages and right to left

Gantt Master ships in English, Spanish, French, Arabic, Portuguese and German. It follows each user's Odoo language: dates and numbers are formatted in that language. In Arabic the whole screen mirrors: the table moves to the right, time runs right to left, ← and → are swapped, and the PDF mirrors too. There is no direction switch; set the user's language to Arabic to see it.

## 11. Odoo Enterprise and Odoo Timesheets

Both work by themselves once the Odoo app is present; there is nothing to configure.

### 11.1 Enterprise bridge

**When it installs.** Gantt Master and Odoo's *Project Enterprise* are both installed.

**What changes.**

- Gantt Master's **Scheduled Start** and **Scheduled Finish** become Odoo Enterprise's planned dates (`planned_date_begin` and `date_deadline`). The native Odoo Gantt and Gantt Master draw the same bars.
- Because Enterprise uses `date_deadline` as the planned end, the promise to the customer moves to a new field, **Committed Deadline** (“The date promised to the customer. Finishing later shows as negative float.”), shown on the task form after Scheduled Finish. It drives float like *Deadline* does on Community.
- Moving a bar in the native Odoo Gantt counts as a Gantt Master change: it is logged, it reschedules, and on an auto task it adds *Start No Earlier Than*.

**At install.**

1. Tasks already planned in the Enterprise Gantt (planned dates, no Gantt Master dates) become **Manually Scheduled**, so nothing moves on its own until you switch them to *Auto Scheduled*.
2. Each task's existing deadline is copied into Committed Deadline.
3. Gantt Master's dates are moved into the Enterprise fields. A row whose start would fall after its end is left as it was and counted in the server log.

**Example.** On an Enterprise database open *Project → Riverside Office Tower → Gantt* (Odoo's own Gantt) and drag Roof structure two days: open Gantt Master, the bar is in the new place, its successors have moved, and the Change Log shows the move.

**Uninstalling the bridge** keeps the dates in the Enterprise fields; Committed Deadline is removed with it.

### 11.2 Timesheets

**When it applies.** Odoo *Timesheets* is installed. Gantt Master does not need it and does not install it; the timesheet part of earned value is built in and switches on by itself.

**What changes.**

- **Actual Cost** = the cost of the timesheets on the task (hours × the employee's hourly cost, as Odoo computes it) + **Other Actual Cost** typed on the task. For the project's earned value (AC) only timesheets dated up to the Status Date count; the task's own Actual Cost counts all of them.
- The S-curve's *Actual cost* line follows the timesheet dates week by week, from the start of the plan.
- The hourly rate for planned cost is taken from the assignment, else the resource, else the employee's *Hourly Cost*.

It does **not** set % complete from hours spent (planned for a later version).

**Example.** An employee costs 40 an hour and logs 8 h, 8 h and 4 h on a task; the task also has 100 of Other Actual Cost. The task's Actual Cost = 20 h × 40 + 100 = 900. For earned value at a status date, only the timesheets dated up to that date count.

## 12. Earned Value

Earned value compares three amounts at the project's Status Date: the work that should be done (PV), the work actually done (EV) and what it cost (AC). From them come the schedule and cost indices and the estimate at completion.

### 12.1 Setting it up

1. **Rates.** Give people and equipment an **Hourly Cost** on the resource form, or on an assignment (optional *Hourly Cost* column in the task's Resources). The assignment's rate wins over the resource's; with Odoo Timesheets the employee's hourly cost is the last fallback.
2. **Fixed costs.** On a task, *Schedule* tab, section *Cost*: **Fixed Cost** (materials, subcontracts; spread over the task like its work) and **Other Actual Cost**. The same section shows the computed Planned Cost, Actual Cost, Earned Value and Cost Variance (red below 0).
3. **Cost baseline.** Capture a baseline with *Keep: Full (with effort and cost)* (type *Schedule + Cost*) and make it active. Planned cost = planned hours × rate + fixed cost; the baseline's total cost is the **BAC** (budget at completion).
4. **Status Date** on the project (*Settings* tab, *Scheduling (Gantt Master)*). Empty means now.

Without an active *Schedule + Cost* baseline the project shows: “Earned value needs an active baseline with costs: capture one of type Schedule + Cost.”

### 12.2 The figures

| Figure | Meaning |
| --- | --- |
| BAC | Budget at completion: total cost of the active cost baseline |
| PV | Planned value: the budget of the work the baseline planned by the status date (each task's budget × the share of its baseline working time already past) |
| EV | Earned value: each task's budget × its % complete (done tasks count 100 %) |
| AC | Actual cost up to the status date |
| SV, CV | Schedule and cost variance |
| SPI, CPI | Schedule and cost performance index; 1 = on plan |
| EAC, ETC, VAC | Estimate at completion, estimate to complete, variance at completion |
| TCPI | The cost efficiency needed on the remaining work to finish on budget |

```math
SV = EV - PV \qquad CV = EV - AC \qquad SPI = \frac{EV}{PV} \qquad CPI = \frac{EV}{AC}
```

```math
EAC = \frac{BAC}{CPI} \qquad ETC = EAC - AC \qquad VAC = BAC - EAC \qquad TCPI = \frac{BAC - EV}{BAC - AC}
```

Cancelled tasks are left out. With no actual cost yet, CPI is empty and EAC = BAC.

**Worked example.** BAC 5,960; at the status date PV 3,000, EV 2,500, AC 3,000.

| Figure | Calculation | Result |
| --- | --- | --- |
| SV | 2,500 − 3,000 | −500 (behind) |
| CV | 2,500 − 3,000 | −500 (over cost) |
| SPI | 2,500 ÷ 3,000 | 0.833 |
| CPI | 2,500 ÷ 3,000 | 0.833 |
| EAC | 5,960 ÷ 0.833 | 7,152 |
| ETC | 7,152 − 3,000 | 4,152 |
| VAC | 5,960 − 7,152 | −1,192 |
| TCPI | (5,960 − 2,500) ÷ (5,960 − 3,000) | 1.169 |

### 12.3 Where you see it

- **Project form, tab *Earned Value***: the S-curve, then *Value* (BAC, PV, EV, AC), *Performance* (SV, CV, SPI, CPI) and *Forecast* (EAC, ETC, VAC, TCPI).
- **S-curve**: Planned value (blue), Earned value (green), Actual cost (pink), a dashed Forecast to the EAC, the BAC line and the status date (dashed amber). Weekly labels up to two months, monthly beyond.
- **Gantt summary panel**: an *Earned value* card “SPI 0.94 · CPI 0.91”, “EAC … · budget …” and an **S-curve** link. Indices of 1 or more are fine, from 0.9 a warning, below 0.9 red (the card turns red when CPI is below 0.9).
- **PDF export**: *SPI / CPI* and *Estimate at completion (budget …)* in the figures line.
- **Grid columns** (hidden by default): Planned Cost, Actual Cost, Earned Value, Cost Variance, Fixed Cost.
- **Gantt Master → Schedule → Earned Value**: the snapshot history per project; SPI and CPI red below 0.9, orange below 1; filters *Behind Schedule* (SPI < 1) and *Over Budget* (CPI < 1); graph of PV, EV and AC by week; pivot by month.

### 12.4 Snapshots: what records the history

A snapshot stores every figure at a status date, one per project per status date; taking it again at the same status date updates it (so with a status date that never moves, the weekly run keeps updating one point). Snapshots are created:

1. **Every week** by the scheduled action *Gantt Master: Earned Value Snapshots*, for every project with an active *Schedule + Cost* baseline;
2. by a planner with **Record Earned Value Now** on the *Earned Value* tab (“Earned value recorded for ‹status date›.”);
3. by the demo data, which rebuilds weekly history for the demo projects.

EV before the first snapshot is unknown, so the earned-value line starts there; with Odoo Timesheets the actual-cost line starts at the beginning of the plan.

**Demo.** The tower is behind and over budget: SPI about 0.94, CPI about 0.91, an estimate at completion around 746,000 against a budget around 681,000. Exact figures depend on the install day.

## 13. MS Project & Primavera add-on

The Exchange add-on imports plans from MS Project (XML) and Primavera P6 (XER) into a new Gantt Master project, exports plans to MS Project, and publishes milestones as calendars.

### 13.1 Where to find it

- **Gantt Master → Schedule → Import & Export** (administrators): the import jobs.
- Gantt toolbar **Export**: **MS Project (XML)**, **Milestones (iCal)** (everyone who can export) and **Import MS Project / Primavera…** (administrators).

Importing needs Gantt Master *Administrator* and the right to create projects (Project *Administrator*).

### 13.2 Importing a plan

**How it is triggered.** *Import MS Project / Primavera…* opens **Import a Plan**. The status bar shows Upload → Mapping → Preview → Done.

```mermaid
flowchart LR
    U["1 Upload and read<br/>reads tasks, links, people"] --> M["2 Mapping<br/>calendars and resources"]
    M --> P["3 Preview<br/>full run, nothing saved"]
    P -- "change the mapping, preview again" --> M
    P --> I["4 Import<br/>new project, all or nothing"]
    I -- "fails: nothing saved, Back to Mapping" --> M
    I --> D["5 Done<br/>Open in Gantt"]
    D -. "if needed" .-> X["6 Undo Import<br/>removes it all"]
```

You can loop between Mapping and Preview as often as needed; only Import creates anything, and Undo Import removes it again.

1. **Upload.** Choose the **File** and the **Time Zone of the File** (default: yours). Accepted: MS Project XML (*File → Save As → XML Format* in MS Project) and Primavera P6 XER (*File → Export → XER*), up to 64 MB and 50,000 tasks. Press **Read the File**: the counts of tasks, summary tasks, milestones, links and assignments appear with a proposed project name. An XER file holding several projects shows **Project to Import** (the largest by default) and **Read This Project**.
2. **Mapping.** *Calendars* tab: each calendar of the file with its working time (“Mon–Fri · 40 h a week · 3 exceptions”) and an action, **Create It** or **Use Existing** (a calendar with the same name is picked for you). *Resources* tab: each resource (Person, Equipment, Material, Cost) with an action: **Assign a User** (matched by e-mail or login, then name), **Use a Resource**, **Create a Resource** or **Leave Out** (Material and Cost are left out).
3. **Preview.** Runs the whole import, scheduler included, then rolls it back: nothing is saved. The report shows the counts, “N of M tasks get the same dates in Gantt Master as in the file”, the project finish in the file and in Gantt Master, the new calendars and resources, a table *Tasks scheduled differently* (up to 50, shifts in working days; a date within a minute counts as the same), and *What did not come across as is*.
4. **Import.** Runs the same import and keeps it: always a **new** project, all or nothing. If it fails, nothing is saved and the job shows the reason; **Back to Mapping** lets you fix it.
5. **Done.** **Open in Gantt**, or the **Project** button.
6. **Undo Import.** After “Delete the imported project with all its tasks, and the working times and resources the import created?”, the project is deleted together with the calendars and resources the import created that nothing else uses. Resources of users are kept.

**What comes across.** The working week of each calendar (days off and short days become time off); resources and their own days off and rates; tasks with outline, duration and unit, milestones, manual mode, constraints, deadlines, calendars, notes, % complete and actual dates (a 100 % task with an actual finish becomes Done); links FS, SS, FF, SF with lags in hours, days, weeks or %, including elapsed lags; assignments with units and the effort-driven flag; MS Project's Baseline 0 as the active baseline (*Schedule + Cost* when it has costs); the status date (P6: the data date). The project is scheduled at the end.

**What does not**, each reported as a note: recurring exceptions, working weeks that change during the year, extra working time; inactive and external tasks; links outside the file, self links and links between a summary and its own sub-task (one link per pair is kept, the largest lag); assignments on summary tasks; elapsed durations (become working time); files scheduled from the finish date. Mandatory constraints become Must Start On / Must Finish On, and P6 level-of-effort and WBS-summary activities become plain tasks. Binary `.mpp` files, XER export, Excel import and re-importing into an existing project are not supported.

**Example 1 (MS Project).** Import the sample `office_fitout.xml` (Europe/Paris): 15 tasks (3 summaries, 2 milestones), 15 links, 8 assignments (7 imported). Mapping creates the calendars *Standard* and *Six-Day Week* and the resources Bob Stone and Scissor Lift, and gives Ana Ruiz's work to the user with her e-mail when one exists. Preview: **12 of 12 tasks get the same dates in Gantt Master as in the file**, finish 2026-11-30 17:00; three notes (the recurring New Year holiday, the inactive task “Old idea”, and the material Paint left out). After Import the file's baseline is the active *Schedule + Cost* baseline.

**Example 2 (Primavera).** Import `pipeline_station.xer`: the file holds two projects and PS-01 is chosen. It creates “PS-01 – Pipeline Station” with 9 tasks (7 activities and 2 WBS summaries), 7 of 7 activities on the file's dates, status date 2026-11-06 08:00 from the data date; Excavate is at 40 %, the crane is created as a Material resource at 50 % units, Concrete is left out.

**Speed.** A 2,000-task file takes about 17 seconds for the preview and again for the import.

| Message | Cause |
| --- | --- |
| “This is a binary MS Project file (.mpp). Open it in MS Project, save it with File > Save As > XML Format, and import the .xml file.” | An .mpp file |
| “Gantt Master imports MS Project XML files (.xml) and Primavera P6 files (.xer)…” | Any other file |
| “The file is larger than 64 MB.” / “The file has N tasks: Gantt Master imports up to 50000.” | Too large |
| “This XML file is not an MS Project file…” / “This XER file holds no project.” | Wrong content |
| “Preview the import first: it shows what the import creates.” | Import pressed before Preview |
| “Choose the working time to use for the calendar “X”.” / “Choose the user for the resource “X”.” | Mapping incomplete |
| “An import creates a project: it needs the right to create projects (Project: Administrator).” | Missing Project rights |
| “Only a finished import can be undone.” | Undo before Import |

### 13.3 Export to MS Project

*Export → MS Project (XML)* downloads `‹Project›_‹date›.xml` (MS Project 2010+ format): tasks with outline, durations, links and lags, constraints, deadlines, progress and actual dates; calendars with their exceptions around the plan; resources and their time off; assignments; the active baseline; fixed costs and rates. Open it in MS Project with *File → Open*. Every export is logged as an export job.

### 13.4 Milestones as a calendar

- *Export → Milestones (iCal)* downloads an `.ics` file: each milestone is an all-day event with its project, WBS and “Done” or “On the critical path”.
- **Live feed.** On the project, *Settings* tab, group *Milestone Calendar (Gantt Master)* (administrators): **Publish Milestones** creates a secret address `…/gantt_neo/milestones/‹project id›/‹token›.ics` with a copy button. Subscribe to it in Outlook or Google Calendar: it always shows the current milestones. **New Address** replaces the token (“Calendars subscribed to the current address stop receiving the milestones.”); **Stop Publishing** turns it off. Anyone with the address sees the milestone names and dates; a wrong or stopped address returns “not found”.

## 14. AI setup: providers, budgets and usage

The AI Planner brings its own AI setup: this is where an administrator connects an AI provider and caps what AI may cost each month. Every AI feature goes through it. Only administrators (Settings access) see its menu: **Settings → TechKhedut AI → Providers / Prompts / Budgets / Usage**.

### 14.1 Providers and API keys

**What it is.** A provider is one AI service with its key and its list of models. At install a **Claude** provider is created, waiting for its key (plus OpenAI and Gemini providers when Odoo Enterprise's AI keys are already set), and every company gets a monthly budget of 25 USD.

| Field | Meaning |
| --- | --- |
| Provider | Anthropic (Claude), OpenAI, Google (Gemini) or OpenAI-Compatible Endpoint (OpenRouter, Ollama, vLLM, LiteLLM) |
| API Key From | *Key Stored Here* (typed in the form), *Odoo AI Settings* (the OpenAI or Gemini key of Odoo Enterprise's AI app) or *Server Environment* (a variable on the server) |
| API Key | Shown masked, only when the key is stored here; readable by administrators only, never sent to the browser |
| Key | A hint: “…” plus the last 4 characters, “Key set” or “No key” |
| Default Model | The model apps use unless a prompt names another |
| Base URL | Only for a proxy or an OpenAI-compatible endpoint; empty means the provider's own API |
| Timeout (s) | 120 by default |
| Company | Empty means every company may use it |

Server Environment reads `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `GEMINI_API_KEY` (or `GOOGLE_API_KEY`). A local OpenAI-compatible server with a Base URL and no key works without one.

**Example: connect Claude.**

1. Open **Settings → TechKhedut AI → Providers → Claude**.
2. Keep *API Key From* on *Key Stored Here* and paste the Anthropic key.
3. Press **Test Connection**. It sends one tiny request (“Reply with the single word OK”).
4. Result: a notification “claude-opus-5-5 answered — “OK” — N tokens, 0.00012 USD”. The call appears in Usage and counts against the budget.

Claude needs the Python package `anthropic` on the server; OpenAI and Gemini need nothing more.

### 14.2 Models and prices

Each provider lists its models with list prices in USD per million tokens. The prices drive the cost estimate and the budgets, so keep them in line with your contract. The first model is the default.

| Model | Input (USD / M tokens) | Output (USD / M tokens) |
| --- | --- | --- |
| Claude Opus 5.5 (default) | 4 | 20 |
| Claude Sonnet 5.5 | 2 | 10 |
| Claude Haiku 4.5 | 1 | 5 |
| Claude Fable 5.1 | 10 | 50 |
| GPT-5 | 1.25 | 10 |
| GPT-5 mini | 0.25 | 2 |
| GPT-4.1 | 2 | 8 |
| GPT-4.1 mini | 0.40 | 1.60 |
| Gemini 2.5 Pro | 1.25 | 10 |
| Gemini 2.5 Flash | 0.30 | 2.50 |

Reading from Claude's prompt cache costs 0.1 × the input price; writing to it costs 1.25 ×.

### 14.3 Prompts

Apps ship their instructions to the model as prompt records (*Settings → TechKhedut AI → Prompts*). You can edit the wording, the **Model**, the **Effort** (Low / Medium / High: how hard the model thinks) and **Max Output Tokens** (default 16000; thinking counts as output). An app upgrade keeps your edits. Text in `{braces}` such as `{facts}` is filled in by the app.

### 14.4 Budgets and the hard stop

**What it is.** A monthly cap in USD per company, and optionally per person. Both caps apply; the one with the least money left decides. *Warn At (%)* (80 by default) turns the estimate box yellow; it never blocks.

**How it is triggered.** Before every call the app estimates the cost at its maximum (every output token used). If *spent this month + that maximum* is above the limit, the call is refused **before anything is sent**. The check runs again before each further round of a call that uses tools.

The estimate:

```math
\text{input tokens} = \frac{\text{characters sent}}{3.5} + 50
```

```math
\text{at most} = \text{input} \times p_{in} + \text{max output} \times p_{out} \qquad \text{typical} = \text{input} \times p_{in} + \min(\text{max output}, 1500) \times p_{out}
```

The Ask dialog's estimate counts 2 rounds for a *Question* report (it may call the what-if tool) and 1 otherwise. The hard stop checks the first round, then checks again before each further round, adding what the earlier rounds cost.

**Example.** The company budget is 25.00 USD and 24.80 USD is spent. A Status Report on Claude Opus 5.5 is estimated at about 0.0446 USD, at most 0.3346 USD. 24.80 + 0.3346 = 25.13 is above 25.00, so the dialog says “Over the budget: the request will be refused.” Pressing the button shows: “This would go over the AI budget “YourCompany” for this month: $ 24.80 spent of $ 25.00, and this request may cost up to $ 0.33. An administrator can raise the limit in Settings > TechKhedut AI > Budgets.” The attempt is logged as *Over Budget*.

### 14.5 Usage log

Every call is logged in its own transaction, so a call's cost stays logged even when the action that asked for it fails. Fields: Date, User, Feature, About (the record), Model ID, Input / Output Tokens, Cache Reads, Cost (USD, 6 decimals), Duration (ms), Status and Error.

| Status | When |
| --- | --- |
| Answered | The model replied |
| Declined | The model refused the request |
| Error | The provider failed (key, rate limit, network, server, bad request) |
| Over Budget | The budget check refused the call before sending |

Views: list, pivot (cost by month and feature) and graph (cost per day). Filters *This Month* (default) and *Errors and Refusals*. The Usage menu is for administrators, who see every call.

### 14.6 Every case that stops an AI call

| Case | Trigger | What the user sees |
| --- | --- | --- |
| No provider ready | No active provider for the company has a key | “No AI provider is ready: an administrator adds an API key in Settings > TechKhedut AI > Providers.” (AI Planner reports are then written from templates, see 15) |
| Provider has no key | Test Connection, or a prompt pinned to a provider without a key | “The AI provider “Claude” has no API key. An administrator sets it in Settings > TechKhedut AI > Providers.” |
| Package missing | Claude chosen but `anthropic` not installed on the server | “The Python package “anthropic” is not installed on the server (pip install anthropic).” |
| Over budget | Spent + maximum estimate above a cap | The budget message in 14.4; logged *Over Budget* |
| Wrong key | Provider answers 401 or 403 | “Claude refused the API key: check it in Settings > TechKhedut AI > Providers.” |
| Rate limit | Provider answers 429 | “Claude is busy (rate limit): try again in a minute.” |
| No network or timeout | Server cannot reach the provider | “Claude cannot be reached: check the server's internet access.” |
| Provider outage | Provider answers 500 or more (also “overloaded”) | “Claude had an error on its side: try again later.” The Claude SDK retries twice first |
| Model declines | The model refuses the content | “The model declined to answer this request.” On Opus 5.5, Opus 5, Sonnet 5.5 and Fable 5.1 a fallback model is tried first (not with a custom Base URL) |
| Answer cut off | Output reached Max Output Tokens | “The answer was cut off at N tokens: raise “Max Output Tokens” on the prompt (Settings > TechKhedut AI > Prompts).” |
| Unreadable answer | The structured answer is not valid | “The model's answer could not be read. Try again.” |
| Too many tool rounds | The model asked for tools 6 times | “The model kept asking for tools after 6 rounds: try a narrower question.” |
| Missing prompt | An app's prompt record was deleted | “The AI prompt “…” is missing (Settings > TechKhedut AI > Prompts).” |

Errors inside a tool (for example a what-if on an unknown task) are not shown to the user: they go back to the model, which corrects its request.

## 15. AI Planner: reports, risk and what-if

The AI Planner writes reports about a project in which every number comes from Gantt Master's scheduler; the AI only writes the words. Without an AI provider the same report is written from templates, at no cost.

### 15.1 Where to start

| Where | Who sees it |
| --- | --- |
| **AI** button in the Gantt toolbar, just before *Export* | Planners and above |
| **Ask the AI** button at the top of the project form | Planners and above |
| **AI Reports** smart button on the project, and menu **Gantt Master → AI Reports** | Viewers and above |

### 15.2 The four report kinds

| Kind | What it answers |
| --- | --- |
| Status Report | Where the project stands against its plan and deadline, what drives the finish, what needs attention this week |
| Risk Analysis | The chance of meeting the deadline, the P50 / P80 / P95 finish dates, the tasks that drive the risk and how to reduce it |
| Delay Narrative | A neutral, dated account from the baseline to today: each recorded change that moved dates, by how many working days and who made it. A first draft for a delay claim |
| Question | Your own question, answered in full; the other sections stay short |

Every kind includes the risk simulation.

### 15.3 The Ask dialog

**How it is triggered.** Click **AI** (or **Ask the AI**). The dialog shows the project, the four kinds, a *Question* box (only for *Question*), and an estimate box, before anything is sent:

- “Claude Opus 5.5 (Claude): about 0.0446 USD, at most 0.3346 USD.”
- “This month: 0.00 USD spent of 25.00 USD.”
- “Over the budget: the request will be refused.” when it does not fit (the box turns yellow, also past the warning threshold).

With no provider ready the box says the report will be written from the figures by templates, at no cost. Press **Write the Report**. A *Question* report with an empty question is refused: “Type your question.”

### 15.4 How the numbers stay true

1. **Computed, not generated.** Gantt Master computes the facts first: dates, slip against the baseline, progress against plan, float statistics, the critical path (up to 15 tasks), tasks with negative float, tasks late against their deadline, overdue tasks, milestones, over-allocated people, baseline variance, and earned value when the project has a cost baseline. They are frozen in the report.
2. **References.** Every task and person in the facts has a reference such as `[T12]` or `[R4]`. The AI must cite them. A reference that is not in the facts is deleted before anything is shown. Valid ones become links to the task or person.
3. **Figures at the top** come straight from the facts: Planned finish, Working days against the baseline, Work done, Planned by the status date, the chance of the deadline (red below 50 %, green from 80 %) and the finish with 80 % confidence.

The report then has *Answer*, *Alerts*, *Analytics*, *Forecast*, *Recommendations* and *What drives the finish*. Its footer names who wrote it: “Written by claude-opus-5-5 from the figures computed by Gantt Master. Status date …” or “Written from the figures by Gantt Master (no AI provider was ready). Status date …”.

### 15.5 Risk simulation (Monte Carlo)

**What it is.** Gantt Master schedules the real plan many times, each time with the remaining work of every open task a little shorter or longer. It counts how often the target is met and which tasks end up on the critical path.

- **Which tasks vary:** open, auto-scheduled leaf tasks with a duration (not milestones, not locked).
- **How much:** each run multiplies a task's duration by a random factor from 0.95 (5 % faster) to 1 + spread (most likely 1.0). The spread is 25 % on a project on plan and grows to 100 % for one far behind: spread = 0.25 + (1 − performance), between 0.25 and 1.0. Performance is SPI when the project has a cost baseline, else the schedule index. Example: performance 0.60 gives spread 0.65, so a task may take up to 65 % longer.
- **How many runs:** 20,000 ÷ the number of tasks, between 30 and 200 (10 tasks: 200 runs; 500 tasks: 40). The same plan always gives the same result.
- **Target**, in order: the latest deadline of an open task, measured on that task; else the project's end date; else the baseline finish.
- **Results:** P50, P80 and P95 finish dates, the chance of the target, and up to 8 driving tasks with the share of runs in which each was critical.

**Example (demo tower, installed 2026-10-01).** Practical completion's deadline is 2026-12-29 17:00. In 200 runs half finish by 2027-01-06, 80 % by 2027-01-08 and 95 % by 2027-01-09. The chance of the deadline is **0 %**: the plan already finishes 2026-12-31 before any variation is simulated. Eight tasks, among them Ground beams, Formwork L1 and Rebar L1, are critical in 100 % of the runs; the report recommends watching the top three.

### 15.6 What-if questions

**How it is triggered.** Ask a *Question* report, or a follow-up question on a report, about a change to the plan (“what if…”, “can we still… if…”). The AI calls Gantt Master's simulation tool, which reschedules a copy of the plan and saves nothing.

| Change | Meaning |
| --- | --- |
| Duration | The task lasts N working days (not on summary tasks) |
| Add people | N more people on a task or on every open sub-task of a summary: duration × units ÷ (units + N × 100 %) |
| Delay | The task starts N working days later than its earliest start |
| Remove link | The link from a predecessor to the task is ignored |

The answer quotes the finish before and after, the shift in working days, whether the project's end date (set on the project) is met before and after (not a task's own deadline, which the risk analysis uses), and the new critical path.

**Worked example** (a plan where A 2 days → B 3 days → C 1 day, plus D 1 day on its own; finish 2026-10-12 17:00):

| Question | Result |
| --- | --- |
| What if B takes 5 days? | Finish 2026-10-14 17:00, +2.0 working days |
| What if D takes 2 days? | No change: D has float |
| What if we add one person to B? | 1.5 working days earlier |
| What if C starts 2 days late? | +2.0 working days |
| What if C does not wait for B? | 1.0 working day earlier |

On the demo, try: “What if Curtain wall starts a week late?” or “What if the structural works get two more people?”

### 15.7 Delay Narrative

The facts are the change log's date edits since the active baseline was captured (all date edits when there is no baseline): start, finish, constraint, actual and levelling dates, deadlines. Each event has the date, task, change, before and after values, the shift in working days and who made it. The 60 largest shifts are kept, in date order. A change-log purge (see 16) removes old events from future narratives.

### 15.8 Follow-ups, Write Again and exports

- **Questions about this report:** type a question at the bottom and press **Ask** (planners). The answer uses the report's frozen facts and the last 20 messages; a what-if in a follow-up simulates the current plan. Its cost is added to the report's. Follow-ups need a provider: there is no template fallback.
- **Write Again** (planners): after “Compute the figures again and write a new version of this report?” the facts and the text are replaced in place. The conversation is kept.
- **Exports:** **PDF** (with the conversation), **Excel** (sheets Report, Figures and Records), **Markdown**. References become plain names. The Excel and Markdown files are also attached to the report.
- **Open in Gantt** opens the project's Gantt.

### 15.9 Reports without a provider

When no provider is ready, the report is written from templates at zero cost. It contains the answer sentence (and up to 20 delay events for a Delay Narrative); alerts for up to 5 negative-float tasks, 5 tasks late against their deadline and 3 over-allocated people; the forecast; and “Watch \[task\]: critical in X % of the simulations” for the top 3 drivers. The demo database ships a Status Report and a Risk Analysis of the tower written this way, by Aarav Shah.

### 15.10 Access and messages

| Role | Can |
| --- | --- |
| Viewer | Read reports of the projects they can see |
| Planner | Ask, ask follow-ups, Write Again |
| Administrator | Delete reports |

| Message | Trigger |
| --- | --- |
| “You need Gantt Master Planner rights to ask the AI (it has a cost).” | A viewer tries to ask, follow up or write again |
| “Type your question.” / “Type a question first.” | Empty question or follow-up |
| “Riverside Office Tower has no scheduled task yet.” | The project has no scheduled task |
| “No AI provider is ready…” | A follow-up question with no provider |

## 16. Automatic jobs and background behaviour

Three scheduled actions run in the background; everything else happens while you work. They are listed in *Settings → Technical → Scheduled Actions* (developer mode), where an administrator can change their timing or run them now.

| Scheduled action | Runs | What it does | What you notice |
| --- | --- | --- | --- |
| Gantt Master: recompute float and critical path | Daily | Recomputes float and the critical path of every project with scheduled tasks. Never moves a date. A project that fails is skipped and logged | Float and critical flags are brought back in line with the saved data each night |
| Gantt Master: purge old change log entries | Daily | Deletes change-log entries older than *Keep Change Log* days. The default 0 keeps everything | Purged entries no longer appear in the Change Log or in Delay Narratives |
| Gantt Master: Earned Value Snapshots | Weekly | Records the earned-value figures at the status date of every project with an active *Schedule + Cost* baseline; the same day again updates the snapshot | When the status date has moved, a new point on the S-curve and a new line in *Earned Value* each week |

What does **not** run in the background:

- **Rescheduling** runs inside your own save (section 4.1), not on a timer.
- **Summary KPIs** are computed when the panel opens; nothing stores them.
- **AI reports** are written only when someone asks; there is no scheduled report.
- **Imports** run while you wait in the import form.
- **The milestone feed** is built at the moment a calendar app asks for it.
- **The Gantt does not poll**: another person's changes appear when you reload, save, or get a conflict bar (section 5.7).

## 17. Troubleshooting

Most surprises come from one of three things: a change that does not trigger a reschedule, a constraint added by a drag, or a role that lacks a right. Messages specific to AI and imports are in sections 14.6 and 13.2.

| What you see | Why | What to do |
| --- | --- | --- |
| I changed something and no task moved | Only schedule inputs reschedule (table in 4.2): not assignees, stage, name or a person's time off. Or *Reschedule Automatically* is off. Or the task is manual, locked or done (a started task's finish can still move) | Check the table in 4.2; an administrator presses **Reschedule** (4.9) |
| A task moved and I did not touch it | The scheduler moved it after a change to a predecessor, a calendar, a holiday or the status date | Change Log, filter the task: rows with source *Scheduler* show the move and its batch |
| A task will not move earlier, even with its link removed | Dragging or typing a start added *Start No Earlier Than* | Set its constraint back to *As Soon As Possible* |
| Many tasks show negative float | A constraint or deadline cannot be met with the current links (demo: Formwork L1's late start) | Use **Driving Path** from the late task to find the cause; change the constraint, the deadline or a duration. *Honor Constraint Dates* off makes links win |
| A bar cannot be dragged | You are a Viewer; the task is a summary, done, locked or started (start); or the conflict bar is showing | See the table in 5.4; reload after a conflict |
| Reschedule, Level or Import are missing | They are for Gantt Master Administrators | Ask an administrator, or get the role (section 2) |
| “Gantt Master needs to move “X” (Project), but you are not allowed to edit it.” | Your change would move a task Odoo does not let you edit | A project manager makes the change or reschedules |
| “Gantt Master cannot schedule ‹project›: the dependencies form a loop (…)” | A loop through a summary task: a link on a summary applies to all its sub-tasks | Remove one link of the loop named in the message |
| “Gantt Master cannot schedule ‹project›: The working calendar has no working time after ‹date›.” | No working time found within about 4 years: a calendar without working hours | Fix the calendar's working hours |
| Times look a few hours off | The Gantt shows times in your browser's time zone; working hours follow the calendar's time zone (demo calendars: Asia/Kolkata) | Use a computer set to the calendar's time zone, or set the calendar's time zone to yours |
| “The first 600 rows are exported…” | The export limit | Collapse summary tasks and export in parts |
| The conflict bar | Someone changed the same tasks since you opened the plan | **Reload** to see theirs, or **Keep mine** (section 5.7) |
| “The change was not saved” | The server refused the change; the reason follows | Read the reason; the plan reloads to the saved state |
| Driving Path is off after reopening | Driving Path is not saved in views | Turn it on again |
| The *Undo Steps* setting has no effect | The Gantt always keeps 100 steps | Nothing to do |
| “A project has only one active baseline.” / “Only one baseline can be made active at a time.” | Two baselines made active together | Activate one at a time with **Make Active Baseline** |
| “Only one theme can be the default.” / “Token name …: use lowercase letters, digits and dashes only.” | Theme configuration errors | Use **Make Default**; fix the token name or value |
| “Column “X” needs a field or payload key.” | A grid column without a source | Type the task field's technical name, or set Source to Computed by Gantt Master |
| “No project with tasks yet. Create a project and some tasks, then come back.” | The Gantt was opened with no project that has tasks | Create tasks first |

## 18. Quick reference

### 18.1 I want to…

| I want to… | Do this | Who |
| --- | --- | --- |
| Open a project's plan | Project → **Gantt** | Viewer |
| Move a task | Drag the bar, or select it and press ← / → | Planner |
| Link two tasks | Drag the round handle onto the other bar, or press **L**, choose with ↑ / ↓, Enter | Planner |
| Change a link's type or lag | Click the link, edit it in the details panel | Planner |
| Pin a date | Details panel → Constraint (and its date) | Planner |
| Freeze the agreed plan | **Capture Baseline** | Planner |
| See what slipped | **Baseline** toggle; Export → **Baseline variance** | Viewer |
| See who changed what | **Gantt Master → Change Log**, or History in the details panel | Planner |
| See who is overloaded | **Workload** toggle; click a person | Viewer |
| Make tasks wait for people | **Level** → preview → Apply | Administrator |
| Recompute everything with a new status date | **Reschedule** → Status Date → Apply | Administrator |
| Print the plan | Export → PDF (A3 or A4) | Viewer |
| Know if we are on budget | Project → tab **Earned Value** | Viewer |
| Bring in an MS Project or P6 plan | Export → **Import MS Project / Primavera…** | Administrator |
| Put milestones in Outlook or Google Calendar | Project → Settings → **Publish Milestones** | Administrator |
| Get a status report or the chance of the deadline | Gantt → **AI** | Planner |
| Cap AI spending | Settings → TechKhedut AI → **Budgets** | Settings administrator |

### 18.2 Codes

- **Links:** FS Finish to Start · SS Start to Start · FF Finish to Finish · SF Start to Finish. Lag in hours, days, weeks or % of the predecessor; working or elapsed time.
- **Constraints:** ASAP As Soon As Possible · ALAP As Late As Possible · SNET / SNLT Start No Earlier / Later Than · FNET / FNLT Finish No Earlier / Later Than · MSO Must Start On · MFO Must Finish On.
- **References in AI reports:** `[T12]` = task 12, `[R4]` = resource 4.

### 18.3 Glossary

| Term | Meaning |
| --- | --- |
| Status date | The project's “as of” moment: tasks not started cannot begin before it; progress, planned %, overdue and earned value are measured at it |
| Total float | Working time a task can slip before the project finish (or a deadline) moves |
| Free float | Working time a task can slip before any successor moves |
| Critical path | The tasks with no float left (or at most the Critical Float setting) |
| Negative float | A constraint or deadline that the plan cannot meet, by that much |
| Driving link | The link that sets its successor's earliest start |
| Baseline | A frozen copy of the plan to compare against; one is active per project |
| Levelling | Delaying tasks until their resources are free |
| Effort driven | Work stays fixed, so more people make the task shorter |
| Summary task | A task with sub-tasks; its dates and progress come from them |
| Milestone | A zero-duration event in the schedule |
| SPI / CPI | Schedule / cost performance index: 1 = on plan, below 1 = behind / over cost |
| EAC | Estimate at completion: the expected final cost (BAC ÷ CPI) |
| P50 / P80 | The finish date met in 50 % / 80 % of the risk simulations |
