---
title: User Manual
product: Gantt Master – Enterprise Bridge
product_full: Gantt Master – Enterprise Bridge | TechKhedut (tk_gantt_neo_enterprise)
subtitle: One set of planned dates for Gantt Master and the Odoo Enterprise Gantt
version: 19.0.1.0.1
platform: Odoo 19 Enterprise (Project), with Gantt Master 19.0.1.2.1
publisher: TechKhedut Inc.
website: www.techkhedut.com
support: www.techkhedut.com
date: 28 October 2026
doc_id: TK-GME-UM-19
copyright: © 2020–2026 TechKhedut Inc. All rights reserved.
legal: Odoo and Odoo Enterprise are trademarks of Odoo S.A. TechKhedut is not affiliated with Odoo S.A.
icon: ../_build/icons/enterprise_bridge.png
header: Gantt Master – Enterprise Bridge — User Manual
---

# Document Control

## Revision history

<!-- widths: 12,22,66 -->
| Version | Date | Description |
|---|---|---|
| 1.0 | 2 October 2026 | Section 11.1 of the combined Gantt Master User Guide, and the Enterprise notes in INSTALL.md. |
| 2.0 | 28 October 2026 | First separate manual for the Enterprise Bridge. Checked against the code of version 19.0.1.0.1. On 28 October 2026 the product was renamed from Gantt Neo to Gantt Master (technical names unchanged). |

## Audience

<!-- widths: 28,40,32 -->
| Reader | What you need from this manual | Read first |
|---|---|---|
| Odoo administrator | When the bridge installs, what it does to existing task dates, how to check and how to uninstall | Chapters 4 and 10 |
| Project manager, planner (Gantt Master Planner or Administrator) | Which date is which on Enterprise, how to set a Committed Deadline, what a move in Odoo's own Gantt does | Chapters 3, 5, 6 and 7 |
| Viewer, stakeholder (Gantt Master Viewer) | How to read the task form and the deadline figures correctly | Chapters 5 and 9 |
| Consultant, support | Field and hook reference, differences from the earlier documentation | Appendices B and E |

> **Note:** About the screenshots. All screenshots were taken on 28 October 2026 on an Odoo 19 Enterprise demo database with Gantt Master, its AI Planner, its MS Project & Primavera add-on and this bridge installed. The demo project is *Riverside Office Tower*. The demo data is generated relative to the day of installation, so the dates in your database differ from the ones shown.

## Notation

<!-- widths: 30,32,38 -->
| Thing | Written as | Example |
|---|---|---|
| Menu path | App ▸ Menu ▸ Submenu | Gantt Master ▸ Change Log |
| Button, field, tab, status, menu item | **Bold**, exactly as on screen | Open the **Schedule** tab. |
| Value you type or choose | *Italic* | Choose *Auto Scheduled*. |
| Technical name, key, file name | `Code` | `tk_deadline` |
| Keyboard key | **Bold** | Press **Enter**. |

This manual describes only what the bridge changes. Everything else about Gantt Master (the Gantt screen, links, constraints, baselines, earned value, the Change Log) is described in the *Gantt Master User Manual*.

<!-- toc -->

<!-- part: I | Getting Started -->

# 1 Introduction

> **Note:** Gantt Master was called Gantt Neo up to October 2026. Only the name changed: the technical module names still start with `tk_gantt_neo`, and the Gantt is still at the address `/odoo/gantt-neo`.

## 1.1 What the bridge is for

Odoo Enterprise has its own Gantt view for tasks. It draws each task from the task's **Start date** (`planned_date_begin`) to the task's **Deadline** (`date_deadline`). On Enterprise, the field labelled *Deadline* is therefore not a deadline at all: it is the planned end of the task.

Gantt Master, on its own, keeps its schedule in two fields of its own, **Scheduled Start** and **Scheduled Finish**, and reads Odoo's **Deadline** as the date promised to the customer. Without the bridge, an Enterprise database would hold two schedules for every task, and Odoo's Gantt and Gantt Master would draw different bars.

Gantt Master – Enterprise Bridge removes that split. With the bridge installed:

- **Scheduled Start** and **Scheduled Finish** are the Enterprise planned dates. Both Gantts read and write the same two columns, so they always show the same bars.
- The real deadline moves to a new field, **Committed Deadline**: "The date promised to the customer. Finishing later shows as negative float." Because it is separate from the planned end, rescheduling a task can never move or hide its deadline.
- A change made in Odoo's own Gantt counts as a Gantt Master change: it is logged, it reschedules the project, and on an auto-scheduled task it adds a **Start No Earlier Than** constraint.

## 1.2 What the bridge does not change

The bridge adds no menus, roles, settings, buttons or screens. The Gantt Master screen, its toolbar, themes, the scheduling engine and the settings work exactly as described in the *Gantt Master User Manual*. The bridge changes where the dates are stored, and adds one field.

## 1.3 Modules involved

<!-- widths: 40,18,42 -->
| Module | Version | Role |
|---|---|---|
| Gantt Master \| TechKhedut (`tk_gantt_neo`) | 19.0.1.2.1 | The planning app |
| Project Enterprise (`project_enterprise`, Odoo S.A.) | Odoo 19 Enterprise | Odoo's planned dates and Gantt view for tasks |
| Gantt Master – Enterprise Bridge \| TechKhedut (`tk_gantt_neo_enterprise`) | 19.0.1.0.1 | Joins the two; described in this manual |

# 2 Roles and Access

## 2.1 No roles of its own

The bridge has no security groups, record rules or access rights of its own. It relies on the three Gantt Master roles (**Viewer**, **Planner**, **Administrator**, set on each user under the **Gantt Master** section of the user form) and on Odoo's own Project rights. How to assign the roles is described in the *Gantt Master User Manual*.

## 2.2 Who can do what

<!-- widths: 40,15,15,15,15 -->
| Action | No Gantt Master role | Viewer | Planner | Administrator |
|---|---|---|---|---|
| See **Committed Deadline** on the task's **Schedule** tab | No (tab hidden) | Yes, read-only | Yes, editable | Yes, editable |
| Edit **Deadline** in the Gantt Master task details panel (the Committed Deadline) | No | No | Yes | Yes |
| Move or resize bars in Gantt Master | No | No | Yes | Yes |
| Move or resize bars in Odoo's own Gantt | Governed by Odoo Project rights | Same | Same | Same |
| Install or uninstall the bridge | Needs Odoo administrator (Settings) rights | | | |

> **Important:** Odoo's own Gantt does not check Gantt Master roles. Anyone whose Project rights allow them to edit a task can move it there, and Gantt Master then treats that move as a schedule change: it logs it and reschedules the project. Give Project editing rights accordingly.

# 3 Quick Start

### Check that the bridge is installed

**Purpose.** Confirm that the bridge is active before you plan on an Enterprise database.

**Navigation.** Apps

**Before you begin.** You need access to the Apps menu (Odoo administrator).

1. Open **Apps**.
2. In the search box, remove the **Apps** filter.
3. Type *Gantt Master* and choose to search in **Module**.
4. Add the **Installed** filter.
5. Switch to the list view.

**Result.** The list shows the installed Gantt Master modules. **Gantt Master – Enterprise Bridge | TechKhedut**, version 19.0.1.0.1, has the status **Installed**.

![Figure 3-1: The Apps list with the four Gantt Master modules installed, including the Enterprise Bridge](figures/FIG-03-01.png)
<!-- fig: shot=enterprise/eb_apps | nav=Apps (filters Module: Gantt Master, Installed; list view) | capture=The module list | data=Odoo 19 Enterprise demo database -->

If the bridge is not listed while Gantt Master is installed, the database is not an Enterprise database with Project Enterprise installed. See chapter 4.

### See the same bars in both Gantts

**Purpose.** Confirm that Odoo's own Gantt and Gantt Master show one schedule.

**Navigation.** Project ▸ Projects ▸ *project* ▸ Gantt view, and Gantt Master ▸ Gantt

**Before you begin.** You need at least the Gantt Master Viewer role. The example uses the demo project *Riverside Office Tower*.

1. Open **Project ▸ Projects** and click the project *Riverside Office Tower*.
2. In the view switcher, choose the Gantt view.
3. Click **Year** to see the whole project.
4. Note the dates on the bars.
5. Open **Gantt Master ▸ Gantt** and choose *Riverside Office Tower* in the project picker.
6. Click **Months**.
7. Click **Collapse all** in the toolbar.

**Result.** Odoo's own Gantt lists the top-level tasks of the project. Gantt Master, collapsed to the same level, shows the same tasks with the same start and finish dates.

![Figure 3-2: Odoo's own task Gantt for Riverside Office Tower, Year scale, showing the top-level tasks](figures/FIG-03-02.png)
<!-- fig: shot=enterprise/eb_native_gantt | nav=Project ▸ Projects ▸ Riverside Office Tower ▸ Gantt view, Year | capture=The whole Gantt view | data=Riverside Office Tower -->

![Figure 3-3: Gantt Master for the same project, collapsed to the top level at Months zoom](figures/FIG-03-03.png)
<!-- fig: shot=enterprise/eb_gantt_neo_collapsed | nav=Gantt Master ▸ Gantt ▸ Riverside Office Tower, Months, Collapse all | capture=Toolbar, grid and timeline; Collapse all highlighted | data=Riverside Office Tower -->

In the demo database the two views agree as follows:

<!-- widths: 40,30,30 -->
| Task | Start | Finish |
|---|---|---|
| Pre-Construction | 24 August 2026 | 2 September 2026 |
| Substructure | 3 September 2026 | 2 October 2026 |
| Superstructure | 5 October 2026 | 14 November 2026 |
| Envelope | 16 November 2026 | 14 December 2026 |
| Fit-out & Handover | 5 December 2026 | 2 January 2027 |

### Set a Committed Deadline

**Purpose.** Record the date promised to the customer, so that a late finish shows as negative float.

**Navigation.** Project ▸ Tasks ▸ All Tasks ▸ *task* ▸ **Schedule** tab

**Before you begin.** You need the Gantt Master Planner or Administrator role.

1. Open the task, for example *Practical completion* in *Riverside Office Tower*.
2. Open the **Schedule** tab.
3. In the **Dates** group, click **Committed Deadline**.
4. Choose the promised date and time.
5. Save the task.

**Result.** The Committed Deadline is stored. If the project's **Deadlines Drive Float** setting is on (the default), the task's **Late Finish** is capped at that date and the task's **Total Float (d)** turns negative when its Scheduled Finish is later.

![Figure 3-4: The Schedule tab of Practical completion, with the Committed Deadline field](figures/FIG-03-04.png)
<!-- fig: shot=enterprise/eb_task_schedule | nav=Project ▸ Tasks ▸ All Tasks ▸ Practical completion ▸ Schedule | capture=Dates, Constraint, Progress and Analysis groups; Committed Deadline highlighted | data=Riverside Office Tower, Practical completion -->

<!-- part: II | Setup -->

# 4 Installation and Removal

## 4.1 Installation

The bridge is an *auto-install* module. Odoo installs it on its own as soon as both of the modules it depends on are installed:

- Gantt Master (`tk_gantt_neo`)
- Project Enterprise (`project_enterprise`)

Nobody needs to select it in Apps. Project Enterprise is itself installed automatically on an Odoo Enterprise database that has the Project app, so in practice installing Gantt Master on Odoo Enterprise installs the bridge too. On Odoo Community the bridge can never install, because Project Enterprise does not exist there.

The bridge needs no extra Python packages and no configuration.

> **Important:** Take a database backup before you install Gantt Master on an Enterprise database. At installation the bridge moves existing task dates between fields (section 4.2). The move cannot be undone from the user interface.

### Install Gantt Master on Odoo Enterprise

**Purpose.** Install Gantt Master with the bridge on an Enterprise database.

**Navigation.** Apps

**Before you begin.** The Gantt Master module folders are in the addons path (see the *Gantt Master User Manual*). You have Odoo administrator rights. You have a backup.

1. Open **Apps**.
2. Search for *Gantt Master*.
3. Click **Activate** on **Gantt Master | TechKhedut**.

**Result.** Odoo installs Gantt Master and, in the same operation, Gantt Master – Enterprise Bridge. Check the result as described in section 4.3.

## 4.2 What happens to existing data at installation

Before Scheduled Start and Scheduled Finish become the Enterprise planned dates, the bridge prepares the existing tasks. It runs these steps once, in this order:

<!-- widths: 7,48,45 -->
| Step | What the bridge does | What you see afterwards |
|---|---|---|
| 1 | Every task that has an Enterprise **Start date** but no Gantt Master Scheduled Start gets the Schedule Mode *Manually Scheduled*. | Plans made earlier in Odoo's own Gantt keep their dates. Gantt Master shows these tasks as manually scheduled and does not move them until you switch them to *Auto Scheduled*. |
| 2 | Adds the Committed Deadline field and copies every existing **Deadline** into it. | The deadlines you had are kept as **Committed Deadline**. |
| 3 | For every task with a Gantt Master Scheduled Start or Scheduled Finish, writes them into the Enterprise **Start date** and **Deadline** (an empty Gantt Master date keeps the Enterprise value). A task is skipped when the result would put the start after the end. | Odoo's own Gantt now shows Gantt Master's bars. |
| 4 | Counts the skipped tasks and writes both counts to the server log. | One line in the server log (section 4.3). |
| 5 | Loads Scheduled Start and Scheduled Finish of **every** task from the Enterprise Start date and Deadline. | From now on there is one set of planned dates. |

Nothing is rescheduled at installation. A project is scheduled the first time something in it changes, or when an Administrator presses **Reschedule**.

### Consequences to be aware of

**A task that had only a Deadline now also has that date as Scheduled Finish.** On Enterprise the Deadline field is the planned end, so step 5 loads it into Scheduled Finish, and step 2 has also copied it into Committed Deadline. Such a task shows the same date as its planned finish and as its Committed Deadline. Enter a real Scheduled Start (and, if needed, a new Scheduled Finish) to plan it.

**A task whose dates clash keeps its Enterprise values.** If a task's Gantt Master start was after its existing Enterprise end, step 3 leaves it alone. Step 5 then replaces its Gantt Master dates with the Enterprise values. If the task had no Enterprise Start date, it now has no Scheduled Start: it is unscheduled in both Gantts. These tasks are the ones counted as "left" in the server log line.

**Tasks planned only in Odoo's own Gantt are Manually Scheduled.** They keep their dates exactly. Links and constraints do not move them. To let Gantt Master schedule them, set **Schedule Mode** to *Auto Scheduled* on the task's **Schedule** tab, or change the mode in the Gantt Master details panel.

## 4.3 Check the installation

### Read the bridge's install line in the server log

**Purpose.** Find out how many task dates were moved and whether any task was skipped.

**Navigation.** The Odoo server log (on Odoo.sh: the branch's **Logs**; on your own server: the log file or console output)

**Before you begin.** You need access to the server log of the installation run.

1. Open the server log of the run in which the bridge was installed.
2. Search for *Gantt Master Enterprise bridge*.
3. Read the line: `Gantt Master Enterprise bridge: <n> task dates moved, <m> left (start after end).`

**Result.** *n* is the number of tasks whose Gantt Master dates were written into the Enterprise fields. *m* is the number of tasks skipped because their start would fall after their end.

If *m* is greater than zero, find the skipped tasks and plan them again:

1. Open **Project ▸ Tasks ▸ All Tasks**.
2. In the search, choose the **Unscheduled** filter.
3. Open each task concerned and enter its **Scheduled Start** and **Scheduled Finish** on the **Schedule** tab.

The **Unscheduled** filter lists every task with an empty start or finish, so it can also show tasks that were never planned. In Gantt Master, the **Unscheduled tasks** button in the toolbar lists the same kind of tasks for one project.

## 4.4 Uninstall

When the bridge is uninstalled, whether on its own or together with Gantt Master or Project Enterprise:

<!-- widths: 35,65 -->
| Item | What happens |
|---|---|
| Enterprise **Start date** and **Deadline** | Kept. They hold the last schedule (Scheduled Start and Scheduled Finish at that moment). |
| Gantt Master **Scheduled Start** and **Scheduled Finish** (if Gantt Master stays) | Become Gantt Master's own fields again and keep their last values. From then on the two Gantts are independent. |
| **Committed Deadline** | Removed with the bridge, with all its values. |
| Deadline figures in Gantt Master (if Gantt Master stays) | Gantt Master reads Odoo's **Deadline** as the deadline again. That field holds the planned end, so the deadlines you promised no longer drive float. |

> **Warning:** The original customer deadlines are no longer in Odoo's **Deadline** field: since installation it has held the planned end. If you need the deadlines after uninstalling, keep a copy of **Committed Deadline** first.

### Keep a copy of the Committed Deadlines before uninstalling

**Purpose.** Save the promised dates, which are deleted with the bridge.

**Navigation.** Project ▸ Tasks ▸ All Tasks (list view)

**Before you begin.** You have a database backup. You can read all the tasks concerned.

1. Open **Project ▸ Tasks ▸ All Tasks** and switch to the list view.
2. Remove the default filters, so that all tasks are listed.
3. Select all records.
4. Click **Actions**, then **Export**.
5. In the **Export Data** dialog, add the fields **Committed Deadline**, **Project** and **Title** (or the fields you use to identify a task).
6. Click **Export**.

**Result.** A spreadsheet with every task's Committed Deadline. Use it to re-enter the deadlines where you need them after uninstalling.

> **Important:** Do not copy Committed Deadline into Odoo's **Deadline** field while the bridge is still installed. On Enterprise that field is the planned end: writing into it moves the task's Scheduled Finish and reschedules the project.

### Uninstall the bridge

**Purpose.** Remove the bridge from the database.

**Navigation.** Apps ▸ Gantt Master – Enterprise Bridge | TechKhedut

**Before you begin.** You have Odoo administrator rights, a database backup and a copy of the Committed Deadlines.

1. Open **Apps** and remove the **Apps** filter.
2. Search for *Enterprise Bridge* and open **Gantt Master – Enterprise Bridge | TechKhedut**.
3. Click **Uninstall**.
4. In the **Uninstall module** dialog, check the list of modules and data to be removed.
5. Click **Uninstall**.

**Result.** The bridge is removed as described in the table above.

<!-- part: III | Planning -->

# 5 Dates on Enterprise

## 5.1 Which field is which

With the bridge installed, each task has three dates that matter for planning. Odoo's screens and Gantt Master's screens use different labels for the same field:

<!-- widths: 28,24,22,26 -->
| Meaning | Label in Odoo Enterprise screens | Label in Gantt Master screens | Technical field |
|---|---|---|---|
| Planned start | **Start date** (start of the **Planned Date** range on the task form) | **Scheduled Start** (**Start** in the Gantt) | `planned_date_begin` (Gantt Master `tk_start` is the same value) |
| Planned end | **Deadline** (end of the **Planned Date** range on the task form) | **Scheduled Finish** (**Finish** in the Gantt) | `date_deadline` (Gantt Master `tk_end` is the same value) |
| Date promised to the customer | Not shown by Odoo | **Committed Deadline** on the **Schedule** tab; **Deadline** in the Gantt | `tk_deadline` |

Read every Odoo Enterprise screen with this table in mind. Wherever Odoo shows a task's **Deadline** (on the task form, in lists, on kanban cards), it shows the planned end, which is Gantt Master's Scheduled Finish. Wherever Gantt Master shows **Deadline**, it means the Committed Deadline.

## 5.2 Read the Planned Date on the task form

Odoo Enterprise changes the main area of the task form. When a task has a Start date, the form shows a **Planned Date** range: Start date → Deadline. When the task has no Start date, the same place shows a single **Deadline** field.

![Figure 5-1: The main area of the task form, with the Planned Date range](figures/FIG-05-01.png)
<!-- fig: shot=enterprise/eb_task_main | nav=Project ▸ Tasks ▸ All Tasks ▸ Practical completion | capture=The form header and main area; Planned Date highlighted | data=Riverside Office Tower, Practical completion -->

In the demo task *Practical completion*, the **Planned Date** shows "Jan 2, 2027, 5:00 PM → 5:00 PM". That range is the task's Scheduled Start → Scheduled Finish. The task is a schedule milestone, so start and finish are the same moment. The date promised for it, 29 December 2026 at 5:00 PM, is the **Committed Deadline** on the **Schedule** tab.

> **Warning:** The **Planned Date** (or **Deadline**) on the task form is the schedule, not the customer deadline. Changing it moves the task in both Gantts and reschedules the project. Record promises in **Committed Deadline** on the **Schedule** tab.

Two more Enterprise behaviours of this widget apply:

- If you clear the date on the task form, Odoo Enterprise also clears the Start date. The task then has no Scheduled Start and no Scheduled Finish: it is unscheduled in both Gantts.
- Odoo Enterprise refuses a Start date after the planned end. See chapter 10 for the two messages that can appear.

## 5.3 Set the Committed Deadline

The **Committed Deadline** field sits on the task's **Schedule** tab, in the **Dates** group, right after **Scheduled Finish**. Its help text reads: "The date promised to the customer. Finishing later shows as negative float." It is read-only for Gantt Master Viewers.

You can set it in two places. Both write the same field.

### Set the Committed Deadline on the task form

**Purpose.** Record or change the promised date of a task.

**Navigation.** Project ▸ Tasks ▸ All Tasks ▸ *task* ▸ **Schedule** tab ▸ **Dates**

**Before you begin.** You need the Gantt Master Planner or Administrator role and the right to edit the task.

1. Open the task.
2. Open the **Schedule** tab.
3. Click **Committed Deadline**.
4. Choose the date and time, or clear the field to remove the deadline.
5. Save the task.

**Result.** The task has the new Committed Deadline. Gantt Master uses it for float, the **Late** badge and the deadline figures (chapter 9).

### Set the Committed Deadline in Gantt Master

**Purpose.** Change the promised date while you plan in the Gantt.

**Navigation.** Gantt Master ▸ Gantt ▸ *project* ▸ **Task details (Enter)**

**Before you begin.** You need the Gantt Master Planner or Administrator role. The task is not a summary task (the field is disabled on summary tasks).

1. Select the task in the grid or on the timeline.
2. Click **Task details (Enter)** in the toolbar, or press **Enter**.
3. In the details panel, click **Deadline**.
4. Choose the date and time.

**Result.** Gantt Master saves the date into the task's Committed Deadline and redraws the task.

![Figure 5-2: The Gantt Master task details panel; on Enterprise its Deadline field is the Committed Deadline](figures/FIG-05-02.png)
<!-- fig: shot=core/gn_details_panel | nav=Gantt Master ▸ Gantt ▸ Riverside Office Tower ▸ select Pile driving ▸ Task details | capture=The details panel only | data=Riverside Office Tower, Pile driving -->

A task without a Committed Deadline simply has no deadline: the field is empty on the **Schedule** tab and in the details panel, and the task is never reported as late.

## 5.4 Allocated Time follows the planned dates

On Enterprise, the **Allocated Time** of a task is computed by Odoo from the planned dates and the working time of the task's assignees. Because Gantt Master's dates are now the planned dates, every move or resize of a task, whether you make it or the Gantt Master scheduler makes it, makes Odoo recompute **Allocated Time**. Gantt Master's bulk updates trigger the same recomputation.

A task without assignees, such as the milestone *Practical completion*, shows an Allocated Time of 00:00.

> **Note:** Allocated Time can still be edited by hand on the task form. The next change of the task's planned dates recomputes it.

# 6 Deadlines and Float

## 6.1 How the Committed Deadline drives float

Each project has a setting **Deadlines Drive Float** ("A task deadline caps its late finish, so missing it shows as negative float."), on by default. You find it on the project form, **Settings** tab, group **Scheduling (Gantt Master)**. With the bridge installed, the deadline it refers to is the **Committed Deadline**.

When the setting is on, the scheduler caps each task's **Late Finish** at its Committed Deadline. If the task's Scheduled Finish is later, its **Total Float (d)** becomes negative by the number of working days it is late, and the task is shown as **Critical**. When the setting is off, Committed Deadlines are still shown and still count for the **Late** badge and the "past their deadline" figure, but they do not change float.

**Example.** In the demo project the milestone *Practical completion* has a Committed Deadline of 29 December 2026, 5:00 PM, and a Scheduled Finish of 2 January 2027, 5:00 PM. Its **Schedule** tab shows, in the **Analysis** group, **Late Finish** 29 December 5:00 PM (the Committed Deadline), **Total Float (d)** *−4.00* and **Critical** ticked: on the project's Monday-to-Saturday site calendar the milestone is four working days late.

The way float, negative float and the critical path are calculated is the same as on Community and is described in the *Gantt Master User Manual*.

## 6.2 Why the deadline needs its own field

Without the bridge, the field Odoo Enterprise uses as the planned end and the field Gantt Master reads as the deadline would be the same field. Each reschedule would move the "deadline" together with the finish, and a task could never finish after its deadline. Keeping the promise in Committed Deadline means the scheduler can move the planned end freely while the promise stays where you put it, and a missed deadline stays visible as negative float.

![Figure 6-1: A task's Schedule tab on Enterprise with an empty Committed Deadline](figures/FIG-06-01.png)
<!-- fig: shot=core/gn_task_schedule | nav=Project ▸ Tasks ▸ All Tasks ▸ Pile driving ▸ Schedule | capture=Dates, Constraint, Progress and Analysis groups | data=Riverside Office Tower, Pile driving (done, no Committed Deadline) -->

In the task shown above, *Pile driving*, the Committed Deadline is empty, so the Late Finish comes from the successors and the project finish only, and the Total Float (d) is 0.00.

<!-- part: IV | Execution -->

# 7 Planning in Odoo's Own Gantt

## 7.1 A move there is a Gantt Master change

With the bridge, Odoo's own Gantt edits the same dates as Gantt Master. Moving or resizing a bar there, or changing the **Planned Date** on the task form, has the same effect as typing the new dates on the task's **Schedule** tab:

<!-- widths: 35,65 -->
| What Gantt Master does | Detail |
|---|---|
| Treats the dates as typed by you | A new finish sets the duration to the working time between start and finish on the task's calendar. On an auto-scheduled task, a new start adds the constraint **Start No Earlier Than** on that date, so the scheduler does not move the task straight back (MS Project behaviour). On a manually scheduled task no constraint is added. |
| Bumps the schedule version | Gantt Master users who have the task open get a conflict warning on their next save (section 8.2). |
| Writes the Change Log | One row per changed field, under **Scheduled Start**, **Scheduled Finish**, **Duration**, **Constraint** and **Constraint Date**, with Source **Form / List**. |
| Reschedules the project | When the change is saved, Gantt Master reschedules the project. Tasks the reschedule moves get Change Log rows with Source **Scheduler**. |

Odoo's own Gantt view of a project lists the project's top-level tasks. In a project with an outline, those are summary tasks: their dates come from their sub-tasks. Gantt Master adds no constraint when a summary task's dates are changed, and the reschedule that follows sets the summary back to the span of its sub-tasks. Move the sub-tasks instead, or plan the outline in Gantt Master.

### Move a task in Odoo's own Gantt

**Purpose.** Replan a task from Odoo's own Gantt view and keep Gantt Master's schedule consistent.

**Navigation.** Project ▸ Projects ▸ *project* ▸ Gantt view

**Before you begin.** Your Project rights allow you to edit the task. The task is not a summary task.

1. Open the project's Gantt view.
2. Drag the task's bar to its new dates, or drag its end to change the finish.
3. Open **Gantt Master ▸ Gantt** for the same project.
4. Find the task and check its new dates and its **Constraint**.
5. Open **Gantt Master ▸ Change Log** to review the change.

**Result.** The bar is in the new place in both Gantts. On an auto-scheduled task, the **Constraint** is *Start No Earlier Than* on the new start. The tasks that depend on it have been rescheduled.

> **Tip:** To undo the constraint later, set **Constraint** back to *As Soon As Possible* on the task's **Schedule** tab, or in the Gantt Master details panel.

## 7.2 Worked example: Roof structure

In the demo project *Riverside Office Tower*, the auto-scheduled task *Roof structure* was planned from 9 to 14 November 2026, 6 days, with the constraint *As Soon As Possible*. Its planned dates were moved one day later, to 10–15 November: exactly the change a drag of its bar in Odoo's own Gantt makes. The change was made by Mitchell Admin.

**Gantt Master ▸ Change Log** then shows, newest first:

![Figure 7-1: The Change Log after the move of Roof structure: rows with Source Form / List, then rows with Source Scheduler](figures/FIG-07-01.png)
<!-- fig: shot=enterprise/eb_change_log | nav=Gantt Master ▸ Change Log | capture=The list, first rows; the newest row highlighted | data=Riverside Office Tower, Roof structure moved one day later -->

<!-- widths: 22,22,28,28 -->
| Changed | Source | Before | After |
|---|---|---|---|
| Constraint | Form / List | As Soon As Possible | Start No Earlier Than |
| Constraint Date | Form / List | (empty) | 10 November 2026, 8:00 AM |
| Scheduled Start | Form / List | 9 November 2026, 8:00 AM | 10 November 2026, 8:00 AM |
| Duration | Form / List | 6.0 | 5.0 |
| Scheduled Finish | Form / List | 14 November 2026, 5:00 PM | 15 November 2026, 5:00 PM |
| Scheduled Finish | Scheduler | 15 November 2026, 5:00 PM | 14 November 2026, 5:00 PM |

How to read these rows:

- The native fields (Start date, Deadline) are logged under Gantt Master's labels **Scheduled Start** and **Scheduled Finish**, with Source **Form / List**, because the change did not come from the Gantt Master screen.
- The new start on an auto-scheduled task added **Start No Earlier Than** with the new start as **Constraint Date**.
- The new range, 10 to 15 November, holds five working days on the project's Monday-to-Saturday site calendar (15 November is a Sunday), so the **Duration** became 5.0 days.
- The reschedule then placed the finish at the end of the fifth working day, 14 November, and logged that with Source **Scheduler**. It also moved other tasks of the project, such as *Fit-out & Handover*, *Envelope*, *Commissioning* and *Practical completion*, each with its own **Scheduler** rows.

> **Note:** The **Before** and **After** columns of the Change Log show date values in UTC. In the demo database (time zone Asia/Kolkata), 8:00 AM is stored as 02:30:00 and 5:00 PM as 11:30:00.

Reading and filtering the Change Log is described in the *Gantt Master User Manual*. The Change Log menu is visible to Planners and Administrators.

## 7.3 Odoo's own planning tools

Odoo's own Gantt keeps its own tools, such as its rescheduling options. The bridge does not change them. Every date they write is treated by Gantt Master like a date you typed: on auto-scheduled tasks it adds **Start No Earlier Than**, and it triggers a Gantt Master reschedule.

> **Tip:** On projects that Gantt Master schedules, plan dependencies and rescheduling in Gantt Master, and use Odoo's own Gantt for viewing and for occasional moves. This keeps constraints to the ones you meant to set.

# 8 Planning in Gantt Master and Using Both

## 8.1 Gantt Master writes the Enterprise fields

Every change Gantt Master makes to a schedule (a drag or resize in the Gantt, an edit on the **Schedule** tab, a run of the scheduler, a levelling run) writes directly into the Enterprise **Start date** and **Deadline**. There is one write, one schedule version bump and one Change Log row per changed field. Odoo's own Gantt shows the new bars as soon as it is reloaded.

Gantt Master's toolbar, zoom levels, details panel and scheduler work as on Community. Two things differ:

- The **Deadline** field in the details panel, and the **Deadline** grid column, show and edit the Committed Deadline.
- Moving or resizing a task makes Odoo Enterprise recompute its **Allocated Time** (section 5.4).

## 8.2 Using both Gantts at the same time

Both Gantts can be open at the same time, also by different people. Because they share the dates, Gantt Master's concurrency check covers both:

- Every change in Odoo's own Gantt bumps the task's schedule version. If a planner then saves a change to the same task in Gantt Master, Gantt Master applies nothing and shows a warning bar with **Reload** and **Keep mine**. **Reload** loads the current schedule; **Keep mine** applies the planner's change over the other one.
- Odoo's own Gantt does not watch Gantt Master. After a change in Gantt Master, reload Odoo's Gantt view to see the new bars.
- To refresh Gantt Master after a change made elsewhere, click **Reload** at the right of the toolbar.

> **Tip:** Agree on one place to plan each project. Viewing in both is safe; editing the same tasks in both at the same time leads to conflict warnings.

<!-- part: V | Commercial and Analysis -->

# 9 Deadline Figures and Related Add-ons

## 9.1 Deadline-based figures on Enterprise

All of Gantt Master's deadline figures read the Committed Deadline when the bridge is installed:

<!-- widths: 32,68 -->
| Figure | With the bridge |
|---|---|
| **Late** badge on a task | Shown when the task's Scheduled Finish is after its Committed Deadline. |
| Project summary: "past their deadline" | The number of open tasks whose Scheduled Finish is after their Committed Deadline. |
| Negative float | From the Committed Deadline, when the project's **Deadlines Drive Float** is on (chapter 6). |
| Grid column **Deadline** | The Committed Deadline. The column is hidden by default; show it when you need it. |
| Details panel **Deadline** | The Committed Deadline, editable for Planners and Administrators. |
| Excel export (**Export ▸ Excel**), column **Deadline** | The Committed Deadline. |

![Figure 9-1: The Gantt Master project summary; the Risks card counts the tasks past their deadline](figures/FIG-09-01.png)
<!-- fig: shot=core/gn_summary | nav=Gantt Master ▸ Gantt ▸ Riverside Office Tower ▸ Project summary | capture=Gantt with the Summary panel; panel highlighted | data=Riverside Office Tower -->

In the demo project, the Risks card shows "1 past their deadline": the milestone *Practical completion*, which finishes after its Committed Deadline.

> **Note:** Odoo's own screens that show a task's **Deadline**, such as lists, kanban cards and Odoo's own Gantt, show the planned end. Use Gantt Master's figures, not Odoo's Deadline, to judge whether a promise is kept.

## 9.2 MS Project & Primavera add-on

If the Gantt Master – MS Project & Primavera add-on is installed, its import and export use the Committed Deadline on Enterprise:

- **Import:** the *Deadline* of each task in the imported file is written into **Committed Deadline**. The file's start and finish become the Scheduled Start and Scheduled Finish, which are the Enterprise planned dates.
- **Export:** the *Deadline* written into the file is the task's **Committed Deadline**.

On Community the same add-on uses Odoo's **Deadline**. Using the add-on is described in its own manual.

## 9.3 Duplicated tasks

When you duplicate a task, its **Committed Deadline** is not copied. Its planned dates (Start date and Deadline) are not copied either. Set a Committed Deadline on the copy if it has its own promise.

<!-- part: VI | Reference -->

# 10 Troubleshooting

## 10.1 Messages

The bridge shows no messages of its own. These messages can appear because of it:

<!-- widths: 34,33,33 -->
| Message | Cause | What to do |
|---|---|---|
| Task "‹name›": the scheduled finish is before the scheduled start. | A start and a finish were saved together with the finish before the start: on the task form, in a list, or by a move in Odoo's own Gantt. Gantt Master checks this before Odoo Enterprise does. | Enter a finish on or after the start. |
| The planned start date must be before the planned end date. | Odoo Enterprise's own check. A change left the Start date after the planned end through a path that does not send both dates, for example setting only the end earlier than the start. | Move the end after the start, or clear the start. |
| Server log: Gantt Master Enterprise bridge: ‹n› task dates moved, ‹m› left (start after end). | Written once at installation. *m* tasks were skipped because their start would fall after their end. | Find the tasks and plan them again (section 4.3). |
| A warning bar in Gantt Master with **Reload** and **Keep mine** | Someone changed the same task meanwhile, possibly in Odoo's own Gantt. | Click **Reload** to see their change, or **Keep mine** to apply yours over it. |

## 10.2 Situations

### The two Gantts show different bars

The bridge is not installed, or one of the views is not up to date.

1. Check that the bridge is installed (chapter 3).
2. Reload both views: click **Reload** in Gantt Master, and reload the page of Odoo's own Gantt.
3. Compare the same level of the outline: Odoo's own Gantt lists the top-level tasks, so collapse Gantt Master with **Collapse all**.

**Result.** With the bridge installed and both views reloaded, the bars agree.

### A deadline seems to be missing after installation

The deadline was copied into **Committed Deadline** at installation. Odoo's **Deadline** field now holds the planned end.

1. Open the task and its **Schedule** tab.
2. Read **Committed Deadline**.

**Result.** The old deadline is there. If the task had only a Deadline before installation, it is also the task's Scheduled Finish (section 4.2).

### A task turned Manually Scheduled after installation

The task had an Enterprise Start date but no Gantt Master dates when the bridge was installed, so the bridge kept its dates and made it manually scheduled.

1. Open the task's **Schedule** tab.
2. Set **Schedule Mode** to *Auto Scheduled*.
3. Save the task.

**Result.** Gantt Master schedules the task from its links and constraints at the next reschedule.

### I cannot edit Committed Deadline

You have the Gantt Master Viewer role, or no Gantt Master role. The **Schedule** tab is read-only for Viewers and hidden without a role. Ask your administrator for the Gantt Master Planner role.

### A task has no bar in either Gantt after its date was cleared

Clearing the **Planned Date** on the task form clears the Start date too (section 5.2). Enter **Scheduled Start** and **Scheduled Finish** again on the **Schedule** tab, or find the task with the **Unscheduled tasks** button in Gantt Master.

### A move in Odoo's own Gantt added a constraint I did not want

On an auto-scheduled task a new start always adds **Start No Earlier Than** (section 7.1). Set **Constraint** back to *As Soon As Possible* on the **Schedule** tab.

### The Allocated Time of a task changed by itself

Odoo Enterprise recomputes **Allocated Time** whenever the planned dates change, including changes made by the Gantt Master scheduler (section 5.4).

# 11 Glossary

<!-- widths: 25,75 -->
| Term | Meaning |
|---|---|
| Auto-install module | A module Odoo installs on its own as soon as all the modules it depends on are installed. |
| Committed Deadline | The date promised to the customer (`tk_deadline`). Added by the bridge. Finishing later shows as negative float. |
| Deadline (Odoo Enterprise) | Odoo's task field `date_deadline`. On Enterprise it is the planned end of the task; with the bridge, it is the Scheduled Finish. |
| Deadline (Gantt Master) | In Gantt Master screens on Enterprise, the Committed Deadline. |
| Negative float | Total float below zero: the task cannot meet a deadline or constraint. |
| Odoo's own Gantt | The Gantt view of Odoo Enterprise (Project Enterprise), opened from a project's view switcher. |
| Planned Date | The range shown on the Enterprise task form: Start date → Deadline. With the bridge, Scheduled Start → Scheduled Finish. |
| Scheduled Finish | Gantt Master's planned end. With the bridge, the same value as Odoo's Deadline. |
| Scheduled Start | Gantt Master's planned start. With the bridge, the same value as Odoo's Start date. |
| Schedule version | A counter on each task, bumped on every change of start, finish or duration, used to detect concurrent edits. |
| Start date | Odoo Enterprise's planned start of a task (`planned_date_begin`). |
| Start No Earlier Than | A constraint: the task does not start before its Constraint Date. Added when you move the start of an auto-scheduled task. |

# Appendix A Menu Map

The bridge has no menus of its own. Its effects appear in these places:

```
Apps
└── Gantt Master – Enterprise Bridge | TechKhedut      install status, Uninstall

Project ▸ Projects ▸ <project> ▸ Gantt view          Odoo's own Gantt
└── bars                                             Scheduled Start → Scheduled Finish

Project ▸ Tasks ▸ All Tasks ▸ <task>
├── Planned Date (or Deadline)                       Scheduled Start → Scheduled Finish
├── Allocated Time                                   recomputed by Enterprise from the planned dates
└── Schedule tab ▸ Dates
    ├── Scheduled Start                              = Enterprise Start date
    ├── Scheduled Finish                             = Enterprise Deadline (planned end)
    └── Committed Deadline                           added by the bridge

Project ▸ Projects ▸ <project> ▸ Settings tab ▸ Scheduling (Gantt Master)
└── Deadlines Drive Float                            caps late finish at the Committed Deadline

Gantt Master ▸ Gantt
├── Task details panel ▸ Deadline                    = Committed Deadline
├── Grid column Deadline                             = Committed Deadline
├── Project summary ▸ Risks ▸ past their deadline    counts tasks finishing after it
└── Export ▸ Excel ▸ column Deadline                 = Committed Deadline

Gantt Master ▸ Change Log                               native moves logged as Scheduled Start / Finish

Gantt Master ▸ Schedule ▸ Import & Export               (MS Project & Primavera add-on)
└── file Deadline                                    ↔ Committed Deadline
```

# Appendix B Field Reference

## B.1 Fields

All three fields are on the task (`project.task`).

<!-- widths: 20,17,13,50 -->
| Label | Technical name | Type | Definition and help |
|---|---|---|---|
| Scheduled Start | `tk_start` | Date and time | Gantt Master's field, made the same value as Odoo Enterprise's **Start date** (`planned_date_begin`). Editable; writing it writes the Start date. |
| Scheduled Finish | `tk_end` | Date and time | Gantt Master's field, made the same value as Odoo Enterprise's **Deadline** (`date_deadline`). Editable; writing it writes the Deadline. |
| Committed Deadline | `tk_deadline` | Date and time | New field. Help: "The date promised to the customer. Finishing later shows as negative float." Not copied when a task is duplicated. Shown on the **Schedule** tab after **Scheduled Finish**; read-only for users who cannot plan in Gantt Master. |

## B.2 How Gantt Master finds the dates

Gantt Master asks three questions of every task model. The bridge changes the answers:

<!-- widths: 26,37,37 -->
| Question | Without the bridge (Community) | With the bridge (Enterprise) |
|---|---|---|
| Which fields hold the start, the finish and the deadline? | Scheduled Start, Scheduled Finish, Odoo's Deadline | Scheduled Start, Scheduled Finish, Committed Deadline |
| Which fields count as a schedule change (bump the schedule version)? | Scheduled Start, Scheduled Finish, Duration, Duration Unit | Odoo's Start date and Deadline, Duration, Duration Unit, so a move in either Gantt counts once |
| Under which label is a change logged? | The field's own label | Changes of Odoo's Start date and Deadline are logged as **Scheduled Start** and **Scheduled Finish** |

## B.3 Constraints

The bridge adds no constraints of its own. Two checks guard the planned dates:

<!-- widths: 30,70 -->
| Check | Message |
|---|---|
| Gantt Master, when start and finish are saved together | Task "‹name›": the scheduled finish is before the scheduled start. |
| Odoo Enterprise, in the database | The planned start date must be before the planned end date. |

# Appendix C Status Reference

## C.1 Schedule Mode

The bridge adds no statuses. It sets one existing Gantt Master field at installation:

<!-- widths: 25,40,35 -->
| Schedule Mode | Meaning | Set by the bridge |
|---|---|---|
| Auto Scheduled | The scheduler places the task from its links, constraints and calendar. The default. | Never changed by the bridge. |
| Manually Scheduled | The task keeps the dates you give it; the scheduler does not move it. | At installation, for every task with an Enterprise Start date and no Gantt Master Scheduled Start. |

## C.2 Task conditions related to deadlines

<!-- widths: 28,72 -->
| Condition | When it applies on Enterprise |
|---|---|
| **Late** | Scheduled Finish is after the Committed Deadline. |
| Past their deadline (summary) | An open task is Late. |
| Negative float | Deadlines Drive Float is on, and the Scheduled Finish is after the Committed Deadline (or a constraint cannot be met). |
| Unscheduled | Scheduled Start or Scheduled Finish is empty, which is also the case when Odoo's Planned Date is cleared. |

Task stages and task states (for example *In Progress* or *Done*) are Odoo's own and are not changed by the bridge.

# Appendix D Document Names and Sequences

The bridge creates no documents, sequences, scheduled actions, system parameters or demo data. These default values are related to it:

<!-- widths: 35,65 -->
| Value | Default |
|---|---|
| Committed Deadline of a new task | Empty |
| Committed Deadline of a duplicated task | Empty (not copied) |
| Start date and Deadline of a duplicated task | Empty (not copied by Odoo) |
| Schedule Mode of a new task | Auto Scheduled |
| Constraint of a new task | As Soon As Possible |
| Deadlines Drive Float of a project | On |
| Change Log Source of a change made on a form, in a list or in Odoo's own Gantt | Form / List |

# Appendix E Changes from the Previous Documentation

Version 1.0 of this documentation was section 11.1 of the combined Gantt Master User Guide, with notes in INSTALL.md. Checked against the code of version 19.0.1.0.1, it was correct but incomplete. This manual adds:

<!-- widths: 40,60 -->
| Topic | Added or corrected in this manual |
|---|---|
| Deadline figures | The Committed Deadline drives float only when the project's **Deadlines Drive Float** is on. It also feeds the details panel's Deadline, the Deadline grid column, the Excel export and the "past their deadline" figure (chapters 6 and 9). |
| Installation, tasks with only a Deadline | These tasks now also show that date as their Scheduled Finish (section 4.2). |
| Installation, clashing tasks | Tasks skipped at installation keep their Enterprise values and lose their Gantt Master start; how to find them (sections 4.2 and 4.3). |
| Task form | On Enterprise, the **Planned Date** (or **Deadline**) on the task form is the schedule, not the customer deadline (section 5.2). |
| Allocated Time | Recomputed by Enterprise whenever Gantt Master moves or resizes a task (section 5.4). |
| Messages | Odoo Enterprise's "The planned start date must be before the planned end date." can appear (chapter 10). |
| MS Project & Primavera add-on | Imports and exports the Committed Deadline on Enterprise (section 9.2). |
| Duplicating tasks | The Committed Deadline is not copied (section 9.3). |
| Uninstalling | Keep a copy of the Committed Deadlines first; the procedure (section 4.4). |
| Worked example | Replaced by the verified move of *Roof structure* with its Change Log rows (section 7.2). |
| INSTALL.md, "You get two modules" | Gantt Master now comes as four modules: Gantt Master, the Enterprise Bridge, the AI Planner and the MS Project & Primavera add-on (chapter 3). Only the bridge installs by itself. |
