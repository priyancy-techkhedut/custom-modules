---
title: User Manual
product: Gantt Master – MS Project & Primavera
product_full: Gantt Master – MS Project & Primavera | TechKhedut (tk_gantt_neo_exchange)
subtitle: Import MS Project and Primavera P6 plans, export to MS Project, publish milestones to calendars
version: 19.0.1.0.1
platform: Odoo 19 Community and Enterprise, with Gantt Master 19.0.1.2.1
publisher: TechKhedut Inc.
website: www.techkhedut.com
support: www.techkhedut.com
date: 28 October 2026
doc_id: TK-GMX-UM-19
copyright: © 2020–2026 TechKhedut Inc. All rights reserved.
legal: Odoo is a trademark of Odoo S.A. Microsoft Project is a trademark of Microsoft Corporation; Primavera is a trademark of Oracle. TechKhedut is not affiliated with them.
icon: ../_build/icons/ms_project_primavera.png
header: Gantt Master – MS Project & Primavera — User Manual
---

# Document Control

## Revision history

<!-- widths: 12,22,66 -->
| Version | Date | Change |
|---|---|---|
| 1.0 | 2 October 2026 | Published as section 13 of the combined Gantt Master User Guide and in the module README. |
| 2.0 | 28 October 2026 | First separate manual for the add-on. Rewritten against the current code (module version 19.0.1.0.1); corrections are listed in Appendix E. On 28 October 2026 the product was renamed from Gantt Neo to Gantt Master (technical names unchanged). |

## Audience

This manual is for the people who bring plans into Odoo from Microsoft Project or Oracle Primavera P6, who send plans back to Microsoft Project, and who share project milestones with calendar apps. It assumes that you know the Gantt Master chart itself; the core Gantt Master User Manual describes it.

<!-- widths: 28,18,18,18,18 -->
| Chapter | Gantt Master Viewer | Gantt Master Planner | Gantt Master Administrator | Odoo administrator |
|---|---|---|---|---|
| 1 Introduction, 3 Quick Start | Read | Read | Read | Read |
| 2 Roles and Access | Optional | Optional | Read | Read |
| 4 Installation and Preparation | — | Optional | Read | Read |
| 5–7 Import workflow, mapping, rescheduling | — | Optional | Read | Optional |
| 8–9 Running imports, worked examples | — | — | Read | Optional |
| 10 Exporting to MS Project | Read | Read | Read | — |
| 11 Milestone calendars | Read (download) | Read (download) | Read (publish) | — |
| 12 Costs | Optional | Read | Read | — |
| 13–14, Appendices | As needed | As needed | As needed | As needed |

> **Note:** About the screenshots. The figures were captured on 28 October 2026 on an Odoo 19 Enterprise demo database with Gantt Master and this add-on installed, using the two sample files that ship in the module's `tests/fixtures` folder (`office_fitout.xml` and `pipeline_station.xer`). Your figures differ in names, dates, menus added by other apps, and the time zone in which dates are shown.

## Notation

<!-- widths: 30,30,40 -->
| Thing | Written as | Example |
|---|---|---|
| Menu path | App ▸ Menu ▸ Submenu | Gantt Master ▸ Schedule ▸ Import & Export |
| Button, field, tab, status, menu item | **Bold**, the exact on-screen label | Click **Read the File**. Open the **Resources** tab. |
| Value you type or choose | *Italic* | Set **Action** to *Leave Out*. |
| File name, technical name, address | `Code` | `office_fitout.xml`, `/gantt_neo/milestones/` |
| Labels in Microsoft Project or Primavera P6 | Plain text with > between menu levels | File > Save As > XML Format |

<!-- toc -->

<!-- part: I | Getting Started -->

# 1 Introduction

> **Note:** Gantt Master was called Gantt Neo up to October 2026. Only the name changed: the technical module names still start with `tk_gantt_neo`, and the Gantt is still at the address `/odoo/gantt-neo`.

## 1.1 What the add-on does

**Gantt Master – MS Project & Primavera** connects Gantt Master with the two scheduling tools that most project teams already use. It reads a plan saved from Microsoft Project or exported from Primavera P6 and turns it into a new Odoo project, with its working times, people, equipment, links, progress and baseline. It writes any Gantt Master project back to Microsoft Project, and it publishes a project's milestones to calendar apps such as Outlook, Google Calendar and Apple Calendar.

Every import follows the same four stages. You upload the file, you decide which of your Odoo working times and people stand for the file's calendars and resources, you preview the result, and only then do you import. The preview runs the complete import, including the Gantt Master scheduler, and then throws everything away, so you see exactly what the import will create and how its dates compare with the file before anything is saved. A finished import can be undone in one step.

## 1.2 What comes in and what goes out

<!-- widths: 24,38,38 -->
| Direction | What | Where you start it |
|---|---|---|
| In | A Microsoft Project plan saved as XML (`.xml`) | Gantt Master ▸ Schedule ▸ Import & Export ▸ **New**, or **Export ▸ Import MS Project / Primavera…** in the Gantt |
| In | A Primavera P6 export file (`.xer`), with one or several projects | The same places |
| Out | The project as a Microsoft Project XML file (`.xml`) | **Export ▸ MS Project (XML)** in the Gantt |
| Out | The project's milestones as a calendar file (`.ics`) | **Export ▸ Milestones (iCal)** in the Gantt |
| Out | A live milestone calendar address that calendar apps subscribe to | Project form ▸ **Settings** tab ▸ **Publish Milestones** |

Each import creates a new project. The add-on never changes an existing project from a file.

## 1.3 Supported and unsupported formats

<!-- widths: 34,14,52 -->
| Format | Supported | Remarks |
|---|---|---|
| Microsoft Project XML (MSPDI), import | Yes | Every Microsoft Project version since 2002 can save it: File > Save As > XML Format. |
| Primavera P6 XER, import | Yes | Primavera P6: File > Export > XER. A file with several projects is supported; you choose one. |
| Microsoft Project XML, export | Yes | Written in the Project 2010 schema, which current Microsoft Project versions open. |
| iCalendar (`.ics`), export | Yes | Milestones only, as a file or as a live subscription address. |
| Microsoft Project binary (`.mpp`) | No | Save the plan as XML in Microsoft Project first. Gantt Master recognises an `.mpp` file and tells you so. |
| Primavera P6 XML (PMXML) | No | Gantt Master reports it as an XML file that is not an MS Project file. Export XER from Primavera P6 instead. |
| MPX | No | Save as Microsoft Project XML instead. |
| Excel or CSV plans | No | Gantt Master refuses the file with a message that names the supported formats. |
| XER export | No | Export to Microsoft Project XML; Primavera P6 can import that format. |
| Re-import into an existing project | No | Every import creates a new project. See *Re-importing a plan* in chapter 8. |

## 1.4 Where the add-on appears in Odoo

The add-on adds three things to Gantt Master and changes nothing else in it.

- A menu item, **Import & Export**, under Gantt Master ▸ Schedule. It lists every import and every export from the Gantt, and it is where you start a new import. Only Gantt Master Administrators see it.
- Three entries in the Gantt's **Export** menu, after **Excel**: **MS Project (XML)**, **Milestones (iCal)** and, for Gantt Master Administrators, **Import MS Project / Primavera…**.
- A group named **Milestone Calendar (Gantt Master)** on the **Settings** tab of the project form, where Gantt Master Administrators publish a project's milestones.

> **Note:** On Odoo Enterprise with the Gantt Master – Enterprise Bridge add-on installed, a task deadline is stored in the **Committed Deadline** field. The import writes the file's deadlines there, and the export reads them from there. On Community, the import and export use the task's standard deadline. Nothing else in this manual differs between the two editions.

## 1.5 How this manual is organised

Part I introduces the add-on and gets you through a first import. Part II covers installation and how to prepare files, users and working times. Part III explains the import workflow, what each format brings across, and why Gantt Master can schedule some dates differently from the source tool. Part IV covers running, undoing and tracking imports, with two worked examples based on the sample files. Part V covers the export to Microsoft Project, milestone calendars and the cost data that comes across. Part VI holds troubleshooting, a glossary and reference appendices.

# 2 Roles and Access

## 2.1 The roles involved

The add-on uses the three Gantt Master roles from the core module and one standard Odoo Project right. You set them on the user form, in the **Gantt Master** and **Project** sections of the access rights.

<!-- widths: 28,72 -->
| Role | What it means for this add-on |
|---|---|
| Gantt Master **Viewer** | Opens the Gantt and exports a project to MS Project XML or to an iCal file. |
| Gantt Master **Planner** | The same as a Viewer for this add-on. Planners cannot import. |
| Gantt Master **Administrator** | Sees **Import & Export**, creates import jobs, reads files and maps them, reads the import and export log, and publishes milestone feeds. |
| Project **Administrator** (Odoo) | Needed on top of Gantt Master Administrator to **Preview**, **Import** and **Undo Import**, because an import creates a project and an undo deletes one. |

A person who is not an Odoo user at all can still read a published milestone feed: the secret address is the only key it needs.

## 2.2 Role and menu matrix

<!-- widths: 40,15,15,15,15 -->
| Menu or entry | No Gantt Master role | Viewer | Planner | Administrator |
|---|---|---|---|---|
| Gantt Master (root menu) and Gantt Master ▸ Gantt | No | Yes | Yes | Yes |
| Gantt Master ▸ Schedule ▸ Import & Export | No | No | No | Yes |
| Gantt ▸ **Export ▸ MS Project (XML)** | No | Yes | Yes | Yes |
| Gantt ▸ **Export ▸ Milestones (iCal)** | No | Yes | Yes | Yes |
| Gantt ▸ **Export ▸ Import MS Project / Primavera…** | No | No | No | Yes |
| Project form ▸ **Settings** ▸ **Milestone Calendar (Gantt Master)** | No | No | No | Yes |

## 2.3 Role and action matrix

<!-- widths: 36,12,12,12,14,14 -->
| Action | No role | Viewer | Planner | Administrator | Administrator + Project Administrator |
|---|---|---|---|---|---|
| Export a project to MS Project XML or iCal | No | Yes | Yes | Yes | Yes |
| Read the import and export log | No | No | No | Yes | Yes |
| Create an import job, upload a file, **Read the File** | No | No | No | Yes | Yes |
| Map calendars and resources | No | No | No | Yes | Yes |
| **Preview**, **Import** | No | No | No | No | Yes |
| **Undo Import** | No | No | No | No | Yes |
| **Publish Milestones**, **New Address**, **Stop Publishing** | No | No | No | Yes | Yes |
| Read a published milestone feed | Anyone with the address | | | | |

An export only works on a project that the user can see in Odoo. A Gantt Master Administrator without the Project Administrator right can prepare a whole mapping, but **Preview** stops with the message "An import creates a project: it needs the right to create projects (Project: Administrator)."

### Give a user the right to import

**Purpose.** Let a planner bring MS Project and Primavera plans into Odoo.

**Navigation.** Settings ▸ Users & Companies ▸ Users

**Before you begin.** You need Odoo's Administration: Settings right.

1. Open the user.
2. In the access rights, set **Gantt Master** to *Administrator*.
3. Set **Project** to *Administrator*.
4. Save the user.

**Result.** The user sees Gantt Master ▸ Schedule ▸ Import & Export and the **Import MS Project / Primavera…** entry in the Gantt's **Export** menu, and can run imports to the end.

## 2.4 Companies

Each import job belongs to one company, shown in the **Company** field when your database has several companies. The project, the working times and the resources that the import creates belong to that company. You choose the company while the job is in the **Upload** stage; after **Read the File** it is locked. A user sees the import jobs of the companies that are active in their company switcher.

# 3 Quick Start

This chapter takes you through one import of a Microsoft Project file in the fewest steps. Chapter 5 explains each stage in detail.

![Figure 3-1: The empty Import & Export list, with the New button to start an import](figures/FIG-03-01.png)
<!-- fig: shot=exchange/ex_list_empty | nav=Gantt Master ▸ Schedule ▸ Import & Export | capture=The whole list with its empty-state text; New highlighted | data=No imports or exports yet -->

### Import an MS Project file

**Purpose.** Turn a Microsoft Project plan into a scheduled Gantt Master project.

**Navigation.** Gantt Master ▸ Schedule ▸ Import & Export

**Before you begin.** You are a Gantt Master Administrator and a Project Administrator. You have the plan as an `.xml` file (in Microsoft Project: File > Save As > XML Format). You know the time zone in which the plan was made.

1. Click **New**.
2. In **File**, click **Upload your file** and choose the `.xml` file.
3. In **Time Zone of the File**, choose the time zone of the plan, for example *Europe/Paris*.
4. Click **Read the File**.
5. Check **New Project**: this is the name of the project the import will create. Change it if you want.
6. Open the **Resources** tab and check that each person in the file is matched to the right Odoo user. Change **Action** where needed.
7. Click **Preview**.
8. Read the report: the cards, the sentences under them, and the list **What did not come across as is**.
9. Click **Import**.
10. Click **Open in Gantt**.

**Result.** The job shows **Done**, and the new project opens in the Gantt with its tasks, links, assignments, working times and baseline. If the result is not what you wanted, click **Undo Import** on the job to remove it again.

> **Tip:** Try the add-on first with the sample file `office_fitout.xml` from the module's `tests/fixtures` folder. Chapter 9 shows what you should see.

<!-- part: II | Setup -->

# 4 Installation and Preparation

## 4.1 Installing the add-on

The add-on depends only on Gantt Master. It needs no Python packages or system tools beyond a standard Odoo 19 installation, and it adds no scheduled actions, sequences or system parameters. It is not installed automatically with Gantt Master: you install it on purpose.

### Install the add-on

**Purpose.** Add the import, export and milestone calendar features to Gantt Master.

**Navigation.** Apps

**Before you begin.** Gantt Master 19.0.1.2.1 or later is installed. The add-on's folder `tk_gantt_neo_exchange` is on the Odoo add-ons path. You need Odoo's Administration: Settings right.

1. In Apps, remove the **Apps** filter from the search bar.
2. Search for *Gantt Master – MS Project*.
3. On the **Gantt Master – MS Project & Primavera | TechKhedut** card, click **Activate**.

**Result.** Gantt Master ▸ Schedule shows **Import & Export** for Gantt Master Administrators, and the Gantt's **Export** menu shows the new entries. The add-on is translated into Arabic, German, Spanish, French and Portuguese.

## 4.2 Preparing a file in Microsoft Project

Gantt Master reads the XML format that Microsoft Project writes, not the binary `.mpp` format.

### Save a plan as XML in Microsoft Project

**Purpose.** Produce a file that Gantt Master can read.

**Navigation.** Microsoft Project ▸ File > Save As

**Before you begin.** Open the plan in Microsoft Project. If the plan uses inserted subprojects, decide whether you want them as summary tasks in Gantt Master (see chapter 6).

1. Choose File > Save As.
2. In the file type list, choose XML Format (`*.xml`).
3. Save the file.

**Result.** You have an `.xml` file that contains the plan, its calendars, resources, assignments and Baseline 0.

> **Tip:** Before you save, check the plan's Status Date (Project > Status Date in Microsoft Project). Gantt Master uses it to decide where unfinished work may start (chapter 7).

## 4.3 Preparing a file in Primavera P6

### Export a project to XER in Primavera P6

**Purpose.** Produce a file that Gantt Master can read.

**Navigation.** Primavera P6 ▸ File > Export

**Before you begin.** Schedule the project in Primavera P6 so that its data date and dates are current.

1. Choose File > Export.
2. Choose the Primavera PM (XER) format.
3. Select the project or projects to export, and finish the export.

**Result.** You have an `.xer` file. If it contains several projects, you choose which one to import (chapter 5).

> **Important:** Do not use Primavera P6's XML export. Gantt Master reads XML files only when they are Microsoft Project XML, and reports a Primavera XML file as "not an MS Project file".

## 4.4 Limits of a file

<!-- widths: 35,65 -->
| Limit | Value |
|---|---|
| File size | Up to 64 MB. A larger file is refused with "The file is larger than 64 MB." |
| Number of tasks | Up to 50,000 tasks. A larger plan is refused with "The file has … tasks: Gantt Master imports up to 50000." |
| Projects per import | One. A Primavera file with several projects is read one project at a time. |
| Time taken | A plan of about 2,000 tasks takes about 17 seconds for the preview and about the same again for the import. The report shows the time each run took. |

For safety, Gantt Master reads XML without external entities, document type definitions or network access, so a file that relies on any of these cannot be read.

## 4.5 Time zones

A Microsoft Project or Primavera file stores dates as wall-clock times, such as 08:00 on 2 November, without saying in which time zone. The field **Time Zone of the File** tells Gantt Master how to read them. Its help text says: "The dates in the file are wall-clock times of this time zone." It is filled with your own time zone from your user preferences, or UTC if you have none.

Choose the time zone of the place where the plan was made, which is usually the time zone of the site or of the planning office. The same time zone is given to the working times and resources that the import creates.

After the import, Odoo shows each date in the time zone of the person who looks at it. A status date of 12:00 in Paris therefore appears as a different hour to a user whose preferences use another time zone. This is normal and does not change the schedule.

> **Important:** Choosing the wrong time zone shifts every date by the difference between the two zones, and tasks can move to other days. If the report shows many tasks with whole-hour shifts, check this field, click **Back to Mapping**, correct it and preview again.

## 4.6 Preparing users and resources

When it reads a file, Gantt Master proposes an Odoo user or resource for each resource in the file. Good matches save you work in the mapping, so prepare your users before you import.

<!-- widths: 30,70 -->
| Resource in the file | What Gantt Master proposes |
|---|---|
| Person (MS Project Work resource, P6 Labor) | 1. **Assign a User** with the one internal user whose e-mail **or login** equals the e-mail in the file. 2. Otherwise **Assign a User** with the one internal user with the same name. 3. Otherwise **Use a Resource** with the one resource of the company with the same name. 4. Otherwise **Create a Resource**. |
| Equipment (P6 Nonlabor) | Steps 3 and 4 above, with **New Resource Type** set to *Material*. Equipment is never matched to a user. |
| Material | **Leave Out**. |
| Cost (MS Project) | **Leave Out**. |

Names and e-mail addresses are compared without regard to upper and lower case, and only internal users are considered. A match is proposed only when exactly one user or resource fits. When two users share a name, Gantt Master proposes **Create a Resource** and you choose the right person yourself.

### Prepare people for matching

**Purpose.** Let the import assign the file's people to the right Odoo users automatically.

**Navigation.** Settings ▸ Users & Companies ▸ Users

**Before you begin.** Know the e-mail addresses the planners used for resources in Microsoft Project (Resource Information > Email) or Primavera P6 (Resource > Email Address).

1. Open the user who stands for a person in the file.
2. Make sure the user's e-mail or login is the same address as in the file, or that the user's name is the same as in the file.
3. Save the user, and repeat for the other people.

**Result.** After **Read the File**, these people show **Assign a User** with the right user.

> **Note:** Equipment such as a crane, a rig or a vehicle is a *Material* resource in Odoo. Create it under the company's resources before the import if you want the import to use it, or let the import create it.

## 4.7 Preparing working times

Gantt Master proposes **Use Existing** for a calendar in the file when your company, or the shared working times, already contain a working time with the same name (upper and lower case do not matter). Otherwise it proposes **Create It**. If your organisation keeps one standard working time, give it the same name as the planners' calendar, or choose it by hand in the mapping.

Microsoft Project resource calendars, which are derived from a base calendar, are not listed in the mapping. Their days off become time off on the resource that the import creates.

<!-- part: III | Planning -->

# 5 The Import Workflow

## 5.1 Overview

An import is a record in Gantt Master ▸ Schedule ▸ Import & Export called an import job. It moves through four stages, shown in the status bar at the top right of the form.

<!-- widths: 16,42,42 -->
| Stage | What you do | What Gantt Master does |
|---|---|---|
| **Upload** | Choose the file and its time zone. Click **Read the File**. | Checks and reads the file, counts what it contains, lists its calendars and resources with a proposed mapping, and writes notes. |
| **Mapping** | Check the project name, the calendars and the resources. Click **Preview**. | Runs the whole import and the scheduler, compares the dates with the file, then rolls everything back. |
| **Preview** | Read the report. Click **Import**, or **Back to Mapping** to change something. | Runs the import again and keeps it. |
| **Done** | Open the project in the Gantt. If needed, click **Undo Import**. | Links the job to the new project and keeps the report. |

Two more states appear only when they apply: **Failed**, when the import itself stopped, and **Undone**, after an undo. Until the job is **Done**, nothing exists in the database except the job itself.

```
Upload --Read the File--> Mapping --Preview--> Preview --Import--> Done --Undo Import--> Undone
                             ^                    |                  
                             +--Back to Mapping---+        Import error --> Failed
```

## 5.2 Start an import

You can start an import from the Import & Export list or straight from the Gantt.

### Start a new import

**Purpose.** Create the import job that carries the file through the stages.

**Navigation.** Gantt Master ▸ Schedule ▸ Import & Export ▸ **New**, or Gantt Master ▸ Gantt ▸ **Export** ▸ **Import MS Project / Primavera…**

**Before you begin.** You are a Gantt Master Administrator.

1. Click **New** in the Import & Export list, or choose **Import MS Project / Primavera…** in the Gantt's **Export** menu.
2. Optionally, replace the title *New Import* with a name of your own, for example *Tower contract plan*.

**Result.** The form **Import a Plan** opens in the **Upload** stage, with **File**, **Time Zone of the File**, **Run By** and a short explanation of the supported formats.

![Figure 5-1: A new import in the Upload stage, with the File field ready for the upload](figures/FIG-05-01.png)
<!-- fig: shot=exchange/ex_form_new | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ New | capture=The form header and sheet; File highlighted | data=New Import, Time Zone of the File Europe/Paris -->

If you keep the title *New Import*, Gantt Master renames the job after the file, for example `office_fitout.xml`, when it reads the file. A name you typed yourself is kept.

## 5.3 Read the file

### Upload and read a file

**Purpose.** Let Gantt Master check the file and propose a mapping.

**Navigation.** Import job form, **Upload** stage

**Before you begin.** You have an MS Project `.xml` or Primavera `.xer` file of 64 MB or less.

1. In **File**, click **Upload your file** and choose the file.
2. In **Time Zone of the File**, choose the time zone of the plan.
3. If your database has several companies, choose the **Company** that will own the project.
4. Click **Read the File**.

**Result.** The job moves to **Mapping**. The form shows the **Format** it found, the **New Project** name, a row with the counts of the file (**Tasks**, **Summary tasks**, **Milestones**, **Links**, **Assignments**), and the tabs **Calendars**, **Resources** and, when there is something to report, **Notes**.

![Figure 5-2: The sample file uploaded and ready to be read](figures/FIG-05-02.png)
<!-- fig: shot=exchange/ex_form_upload | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) | capture=The form in Upload with the file attached; Read the File highlighted | data=Office Fit-Out (MS Project), office_fitout.xml, Europe/Paris -->

Gantt Master recognises the format from the content of the file, not from its name: an XER file starts with a Primavera header, and an XML file must be a Microsoft Project document. If the file cannot be used, a dialog explains why and the job stays in **Upload**. Chapter 13 lists every message.

The **New Project** name comes from the file:

<!-- widths: 30,70 -->
| Format | Proposed name |
|---|---|
| MS Project XML | The plan's Title, else its Name without `.xml` or `.mpp`, else the file name. |
| Primavera P6 XER | The project's ID and the name of its top WBS element, for example *PS-01 – Pipeline Station*. |

> **Note:** If you upload a different file while the job is not yet **Done**, Gantt Master discards the calendars, resources and projects it had read and sets the job back to **Upload**. Click **Read the File** again.

## 5.4 Choose the project in a Primavera file

A Primavera P6 XER file can contain several projects. Gantt Master lists them in **Project to Import**, each with its number of activities, for example *PS-01 – Pipeline Station (7)*, and reads the one with the most activities first. The field appears only when the file contains two or more projects.

### Read another project from the same XER file

**Purpose.** Import a project other than the one Gantt Master picked.

**Navigation.** Import job form, **Mapping** stage

**Before you begin.** The job holds an XER file with two or more projects.

1. In **Project to Import**, choose the project.
2. Click **Read This Project**.

**Result.** The counts, the **New Project** name, the calendars, the resources and the notes now describe the chosen project.

![Figure 5-3: A Primavera P6 job in Mapping, with the project chosen in Project to Import](figures/FIG-05-03.png)
<!-- fig: shot=exchange/ex_xer_mapping | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (Primavera job) | capture=The form in Mapping; Project to Import highlighted | data=Pipeline Station (Primavera P6), pipeline_station.xer -->

> **Important:** **Read This Project** rebuilds the **Calendars** and **Resources** tabs from the file. Any mapping changes you made before are lost. Choose the project first, then map.

## 5.5 Map the calendars

The **Calendars** tab lists the calendars of the file that the plan uses. The project calendar comes first and has **Project Calendar** ticked.

<!-- widths: 26,74 -->
| Column | Meaning |
|---|---|
| **In the File** | The calendar's name in the file. |
| **Working Time** | A summary of the calendar, for example *Mon–Fri · 40 h a week · 2 exceptions*. *no working day* means the calendar has no working day. |
| **Project Calendar** | Ticked for the calendar the project is scheduled on. |
| **Action** | *Create It* creates an Odoo working time from the file. *Use Existing* uses one of your working times instead. |
| **Working Time in Odoo** | The working time used when **Action** is *Use Existing*. |

### Map a calendar to an existing working time

**Purpose.** Schedule the project on a working time your company already maintains, instead of creating a copy from the file.

**Navigation.** Import job form ▸ **Calendars** tab

**Before you begin.** The job is in **Mapping**.

1. Click the calendar's row.
2. In **Working Time in Odoo**, choose the working time. **Action** changes to *Use Existing*.

**Result.** The import uses your working time for this calendar and does not create a new one. To go back, set **Action** to *Create It*.

![Figure 5-4: The Calendars tab with the two calendars of the sample file](figures/FIG-05-04.png)
<!-- fig: shot=exchange/ex_mapping_calendars | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Calendars | capture=The form in Mapping; the calendar list highlighted | data=Standard (project calendar) and Six-Day Week, both Create It -->

As the note under the list says, "A calendar created from the file keeps its working week and its days off." The working week becomes the working hours of the new working time, and the file's exceptions become time off on that working time: whole days off, and the hours that a shorter day does not work. If a calendar in the file has no working day at all, the new working time gets Monday to Friday, 08:00–12:00 and 13:00–17:00.

When you choose *Use Existing*, the file's days off for that calendar are not brought in: your working time is used as it is.

## 5.6 Map the resources

The **Resources** tab lists the resources of the file with the action Gantt Master proposes (section 4.6).

<!-- widths: 26,74 -->
| Column | Meaning |
|---|---|
| **In the File** | The resource's name in the file. |
| **Type in the File** | *Person*, *Equipment*, *Material* or *Cost*. |
| **Email** | The e-mail address in the file. Hidden by default; show it with the column selector. |
| **Assignments** | How many assignments of the file use this resource. |
| **Action** | What the import does with the resource (table below). |
| **User** | The Odoo user, when **Action** is *Assign a User*. |
| **Resource** | The Odoo resource, when **Action** is *Use a Resource*. |
| **New Resource Type** | *Human* or *Material*, when **Action** is *Create a Resource*. Its help text: "Equipment (cranes, rigs, vehicles) is a Material resource in Odoo." |

<!-- widths: 24,76 -->
| Action | What the import does |
|---|---|
| **Assign a User** | Assigns the tasks to the user, through the user's resource in the company (created if the user has none yet). |
| **Use a Resource** | Assigns the tasks to an existing resource, such as a machine you already keep in Odoo. |
| **Create a Resource** | Creates a resource with the file's name and the chosen **New Resource Type**, on its mapped calendar or the project calendar, with the file's standard rate as its **Hourly Cost**. Days off from its MS Project resource calendar become its time off. |
| **Leave Out** | Ignores the resource and its assignments. The report counts the assignments left out. |

### Change the mapping of a resource

**Purpose.** Assign a resource of the file to the right Odoo user or resource.

**Navigation.** Import job form ▸ **Resources** tab

**Before you begin.** The job is in **Mapping**.

1. Click the resource's row.
2. Choose the **Action**.
3. If you chose *Assign a User*, choose the **User**. If you chose *Use a Resource*, choose the **Resource**. If you chose *Create a Resource*, choose the **New Resource Type**.

**Result.** The row shows the new mapping. Choosing a user or a resource directly also sets **Action** for you.

![Figure 5-5: The Resources tab with a matched user, two resources to create and a material left out](figures/FIG-05-05.png)
<!-- fig: shot=exchange/ex_mapping_resources | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Resources | capture=The form in Mapping; the resource list highlighted | data=Ana Ruiz Assign a User, Bob Stone Create a Resource (Human), Paint Leave Out, Scissor Lift Create a Resource (Material) -->

The note under the list sums up the rules: "People are matched to users by e-mail, then by name. Materials and costs are left out: they are not planned in working time."

> **Note:** A resource of type *Person* in the file can still be a machine. In the sample file, *Scissor Lift* is a Work resource in Microsoft Project, so Gantt Master proposes *Human*; set **New Resource Type** to *Material* so it is planned as equipment.

> **Note:** With *Assign a User* or *Use a Resource*, the existing resource keeps its own working time, time off and hourly cost. The file's rate and the days off of its MS Project resource calendar are applied only to resources that the import creates.

## 5.7 Read the notes

The **Notes** tab appears when the file contains something that Gantt Master cannot take over as it is. Each line starts with a bullet and names up to three examples, followed by "…" when there are more. For example, the sample file gives:

- Recurring calendar exceptions left out (yearly, monthly, weekly): 1 (New Year, Standard). Add those days off to the working time.
- Inactive tasks left out: 1 (Old idea)

![Figure 5-6: The Notes tab after reading the sample file](figures/FIG-05-06.png)
<!-- fig: shot=exchange/ex_mapping_notes | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Notes | capture=The form in Mapping with the Notes tab open | data=office_fitout.xml: recurring New Year exception and inactive task Old idea -->

Notes do not stop the import. They tell you what to check or fix afterwards. Section 13.3 explains every note and what to do about it. Four notes are produced only when the import runs, so they appear in the report and not on this tab: the three notes about assignments, and the note about extra working time on days off.

## 5.8 Preview the import

**Preview** is the heart of the workflow. Its tooltip says: "Runs the whole import, scheduler included, then rolls it back: nothing is saved." Gantt Master creates the working times, the resources, the project, the tasks, the links, the assignments and the baseline, schedules the whole project with its own engine, compares every task's dates with the file, writes the report, and then cancels everything. What you see in the report is what **Import** will produce.

### Preview the import

**Purpose.** See what the import creates and how its dates compare with the file, without saving anything.

**Navigation.** Import job form, **Mapping** stage

**Before you begin.** **New Project** has a name. Every calendar with *Use Existing* has a working time, and every resource with *Assign a User* or *Use a Resource* has a user or a resource. You are also a Project Administrator.

1. Click **Preview**.
2. Wait for the report to appear. A large plan can take a little while.

**Result.** The job moves to **Preview** and the report appears above the tabs. **Import** and **Back to Mapping** replace **Preview**. If the run stopped, the job stays in **Mapping**, a red alert reads "The preview stopped and nothing was saved." with the reason, and nothing is kept.

## 5.9 Read the report

The report has the same layout after the preview and after the import.

![Figure 5-7: The preview report of the sample file](figures/FIG-05-07.png)
<!-- fig: shot=exchange/ex_preview | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Preview | capture=The form in Preview; the result cards highlighted, with the sentences and notes below | data=office_fitout.xml: 15, 3, 2, 15, 7, 100 % -->

**The cards.** **Tasks**, **Summary tasks**, **Milestones**, **Links** and **Assignments** count what the import creates. These are the numbers after clean-up, so they can be lower than the counts read from the file; for example, assignments of a resource you left out are not counted. The last card, **Same dates as the file**, gives the share of compared tasks that Gantt Master schedules on the same dates as the file. It is green when every compared task matches.

**The sentences.** Under the cards, the report says in plain words:

<!-- widths: 45,55 -->
| Sentence | What it tells you |
|---|---|
| "… of … tasks get the same dates in Gantt Master as in the file." | How many tasks were compared and how many match. Summary tasks and tasks without dates are not compared. A task matches when both its start and its finish are within one minute of the file. |
| "Project finish: … in the file, … in Gantt Master." | The finish of the whole plan in both tools. |
| "New working times: …" | The working times the import creates. |
| "New resources: …" | The resources the import creates. |
| "The file's baseline becomes the project's active baseline." | Shown when the MS Project file has a Baseline 0. |

**Tasks scheduled differently.** When some tasks get other dates, a table lists them with **WBS**, **Task**, **Start in the File**, **Start in Gantt Master**, **Shift**, **Finish in the File**, **Finish in Gantt Master** and **Shift**. Shifts are in working days, with a sign: a positive shift means later in Gantt Master. The table shows up to 50 tasks and then "… and … more." Its introduction explains the most common reasons, which chapter 7 describes.

**What did not come across as is.** The notes of section 5.7, plus the notes that only the run can produce, such as "Assignments of resources left out: 1".

**Time.** The last line gives the time the run took, for example *0.5 s*.

## 5.10 Change the mapping after a preview

### Go back and change the mapping

**Purpose.** Correct the mapping after reading the report, then check the result again.

**Navigation.** Import job form, **Preview** stage

**Before you begin.** The job is in **Preview** or **Failed**.

1. Click **Back to Mapping**.
2. Change the project name, the time zone, the calendars or the resources.
3. Click **Preview**.

**Result.** A new report replaces the old one. The last report stays on the form until the next preview finishes.

> **Warning:** While the job is in **Preview**, the **Calendars** and **Resources** tabs can still be edited, but the **Preview** button is not shown. A change made there is imported without being previewed. Always click **Back to Mapping** before you change the mapping.

> **Note:** An import writes no entries in Gantt Master ▸ Change Log. The import job and its report are the record of what came in, who ran it and when.

# 6 What Comes Across

## 6.1 How to read this chapter

This chapter lists, item by item, what the import takes from each format and where it ends up in Gantt Master. The two formats store different things: Primavera P6 has no deadlines, task notes or baseline in an XER file as Gantt Master reads it, and Microsoft Project has no data date. Where a cell says *not read*, the information stays in the source tool.

## 6.2 The project

<!-- widths: 22,39,39 -->
| Item | MS Project XML | Primavera P6 XER |
|---|---|---|
| Project name | Title, else Name without `.xml` or `.mpp` | Project ID and top WBS name, for example *PS-01 – Pipeline Station* |
| Several projects in one file | Not applicable | Listed in **Project to Import**; the one with most activities is proposed |
| Start and finish | Project start and finish dates | Planned start date; scheduled finish, else planned finish |
| **Status Date** | The file's Status Date | The data date (last recalculation date) |
| Hours per day and week | Minutes per day and week (default 8 h and 40 h) | The project calendar's hours per day and week |
| Scheduled from the finish | Read, and noted: Gantt Master schedules from the start | Not applicable |

The new project gets: the **New Project** name, the job's company, the project calendar as its **Scheduling Calendar** (or the company's working time when the file names none), **Task Dependencies** switched on, you as Project Manager, start and expiration dates from the plan, and the **Status Date** from the file. Its visibility is Odoo's default.

## 6.3 Calendars

<!-- widths: 22,39,39 -->
| Item | MS Project XML | Primavera P6 XER |
|---|---|---|
| Which calendars | Base calendars, with their working week and exceptions | The calendars of the project, of its activities and of the resources it uses |
| Days not described | Taken from the base calendar, else MS Project's standard week (Mon–Fri, 08:00–12:00 and 13:00–17:00) | Not applicable |
| Exceptions | Single and multi-day exceptions, including old-style day exceptions | Exception days |
| Recurring exceptions | Left out, noted | Not applicable |
| Work weeks that change during the year | Default week kept, noted | Not applicable |
| Extra working time on a day off | Left out, noted | Left out, noted |
| Resource calendars | Not listed; their days off become time off of a created resource. A different own week is noted. | Listed like any other calendar |

## 6.4 Tasks and outline

<!-- widths: 22,39,39 -->
| Item | MS Project XML | Primavera P6 XER |
|---|---|---|
| Outline | Outline level and ID order; the WBS or outline number is shown in the report | WBS elements become summary tasks; activities sit under them, by start and then by code |
| Empty WBS elements | Not applicable | Left out, noted |
| Inactive tasks | Left out with their sub-tasks, noted | Not applicable |
| External tasks | Left out, noted | Activities of other projects are not read |
| Inserted subprojects | Imported as summary tasks, noted | Not applicable |
| Manually scheduled tasks | **Manually Scheduled** | Not applicable (all **Auto Scheduled**) |
| Notes | Become the task description | Not read |
| Effort driven | **Effort Driven** | Not read |
| Fixed cost | **Fixed Cost** | Not read |
| Summary tasks | **Progress From** set to *Rolled up from Sub-tasks* | Same |

Tasks are created parents first and get no assignees of their own: assignees follow from the assignments. A task calendar that equals the project calendar is not repeated on the task.

## 6.5 Durations and progress

<!-- widths: 22,39,39 -->
| Item | MS Project XML | Primavera P6 XER |
|---|---|---|
| Duration | Duration in its unit: minutes and hours become hours, days stay days, weeks stay weeks, months become days | Always in days |
| Elapsed durations | Become the working time between the file's dates, noted | Not applicable |
| Not started | Duration as in the file | Remaining duration, else original duration |
| In progress | **% complete**, **Actual Start** | Original duration with a duration % complete of (original − remaining) ÷ original, so the remaining work stays; if remaining is not less than original, the remaining duration at 0 % |
| Finished | **% complete**, **Actual Start**, **Actual Finish** | Original duration at 100 %, with actual start and finish |
| Physical % complete | Not applicable | Imported as duration % complete, noted |
| Scheduled dates | Start and finish, for tasks that are not summary tasks | Same |

A task at 100 % with an actual finish is set to *Done*. Milestones and summary tasks get a duration of 0 in Gantt Master; a summary task takes its dates from its sub-tasks.

## 6.6 Milestones, constraints and deadlines

<!-- widths: 22,39,39 -->
| Item | MS Project XML | Primavera P6 XER |
|---|---|---|
| Milestones | Tasks marked Milestone with zero duration, and zero-duration tasks without sub-tasks, become **Schedule Milestone** tasks | Start milestones; finish milestones (on their finish) |
| Milestone with a duration | Imported as a normal task, noted | Not applicable |
| Level of effort, WBS summary activity | Not applicable | Imported as normal tasks with their own duration, noted |
| Constraints | All eight types: As Soon As Possible, As Late As Possible, Must Start On, Must Finish On, Start No Earlier Than, Start No Later Than, Finish No Earlier Than, Finish No Later Than. A dated type without a date becomes As Soon As Possible. | Primary constraint only: As Late As Possible, Start On (Must Start On), Finish On (Must Finish On), Start On or After (Start No Earlier Than), Start On or Before (Start No Later Than), Finish On or After (Finish No Earlier Than), Finish On or Before (Finish No Later Than) |
| Mandatory constraints | Not applicable | Mandatory Start and Mandatory Finish become Must Start On and Must Finish On, noted |
| Secondary constraints | Not applicable | Left out, noted |
| Deadline | The task's deadline (on Enterprise with the bridge: **Committed Deadline**) | Not read |

## 6.7 Links

<!-- widths: 22,39,39 -->
| Item | MS Project XML | Primavera P6 XER |
|---|---|---|
| Types | Finish-to-Start, Start-to-Start, Finish-to-Finish, Start-to-Finish | Same |
| Lag | In its unit: hours, days, weeks, or a percentage of the predecessor's duration; other units become days. Converted on the successor's calendar. | Lag hours, shown in days when they are a multiple of a quarter day, else in hours |
| Elapsed lag | Kept as **Elapsed Time** | Not applicable |
| Links to other projects | Left out, noted | Left out, noted |

For both formats Gantt Master cleans the links before it creates them. Links to tasks that are not in the file, links of a task to itself, and links between a summary task and its own sub-task are left out and noted. When the file holds several links between the same two tasks, one stays: the one with the largest lag. Each link also appears as **Blocked By** on the successor task, as Gantt Master does for any link.

## 6.8 Resources and assignments

<!-- widths: 22,39,39 -->
| Item | MS Project XML | Primavera P6 XER |
|---|---|---|
| Resources read | All resources: Work (Person), Material, Cost | Only the resources used in the project: Labor (Person), Nonlabor (Equipment), Material |
| E-mail | E-mail address (used for matching) | E-mail address (used for matching) |
| Rate | Standard rate, into **Hourly Cost** of a created resource | Latest price per unit, into **Hourly Cost** of a created resource |
| Own calendar | Days off become time off of a created resource | The resource's calendar |
| Max units | Read but not applied | Not read |
| Assignment units | Units × 100 % | Units per hour (target, else remaining) × 100 %; 100 % when missing |
| Assignments skipped | Without a resource or with units of 0 or less | — |

At run time, assignments on summary tasks are left out (assign the sub-tasks instead), several assignments of the same resource to the same task are merged into one, and assignments of resources set to *Leave Out* are dropped. Each of these is counted in the report. After the assignments, the **Effort Driven** setting of each task is applied.

## 6.9 Baseline

Microsoft Project's Baseline 0 becomes a Gantt Master baseline named *Baseline from ‹file name›*, for example *Baseline from office_fitout.xml*. It is the project's **Active Baseline**. It holds the baseline start, finish, duration, work and cost of each task. Its type is *Schedule + Cost* when the file contains baseline costs, and *Schedule Only* otherwise. Other baselines (1 to 10) are not read. A Primavera XER file gives no baseline.

## 6.10 What the import creates in Odoo

<!-- widths: 28,72 -->
| Record | Created when |
|---|---|
| Working time (with its time off) | For each calendar with **Action** *Create It*. Named as in the file, in the file's time zone, in the job's company. |
| Resource (with its time off) | For each resource with **Action** *Create a Resource*. |
| User's resource | When an assigned user has no resource in the company yet, as Odoo's HR apps do. |
| Project | Always one. |
| Tasks, links, assignments | From the file, after clean-up. |
| Baseline | When the MS Project file has a Baseline 0. |

The working time and resource records are created on behalf of the system, so the importing user does not need rights on working times or resources. The job remembers everything it created, which is what makes **Undo Import** possible.

# 7 How Gantt Master Reschedules the Imported Plan

## 7.1 One engine for the whole plan

The import does not copy the file's dates blindly. Gantt Master schedules the imported project with its own engine, once, at the end of the import, from the durations, links, constraints, calendars and progress that came across. This gives you a project that behaves in Gantt Master exactly as a project planned there: the next change you make reschedules it in the same way.

For most plans, the dates are the same as in the source tool. The report tells you how many tasks match and lists the ones that do not, with the shift in working days. Two rules of the Gantt Master engine explain most differences.

## 7.2 The status date

Unfinished work does not start before the project's **Status Date**. In Microsoft Project, a task that should have started last week but has not can keep its planned start in the past. In Gantt Master, the remaining work of such a task starts at the status date. A task in progress keeps its actual start, and its remaining part continues from the status date.

For a Primavera P6 file, the status date is the data date, which P6 uses in the same way, so differences of this kind are rare.

## 7.3 Links on summary tasks

A link to or from a summary task reaches its sub-tasks in Gantt Master: when a summary task follows another task, every one of its sub-tasks follows that task too. Microsoft Project can let a sub-task start earlier than a link on its summary allows. When a plan relies on that, the sub-task moves later in Gantt Master.

## 7.4 Other reasons for different dates

<!-- widths: 35,65 -->
| Reason | What happens |
|---|---|
| The file is scheduled from its finish date | Gantt Master schedules from the start. Tasks keep their durations and links; their dates can move. The notes say so. |
| Recurring calendar exceptions | They are left out, so tasks can be scheduled on days that were days off in the file. Add those days off to the working time. |
| Work weeks that change during the year | The default week is used all year. |
| Elapsed durations | The task lasts the working time between its dates in the file. |
| A different time zone | All dates move by the time difference. Check **Time Zone of the File**. |
| An existing working time | With *Use Existing*, your working time is used instead of the file's calendar, which can have other hours or days off. |

### Check dates that differ

**Purpose.** Decide whether the differences in the report are expected.

**Navigation.** Import job form, **Preview** stage ▸ report ▸ **Tasks scheduled differently**

**Before you begin.** You have previewed the import.

1. Look at the first rows of **Tasks scheduled differently**. Note whether the shifts are whole hours, whole days, or related to the status date.
2. If the shifts are whole hours on most tasks, click **Back to Mapping**, correct **Time Zone of the File**, and preview again.
3. If the shifts start at the status date, accept them: the remaining work now starts from the status date.
4. If the shifts follow a calendar, check the **Calendars** tab and the notes about calendar exceptions.

**Result.** You import knowing why each remaining difference exists.

<!-- part: IV | Execution -->

# 8 Running and Managing Imports

## 8.1 Run the import

### Import the previewed plan

**Purpose.** Create the project from the file, as previewed.

**Navigation.** Import job form, **Preview** stage

**Before you begin.** You have read the report and you are satisfied with it. You are a Gantt Master Administrator and a Project Administrator.

1. Click **Import**.

**Result.** The job moves to **Done**. **Done On** shows the time of the import, **Project** links to the new project, a **Project** button appears at the top of the form, and the report is replaced by the report of the real import. **Open in Gantt** and **Undo Import** appear in the header.

![Figure 8-1: A finished import, with Open in Gantt and the Done stage](figures/FIG-08-01.png)
<!-- fig: shot=exchange/ex_done | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) | capture=The form in Done; Open in Gantt and the status bar highlighted | data=Office Fit-Out (MS Project), project Office Fit-Out -->

**Import** checks the mapping again, reads the file again and runs the same steps as the preview. If something has changed since the preview, for example a working time you chose was deleted, the result can differ from the preview. If the run stops, the job moves to **Failed** and nothing is saved (section 8.5).

> **Note:** **Import** is only available from the **Preview** stage. Without a preview, Gantt Master answers "Preview the import first: it shows what the import creates."

## 8.2 Open the imported project

### Open the project in the Gantt

**Purpose.** See and work on the imported plan.

**Navigation.** Import job form, **Done** stage

**Before you begin.** The job is **Done**.

1. Click **Open in Gantt**.

**Result.** Gantt Master opens on the new project, with its outline, links and milestones.

![Figure 8-2: The imported sample project in the Gantt](figures/FIG-08-02.png)
<!-- fig: shot=exchange/ex_gantt_imported | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Open in Gantt | capture=The Gantt with the imported project | data=Office Fit-Out: Design, Procurement, Build, Move in, Snag list -->

To open the project form instead, click the **Project** button at the top of the job, or the project name in the **Project** field.

## 8.3 Check the imported project

After the first import of a new kind of plan, check these points on the project.

<!-- widths: 32,68 -->
| Where | What to check |
|---|---|
| Project form ▸ **Settings** tab ▸ **Scheduling (Gantt Master)** | **Scheduling Calendar** is the project calendar from the file. **Status Date** is the file's status date. **Active Baseline** is *Baseline from ‹file name›* (MS Project files with a baseline). |
| Project form ▸ **Settings** tab | **Task Dependencies** is switched on. |
| Gantt | Summary tasks, milestones and manually scheduled tasks look as in the source tool. |
| Gantt Master ▸ Schedule ▸ Assignments | The people and equipment are assigned with the expected units. |
| Working times and resources | The names listed in **New working times** and **New resources** exist, with the file's days off. |
| Tasks with notes | The task description holds the MS Project notes. |

## 8.4 Undo an import

**Undo Import** removes what the import created, as far as nothing else uses it yet.

<!-- widths: 40,60 -->
| What | After **Undo Import** |
|---|---|
| The project, with its tasks, links, assignments and baseline | Deleted. |
| Resources the import created | Deleted, with their time off, unless an assignment in another project now uses them. |
| Working times the import created | Deleted, with their time off, unless a project, a task, a resource or a company now uses them. |
| Users' resources (from *Assign a User*) | Kept. |
| Working times and resources you mapped with *Use Existing* or *Use a Resource* | Kept, unchanged. |
| The import job | Kept, in the state **Undone**, without its project. |

### Undo an import

**Purpose.** Remove an imported project, for example to import the plan again with another mapping.

**Navigation.** Gantt Master ▸ Schedule ▸ Import & Export ▸ (job)

**Before you begin.** The job is **Done**. You are a Gantt Master Administrator and a Project Administrator. Any work recorded in the project since the import, such as timesheets or comments, is deleted with it.

1. Open the job.
2. Click **Undo Import**.
3. Read the confirmation "Delete the imported project with all its tasks, and the working times and resources the import created?" and click **Ok**.

**Result.** The job shows **Undone**, its **Project** field is empty, and the project no longer appears in Odoo.

![Figure 8-3: The confirmation before an import is undone](figures/FIG-08-03.png)
<!-- fig: shot=exchange/ex_undo_confirm | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Undo Import | capture=The confirmation dialog over the job form (then Cancel) | data=Office Fit-Out (MS Project), state Done -->

> **Warning:** An undo cannot be reversed. If people have already worked in the project, consider archiving it instead.

## 8.5 When an import fails

If something stops the run during **Import**, Gantt Master rolls back everything the run had created. The job moves to **Failed**, and a red alert at the top of the form reads "The import stopped and nothing was saved." followed by the reason. The reason is the message of the check that stopped the run, for example a link that would create a loop. During **Preview**, the same kind of stop leaves the job in **Mapping** with the alert "The preview stopped and nothing was saved."

![Figure 8-4: A preview stopped by a link loop: the red alert names the loop](figures/FIG-08-04.png)
<!-- fig: shot=exchange/ex_preview_stopped | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Preview | capture=Job form in Mapping with the red alert framed | data=office_fitout.xml with an extra link Draw layout → Survey site (loop); the same alert reads "The import stopped…" in Failed -->

### Recover from a failed import

**Purpose.** Fix the cause and import again.

**Navigation.** Import job form, **Failed** stage

**Before you begin.** Read the reason in the red alert. Section 13.2 lists the most common ones.

1. If the cause is in the mapping, click **Back to Mapping** and correct it.
2. If the cause is in the file, correct the plan in Microsoft Project or Primavera P6, save or export it again, and upload the new file in **File**; then click **Read the File**.
3. Click **Preview**.
4. When the report is as expected, click **Import**.

**Result.** The alert disappears, and the job reaches **Done**.

## 8.6 Re-importing a plan

An import job handles one file, once. After **Done** or **Undone**, the **File** field is locked, and Gantt Master answers "This import is finished: start a new one for another file." if you try to replace it. Gantt Master also never merges a file into an existing project.

### Replace a project with a newer version of the plan

**Purpose.** Bring a revised MS Project or Primavera plan into Odoo.

**Navigation.** Gantt Master ▸ Schedule ▸ Import & Export

**Before you begin.** You have the revised file. Decide whether the old project should be kept for reference.

1. Click **New** and import the revised file as a new project, giving it a distinct **New Project** name.
2. Compare the two projects in the Gantt.
3. When the new project is accepted, undo the old import (section 8.4), or archive the old project if work was recorded in it.

**Result.** The current plan lives in its own project, and the old one is removed or archived.

## 8.7 The Import & Export list

Gantt Master ▸ Schedule ▸ Import & Export lists every import job and every export made from the Gantt, newest first.

![Figure 8-5: The Import & Export list with an import in progress, an export and a finished import](figures/FIG-08-05.png)
<!-- fig: shot=exchange/ex_list_jobs | nav=Gantt Master ▸ Schedule ▸ Import & Export | capture=The whole list | data=Pipeline Station (Primavera P6) in Mapping, Export of Office Fit-Out Done, Office Fit-Out (MS Project) Done -->

<!-- widths: 22,78 -->
| Column | Meaning |
|---|---|
| **Date** | When the job was created. |
| **Name** | The job's name. Exports are named *Export of ‹project›*. |
| **Direction** | *Import* or *Export*. |
| **Format** | *MS Project XML*, *Primavera P6 XER* or *iCalendar*. |
| **Project** | The created or exported project. Empty until an import is **Done**, and again after an undo. |
| **Tasks** | Tasks read from the file, or tasks written by an export. A milestone (iCal) export shows 0. |
| **Run By** | The user who ran the job. |
| **Company** | Optional column, in databases with several companies. |
| **State** | A badge: blue for **Upload**, **Mapping** and **Preview**, green for **Done**, red for **Failed**, grey for **Undone**. |

<!-- widths: 30,70 -->
| Search option | Shows |
|---|---|
| Search **Name**, **Project**, **Run By** | Jobs whose name, project or user matches what you type. |
| Filter **Imports** | Import jobs only. |
| Filter **Exports** | Export rows only. |
| Filter **In Progress** | Imports in **Upload**, **Mapping** or **Preview**. |
| Filter **Failed** | Imports that stopped. |
| Group by **Format**, **Run By**, **Project** | The jobs grouped by these values. |

### Find unfinished imports

**Purpose.** Tidy up imports that were started but never finished.

**Navigation.** Gantt Master ▸ Schedule ▸ Import & Export

**Before you begin.** You are a Gantt Master Administrator.

1. Open the search options and choose the filter **In Progress**.
2. Open each job and either finish it or delete it with **Delete** in the gear (⚙) menu next to its name.

**Result.** Only finished, failed or undone jobs remain. Deleting a job that is not **Done** removes nothing else, because nothing else exists yet.

> **Note:** An export row is written when someone exports from the Gantt, and its state is **Done** at once. It records the project, the format, the counts and who exported. The exported file itself is not stored on the row. **Open in Gantt** on an export row opens the exported project.

# 9 Worked Examples

Both examples use the sample files in the module's `tests/fixtures` folder. They are the files behind the screenshots in this manual.

## 9.1 Example 1: an office fit-out from MS Project

**Example.** The file `office_fitout.xml` is a Microsoft Project 2010 XML plan named *Office Fit-Out*, made in Paris. It has two calendars (*Standard*, Monday to Friday with a day off on 13 November, a half day on 20 November and a recurring New Year holiday; and *Six-Day Week*), four resources (Ana Ruiz, Bob Stone with a rate of 48.50 an hour, the material Paint, and Scissor Lift, entered as a Work resource), three summary tasks (Design, Procurement, Build), the milestones *Design approved* and *Move in*, a manually scheduled *Snag list*, an inactive task *Old idea*, several kinds of lag, a Start No Earlier Than constraint, a Baseline 0 with costs and a status date of 5 November 12:00.

### Import the office fit-out sample

**Purpose.** Walk through a complete MS Project import and know what to expect at each stage.

**Navigation.** Gantt Master ▸ Schedule ▸ Import & Export

**Before you begin.** An internal user *Ana Ruiz* exists with the e-mail *ana.ruiz@example.com*. You have a copy of `office_fitout.xml`.

1. Click **New**, upload `office_fitout.xml` in **File**, and set **Time Zone of the File** to *Europe/Paris*.
2. Click **Read the File**.
3. Check the counts: **Tasks** 15, **Summary tasks** 3, **Milestones** 2, **Links** 15, **Assignments** 8.
4. Open the **Calendars** tab. *Standard* is the project calendar with *Mon–Fri · 40 h a week · 2 exceptions*; *Six-Day Week* shows *Mon–Sat · 48 h a week · 0 exceptions*. Leave both on *Create It*.
5. Open the **Resources** tab. Ana Ruiz shows *Assign a User* with the user Ana Ruiz (matched by e-mail), Bob Stone *Create a Resource*, Paint (*Material*) *Leave Out*, and Scissor Lift *Create a Resource*.
6. On the Scissor Lift row, set **New Resource Type** to *Material*.
7. Open the **Notes** tab. It lists the recurring New Year exception and the inactive task Old idea, both left out.
8. Click **Preview**.
9. Check the report: the cards show 15, 3, 2, 15, 7 and *100 % Same dates as the file*, with "12 of 12 tasks get the same dates in Gantt Master as in the file." and "Project finish: 2026-11-30 17:00 in the file, 2026-11-30 17:00 in Gantt Master."
10. Click **Import**.
11. Click **Open in Gantt**.

**Result.** The job is **Done** and the project *Office Fit-Out* opens in the Gantt.

What the example shows:

<!-- widths: 35,65 -->
| Report item | Why |
|---|---|
| **Assignments** 7, not 8 | Paint is left out; the report notes "Assignments of resources left out: 1". |
| 12 tasks compared, not 15 | The three summary tasks are not compared. |
| New working times: Standard, Six-Day Week | Both calendars were set to *Create It*. |
| New resources: Bob Stone, Scissor Lift | Ana Ruiz uses her user's resource; Paint is left out. |
| The file's baseline becomes the project's active baseline | The project's **Active Baseline** is *Baseline from office_fitout.xml*, of type *Schedule + Cost*. |

Other details you can check in the project: Bob Stone's resource has an **Hourly Cost** of 48.50; the task *Order furniture* has a **Fixed Cost** of 25,000; the milestone *Move in* has its deadline on 30 November at 17:00; *Snag list* is **Manually Scheduled**. Because Ana Ruiz is mapped to an existing user, her own vacation days in the file's resource calendar are not added to her Odoo resource.

## 9.2 Example 2: a pipeline station from Primavera P6

**Example.** The file `pipeline_station.xer` is a Primavera P6 export with two projects: *PS-01* with seven activities and *OTHER* with one. PS-01 uses the calendars *Standard 5 Day* and *Equipment 6 Day*, and the WBS elements Civil, Mechanical and an empty *Not Planned Yet*. Its resources are the crew *Crew A* (e-mail crew.a@example.com), the equipment *Crane 50t* and the material *Concrete*. The file also contains a duplicate pair of links, a link to the other project, a secondary constraint and an activity with a physical % complete.

### Import the pipeline station sample

**Purpose.** Walk through a Primavera P6 import with several projects in one file.

**Navigation.** Gantt Master ▸ Schedule ▸ Import & Export

**Before you begin.** You have a copy of `pipeline_station.xer`. Optionally, a user whose e-mail is *crew.a@example.com*.

1. Click **New**, upload `pipeline_station.xer`, and set **Time Zone of the File** to *Europe/Paris*.
2. Click **Read the File**.
3. Check **Project to Import**: *PS-01 – Pipeline Station (7)*, the project with the most activities. **New Project** is *PS-01 – Pipeline Station*.
4. Check the counts: **Tasks** 9, **Summary tasks** 2, **Milestones** 2, **Links** 6, **Assignments** 5.
5. Open the **Calendars** tab. *Standard 5 Day* is the project calendar; *Equipment 6 Day* is listed too.
6. Open the **Resources** tab. Crane 50t shows *Create a Resource* with **New Resource Type** *Material*, and Concrete shows *Leave Out*. Crew A is matched to a user when one has its e-mail.
7. Click **Preview**, then read the report and its notes.
8. Click **Import**.

**Result.** The project *PS-01 – Pipeline Station* exists with nine tasks; its **Status Date** is the file's data date.

What the example shows:

<!-- widths: 35,65 -->
| Point | Why |
|---|---|
| Nine tasks from seven activities | The WBS elements Civil and Mechanical become two summary tasks; the empty WBS element is left out and noted. |
| All compared tasks get the same dates | The data date becomes the status date, which P6 also respects. |
| Six notes in the report | The empty WBS element, the duplicate link, the link to the other project, the secondary constraint, the physical % complete and the assignments of the left-out material. |
| The activity *Excavate* is at 40 % | An in-progress activity keeps its original duration with a duration % complete, so its remaining work stays. |
| The crane is assigned at 50 % | XER units per hour become assignment units. |

<!-- part: V | Commercial and Analysis -->

# 10 Exporting to MS Project

## 10.1 What the export writes

**Export ▸ MS Project (XML)** writes the open project as a Microsoft Project XML file in the Project 2010 schema, which current Microsoft Project versions open. Any Gantt Master user who can see the project in the Gantt can export it.

<!-- widths: 24,76 -->
| Part | What is written |
|---|---|
| Project | Name and title, start (the project's start date, else its earliest task) and finish, the company's currency, the project calendar, default start and finish times from the project calendar, minutes per day and week, and the **Status Date**. |
| Calendars | The project calendar, the task calendars, the resources' working times, and for each resource with its own time off a calendar derived from its working time. |
| Tasks | In outline order, with the Gantt Master WBS code as WBS and outline number, manual or automatic scheduling, fixed-duration type, duration in hours, days or weeks, effort driven, milestone and summary flags, **Fixed Cost**, % complete, actual dates, constraint and its date, task calendar, deadline and notes (the plain text of the description). |
| Links | Predecessor links with their type and lag, including elapsed and percentage lags. Only links between two tasks of the project. |
| Baseline | The project's **Active Baseline**, written as Baseline 0. |
| Resources | Name, type, initials from the name, the e-mail of the linked user, maximum units of 100 %, the **Hourly Cost** as standard rate, and the working time. |
| Assignments | Units, and work equal to the planned hours. |

## 10.2 Export a project

### Export a project to MS Project XML

**Purpose.** Hand a Gantt Master plan to someone who works in Microsoft Project, or keep an MS Project copy.

**Navigation.** Gantt Master ▸ Gantt ▸ **Export** ▸ **MS Project (XML)**

**Before you begin.** You have at least the Gantt Master Viewer role and can see the project.

1. Open the project in the Gantt.
2. Click **Export**.
3. Choose **MS Project (XML)**.

**Result.** Your browser downloads a file named after the project and today's date, for example `Office_Fit-Out_2026-10-28.xml`. A row *Export of ‹project›* with **Direction** *Export* and state **Done** is added to Import & Export.

![Figure 10-1: The Gantt's Export menu with the add-on's three entries](figures/FIG-10-01.png)
<!-- fig: shot=exchange/ex_export_menu | nav=Gantt Master ▸ Gantt ▸ Export | capture=The open Export menu; MS Project (XML), Milestones (iCal) and Import MS Project / Primavera… highlighted | data=Office Fit-Out -->

### Open the exported file in Microsoft Project

**Purpose.** Continue the plan in Microsoft Project.

**Navigation.** Microsoft Project ▸ File > Open

**Before you begin.** You have the exported `.xml` file.

1. In Microsoft Project, choose File > Open.
2. Choose the XML file type, and select the file.
3. When Microsoft Project asks how to import the file, open it as a new project.

**Result.** The plan opens with its outline, links, calendars, resources, assignments and Baseline 0.

## 10.3 Limits of the export

<!-- widths: 35,65 -->
| Limit | Effect |
|---|---|
| Equipment and material resources | Exported as Work resources. Change their type in Microsoft Project if needed. |
| Cancelled tasks and task templates | Not exported. |
| Done tasks | Exported at 100 %. When a done task has no actual dates, its scheduled dates are written as actual dates. |
| Baselines | Only the active baseline, as Baseline 0. |
| Days off and exceptions | Written for the period from 14 days before the first start to 90 days after the last finish, at most about six years. Days outside that window are not written. |
| The exported file | Not stored in Odoo. Export again to get a new copy. |
| Format | MS Project XML only; there is no XER export. Primavera P6 can import MS Project XML. |

## 10.4 Round trip

Importing `office_fitout.xml`, exporting the project and reading the export again gives the same plan, task by task: the same dates (within a minute), links, calendars, assignments and baseline. The only difference is the material *Paint*, which the import leaves out on purpose. A plan can therefore go from Microsoft Project to Gantt Master and back without losing its schedule.

# 11 Milestone Calendars

## 11.1 Two ways to share milestones

Many stakeholders do not open the Gantt but live in their calendar. Gantt Master can put a project's milestones there in two ways.

<!-- widths: 22,39,39 -->
| | Milestone file (**Milestones (iCal)**) | Live feed (**Publish Milestones**) |
|---|---|---|
| What it is | A one-time `.ics` file | A secret web address that calendar apps subscribe to |
| Who can create it | Any Gantt Master user who can see the project | Gantt Master Administrators |
| Follows schedule changes | No: export again | Yes, at each refresh of the calendar app |
| Who can read it | Whoever receives the file | Anyone who has the address |

Both contain the same events. Only tasks marked **Schedule Milestone** in Gantt Master are included; Odoo's own project milestones (the **Milestones** option of the project) are a different feature and do not appear.

## 11.2 What each event contains

<!-- widths: 28,72 -->
| Part | Content |
|---|---|
| Calendar name | *‹project› – Milestones*, for example *Office Fit-Out – Milestones*. |
| Events | One all-day event per milestone that has a date and is not cancelled, on its date in the project calendar's time zone. |
| Title | The task name. |
| Description | "Project: ‹project›", "WBS: ‹code›", and "Done" for a finished milestone or "On the critical path" for a critical one. |
| Availability | Shown as free time, so the events do not block anyone's agenda. |
| Identity | Each milestone keeps the same event identity, so a subscribed calendar moves the event when the milestone moves. |

## 11.3 Download the milestones

### Download a milestone calendar file

**Purpose.** Send the milestones to someone, or import them into a calendar once.

**Navigation.** Gantt Master ▸ Gantt ▸ **Export** ▸ **Milestones (iCal)**

**Before you begin.** You have at least the Gantt Master Viewer role. The project has milestones.

1. Open the project in the Gantt.
2. Click **Export**.
3. Choose **Milestones (iCal)**.

**Result.** Your browser downloads a file such as `Office_Fit-Out_2026-10-28.ics`. Open it with your calendar app to add the events. An export row with **Format** *iCalendar* is added to Import & Export.

## 11.4 Publish a live milestone feed

### Publish a project's milestones

**Purpose.** Give stakeholders a calendar that follows the schedule.

**Navigation.** Project ▸ Projects ▸ (project) ▸ **Settings** tab ▸ **Milestone Calendar (Gantt Master)**

**Before you begin.** You are a Gantt Master Administrator. To open the project form, use the project card's menu and choose **Settings**, or open the project from the list view.

1. Open the project form and the **Settings** tab.
2. In the group **Milestone Calendar (Gantt Master)**, click **Publish Milestones**.
3. Click the copy icon next to the address that appears.

**Result.** The address is on your clipboard. It has the form `https://‹your server›/gantt_neo/milestones/‹project id›/‹key›.ics`. **New Address** and **Stop Publishing** appear next to it.

![Figure 11-1: The Milestone Calendar group before publishing](figures/FIG-11-01.png)
<!-- fig: shot=exchange/ex_feed_off | nav=Project ▸ Projects ▸ Office Fit-Out ▸ Settings | capture=The lower part of the Settings tab; Publish Milestones highlighted | data=Office Fit-Out, not published -->

![Figure 11-2: The published milestone address with New Address and Stop Publishing](figures/FIG-11-02.png)
<!-- fig: shot=exchange/ex_feed_on | nav=Project ▸ Projects ▸ Office Fit-Out ▸ Settings | capture=The lower part of the Settings tab; the feed address highlighted | data=Office Fit-Out, published -->

The help text under the group says: "Subscribe to the address in Outlook, Google Calendar or Apple Calendar: the milestones follow the schedule. Anyone with the address sees the milestone names and dates."

> **Important:** The address starts with your database's web base address. Outlook on the web and Google Calendar fetch the feed from their own servers, so your Odoo server must be reachable from the internet under that address. An address such as `http://localhost:8099/…` works only on the computer that runs Odoo.

## 11.5 Subscribe to the feed

The exact menus belong to each calendar app and can change with its versions. These are the usual paths.

<!-- widths: 28,72 -->
| Calendar app | How to subscribe |
|---|---|
| Outlook | Add calendar > Subscribe from web, paste the address, give the calendar a name, and import it. |
| Google Calendar | Next to Other calendars, choose + > From URL, paste the address, and add the calendar. |
| Apple Calendar | File > New Calendar Subscription, paste the address, and subscribe. |

### Subscribe to a milestone feed

**Purpose.** See a project's milestones in your own calendar.

**Navigation.** Your calendar app

**Before you begin.** You have received the feed address from a Gantt Master Administrator.

1. In your calendar app, choose the command to subscribe to a calendar from the web (see the table above).
2. Paste the address.
3. Confirm the subscription.

**Result.** A calendar named *‹project› – Milestones* shows the milestones as all-day events. When the schedule moves a milestone, the event moves at the app's next refresh. Each calendar app decides how often it refreshes a subscription, so a change is not visible at once.

The feed is produced in the language of the project manager, and Gantt Master tells calendar apps not to cache it.

## 11.6 Give the feed a new address

If the address has been shared too widely, replace it. Calendars subscribed to the old address stop receiving milestones.

### Replace the feed address

**Purpose.** Cut off everyone who has the current address.

**Navigation.** Project ▸ Projects ▸ (project) ▸ **Settings** tab ▸ **Milestone Calendar (Gantt Master)**

**Before you begin.** The milestones are published. You are a Gantt Master Administrator.

1. Click **New Address**.
2. Read the confirmation "Calendars subscribed to the current address stop receiving the milestones." and click **Ok**.
3. Copy the new address and send it to the people who should keep access.

**Result.** The old address answers "not found"; the new one works.

## 11.7 Stop publishing

### Stop publishing the milestones

**Purpose.** Withdraw the milestone feed.

**Navigation.** Project ▸ Projects ▸ (project) ▸ **Settings** tab ▸ **Milestone Calendar (Gantt Master)**

**Before you begin.** The milestones are published. You are a Gantt Master Administrator.

1. Click **Stop Publishing**.

**Result.** The address disappears from the form and answers "not found". **Publish Milestones** is shown again; publishing again creates a new address.

## 11.8 Privacy

The feed address contains a long random key, and that key is its only protection: anyone who has the address sees the names and dates of the project's milestones, without signing in to Odoo. The feed shows nothing else from the project: no tasks other than milestones, no people and no costs. Treat the address like a shared link. Give it only to the people who need it, use **New Address** when it has spread too far, and use **Stop Publishing** when the project no longer needs it. When the project is deleted or the key is wrong, the address answers "not found".

# 12 Costs That Come Across

## 12.1 Overview

Gantt Master's cost and earned value features, described in the core manual, work on imported projects like on any other. This chapter lists the cost data that the import brings in and the export sends out.

<!-- widths: 26,37,37 -->
| Cost item | Import | Export |
|---|---|---|
| Resource rate | MS Project standard rate, or the latest P6 price per unit, into the **Hourly Cost** of a resource the import creates | The resource's **Hourly Cost** as standard rate |
| Fixed cost of a task | MS Project fixed cost into the task's **Fixed Cost** | The task's **Fixed Cost** |
| Baseline cost | MS Project Baseline 0 cost per task, into the baseline; the baseline type becomes *Schedule + Cost* | The active baseline's cost per task, as Baseline 0 |
| Currency | Not read; amounts are taken in the company's currency | The company's currency code |

## 12.2 Rates

A rate in the file is applied only when the import creates the resource. Users mapped with *Assign a User*, and resources mapped with *Use a Resource*, keep their own **Hourly Cost**. Check those rates on the resources after the import if the file's rates should apply. MS Project cost resources and materials are left out, so their costs do not come across.

## 12.3 Fixed cost and baseline cost

The fixed cost of an MS Project task, such as the 25,000 on *Order furniture* in the sample file, becomes the task's **Fixed Cost**. The baseline cost of each task goes into the imported baseline, which makes it available as the budget for earned value. Primavera P6 XER files give neither fixed costs nor a baseline as Gantt Master reads them; capture a baseline in Gantt Master after the import if you need one.

> **Note:** Amounts are read as numbers and stored in the currency of the job's company. If the plan was costed in another currency, convert the amounts yourself.

<!-- part: VI | Reference -->

# 13 Troubleshooting

## 13.1 Messages in a dialog

These messages appear in an Odoo dialog. The action you tried is not carried out, and nothing changes.

![Figure 13-1: The dialog shown for a file that is neither MS Project XML nor Primavera XER](figures/FIG-13-01.png)
<!-- fig: shot=exchange/ex_error_format | nav=Gantt Master ▸ Schedule ▸ Import & Export ▸ (job) ▸ Read the File | capture=The Invalid Operation dialog only | data=A CSV file uploaded in File -->

<!-- widths: 38,30,32 -->
| Message | Cause | What to do |
|---|---|---|
| "Choose the file to import first." | **Read the File** was clicked without a file. | Upload a file in **File**. |
| "The file is larger than 64 MB." | The file exceeds the size limit. | Remove attachments or unused data from the plan, or split it into several projects. |
| "This is a binary MS Project file (.mpp). Open it in MS Project, save it with File > Save As > XML Format, and import the .xml file." | The file is an `.mpp` file, or another binary Office file. | Save the plan as XML in Microsoft Project (section 4.2). |
| "Gantt Master imports MS Project XML files (.xml) and Primavera P6 files (.xer). In MS Project: File > Save As > XML Format. In Primavera P6: File > Export > XER." | The file is neither XML nor XER, for example a CSV, Excel or PDF file. | Use a supported format (sections 4.2 and 4.3). |
| "The XML file cannot be read: …" | The XML is damaged or cut off, or relies on entities or a document type definition. | Save the file again from Microsoft Project and upload it again. |
| "This XML file is not an MS Project file. In MS Project, use File > Save As > XML Format." | The XML file is not a Microsoft Project file, for example a Primavera P6 XML export. | Save as MS Project XML, or export XER from Primavera P6. |
| "This XER file holds no project." | The XER file contains no project. | Export again from Primavera P6 and select a project. |
| "A calendar of this XER file cannot be read." | A calendar's data in the XER file is damaged. | Open the calendar in Primavera P6, correct or recreate it, and export again. |
| "The file has … tasks: Gantt Master imports up to 50000." | The plan has more than 50,000 tasks. | Split the plan into several projects. |
| "This import is finished: start a new one for another file." | You tried to replace the file of a **Done** or **Undone** job. | Start a new import (section 8.6). |
| "Read the file first." | **Preview** or **Import** was triggered before the file was read. | Click **Read the File**. |
| "Name the project to create." | **New Project** is empty. | Type a project name in **New Project**. |
| "An import creates a project: it needs the right to create projects (Project: Administrator)." | You are a Gantt Master Administrator but not a Project Administrator. | Ask an Odoo administrator to set **Project** to *Administrator* on your user (section 2.3). |
| "Choose the working time to use for the calendar "…"." | A calendar is set to *Use Existing* without a working time. | Choose the **Working Time in Odoo**, or set **Action** to *Create It*. |
| "Choose the user for the resource "…"." | A resource is set to *Assign a User* without a user. | Choose the **User**, or change **Action**. |
| "Choose the resource for "…"." | A resource is set to *Use a Resource* without a resource. | Choose the **Resource**, or change **Action**. |
| "Preview the import first: it shows what the import creates." | **Import** was triggered outside the **Preview** stage. | Click **Preview**, read the report, then **Import**. |
| "Only a finished import can be undone." | **Undo Import** was triggered on a job that is not **Done**. | Nothing to undo: the job created nothing. |
| "Only Gantt Master administrators can publish a milestone calendar." | A user without the Gantt Master Administrator role tried to publish, renew or stop a milestone feed. | Ask a Gantt Master Administrator. |
| Odoo's access error on Gantt Master Import / Export | A Viewer or Planner tried to open or create an import job. | Ask for the Gantt Master Administrator role. |
| "You need Gantt Master access (Viewer or more) to open the Gantt." | A user without a Gantt Master role tried to export. | Ask for at least the Gantt Master Viewer role. |
| "You cannot open this project in Gantt Master." | The user cannot see the project being exported. | Ask to be given access to the project. |

## 13.2 The red alert on the import form

When a preview or an import stops during the run, Gantt Master rolls everything back and shows a red alert at the top of the job form. Its first line says which run stopped:

<!-- widths: 45,55 -->
| First line | Meaning |
|---|---|
| "The preview stopped and nothing was saved." | The preview stopped. The job stays in **Mapping**. |
| "The import stopped and nothing was saved." | The import stopped. The job is **Failed**. |

The second line is the reason. It is the message of the Gantt Master or Odoo check that stopped the run. These are the most common:

<!-- widths: 38,30,32 -->
| Reason | Cause | What to do |
|---|---|---|
| "This link would create a loop: A → B → A" | The file's links form a circle, which no schedule can satisfy. | Remove one of the links in the source tool, export again, and start the import again with the new file. |
| "A task cannot be linked to its own parent task: …" | A link joins a task to the summary task above it in a way the clean-up did not remove. | Remove the link in the source tool and export again. |
| "Tasks of different companies cannot be linked: …" | The mapping uses records of another company. | Check the job's **Company** and the working times and resources chosen in the mapping. |
| Any other text | An unexpected error. The server log records it as "Gantt Master import … failed". | Click **Back to Mapping** and **Preview** again. If the error persists, send the message, the file and the server log to TechKhedut support. |

## 13.3 Notes on the Notes tab and in the report

Notes never stop the import. They list what did not come across as it was. In the texts below, "…" stands for the count and the examples.

<!-- widths: 40,30,30 -->
| Note | Meaning | What to do |
|---|---|---|
| "The file is scheduled back from its finish date. Gantt Master schedules from the start: tasks keep their durations and links, their dates can move." | The MS Project plan is scheduled from its finish. | Check the project finish in the report. Add a constraint or deadline on the key milestones if the finish date must hold. |
| "Recurring calendar exceptions left out (yearly, monthly, weekly): … Add those days off to the working time." | Repeating holidays are not imported. | Add the days off to the working time after the import, then reschedule. |
| "Calendars that change their working week during the year keep their default week: …" | MS Project work weeks (for example summer hours) are not imported. | Adjust the working time in Odoo for the periods concerned. |
| "Resources with a working week of their own use their calendar's week: …" | A resource calendar has its own week; only its days off are imported. | Give the resource its own working time in Odoo if its hours differ. |
| "Extra working time on days off is left out (Odoo working times only take time off): …" | Exceptions that add working time are not imported. Shown in the report only. | Plan such work with a task calendar or a constraint. |
| "Inactive tasks left out: …" | Inactive MS Project tasks, and their sub-tasks, are not imported. | Nothing, unless they should be active; then activate them in MS Project and import again. |
| "Tasks of other projects left out: …" | External tasks of MS Project are not imported. | Recreate the dependency with a constraint or a task in the project if it matters. |
| "Inserted projects imported as summary tasks: …" | Inserted subprojects become summary tasks of the new project. | Check the outline in the Gantt. |
| "Milestones with a duration imported as tasks: …" | A milestone with a duration becomes a normal task. | Set the duration to 0 and tick **Schedule Milestone** if it should be a milestone. |
| "Tasks with an elapsed duration, now lasting the working time between their dates: …" | Elapsed durations become working-time durations. | Check the tasks' finishes in the report. |
| "Links to other projects left out: …" | Cross-project links are not imported. | Recreate the dependency with a constraint if it matters. |
| "Links to tasks that are not in the file left out: …" | A link points to a task that was left out or does not exist. | Usually nothing; check the successor's dates. |
| "Links of a task to itself left out: …" | A task is linked to itself in the file. | Nothing. |
| "Links between a summary task and its own sub-task left out: …" | Such links are not allowed in Gantt Master. | Link the sub-tasks directly if needed. |
| "Extra links between the same two tasks left out (one link per pair: the one with the largest lag stays): …" | Gantt Master keeps one link per pair of tasks. | Check that the remaining link type is right for the pair. |
| "WBS elements without activities left out: …" | Empty P6 WBS elements are not imported. | Nothing, or add a summary task later. |
| "Activities with a physical % complete, imported with their duration % complete so the remaining work stays: …" | P6 physical % complete is not used. | Update the progress in Gantt Master if you report physical progress. |
| "Secondary constraints left out (one constraint per task): …" | Gantt Master has one constraint per task. | Add a deadline if the secondary constraint expressed one. |
| "Mandatory constraints imported as Must Start On / Must Finish On: …" | P6 mandatory constraints become hard date constraints. | Check the tasks: links can no longer move them. |
| "Level of effort and WBS summary activities imported as tasks with their own duration: …" | These P6 activity types become normal tasks. | Adjust their dates or durations after the import if they should follow other tasks. |
| "Assignments on summary tasks left out (assign the sub-tasks): …" | Gantt Master plans work on the tasks that carry it. Shown in the report only. | Assign the sub-tasks. |
| "Assignments of the same resource to the same task merged: …" | Duplicate assignments become one. Shown in the report only. | Check the units on those tasks. |
| "Assignments of resources left out: …" | Assignments of resources set to *Leave Out*. Shown in the report only. | Nothing, or map the resource and preview again. |

## 13.4 Messages in the Gantt

<!-- widths: 38,30,32 -->
| Message | Cause | What to do |
|---|---|---|
| A red notification titled "The export failed", followed by the server's message | The MS Project or iCal export stopped, for example because the user lost access to the project. | Read the message in the notification and act on it (section 13.1). Try again. |

A successful export gives no visible message: the file downloads. Screen readers announce "Exported: MS Project XML" or "Exported: Milestones (iCal)".

## 13.5 Other problems

<!-- widths: 35,65 -->
| Symptom | What to check |
|---|---|
| **Import & Export** is missing under Gantt Master ▸ Schedule. | You need the Gantt Master Administrator role. Check that the add-on is installed. |
| **Import MS Project / Primavera…** is missing from the Export menu. | Only Gantt Master Administrators see it. **MS Project (XML)** and **Milestones (iCal)** are shown to every Gantt Master user. |
| A person was not matched to a user. | The user's e-mail or login must equal the file's e-mail, or the user's name must equal the resource name, and only one internal user may fit (section 4.6). |
| Many tasks shift by whole hours. | **Time Zone of the File** is wrong (section 4.5). |
| Unfinished tasks start later than in the file. | They now start at the status date (section 7.2). |
| A subscribed calendar shows no events. | The project needs **Schedule Milestone** tasks with dates. The server must be reachable from the calendar service (section 11.4). |
| A subscribed calendar stopped updating. | The address was replaced or publishing was stopped. Ask for the current address. |
| An imported project does not appear in the Change Log. | Correct: imports write no Change Log entries. The import job is the record. |

# 14 Glossary

<!-- widths: 26,74 -->
| Term | Meaning |
|---|---|
| Active baseline | The baseline that Gantt Master compares the schedule with. An imported MS Project Baseline 0 becomes the active baseline. |
| Assignment | A resource working on a task, with units in percent. |
| Base calendar | In Microsoft Project, a calendar that projects, tasks and resources use. Gantt Master lists base calendars in the mapping. |
| Baseline 0 | Microsoft Project's main baseline. The only one Gantt Master reads and writes. |
| Data date | Primavera P6's date up to which progress is recorded. It becomes the Gantt Master status date. |
| Exception | A day or period in a calendar that differs from the normal week, such as a holiday or a half day. |
| Feed | The live milestone calendar address that calendar apps subscribe to. |
| iCalendar (`.ics`) | The standard file format for calendar events, read by Outlook, Google Calendar and Apple Calendar. |
| Import job | The record that carries one file through Upload, Mapping, Preview and Done. |
| Lag | The delay between linked tasks. It can be in time units, elapsed time or a percentage of the predecessor. |
| Mapping | The choice, per calendar and resource of the file, of what to use or create in Odoo. |
| Milestone | A task of zero duration that marks an event. In Gantt Master, a task with **Schedule Milestone** ticked. |
| MSPDI | Microsoft Project Data Interchange, the XML format that Microsoft Project saves with File > Save As > XML Format. |
| Preview | A complete trial run of the import that is rolled back, so nothing is saved. |
| Project calendar | The calendar the whole project is scheduled on; in Gantt Master, the project's **Scheduling Calendar**. |
| Resource calendar | In Microsoft Project, a resource's own calendar derived from a base calendar; in Gantt Master, its days off become time off. |
| Round trip | Importing a plan, exporting it again and getting the same plan. |
| Status date | The date up to which progress is reported. Unfinished work does not start before it. |
| Summary task | A task with sub-tasks, whose dates come from them. A P6 WBS element becomes a summary task. |
| Time off | Days or hours in Odoo when a working time or a resource does not work. |
| WBS | Work breakdown structure: the outline of the plan, and the code of each task in it, such as 3.2. |
| Working time | Odoo's name for a calendar of working hours (`resource.calendar`). |
| XER | Primavera P6's export file format. |

# Appendix A Menu Map

```
Gantt Master                                     (Gantt Master Viewer and above)
├── Gantt
│   └── Export (toolbar button)
│       ├── PDF (A3), PDF (A4), Image (PNG), Vector (SVG), Excel     (core)
│       ├── MS Project (XML)                                         (this add-on, Viewer and above)
│       ├── Milestones (iCal)                                        (this add-on, Viewer and above)
│       ├── Import MS Project / Primavera…                           (this add-on, Administrator)
│       ├── Capture baseline…                                        (core)
│       └── Baseline variance                                        (core)
├── Schedule
│   ├── Dependencies
│   ├── Assignments
│   ├── Baselines
│   ├── Earned Value
│   └── Import & Export                       (this add-on, Gantt Master Administrator)
├── Change Log
└── Configuration

Project
└── Projects ▸ (project) ▸ Settings tab
    ├── Scheduling (Gantt Master)                (core)
    └── Milestone Calendar (Gantt Master)        (this add-on, Gantt Master Administrator)
        ├── Publish Milestones
        ├── (feed address with copy button)
        ├── New Address
        └── Stop Publishing
```

Other apps can add their own menus to Gantt Master; for example, the screenshots show **AI Reports** from the AI add-on.

# Appendix B Field Reference

## B.1 Import job (form Import a Plan)

<!-- widths: 24,16,60 -->
| Field | Editable | Meaning |
|---|---|---|
| Name (title) | Yes | The job's name. Default *New Import*, replaced by the file name when the file is read. Placeholder *e.g. Tower contract plan*. |
| **File** | Until Done | The MS Project `.xml` or Primavera `.xer` file. Required for an import. A new file resets the job to **Upload**. |
| **Time Zone of the File** | Until Done | The time zone in which the file's dates are wall-clock times. Default: your time zone, else UTC. |
| **Format** | No | *MS Project XML*, *Primavera P6 XER* or *iCalendar*, found when the file is read. |
| **Project to Import** | Mapping, Failed | The project of a multi-project XER file to read, shown as *name (activities)*. Used with **Read This Project**. |
| **New Project** | Until Done | The name of the project to create. Required from **Mapping** on. |
| **Project** | No | The created project (import) or the exported project (export). |
| **Company** | Upload only | The company that owns the job and what it creates. Shown in databases with several companies. |
| **Run By** | No | The user who created the job. |
| **Done On** | No | When the import or export finished. |
| Counts row: **Tasks**, **Summary tasks**, **Milestones**, **Links**, **Assignments** | No | What the file contains. Hidden once a report exists. |
| **Calendars** tab | Mapping, Preview, Failed | The calendar mapping lines (B.2). |
| **Resources** tab | Mapping, Preview, Failed | The resource mapping lines (B.3). |
| **Notes** tab | No | What the reader could not take over as it is. Shown only when there are notes. |
| Report | No | Cards, sentences, differences and notes of the last preview or of the import. |
| Red alert (Error) | No | Why the last preview or import stopped. |

## B.2 Calendar mapping line

<!-- widths: 24,16,60 -->
| Field | Editable | Meaning |
|---|---|---|
| **In the File** | No | The calendar's name in the file. |
| **Working Time** | No | Days, weekly hours and number of exceptions, for example *Mon–Fri · 40 h a week · 2 exceptions*. |
| **Project Calendar** | No | Ticked for the project's calendar. Listed first. |
| **Action** | Yes | *Create It* (default) or *Use Existing*. Pre-set to *Use Existing* when a working time of the same name exists. |
| **Working Time in Odoo** | Yes | The company's or a shared working time. Choosing one sets **Action** to *Use Existing*. |

## B.3 Resource mapping line

<!-- widths: 24,16,60 -->
| Field | Editable | Meaning |
|---|---|---|
| **In the File** | No | The resource's name in the file. |
| **Type in the File** | No | *Person*, *Equipment*, *Material* or *Cost*. |
| **Email** | No | The e-mail in the file. Optional column, hidden by default. |
| **Assignments** | No | The number of the file's assignments that use the resource. |
| **Action** | Yes | *Assign a User*, *Use a Resource*, *Create a Resource* (default) or *Leave Out*. |
| **User** | Yes | An internal user. Choosing one sets **Action** to *Assign a User*. |
| **Resource** | Yes | A resource of the company. Choosing one sets **Action** to *Use a Resource*. |
| **New Resource Type** | Yes | *Human* (default) or *Material*; pre-set to *Material* for equipment and materials. |

## B.4 Project in the File

Each project found in a Primavera XER file is kept on the job as a line with these fields. You choose among them in **Project to Import**.

<!-- widths: 24,76 -->
| Field | Meaning |
|---|---|
| **Key** | The project's identifier inside the XER file. |
| **Name** | The project's ID and name, for example *PS-01 – Pipeline Station*. |
| **Activities** | The number of activities of the project. |

## B.5 Project fields for the milestone feed

<!-- widths: 28,72 -->
| Field | Meaning |
|---|---|
| **Milestone Calendar Feed** | The feed address, with a copy button. Its help: "Subscribe to this address in Outlook, Google Calendar or Apple Calendar: the project's milestones appear there and follow the schedule. Anyone with the address sees the milestone names and dates." Visible to Gantt Master Administrators. |
| **Milestone Feed Key** | The secret key in the address. A new key is made each time you click **Publish Milestones** or **New Address**; **Stop Publishing** clears it. Not copied when a project is duplicated. |

# Appendix C Status Reference

## C.1 States of an import job

<!-- widths: 14,16,30,40 -->
| State | Badge | Meaning | Buttons |
|---|---|---|---|
| **Upload** | Blue | The job exists; the file is not read yet. | **Read the File** |
| **Mapping** | Blue | The file is read; you map calendars and resources. | **Preview**; **Read This Project** for a multi-project XER file |
| **Preview** | Blue | The trial run succeeded; the report is shown. | **Import**, **Back to Mapping** |
| **Done** | Green | The project exists. | **Open in Gantt**, **Undo Import**, **Project** |
| **Failed** | Red | The import stopped; nothing was saved. | **Preview**, **Back to Mapping**; **Read This Project** for a multi-project XER file |
| **Undone** | Grey | The import was removed. | None |

The status bar always shows **Upload**, **Mapping**, **Preview** and **Done**. **Failed** and **Undone** appear in it only while the job is in that state. The filter **In Progress** in the list shows the three blue states.

Export rows have no status bar. They are created in the state **Done**, and show **Open in Gantt** and **Project** while their project exists.

## C.2 State diagram

```
                 new file (any state before Done) resets to Upload
        +-----------------------------------------------------------+
        v                                                           |
    [Upload] --Read the File--> [Mapping] --Preview, success--> [Preview]
                                 ^   |  ^                           |
                                 |   |  +----Back to Mapping--------+
             Preview, error:     +---+                              |
             stays in Mapping,                                    Import
             red alert                                              |
                                                         +----------+----------+
                                                         |                     |
                                                      success                error
                                                         v                     v
                                                      [Done]               [Failed]
                                                         |           Preview -> [Preview]
                                                    Undo Import      Back to Mapping -> [Mapping]
                                                         v
                                                     [Undone]
```

# Appendix D Document Names and Sequences

The add-on uses no Odoo sequences: jobs, exports and baselines are named from their content.

<!-- widths: 30,40,30 -->
| Item | Pattern | Example |
|---|---|---|
| New import job | *New Import*, renamed to the file name when the file is read, unless you typed a name | `office_fitout.xml` |
| New project (MS Project) | The plan's title, else its name, else the file name without extension | *Office Fit-Out* |
| New project (Primavera P6) | ‹project ID› – ‹top WBS name› | *PS-01 – Pipeline Station* |
| Project in a multi-project XER | ‹name› (‹activities›) | *PS-01 – Pipeline Station (7)* |
| Imported baseline | Baseline from ‹file name› | *Baseline from office_fitout.xml* |
| Time off without a name in the file | Day off | *Day off* |
| Export log row | Export of ‹project› | *Export of Office Fit-Out* |
| MS Project export file | ‹project›_‹YYYY-MM-DD›.xml; spaces become underscores, other special characters are removed | `Office_Fit-Out_2026-10-28.xml` |
| Milestone export file | ‹project›_‹YYYY-MM-DD›.ics | `Office_Fit-Out_2026-10-28.ics` |
| Milestone calendar name | ‹project› – Milestones | *Office Fit-Out – Milestones* |
| Milestone event identity | `tk-gantt-neo-‹database id›-task-‹task id›@techkhedut.com` | Stable for the life of the task |
| Milestone feed address | ‹web base address›`/gantt_neo/milestones/`‹project id›`/`‹key›`.ics` | `https://erp.example.com/gantt_neo/milestones/337/‹key›.ics` |
| File name when a feed is opened in a browser | `milestones.ics` | `milestones.ics` |

# Appendix E Changes from the Previous Documentation

Version 1.0 of this documentation was section 13 of the combined Gantt Master User Guide and the module README. This manual corrects and completes them.

<!-- widths: 38,62 -->
| Previous statement or gap | This manual |
|---|---|
| User Guide §8.3: imports appear in the Change Log with the source *Import* ("Created by an MS Project / Primavera import"). | **Wrong.** An import writes no Change Log entries; this was verified on an Odoo 19 Enterprise database, where the change log stayed empty after an import. The import job is the record (sections 5.10 and 13.5). |
| README: rates come across "with Earned Value". | Earned value is part of Gantt Master itself since 27 October 2026. Rates always go into the **Hourly Cost** of a resource the import creates (chapter 12). |
| README and User Guide: the Import & Export menu shows import jobs. | It lists exports from the Gantt too (section 8.7). |
| README: the Gantt entry is for "administrators who may create projects". | Every Gantt Master Administrator sees it; the right to create projects is checked at **Preview** (chapter 2). |
| Not documented: **Read the File**, the 64 MB and 50,000-task limits, **Back to Mapping**, the **Failed** state. | Chapters 4, 5 and 8, Appendix C. |
| Not documented: **Read This Project** rebuilds the mapping; uploading a new file starts over. | Sections 5.3 and 5.4. |
| Matching "by e-mail, then name". | Also by login, and by resource name for **Use a Resource** (section 4.6). |
| Not documented: **New Resource Type**, MS Project resource calendars not listed. | Sections 4.7 and 5.6. |
| Not documented: the mapping can be edited in **Preview** without a new preview. | Warning in section 5.10. |
| Not documented: undo keeps working times and resources still in use elsewhere. | Section 8.4. |
| "What comes across" merged both formats. | Separate columns per format; deadlines, notes, manual scheduling, effort driven, fixed cost, baseline and resource days off are MS Project only (chapter 6). |
| Missing from "left out": inserted subprojects, milestones with a duration, physical % complete, secondary constraints, empty WBS elements, merged assignments, links to tasks outside the file, schedule from finish. | All 23 notes are listed with what to do (section 13.3). |
| Unsupported formats listed: XER export, Excel import, re-import. | Primavera P6 XML and MPX added (section 1.3). |
| Export: equipment as Work resources, cancelled tasks skipped, active baseline only, days-off window, file not kept. | Section 10.3. |
| Milestone feed: "Outlook or Google Calendar". | Apple Calendar too; privacy, base address and refresh behaviour described (chapter 11). |
| Example 1: Scissor Lift as Material. | Gantt Master proposes *Human* because the file has it as a Work resource; the example sets *Material* by hand (section 9.1). |
| Example 2. | The report's six notes are listed (section 9.2). |
| Messages table incomplete. | Every dialog, alert, note and notification is listed (chapter 13). |
