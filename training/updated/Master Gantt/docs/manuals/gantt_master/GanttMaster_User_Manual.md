---
title: User Manual
product: Gantt Master
product_full: Gantt Master | TechKhedut (tk_gantt_neo)
subtitle: Critical path scheduling, workload, baselines and earned value for Odoo Project
version: 19.0.1.2.1
platform: Odoo 19 Community and Enterprise
publisher: TechKhedut Inc.
website: www.techkhedut.com
support: www.techkhedut.com
date: 28 October 2026
doc_id: TK-GM-UM-19
copyright: © 2020–2026 TechKhedut Inc. All rights reserved.
legal: Odoo is a trademark of Odoo S.A. TechKhedut is not affiliated with Odoo S.A.
icon: ../_build/icons/gantt_master.png
header: Gantt Master — User Manual
---

# Document Control

## Revision history

<!-- widths: 12,18,22,48 -->
| Version | Date | Source | Changes |
|---|---|---|---|
| 1.0 | 2 October 2026 | docs/USER_GUIDE.md, INSTALL.md, MIGRATION.md, module README | Combined guide for the core module and all add-ons. |
| 2.0 | 28 October 2026 | This manual | First manual of the core module on its own. Rewritten against the code of Gantt Master 19.0.1.2.1, after earned value and timesheet costs were merged into the core on 27 October 2026. Each add-on (Enterprise Bridge, MS Project & Primavera, AI Planner) now has its own manual. Appendix E lists what changed against version 1.0. On 28 October 2026 the product was renamed from Gantt Neo to Gantt Master (technical names unchanged). |

## Audience

<!-- widths: 22,40,38 -->
| Reader | What they do | Read first |
|---|---|---|
| Project manager, planner | Builds and keeps the schedule: durations, links, constraints, resources, baselines, progress | Chapters 3, 6–14 |
| Team member, stakeholder (Viewer) | Opens the Gantt read-only, follows the critical path, exports the chart | Chapters 1, 2, 6, 9, 14, 15 |
| Gantt Master administrator | Grants roles, configures settings, themes and columns, reschedules and levels projects | Chapters 2, 4, 5, 10, 13, 17 |
| Project controller, finance | Sets hourly costs, reads earned value and the S-curve | Chapters 11, 15, 16 |
| Odoo implementer, support | Installs, upgrades, troubleshoots | Chapters 4, 5, 17 and the appendices |

## About the screenshots

> **Note:** The screenshots were taken on 28 October 2026 from an Odoo 19 Enterprise database with the Gantt Master demo data (projects *Riverside Office Tower*, *ERP Rollout – Phase 2* and *Product Launch Q1*), in a 1600 × 1000 browser window, light mode, theme **Sky**. The demo dates follow the day the demo was installed, and a few tasks were moved while the screenshots were taken, so the dates and float figures in your database, and from one screenshot to the next, can differ. On Community the screens look the same, except where a chapter says otherwise. A gold frame marks the control a step talks about.

## Conventions

<!-- widths: 30,35,35 -->
| Notation | Meaning | Example |
|---|---|---|
| App ▸ Menu ▸ Item | A menu path | Gantt Master ▸ Schedule ▸ Baselines |
| **Bold** | A button, field, tab, menu item, status or key, exactly as on screen | Click **Capture**. Press **L**. |
| *Italic* | A value you type or choose | Type *Contract Baseline*. |
| `Code` | A technical name, system parameter or file name | `tk_gantt_neo.auto_reschedule` |
| Ctrl | Ctrl on Windows and Linux, Cmd on macOS | Ctrl+Z |

Procedures always follow the same order: **Purpose**, **Navigation**, **Before you begin**, the numbered steps, and the **Result**.

<!-- toc -->

<!-- part: I | Getting Started -->

# 1 Introduction

> **Note:** Gantt Master was called Gantt Neo up to October 2026. Only the name changed: the technical module names still start with `tk_gantt_neo`, and the Gantt is still at the address `/odoo/gantt-neo`.

Gantt Master is the scheduling engine for Odoo Project. It turns the tasks of a project into a schedule calculated with the critical path method: every task gets dates from its duration, its links and the working calendar, and you see at once which tasks drive the finish date and how much each one can slip. It works on Odoo 19 Community and Enterprise, and it keeps Odoo's own task fields (Blocked By, assignees, deadlines, allocated time) in step with the schedule.

![Figure 1-1: The Gantt Master chart of the demo project Riverside Office Tower](figures/FIG-01-01.png)
<!-- fig: shot=core/gn_overview | nav=Gantt Master ▸ Gantt, project Riverside Office Tower | capture=Full window, Weeks zoom, task Formwork L1 selected, grid widened to all default columns | data=Demo project Riverside Office Tower -->

## 1.1 What Gantt Master does

<!-- widths: 28,72 -->
| Area | What you get |
|---|---|
| Scheduling | Critical path method on working calendars: four link types (Finish to Start, Start to Start, Finish to Finish, Start to Finish) with lag and lead, eight constraint types, deadlines, automatic or manual scheduling, rescheduling with a preview. |
| Analysis | Total and free float, negative float, the critical path, the driving path behind any task, a project summary with finish, progress, risks and milestones. |
| Editing | A fast Gantt chart (tested with 10,000 tasks): drag, resize, link with the mouse or the keyboard, undo and redo, protection against two people changing the same tasks. |
| Resources | Assignments of people and equipment with units, workload in hours net of time off and of other projects, resource levelling with a preview, effort-driven durations. |
| Baselines | Up to 11 baselines per project, ghost bars under the tasks, variance in working days. |
| Earned value | Hourly costs per person, equipment or assignment, fixed costs, cost baselines; PV, EV, AC, SPI, CPI, EAC, ETC, VAC, TCPI; weekly snapshots and the S-curve. With Odoo Timesheets the timesheets are the actual cost. |
| Output | PDF (A3 or A4 landscape), PNG, SVG and Excel exports; an audit log of every schedule change. |
| Interface | Nine themes (WCAG 2.2 AA, High Contrast AAA), English, Spanish, French, Arabic, Portuguese and German, right-to-left layouts. |

## 1.2 The Gantt Master family

Gantt Master is one core module and three add-ons. This manual covers the core module. Each add-on has its own manual.

<!-- widths: 34,22,44 -->
| Module | Installs | Adds |
|---|---|---|
| Gantt Master (`tk_gantt_neo`) | From Apps | Everything in this manual, earned value and timesheet costs included. |
| Gantt Master – Enterprise Bridge (`tk_gantt_neo_enterprise`) | By itself, on Odoo Enterprise with Project | One set of planned dates for Gantt Master and Odoo's Enterprise Gantt; a separate **Committed Deadline** field. |
| Gantt Master – MS Project & Primavera (`tk_gantt_neo_exchange`) | From Apps, optional | Import of MS Project XML and Primavera P6 XER files, export to MS Project XML, milestone calendars. |
| Gantt Master – AI Planner (`tk_gantt_neo_ai`) | From Apps, optional | AI status reports, schedule risk from Monte Carlo runs, delay narratives and what-if answers. |

## 1.3 How the pieces fit

Gantt Master does not replace Odoo Project: tasks stay Odoo tasks. It adds a **Schedule** tab to the task, a **Gantt** button and a few fields to the project, and its own app with the Gantt chart and the schedule records.

```
Odoo Project task ──┐                         ┌── Gantt Master ▸ Gantt (chart, workload, summary)
  duration, links,  │   scheduling engine     │
  constraints,      ├──► (critical path on    ├── task fields: Scheduled Start / Finish,
  calendar,         │    working calendars)   │   float, critical, driving links
  assignments ──────┘                         └── Change Log, baselines, earned value
```

Every change that affects dates (a duration, a link, a calendar, a constraint) reschedules the project when it is saved, so the Gantt, the task form and the reports always agree.

## 1.4 Key ideas in one page

- **Duration** is working time on the task's calendar, in hours, days or weeks. Nights, weekends and holidays do not count.
- **Links** say which task waits for which. A task starts as soon as its links, its constraint and the status date allow.
- **Float** is how many working days a task can slip. *Total float* protects the project finish; *free float* protects the next task. A task with no float, or less, is **critical**.
- **Negative float** means a deadline or a constraint can no longer be met: the plan is late before it starts.
- A **baseline** freezes the plan, so you can see later what moved and by how many working days.
- **Earned value** compares the budget of the work done with the money spent and the work planned.

The glossary (chapter 18) defines every term.

# 2 Roles and Access

Gantt Master has three roles. Each role includes the one before it. A user without any Gantt Master role keeps their normal Odoo Project rights but does not see the Gantt Master app.

## 2.1 The three roles

<!-- widths: 18,30,52 -->
| Role | Description on the user form | Typical user |
|---|---|---|
| **Viewer** | "Opens Gantt Master read-only. Project rights on the task form still apply." Includes the Project **User** right. | Team members, clients' representatives, management |
| **Planner** | "Moves tasks, edits links and assignments, captures baselines." | Planners, project managers |
| **Administrator** | "Reschedules and levels projects, deletes baselines, configures themes, columns and settings." The Odoo administrator gets this role at installation. | Planning lead, PMO |

> **Important:** A user who is **Viewer** but not **Planner** cannot create tasks or sub-tasks anywhere, the Project app included. Odoo then shows "Gantt Master Viewers cannot create tasks or sub-tasks. Ask an administrator for the Gantt Master Planner role." Users who only need Project, without Gantt Master, should have no Gantt Master role at all.

### Give a user a Gantt Master role

**Purpose.** Let a person open or edit schedules in Gantt Master.

**Navigation.** Settings ▸ Users & Companies ▸ Users

**Before you begin.** You need the Odoo **Administration: Settings** right.

1. Open the user.
2. Open the **Access Rights** tab.
3. Under **SERVICES**, set **Gantt Master** to *Viewer*, *Planner* or *Administrator*.
4. Click **Save**.

**Result.** The user sees the **Gantt Master** app at the next page load, with the menus of their role.

![Figure 2-1: The Gantt Master role on the user form, in the Services section of Access Rights](figures/FIG-02-01.png)
<!-- fig: shot=core/gn_user_rights | nav=Settings ▸ Users & Companies ▸ Users ▸ Diya Patel ▸ Access Rights | capture=User form, Access Rights tab with the Gantt Master field | data=Demo user Diya Patel (Planner) -->

## 2.2 Menus by role

<!-- widths: 46,13,13,14,14 -->
| Menu or element | Viewer | Planner | Administrator | Administrator + Odoo Settings |
|---|---|---|---|---|
| Gantt Master (app), Gantt Master ▸ Gantt | ✔ | ✔ | ✔ | ✔ |
| Gantt Master ▸ Schedule ▸ Dependencies, Assignments, Baselines, Earned Value | ✔ (read) | ✔ | ✔ | ✔ |
| Gantt Master ▸ Change Log | – | ✔ | ✔ | ✔ |
| Gantt Master ▸ Configuration ▸ Themes, Grid Columns, Saved Views | – | – | ✔ | ✔ |
| Gantt Master ▸ Configuration ▸ Settings | – | – | – | ✔ |
| Project form: **Gantt** button, **Baselines** and **Earned Value** smart buttons, **Scheduling (Gantt Master)** group, **Earned Value** tab | ✔ | ✔ | ✔ | ✔ |
| Project form: **Capture Baseline**, **Record Earned Value Now** | – | ✔ | ✔ | ✔ |
| Project form: **Reschedule**, **Level Resources** | – | – | ✔ | ✔ |
| Task form: **Schedule** tab | read-only | ✔ | ✔ | ✔ |
| Task search filters **Critical**, **Schedule Milestones**, **Unscheduled** | ✔ | ✔ | ✔ | ✔ |

The add-ons add **Gantt Master ▸ Schedule ▸ Import & Export** (Administrator, MS Project & Primavera) and **Gantt Master ▸ AI Reports** (Viewer and up, AI Planner).

## 2.3 What each role can do

<!-- widths: 52,12,12,12,12 -->
| Action | Viewer | Planner | Admin. | Enforced by |
|---|---|---|---|---|
| Open the Gantt, the Summary, earned value figures; export PDF, PNG, SVG, Excel | ✔ | ✔ | ✔ | role check |
| Keep your own view (zoom, toggles, theme, widths) | ✔ | ✔ | ✔ | saved view |
| Move, resize, link, assign, change progress in the Gantt | – | ✔ | ✔ | role check |
| See a task's change history and the Change Log | – | ✔ | ✔ | role check |
| Create tasks and sub-tasks (also in Project) | – | ✔ | ✔ | task create check |
| Create, change and delete links and assignments | – | ✔ | ✔ | access rights |
| Capture a baseline, make a baseline active, edit baseline lines | – | ✔ | ✔ | access rights |
| Delete baselines and earned value snapshots | – | – | ✔ | access rights |
| Record an earned value snapshot | – | ✔ | ✔ | access rights |
| Reschedule and level a project | – | – | ✔ | buttons and access rights |
| Edit themes, grid columns, everyone's saved views | read | read | ✔ | access rights |
| Change the Gantt Master settings | – | – | with Odoo Settings | menu and settings |
| Edit or delete Change Log entries | nobody | nobody | nobody | by design |

## 2.4 Which projects you see

Gantt Master follows Odoo's project privacy. You see the schedule of a project, its links, assignments, baselines, change log and earned value when its visibility is *All internal users* or *All internal users and invited portal users*, or when you follow it. Links and assignments need both tasks to be visible. Project administrators see all links, assignments, baselines and change log entries; for earned value snapshots they also need to follow private projects. Saved views are private to each user; Gantt Master administrators see all of them. In a multi-company database you see the records of the companies selected in the company switcher.

> **Note:** The **Schedule** tab of the task form is read-only for Viewers in Gantt Master's screens. A Viewer still has Odoo's Project **User** rights, so changing a task's **Blocked By** or **Assignees** in Project still creates or removes the matching Gantt Master links and assignments.

# 3 Quick Start

This chapter takes a project from a list of tasks to a working schedule with a baseline. It assumes Gantt Master is installed and you are a Gantt Master **Administrator** (chapter 2).

### Schedule a project in ten steps

**Purpose.** Get a first critical-path schedule and a baseline to compare against.

**Navigation.** Project ▸ *your project*

**Before you begin.** The project has tasks. The company has a working schedule (Odoo creates *Standard 40 hours/week*).

1. Open the project form and open the **Settings** tab.
2. Under **Scheduling (Gantt Master)**, choose the **Scheduling Calendar** (empty means the company's working time) and set the **Status Date** to today.
3. Open a task, open its **Schedule** tab and type its **Duration**, for example *5* **Days**.
4. Repeat for the other tasks. Tick **Schedule Milestone** on events with no duration, such as a sign-off.
5. Link the tasks: on each task's **Schedule** tab, add a line under **Predecessors** (type **Finish to Start** unless the work overlaps). Odoo's **Blocked By** tab gives the same result.
6. Click **Save**. Gantt Master schedules the project when the task is saved.
7. Go back to the project and click **Gantt** in the header.
8. Check the red bars: they are the critical path. Turn on **Float** in the toolbar to see the slack of the other tasks.
9. Click **Export**, then **Capture baseline…**, and click **Capture**.
10. Open the **Project summary** panel (the gauge icon in the toolbar) to see the finish, the progress and the risks.

**Result.** The project has dates on every task, a critical path, float figures and an active baseline. From now on every change reschedules the project, and the baseline shows how far each task has moved.

![Figure 3-1: The Scheduling (Gantt Master) group on the project's Settings tab](figures/FIG-03-01.png)
<!-- fig: shot=core/gn_project_settings | nav=Project ▸ Riverside Office Tower ▸ Settings tab | capture=Settings tab scrolled to Scheduling (Gantt Master); Status Date framed | data=Demo project Riverside Office Tower -->

> **Tip:** Existing Odoo data is reused. At installation Gantt Master turns every **Blocked By** pair into a Finish-to-Start link and every assignee into a 100 % assignment, so a project that already used task dependencies only needs durations.

<!-- part: II | Setup -->

# 4 Installation and Upgrade

## 4.1 Requirements

<!-- widths: 30,70 -->
| Item | Requirement |
|---|---|
| Odoo | 19.0, Community or Enterprise |
| Odoo apps | Project (installed automatically). Resources, Discuss and the web client come with it. |
| Optional | Timesheets (`hr_timesheet`): timesheet hours become the actual cost in earned value, the employee's hourly cost becomes a default rate, and logged hours count a task as under way. Nothing to configure. |
| Python | No extra package. The Excel export uses `xlsxwriter`, which comes with Odoo. |
| Browser | A current Chrome, Edge, Firefox or Safari. The toolbar shows its labels from 1600 px of window width; narrower windows show icons with tooltips. |

## 4.2 Install Gantt Master

**Purpose.** Add the Gantt Master app to the database.

**Navigation.** Apps

**Before you begin.** The module folder is on the server's addons path and the apps list has been updated (Apps ▸ Update Apps List, developer mode).

1. In **Apps**, remove the **Apps** filter and search for *Gantt Master*.
2. On **Gantt Master | TechKhedut**, click **Activate**.
3. Wait for the page to reload.

**Result.** The **Gantt Master** app appears in the main menu. The Odoo administrator is a Gantt Master **Administrator**. On Odoo Enterprise the **Gantt Master – Enterprise Bridge** installs with it.

![Figure 4-1: The Gantt Master modules in Apps (filter Installed)](figures/FIG-04-01.png)
<!-- fig: shot=enterprise/eb_apps | nav=Apps, filter Installed, search Gantt Master | capture=Apps list view with the Gantt Master modules | data=Enterprise database with all four modules -->

## 4.3 What the installation does

- Creates the three roles, the settings with their default values, nine themes, 27 grid columns, three scheduled actions and the PDF report formats.
- Turns every task **Blocked By** pair into a Finish-to-Start link without lag (pairs across companies are skipped and logged on the server).
- Turns every task assignee into a 100 % assignment on the user's resource in the task's company. A missing resource is created with the company's working time.
- Moves nothing: tasks have no Gantt Master dates yet. A task gets dates as soon as it has a start, a duration or the **Schedule Milestone** flag.

## 4.4 Upgrade

Upgrade from Apps (**Upgrade** on the module) or with `odoo-bin -u tk_gantt_neo`. Data migrations run by themselves.

> **Important:** Up to version 19.0.1.1, earned value and timesheet costs were separate modules (`tk_gantt_neo_evm`, `tk_gantt_neo_timesheet`). Upgrading to 19.0.1.2.0 moves their data into Gantt Master, keeps every record (rates, fixed costs, cost baselines, snapshots) and marks the old modules as uninstalled. Remove their old folders from the addons path after the upgrade.

## 4.5 Uninstall

Uninstalling removes Gantt Master's fields and records: scheduled dates, float, links, assignments, baselines, change log, earned value snapshots, cost fields, the resources' hourly cost, saved views, themes and grid columns. Odoo's own **Blocked By**, assignees, deadlines and allocated time stay. Export what you want to keep (chapter 14) before you uninstall.

# 5 Configuration

## 5.1 Gantt Master settings

**Navigation.** Gantt Master ▸ Configuration ▸ Settings (or Settings ▸ **Gantt Master**)

You need the Gantt Master **Administrator** role and Odoo's **Administration: Settings** right. The page has three blocks.

![Figure 5-1: The Gantt Master settings](figures/FIG-05-01.png)
<!-- fig: shot=core/gn_settings | nav=Gantt Master ▸ Configuration ▸ Settings | capture=Settings page on the Gantt Master block | data=Default values -->

<!-- widths: 22,48,14,16 -->
| Setting | What it does | Default | Parameter |
|---|---|---|---|
| **Critical Path** ▸ **Critical Float (days)** | "Tasks with this much total float or less are critical." 0 means only tasks with zero or negative float. | 0 | `tk_gantt_neo.critical_float_days` |
| **Reschedule Automatically** | "Every change of dates, durations, links or calendars reschedules the project when it is saved. Off: only the Reschedule button does." | On | `tk_gantt_neo.auto_reschedule` |
| **Honor Constraint Dates** | "On (MS Project default): a Must Start On or No Later Than date wins over links, and the conflict shows as negative float. Off: links win." | On | `tk_gantt_neo.honor_constraints` |
| **Lag Calendar** | "Which working time counts the lag of a dependency." *Successor Calendar*, *Predecessor Calendar*, *Project Calendar* or *24-Hour Calendar*. | Successor Calendar | `tk_gantt_neo.lag_calendar` |
| **Working Time Without a Calendar** | "Hours per day and days per week for tasks that have no calendar." | 8 h/day, 5 days/week | `…default_hours_per_day`, `…default_days_per_week` |
| **Baselines per Project** | "11 = a baseline plus Baseline 1 to 10, as in MS Project." | 11 | `tk_gantt_neo.max_baselines` |
| **Undo Steps** | "How many edits can be undone in the Gantt." | 100 | `tk_gantt_neo.undo_limit` |
| **Default Theme** | "Theme for users who have not picked one." | Sky | (stored on the theme) |
| **Keep Change Log** | "Days to keep schedule changes. 0 = keep forever." | 0 | `tk_gantt_neo.change_log_retention_days` |

> **Warning:** Known defect in 19.0.1.2.1: unticking **Reschedule Automatically** or **Honor Constraint Dates** and saving does not switch them off. Odoo deletes the system parameter when a box is unticked, and Gantt Master reads a missing parameter as *on*. The box shows unticked, but the projects still reschedule automatically and constraint dates still win. Use the procedure below instead. Likewise, **Undo Steps** has no effect (the Gantt always keeps 100 steps), and a **Baselines per Project** of *0* falls back to 11.

### Switch off automatic rescheduling (workaround)

**Purpose.** Reschedule only when an administrator presses **Reschedule**, for example during a large data clean-up.

**Navigation.** Settings ▸ Technical ▸ Parameters ▸ System Parameters (developer mode)

**Before you begin.** Activate the developer mode (Settings ▸ **Activate the developer mode**).

1. Search for *tk_gantt_neo.auto_reschedule*.
2. If the parameter is missing, click **New** and type the key *tk_gantt_neo.auto_reschedule*.
3. Set **Value** to *False*.
4. Click **Save**.

**Result.** Changes no longer reschedule the project; the Gantt still shows them. **Reschedule** (chapter 13) and the nightly float update keep working. Set the value back to *True* to switch it on again. The same procedure with `tk_gantt_neo.honor_constraints` switches off **Honor Constraint Dates**.

### Advanced parameters

Two parameters exist only as system parameters. They set how much working time Gantt Master loads around a project; it extends the window by itself when needed.

<!-- widths: 46,14,40 -->
| Parameter | Default | Meaning |
|---|---|---|
| `tk_gantt_neo.horizon_days_before` | 30 | Days of calendar loaded before the project start |
| `tk_gantt_neo.horizon_days_after` | 365 | Days loaded after it (extended in steps of 183 days) |

## 5.2 Project settings

**Navigation.** Project ▸ *project* ▸ **Settings** tab ▸ **Scheduling (Gantt Master)**

<!-- widths: 26,74 -->
| Field | Meaning |
|---|---|
| **Scheduling Calendar** | "Working time used to schedule the tasks of this project. Empty = the company's working time. A task can override it." |
| **Status Date** | "Progress is reported up to this moment. Work that is not done yet is never scheduled before it." Also the moment of the Summary figures and of earned value. |
| **Deadlines Drive Float** | "A task deadline caps its late finish, so missing it shows as negative float." On by default. |
| **Active Baseline** | The baseline used for ghost bars, variance and earned value (read-only; change it on the baseline). |

Odoo's own **Start Date** (the first date of **Planned Date** on the project) is the project start when it is set: no task starts before it. Without it, the project starts with its earliest task. Changing any of these fields reschedules the project.

## 5.3 Working calendars and time off

Gantt Master schedules on Odoo's working schedules. A task uses, in this order: its own **Task Calendar** (Schedule tab), the project's **Scheduling Calendar**, then the working time of the company. Resource calendars do not move task dates; they set the capacity used by the workload and by levelling.

**Navigation.** Settings ▸ Technical ▸ Resource ▸ **Working Schedules** (developer mode)

- **Working Hours** tab: the attendances. A finish lands at the end of the last working hour (8 hours from Monday 08:00 end on Monday 17:00 with a lunch break from 12:00 to 13:00).
- **Global Time Off** (public holidays) on a working schedule reschedules every project that uses it.
- A person's time off (Settings ▸ Technical ▸ Resource ▸ **Resource Time Off**, or the Time Off app) changes only their capacity in the workload.

> **Note:** A calendar with no working time within about four years makes scheduling fail with "Gantt Master cannot schedule ‹project›: The working calendar has no working time after ‹date›." Give the schedule its attendances back, or pick another calendar.

## 5.4 Resources and hourly costs

People are Odoo users with a resource; equipment is a resource of type **Material**. The workload and levelling use the resource's **Working Time** and time off. The **Hourly Cost** that Gantt Master adds to the resource form is the default rate for earned value: "What an hour of this person or this equipment costs. An assignment can set its own rate."

**Navigation.** Settings ▸ Technical ▸ Resource ▸ **Resources** (developer mode)

![Figure 5-2: Hourly Cost on the resource form](figures/FIG-05-02.png)
<!-- fig: shot=core/gn_resource_form | nav=Settings ▸ Technical ▸ Resource ▸ Resources ▸ Kabir Mehta | capture=Resource form, Hourly Cost framed | data=Demo resource Kabir Mehta, 55.00 per hour -->

> **Note:** On Community without the Employees app, Odoo lets only the superuser edit resources. Install Employees and give the **Employees: Officer** right, or set the rate on each assignment (the **Hourly Cost** column of Gantt Master ▸ Schedule ▸ Assignments, which Planners can edit).

## 5.5 Themes

Nine themes ship with Gantt Master: **Sky** (default), **Light**, **Dark**, **High Contrast**, **Ocean**, **Forest**, **Sunset**, **Slate** and **Construction Site**. Each user picks a theme in the Gantt toolbar; the choice is kept in their saved view. Users who never picked one get the default theme, or **Dark** when Odoo is in dark mode.

**Navigation.** Gantt Master ▸ Configuration ▸ Themes

![Figure 5-3: The shipped themes](figures/FIG-05-03.png)
<!-- fig: shot=core/gn_themes | nav=Gantt Master ▸ Configuration ▸ Themes | capture=Themes list | data=Shipped themes -->

### Create a company theme

**Purpose.** Give the Gantt your brand colours.

**Navigation.** Gantt Master ▸ Configuration ▸ Themes

**Before you begin.** You are a Gantt Master **Administrator**.

1. Open the theme closest to what you want, for example *Sky*.
2. Click the gear icon and choose **Duplicate**. The copy is named "Sky (copy)".
3. Rename it, for example *Corporate Blue*, and give it a unique **Code**.
4. On the **Tokens** tab, change the **Value** of the tokens you need, for example **bar** to *#1f5c8b*.
5. Click **Save**.
6. To make it everyone's default, click **Make Default**.

**Result.** The theme appears in the theme list of the Gantt toolbar. Gantt Master checks contrast at run time: text, links and bars are adjusted so they stay readable on your colours.

![Figure 5-4: The tokens of the Sky theme](figures/FIG-05-04.png)
<!-- fig: shot=core/gn_theme_form | nav=Gantt Master ▸ Configuration ▸ Themes ▸ Sky | capture=Theme form with the Tokens tab | data=Shipped theme Sky -->

Each token becomes the CSS variable `--gantt-neo-<name>`. Values are plain colours (`#3e63dd`, `rgb(…)`) or lengths (`4px`); anything else is refused.

<!-- widths: 24,76 -->
| Token | Colours |
|---|---|
| `bg`, `surface` | Chart background, panel background |
| `grid-line`, `weekend-bg` | Grid lines, non-working time shading |
| `today-line` | Today line and negative-float outline |
| `text`, `text-muted` | Text |
| `bar`, `bar-text`, `bar-progress` | Task bar, its label, its progress strip |
| `bar-critical`, `bar-summary`, `milestone` | Critical bars, summary bars, milestone diamonds |
| `link`, `link-driving` | Dependency arrows, driving arrows |
| `baseline` | Baseline ghost bars |
| `selection`, `selection-text`, `flash` | Selected task, its text, the flash of a server correction |
| `load-ok`, `load-over` | Workload cells under and over capacity |
| `bar-radius` | Corner radius of the bars (a length) |

## 5.6 Grid columns

The task table of the Gantt shows columns defined in **Gantt Master ▸ Configuration ▸ Grid Columns**. Twenty-seven columns ship. Eight are visible by default: **WBS**, **Task**, **Start**, **Finish**, **Duration**, **% Complete**, **Assignees**, **Total Float**.

![Figure 5-5: Grid Columns](figures/FIG-05-05.png)
<!-- fig: shot=core/gn_columns | nav=Gantt Master ▸ Configuration ▸ Grid Columns | capture=Editable list of the 27 columns | data=Shipped columns -->

### Show a column for everyone

**Purpose.** Add a column, such as **Free Float** or **Deadline**, to every user's Gantt.

**Navigation.** Gantt Master ▸ Configuration ▸ Grid Columns

**Before you begin.** You are a Gantt Master **Administrator**.

1. Find the column, for example *Free Float*.
2. Tick **Visible by Default**.
3. Click **Save**.
4. In the Gantt, click **Reload** (the circular arrow at the right of the toolbar).

**Result.** The column shows for every user whose saved view does not list its own columns. Widen the grid with the splitter to see it.

To show a task field that is not in the list, click **New**, set **Source** to *Task Field*, type the technical **Field** name (developer mode shows it), choose a **Formatter** and a **Width**. **Computed by Gantt Master** columns (WBS, Duration, Deadline, Baseline Finish, Finish Variance) come from the Gantt itself.

## 5.7 Saved views

Gantt Master remembers, per user and project, the zoom, the toggles, the theme, the grid and column widths, the workload height, collapsed rows and the scroll position. It saves them 0.8 s after a change and when you leave the screen. A view with no project (*All projects*) is the user's default for projects without their own view.

**Navigation.** Gantt Master ▸ Configuration ▸ Saved Views (administrators see everyone's views)

![Figure 5-6: Saved Views](figures/FIG-05-06.png)
<!-- fig: shot=core/gn_saved_views | nav=Gantt Master ▸ Configuration ▸ Saved Views | capture=Saved Views list | data=Views created while browsing the demo -->

- **Columns** on a saved view chooses the grid columns for that user and project; the Gantt has no column picker of its own.
- The open side panels and the last project are remembered by the browser, not in the saved view.
- The **Group By** and **Filter** fields of the saved view form are stored but the Gantt does not use them yet.

<!-- part: III | Planning -->

# 6 The Gantt Screen

## 6.1 Open the Gantt

### Open a project's Gantt

**Purpose.** See and edit the schedule of one project.

**Navigation.** Project ▸ *project* ▸ **Gantt** (header button), or Gantt Master ▸ Gantt

**Before you begin.** You have a Gantt Master role (Viewer or more) and the project has at least one task.

1. Open the project form and click **Gantt**, or open **Gantt Master ▸ Gantt**.
2. If another project shows, pick yours in the project list at the far left of the toolbar.
3. Wait until "Loading the schedule…" disappears.

**Result.** The chart opens with your saved view of that project: zoom, toggles, theme, widths and collapsed rows come back. **Gantt Master ▸ Gantt** opens the last project you used in this browser. The project list holds every project with at least one task, in alphabetical order.

## 6.2 Screen layout

```
+-- Toolbar -----------------------------------------------------------------------------+
| project, undo/redo/link, zoom, Today, Fit, toggles, outline, find, panels, theme,      |
| Reschedule, Level, Export, Reload                                                      |
+-- Conflict bar or link-mode banner (only when active) ---------------------------------+
| GRID (task table)     || TIMELINE: ruler, bars, links,      | SIDE PANEL               |
| WBS, Task, Start ...  || today and status-date lines        | Unscheduled, Summary or  |
|                       ||                                    | Task details (320 px)    |
+-----------------------++------------------------------------+                          |
| WORKLOAD: resources   || WORKLOAD: hours per day/week/month |                          |
+-----------------------++------------------------------------+--------------------------+
  || = splitter: drag it to resize the grid (160 to 1200 px)
```

## 6.3 The toolbar

![Figure 6-1: The Gantt toolbar](figures/FIG-06-01.png)
<!-- fig: shot=core/gn_toolbar | nav=Gantt Master ▸ Gantt | capture=The toolbar only, 1600 px window so the labels show | data=Riverside Office Tower, administrator -->

<!-- widths: 22,32,30,16 -->
| Control | Tooltip | What it does | Who |
|---|---|---|---|
| Project list | Project | Switches project. Pending saves finish first; undo history is cleared. | All |
| Undo / Redo (arrows) | Undo (Ctrl+Z) / Redo (Ctrl+Shift+Z) | Undoes or redoes the last edit, saved like any edit. | All (needs edits) |
| Link (chain) | Link the selected task to another (L) | Starts or cancels keyboard link mode. | Planner |
| **Saving…** / **Saved** | – | Edits on their way / all saved (after the first edit of the session). | All |
| **Hours**, **Days**, **Weeks**, **Months**, **Quarters**, **Years** | – | Zoom presets. | All |
| Zoom out / Zoom in (magnifiers) | Zoom out / Zoom in | Zoom by steps of 1.5. Also **-** and **+**, or Ctrl+wheel. | All |
| **Today** | – | Scrolls so today sits at a quarter of the chart width (shortcut **T**). | All |
| **Fit** | Show the whole project | Zooms so the whole project fits. | All |
| **Critical Path** | Critical Path | Critical bars and critical driving links in red. On by default. | All |
| **Links** | Links | Draws the dependency arrows. On by default. | All |
| **Baseline** | Baseline | Ghost bars of the active baseline under each bar. | All |
| **Float** | Float | A thin line from each bar's finish to its late finish. | All |
| **Workload** | Workload | Opens the workload pane under the chart. | All |
| **Driving Path** | Driving Path | Outlines the chain of tasks that sets the selected task's date. | All |
| Expand all / Collapse all | Expand all / Collapse all | Opens or closes every summary task. | All |
| **Find a task…** | Find a task (Ctrl+F) | Enter jumps to the next task whose name contains the text, or whose WBS is exactly the text. | All |
| Inbox (with a count) | Unscheduled tasks | Opens the **Unscheduled** panel. | All |
| Gauge | Project summary | Opens the **Summary** panel. | All |
| List | Task details (Enter) | Opens the **Task details** panel. | All |
| Theme list | Theme | Changes the theme; kept in your view. | All |
| **Reschedule** | – | Opens the reschedule preview (chapter 13). | Administrator |
| **Level** | Preview which tasks must wait so nobody is over-allocated | Opens the levelling preview (chapter 10). | Administrator |
| **AI** | Ask the AI about this project… | Only with the AI Planner add-on. | Planner |
| **Export** | Export and baselines | The export menu (chapter 14), **Capture baseline…**, **Baseline variance**. | All |
| Reload (circular arrow) | Reload | Reloads the plan from the server. | All |

> **Note:** Below a window width of 1600 px the toggle buttons and **Export** show their icons only; hover over an icon to read its tooltip.

## 6.4 The grid

The grid is the task table on the left. Summary tasks have an arrow to open or close them; milestones have a diamond; unscheduled tasks are in italics. Rows are numbered by **WBS**, the outline number computed from the order of tasks and sub-tasks.

- **Click** a row to select the task; **Ctrl+click** adds or removes a task; **Shift+click** selects a range.
- **Double-click** a row to open the full task form in a dialog. The plan reloads when you close it.
- Drag the grip at the right edge of a column header to change its width (at least 40 px).
- Drag the splitter between the grid and the chart to change the grid width.

Dates show date and time at the **Hours** and **Days** zooms and the date only at the others. Durations read *3 d*, *4 h* or *2 w*; float reads *1.5 d*, in red when negative.

## 6.5 The chart

<!-- widths: 28,72 -->
| You see | It means |
|---|---|
| Rounded bar with a darker strip | A task; the strip is its % complete |
| Red bar | A critical task (Critical Path on) |
| Pale bar with a muted outline | A manually scheduled task |
| Thin bar with end caps, bold name | A summary task, from its first to its last sub-task |
| Diamond | A schedule milestone (red when critical) |
| Red outline around a bar | Negative float: a deadline or a constraint cannot be met |
| Small triangle above a bar | A deadline; red when the task finishes after it |
| Grey arrows | Links; driving links are darker and thicker, and red between two critical tasks |
| Solid coloured vertical line | Today |
| Dashed vertical line | The project's status date |
| Dotted vertical lines | Project start and finish |
| Shaded columns | Non-working time: nights and lunch at **Hours**, whole days off from **Days** to **Months**, none at **Quarters** and **Years** |
| Amber flash around a bar | The server placed the task differently from the browser's preview |
| Dashed green outline | The tasks of the resource picked in the workload |

Hover over a bar to see its details: WBS and name, the badges **Critical**, **Negative float**, **Late**, **Manual**, **Done**, then **Start**, **Finish**, **Duration**, **% Complete**, **Total Float** and **Deadline**.

![Figure 6-2: The tooltip of a critical task with negative float](figures/FIG-06-02.png)
<!-- fig: shot=core/gn_tooltip | nav=Gantt Master ▸ Gantt, hover over Formwork L1 | capture=Full window with the tooltip open, two summaries collapsed so the tooltip fits | data=Riverside Office Tower -->

## 6.6 Zoom and scroll

The six presets go from **Hours** (about 1,150 px per day) to **Years**. The zoom anchors on the selected bar when it is on screen. Hold **Space** and drag to pan; Ctrl+wheel zooms around the pointer; **Fit** shows the whole project.

![Figure 6-3: Days zoom](figures/FIG-06-03.png)
<!-- fig: shot=core/gn_zoom_day | nav=Gantt Master ▸ Gantt ▸ Days | capture=Full window at Days zoom | data=Riverside Office Tower -->

![Figure 6-4: Months zoom](figures/FIG-06-04.png)
<!-- fig: shot=core/gn_zoom_month | nav=Gantt Master ▸ Gantt ▸ Months | capture=Full window at Months zoom | data=Riverside Office Tower -->

![Figure 6-5: Fit shows the whole project](figures/FIG-06-05.png)
<!-- fig: shot=core/gn_fit | nav=Gantt Master ▸ Gantt ▸ Fit | capture=Full window after Fit | data=Riverside Office Tower -->

## 6.7 Side panels

Three panels open on the right (on the left in right-to-left languages). The browser remembers which ones were open.

<!-- widths: 22,78 -->
| Panel | Content |
|---|---|
| **Unscheduled** | Tasks with no dates yet, to drag onto the chart or to schedule today (chapter 7). |
| **Summary** | Finish, progress, tasks, risks, earned value, next milestones and over-allocated people (chapter 15). |
| **Task details** | The selected task's dates, duration, constraint, deadline, resources, links and history, or the selected link (chapters 8 and 12). |

## 6.8 Themes and right-to-left

Pick a theme in the toolbar's theme list. High Contrast meets WCAG 2.2 AAA; all others meet AA.

![Figure 6-6: The High Contrast theme](figures/FIG-06-06.png)
<!-- fig: shot=core/gn_theme_high_contrast | nav=Gantt Master ▸ Gantt, theme High Contrast | capture=Full window | data=Riverside Office Tower -->

![Figure 6-7: The Dark theme](figures/FIG-06-07.png)
<!-- fig: shot=core/gn_theme_dark | nav=Gantt Master ▸ Gantt, theme Dark | capture=Full window | data=Riverside Office Tower -->

![Figure 6-8: The Construction Site theme](figures/FIG-06-08.png)
<!-- fig: shot=core/gn_theme_construction | nav=Gantt Master ▸ Gantt, theme Construction Site | capture=Full window | data=Riverside Office Tower -->

In right-to-left languages such as Arabic the whole chart mirrors: the grid is on the right, time runs from right to left, **←** moves a task later, labels sit left of the bars, and the exports mirror too. Dates and numbers follow the language of the Odoo user; times are shown in the browser's time zone.

![Figure 6-9: A right-to-left layout](figures/FIG-06-09.png)
<!-- fig: shot=core/gn_rtl | nav=Gantt Master ▸ Gantt with an Arabic user (or localStorage tk_gantt_neo.direction = rtl) | capture=Full window, right to left | data=Riverside Office Tower -->

## 6.9 What Viewers see

Viewers see the same chart, panels and exports, without the editing tools: no bar handles, no **Link**, **Reschedule**, **Level** or **Capture baseline…**, and a read-only details panel.

![Figure 6-10: The Gantt of a Viewer](figures/FIG-06-10.png)
<!-- fig: shot=core/gn_viewer | nav=Gantt Master ▸ Gantt, logged in as gantt.viewer | capture=Full window; toolbar framed | data=Demo Viewer Meera Joshi -->

## 6.10 Accessibility

Everything in the Gantt works with the keyboard (chapter 12): Tab reaches the chart and every control, the arrow keys select and move tasks, **L** links, **Enter** opens the details. A screen reader hears every edit, every link-mode step, every export and every failure through a polite live region. All controls have names; toggles report whether they are pressed. The focus ring has a 3:1 contrast, and custom themes are corrected at run time to keep text at 4.5:1.

# 7 Building the Schedule

## 7.1 Where schedule data lives

Everything that drives dates sits on the task's **Schedule** tab (Project ▸ *project* ▸ *task* ▸ **Schedule**) and in the Gantt's **Task details** panel. The tab is read-only for Viewers.

![Figure 7-1: The Schedule tab of a task](figures/FIG-07-01.png)
<!-- fig: shot=core/gn_task_schedule | nav=Project ▸ Riverside Office Tower ▸ Tasks ▸ Pile driving ▸ Schedule | capture=Task form, Schedule tab: Dates, Constraint, Progress, Analysis | data=Demo task Pile driving (Enterprise: Committed Deadline shows) -->

<!-- widths: 18,82 -->
| Group | Fields |
|---|---|
| **Dates** | **Scheduled Start**, **Scheduled Finish**, **Duration** and its unit (Hours, Days, Weeks), **Schedule Milestone**, **Schedule Mode**, **Task Calendar** |
| **Constraint** | **Constraint**, **Constraint Date**, **Effort Driven**, **Locked**, **Levelling Delay Until** (only when set), **Bar Colour** |
| **Progress** | **Progress From**, **% Complete**, **Actual Start**, **Actual Finish** |
| **Analysis** | **WBS**, **Early Start**, **Late Finish**, **Total Float (d)**, **Free Float (d)**, **Critical** (all read-only) |
| **Predecessors**, **Successors** | The links of the task (chapter 8) |
| **Resources** | Resource, **Resource Type**, **Units (%)**, **Planned Hours** (chapter 10) |
| **Cost** | **Fixed Cost**, **Other Actual Cost**, **Planned Cost**, **Actual Cost**, **Earned Value**, **Cost Variance** (chapter 16) |

On Odoo Enterprise the Enterprise Bridge adds **Committed Deadline** after **Scheduled Finish** (see the Enterprise Bridge manual).

## 7.2 Tasks, durations and milestones

Create tasks in Odoo Project as usual; the Gantt has no **New** button and never deletes tasks. A task is scheduled as soon as it has a start, a duration or the **Schedule Milestone** flag. A task with none of them is **unscheduled**: it shows in italics in the grid and in the **Unscheduled** panel.

**Duration** is working time on the task's calendar: *5* **Days** on a Monday-to-Friday calendar with 8 hours a day is 40 working hours, so a task starting on Monday 08:00 finishes on Friday 17:00. **Schedule Milestone** marks "a zero-duration event in the schedule. Not the same as a Project milestone." Ticking it sets the duration to 0.

Summary tasks (tasks with sub-tasks) take their dates from their sub-tasks; their duration is read-only. **Progress From** = *Rolled up from Sub-tasks* makes a summary's % complete the duration-weighted average of its sub-tasks.

> **Tip:** Use **Progress From** = *Rolled up from Sub-tasks* only on tasks that have sub-tasks. On a task without sub-tasks it locks **% Complete** and nothing fills it.

### Schedule an unscheduled task

**Purpose.** Give dates to tasks that were created without any.

**Navigation.** Gantt Master ▸ Gantt ▸ **Unscheduled tasks** (inbox icon)

**Before you begin.** You are a **Planner**. The inbox count shows how many tasks wait.

1. Click the **Unscheduled tasks** button. The **Unscheduled** panel opens.
2. Either drag a task by its grip onto the chart, at the day it should start, or click its calendar icon (**Schedule today**).
3. Repeat for the other tasks.

**Result.** The task gets a start at the drop point (or the latest of now, the project start and the status date), snapped to working time, and a duration of 1 in its unit if it had none. It is selected on the chart. When nothing is left the panel says "Every task has dates."

![Figure 7-2: The Unscheduled panel of a project whose tasks have no dates yet](figures/FIG-07-02.png)
<!-- fig: shot=core/gn_inbox | nav=Gantt Master ▸ Gantt, project Office Design ▸ Unscheduled tasks | capture=Full window with the Unscheduled panel; panel framed | data=Odoo demo project Office Design (all tasks unscheduled) -->

## 7.3 Schedule mode

<!-- widths: 26,74 -->
| Schedule Mode | Behaviour |
|---|---|
| **Auto Scheduled** (default) | The engine places the task from its links, constraint, levelling delay and the status date. Typing or dragging a new start adds a **Start No Earlier Than** constraint on that date, as MS Project does. |
| **Manually Scheduled** | The task keeps the dates you give it; its successors still follow it. A manual task without both dates is placed like an auto task until it has them. |

**Locked** ("Excluded from auto-reschedule and levelling.") keeps a task's dates like manual mode.

## 7.4 Constraints

A constraint ties a task to a date. The eight types are those of MS Project. Dated constraints need a **Constraint Date**.

<!-- widths: 22,42,36 -->
| Constraint | Effect on the early dates | Effect on the late dates (float) |
|---|---|---|
| **As Soon As Possible** | None (default) | None |
| **As Late As Possible** | Placed as late as possible without delaying any successor (auto tasks) | None |
| **Start No Earlier Than** | Start no earlier than the date | None |
| **Finish No Earlier Than** | Finish no earlier than the date | None |
| **Start No Later Than** | Start pulled back to the date if links push it later | Late finish ≤ date + duration |
| **Finish No Later Than** | Pulled back so it finishes by the date | Late finish ≤ date |
| **Must Start On** | Starts on the date, whatever the links say | Late finish ≤ date + duration |
| **Must Finish On** | Finishes on the date | Late finish ≤ date |

With **Honor Constraint Dates** on (the default), a "no later than" or "must" date wins over the links and the conflict shows as negative float. With it off, links win: *Must* constraints act as *no earlier than* and the *no later than* types only cap the late dates, so negative float can still appear. When a constraint sets a task's date, its incoming links are not driving.

## 7.5 Deadlines

A deadline is a promise, not a constraint: it never moves the task. With **Deadlines Drive Float** on (project setting, default), the deadline caps the task's late finish, so a task that finishes after its deadline shows negative float, a red triangle and the **Late** badge, and counts in the Summary's "past their deadline". Set it in **Task details** ▸ **Deadline**, or in Odoo's **Deadline** field on Community. On Enterprise use **Committed Deadline**.

## 7.6 How typed dates are handled

<!-- widths: 40,60 -->
| You type or drag | Gantt Master writes |
|---|---|
| A new start on an auto task | **Start No Earlier Than** on that date (unless you set another constraint in the same change), clears any levelling delay; the finish follows from the duration |
| A new start on a manual task | The start; the finish follows; any levelling delay is cleared |
| A new finish | A new duration: the working time from start to finish, in the task's unit |
| An actual start and an actual finish | The duration becomes the working time between them |
| A finish before the start | Refused: "Task "‹name›": the scheduled finish is before the scheduled start." |
| Dates on a summary task | Ignored: summaries follow their sub-tasks |

## 7.7 Effort-driven tasks

**Effort Driven** ("Duration changes when resource units change (Allocated Time stays).") keeps the work constant when people are added or removed.

**Example.** A 4-day task (32 working hours) has one person at 100 %: its work is 32 hours. Add a second person at 100 %: the work is shared, 32 ÷ 2 = 16 hours, so the duration becomes 2 days. Remove that person again and it is 4 days. Removing the last assignment leaves the duration as it is.

# 8 Dependencies

## 8.1 Link types

<!-- widths: 20,10,40,30 -->
| Type | Code | The successor's earliest start | Typical use |
|---|---|---|---|
| **Finish to Start** | FS | Predecessor finish + lag | Pour the slab after the formwork |
| **Start to Start** | SS | Predecessor start + lag | Start rebar two days after formwork starts |
| **Finish to Finish** | FF | Predecessor finish + lag, minus the successor's duration | Finish testing when development finishes |
| **Start to Finish** | SF | Predecessor start + lag, minus the successor's duration | Keep the old system until the new one goes live |

A task starts at the latest date over all its links, snapped to working time. Links on summary tasks reach their sub-tasks: a link into a summary holds every sub-task, a link out of a summary waits for all of them.

## 8.2 Lag and lead

**Lag** delays the successor; a negative lag is a **lead** that overlaps it. **Lag Unit** is **Hours**, **Days**, **Weeks** or **% of Predecessor Duration**. **Lag Counts** is **Working Time** (on the lag calendar, see the **Lag Calendar** setting) or **Elapsed Time** (around the clock, for concrete curing or delivery times).

**Example.** On a Monday-to-Friday calendar, 08:00–12:00 and 13:00–17:00:

<!-- widths: 30,70 -->
| Link | Effect |
|---|---|
| FS +2 d, working time | The successor starts 16 working hours after the predecessor finishes |
| FS +2 d, elapsed time | It starts 48 clock hours after, weekends included |
| FS −1 d | It starts 8 working hours before the predecessor finishes |
| FS +50 % on a 4-day predecessor | It starts 16 working hours after the predecessor finishes |

## 8.3 Create links

### Link two tasks with the mouse

**Purpose.** Draw a dependency directly on the chart.

**Navigation.** Gantt Master ▸ Gantt

**Before you begin.** You are a **Planner**; **Links** is on.

1. Click the predecessor's bar. A small circle appears at the top corner of its finish.
2. Drag the circle onto the successor's bar: on the first half of the bar the link is **FS**, on the second half **FF**.
3. Release the mouse button.

**Result.** The link is drawn and the successor moves if it has to. While you drag, the dashed line turns red and the tooltip gives the reason when a link is not allowed.

### Link two tasks with the keyboard

**Purpose.** Link tasks without the mouse.

**Navigation.** Gantt Master ▸ Gantt

**Before you begin.** You are a **Planner**.

1. Select the predecessor (click it, or use **↑** and **↓**).
2. Press **L**, or click the **Link** button in the toolbar. A banner reads "Choose the successor: click its row or bar, or use the arrow keys and press Enter."
3. Use **↑** and **↓** to move the target to the successor (or click it).
4. Press **Enter**.

**Result.** A Finish-to-Start link is created and the successor becomes the selected task. **Escape** or **Cancel** leaves link mode.

![Figure 8-1: Link mode: the banner and the target row](figures/FIG-08-01.png)
<!-- fig: shot=core/gn_link_mode | nav=Gantt Master ▸ Gantt, select Pile driving, press L, ↓, ↓ | capture=Full window with the link banner and the details panel | data=Riverside Office Tower -->

### Link tasks on the task form

**Purpose.** Enter links with exact types and lags.

**Navigation.** Project ▸ *project* ▸ *task* ▸ **Schedule** ▸ **Predecessors** or **Successors**

**Before you begin.** You are a **Planner**.

1. Click **Add a line** under **Predecessors**.
2. Choose the **Predecessor**, the **Type**, the **Lag** and the **Lag Unit**.
3. Click **Save**.

**Result.** The link appears on both tasks and in the task's Odoo **Blocked By** tab. The project reschedules.

![Figure 8-2: Successors and resources of a task on the Schedule tab](figures/FIG-08-02.png)
<!-- fig: shot=core/gn_task_schedule_links | nav=Project ▸ Riverside Office Tower ▸ Tasks ▸ Pile driving ▸ Schedule (scrolled) | capture=Successors, Resources and Cost sections | data=Demo task Pile driving -->

## 8.4 Change or remove a link

- In the Gantt, click on a link line to select it. The **Task details** panel shows the link: **Type** (*Finish to Start*, *Start to Start*, *Finish to Finish*, *Start to Finish*), **Lag** and its unit, **Counts** (*Working time* or *Elapsed time*) and **Driving** ("Yes: it sets the successor's start" or "No"). Click **Remove the link**, or press **Delete**.
- In a task's details, the **Predecessors** and **Successors** rows have a type list, a lag box and **×** (Remove the link).
- **Gantt Master ▸ Schedule ▸ Dependencies** lists every link, with filters by type, **With Lag or Lead**, **Cross-Project** and **Driving**.

![Figure 8-3: Gantt Master ▸ Schedule ▸ Dependencies](figures/FIG-08-03.png)
<!-- fig: shot=core/gn_dependencies | nav=Gantt Master ▸ Schedule ▸ Dependencies (grouping removed) | capture=List of links | data=All demo projects -->

## 8.5 Links and Odoo's Blocked By

Gantt Master links and the task's **Blocked By** tab stay in sync both ways: adding a Blocked By task creates a Finish-to-Start link without lag; removing a link removes the Blocked By entry. Duplicating tasks or projects copies the links, with their type and lag, onto the copies. A link between tasks of two companies is refused ("Tasks of different companies cannot be linked: …"), and a Blocked By pair across companies is not mirrored.

A link to a task of another project is a **Cross-Project** link: the other project's task is read as fixed, and after a change the projects downstream are rescheduled too.

## 8.6 Rules a link must follow

<!-- widths: 46,54 -->
| Refused because | Message |
|---|---|
| The task would depend on itself | "A task cannot depend on itself." |
| The two tasks are already linked | "These two tasks are already linked." |
| One task is a parent of the other | "A task cannot be linked to its own parent task." |
| The link closes a loop | "This link would create a loop." / "This link would create a loop through a summary task." |
| The task is locked, you are a Viewer, or a conflict is pending | "This task cannot be linked here." |

# 9 Critical Path and Float

## 9.1 Concepts

After each change Gantt Master runs two passes over the network. The forward pass gives each task its **Early Start** and **Early Finish**; the backward pass, from the project finish (and from deadlines and constraints), gives its **Late Start** and **Late Finish**.

- **Total Float** = the working time between the early and the late dates: how long the task can slip without moving the project finish (or missing a deadline). It is signed: negative means the plan already misses a date.
- **Free Float** = how long it can slip without moving any successor. It is never below 0 nor above the total float.
- **Critical** = total float ≤ **Critical Float (days)** (0 by default). Done tasks are never critical.

### Worked example

Calendar Monday to Friday, 8 hours a day; the project starts on a Monday (day 1). A (3 d) → B (3 d); C (1 d) → E (1 d) → B, all Finish to Start.

<!-- widths: 10,15,15,15,15,10,10,10 -->
| Task | Early Start | Early Finish | Late Start | Late Finish | Total float | Free float | Critical |
|---|---|---|---|---|---|---|---|
| A | day 1 08:00 | day 3 17:00 | day 1 08:00 | day 3 17:00 | 0 d | 0 d | Yes |
| C | day 1 08:00 | day 1 17:00 | day 2 08:00 | day 2 17:00 | 1 d | 0 d | No |
| E | day 2 08:00 | day 2 17:00 | day 3 08:00 | day 3 17:00 | 1 d | 1 d | No |
| B | day 4 08:00 | day 6 17:00 | day 4 08:00 | day 6 17:00 | 0 d | 0 d | Yes |

C has a day of total float but no free float: any slip of C moves E. The driving links are A → B and C → E; E → B does not drive, because E finishes a day before A. With **Critical Float (days)** = 1, C and E become critical too. Give B a deadline on day 5 at 17:00: its late finish becomes day 5, so A and B get −1.0 d of total float and C and E 0 d.

## 9.2 See the critical path

**Critical Path** is on by default: critical bars are red, and so are the driving links between two critical tasks.

![Figure 9-1: The critical path](figures/FIG-09-01.png)
<!-- fig: shot=core/gn_critical | nav=Gantt Master ▸ Gantt ▸ Critical Path | capture=Full window, Critical Path framed | data=Riverside Office Tower -->

## 9.3 See float

The **Total Float** column shows by default. Add **Free Float** for a user (Saved Views ▸ **Columns**) or for everyone (Grid Columns ▸ **Visible by Default**). The **Float** toggle draws the slack after each bar.

![Figure 9-2: Total Float and Free Float columns](figures/FIG-09-02.png)
<!-- fig: shot=core/gn_float_columns | nav=Gantt Master ▸ Gantt, Free Float column shown, grid widened | capture=Full window; both float headers framed | data=Riverside Office Tower -->

![Figure 9-3: Float bars; red outlines mark negative float](figures/FIG-09-03.png)
<!-- fig: shot=core/gn_float_bars | nav=Gantt Master ▸ Gantt ▸ Float | capture=Full window, Float toggle framed | data=Riverside Office Tower -->

## 9.4 Find what drives a date

### Show the driving path of a task

**Purpose.** Understand which chain of tasks sets a milestone's date.

**Navigation.** Gantt Master ▸ Gantt

**Before you begin.** None. Viewers can use it too.

1. Select the task, for example a milestone.
2. Click **Driving Path** in the toolbar.

**Result.** The driving links into the task, and their predecessors back to the start, are drawn in amber. The chain stops where a date comes from a constraint or a levelling delay instead of a link. The toggle is not kept in your saved view.

![Figure 9-4: The driving path of a milestone, with the Summary panel open](figures/FIG-09-04.png)
<!-- fig: shot=core/gn_driving | nav=Gantt Master ▸ Gantt, select Foundation inspection ▸ Driving Path | capture=Full window, Driving Path framed, Summary panel open | data=Riverside Office Tower -->

## 9.5 Float is kept up to date

Every reschedule recomputes float. A scheduled action, **Gantt Master: recompute float and critical path**, runs every day for every project with dated tasks: it refreshes the early and late dates, float, critical and driving flags as time passes, without moving any task.

# 10 Resources and Workload

## 10.1 Assignments

An assignment puts a person or a piece of equipment on a task, at a share of their working time (**Units (%)**, 100 % by default). People assigned in Gantt Master also appear as the task's **Assignees**, and the other way round; equipment never touches Assignees. **Planned Hours** = units × working hours of the task window on the task's calendar.

### Assign a person or equipment

**Purpose.** Plan who works on a task.

**Navigation.** Gantt Master ▸ Gantt ▸ **Task details** panel

**Before you begin.** You are a **Planner**. The person has a user, or the equipment exists as a resource of type **Material**.

1. Select the task and open **Task details**.
2. Under **Resources**, pick the resource in **Add a person or equipment…**. Equipment shows with " (equipment)".
3. Change **Units %** if the resource works part time on it, for example *50*.

**Result.** The assignment is saved, the workload updates at once, and on an effort-driven task the duration changes. Use **×** (Remove from the task) to remove it.

![Figure 10-1: The Task details panel of Pile driving: resources and links](figures/FIG-10-01.png)
<!-- fig: shot=core/gn_details_panel | nav=Gantt Master ▸ Gantt ▸ Task details, task Pile driving | capture=The side panel only | data=Riverside Office Tower, Pile driving (Kabir Mehta and Tower Crane TC-1) -->

The list of all assignments is under **Gantt Master ▸ Schedule ▸ Assignments**, grouped by resource, with the filters **People**, **Equipment** and **Part-time (under 100 %)**.

![Figure 10-2: Gantt Master ▸ Schedule ▸ Assignments, grouped by resource](figures/FIG-10-02.png)
<!-- fig: shot=core/gn_assignments | nav=Gantt Master ▸ Schedule ▸ Assignments | capture=List grouped by Resource with Planned Hours totals | data=All demo projects -->

## 10.2 The workload

Turn on **Workload**: a pane opens under the chart with one row per resource assigned in the project (people first, then equipment). Each cell compares demand with capacity:

- **Capacity** = the resource's calendar minus their time off.
- **Demand** = units × working time of each task inside the cell, plus their work in other projects.
- **Load** = demand ÷ capacity. Green below 100 %, red above, bold when over. A resource without a calendar has no limit.

A cell is a day at **Hours**, **Days** and **Weeks**, a week at **Months** and **Quarters**, a month at **Years**. Hover over a cell to see **Available**, **Planned**, **Load**, **Other projects** and the tasks behind it. A red "+N h" badge on the resource shows how far over capacity they are in the whole plan.

![Figure 10-3: The workload pane](figures/FIG-10-03.png)
<!-- fig: shot=core/gn_workload | nav=Gantt Master ▸ Gantt ▸ Workload | capture=Full window; workload pane framed | data=Riverside Office Tower -->

**Example.** Kabir works Monday to Saturday, 8 hours a day. In one day he has 50 % on *Pile driving* (4 h) and 100 % on *Pile caps* (8 h), plus 2 h on another project. Demand 14 h, capacity 8 h: load 175 %, the cell is red and the badge counts the extra 6 hours.

### See one person's tasks

**Purpose.** Find which tasks overload a person.

**Navigation.** Gantt Master ▸ Gantt ▸ **Workload**

**Before you begin.** None.

1. Turn on **Workload**.
2. Click the person's row (or Tab to it and press **Enter**).

**Result.** Their tasks get a dashed green outline on the chart. Click the row again to clear it. In the Summary panel, a name under **Over-allocated from now** does the same.

![Figure 10-4: The tasks of one person outlined on the chart](figures/FIG-10-04.png)
<!-- fig: shot=core/gn_workload_person | nav=Gantt Master ▸ Gantt ▸ Workload ▸ Kabir Mehta | capture=Full window with Kabir's row picked | data=Riverside Office Tower -->

## 10.3 Level resources

Levelling delays tasks until their people and equipment have room, without splitting tasks or changing durations. It works on a preview first.

### Level a project

**Purpose.** Remove over-allocations by letting some tasks wait.

**Navigation.** Gantt Master ▸ Gantt ▸ **Level**, or Project ▸ *project* ▸ **Level Resources**

**Before you begin.** You are a Gantt Master **Administrator**. Tasks have assignments and durations.

1. Click **Level**. The dialog **Level Resources: ‹project›** opens with the preview.
2. Read the banners and the list (see the tables below).
3. To keep the finish date, tick **Only Within Float** and click **Preview Again**.
4. Click **Apply** to keep the result, or **Discard**.

**Result.** Each waiting task gets a **Levelling Delay Until** date and the project reschedules. A notification says "‹N› task(s) wait for their resources." or "No task needs to wait: nobody is over-allocated." The delay stays through later reschedules until you move the task yourself or click **Clear Levelling**.

![Figure 10-5: The levelling preview](figures/FIG-10-05.png)
<!-- fig: shot=core/gn_level | nav=Gantt Master ▸ Gantt ▸ Level | capture=The dialog only | data=Riverside Office Tower -->

<!-- widths: 28,72 -->
| Field | Meaning |
|---|---|
| **Only Within Float** | "Never delay a task past its late start: the project finish does not move, and the over-allocations that need a later finish stay (they are listed)." |
| **Finish Now** / **Finish After** | The project finish before and after levelling |
| **Tasks That Wait**, **Over-allocations Left**, **Tasks Losing All Float** | Counters of the preview |
| **Delays Removed** | "Tasks delayed by an earlier levelling that no longer need it." |
| **Already Levelled** | "Tasks that already wait for their resources (an earlier levelling): unchanged." |

The list shows **Task**, **Outcome**, **Resources**, **Start Now**, **Start**, **Moves (days)** and **Total Float (d)**:

<!-- widths: 30,70 -->
| Outcome | Meaning |
|---|---|
| **Waits for its resources** | The task is delayed until its resources are free |
| **No longer needs to wait** | A delay from an earlier levelling can go (green) |
| **Over-allocates on its own** | The task alone needs more than the resource has, or the person never works that day |
| **Held by a constraint** | A constraint prevents the delay |
| **Would delay the project** | Only Within Float is on and the delay would pass the late start |
| **No room found** | No room within three years |

The order in which tasks get their resources: higher Odoo priority (star) first, then less total float, earlier start, longer duration.

# 11 Baselines

A baseline freezes the plan so you can compare later. A project keeps up to 11 baselines (a baseline plus Baseline 1 to 10, as in MS Project); one of them is **active** and drives the ghost bars, the variance, the Summary's slip and earned value.

## 11.1 Capture a baseline

**Purpose.** Keep today's plan, for example when the client signs the contract.

**Navigation.** Gantt Master ▸ Gantt ▸ **Export** ▸ **Capture baseline…**, or Project ▸ *project* ▸ **Capture Baseline**

**Before you begin.** You are a **Planner**. The project is scheduled.

1. Open **Capture baseline…**. The **Capture Baseline** dialog opens.
2. Type a **Name**, for example *Contract Baseline* (default: "Baseline ‹today›").
3. Under **Keep**, choose *Schedule (dates and durations)*, or *Full (with effort and cost)* if you want earned value.
4. Leave **Make It the Active Baseline** ticked.
5. Click **Capture**.

**Result.** A notification **Baseline captured** says "‹name›: ‹count› task(s) frozen." Tasks do not move. On the baseline record the two types read **Schedule Only** and **Schedule + Cost**.

![Figure 11-1: The Capture Baseline dialog](figures/FIG-11-01.png)
<!-- fig: shot=core/gn_capture_baseline | nav=Gantt Master ▸ Gantt ▸ Export ▸ Capture baseline… | capture=The dialog only | data=Riverside Office Tower (one baseline so far) -->

> **Note:** A baseline freezes every active task of the project at that moment. Tasks added later have no baseline line: they show no ghost bar and have no budget in earned value. Capture a new cost baseline after adding scope.

## 11.2 Compare against the baseline

Turn on **Baseline** in the toolbar: a thin ghost bar under each task (a small diamond for milestones) shows its baseline dates.

![Figure 11-2: Baseline ghost bars](figures/FIG-11-02.png)
<!-- fig: shot=core/gn_baseline | nav=Gantt Master ▸ Gantt ▸ Baseline | capture=Full window, Baseline framed | data=Riverside Office Tower, Contract Baseline -->

**Export** ▸ **Baseline variance** lists the active baseline's lines: **Baseline Start**, **Baseline Finish**, **Current Start**, **Current Finish**, **Start Variance (d)** and **Finish Variance (d)** ("Working days; positive = later than the baseline."). Late rows are red, early rows green. Use the breadcrumb to return to the Gantt.

![Figure 11-3: Baseline variance of Riverside Office Tower](figures/FIG-11-03.png)
<!-- fig: shot=core/gn_variance | nav=Gantt Master ▸ Gantt ▸ Export ▸ Baseline variance | capture=Full window list | data=Riverside Office Tower, Contract Baseline -->

**Example.** A task's baseline finish was Friday 17:00; it now finishes on Tuesday 17:00 of the next week on a Monday-to-Friday calendar. Its **Finish Variance (d)** is +2.00. The grid columns **Baseline Finish** and **Finish Variance** show the same figures in the Gantt.

## 11.3 Manage baselines

**Navigation.** Gantt Master ▸ Schedule ▸ Baselines, or the **Baselines** smart button on the project

![Figure 11-4: Gantt Master ▸ Schedule ▸ Baselines](figures/FIG-11-04.png)
<!-- fig: shot=core/gn_baselines | nav=Gantt Master ▸ Schedule ▸ Baselines | capture=Baselines list | data=Demo baselines and the imported one -->

- Open a baseline and click **Make Active Baseline** to compare against it instead; the other baselines of the project become inactive.
- The **Tasks and Variance** tab lists every frozen task; Planners can correct a line. The **Note** tab keeps why the baseline was taken.
- Only Gantt Master **Administrators** can delete a baseline. When the limit is reached, capturing says "‹project› already has ‹count› baselines (the limit is ‹max›). Delete an old one first."

![Figure 11-5: A baseline record](figures/FIG-11-05.png)
<!-- fig: shot=core/gn_baseline_form | nav=Gantt Master ▸ Schedule ▸ Baselines ▸ Contract Baseline | capture=Baseline form with the Tasks and Variance tab | data=Contract Baseline (active, Schedule + Cost) -->

<!-- part: IV | Execution -->

# 12 Editing in the Gantt

Every edit in the Gantt needs the **Planner** role. The chart moves at once (the browser previews the schedule), then the server's answer replaces the preview. Bars the server placed differently flash amber. Each edit is one step of the undo history.

## 12.1 Select tasks

- Click a bar or a row. **Ctrl+click** adds or removes a task; **Shift+click** selects a range of rows.
- Drag a rectangle on an empty part of the chart (not on a bar) to select every bar inside it.
- **↑** and **↓** move the selection, **Shift+↑** and **Shift+↓** extend it, **Escape** clears it.

## 12.2 Move, resize and update progress

### Move a task

**Purpose.** Change when a task starts, keeping its duration.

**Navigation.** Gantt Master ▸ Gantt

**Before you begin.** You are a **Planner**. The task is not a summary, not done, not locked, not started and not unscheduled.

1. Select the task.
2. Drag the bar, or press **→** or **←** to move it by one working day (one hour at the **Hours** zoom).

**Result.** On an auto-scheduled task the new start becomes a **Start No Earlier Than** constraint and any levelling delay is cleared. The successors follow. When several tasks are selected, dragging one moves all of them. The drag snaps to 15 minutes at **Hours**, to 1 hour at **Days** and to whole days at the other zooms, then to the task's working time.

### Change a duration or a start

- Drag the right end of the bar (or press **Shift+→** / **Shift+←**) to change the finish: the duration changes.
- Drag the left end to change the start while the finish stays.
- Ends can be dragged on bars wider than 18 px; milestones have no finish handle; started tasks keep their start.

### Update % complete

Drag the small tab under the selected bar (steps of 5 %), or type it in **Task details** ▸ **% Complete**. Not for milestones, summaries, done or locked tasks.

## 12.3 The Task details panel

Open it with the list icon in the toolbar or press **Enter** on a selected task. Every change is saved at once and can be undone.

![Figure 12-1: The Gantt with the Task details panel open](figures/FIG-12-01.png)
<!-- fig: shot=core/gn_details | nav=Gantt Master ▸ Gantt ▸ Task details, task Pile driving | capture=Full window; the panel framed | data=Riverside Office Tower -->

<!-- widths: 22,48,30 -->
| Field | Meaning | Not editable for |
|---|---|---|
| Name | The task name (rename here) | Viewers |
| Badges | **Critical**, **Negative float**, **Late**, **Done**, **Started**, **Locked**, **Unscheduled** | – |
| **Mode** | *Auto Scheduled* or *Manually Scheduled* | Summaries, done or locked tasks |
| **Start**, **Finish** | Moves the task / changes its duration | Summaries, done, locked, started (start), unscheduled, milestones (finish) |
| **Duration** + unit | Working time in *Hours*, *Days* or *Weeks* | Summaries, milestones, done or locked tasks |
| **% Complete** | 0 to 100, steps of 5 | Milestones, summaries, done, locked, unscheduled |
| **Constraint** + date | One of the eight types; dated types show a date picker | Summaries, done or locked tasks |
| **Deadline** | Empty removes it | Summaries |
| **Total float** | Read-only, red when negative | – |
| **Resources** | **Units %** and × per resource; **Add a person or equipment…** | Viewers, summaries |
| **Effort driven: more people make the task shorter** | See chapter 7 | Summaries, milestones |
| **Predecessors**, **Successors** | Type, lag, × per link | Viewers |
| **History** | The last changes: "Field: old → new", then who, when and from where (Planners only) | – |
| **Open the task** | The full task form in a dialog | – |

With nothing selected the panel says "Select a task or a link to see and change it here."

## 12.4 Undo and redo

**Ctrl+Z** undoes, **Ctrl+Shift+Z** or **Ctrl+Y** redoes (or the arrow buttons). The history holds 100 steps and is cleared when you switch project. Holding an arrow key makes one step. An undo is saved to the server like any other edit.

## 12.5 When someone else changed the same tasks

If another user changed the tasks you edit since you opened the plan, your change is not saved and a yellow bar says "‹who› changed ‹count› of these tasks since you opened the plan. Your change was not saved yet."

- Click **Reload** to load their version and redo your change if still needed.
- Click **Keep mine** to save your change over theirs.

If something you edited was deleted meanwhile: "Some of what you changed was deleted meanwhile. Your change was not saved." with **Reload** only. While the bar shows, nothing can be edited.

## 12.6 Keyboard shortcuts

Keys work when the focus is in the Gantt and not in a text field. Ctrl means Cmd on macOS.

<!-- widths: 26,30,44 -->
| Key | When | Action |
|---|---|---|
| **Ctrl+Z** | Always | Undo |
| **Ctrl+Shift+Z**, **Ctrl+Y** | Always | Redo |
| **Ctrl+F** | Focus in the Gantt | Go to **Find a task…** |
| **↑** / **↓** | – | Select the previous or next row (the first row if none) |
| **Shift+↑** / **Shift+↓** | – | Extend the selection |
| **→** / **←** | Task selected, Planner | Move one working day later or earlier (mirrored right to left) |
| **Shift+→** / **Shift+←** | Task selected, Planner | Lengthen or shorten by the same step |
| **→** / **←** | Nothing selected, or Viewer | Scroll the chart |
| **Delete**, **Backspace** | Link selected, Planner | Remove the link (tasks are never deleted from the Gantt) |
| **Escape** | Selection or drag | Clear the selection; cancel a drag |
| **Enter** | Task selected | Open **Task details** |
| **+** or **=** / **-** | – | Zoom in / out |
| **L** | Task selected, Planner | Link mode |
| **↑** / **↓**, **Enter**, **Escape** | Link mode | Move the target, create the link, cancel |
| **T** | – | Scroll to today |
| **Space** + drag | Focus on the chart | Pan |
| **Enter** / **Escape** | In **Find a task…** | Next match / clear and return to the chart |
| **Enter** | On a workload row | Pick or clear the resource |
| **Alt+Q** / **Alt+X** | Reschedule, Level and Capture dialogs | Apply or Capture / Discard |

## 12.7 Mouse gestures

<!-- widths: 36,64 -->
| Gesture | Action |
|---|---|
| Click a bar or row | Select |
| Double-click a bar or row | Open the task form |
| Drag a bar / an end of a bar | Move / change the start or the finish |
| Drag the tab under a bar | % complete |
| Drag the circle at a bar's finish | Create a link (FS or FF) |
| Click near a link line | Select the link |
| Drag on an empty part of a row | Rectangle selection |
| Ctrl+wheel | Zoom at the pointer |
| Drag an item of the Unscheduled panel | Schedule it at the drop point |
| Drag the splitter, a column edge or the workload's top edge | Resize |

# 13 Progress and Rescheduling

## 13.1 Report progress

Progress is reported at the project's **Status Date**. Set it on the project's **Settings** tab, then update each task:

- **% Complete**: in the Gantt (tab under the bar, or the details panel) or on the **Schedule** tab.
- **Actual Start** and **Actual Finish** on the **Schedule** tab. With both, the duration becomes the working time between them.
- Setting the task's Odoo stage to done, or an **Actual Finish**, makes it **done**: it keeps its actual dates, has no float and is never critical. Cancelled tasks leave the schedule.

A task with an **Actual Start** is **started**: it keeps that start, and its remaining work (the part not done) resumes no earlier than the status date. Work that is not done is never planned before the status date.

**Example.** A 10-day task started on Monday 1 and is at 40 % on the status date, Monday 8, at 08:00. Its remaining 6 days start on Monday 8 at the earliest and finish on the following Monday at 17:00. If the status date moves to Wednesday 10 with no new progress, the remaining 6 days move to Wednesday 10 and the finish slips two working days.

## 13.2 What reschedules a project

With **Reschedule Automatically** on, the project reschedules when you save any of these changes:

<!-- widths: 22,78 -->
| Where | Changes |
|---|---|
| Task | Scheduled Start or Finish, Duration or its unit, Schedule Mode, Constraint and its date, % Complete, Actual Start or Finish, Locked, Levelling Delay Until, Task Calendar, Schedule Milestone, parent, project, archive, stage done or cancelled, Blocked By, the deadline, create or delete |
| Link | Create, change, delete (both projects) |
| Project | Scheduling Calendar, Status Date, Start Date, Deadlines Drive Float, company |
| Calendar | Working hours, global time off |
| Assignment | Units on an effort-driven task (through its duration) |

These do not reschedule: assignments on other tasks, assignees, names, stages, settings, baseline captures, a person's time off.

## 13.3 Reschedule with a preview

**Purpose.** See every move before it happens, for example after a new status date or with automatic rescheduling off.

**Navigation.** Gantt Master ▸ Gantt ▸ **Reschedule**, or Project ▸ *project* ▸ **Reschedule**

**Before you begin.** You are a Gantt Master **Administrator**.

1. Click **Reschedule**. The dialog **Reschedule ‹project›** opens with the preview.
2. Read the banners: "‹N› task(s) move. The project finish moves by ‹slip› working day(s)." and, if any, "‹N› task(s) have negative float: a constraint or a deadline cannot be met."
3. To report at another moment, change **Status Date** and click **Preview Again**.
4. Click **Apply**, or **Discard**.

**Result.** The tasks move and a notification **‹project› rescheduled** says "‹N› task(s) moved." or "The schedule was already up to date." The Change Log keeps every move with the source **Scheduler**. **Apply** runs even when automatic rescheduling is off.

![Figure 13-1: The reschedule preview](figures/FIG-13-01.png)
<!-- fig: shot=core/gn_reschedule | nav=Gantt Master ▸ Gantt ▸ Reschedule | capture=The dialog only | data=Riverside Office Tower with two unstarted tasks lengthened without rescheduling -->

The list shows **Task**, **Start Now**, **New Start**, **New Finish**, **Moves (days)** ("Working days; positive = later."), **Total Float (d)** and **Critical**; red rows have negative float, bold rows are critical. The header shows **Finish Now**, **Finish After** and **Critical Tasks**.

## 13.4 The Change Log

Every change of dates, duration, constraints, progress and dependencies is kept, with who made it, when and from where. Entries cannot be created, changed or deleted by hand.

**Navigation.** Gantt Master ▸ Change Log (Planners and up)

![Figure 13-2: Gantt Master ▸ Change Log](figures/FIG-13-02.png)
<!-- fig: shot=core/gn_change_log | nav=Gantt Master ▸ Change Log | capture=Full window list | data=Riverside Office Tower after a few moves -->

<!-- widths: 22,78 -->
| Column | Meaning |
|---|---|
| **When**, **User** | The moment and the person |
| **Project**, **Task Name** | The task (the name is kept if the task is deleted) |
| **Changed** | The field, for example *Scheduled Start*, *Constraint* or *Dependency* |
| **Before**, **After** | The values |
| **Source** | **Gantt**, **Form / List**, **Scheduler**, **Core Sync** or **System** |
| **Batch** (optional) | Changes made by one action share the same batch |

Filters: **Date Changes**, **Dependencies**, **Today**; group by **Project**, **User** or **Batch**. The last changes of one task also show in **Task details** ▸ **History**.

Logged task fields: Scheduled Start, Scheduled Finish, Duration, Duration Unit, Schedule Mode, Constraint, Constraint Date, % Complete, Actual Start, Actual Finish, Locked and Levelling Delay Until, plus every link added, changed or removed. **Keep Change Log** (settings) sets how many days entries are kept; the scheduled action **Gantt Master: purge old change log entries** deletes older ones every day.

# 14 Exporting and Printing

## 14.1 The Export menu

**Navigation.** Gantt Master ▸ Gantt ▸ **Export**

![Figure 14-1: The Export menu](figures/FIG-14-01.png)
<!-- fig: shot=core/gn_export_menu | nav=Gantt Master ▸ Gantt ▸ Export | capture=Full window with the menu open; menu framed | data=Riverside Office Tower (MS Project & Primavera add-on installed, so its three entries show) -->

<!-- widths: 22,56,22 -->
| Item | Output | File |
|---|---|---|
| **PDF (A3)** | Landscape A3 with the company header, the project title and a line of figures, 59 rows per page | `‹Project›_‹date›.pdf` |
| **PDF (A4)** | The same on A4, 38 rows per page | `‹Project›_‹date›.pdf` |
| **Image (PNG)** | One image of every visible row with the task table, 4,800 px wide | `‹Project›.png` |
| **Vector (SVG)** | The same as a vector drawing | `‹Project›.svg` |
| **Excel** | A workbook with the sheets **Tasks**, **Links**, **Resources** and **Baseline** | `‹Project›_‹date›.xlsx` |
| **Capture baseline…** | Chapter 11 (Planners) | – |
| **Baseline variance** | Chapter 11 | – |

The MS Project & Primavera add-on adds **MS Project (XML)**, **Milestones (iCal)** and **Import MS Project / Primavera…**.

## 14.2 What is printed

What you see is what you print: Critical Path, Baseline, Float and Links appear only when their toggle is on, and the outline prints as it is collapsed on screen. The driving path, the selection, the workload and the hover are never printed. The print table has four columns: **WBS**, **Task**, **Start**, **Finish**. The page uses the current theme, language and direction.

### Print the schedule

**Purpose.** Hand out the schedule on paper or as a PDF.

**Navigation.** Gantt Master ▸ Gantt

**Before you begin.** Set the toggles and collapse the summaries you do not need.

1. Choose the zoom that shows the period you want.
2. Click **Export**, then **PDF (A3)** or **PDF (A4)**.
3. Open the downloaded file and print it.

**Result.** The PDF has the header line with **Status date**, **Finish**, **Against baseline**, **Progress**, **Critical tasks** and **Late / overdue**, plus **SPI / CPI** and **Estimate at completion** when the project has a cost baseline.

![Figure 14-2: Page 1 of the A3 PDF](figures/FIG-14-02.png)
<!-- fig: shot=core/gn_pdf_a3 | nav=Gantt Master ▸ Gantt ▸ Export ▸ PDF (A3) | capture=Page 1 of the downloaded PDF | data=Riverside Office Tower -->

> **Note:** Exports hold up to 600 rows. Above that, a warning says "The first ‹N› rows are exported: collapse the outline to export the rest." A PDF has at most 100 pages.

## 14.3 The Excel workbook

<!-- widths: 16,84 -->
| Sheet | Columns |
|---|---|
| **Tasks** | WBS, Task (bold for summaries), Start, Finish, Duration, Unit, % Complete, Total Float (d), Free Float (d), Critical, Mode, Constraint, Constraint Date, Deadline, Assignees |
| **Links** | Predecessor WBS, Predecessor, Successor WBS, Successor, Type (FS/SS/FF/SF), Lag, Lag Unit, Lag Counts, Driving |
| **Resources** | Resource, Type, WBS, Task, Units %, Planned Hours, Start, Finish |
| **Baseline** | WBS, Task, Baseline Start, Baseline Finish, Start, Finish, Start Variance (d), Finish Variance (d), or "No active baseline: capture one from the Gantt or the project." |

Times are in your time zone. **Unit**, **Mode**, **Lag Unit**, **Lag Counts** and the resource **Type** hold technical values (*day*, *auto*, *working*, *user*), which Odoo's import accepts. Cancelled and template tasks are left out.

<!-- part: V | Commercial and Analysis -->

# 15 Project Summary

The **Summary** panel (gauge icon in the toolbar) shows the state of the project at its status date. It refreshes 1.2 seconds after every change. All figures count the leaf tasks that are not cancelled.

![Figure 15-1: The Summary panel](figures/FIG-15-01.png)
<!-- fig: shot=core/gn_summary | nav=Gantt Master ▸ Gantt ▸ Project summary | capture=Full window; Summary panel framed | data=Riverside Office Tower -->

<!-- widths: 20,40,40 -->
| Card | Shows | How it is computed |
|---|---|---|
| **Finish** | The finish date and "‹n› working days late", "‹n› working days early", "on the baseline" or "No active baseline" | Latest finish of the dated tasks against the active baseline's finish, in working days of the project calendar |
| **Progress** | Done %, a meter with the planned mark, "Planned ‹y› % · on pace" or "behind" | Done = duration-weighted % complete; planned = share of each task's baseline working time before the status date. Index = done ÷ planned: green from 0.98, amber from 0.9, red below |
| **Tasks** | "‹D› / ‹T› done", "‹N› under way", "‹M› unscheduled" | Done = stage done or actual finish. Under way = actual start, % complete above 0, timesheet hours logged, or a stage past the project's first stage |
| **Risks** | Critical, with negative float, past their deadline, overdue | Open tasks only; the card turns red with negative float or overdue tasks |
| **Earned value** | "SPI · CPI", "EAC · budget", **S-curve** | Only with an active **Schedule + Cost** baseline (chapter 16) |
| **Next milestones** | Up to 5 open milestones with a red "−n d" when their float is negative | Click a name to select it |
| **Over-allocated from now** | Up to 5 people with "+n h" | From the status date to the finish; click a name to open the workload on them |

**Example.** The demo tower showed **Finish** 2 working days late, **Progress** 34.4 % done against 36.4 % planned (index 0.95, amber "behind"), **Tasks** 10 / 33 done and 2 under way, **Risks** 20 critical and 18 with negative float, and SPI 0.94 · CPI 0.91.

# 16 Earned Value and Costs

Earned value compares three amounts at the status date: what the work done should have cost (**earned value**), what the work planned by now should have cost (**planned value**), and what has been spent (**actual cost**). Gantt Master computes them from hourly rates, fixed costs and a cost baseline.

## 16.1 Costs and rates

<!-- widths: 24,76 -->
| Item | Where |
|---|---|
| Hourly rate of an assignment | Its own **Hourly Cost** (Schedule ▸ Assignments; empty uses the next one), else the resource's **Hourly Cost**, else, with Timesheets, the employee's hourly cost, else 0 |
| **Fixed Cost** | Task ▸ Schedule ▸ Cost: "Materials, subcontracts, equipment hire: added to the cost of the work and spread over the task like it." |
| **Other Actual Cost** | Task ▸ Schedule ▸ Cost: "Spent on this task so far outside timesheets: purchases, subcontracts, expenses." |
| Timesheets | With Odoo Timesheets installed, timesheet lines with a task and a project are actual cost (hours × the employee's hourly cost), dated by their day. Nothing to set up. |
| **Planned Cost** of a task | Planned hours × rates + fixed cost, on the current plan |

## 16.2 Set up earned value

**Purpose.** Start measuring cost and schedule performance on a project.

**Navigation.** Project ▸ *project*

**Before you begin.** Rates exist on resources or assignments; the project is scheduled.

1. Enter **Fixed Cost** on the tasks that have materials or subcontracts.
2. Set the project's **Status Date** (Settings tab).
3. Click **Capture Baseline**, choose **Keep** = *Full (with effort and cost)*, keep **Make It the Active Baseline** ticked, and click **Capture**.
4. As work goes on, update % complete and actual costs (timesheets or **Other Actual Cost**), and move the **Status Date**.

**Result.** The **Earned Value** tab of the project, the Summary's Earned value card and the grid's cost columns show figures. Every week the scheduled action **Gantt Master: Earned Value Snapshots** records them; **Record Earned Value Now** records them at once.

## 16.3 The figures

<!-- widths: 14,86 -->
| Figure | Definition |
|---|---|
| **BAC** | Budget at Completion: the sum of the tasks' baseline costs |
| **PV** | Planned Value: each budget × the share of its baseline working time before the status date |
| **EV** | Earned Value: each budget × its % complete (done = 100 %) |
| **AC** | Actual Cost: costs up to the status date |
| **SV** / **CV** | Schedule Variance EV − PV / Cost Variance EV − AC (negative is bad) |
| **SPI** | EV ÷ PV: below 1 is behind schedule |
| **CPI** | EV ÷ AC: below 1 is over budget |
| **EAC** | Estimate at Completion: BAC ÷ CPI |
| **ETC** / **VAC** | Estimate to Complete EAC − AC / Variance at Completion BAC − EAC |
| **TCPI** | (BAC − EV) ÷ (BAC − AC): the cost efficiency the rest of the work needs to finish on budget |

### Worked example

Monday-to-Friday calendar, 8 hours a day. Two tasks in an active **Schedule + Cost** baseline:

<!-- widths: 10,24,22,12,14,18 -->
| Task | Baseline dates | Assignment and rate | Planned hours | Fixed cost | Budget |
|---|---|---|---|---|---|
| A | Week 1, Mon–Fri (5 d) | Kabir 100 % at 55 /h | 40 | 1,000 | 40 × 55 + 1,000 = 3,200 |
| B | Week 2 Mon – week 3 Fri (10 d) | Rohan 50 % at 48 /h | 40 | 0 | 40 × 48 = 1,920 |

Status date: Wednesday of week 2 at 17:00. A is done; B is at 20 %. Timesheets: A 44 h × 55 = 2,420; B 16 h × 48 = 768. A also has 1,100 of **Other Actual Cost**.

<!-- widths: 14,56,30 -->
| Figure | Calculation | Result |
|---|---|---|
| BAC | 3,200 + 1,920 | 5,120 |
| PV | A all 3,200 + B 3 of 10 days × 1,920 = 576 | 3,776 |
| EV | A 3,200 + B 20 % × 1,920 = 384 | 3,584 |
| AC | 2,420 + 1,100 + 768 | 4,288 |
| SV / CV | 3,584 − 3,776 / 3,584 − 4,288 | −192 / −704 |
| SPI / CPI | 3,584 ÷ 3,776 / 3,584 ÷ 4,288 | 0.949 / 0.836 |
| EAC | 5,120 ÷ 0.836 | 6,125.71 |
| ETC / VAC | 6,125.71 − 4,288 / 5,120 − 6,125.71 | 1,837.71 / −1,005.71 |
| TCPI | (5,120 − 3,584) ÷ (5,120 − 4,288) | 1.846 |

The project is behind (SPI 0.95) and over budget (CPI 0.84): at this efficiency it will cost about 6,126 instead of 5,120.

> **Note:** Only tasks with a line in the cost baseline count. A task added after the capture has no budget and adds nothing to PV, EV or AC: capture a new cost baseline after adding scope. On a task, **Actual Cost** counts every cost so far, while the project's AC stops at the status date.

## 16.4 Read earned value

**Navigation.** Project ▸ *project* ▸ **Earned Value** tab

![Figure 16-1: The Earned Value tab of the project](figures/FIG-16-01.png)
<!-- fig: shot=core/gn_project_evm | nav=Project ▸ Riverside Office Tower ▸ Earned Value tab | capture=Project form with the S-curve and the Value, Performance and Forecast groups | data=Riverside Office Tower (Contract Baseline, Schedule + Cost) -->

The tab shows the S-curve and the groups **Value** (Budget at Completion, Planned Value, Earned Value, Actual Cost), **Performance** (Schedule Variance, Cost Variance, SPI, CPI) and **Forecast** (Estimate at Completion, Estimate to Complete, Variance at Completion, TCPI). Without a cost baseline it says "Earned value needs an active baseline with costs: capture one of type Schedule + Cost."

The S-curve draws **Planned value** (blue), **Earned value** (green), **Actual cost** (pink), **Forecast (EAC)** (dashed pink, ending at the estimate) and the **Status date** (dashed amber), with the BAC as a dashed line. In the Gantt, the Summary's **S-curve** link opens it in a dialog with **SPI**, **CPI**, **Budget (BAC)** and **Estimate (EAC)**.

![Figure 16-2: The S-curve dialog from the Summary panel](figures/FIG-16-02.png)
<!-- fig: shot=core/gn_scurve_dialog | nav=Gantt Master ▸ Gantt ▸ Project summary ▸ S-curve | capture=The dialog only | data=Riverside Office Tower -->

## 16.5 Snapshots over time

**Navigation.** Gantt Master ▸ Schedule ▸ Earned Value, or the **Earned Value** smart button on the project

One snapshot per project and status date keeps PV, EV, AC, the variances, the indexes and the forecast. The list colours SPI and CPI (red below 0.9, orange below 1); filters **Behind Schedule** and **Over Budget**; graph and pivot views show the trend.

![Figure 16-3: Earned value snapshots of the tower](figures/FIG-16-03.png)
<!-- fig: shot=core/gn_evm_snapshots | nav=Gantt Master ▸ Schedule ▸ Earned Value, search Riverside | capture=List of weekly snapshots | data=Demo weekly snapshots -->

![Figure 16-4: The graph view of the snapshots](figures/FIG-16-04.png)
<!-- fig: shot=core/gn_evm_graph | nav=Gantt Master ▸ Schedule ▸ Earned Value ▸ Graph | capture=Graph view, grouping removed | data=Demo weekly snapshots -->

### Record earned value now

**Purpose.** Keep today's figures, for example before a steering meeting.

**Navigation.** Project ▸ *project* ▸ **Earned Value** tab

**Before you begin.** You are a **Planner**; the project has an active cost baseline.

1. Click **Record Earned Value Now** ("Keep today's figures (the status date's). Gantt Master does it every week.").

**Result.** "Earned value recorded for ‹project›." A second recording on the same status date replaces the first. Snapshots can be deleted by Gantt Master Administrators; their project and date cannot be changed.

<!-- part: VI | Reference -->

# 17 Troubleshooting

Find the message you see in the tables below. The text is the exact English wording; ‹…› stands for a name or a number.

## 17.1 Access messages

<!-- widths: 38,30,32 -->
| Message | Cause | Fix |
|---|---|---|
| "You need Gantt Master access (Viewer or more) to open the Gantt." | The user has no Gantt Master role and opened the Gantt, the Summary, earned value or an export | Give the user the **Viewer** role or more (chapter 2) |
| "You cannot open this project in Gantt Master." | The project is private, or of a company not selected | Follow the project, change its visibility, or select its company in the company switcher |
| "You need Gantt Master Planner rights to change the schedule." | A Viewer's change reached the server (for example from an old browser tab) | Give **Planner**, or reload the page |
| "Gantt Master Viewers cannot create tasks or sub-tasks. Ask an administrator for the Gantt Master Planner role." | A Viewer (without Planner) created or duplicated a task, also in Project | Give **Planner**, or remove the Gantt Master role if the person only needs Project |
| "Gantt Master needs to move "‹task›" (‹project›), but you are not allowed to edit it. Ask a project manager to reschedule." | Your change moves a task you cannot edit | A user with rights on all the project's tasks reschedules it |

## 17.2 Messages when saving a change

In the Gantt these appear in a red notification titled **The change was not saved**, and the plan reloads.

<!-- widths: 38,30,32 -->
| Message | Cause | Fix |
|---|---|---|
| "Task "‹name›": the scheduled finish is before the scheduled start." | A finish earlier than the start | Correct one of the two dates |
| "Task "‹name›": the actual finish is before the actual start." | Actual dates in the wrong order | Correct the actual dates |
| "Task "‹name›": the constraint "‹type›" needs a constraint date." | A dated constraint without a date (often from an import) | Set the **Constraint Date** or choose As Soon As Possible |
| "The duration cannot be negative." | Duration below 0 | Type 0 or more |
| "The % complete must be between 0 and 100." | % Complete out of range | Type 0 to 100 |
| "These two tasks are already linked." | A second link between the same two tasks | Change the existing link |
| "A task cannot depend on itself." | Predecessor and successor are the same task | Pick another task |
| "Tasks of different companies cannot be linked: ‹tasks›" | The tasks belong to two companies | Link tasks of the same company only |
| "A task cannot be linked to its own parent task: ‹tasks›" | Link between a task and its parent or sub-task | Link the sub-tasks or the sibling summaries |
| "This link would create a loop: ‹A → B → A›" | The link closes a cycle | Remove one link of the loop |
| "This resource is already assigned to the task." | The same resource twice on a task | Change the units of the existing line |
| "Units must be greater than 0 %." | Units 0 or less | Type a positive value |
| "‹resource› belongs to another company than the task ‹task›." | Resource and task of different companies | Pick a resource of that company, or a shared one |
| "Gantt Master cannot schedule ‹project›: the dependencies form a loop (‹loop›)." | A loop that appears only once summary links reach their sub-tasks | Remove a link of the named loop |
| "Gantt Master cannot schedule ‹project›: The working calendar has no working time after ‹date›." (or "before") | A calendar without working time for about four years | Give the calendar working hours, or use another calendar |
| "Gantt Master does not know this change: ‹…›", "Gantt Master: a task change without a task.", "Gantt Master cannot change "‹field›" from the Gantt." | The browser runs an older version of the Gantt than the server | Reload the browser page (Ctrl+Shift+R) after an upgrade |

## 17.3 Messages in the Gantt

<!-- widths: 38,30,32 -->
| Message | Cause | Fix |
|---|---|---|
| "Loading the schedule…" stays | The server is busy or unreachable | Wait, then click **Reload** |
| "No project with tasks yet. Create a project and some tasks, then come back." | No visible project has a task | Create tasks in Project |
| "Gantt Master payload schema ‹N› is not 1: reload the page." | Browser and server versions differ | Reload the page |
| "A task cannot depend on itself." (link mode) | Enter pressed on the predecessor itself | Move the target to another row |
| "This task cannot be linked here." | The task is locked, you are a Viewer, or a conflict is pending | Unlock it, get **Planner**, or resolve the conflict |
| "A task cannot be linked to its own parent task." | Successor inside the predecessor's branch, or the reverse | Link a task outside the branch |
| "These two tasks are already linked." | A link exists in either direction | Change the existing link |
| "This link would create a loop." / "This link would create a loop through a summary task." | The successor already leads to the predecessor | Remove a link of the loop; link sub-tasks instead of the summary |
| "‹who› changed ‹count› of these tasks since you opened the plan. Your change was not saved yet." | Someone else changed the same tasks | **Reload** or **Keep mine** (chapter 12) |
| "Some of what you changed was deleted meanwhile. Your change was not saved." | A task, link or assignment you edited was deleted | **Reload** |
| "The first ‹N› rows are exported: collapse the outline to export the rest." | More than 600 visible rows | Collapse summaries and export in parts |
| **The export failed**: "The chart to print is empty or too large." | No row, more than 100 pages, or more than 30 MB | Collapse the outline, choose a smaller zoom |
| **The export failed**: "The chart to print could not be read: ‹…›", "…contains something that is not part of a Gantt chart.", "…contains a "‹x›": not part of a Gantt chart.", "…contains the attribute "‹x›": not part of a Gantt chart.", "…contains a value that is not part of a Gantt chart: ‹k=v›", "…contains text outside of labels." | The safety check of the PDF refused part of the drawing, usually a custom theme value with unusual characters | Use plain colours and lengths in the theme tokens; reload and retry |
| "Earned value needs an active baseline with costs: capture one of type Schedule + Cost." | No active **Schedule + Cost** baseline | Capture one with **Keep** = *Full (with effort and cost)* |
| "Select a task or a link to see and change it here." | Nothing selected | Select a task or a link |

## 17.4 Messages in the lists and forms

<!-- widths: 38,30,32 -->
| Message | Cause | Fix |
|---|---|---|
| "‹project› already has ‹count› baselines (the limit is ‹max›). Delete an old one first." | **Baselines per Project** reached | An administrator deletes an old baseline or raises the setting |
| "Only one baseline can be made active at a time." | Several baselines set active at once | Make one active, with **Make Active Baseline** |
| "A project has only one active baseline." | Two active baselines | Use **Make Active Baseline** |
| "A task appears only once in a baseline." | A duplicate baseline line | Remove the duplicate |
| "Earned value needs an active baseline with costs: capture one of type Schedule + Cost first." | **Record Earned Value Now** without a cost baseline | Capture a *Full (with effort and cost)* baseline |
| "A project has one earned value snapshot per status date." | A second snapshot for the same day | Record again: the snapshot of that day is replaced |
| "A snapshot belongs to its project and its status date." | Changing a snapshot's project or date | Delete it and record again |
| "The Gantt change log is written by Gantt Master only." / "…is an audit trail: entries cannot be changed." / "…cannot be deleted." | Manual change of the audit log | None: by design. Use **Keep Change Log** for retention |
| "Another theme already uses this code." / "Only one theme can be the default." | Duplicate theme code / several defaults | Change the code / use **Make Default** |
| "This token is already defined in the theme." | Same token twice | Edit the existing token |
| "Token name "‹name›": use lowercase letters, digits and dashes only." | A token name with other characters | Rename it, for example *bar-critical* |
| "Token "‹name›": "‹value›" is not an allowed CSS value." | An empty, too long or unsafe value | Use a colour such as *#d93a3a* or a length such as *2px* |
| "Another column already uses this code." | Duplicate column code | Change the code |
| "The width must be at least the minimum width, and the minimum width above 0." | Width below the minimum | Correct the widths |
| "Column "‹name›" needs a field or payload key." / "Column "‹name›": the task has no field "‹field›"." | A column without, or with a wrong, field name | Use an existing task field (developer mode shows the names) |
| "You already have a saved view for this project." | A second saved view for the same user and project | Edit the existing one |

## 17.5 Situations without a message

<!-- widths: 38,62 -->
| Situation | What to do |
|---|---|
| Unticking **Reschedule Automatically** or **Honor Constraint Dates** has no effect | Known defect: set the system parameter to *False* (chapter 5) |
| **Undo Steps** changes nothing | Known: the Gantt keeps 100 steps whatever the setting |
| A task does not appear on the chart | It has no start, duration or milestone flag: schedule it from the **Unscheduled** panel. Cancelled and template tasks never show. |
| A task does not move when its predecessor moves | It is manually scheduled, locked, started or done, or a constraint holds it. Check **Mode**, **Locked** and **Constraint**. |
| A task moved by itself after you dragged it | Dragging an auto task adds Start No Earlier Than; the link or the status date can still push it later |
| Hourly Cost on a resource cannot be saved | On Community without Employees only the superuser can edit resources: set the rate on the assignment, or install Employees (chapter 5) |
| A project administrator does not see a private project's earned value snapshots | Snapshots follow project visibility only: follow the project |
| Bars and the task form disagree | Another user changed the plan: click **Reload** |
| The toolbar shows icons without labels | The window is narrower than 1600 px; hover for the tooltip |
| The PNG is very large | It is drawn at twice the size (4,800 px wide) for sharp printing |

# 18 Glossary

<!-- widths: 24,76 -->
| Term | Meaning |
|---|---|
| Active baseline | The one baseline of a project used for ghost bars, variance, the Summary's slip and earned value |
| Actual cost (AC) | Money spent up to the status date: timesheets and other actual costs |
| As Late As Possible (ALAP) | A constraint that places a task as late as it can go without delaying a successor |
| Auto Scheduled | The engine places the task from its links, constraint and the status date |
| Baseline | A frozen copy of the plan (dates, durations, effort, cost) at one moment |
| BAC | Budget at Completion: total budget of the cost baseline |
| Calendar (working schedule) | The working hours and days off used to count durations |
| Constraint | A date rule on one task (eight types, chapter 7) |
| CPI | Cost Performance Index, EV ÷ AC |
| Critical path | The chain of tasks with no float: any delay moves the finish |
| Cross-project link | A link between tasks of two projects |
| Deadline | A promised date that never moves the task but can create negative float |
| Driving link | The link that sets the successor's start |
| Driving path | The chain of driving links behind a task |
| Duration | Working time of a task on its calendar |
| EAC / ETC / VAC | Estimate at Completion, Estimate to Complete, Variance at Completion |
| Early / late dates | The earliest and latest dates a task can have without delaying the finish |
| Earned value (EV) | Budget of the work done: budget × % complete |
| Effort driven | Duration follows the number of people so the work stays the same |
| Elapsed time | Lag counted around the clock, weekends included |
| Fixed cost | A task cost not tied to hours, spread over the task |
| Free float | Slip allowed without moving any successor |
| Lag / lead | A delay / an overlap on a link |
| Levelling | Delaying tasks until their resources have room |
| Levelling Delay Until | The date set by levelling before which a task does not start |
| Link type | FS, SS, FF or SF (chapter 8) |
| Manually Scheduled | The task keeps the dates you give it |
| Milestone (schedule) | A zero-duration event |
| Negative float | The plan misses a deadline or constraint by that much |
| Over-allocation | More hours planned than a resource has |
| Planned value (PV) | Budget of the work planned by the status date |
| Snapshot | Earned value figures kept for one status date |
| SPI | Schedule Performance Index, EV ÷ PV |
| Status date | The moment progress is reported at; unfinished work is never planned before it |
| Summary task | A task with sub-tasks; its dates come from them |
| TCPI | To-Complete Performance Index |
| Total float | Slip allowed without moving the project finish |
| Unscheduled task | A task with no start, no duration and no milestone flag |
| Units | Share of a resource's working time on a task, in % |
| Variance | Difference with the baseline, in working days (positive = later) |
| WBS | Outline number of a task (1, 1.1, 1.1.2) |
| Workload | Hours planned against hours available per resource |

# Appendix A Menu Map

```
Gantt Master                                   (Viewer and up)
├── Gantt                                   the Gantt chart (URL /odoo/gantt-neo)
├── Schedule
│   ├── Dependencies                        links (Viewer: read only)
│   ├── Assignments                         people and equipment on tasks
│   ├── Baselines
│   ├── Earned Value                        snapshots: list, graph, pivot
│   └── Import & Export                     MS Project & Primavera add-on (Administrator)
├── AI Reports                              AI Planner add-on
├── Change Log                              (Planner and up)
└── Configuration                           (Administrator)
    ├── Settings                            (also needs Odoo Settings rights)
    ├── Themes
    ├── Grid Columns
    └── Saved Views

Settings ▸ Gantt Master                        same settings block as Configuration ▸ Settings
Settings ▸ Technical ▸ Resource             Working Schedules · Resource Time Off · Resources (developer mode)
Settings ▸ Technical ▸ Parameters ▸ System Parameters   tk_gantt_neo.* parameters (developer mode)

Project form
├── Header buttons: Gantt (Viewer) · Reschedule (Administrator) · Capture Baseline (Planner) · Level Resources (Administrator)
├── Smart buttons: Baselines · Earned Value
├── Earned Value tab: S-curve, Value / Performance / Forecast, Record Earned Value Now (Planner)
└── Settings tab ▸ Scheduling (Gantt Master): Scheduling Calendar, Status Date, Deadlines Drive Float, Active Baseline

Task form ▸ Schedule tab: Dates · Constraint · Progress · Analysis · Predecessors · Successors · Resources · Cost
Task search: filters Critical · Schedule Milestones · Unscheduled
Resource form: Hourly Cost
```

![Figure A-1: The Schedule menu](figures/FIG-A-01.png)
<!-- fig: shot=core/gn_menu_schedule | nav=Gantt Master ▸ Schedule | capture=Full window with the Schedule menu open; menu framed | data=Administrator with the MS Project & Primavera add-on -->

![Figure A-2: The Gantt Master buttons on the project form](figures/FIG-A-02.png)
<!-- fig: shot=core/gn_project_form | nav=Project ▸ Riverside Office Tower | capture=Project form; header buttons and smart buttons framed | data=Riverside Office Tower, administrator (AI Planner installed: Ask the AI and AI Reports show too) -->

# Appendix B Field Reference

## B.1 Task (Schedule tab)

<!-- widths: 22,16,62 -->
| Field | Type | Meaning |
|---|---|---|
| **Scheduled Start** / **Scheduled Finish** | Date and time | The dates of the schedule |
| **Duration** | Number | "Working time, in the unit next to it." |
| **Duration Unit** | Hours, Days, Weeks | Default Days |
| **Schedule Milestone** | Check box | "A zero-duration event in the schedule. Not the same as a Project milestone." |
| **Schedule Mode** | Auto Scheduled, Manually Scheduled | Tracked in the task chatter |
| **Task Calendar** | Working schedule | "Overrides the project's scheduling calendar for this task only." |
| **Constraint** | Eight types | Tracked in the task chatter |
| **Constraint Date** | Date and time | Required for dated constraints |
| **Effort Driven** | Check box | "Duration changes when resource units change (Allocated Time stays)." |
| **Locked** | Check box | "Excluded from auto-reschedule and levelling." |
| **Levelling Delay Until** | Date and time | "Set by resource levelling: the task does not start before this moment…" |
| **Bar Colour** | Colour | Colour of the bar in the Gantt |
| **Progress From** | Manual, Rolled up from Sub-tasks | Default Manual |
| **% Complete** | 0–100 | Editable when Progress From is Manual |
| **Actual Start** / **Actual Finish** | Date and time | Recorded progress |
| **WBS** | Text | "Outline number, from the order of tasks and sub-tasks (sequence, then creation)." |
| **Early Start**, **Late Finish** | Date and time | Results of the critical path (read-only) |
| **Total Float (d)** / **Free Float (d)** | Days | Signed working days (read-only) |
| **Critical** | Check box | Read-only |
| **Fixed Cost**, **Other Actual Cost** | Amount | Chapter 16 |
| **Planned Cost**, **Actual Cost**, **Earned Value**, **Cost Variance** | Amount | Computed (Cost Variance: "Earned value minus actual cost: negative means over budget.") |

## B.2 Project (Settings and Earned Value tabs)

<!-- widths: 26,74 -->
| Field | Meaning |
|---|---|
| **Scheduling Calendar** | Working time of the project's tasks (empty = company) |
| **Status Date** | Moment of progress, KPIs and earned value |
| **Deadlines Drive Float** | Deadlines cap late finishes (default on) |
| **Active Baseline** | The active baseline (read-only) |
| **Budget at Completion** … **TCPI** | Earned value figures at the status date (read-only) |

## B.3 Dependency (Schedule ▸ Dependencies)

<!-- widths: 26,74 -->
| Field | Meaning |
|---|---|
| **Predecessor**, **Successor** | The two tasks |
| **Type** | Finish to Start, Start to Start, Finish to Finish, Start to Finish |
| **Lag** | "Positive delays the successor, negative overlaps it (lead)." |
| **Lag Unit** | Hours, Days, Weeks, % of Predecessor Duration |
| **Lag Counts** | Working Time, Elapsed Time |
| **Project**, **Predecessor Project**, **Cross-Project** | Where the tasks are |
| **Driving** | "This link decides the successor's early start (set by the scheduler)." |

## B.4 Assignment (Schedule ▸ Assignments)

<!-- widths: 26,74 -->
| Field | Meaning |
|---|---|
| **Task**, **Project** | The task |
| **Resource** | "A person or a piece of equipment." |
| **Resource Type** | Human or Material |
| **User** | The user of a person |
| **Units (%)** | "Share of this resource's working time committed to the task." Default 100 |
| **Start**, **Finish** | The task's dates |
| **Planned Hours** | "Units % x working hours of the task window on the task calendar." |
| **Hourly Cost** | "Empty = the resource's default cost (timesheet bridge)." |

## B.5 Baseline and baseline line

<!-- widths: 26,74 -->
| Field | Meaning |
|---|---|
| **Name** | For example *Contract Baseline* |
| **Project** | The project |
| **Type** | Schedule Only, Schedule + Cost |
| **Active Baseline** | "The baseline used for ghost bars, variance and EVM." |
| **Captured On**, **Captured By** | When and who |
| **Baseline Start**, **Baseline Finish**, **Baseline Cost** | Span and budget |
| **Tasks and Variance** (lines) | **Task**, **Baseline Start**, **Baseline Finish**, **Current Start**, **Current Finish**, **Start Variance (d)**, **Finish Variance (d)**, **Baseline Duration (h)**, **Baseline Effort (h)**, **Baseline % Complete**, **Baseline Cost**, **Cost Variance** |
| **Note** | "Why this baseline was captured, who signed it off..." |

## B.6 Change Log entry

**When**, **User**, **Source**, **Command**, **Batch**, **Project**, **Task**, **Task Name** ("Kept when the task is deleted."), **Changed**, **Before**, **After**. All read-only.

## B.7 Earned value snapshot

**Status Date**, **Project**, **Baseline**, **Budget at Completion**, **Planned Value**, **Earned Value**, **Actual Cost**, **Schedule Variance**, **Cost Variance**, **Estimate at Completion**, **Estimate to Complete**, **Variance at Completion**, **SPI** ("Schedule performance index, EV / PV: below 1 is behind schedule."), **CPI** ("Cost performance index, EV / AC: below 1 is over budget."), **TCPI**.

## B.8 Theme, token, grid column, saved view

<!-- widths: 20,80 -->
| Record | Fields |
|---|---|
| Theme | **Name**, **Code** ("Technical key, unique."), **Dark Theme**, **Default Theme** ("Used by users who have not picked a theme."), **Sequence**, **Company** ("Leave empty to share with all companies."), **Tokens** |
| Token | **Name** ("CSS variable name without the --gantt-neo- prefix, e.g. bar-critical."), **Value** ("A CSS colour or length, e.g. #d93a3a or 2px.") |
| Grid column | **Label**, **Code**, **Source** (Task Field, Computed by Gantt Master), **Field**, **Formatter** (Text, Outline Number, Date, Date and Time, Duration, Hours, Days, Percentage, Check Box, Selection Label, User Avatars, Amount), **Group** (General, Schedule, Analysis, Resources, Baseline, Cost), **Width**, **Min Width**, **Alignment** (Text Start, Center, Text End), **Visible by Default** |
| Saved view | **User**, **Project** ("Empty = the user's default for every project."), **Theme**, **Zoom**, **Group By**, **Critical Path**, **Links**, **Baseline Bars**, **Float Bars**, **Workload Panel**, **Columns**, **Filter** |

## B.9 Dialogs

<!-- widths: 22,78 -->
| Dialog | Fields and buttons |
|---|---|
| **Capture Baseline** | **Project**, **Name**, **Keep** (Schedule (dates and durations), Full (with effort and cost)), **Make It the Active Baseline**, **Active Now**, **Baselines So Far**; **Capture**, **Discard** |
| **Reschedule ‹project›** | **Project**, **Status Date**, **Finish Now**, **Finish After**, **Critical Tasks**, the changes list; **Apply**, **Preview Again**, **Discard** |
| **Level Resources: ‹project›** | **Project**, **Only Within Float**, **Finish Now**, **Finish After**, counters, the changes list; **Apply**, **Preview Again**, **Clear Levelling**, **Discard** |

## B.10 Grid columns that ship

<!-- widths: 22,22,56 -->
| Group | Visible by default | Hidden by default |
|---|---|---|
| General | WBS, Task | Stage |
| Schedule | Start, Finish, Duration, % Complete | Mode, Constraint, Constraint Date, Deadline, Actual Start, Actual Finish |
| Resources | Assignees | Allocated Time |
| Analysis | Total Float | Free Float, Critical, Early Start, Late Finish |
| Baseline | – | Baseline Finish, Finish Variance |
| Cost | – | Planned Cost, Actual Cost, Earned Value, Cost Variance, Fixed Cost |

# Appendix C Status Reference

Gantt Master has no status bar of its own. A task's scheduling state comes from its data:

<!-- widths: 18,42,40 -->
| State | When | How the scheduler treats it |
|---|---|---|
| Done | Odoo stage done, or an Actual Finish | Fixed at its actual dates; no float; never critical |
| Fixed | Manually Scheduled or Locked, with both dates | Keeps its dates; successors follow |
| Started | Actual Start, not done | Keeps its start; the remaining work resumes no earlier than the status date |
| Auto | Everything else | Placed by links, constraint, levelling delay and status date |
| Summary | Has sub-tasks | Dates rolled up from the sub-tasks |
| Unscheduled | No start, no duration, no milestone flag | Not scheduled; listed in the Unscheduled panel |
| Cancelled | Odoo state cancelled | Left out of the Gantt, the schedule, the KPIs and earned value |
| External | A task of another project reached by a link | Read as fixed, never written |

Badges in the Gantt: **Critical**, **Negative float**, **Late**, **Manual**, **Done**, **Started**, **Locked**, **Unscheduled**.

<!-- widths: 28,72 -->
| Selection | Values |
|---|---|
| Baseline **Type** | Schedule Only, Schedule + Cost |
| Change Log **Source** | Gantt, Form / List, Scheduler, Import, Core Sync, System |
| Levelling **Outcome** | Waits for its resources, Over-allocates on its own, Held by a constraint, Would delay the project, No room found, No longer needs to wait |

> **Note:** The **Import** source exists but is not used: imports by the MS Project & Primavera add-on write no Change Log entries.

# Appendix D Document Names, Sequences and Scheduled Actions

Gantt Master uses no document sequences (no `ir.sequence`). Records get these names:

<!-- widths: 30,70 -->
| Record or file | Name |
|---|---|
| Baseline (default) | Baseline ‹YYYY-MM-DD› |
| Theme copy | ‹name› (copy), code ‹code›_copy_‹timestamp› |
| Link | ‹Predecessor› → ‹Successor› (FS+2d) |
| Assignment | ‹Resource› – ‹Task› (100 %) |
| Saved view | ‹User› – ‹Project› or ‹User› – All Projects |
| PDF, Excel export | ‹Project_Name›_‹YYYY-MM-DD›.pdf / .xlsx |
| PNG, SVG export | ‹Project_Name›.png / .svg |

Scheduled actions (Settings ▸ Technical ▸ Automation ▸ Scheduled Actions):

<!-- widths: 40,14,46 -->
| Name | Every | What it does |
|---|---|---|
| Gantt Master: purge old change log entries | Day | Deletes entries older than **Keep Change Log** days (nothing when 0) |
| Gantt Master: recompute float and critical path | Day | Refreshes early/late dates, float, critical and driving flags; never moves tasks |
| Gantt Master: Earned Value Snapshots | Week | Records earned value for every project with an active cost baseline |

Reports: **Gantt Chart (A3)** and **Gantt Chart (A4)** (landscape, internal layout) are used by the Gantt's Export menu only; they are not in the Print menu.

# Appendix E Changes from the Previous Documentation

The previous combined guide (docs/USER_GUIDE.md, 2 October 2026), INSTALL.md, MIGRATION.md and the README differ from the current code as follows.

<!-- widths: 34,66 -->
| Previous text | Current behaviour |
|---|---|
| Earned value and timesheet costs are separate add-ons; "22 columns ship (27 with Earned Value)" | Both are part of Gantt Master since 19.0.1.2.0; all 27 columns always ship. Timesheet costs switch on by themselves when Timesheets is installed. |
| INSTALL.md: "You get two modules" | Four modules: Gantt Master, Enterprise Bridge (automatic on Enterprise), MS Project & Primavera and AI Planner (optional). |
| MIGRATION.md: an MS Project / Primavera importer "is planned" | It exists: the MS Project & Primavera add-on. |
| Roles table without task creation | Viewers without Planner cannot create tasks or sub-tasks anywhere (new message, chapter 2). |
| Reschedule Automatically and Honor Constraint Dates can be switched off in Settings | Unticking them has no effect (known defect); use the system parameters (chapter 5). |
| "With it off, links win and Must constraints act as no earlier than" | Also: the *no later than* and *must* types still cap the late dates, so negative float can still show. |
| Levelling preview columns "Start Without Levelling, Start, Waits (days), Total Float"; five outcomes | Columns **Task**, **Outcome**, **Resources**, **Start Now**, **Start**, **Moves (days)**, **Total Float (d)**; sixth outcome **No longer needs to wait**; counters **Delays Removed** and **Already Levelled**; only new or changed delays are listed. |
| "Under way = actual start set or % complete above 0" | Also logged timesheet hours, or a stage past the project's first stage. |
| The Summary refreshes when opened or after a reload | It refreshes 1.2 seconds after every change. |
| Image (PNG) "2,400 px wide" | 4,800 px wide (drawn at twice the size). |
| "There is no direction switch" | There is no switch on screen; a browser setting (`tk_gantt_neo.direction` = *rtl* in local storage) forces right to left. |
| Change Log source "Import — created by an MS Project / Primavera import" | Imports write no Change Log entries. |
| Saved views remember "zoom, columns, filters and theme" | Group By and Filter are stored but not used by the Gantt; the open panels and the last project are kept by the browser. |
| Hourly cost "on the resource form" | Menu Settings ▸ Technical ▸ Resource ▸ Resources; on Community without Employees only the superuser can edit resources. |
| Capture "a baseline of type Schedule + Cost" | The dialog's choice reads **Full (with effort and cost)**; the record then reads **Schedule + Cost**. |
| Missing | Marquee selection, Ctrl/Shift+click, clicking a link line, hover tooltips, the column picker in Saved Views, the dark-mode default theme, the "This task cannot be linked here." message, the export error messages, accessibility, the three task search filters. |
