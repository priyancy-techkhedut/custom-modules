# Document Control

This manual describes ISO Compliance (`tk_iso_compliance`) for Odoo 20.0, with its connections to other Odoo apps, as built in the code base, not as described in the planning notes. Where the project
plan, the progress tracker or an earlier version of the app disagrees with the code, the code wins and the difference is
recorded in the *Reconciliation* table below.

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0.0 | 3 December 2026 | TechKhedut Documentation | First release. Covers the package `tk_iso_compliance_master`: the main app (standards, plan, support, operation, EHS, check, integrity, the dashboard, the printed reports) and its nine Community and eight Enterprise connections. |

## Who this manual is for

| Reader | Start at | Chapters that matter most |
|---|---|---|
| **Quality manager** who runs the management system | Chapter 3 | 5–14, 18–20 |
| **Environment or health and safety manager** | Chapter 4 (switches) | 15, 16, 17, 7 |
| **Internal auditor** | Chapter 18 | 18, 5, 11, 21 |
| **Process owner or employee** | Chapter 3 | 8 (My Reading), 11, 12, 13 |
| **Top management** | Chapter 1 | 19, 20, 7 |
| **Document controller** | Chapter 8 | 8, 22 |
| **Odoo administrator** who sets the app up | Chapter 4 | 2, 4, 22, 23, 24, 28, 29 |
| **Tester** checking the app by hand | Appendix C (Chapter 31) | every chapter, in the order of the test plan |

## Reconciliation with earlier documentation

The app was built in phases, each tracked in `PROGRESS.md` and planned in
`ISO_Compliance_Odoo20_Plan_and_Architecture.md`. The following points were settled in the code differently from how the
plan first described them.

| Point | Earlier documentation says | The code does |
|---|---|---|
| Standards and EHS as add-ons | The plan lists separate add-ons for ISO 9001, 14001 and 45001 data, EHS, Environment and OH&S | Since decision D88 they are part of the main app. ISO 9001 is always on; Environment (ISO 14001) and OH&S (ISO 45001) are switches in Settings that show their menus (Chapter 4). |
| Connections | The plan calls them "bridges" | They are the "connections" listed on the Settings page. Each installs by itself when its Odoo app is installed, or from its checkbox (Chapters 4, 23, 24). |
| Photos in offline audits | The plan promised photo capture with no signal | Scores and evidence notes work offline and are sent when the connection returns; photos and files need a connection (Chapter 18). |
| Store page | The plan included store images | The store page is made by the TechKhedut design team, not described here. |

## About the screenshots

The figures are taken from one database, `claude_iso20_manual`: Odoo Enterprise with every connection of the package and
the demo data. Where a figure has not been captured yet, the manual shows a dashed box with its description.

The companion workbook `Screenshot_Checklist.xlsx` lists every figure with its file name, chapter, caption, the exact
navigation path, what to capture, the demo data it needs and a status column, so the set can be recaptured in one pass after
a change to the screens.

> [!NOTE] Capture screenshots in a browser window at least 1400 px wide, with the developer tools closed, logged in as
> *admin* unless the figure names another user, with the demo data described in the checklist. Keep the same Odoo theme and
> language for every image so the manual reads as one set.

## Conventions used in this manual

| Convention | Meaning | Example |
|---|---|---|
| `App ▸ Menu ▸ Submenu` | A menu path to follow | `ISO Compliance ▸ Quality ▸ Nonconformities` |
| **Bold** | A button, field, tab, status or menu label exactly as it appears on screen | Click **Confirm** |
| *Italic* | A value to type or choose, or a placeholder in a message | Type *Cracked welds on frame B* |
| `Monospace` | A technical name: model, field, file or route | `tk.iso.nonconformity` |
| **Note** callout | Useful background; safe to skip on a first read | — |
| **Important** callout | Something that will cost you time if you miss it | — |
| **Warning** callout | Something that loses data, weakens compliance evidence or cannot be undone | — |

Every procedure in this manual has the same five parts: **Purpose**, **Navigation**, **Before you begin**, **Steps** and
**Result**. You can jump straight to the Steps once you know the app.

ISO clause numbers refer to ISO 9001:2015 unless another standard is named. The app's own guidance texts are written in our
own words; the standards themselves are published by ISO and are not reproduced.

{{TOC}}

{{PART|I|Getting Started|What the app does, who may do what, and a first nonconformity taken from report to closure.}}

# 1 Introduction to ISO Compliance

## 1.1 What the app does

ISO Compliance runs an ISO management system inside Odoo: quality (ISO 9001), environment (ISO 14001) and occupational
health and safety (ISO 45001), one at a time or together as an integrated management system. It keeps the records a
certification auditor asks for, and it keeps them trustworthy: approvals are electronic signatures, signed records lock, and
every change lands in a sealed audit trail.

The app follows the Plan–Do–Check–Act cycle of the standards. Its menus start with the dashboard and then group the work
by subject:

| Menu | ISO clauses | What you do there |
|---|---|---|
| **Dashboard** | 9.1 | Where the management system stands today, what needs someone now, and the trends |
| **Planning** | 4, 5, 6 | Context issues, interested parties, processes, policies, risks, opportunities, objectives, planned changes |
| **Quality** | 8, 10 | Nonconformities, root cause analysis, corrective actions, complaints, suppliers, concerns and speak-up |
| **Safety and Environment** | ISO 14001 and 45001: 6, 8 | Compliance obligations, environmental aspects, hazards, incidents, worker consultation, emergency preparedness |
| **Resources** | 7 | Controlled documents and their approval, competence and training, measuring equipment and calibration, communication |
| **Audits and Reviews** | 9 | Audit programmes and audits, readiness and transitions, KPIs, management reviews |
| **Reporting** | 9, 7.5 | Analyses, the evidence pack for auditors, exports, the audit trail and signatures |
| **Configuration** | — | Settings, the standards you run, the risk matrix, document types and approval routes |

![FIG-01-01] caption: The ISO Compliance dashboard with the main menu | shoot: Screenshot the dashboard | nav: ISO Compliance ▸ Dashboard | capture: The menu bar (Dashboard to Configuration) and the dashboard's Overview with its side menu | data: Demo company

## 1.2 Editions and transitions

The app ships the clauses of ISO 9001:2015 and the new 2026 edition, ISO 14001:2015 and its 2026 edition, and
ISO 45001:2018 with its 2024 amendment, together with a crosswalk from each old edition to the new one. A company records
which edition it is certified to and which it is moving to; the app then shows, clause by clause, what changed and what is
still to do (Chapter 5).

## 1.3 The products

ISO Compliance is sold as one package, **ISO Compliance** (`tk_iso_compliance_master`). It holds 18 modules:

| Part | Contains | Needs |
|---|---|---|
| **The app** | The main app (`tk_iso_compliance`) with ISO 9001, ISO 14001 and ISO 45001 | Odoo Community or Enterprise |
| **Community connections** | Connections with Products, Sales and Purchase, Inventory, Manufacturing, Employees, Maintenance, Surveys, Website and Dashboards | Odoo Community or Enterprise |
| **Enterprise connections** | Connections with Quality, Helpdesk, Documents, Knowledge, Sign, ESG, Planning and Gantt | Odoo Enterprise |

A connection is a small module that installs by itself when both ISO Compliance and its Odoo app are installed, or from its
checkbox on the Settings page (Chapter 4). You never have to install a connection by name.

## 1.4 What makes the records trustworthy

Four rules run through the whole app. You meet them in every chapter:

| Rule | What it means for you |
|---|---|
| **Signed steps** | Approving a document, closing an audit or a corrective action and other key steps ask for your login and password, and record what you signed and why (Chapter 22). |
| **Locks** | A signed or closed record can no longer be changed. To correct it, someone with the right to reopen it reopens it, with a reason and a signature. |
| **Audit trail** | Every status change, signature and, depending on the setting, field change is written to an append-only trail. The trail is sealed every minute, checked every night and anchored outside the database, so that tampering shows. |
| **Roles** | What you see and may change depends on your ISO role on your user (Chapter 2). The menus you do not need are hidden. |

## 1.5 How this manual is organised

| Part | Chapters | Covers |
|---|---|---|
| I Getting Started | 1–3 | This introduction, roles, and a first nonconformity taken from report to closure |
| II Setup | 4–5 | Installing, the Settings page, the standards and editions you run |
| III Plan | 6–7 | Context, processes, risks, opportunities, objectives, changes |
| IV Support | 8–10 | Documents, competence, measuring equipment |
| V Operation | 11–14 | Nonconformities, root causes and corrective actions, complaints and concerns, suppliers |
| VI EHS | 15–17 | Compliance obligations, emergencies, environmental aspects, health and safety |
| VII Check | 18–21 | Audits, KPIs and reports, management review, evidence for auditors and the portal |
| VIII Integrity | 22 | Signatures, locks and the audit trail |
| IX Connections | 23–24 | The Community and Enterprise connections |
| X Reference | 25–31 | Printed reports, menu map, statuses, automation, every error message, glossary, appendices with the manual test plan |

# 2 Roles and access rights

ISO 9001 clause 5.3 asks top management to assign responsibilities and authorities for the management system. In ISO
Compliance you do this with eight ISO roles on the user. A role decides which menus a person sees, which records they may
read, create, edit and delete, and which steps they may sign. This chapter describes the roles, what each may do, and how to
give a role to a user.

## 2.1 The eight roles

The roles sit on the user form under the heading **ISO Compliance**. Odoo shows them as five drop-down fields:

- **ISO Compliance**: one level, chosen from **Reader**, **User**, **Manager** and **Administrator**. Each level includes
  the one before it.
- **Process Owner**, **Document Controller**, **Auditor** and **Top Management**: four extra roles that you add on top
  of the level, each in its own field.

| Role | Field on the user form | Includes | What it is for |
|---|---|---|---|
| **Reader** | **ISO Compliance** | Odoo's internal user | Reads effective documents and confirms reading them, raises concerns, nonconformities and suggestions, sees their own training. |
| **User** | **ISO Compliance** | Reader, and **Project: User** | Creates and edits nonconformities, corrective action tasks, complaints and risks in their own processes. Actions are tasks in the ISO project, so a User can work on them in Project. |
| **Process Owner** | **Process Owner** | User | Owns processes, objectives and risks; approves corrective action plans for their own processes. |
| **Document Controller** | **Document Controller** | User | Manages document types, numbering, distribution and publishing. Cannot approve content they wrote. |
| **Auditor** | **Auditor** | User | Runs audit programmes, audits, findings and supplier evaluations; reads the audit trail. |
| **Top Management** | **Top Management** | Reader | Reads everything including costs; signs the policy, management review minutes and risk acceptance. |
| **Manager** | **ISO Compliance** | Auditor, Process Owner and Document Controller | Everything except the configuration of the integrity settings. |
| **Administrator** | **ISO Compliance** | Manager | Settings, standards data, signature policy, reopening locked records, anchors. |

When you hover over a field on the user form, Odoo shows the description of each role as above.

> [!IMPORTANT] **Top Management** is not part of **Manager** or **Administrator**, and **Top Management** does not include
> **User**. A quality manager who also signs the policy and the management review needs **Manager** (or **Administrator**)
> and **Top Management**. A managing director with only **Top Management** reads nonconformities, actions and complaints
> but cannot create or edit them.

Installing the app gives the **Administrator** role to the Odoo administrator (`admin`) and to OdooBot. Nobody else gets a
role by installing. A user without a role does not see the **ISO Compliance** menu at all.

## 2.2 Role to menu matrix

Menus are hidden from roles that do not need them. **User** below stands for User, Process Owner and Document Controller,
which see the same menus.

| Menu | Reader | User | Auditor | Top Management | Manager | Administrator |
|---|---|---|---|---|---|---|
| `ISO Compliance ▸ Dashboard`, `Audits and Reviews ▸ Readiness`, `Transitions`, `Quality ▸ Raise a Concern`, `Speak Up Anonymously` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Planning` (all items) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Resources ▸ Documents`, `My Reading`, `Competence ▸ Roles`, `Qualifications`, `Training Sessions`, `Auditor Qualifications`, `Communication Plan`, `Equipment and Calibration` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Resources ▸ Versions in Progress`, `Competence ▸ Competence Matrix` | — | ✔ | ✔ | — | ✔ | ✔ |
| `ISO Compliance ▸ Quality ▸ Nonconformities`, `Suppliers ▸ Approved Suppliers`, `Suppliers ▸ Certificates` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Quality ▸ Corrective Actions`, `Root Cause Analyses`, `Complaints`, `Suppliers ▸ Evaluations`, `Suppliers ▸ Corrective Action Requests` | — | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Quality ▸ Concerns` | — | ✔ | ✔ | — | ✔ | ✔ |
| `ISO Compliance ▸ Safety and Environment` (only when switched on, section 2.6) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Audits and Reviews ▸ Audit Programmes`, `Audits`, `Audit Findings`, `KPIs` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews`, `KPI Snapshots` | — | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Audits and Reviews ▸ Take a Snapshot Now` | — | — | — | — | ✔ | ✔ |
| `ISO Compliance ▸ Reporting ▸ Nonconformity Analysis`, `CAPA Ageing`, `Supplier Scorecards` | — | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Reporting ▸ Training Matrix` | — | ✔ | ✔ | — | ✔ | ✔ |
| `ISO Compliance ▸ Reporting ▸ Cost of Quality` | — | — | — | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Reporting ▸ Evidence Pack`, `Evidence Shares`, `Exports` | — | — | — | — | ✔ | ✔ |
| `ISO Compliance ▸ Reporting ▸ Audit Trail` | — | — | ✔ | — | ✔ | ✔ |
| `ISO Compliance ▸ Reporting ▸ Signatures` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| `ISO Compliance ▸ Configuration` (Standards, Risks, Audits and Competence, Documents) | — | — | — | — | ✔ | ✔ |
| `ISO Compliance ▸ Configuration ▸ Settings` | — | — | — | — | — | ✔ |
| `ISO Compliance ▸ Configuration ▸ Integrity` (Seals, Anchors, Signature Attempts, Signature Meanings, Signed Settings Changes) | — | — | — | — | — | ✔ |

> [!NOTE] `Configuration ▸ Import Documents` is meant for the **Document Controller**, but it sits under
> **Configuration**, which only Managers and Administrators see. The same goes for **Document Types** and **Approval
> Routes**, which a Document Controller may create and edit. A Document Controller without **Manager** reaches these
> records only through links, for example the **Type** field on a document and the **Approval Route** field on a type.

A menu is only a shortcut. What a person may do with a record is set by the access rights in the next section, whatever way
they open it (menu, link, smart button or web address).

![FIG-02-01] caption: The ISO Compliance menu as a Reader sees it | shoot: Screenshot the top menu bar with the Quality menu open, logged in as a user with the Reader role only | nav: ISO Compliance ▸ Quality | capture: The menu bar without Configuration, and the Quality menu with Nonconformities, Approved Suppliers, Certificates and the concern pages | data: A test user with ISO Compliance = Reader in claude_iso20_manual

## 2.3 Who may do what

The table summarises the access rights by area. **R** read, **C** create, **E** edit, **D** delete, — no access.
"Own" and "assigned" are explained under the table. A role always has at least the rights of the roles it includes.

| Records | Reader | User | Process Owner | Document Controller | Auditor | Top Management | Manager | Administrator |
|---|---|---|---|---|---|---|---|---|
| Standards library: standards, editions, clauses, crosswalk | R | R | R | R | R | R | R | RCED |
| Standards we run, transition assessments | R | R | R | R | R | R | RCE | RCED |
| Clause applicability, transition lines | R | R, E own | R, E own | R, E own | R, E own | R | RCED | RCED |
| Context issues, interested parties | R | R | RCE | R | R | R | RCED | RCED |
| Processes | R | R | R, E own | R | R | R | RCED | RCED |
| Policies | R | R | R | R | R | RE | RCE | RCED |
| Risk matrix | R | R | R | R | R | R | RCED | RCED |
| Risks | R | RC, E own | RC, E own | RC, E own | RC, E own | RE | RCED | RCED |
| Opportunities | R | RC, E own | RC, E own | RC, E own | RC, E own | R | RCED | RCED |
| Objectives | R | R | RCE | R | R | R | RCED | RCED |
| Change requests | R | RC, E own | RC, E own | RC, E own | RC, E own | RE | RCED | RCED |
| Concerns | — | RE assigned | RE assigned | RE assigned | RE assigned | — | RCE | RCED |
| Controlled documents | R | R | R | RCE | R | R | RCED | RCED |
| Document types, approval routes | R | R | R | RCE | R | R | RCE | RCED |
| Document versions | R effective and to approve | RE | RCE own documents | RCE | RE | R effective and to approve | RCED | RCED |
| Read confirmations | R own | R own | R own | R | R own | R own | RCED | RCED |
| Retention rules | — | — | — | — | — | — | R | RCED |
| Disposal requests | — | — | — | — | — | — | RCE | RCED |
| Job roles, competence catalogue, training sessions, communication plan | R | R | RCE | R | R | R | RCED | RCED |
| Qualifications | R own | R | RCE | R | R | R own | RCED | RCED |
| Auditor qualifications | R | R | R | R | R | R | RCED | RCED |
| Measuring equipment, calibrations, out-of-tolerance assessments | R | RCE | RCE | RCE | RCE | R | RCED | RCED |
| Nonconformities | RC own | RCE | RCE | RCE | RCE | R, C own | RCED | RCED |
| Root cause analyses, corrective actions, complaints, supplier corrective action requests | — | RCE | RCE | RCE | RCE | R | RCED | RCED |
| Approved suppliers | R | R | R | R | RCE | R | RCED | RCED |
| Supplier certificates | R | RCE | RCE | RCE | RCE | R | RCED | RCED |
| Supplier evaluations | — | R | R | R | RCE | R | RCED | RCED |
| Audit programmes, audits, findings, audit checklists | R | R | R | R | RCE | R | RCED | RCED |
| Management reviews and their inputs and decisions | — | R | R | R | R | RCE | RCED | RCED |
| KPIs | R | R | R | R | R | R | RCED | RCED |
| KPI snapshots | — | R | R | R | R | R | R | R |
| Cost of quality entries | — | — | — | — | — | R | RCED | RCED |
| Evidence pack, evidence shares, exports | — | — | — | — | — | — | RCE | RCED |
| Compliance obligations, emergency plans | R | R | RCE | R | R | R | RCED | RCED |
| Compliance evaluations, drills, environmental aspects, hazards, worker consultation | R | RCE | RCE | RCE | RCE | R | RCED | RCED |
| Hazard controls | R | RCED | RCED | RCED | RCED | R | RCED | RCED |
| Incidents | RC own | RCE | RCE | RCE | RCE | RC own | RCED | RCED |
| Signatures | R | R | R | R | R | R | R | R |
| Signature meanings | R | R | R | R | R | R | R | RCE |
| Audit trail entries, seals | — | — | — | — | R | — | R | R |
| Anchors, signature attempts | — | — | — | — | — | — | — | R |
| Signed settings changes | — | — | — | — | — | — | — | RCE |

Lines on a record (the needs of an interested party, the inputs and outputs of a process, the plans and measurements of an
objective, the impacts of a change, the dispositions of a nonconformity, the causes of a root cause analysis, the team and
checklist lines of an audit, the inputs and decisions of a management review) follow their record: you may read them when
you may read the record, and change them when you may change the record.

**Delete** in the table is the right to delete. The app adds its own rule on top: only a record still in its first status
can be deleted; the others are archived or cancelled (Chapter 22). Nobody may delete signatures, trail entries, seals or
anchors.

> [!NOTE] Costs are visible to **Top Management**, **Manager** and **Administrator** only: the **Cost** smart buttons on
> nonconformities and other records, the cost figures on the dashboard and `Reporting ▸ Cost of Quality`.

## 2.4 Records limited to your own

Some rights apply only to some records. These are the "own", "assigned" and "to approve" entries in the table.

| Role | Records | Which ones |
|---|---|---|
| Reader | Nonconformities, incidents | Those they raised themselves. They may raise new ones and read those, not the others. |
| Reader | Document versions | Versions with the status **Effective**, plus every version on which they, or a group they belong to, have an approval step. So an approver who is only a Reader can open and approve the version waiting for them. |
| Reader | Read confirmations, qualifications | Their own. |
| User | Risks, opportunities | Edit those they own, or those of a process they own. |
| User | Incidents | Report and read all; edit those they investigate, reported or whose process they own. |
| User | Change requests, clause applicability, transition lines | Edit those they own. |
| User | Approval delegations | Create and edit their own delegations. |
| User | Concerns | Read and work on concerns assigned to them. The name of the person who raised a concern is shown only to the assignee and to Administrators. |
| Process Owner | Processes | Edit the processes they own. |
| Process Owner | Document versions | Create and edit versions of documents they own. |
| Top Management | Nonconformities, incidents | Create; read all nonconformities, but only the incidents they reported. |
| Manager | Exports | Their own exports. |

A Reader cannot open the list of concerns at all. Anyone with a role can raise a concern from `Quality ▸ Raise a
Concern` or anonymously from `Quality ▸ Speak Up Anonymously` (Chapter 13).

On a record you may not change, the form shows its fields read-only and hides its workflow buttons (for example
**Approve**, **Start**, **Close**); buttons that change nothing, such as **Print**, stay. So a User sees a colleague's risk
read-only, and a Process Owner, Document Controller or User opens an audit without its workflow buttons.

## 2.5 Companies

Every ISO record belongs to a company. You see and change only the records of the companies selected in the company switcher
(top right). This applies to every role, including Administrator, and to the audit trail, seals, anchors and signatures.
Audit checklists without a company are shared with all companies.

Each company has its own settings (Chapter 4): signature rules, field history, lockout, who may reopen, deadlines and
supplier weights. Select the company in the switcher before you open Settings.

## 2.6 Environment and OH&S menus

ISO 14001 and ISO 45001 are part of the app, but their menus are hidden until an Administrator switches them on in
`ISO Compliance ▸ Configuration ▸ Settings` (Chapter 4):

| Switch | Menus it shows |
|---|---|
| **Environmental Management (ISO 14001)** | `ISO Compliance ▸ Safety and Environment` with **Compliance Obligations**, **Compliance Evaluations**, **Environmental Aspects**, **Emergency Plans**, **Drills and Real Events** |
| **Occupational Health and Safety (ISO 45001)** | `ISO Compliance ▸ Safety and Environment` with **Compliance Obligations**, **Compliance Evaluations**, **Hazards**, **Incidents**, **Worker Consultation**, **Emergency Plans**, **Drills and Real Events** |

A switch applies to every internal user of the database. It only shows or hides menus: it does not give anyone access. What
a person may do on the EHS records still comes from their ISO role (section 2.3).

## 2.7 Procedure: give a user an ISO role

**Purpose.** Let a person work in ISO Compliance with the rights their job needs.

**Navigation.** `Settings ▸ Users & Companies ▸ Users`

**Before you begin.** You need Odoo's **Administration: Settings** right. The person must be an internal user (not a portal
user). Decide on the level (Reader, User, Manager or Administrator) and any extra roles.

**Steps**

1. Open `Settings ▸ Users & Companies ▸ Users`.
2. Click the user.
3. Open the **Access Rights** tab.
4. Find the heading **ISO Compliance**.
5. In the **ISO Compliance** field, choose the level, for example **User**.
6. If the person owns processes, choose **Process Owner** in the **Process Owner** field.
7. If the person manages documents, choose **Document Controller** in the **Document Controller** field.
8. If the person audits, choose **Auditor** in the **Auditor** field.
9. If the person is part of top management, choose **Top Management** in the **Top Management** field.
10. Click **Save**.

**Result.** The **ISO Compliance** app appears in the person's main menu at their next page load, with the menus of section
2.2. When you pick **Manager** or **Administrator**, the **Process Owner**, **Document Controller** and **Auditor** fields
show that these roles are already included.

To take a role away, clear the field and save. The person's past records, signatures and trail entries stay as they are.

> [!NOTE] Changes to a user's roles are recorded by Odoo on the user, not in the ISO audit trail. The trail's **Event** list
> has a **Group change** value, but this version writes no such entries.

![FIG-02-02] caption: The ISO roles on the user form | shoot: Screenshot the Access Rights tab of the demo user | nav: Settings ▸ Users & Companies ▸ Users ▸ Marc Demo ▸ Access Rights | capture: The ISO Compliance heading with the five fields: ISO Compliance, Process Owner, Document Controller, Auditor, Top Management | data: Marc Demo (login demo), who has Process Owner in the demo data

## 2.8 Customers, suppliers and auditors outside the company

People outside the company never get an ISO role. They reach the app in three ways, described in Chapter 21:

| Who | How they get in | What they see and do |
|---|---|---|
| Customers | Odoo portal user on their contact | **My Complaints**: file a complaint, follow it and answer whether they accept the reply |
| Suppliers | Odoo portal user on their contact | **Corrective Action Requests** (answer them), **My Certificates** (see them and upload renewed ones), **My Evaluations** (read their scores) |
| Certification body or external auditor | A secret link from `Reporting ▸ Evidence Shares`, no login | The evidence of one standard over a period, read-only, until the link expires or is revoked. Every view is written to the audit trail. |
| Anyone, without logging in | The speak-up page | Raise an anonymous concern and follow it up later with a code |

A portal user sees only the records of their own company (the contact's commercial entity). The Website connection adds a
public complaint form (Chapter 23).

# 3 Quick start

This chapter takes one nonconformity from the moment it is found to its closure, in about fifteen minutes. On the way you
meet the parts of the app you will use every day: a record with a status bar, an action with an effectiveness check, a
signature, and the lock on a closed record. Every step points to the chapter that explains it in full.

## 3.1 Before you start

| You need | Why |
|---|---|
| The demo database, logged in as *admin* | The demo company already has processes, documents and users (Appendix A in Chapter 31). |
| The **Manager** or **Administrator** ISO role | Recording that a nonconformity has no costs is reserved to managers (Chapter 11). *admin* is an Administrator. |
| Your login and password at hand | Closing a record asks for them: that is the electronic signature (Chapter 22). |

> [!NOTE] Settings require a signature for every step by default (Settings ▸ **Signature Required For**, Chapter 4). If
> someone switched a meaning off, the matching step below happens without the **Sign** window.

## 3.2 The scenario

During incoming inspection, three brackets from a supplier have burrs on a mounting hole. It is a minor problem, found
before use: the brackets are set aside and deburred, and the inspector checks the next delivery. You record it as a
minor nonconformity with one correction.

## 3.3 Step 1: raise the nonconformity

1. Open `ISO Compliance ▸ Quality ▸ Nonconformities` and click **New**.
2. Type *Burrs on bracket mounting holes* in **Nonconformity**.
3. Set **Severity** to *Minor* and choose a **Process**, for example *[MGT] Management and planning*.
4. Choose yourself as **Responsible**.
5. In **What Was Found**, type *3 of 50 brackets from the last delivery have burrs on the mounting hole.*
6. Save.

The nonconformity gets its reference and the status **Raised** (Chapter 11). Under the title, the **Next step** box says
*Contain it* and lists what the **Contained** button waits for: the containment and a responsible person (Chapter 11,
*Where it stands*).

![FIG-03-01] caption: A new nonconformity, Raised | shoot: Screenshot the new nonconformity form after saving | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ New | capture: Reference, status bar on Raised, title, severity Minor, process, responsible, What Was Found | data: A nonconformity created during the quick start

## 3.4 Step 2: contain it

1. Open the **Containment** tab and type *The 3 brackets are set aside in the quarantine rack.*
2. Click **Contained**.
3. Click **Containment Verified**.

The status is **Contained**, and the containment shows who verified it and when.

## 3.5 Step 3: investigate and plan the correction

1. Click **Investigate**.
2. Open the **Root Cause** tab. In **Why No Root Cause Analysis**, type *Single minor occurrence, no repeat.* and save.
   A minor nonconformity that is not a repeat may skip the root cause analysis; a major one may not (Chapter 11).
3. Click **Add Action**. In the action form:
   1. Check that **Type** is *Correction*.
   2. Choose yourself as **Owner** and set the **Due Date** to today.
   3. In **What Will Be Done**, type *Deburr the 3 brackets and return them to stock.*
   4. Save, and go back to the nonconformity with the breadcrumb.
4. Click **Actions Planned**.

The status is **Action**. The correction is in the **Actions** tab (Chapter 12).

## 3.6 Step 4: carry out and check the correction

1. Open the correction from the **Actions** tab.
2. Click **Planned**, then **Start**, then **Implemented**.
3. Click **Check Effectiveness**.
4. In the **Result** tab, type *Brackets deburred and checked with a go gauge.* in **Result of the Check**, and save.
5. Click **Effective**. In the **Sign** window, type a **Reason**, your **Login** and **Password**, and click **Sign**.

The correction is **Effective** and locked: its fields can no longer be changed (Chapter 12).

![FIG-03-02] caption: Signing the correction as effective | shoot: Screenshot the Sign window | nav: The quick start correction ▸ Effective | capture: Record, Meaning Verified, the signed values, Reason, Login, Password | data: The correction created in the quick start

## 3.7 Step 5: close the nonconformity

1. Go back to the nonconformity and click **Actions Implemented**. The status is **Verifying**.
2. Open the **Costs** tab and tick **No Costs to Record**. (When the problem cost money, record cost entries instead;
   Chapter 12.)
3. Click **Close**. In the **Sign** window, type a **Reason**, your **Login** and **Password**, and click **Sign**.

The status is **Closed** and the nonconformity is locked. If **Close** refuses, the **Next step** box under the title shows
with a red cross what is still missing. The step bar now shows the date of each step.

![FIG-03-03] caption: The closed nonconformity, locked | shoot: Screenshot the closed nonconformity form | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ the quick start nonconformity | capture: Status bar on Closed, the read-only fields, the chatter with the status changes and the signature | data: The quick start nonconformity after closing

## 3.8 What happened behind the scenes

| What you did | What the app recorded |
|---|---|
| Every status change | A line in the chatter and an entry in the audit trail (`Reporting ▸ Audit Trail`, Chapter 22) |
| **Sign** on the correction and the closure | A signature bound to the values you saw, in `Reporting ▸ Signatures` |
| **Close** | A lock: to change the record now, someone allowed to reopen must reopen it, with a reason and a signature |
| The whole case | Counts on the dashboard and in the KPIs (Chapter 19), and evidence in the auditor's evidence pack (Chapter 21) |

## 3.9 Where to go next

| You want to | Read |
|---|---|
| Give your colleagues their roles | Chapter 2 |
| Switch on Environment or OH&S, set the signature policy | Chapter 4 |
| Record which standards and editions you are certified to | Chapter 5 |
| Put your procedures under document control | Chapter 8 |
| Plan and run an internal audit | Chapter 18 |
| Test the whole app step by step | Chapter 31, Appendix C |

{{PART|II|Setup|Installing the app, the Settings page, and the standards and editions you run.}}

# 4 Installing and settings

This chapter installs ISO Compliance and walks through every block of its Settings page. Several settings are integrity
controls required for electronic records (signatures, field history, lockout): making one of them less strict needs an
administrator's signature before it takes effect.

## 4.1 Procedure: install the app

**Purpose.** Add ISO Compliance to an Odoo 20 database.

**Navigation.** `Apps`

**Before you begin.** Unzip the package `tk_iso_compliance_master`. Its folder `iso_addons` holds the 18 modules: the app
`tk_iso_compliance` and its connections `tk_iso_compliance_…`. Copy **every folder inside `iso_addons`** into a folder
that is already in the server's addons path, so that the modules sit directly next to your other modules, and restart
Odoo. Odoo does not look inside sub-folders: modules left in `tk_iso_compliance_master/iso_addons` stay hidden unless you
add the full path of `iso_addons` to the addons path instead (do one or the other, not both). You do not install the
`tk_iso_compliance_master` module itself; it only carries the package. On Odoo.sh, put the 18 folders at the root of your
repository and push. You need Odoo's **Administration: Settings** right. Switch on developer mode if the app is not listed
yet.

**Steps**

1. Open `Apps`.
2. If the app was copied after the last update, click **Update Apps List**, then **Update**.
3. Remove the **Apps** filter from the search box and type *ISO Compliance*.
4. On the card **ISO Compliance | ISO 9001 | ISO 14001 | ISO 45001 | Integrated Management System**, click **Activate**.

**Result.** The **ISO Compliance** app appears in the main menu. Odoo also installs Discuss (`mail`), Project, the customer
portal, Resources and Units of Measure if they are not installed yet. You are an ISO **Administrator** (Chapter 2). The
table lists what the installation sets up.

| Installing | Effect |
|---|---|
| The eight ISO roles | The Odoo administrator and OdooBot get **Administrator**; give the others a role (Chapter 2) |
| The standards library | ISO 9001 (2015 and 2026 editions), ISO 14001 (2015 and 2026) and ISO 45001:2018, with clauses, audit checklists and crosswalks between editions (Chapter 5). None of them is yet a standard your company runs. |
| Environment, health and safety | Compliance obligations, emergency plans, environmental aspects, hazards, incidents and worker consultation. Their menus stay hidden until you switch ISO 14001 or ISO 45001 on (section 4.3). |
| For each company | A 5 × 5 risk matrix, the project **ISO Management System** for action tasks, the approval route **Standard approval** (one step, **ISO Manager**), the document types Manual (QM), Procedure (QP), Work Instruction (WI), Form (F), Policy (POL) and External Document (EXT), and eight starting KPIs that a Manager approves before they are measured |
| Seven signature meanings | Authored, Reviewed, Approved, Verified, Closed, Accepted risk, Reopened; all required by default (section 4.4) |
| Integrity defaults | **Field History** *Standard*, lockout after 3 failed signatures within 15 minutes, **Who May Reopen** *Administrator* |
| Scheduled actions | Sealing the audit trail every minute, anchoring and checking it every night, reminders and deadlines (Chapter 28) |
| Mail templates, activity types and portal cards | Complaint acknowledgements, supplier requests, approval and reading activities, the customer and supplier portal cards (Chapter 21) |

Connections install by themselves: when ISO Compliance and the Odoo app of a connection are both installed, Odoo installs
the connection, in whatever order the two arrive. You can also install one from Settings (section 4.8).

| Connection | Installs by itself when you have |
|---|---|
| Products | Products (any app that uses products) |
| Sales and Purchase | Sales and Purchase, both |
| Inventory | Inventory |
| Manufacturing | Manufacturing (and Inventory) |
| Employees and Skills | Employees with Skills |
| Maintenance | Maintenance |
| Surveys | Surveys |
| Website | Website |
| Dashboards | Dashboards |
| Quality, Helpdesk, Documents, Knowledge, Sign, ESG, Planning, Gantt | The Enterprise app of the same name (Gantt: any Enterprise app with Gantt views; Quality also needs Inventory) |

![FIG-04-01] caption: ISO Compliance in the Apps list | shoot: Screenshot the Apps search result | nav: Apps ▸ search "ISO Compliance" | capture: The ISO Compliance card with its Activate (or Installed) button | data: A fresh Community database, or claude_iso20_manual with the card showing Installed

> [!NOTE] Nothing is created on the other menus until you work with the app. The dashboard of a Manager shows a setup
> checklist (choose your standards, write their scope, invite the process owners, map the processes, import documents,
> plan the first audit programme). Chapter 3 takes you through a first record.

## 4.2 The Settings page

Open `ISO Compliance ▸ Configuration ▸ Settings`, or `Settings` and click **ISO Compliance** in the left column. The page
has eight blocks:

| Block | What it holds | Section |
|---|---|---|
| **Management Systems** | Quality (always on), Environment (ISO 14001), OH&S (ISO 45001) | 4.3 |
| **Look** | The colours of the ISO screens and pages, and soft motion | 4.11 |
| **Electronic Signatures** | Which steps need a signature, authenticator code, lockout, who may reopen | 4.4 |
| **Audit Trail** | Field history, anchor email, KPI models, the integrity check | 4.5 |
| **Nonconformities and Complaints** | Repeat window, complaint deadlines | 4.6 |
| **Suppliers** | Evaluation weights, minimum score, supplier answer time | 4.7 |
| **Connections with Odoo Apps** | Community connections, and the **Not on the Server** warning | 4.8 |
| **Odoo Enterprise** | Enterprise connections | 4.8 |

Only users who have both the ISO **Administrator** role and Odoo's **Administration: Settings** right can change these
settings. The blocks are hidden from everyone else.

Settings marked with the company icon apply to the company selected in the company switcher. With several companies, select
the company first, then open Settings.

> [!IMPORTANT] Odoo only lets a Settings administrator save Settings. An ISO **Administrator** who is not also an
> Odoo **Administration: Settings** user sees the **Settings** menu but cannot save the page.

## 4.3 Management Systems

| Setting | What it does | Default |
|---|---|---|
| **Quality Management (ISO 9001)** | Always on: context, risks, documents, nonconformities, corrective actions, audits and management review. Shows *Included*. | On |
| **Environmental Management (ISO 14001)** | Shows the Safety and Environment menus for environmental aspects and impacts, compliance obligations and emergency plans (Chapter 2, section 2.6). | Off |
| **Significant From** | Shown when ISO 14001 is on. An environmental aspect is significant when its severity × frequency (1–25) reaches this score, when a compliance obligation applies, or when interested parties are concerned (Chapter 16). | 12 |
| **Occupational Health and Safety (ISO 45001)** | Shows the Safety and Environment menus for hazards with the hierarchy of controls, incidents and near misses, worker consultation, compliance obligations and emergency plans. | Off |

The two switches apply to the whole database; **Significant From** applies to the selected company.

### Procedure: switch on ISO 14001 or ISO 45001

**Purpose.** Show the environment or OH&S menus to your users.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings`

**Before you begin.** You need the ISO **Administrator** role and **Administration: Settings**.

**Steps**

1. In the **Management Systems** block, tick **Environmental Management (ISO 14001)**, **Occupational Health and Safety
   (ISO 45001)**, or both.
2. If you ticked ISO 14001, check the score in **Significant From**, for example *12*.
3. Click **Save**.

**Result.** The page reloads and the menu `ISO Compliance ▸ Safety and Environment` appears for every internal user, with the items of Chapter
2, section 2.6. To audit against the standard and see it in Readiness, add it to `Configuration ▸ Standards We Run`
(Chapter 5).

> [!NOTE] Switching a standard off again only hides its menus. Its records stay in the database and keep their trail.

**Significant From** must be between 1 and 25. Otherwise Odoo refuses to save:

> The significance threshold is a score between 1 and 25.

![FIG-04-02] caption: The Management Systems and Electronic Signatures blocks | shoot: Screenshot the top of the ISO Compliance settings | nav: ISO Compliance ▸ Configuration ▸ Settings | capture: Quality Management (Included), Environmental Management ticked with Significant From, Occupational Health and Safety ticked, and the Electronic Signatures block below | data: claude_iso20_manual, both standards switched on by the demo data

## 4.4 Electronic Signatures

| Setting | What it does | Default |
|---|---|---|
| **Signature Required For** | The signature meanings for which a step asks for login and password before it happens. Remove a meaning and the steps with that meaning ask only for a reason (**Confirm**), without login, password or signature; this also applies to **Reopen** and to the **Approve** buttons of document versions and disposal requests. Removing a meaning is itself a signed change (section 4.9): it applies once an administrator signs it. | All seven meanings |
| **Authenticator Code for Signers** | Signers also enter the code from their authenticator app. Always on when **Field History** is *Regulated*. Signers must set up two-factor authentication first (Chapter 22). | Off |
| **Lockout** | *N failed signatures within M minutes*: after this many failed signatures in a row within the window, signing is blocked for the user, and every Administrator gets an activity. | 3 within 15 |
| **Who May Reopen** | The group whose members may reopen a locked record, always with a reason and a signature. | Administrator |

The meanings, and the steps that use them, are:

| Meaning | Steps that use it |
|---|---|
| **Reviewed** | Sending a document version on from review to approval |
| **Approved** | Approving a document version, a policy, a disposition, a supplier, a change request (to implementation), an emergency plan, a transition, a supplier's corrective action plan, a document version to obsolete, closing an audit or a management review, and applying a signed settings change |
| **Verified** | Marking a corrective action effective, deciding an out-of-tolerance assessment, completing a compliance evaluation, closing a supplier corrective action request |
| **Closed** | Closing a nonconformity, a complaint, a change request or an incident |
| **Accepted risk** | Moving a risk whose treatment is *accept* to monitoring |
| **Reopened** | Reopening a locked record. Reopening is always signed, whether or not this meaning is in the list. |
| **Authored** | Not used by any step in this version |

Approvals of document versions and disposal requests are always signed: they open the signature window whatever this
setting says. The chapters of each record describe its signed steps; Chapter 22 describes the signature itself.

## 4.5 Audit Trail

| Setting | What it does | Default |
|---|---|---|
| **Field History** | Which field changes are written to the trail. *Minimal: status changes and signatures*; *Standard: key fields of each record*; *Regulated: every stored field*. Status changes and signatures are always written. *Regulated* also asks every signer for an authenticator code. | *Standard* |
| **Anchor Email** | Once a day the latest seal hash is emailed here, outside the database. Empty: the page warns *No address yet: anchors stay in the database only.* | Empty |
| **KPI Models** | The kinds of records KPIs may count (Chapter 19). Adding a model, like turning any control off, asks for an administrator's signature. | Every ISO record type except the integrity records |
| **Integrity Check** | The result of the last check of the trail: **Passed** or **FAILED** with its date and message, and the buttons **Verify Now** and **Seal Now**. Checked every night: every entry, every seal and every anchor. | — |

Use an anchor address outside your Odoo database and mail server administration, for example the quality manager's mailbox
or an archive mailbox. The anchors are what prove later that nobody rewrote the trail (Chapter 22).

**Verify Now** seals any entries still waiting, checks the whole trail of the selected company, and shows *Audit trail
verified: N entries in N seals.* or *Audit trail check FAILED. See the last check result.* **Seal Now** seals the waiting
entries of all companies at once and shows *N trail entries sealed.* Both are described in Chapter 22.

![FIG-04-03] caption: The Audit Trail block with the last integrity check | shoot: Screenshot the Audit Trail block of the settings | nav: ISO Compliance ▸ Configuration ▸ Settings ▸ Audit Trail | capture: Field History radio buttons, Anchor Email with its warning, KPI Models tags, Integrity Check with Passed, the date and the Verify Now and Seal Now buttons | data: claude_iso20_manual after clicking Verify Now once

## 4.6 Nonconformities and Complaints

| Setting | What it does | Default |
|---|---|---|
| **Repeat Window** | A nonconformity is flagged as a repeat when a similar one (same item, process and type, partner, or cause in the process) was raised within this many days. A repeat needs a root cause analysis and its severity is raised one level (Chapter 11). | 180 days |
| **Acknowledge Complaints Within (Hours)** | A complaint acknowledged later than this is marked **Acknowledged Late**, and the late acknowledgement is written to the audit trail (Chapter 13). | 24 |
| **Answer Complaints Within (Days)** | Sets the answer due date of each complaint. | 10 |

## 4.7 Suppliers

| Setting | What it does | Default |
|---|---|---|
| **Quality Weight (%)**, **Delivery Weight (%)**, **Responsiveness Weight (%)** | How much each criterion counts in a new supplier evaluation. They must add up to 100 %. | 50, 30, 20 |
| **Minimum Supplier Score** | Below this score an evaluation suggests probation (Chapter 14). | 60 |
| **Supplier Answer Time (Days)** | Suppliers answer a corrective action request within this many days. | 14 |

Settings does not check that the three weights add up to 100. A new evaluation takes the weights as they are, and completing
it is refused while they do not add up:

> The weights must add up to 100 %.

The new values apply to evaluations, complaints and requests created afterwards. Changes in the blocks of sections 4.3, 4.6
and 4.7 take effect when you save, without a signature, and are not written to the ISO audit trail.

![FIG-04-04] caption: The Nonconformities and Complaints and the Suppliers blocks | shoot: Screenshot the two blocks | nav: ISO Compliance ▸ Configuration ▸ Settings ▸ Nonconformities and Complaints | capture: Repeat Window 180 days, the complaint deadlines 24 and 10, the three weights 50/30/20, Minimum Supplier Score 60 and Supplier Answer Time 14 | data: claude_iso20_manual with the default values

## 4.8 Connections with Odoo apps

The block **Connections with Odoo Apps** has one checkbox per Community connection, and **Odoo Enterprise** one per
Enterprise connection. A ticked box means the connection is installed.

| Checkbox | What the connection adds |
|---|---|
| **Products Connection** | Products on nonconformities, dispositions and complaints; product categories as supplier scope |
| **Sales and Purchase Connection** | Complaints and nonconformities on orders; purchase orders checked against the approved supplier list |
| **Inventory Connection** | Lots on nonconformities, quarantine, and dispositions carried out as scrap, returns and rework |
| **Manufacturing Connection** | Raise a nonconformity from a manufacturing order |
| **Employees and Skills Connection** | Roles linked to job positions, qualifications from employee skills |
| **Maintenance Connection** | Calibrations scheduled as preventive maintenance requests |
| **Surveys Connection** | A satisfaction survey after a complaint and a quality culture survey, as KPIs |
| **Website Connection** | Public complaint form and speak-up page on your website |
| **Dashboards Connection** | A ready-made quality dashboard in Odoo Dashboards |
| **Quality Connection** | Nonconformities from failed quality checks; checks wait for calibrated equipment |
| **Helpdesk Connection** | Escalate a ticket to a customer complaint and see the complaint's status on the ticket |
| **Documents Connection** | Effective controlled documents filed in Documents, read-only |
| **Knowledge Connection** | Effective procedures published as read-only Knowledge articles |
| **Sign Connection** | Approve controlled documents with Odoo Sign |
| **ESG Connection** | Carbon emissions by scope as environmental KPIs |
| **Planning Connection** | Audit teams and calibrations planned as Planning shifts |
| **Gantt Schedules Connection** | Audit and calibration schedules as Gantt charts |

Chapters 23 and 24 describe what each connection changes on the screens.

**Not on the Server** appears at the top of the Connections block when a connection's module is not in the server's addons
path. It lists the missing connections in orange. Copy those modules to the addons path of your server, then update the apps
list (section 4.1). The Enterprise connections are only listed on an Enterprise database.

On Community, ticking an Enterprise checkbox opens Odoo's upgrade window and the box unticks itself.

### Procedure: install a connection from Settings

**Purpose.** Install a connection, together with its Odoo app if needed.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings`

**Before you begin.** The connection's module must be on the server (no **Not on the Server** line naming it). Enterprise
connections need an Enterprise database.

**Steps**

1. In **Connections with Odoo Apps** or **Odoo Enterprise**, tick the connection, for example **Inventory Connection**.
2. Click **Save**.

**Result.** Odoo installs the connection and every app it needs (for **Inventory Connection**: Inventory and the Products
connection), then reloads. The box stays ticked.

> [!WARNING] Unticking a connection and saving uninstalls it. Odoo asks for confirmation first, but the data the connection
> added (for example the lots on nonconformities) is deleted with it.

![FIG-04-05] caption: The connection checkboxes | shoot: Screenshot the two connection blocks | nav: ISO Compliance ▸ Configuration ▸ Settings ▸ Connections with Odoo Apps | capture: The nine Community checkboxes ticked and the Odoo Enterprise block with its Enterprise badges | data: claude_iso20_manual with every Community connection installed

## 4.9 Changes that weaken a control

The eight integrity settings of sections 4.4 and 4.5 are controls. Making a control stricter takes effect when you save.
Making one less strict creates a **Signed Settings Change** that waits until an ISO Administrator signs it.

| Setting | Stricter: applied on Save | Less strict: needs a signature |
|---|---|---|
| **Signature Required For** | Adding a meaning | Removing a meaning |
| **Authenticator Code for Signers** | Ticking it | Unticking it |
| **Failed Signatures Before Lockout** (first number of **Lockout**) | A lower number | A higher number, or 0 |
| **Lockout Window (Minutes)** (second number) | More minutes | Fewer minutes |
| **Who May Reopen** | Setting a group when none was set | Any change of a group already set, including clearing it |
| **Field History** | *Minimal* → *Standard* → *Regulated* | Any step down |
| **Anchor Email** | Entering or changing an address | Clearing the address |
| **KPI Models** | Removing a model | Adding a model |

Every change of these eight settings, stricter or not, is written to the audit trail as a **Settings changed** entry with
the old and new values.

When one save holds both kinds of change, the stricter ones are applied at once and the less strict ones wait for the
signature.

### Procedure: make a control less strict

**Purpose.** Change an integrity setting in the less strict direction, with the signature that the change requires.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings`

**Before you begin.** You need the ISO **Administrator** role and **Administration: Settings**. If authenticator codes are
required, set up two-factor authentication on your own account first (Chapter 22).

**Steps**

1. Change the setting, for example set **Field History** to *Minimal: status changes and signatures*.
2. Click **Save**.
3. The **Sign** window opens. Check **Record** (*Settings change N*), **Meaning** (*Approved*) and **New Status**
   (*Applied*).
4. Read **You Sign These Values**: the company and the new values.
5. In **Reason**, type why the control is relaxed.
6. In **Login**, type your login.
7. In **Password**, type your password.
8. If **Authenticator Code** is shown, type the code from your authenticator app.
9. Click **Sign**.

**Result.** The new value applies to the company. Under `Configuration ▸ Signed Settings Changes` the change
shows **Applied** with your signature. The audit trail holds the signature, the status change and a **Settings changed**
entry with the old and new values.

If you click **Cancel** in the **Sign** window instead, nothing is relaxed: the change stays **Waiting for Signature** until
an Administrator signs or cancels it (next procedure).

> [!NOTE] If **Approved** has been removed from **Signature Required For**, the change applies at once when an ISO
> Administrator saves, without the signature window.

![FIG-04-06] caption: Signing a settings change that relaxes a control | shoot: Screenshot the Sign window after saving Field History = Minimal | nav: ISO Compliance ▸ Configuration ▸ Settings ▸ Field History ▸ Save | capture: Record "Settings change", Meaning Approved, New Status Applied, You Sign These Values with the changed settings in words, Reason, Login, Password | data: claude_iso20_manual logged in as admin; cancel afterwards to keep Standard

### Procedure: sign or cancel a waiting settings change

**Purpose.** Apply or drop a less strict change that was saved but not signed.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Signed Settings Changes`

**Before you begin.** You need the ISO **Administrator** role. A change in **Waiting for Signature** exists.

**Steps**

1. Open `Configuration ▸ Signed Settings Changes`. The list shows **Requested**, **Requested By**,
   **Controls Weakened** and **Status**.
2. Click the change in **Waiting for Signature**.
3. Check **Company**, **Requested By**, **Controls Weakened** and **New Settings** (each setting with its new value).
4. To apply it, click **Sign and Apply** and sign as in the procedure above.
5. To drop it, click **Cancel**.

**Result.** **Applied**: the values are written to the company. **Cancelled**: nothing changes. Either way the change is
locked and stays in the list as evidence; it cannot be edited or deleted.

> [!IMPORTANT] A waiting change holds the values chosen when it was saved. Signing an old waiting change applies those
> values, even if the setting was changed again since. Cancel changes you no longer want.

These messages can appear:

| Message | When |
|---|---|
| "Only ISO administrators sign changes to the integrity settings." | Someone without the ISO **Administrator** role tries to apply the change. |
| "Turning a control off needs an administrator's signature (Settings asks for it): *controls*." | A program or import tries to relax a control on the company directly, not through Settings. |

![FIG-04-07] caption: A signed settings change | shoot: Screenshot the form of an applied settings change | nav: ISO Compliance ▸ Configuration ▸ Signed Settings Changes ▸ Settings change 2 | capture: Status bar Applied, Company, Requested By, Controls Weakened, New Settings, Signature valid | data: Sign one change in claude_iso20_manual first (for example Lockout 3 → 5)

## 4.10 Languages

The app and its connections ship in English, Arabic, German, Spanish and French. Install a language and its translations
load with it.

### Procedure: add a language

**Purpose.** Use ISO Compliance in another language.

**Navigation.** `Settings ▸ General Settings`

**Before you begin.** You need **Administration: Settings**.

**Steps**

1. In the **Languages** block, click **Add Languages**.
2. Choose the language, for example *French / Français*.
3. Click **Add**.
4. Each user chooses the language in their own preferences (avatar ▸ **My Preferences** ▸ **Language**).

**Result.** Menus, fields, buttons, messages and the clause titles of the standards appear in that language. The starting
KPIs and the document types that the app created at installation are translated too, unless someone renamed them already.
Records your users type (titles, descriptions) are not translated.

## 4.11 Look

The **Look** block sits under **Management Systems**. **Palette** sets the colours of the app's own screens: the
nonconformity board, the risk register, the audit runner, Readiness, and the headers of the nonconformity and document
forms. It also sets the colours of the pages people outside the company see: the customer and supplier portal, the Speak
Up page and the auditor's evidence page. These colours apply to the company selected in the company switcher. The ISO
Dashboard has its own setting, **Dashboard Colours**, which applies to every company.

| Setting | What it does | Default |
|---|---|---|
| **Palette** | One of six ready palettes: *Azure*, *Iris*, *Evergreen*, *Orchid*, *Graphite* and *Ember*, or *Custom*. Each palette has a light and a dark variant; the back office uses the dark one when Odoo is in dark mode. | Azure |
| **Main** | Shown for *Custom* only. The colour of buttons, links and highlights. | Azure blue |
| **Second** | Shown for *Custom* only. Progress bars and second highlights. | Azure cyan |
| **Readability** | Shown for *Custom* only. Says whether white or dark text is used on the main colour, and how well it reads. | — |
| **Soft Motion** | Screens fade in softly. It is always off for people who asked their device for less motion. | On |
| **Dashboard Colours** | The colours of the ISO Dashboard (`ISO Compliance ▸ Dashboard`), for every company and every user. Choose *Pine & Ember*, *Pine & Ember (dark)*, *Iris*, *Azure*, *Evergreen*, *Orchid*, *Graphite*, *Ember*, *Iris (dark)*, *Azure (dark)*, *Evergreen (dark)*, *Orchid (dark)*, *Graphite (dark)* or *Ember (dark)*. A *(dark)* palette gives the dashboard a dark background; the others keep it light. The dashboard does not follow Odoo's dark mode: choose a *(dark)* palette for that. | Pine & Ember |

Status colours never follow the palette: ready and on target are green, partial and due are amber, gaps, late and overdue
are red, and information is blue. Odoo's own top bar, menus and other apps keep Odoo's colours.

*Pine & Ember* is deep pine green with orange highlights; the other names match the six palettes above. On the dashboard,
too, the status colours stay green, amber and red; on a dark palette they are lighter shades of the same colours.

### Procedure: change the colours of the ISO screens

**Purpose.** Match the ISO screens and pages to your company's colours.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings` ▸ **Look**

**Before you begin.** You need the ISO **Administrator** role and **Administration: Settings**. With several companies,
select the company first.

**Steps**

1. In **Palette**, choose a palette, for example *Evergreen*.
2. For your own colours, choose *Custom*, then pick the **Main** and **Second** colours. Read the **Readability** line: if
   it says the button text is only fine for bold text, small text and links use a deeper shade of your colour.
3. Untick **Soft Motion** if you do not want screens to fade in.
4. In **Dashboard Colours**, choose the colours of the dashboard, for example *Azure*, or *Azure (dark)* for a dark
   dashboard.
5. Click **Save**, then reload the browser page.

**Result.** The ISO screens and the portal, Speak Up and evidence pages use the new colours. Choosing one of the six
palettes again sets its colours back. The dashboard shows its new colours the next time you open it.

A colour must be a colour code such as *#2563eb*. Otherwise Odoo refuses to save:

> A colour is a colour code like #2563eb.

![FIG-04-08] caption: The Look block of the ISO Compliance settings | shoot: Screenshot the Look block | nav: ISO Compliance ▸ Configuration ▸ Settings | capture: The Look block with Palette set to Azure, Soft Motion ticked and Dashboard Colours set to Pine & Ember, between Management Systems and Electronic Signatures | data: claude_iso20_manual, default colours

# 5 Standards, editions and transitions

## 5.1 How the app models a standard

ISO Compliance knows the standards you certify to as data. Everything else in the app (readiness, audit checklists, the
evidence pack, transitions) is built on four kinds of record:

| Record | What it is | Example |
|---|---|---|
| **Standard** | A standard, shared by every company in the database | ISO 9001 Quality management systems |
| **Edition** | One published (or announced) edition of a standard. Clauses belong to an edition. | ISO 9001:2015, ISO 9001:2026 |
| **Clause** | One clause of one edition: number, short title, the app's own guidance | 9001:2026 · 4.1 Understanding the organization and its context |
| **Crosswalk** | How each clause changed from one edition to the next | 6.1.2 (2015) is *Split* into 6.1.2 and 6.1.3 (2026) |

On top of the library sits your company's own record, the **Standard We Run**: which edition you are certified to, your
certificate, which clauses apply to you and how ready each one is. When a new edition comes out, a **transition
assessment** takes you from the old edition to the new one clause by clause.

```
Standard ── Editions ── Clauses ──┐
                 └── Crosswalk ───┤
                                  ▼
Standard We Run (your company) ── Clause lines (applicable? owner? self-assessment)
        │                                   │
        │                                   └── Readiness = clause line + linked evidence
        └── Start Transition ── Transition assessment ── one line per new or changed clause
```

The library lives under `ISO Compliance ▸ Configuration ▸ Standards`; your company's standards under
`ISO Compliance ▸ Configuration ▸ Standards We Run`; readiness and transitions under `ISO Compliance ▸ Audits and Reviews`.

| Role | Library (standards, editions, clauses, crosswalk) | Standards We Run | Clause lines | Readiness | Transitions |
|---|---|---|---|---|---|
| **Reader**, **Top Management** | Read (no Configuration menu) | Read | Read | Read | Read |
| **User** and above | Read | Read | Change the lines they own | Read | Read; work the lines they own |
| **Manager** | Read | Create and change | Create and change | Read | Create and change; start transitions |
| **Administrator** | Create, change, delete | Also delete | Also delete | Read | Also delete |

> [!NOTE] The **Configuration** menu shows only for the **Manager** role and above. A **User** who owns a clause reaches
> it from `Audits and Reviews ▸ Readiness` (section 5.8).

## 5.2 The standards shipped with the app

The main app loads three standards, their editions, their clauses and the crosswalks when it is installed. You do not
import anything.

| Standard | Edition | Status | Published | Transition ends | Clauses (with headings) |
|---|---|---|---|---|---|
| ISO 9001 Quality management systems | 2015 (incl. Amd 1:2024, climate change) | Superseded | 15/09/2015 | — | 91 |
| | 2026 | Current | 16/09/2026 | 16/09/2029 | 92 |
| ISO 14001 Environmental management systems | 2015 (incl. Amd 1:2024, climate change) | Superseded | 15/09/2015 | — | 45 |
| | 2026 | Current | 15/04/2026 | 15/04/2029 | 47 |
| ISO 45001 Occupational health and safety management systems | 2018 (incl. Amd 1:2024, climate change) | Current | 12/03/2018 | — | 56 |
| | 2027 | Draft (not yet published) | — | — | none yet |

Each edition also comes with an audit checklist built from its clauses (Chapter 18). A crosswalk exists from 9001:2015 to
9001:2026 and from 14001:2015 to 14001:2026.

What the app ships, and what it does not:

- **Clause numbers and short titles.** Untitled sub-clauses carry a short label of the app's own.
- **Guidance**, written in the app's own words: what an auditor looks for. It is never the text of the standard.
- **Documented Information**: whether the clause asks you to *maintain* a document (procedure, policy, plan) or *retain* a
  record.
- **Never the requirement text.** ISO text is copyrighted. If you own a copy of the standard, paste its text into the
  clause's **Licensed Text** tab (procedure 5.4.2); it stays in your database.

## 5.3 Edition statuses and what the 2026 editions mean

| Status | Meaning | What the app does with it |
|---|---|---|
| **Draft (not yet published)** | The standard is being revised; the new edition is announced but not out. Its name shows *(draft)*, for example *ISO 45001:2027 (draft)*. | The edition has no clauses. You can choose it in the **Start Transition** wizard, but the wizard refuses to start until clauses are loaded. |
| **Current** | The edition in force for new certificates. A standard has only one current edition. | Offered by default as the target of a transition. |
| **Superseded** | Replaced by a newer edition. Certificates to it stay valid until the transition deadline. | You can still run it: most companies run a superseded edition until their transition audit. |
| **Withdrawn** | No longer valid. | Kept for history. |

**The 2026 editions.** ISO 9001:2026 and ISO 14001:2026 ship as **Current**, and the 2015 editions as **Superseded**. Their
clauses and crosswalks were built from the published scope of the revisions and have not yet been checked by a lead auditor
against the published text. Until someone ticks **Content Reviewed** on the edition:

- the edition form shows the warning *"Clause titles, guidance and crosswalk of this edition are not yet confirmed by a lead
  auditor against the published standard. Check them against your own copy before relying on them."*;
- the **Start Transition** wizard shows *"The clauses and crosswalk of this edition are not yet confirmed by a lead auditor.
  Check each changed clause against your own copy of the standard."*;
- the Certification Readiness and Transition Gap reports carry a line saying the same.

The transition deadlines (16/09/2029 and 15/04/2029) assume the usual three-year transition period. Confirm the date with
your certification body and type theirs on your standard (section 5.6).

**ISO 45001.** The 2018 edition is current; the next edition is shown as *ISO 45001:2027 (draft)* with the note *"Under
revision. Clauses and crosswalk are loaded when the new edition is published."* Its clauses come with an update of the app.

> [!IMPORTANT] The **Content Reviewed** box is not cosmetic: the app uses it to decide whether to warn you. Tick it only
> after a competent person has compared the clause titles, guidance and crosswalk of that edition with the published
> standard.

## 5.4 The standards library screens

Open `ISO Compliance ▸ Configuration ▸ Standards`. It has four menus: **Standards**, **Editions**, **Clauses** and
**Crosswalk**. Everyone with the **Manager** role can look; only the **Administrator** can change them.

### Standards

| Field | Meaning |
|---|---|
| **Code** | The number of the standard, shown as *ISO 9001*. Unique. |
| **Title** | For example *Quality management systems*. |
| **Family** | *Quality*, *Environment*, *Occupational health and safety*, *Information security*, *Food safety*, *Medical devices*, *Automotive*, *Aerospace* or *Other*. |
| **Current Edition** | The edition with status **Current**. Read-only. |
| Tab **Editions** | Every edition with its status, **Published On**, **Transition Ends On**, **Clause Count** and **Content Reviewed**. |

![FIG-05-01] caption: The ISO 9001 standard with its two editions | shoot: Screenshot the ISO 9001 standard form | nav: ISO Compliance ▸ Configuration ▸ Standards ▸ ISO 9001 Quality management systems | capture: Code, title, family, current edition and the Editions tab with both editions and their status badges | data: The shipped ISO 9001 standard

### Editions

| Field | Meaning |
|---|---|
| Status bar | **Draft (not yet published)**, **Current**, **Superseded**, **Withdrawn**. An Administrator changes the status by clicking it. |
| Smart button **Clauses** | The number of clauses; opens them. |
| **Standard** | The standard the edition belongs to. |
| **Year** | The edition year. One edition per year and standard. |
| **Amendments** | For example *incl. Amd 1:2024 (climate change)*. |
| **Supersedes** | The edition this one replaces. Must be of the same standard. |
| **Published On** | Publication date. |
| **Transition Ends On** | The default end of the transition period; the **Start Transition** wizard proposes it. |
| **Content Reviewed** | Ticked when a lead auditor has checked titles, guidance and crosswalk against the published text. |
| Notes | Free text, for example the transition rules. |

![FIG-05-02] caption: ISO 9001:2026 with the content warning | shoot: Screenshot the ISO 9001:2026 edition form | nav: ISO Compliance ▸ Configuration ▸ Editions ▸ ISO 9001:2026 | capture: The status bar on Current, the Clauses smart button, the yellow content warning and the dates | data: The shipped ISO 9001:2026 edition

### Clauses

The list opens grouped by edition. Headings (clauses that have sub-clauses) are shown in bold. Filters: **Requirements**
(no headings) and **Documented Information Required**.

| Field | Meaning |
|---|---|
| **Clause** and **Title** | The clause number and short title, in the form title. |
| **Edition** | The edition the clause belongs to. |
| **Parent Clause** | The heading above it, in the same edition. |
| **Documented Information** | *None required*, *Maintain (procedure, policy, plan)* or *Retain (records, evidence)*. |
| **Harmonized Structure** | The matching clause of the ISO Harmonized Structure, which lines the standards up. |
| **Heading** | Ticked when the clause has sub-clauses. Requirements sit on the sub-clauses; headings cannot be linked to records. |
| **Sequence** | Order within the edition. |
| Tab **Guidance** | What an auditor looks for, in the app's own words. |
| Tab **Licensed Text** | Your own copy of the requirement text. Empty when the app is installed. |
| Tab **Sub-clauses** | Shown on headings: the clauses under it. |

![FIG-05-03] caption: Clause 4.1 of ISO 9001:2026 with its guidance | shoot: Screenshot a clause form | nav: ISO Compliance ▸ Configuration ▸ Clauses ▸ 9001:2026 · 4.1 | capture: Number and title, edition, parent clause, documented information, Harmonized Structure and the Guidance tab | data: Shipped clause 4.1 of ISO 9001:2026

### 5.4.1 Procedure: confirm an edition's content

**Purpose.** Record that a lead auditor has checked an edition, so the warnings stop.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Editions`

**Before you begin.** You need the **Administrator** role. The check against the published standard is done.

**Steps**

1. Open the edition, for example *ISO 9001:2026*.
2. Correct any clause title or guidance through its **Clauses** smart button, and any crosswalk row under **Crosswalk**.
3. Tick **Content Reviewed**.
4. Type in the notes who checked it and when.
5. Save.

**Result.** The yellow warning disappears from the edition, from the **Start Transition** wizard and from the reports.

### 5.4.2 Procedure: paste the text of your licensed copy

**Purpose.** Keep the requirement next to the app's guidance, for people who own a copy of the standard.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Clauses`

**Before you begin.** You need the **Administrator** role and your organisation's purchased copy of the standard.

**Steps**

1. Search the clause by number or title and open it.
2. Open the **Licensed Text** tab.
3. Paste the requirement.
4. Save.

**Result.** The text is stored in your database only. It is never part of the app.

## 5.5 The crosswalk

The crosswalk says, for each clause of a new edition, where it came from and how it changed. The **Start Transition**
wizard reads it to build the list of clauses to work on, and the clause picker reads it to badge clauses as new or changed.

Open `ISO Compliance ▸ Configuration ▸ Crosswalk`. The list opens on the **Changed** filter, grouped by
**New Edition**. It is editable in the list for an **Administrator**.

| Column | Meaning |
|---|---|
| **From Clause** | The clause in the older edition. Empty for a new clause. |
| **To Clause** | The clause in the newer edition. Empty for a removed clause. |
| **Change** | How the clause changed (table below). |
| **What Changed** | A short note, for example *Actions on risks now have their own sub-clause.* |

| Change | Meaning | Becomes a transition line |
|---|---|---|
| **Same** | No change of substance | No |
| **Reworded** | Same requirement, new wording or structure | Yes |
| **Strengthened** | The requirement asks for more | Yes |
| **New** | A clause with no predecessor | Yes |
| **Moved** | The requirement now sits under another number | Yes |
| **Split** | One old clause becomes several | Yes, one line per new clause |
| **Merged** | Several old clauses become one | Yes |
| **Removed** | A clause with no successor | Yes |

The shipped crosswalks hold seven changed clauses for ISO 9001 (5.1.1, 6.1.1, 6.1.2, 6.1.3, 6.3, 7.3, 9.3.2) and six for
ISO 14001 (4.1, 6.1.1, 6.1.4, 6.1.5, 6.3, 8.1).

![FIG-05-04] caption: The ISO 9001 crosswalk, changed clauses only | shoot: Screenshot the crosswalk list | nav: ISO Compliance ▸ Configuration ▸ Crosswalk | capture: The ISO 9001:2026 group with From Clause, To Clause, the Change badges and What Changed | data: The shipped ISO 9001 2015 → 2026 crosswalk

## 5.6 Standards We Run

A **Standard We Run** is your company's use of a standard: the edition in force, the certificate, the scope, the climate
change determination, and one line per requirement clause saying whether it applies and how ready you are. It serves
clause 4.3 (scope and justified exclusions) of each standard, and since the 2024 amendments, the climate change
determination of clauses 4.1 and 4.2.

Open `ISO Compliance ▸ Configuration ▸ Standards We Run`. A company runs each standard once.

### What the form holds

| Field | Meaning |
|---|---|
| Smart button **Ready (%)** | The readiness percentage of the edition in force; opens the readiness of this standard (section 5.8). |
| Smart button **Transitions** | Shown once a transition exists; opens them. |
| Title | The edition in force and the company, for example *ISO 9001:2015 · YourCompany*. |
| **Company** | Shown with several companies. |
| **Standard** | ISO 9001, 14001 or 45001. Choosing it fills the edition with the standard's current edition. |
| **Edition in Force** | The edition you are certified to, or implement. |
| **Transitioning To** | The target edition of a transition. Read-only; set by the **Start Transition** wizard. Shown only during a transition. |
| **Transition Deadline** | From your certification body's letter. Shown only during a transition. |
| **Owner** | The person responsible for the standard. |
| **Certification Body** | A contact, for example *Example Certification Body*. Needed to mark the standard certified. |
| **Certificate No.** | Needed to mark the standard certified. |
| **Certificate Expiry** | Date on the certificate. |
| **Next Surveillance Audit** | Date of the next visit of the certification body. |
| **Readiness** | Four counts: ready, partial, gaps, not applicable (section 5.8). |
| Tab **Scope and Climate** | **Scope Statement** (products, services, sites and processes covered); **Climate Change Relevant** (*Yes, climate change is a relevant issue* / *No, climate change is not a relevant issue*); **Climate Determination** (how you decided and what follows from it). |
| Tab **Clauses** | One line per requirement clause (section 5.7). |

Changes to the edition, target, deadline, scope, certificate fields and climate determination are tracked in the chatter
and written to the audit trail (Chapter 22).

![FIG-05-05] caption: The demo company's ISO 9001 standard during its transition to 2026 | shoot: Screenshot the Standard We Run form | nav: ISO Compliance ▸ Configuration ▸ Standards We Run ▸ ISO 9001:2015 | capture: Header buttons, status bar on Transitioning, Ready (%) and Transitions smart buttons, the Standard and Certificate groups and the Readiness counts | data: Demo ISO 9001:2015 standard, certificate DEMO-9001-0042, transitioning to ISO 9001:2026

### Life cycle

```
Implementing ──Mark Certified──▶ Certified ──Start Transition──▶ Transitioning
     │                              │  ▲                              │
     │                              │  └──── Complete Transition ─────┘ (on the transition assessment)
     │                          Suspended ◀── Suspended (from Certified or Transitioning)
     │                              │
     └────────── Withdraw (from any status) ──────────▶ Withdrawn
```

| Button | Shown in | What it checks | What it does |
|---|---|---|---|
| **Load Clauses** | While the Clauses tab is empty | — | Creates one line per requirement clause (not headings) of the edition in force, and of the target edition if set. |
| **Mark Certified** | Implementing, Suspended | **Certification Body**, **Certificate No.**, **Climate Change Relevant** and **Climate Determination** are filled | Status **Certified**. |
| **Start Transition** | Implementing, Certified, while no transition target is set | See section 5.10 | Opens the **Start Transition** wizard. |
| **Suspended** | Certified, Transitioning | — | Status **Suspended**, for a certificate the certification body has suspended. |
| **Withdraw** | Every status but Withdrawn | Asks *"Withdraw this standard? The company no longer runs it."* | Status **Withdrawn**. |
| **Evidence Pack**, **Share with Auditor** | Always, **Manager** only | — | See Chapter 21. |

Every status change is written to the audit trail with its old and new status. None of them needs a signature.

### 5.6.1 Procedure: add a standard you run

**Purpose.** Tell the app which standard and edition your company runs, and create its clause lines.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Click **New**.
2. Choose the **Standard**, for example *ISO 14001 Environmental management systems*. The **Edition in Force** fills with the
   current edition.
3. If you are certified to the older edition, change **Edition in Force**, for example to *ISO 14001:2015*.
4. Choose the **Owner**.
5. In the **Scope and Climate** tab, type the **Scope Statement**.
6. Save.
7. Click **Load Clauses**.

**Result.** The standard is in **Implementing**. The **Clauses** tab lists every requirement clause of the edition, all
**Applicable**, with **Self-Assessment** *Not assessed* and **Readiness** *Gap*. The clause picker on every record now offers
this edition (section 5.9).

> [!IMPORTANT] Change the edition you run through a transition (section 5.10), not by editing **Edition in Force** by
> hand. A transition keeps the record of what changed, loads the new clauses and retires the old ones; a hand edit does
> none of that.

### 5.6.2 Procedure: record the climate change determination

**Purpose.** Meet the 2024 amendment of clauses 4.1 and 4.2: decide whether climate change is a relevant issue and keep the
reasoning.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run ▸ the standard ▸ Scope and Climate`

**Before you begin.** You need the **Manager** role. Your context issues are recorded (Chapter 6).

**Steps**

1. Choose **Climate Change Relevant**: *Yes, climate change is a relevant issue* or *No, climate change is not a relevant
   issue*.
2. Type the **Climate Determination**, for example *Heat days affect welding and painting; see the context issue and its
   risk.*
3. Save.

**Result.** Both values are tracked and printed on the Certification Readiness report. Context issues ticked
**Climate-Related** support the determination (Chapter 6).

### 5.6.3 Procedure: mark a standard certified

**Purpose.** Record that the certification body has issued the certificate.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run ▸ the standard`

**Before you begin.** You need the **Manager** role. The standard is in **Implementing** or **Suspended**.

**Steps**

1. Fill **Certification Body**, **Certificate No.**, **Certificate Expiry** and **Next Surveillance Audit**.
2. Check that the climate change determination is recorded (procedure 5.6.2).
3. Click **Mark Certified**.

**Result.** The status is **Certified**. If something is missing, the app names it, for example:

> Before marking ISO 14001:2015 · YourCompany certified, record: Certificate No., climate change determination (clauses 4.1 and 4.2).

### 5.6.4 Procedure: suspend or withdraw a standard

**Purpose.** Record a suspended certificate, or that the company stops running a standard.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run ▸ the standard`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Click **Suspended** (from Certified or Transitioning) or **Withdraw**.
2. For **Withdraw**, confirm the question *"Withdraw this standard? The company no longer runs it."* with **Ok**.

**Result.** The status changes. A suspended standard returns with **Mark Certified**. A withdrawn standard cannot change
status again.

> [!NOTE] A withdrawn standard still counts as the one your company runs. To add the same standard again later, archive the
> withdrawn one first (**Action ▸ Archive**); otherwise the app refuses with *"A company runs each standard once; use the
> transition for a new edition."*

### 5.6.5 Procedure: print the Certification Readiness report

**Purpose.** Give management or the certification body a one-document view of readiness.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run ▸ the standard`

**Before you begin.** Clauses are loaded.

**Steps**

1. Click the **Print** menu (the gear menu on the form).
2. Choose **Certification Readiness**.

**Result.** A PDF named *Readiness - ISO 9001:2015 · YourCompany* downloads. It holds the status; the percentage and the
four counts (**Ready**, **Partial**, **Gaps**, **Not applicable**); the company, owner, certificate number, certification
body, certificate expiry and next surveillance audit; a warning when the clause titles of the edition are not yet
confirmed by a lead auditor; **1 Scope and context**, with the climate change determination when one is recorded;
**2 Clause by clause**, one row per clause of the edition in force: number, title, owner, evidence count, readiness, and
the justification of an exclusion or the notes; and the sign-off block (Chapter 25).

![FIG-05-06] caption: The Certification Readiness report | shoot: Screenshot the first page of the PDF | nav: ISO Compliance ▸ Configuration ▸ Standards We Run ▸ ISO 9001:2015 ▸ Print ▸ Certification Readiness | capture: Header with counts and percentage, scope, climate line and the first clause rows including the excluded 8.3.1 | data: Demo ISO 9001:2015 standard

## 5.7 Clause applicability and exclusions

The **Clauses** tab of a Standard We Run holds one line per requirement clause. On each line you decide whether the clause
applies, who owns it, and how well you meet it. Lines cannot be added by hand: **Load Clauses** and the **Start Transition**
wizard create them.

| Column / field | Meaning |
|---|---|
| **Edition** | Hidden by default. After a transition starts, the tab holds the lines of both editions; show this column to tell them apart. |
| **No.**, **Title** | The clause. |
| **Applicable** | Ticked by default. Untick it for a justified exclusion. |
| **Justification** | Why the clause does not apply. Required when **Applicable** is not ticked. |
| **Owner** | The person who assesses the clause. Owners with the **User** role may change their own lines. |
| **Self-Assessment** | *Not assessed*, *Gap*, *Partly met* or *Met*: the owner's judgement. |
| **Evidence** | The number of records linked to the clause (section 5.9). |
| **Readiness** | *Ready*, *Partial*, *Gap* or *Not applicable* (section 5.8). |
| Link button | Opens the evidence: every record linked to the clause, with **Clause**, **Type**, **Record** and an open button. |

Opening a line shows the same values on a form, with an **Evidence** smart button, the **Standard We Run**, the clause's
**Documented Information**, a **Guidance** tab (read-only) and a **Notes** tab for how you meet the clause and where the
evidence is. Changes to **Applicable**, **Justification**, **Owner** and **Self-Assessment** are tracked and audited.

![FIG-05-07] caption: The Clauses tab with an owned, met clause and a justified exclusion | shoot: Screenshot the Clauses tab | nav: ISO Compliance ▸ Configuration ▸ Standards We Run ▸ ISO 9001:2015 ▸ Clauses | capture: Lines 4.1 to 6.1.2 with owner and Met, and line 8.3.1 muted with its justification | data: Demo lines 4.1, 4.2, 4.4.1, 6.1.1, 6.1.2 (Met) and 8.3.1 (excluded: "We build to customer drawings; we do not design products.")

### 5.7.1 Procedure: exclude a clause that does not apply

**Purpose.** Record a justified exclusion, as clause 4.3 asks (for example design and development, 8.3, for a build-to-print
workshop).

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run ▸ the standard ▸ Clauses`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Find the clause line, for example *8.3.1*.
2. Untick **Applicable**.
3. Type the **Justification**, for example *We build to customer drawings; we do not design products.*
4. Save.

**Result.** The line is muted and its **Readiness** is *Not applicable*. It no longer counts in the readiness percentage.
The justification prints on the Certification Readiness report.

### 5.7.2 Procedure: assign clause owners

**Purpose.** Give each clause a person who assesses it.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run ▸ the standard ▸ Clauses`

**Before you begin.** You need the **Manager** role. The owners are internal users with at least the **User** role if they
are to assess the clause themselves.

**Steps**

1. Click the **Owner** cell of a line.
2. Choose the person.
3. Repeat for the other lines, then save.

**Result.** Each owner finds their clauses under `Audits and Reviews ▸ Readiness` with the **My Clauses** filter.

### 5.7.3 Procedure: assess a clause you own

**Purpose.** Record your judgement of how well the company meets a clause.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Readiness`

**Before you begin.** You are the clause's **Owner** and have at least the **User** role. Records that show the clause is
met are linked to it (section 5.9).

**Steps**

1. Click **Filters ▸ My Clauses**.
2. Click the open button at the end of the clause's row.
3. Choose the **Self-Assessment**, for example *Met*.
4. In the **Notes** tab, type how you meet the clause and where the evidence is.
5. Save.

**Result.** The clause's **Readiness** follows the rule in section 5.8: *Ready* only if evidence is linked as well.

## 5.8 Readiness

Readiness tells you, clause by clause, whether you could show an auditor that you meet it. It combines two things: the
owner's **Self-Assessment** and the **Evidence** linked to the clause.

| Readiness | When |
|---|---|
| **Not applicable** | The clause line is not **Applicable** |
| **Gap** | No record is linked to the clause, whatever the self-assessment says |
| **Partial** | Evidence is linked, but the self-assessment is not *Met* |
| **Ready** | Evidence is linked and the self-assessment is *Met* |

**Ready (%)** on the standard is *Ready* lines divided by all applicable lines (Ready + Partial + Gap) of the edition in
force. A record counts as evidence when it belongs to the same company and is not archived.

Open `ISO Compliance ▸ Audits and Reviews ▸ Readiness`. The page opens on the **Clauses** view, with the **Edition in Force**
filter on. For each standard you run it shows:

| Part | What it shows |
|---|---|
| **Ring** | The share of clauses *covered*, that is Ready or Partial. Green is Ready, amber Partial, red Gap. |
| **Counts** | Ready, partial, gaps, and not applicable when there are any |
| **Gaps first** | A button that puts the gaps, then the partial clauses, at the top of each chapter. Click it again for the clause order. |
| **Chapter rows** | One row per chapter of the standard (§ 4 *Context of the organization* to § 10 *Improvement*), with a bar of ready, partial and gap clauses and *ready / total*. Click a chapter row to fold or unfold its clauses. |
| **Clause rows** | Number, title, the readiness chip, the clause owner and the number of evidence records. Click a clause row to open its clause line. |

The search filters work on this view too:

| Filter / group | Shows |
|---|---|
| **Edition in Force** | The lines of the edition you run (default) |
| **Transition Target** | The lines of the edition you are moving to: your readiness for the new edition |
| **Gaps**, **Partial** | Lines with that readiness |
| **My Clauses** | Lines you own |
| Group by **Standard**, **Readiness**, **Owner** | In the list, pivot and graph views |

The view switcher still offers the **List** (columns **Standard We Run**, **Clause**, **Owner**, **Self-Assessment**,
**Evidence**, **Readiness** and an open button), the **Pivot** view, which counts lines per standard and readiness, and the
**Graph** view, which stacks them per standard. Readiness is read-only: change a line from its form.

![FIG-05-08] caption: Readiness of the demo ISO 9001 standard, by clause | shoot: Screenshot the Readiness Clauses view | nav: ISO Compliance ▸ Audits and Reviews ▸ Readiness | capture: The ring of ISO 9001:2015 with its counts and the Gaps first button, then chapters 4, 5 and 6 with their bars and clause rows | data: Demo ISO 9001:2015 standard with its clause links

### 5.8.1 Procedure: find what is still missing before an audit

**Purpose.** See the clauses with no evidence or no confirmed assessment.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Readiness`

**Before you begin.** You need at least the **Reader** role. Clauses are loaded.

**Steps**

1. Click **Gaps first**. Each chapter now starts with its gaps, then its partial clauses.
2. To see only your own clauses, click **Filters ▸ My Clauses**.
3. To see the work per owner, switch to the **List** view, click **Filters ▸ Gaps** and **Partial**, then **Group By ▸
   Owner**.
4. Click a clause row (or the open button in the list) to see the clause, its guidance and notes.

**Result.** The clauses still to close, gaps first. Link evidence (section 5.9) or ask the owner to assess.

## 5.9 Linking records to clauses

Most ISO records carry a **Clauses** tab: context issues, interested parties, processes, policies, risks, opportunities,
objectives, changes, documents, the communication plan, training sessions, measuring equipment, nonconformities,
corrective actions, complaints, supplier approvals, audit programmes, audits, management reviews and, in EHS, obligations,
emergency plans, environmental aspects, hazards, incidents and worker consultations. Linking a record to a clause makes it
evidence for that clause in the readiness view and the evidence pack (Chapter 21).

The tab shows the linked clauses grouped by edition, with a badge *New in 2026* (blue) or *Changed in 2026* (orange) where
the crosswalk marks the clause. When nothing is linked it reads *"No clause linked yet."*

### The clause picker

Click **Link Clauses** to open the picker:

| Part | What it does |
|---|---|
| Edition list | Shown when more than one edition is offered. It offers the edition in force and the transition target of each standard your company runs, plus the edition of any clause already linked. It opens on an edition you run. |
| **Search by number or title** | Filters as you type: a number matches from its start (*7.1* finds 7.1, 7.1.5, 7.1.5.2…), a title matches anywhere. |
| Headings | Shown in bold, indented by level. They cannot be ticked. |
| Requirement clauses | A tick box each. Ticking links the clause, unticking unlinks it. |
| **Done** | Closes the picker. |

Each linked clause also has an unlink cross at the end of its row. The picker shows *"No standard is set up for this
company yet: add one in Configuration › Standards."* when the company runs no standard, and *"No clause matches."* when the
search finds nothing.

> [!NOTE] Clause links stay editable on signed and locked records: linking a closed audit or an approved policy to a clause
> while preparing for an audit does not change the record itself.

![FIG-05-09] caption: The clause picker open on a context issue | shoot: Screenshot the Clauses tab with the picker open | nav: ISO Compliance ▸ Planning ▸ Context Issues ▸ More extreme heat days in summer ▸ Clauses ▸ Link Clauses | capture: The linked clause 4.1 grouped under ISO 9001:2015, the edition list, the search box, headings and the tick boxes; switch the edition list to ISO 9001:2026 to show the Changed in 2026 badges | data: Demo context issue "More extreme heat days in summer"

### 5.9.1 Procedure: link a record to clauses

**Purpose.** Make a record count as evidence for the clauses it supports.

**Navigation.** Any record with a **Clauses** tab, for example `ISO Compliance ▸ Planning ▸ Processes ▸ [PRD] Fabrication and
welding`.

**Before you begin.** You may edit the record. Your company runs at least one standard (section 5.6).

**Steps**

1. Open the **Clauses** tab.
2. Click **Link Clauses**.
3. If several editions are offered, choose the edition in the list.
4. Type a number or a word in **Search by number or title**, for example *8.5*.
5. Tick each clause the record supports.
6. Click **Done**.
7. Save.

**Result.** The clauses appear in the tab, grouped by edition. The **Evidence** count of those clauses rises by one, and a
clause whose owner assessed it *Met* turns **Ready**.

## 5.10 Transitions to a new edition

When a new edition is published, certified companies have a transition period to move to it. A **transition assessment**
lists every new or changed clause from the crosswalk; for each one you record what you already do, what is missing and
what you will change, then complete the transition with a signature. On completion the company standard switches to the
new edition.

An assessment is started only from **Start Transition** on the company standard; the Transitions lists have no **New**
button.

### The Start Transition wizard

| Field | Meaning |
|---|---|
| **Standard We Run** | The standard, read-only. |
| **Current Edition** | The edition in force. |
| **New Edition** | Another edition of the same standard with status **Current** or **Draft (not yet published)**. Proposed: the standard's current edition. |
| **Transition Deadline** | Proposed from the new edition's **Transition Ends On**; type your certification body's date. |
| **Owner** | Owner of the assessment and, at first, of every line. |

A yellow warning shows when the new edition is not **Content Reviewed** (section 5.3).

![FIG-05-10] caption: The Start Transition wizard | shoot: Screenshot the wizard | nav: ISO Compliance ▸ Configuration ▸ Standards We Run ▸ ISO 14001:2015 ▸ Start Transition | capture: Current Edition, New Edition ISO 14001:2026, Transition Deadline, Owner, the content warning and the explanation | data: An ISO 14001:2015 standard added as in procedure 5.6.1 (the demo ISO 9001 standard is already transitioning)

### The transition assessment

Open `ISO Compliance ▸ Audits and Reviews ▸ Transitions`. The list shows **Reference** (*TRA/2026/001*), **Standard We Run**, **From
Edition**, **To Edition**, **Deadline**, **Owner**, **Progress (%)** and **Status**.

| Field | Meaning |
|---|---|
| **Reference** | Numbered *TRA/year/nnn*. |
| **Standard We Run**, **From Edition**, **To Edition** | Read-only. **To Edition** is hidden once transitioned; a blue banner then reads *"Transition complete: the company now runs …"*. |
| **Owner** | The person driving the transition; receives the deadline reminders. |
| **Deadline** | The **Transition Deadline** of the company standard. |
| **Lines**, **Open**, **Progress (%)** | Number of changed clauses, those not yet *Done* or *Not needed*, and the share finished. |
| **Signature** | Shown once signed: *Signature valid* or *Signature broken* (Chapter 22). |
| Tab **Changed Clauses** | One line per new or changed clause (table below). |

| Column | Meaning |
|---|---|
| **Clause** | The new clause (or, for a removed clause, the old one). |
| **Was** | Hidden by default: the old clause number. |
| **Change** | From the crosswalk: Reworded, Strengthened, New, Moved, Split, Merged, Removed. |
| **What Changed** | The crosswalk's note. |
| **Our Finding** | What you already do, what is missing, what you will change. Required to close the line. |
| **Owner** | The person who works the line. A **User** may change the lines they own. |
| **Due**, **Task** | Hidden by default: the due date and the project task created from the line. |
| Task button | **Create task**: shown until a task exists. |
| **Status** | *Open*, *In progress*, *Done*, *Not needed*. |

![FIG-05-11] caption: The ISO 9001 transition assessment with its changed clauses | shoot: Screenshot the transition assessment form | nav: ISO Compliance ▸ Audits and Reviews ▸ Transitions ▸ TRA/2026/001 | capture: Header buttons, status bar, From and To Edition, Deadline, Lines/Open/Progress and the Changed Clauses tab with the Change badges | data: Demo transition of ISO 9001:2015 to ISO 9001:2026 (seven changed clauses)

### Life cycle

| Status | Button | Who | Checks | Result |
|---|---|---|---|---|
| **Draft** | **Start** | **Manager** | At least one line exists | **In Progress** |
| **In Progress** | **Ready** | **Manager** | No line is *Open* or *In progress* | **Ready** |
| **Ready** | **Back to Work** | **Manager** | — | **In Progress** |
| **Ready** | **Complete Transition** | **Manager**, with a signature *Approved* when the company requires it | The company standard still runs the **From Edition** | **Transitioned**; the record locks |
| any | **Gap Report** | anyone who can read it | — | Prints the Transition Gap Report |

What **Complete Transition** does, in one step:

1. Asks for your signature (meaning *Approved*), unless Settings no longer require it (Chapter 22).
2. Sets **Edition in Force** of the company standard to the new edition and clears **Transitioning To**.
3. Loads any missing clause lines of the new edition and archives the lines of the old edition. The owners, assessments and
   exclusions you set on the new edition's lines during the transition stay.
4. Moves a **Transitioning** company standard back to **Certified**, with the reason *"Transition TRA/… completed"* in the
   audit trail. A standard in **Implementing** stays there.

> [!WARNING] A transitioned assessment is locked and signed: its lines can no longer change, and it cannot be reopened.
> Complete the transition only after the certification body has confirmed it.

### 5.10.1 Procedure: start a transition

**Purpose.** Begin the move to a new edition and create the list of changed clauses.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run ▸ the standard`

**Before you begin.** You need the **Manager** role. The standard is **Implementing** or **Certified**, has no transition
target and no unfinished transition. The new edition has clauses.

**Steps**

1. Click **Start Transition**.
2. Check the **New Edition**, for example *ISO 14001:2026*.
3. Type the **Transition Deadline** from your certification body's letter.
4. Choose the **Owner**.
5. Click **Start Transition**.

**Result.** The assessment opens in **Draft**, with one line per new or changed clause. On the company standard,
**Transitioning To** and **Transition Deadline** are filled, the new edition's clause lines are added to the **Clauses**
tab, the **Transitions** smart button appears and a **Certified** standard moves to **Transitioning**. The clause picker now
offers the new edition too.

### 5.10.2 Procedure: work a changed clause

**Purpose.** Assess one new or changed clause and plan the change.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Transitions ▸ the assessment ▸ Changed Clauses`

**Before you begin.** You are the line's **Owner** (with at least the **User** role) or a **Manager**. The assessment is not
transitioned.

**Steps**

1. Read **Change** and **What Changed** on the line.
2. Click **Our Finding** and type what you already do, what is missing and what you will change.
3. To plan the work, show the **Due** column and type the date, then click **Create task**.
4. When the work is done, set **Status** to *Done*; if nothing has to change, set it to *Not needed*.
5. Save.

**Result.** **Create task** creates a task named *TRA/… · clause title* in the project *ISO Management System*, assigned to
the line's owner with the due date and finding, and sets an *Open* line to *In progress*. **Open** and **Progress (%)**
update as lines close.

### 5.10.3 Procedure: complete the transition

**Purpose.** Switch the company to the new edition once every changed clause is dealt with.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Transitions ▸ the assessment`

**Before you begin.** You need the **Manager** role. Every line is *Done* or *Not needed*. Your login and password are at
hand for the signature.

**Steps**

1. If the assessment is in **Draft**, click **Start**.
2. Click **Ready**.
3. Click **Complete Transition**.
4. In the **Sign** window, type the **Reason**, for example *Transition audit passed on 12/05/2028*.
5. Type your **Login** and **Password** (and **Authenticator Code** if asked).
6. Click **Sign**.

**Result.** The status is **Transitioned** and the record is locked. The company standard runs the new edition, and its
readiness now counts the new edition's lines.

### 5.10.4 Procedure: print the Transition Gap Report

**Purpose.** Show the certification body or management where the transition stands.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Transitions ▸ the assessment`

**Before you begin.** None.

**Steps**

1. Click **Gap Report**.

**Result.** A PDF named *Transition gap - TRA/…* downloads. It holds the progress, the number of clauses changed and still
open, and the deadline; the company, owner and both editions; a warning when the crosswalk of the new edition is not yet
confirmed by a lead auditor; one row per line: new clause, old clause, change, what changed, our finding, owner, due date
and status; and the sign-off block (Chapter 25).

![FIG-05-12] caption: The Transition Gap Report | shoot: Screenshot the first page of the PDF | nav: ISO Compliance ▸ Audits and Reviews ▸ Transitions ▸ TRA/2026/001 ▸ Gap Report | capture: The header line with editions, deadline and progress, and the table of changed clauses | data: Demo transition TRA/2026/001

### Deadline reminders

Once a week the scheduled action *ISO: Transition Deadlines* looks at assessments in **Draft** or **In Progress** whose
deadline is within 90 days or past. If lines are still open and no reminder is open, the assessment's **Owner** gets an
activity *ISO: Transition Deadline* due in seven days, with the summary *"7 changed clauses open, transition deadline …"*.

## 5.11 Rules and messages

| Message | Cause |
|---|---|
| "Each standard exists once." | A second standard with the same **Code** |
| "Each edition exists once per standard." | A second edition with the same **Year** |
| "A standard has only one current edition." | Setting an edition to **Current** while another edition of the standard is current: set the old one to **Superseded** first |
| "An edition can only supersede an edition of the same standard." | **Supersedes** points to another standard |
| "Clause numbers are unique per edition." | Two clauses with the same number in one edition |
| "A clause and its parent must belong to the same edition." | **Parent Clause** from another edition |
| "A crosswalk row needs a clause on at least one side." | Neither **From Clause** nor **To Clause** |
| "A new clause has no clause in the older edition." | **Change** *New* with a **From Clause** |
| "A removed clause has no clause in the newer edition." | **Change** *Removed* with a **To Clause** |
| "A crosswalk row links editions of the same standard." | From and To clauses of different standards |
| "A company runs each standard once; use the transition for a new edition." | Adding a standard the company already runs (also a withdrawn one that is not archived) |
| "The edition must belong to *standard*." | **Edition in Force** of another standard |
| "The transition target must be another edition of the same standard." | Target edition equal to the edition in force, or of another standard |
| "Before marking *name* certified, record: *missing*." | **Mark Certified** without certification body, certificate number or climate determination |
| "Start the transition from the button so a target edition is set." | Moving to **Transitioning** without a target edition |
| "A transition starts from an implementing or certified standard." | **Start Transition** on a suspended or withdrawn standard |
| "A transition is already in progress for *name*." | An unfinished transition assessment exists |
| "*edition* has no clauses yet: it is loaded when the standard is published." | The new edition is a draft without clauses |
| "Explain why clause *number* does not apply." | **Applicable** unticked without **Justification** |
| "There are no changed clauses to assess. Check the crosswalk of *edition*." | **Start** on an assessment without lines |
| "*count* changed clauses are still open." | **Ready** while lines are *Open* or *In progress* |
| "*standard* no longer runs *edition*." | **Complete Transition** after the company standard's edition was changed by hand |
| "A transition goes between two editions of the standard it belongs to." | From or To edition of another standard, or both the same |
| "Record the finding before closing *line*." | A line set to *Done* or *Not needed* without **Our Finding** |
| "The transition is complete; its lines can no longer change." | Editing a line of a transitioned assessment |
| "Moving *record* to *status* needs a signature." | The signature step was bypassed (Chapter 22) |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting a standard we run that is no longer **Implementing**, or a transition past **Draft** |

{{PART|III|Plan|Context, interested parties, processes and policies; risks, opportunities, objectives and changes.}}

# 6 Context, interested parties, processes and policies

## 6.1 What this part of the system is for

Clauses 4 and 5 of ISO 9001, ISO 14001 and ISO 45001 ask you to understand your organisation before you plan: the issues
that affect it, the people with a stake in it, the processes it runs, and the policy top management commits to. The app
keeps each as a register under `ISO Compliance ▸ Planning`:

| Menu | Register | Serves |
|---|---|---|
| **Context Issues** | Internal and external issues, with PESTLE, SWOT and the climate change question | Clause 4.1 |
| **Interested Parties** | Parties, their needs and expectations, and which ones you adopt | Clause 4.2 |
| **Processes** | The processes of the management system, each as a "turtle": owner, inputs, outputs, resources, risks, measures | Clause 4.4 |
| **Policies** | The quality, environmental, OH&S or integrated policy: approved by signature, then communicated | Clause 5.2 |

These registers feed the rest of Plan: a risk or opportunity can come from a context issue, an interested party or a
process; an objective can follow a policy (Chapter 7). Every one of them can be linked to clauses (Chapter 5, section 5.9)
and carries a **Next Review** date with reminders (section 6.6).

| Role | Context issues | Interested parties | Processes | Policies |
|---|---|---|---|---|
| **Reader**, **User**, **Auditor**, **Document Controller** | Read | Read | Read | Read |
| **Process Owner** | Create and change | Create and change, with their needs | Change the processes they own, and their inputs and outputs | Read |
| **Top Management** | Read | Read | Read | Read and change; approve |
| **Manager** | Create, change, delete | Create, change, delete | Create, change, delete | Create and change; approve |
| **Administrator** | As Manager | As Manager | As Manager | Also delete (draft only) |

Every change to the main fields of these records is tracked in the chatter and written to the audit trail (Chapter 22).

## 6.2 Context issues

A context issue is an internal or external matter that helps or hinders what the management system should achieve: energy
prices, a skills shortage, a new regulation, heat waves. Clause 4.1 asks you to know them, monitor them and review them;
since the 2024 amendments, also to decide whether climate change is a relevant issue.

Open `ISO Compliance ▸ Planning ▸ Context Issues`.

| Field | Meaning |
|---|---|
| **Issue** | A short name, for example *Energy prices stay high*. Required. |
| **Internal / External** | Where the issue comes from. Default *External*. |
| **PESTLE** | *Political*, *Economic*, *Social*, *Technological*, *Legal* or *Environmental*. |
| **SWOT** | *Strength*, *Weakness*, *Opportunity* or *Threat*. |
| **Climate-Related** | Ticked when the issue is part of your climate change determination. |
| **Owner** | Who monitors the issue. Default: you. Receives the review reminders. |
| **Process** | The process most affected. |
| **Next Review** | When to look at the issue again (section 6.6). |
| **Company** | Shown with several companies. |
| Tab **Description** | **Description** (the issue in a few sentences) and **Effect on Intended Results** (how it helps or hinders what the system should achieve). |
| Tab **Risks and Opportunities** | The risks and opportunities linked to this issue, with their level, score and status. **Add a line** lists the risks or opportunities not yet linked to an issue: select one, or click **New** in that window to create one. |
| Tab **Clauses** | The clauses the issue is evidence for, usually 4.1 (Chapter 5). |

The list shows the issue, internal or external, PESTLE, SWOT, **Climate-Related**, owner and **Next Review**. Filters:
**Internal**, **External**, **Climate-Related**, **Review Due**, **Archived**; group by **PESTLE**, **SWOT** or **Process**.

![FIG-06-01] caption: The context issues of the demo company | shoot: Screenshot the Context Issues list | nav: ISO Compliance ▸ Planning ▸ Context Issues | capture: The three issues with Internal / External, PESTLE, SWOT, Climate-Related, owner and Next Review | data: Demo issues "Energy prices stay high", "More extreme heat days in summer", "Experienced welders retire within three years"

![FIG-06-02] caption: A climate-related context issue with its risk | shoot: Screenshot the context issue form on the Risks and Opportunities tab | nav: ISO Compliance ▸ Planning ▸ Context Issues ▸ More extreme heat days in summer | capture: Internal / External, PESTLE Environmental, Climate-Related ticked, Process and the risk "Paint cures out of specification on heat days" in the tab | data: Demo issue "More extreme heat days in summer"

### 6.2.1 Procedure: record a context issue

**Purpose.** Add an issue that affects the management system.

**Navigation.** `ISO Compliance ▸ Planning ▸ Context Issues`

**Before you begin.** You need the **Process Owner** role or higher.

**Steps**

1. Click **New**.
2. Type the **Issue**, for example *New packaging law from 2027*.
3. Choose **Internal / External**, then **PESTLE** and **SWOT**.
4. Tick **Climate-Related** if the issue has to do with climate change.
5. Choose the **Owner** and the **Process**, and set the **Next Review** date.
6. In the **Description** tab, type the **Description** and the **Effect on Intended Results**.
7. In the **Clauses** tab, click **Link Clauses**, tick *4.1* and click **Done**.
8. Save.

**Result.** The issue is in the register and counts as evidence for clause 4.1 in readiness.

### 6.2.2 Procedure: raise a risk or opportunity from an issue

**Purpose.** Turn an issue into a risk or opportunity to treat (clause 6.1).

**Navigation.** `ISO Compliance ▸ Planning ▸ Context Issues ▸ the issue ▸ Risks and Opportunities`

**Before you begin.** You may edit the issue (**Process Owner** or higher) and may raise risks (**User** or higher).

**Steps**

1. Under the risks, click **Add a line**. The window lists the risks not yet linked to an issue.
2. Select an existing risk and click **Select**; or click **New**, fill in the risk as described in Chapter 7 (its
   **Source** is already *context* and its **Context Issue** is this issue) and click **Save & Close**.
4. Do the same under the opportunities for an opportunity.
5. Save the issue.

**Result.** The risk or opportunity appears in the tab and in `Planning ▸ Risks` or `Planning ▸ Opportunities`.

## 6.3 Interested parties

An interested party is anyone who affects or is affected by the management system: customers, regulators, employees,
neighbours. Clause 4.2 asks which ones are relevant, what they need and expect, and which of those needs you take on.

Open `ISO Compliance ▸ Planning ▸ Interested Parties`. The list opens on the **Relevant** filter; parties that are not relevant
show muted when you remove it.

| Field | Meaning |
|---|---|
| **Interested Party** | The name, for example *Machine builders (key customers)*. Required. |
| **Category** | *Customers*, *Suppliers and partners*, *Regulators and authorities*, *Employees*, *Worker representatives*, *Owners and shareholders*, *Neighbours and community*, *Insurers and banks*, *Certification body* or *Other*. |
| **Contact** | Optional: a specific customer, supplier or authority. Choosing it fills an empty name. |
| **Relevant** | Ticked by default. Only relevant parties need their requirements addressed. |
| **Influence** | *Low*, *Medium* or *High*. |
| **Owner** | Who keeps the party up to date. Receives the review reminders. |
| **Next Review** | Section 6.6. |
| **Company** | Shown with several companies. |
| Tab **Needs and Expectations** | One line per need (table below). Drag the handle to reorder. |
| Tab **Clauses** | Usually 4.2 and the clauses the needs relate to. |

| Column | Meaning |
|---|---|
| **Need or Expectation** | For example *Material certificates with every delivery*. |
| **Kind** | *Need* or *Expectation*. |
| **Source** | *Law or regulation*, *Contract*, *Voluntary commitment* or *Other*. |
| **We Adopt It** | Ticked for a need you commit to meet: it becomes one of your compliance obligations. Always ticked for a legal requirement. |
| **Climate-Related** | Ticked for a climate-related requirement (2024 amendment of clause 4.2). |

The list column **Obligations** counts the adopted needs of each party.

> [!NOTE] Ticking **We Adopt It** marks the need as adopted; it does not create a compliance obligation by itself. Record
> each adopted legal or other requirement in `Safety and Environment ▸ Compliance Obligations` so it is evaluated (Chapter 15).

![FIG-06-03] caption: An interested party with its needs and expectations | shoot: Screenshot the interested party form | nav: ISO Compliance ▸ Planning ▸ Interested Parties ▸ Machine builders (key customers) | capture: Category, Relevant, Influence, Owner and the Needs and Expectations tab with two adopted contract needs | data: Demo party "Machine builders (key customers)"

### 6.3.1 Procedure: record an interested party and its needs

**Purpose.** Add a party and what it needs from you.

**Navigation.** `ISO Compliance ▸ Planning ▸ Interested Parties`

**Before you begin.** You need the **Process Owner** role or higher.

**Steps**

1. Click **New**.
2. Choose the **Contact** if there is one, or type the **Interested Party**.
3. Choose the **Category** and **Influence**. Leave **Relevant** ticked.
4. Choose the **Owner** and set the **Next Review** date.
5. In **Needs and Expectations**, click **Add a line**.
6. Type the **Need or Expectation**, choose the **Kind** and the **Source**.
7. Tick **We Adopt It** if you commit to it; tick **Climate-Related** if it is.
8. Repeat steps 5 to 7 for each need.
9. In the **Clauses** tab, link clause *4.2*.
10. Save.

**Result.** The party is in the register; its **Obligations** count shows the adopted needs.

## 6.4 Processes

Clause 4.4 asks you to determine the processes of the management system, their inputs and outputs, sequence and
interaction, owners, resources, risks and measures. The app shows each process as a "turtle": purpose in the middle, with
what, with whom and how around it, inputs and outputs, measures and risks. Every ISO record can then be filtered by process.

Open `ISO Compliance ▸ Planning ▸ Processes`. The list shows **Code**, **Process**, **Kind**, **Parent Process**, **Process
Owner**, **Risk Count** and **Objective Count**; drag the handle to set the order. Filter **My Processes**; group by **Kind**.

| Field | Meaning |
|---|---|
| **Process** | The name, for example *Purchasing*. Required. Shown as *[PUR] Purchasing* when a code is set. |
| **Code** | A short code, unique per company, used in document numbers, for example *PUR*. |
| **Kind** | *Management*, *Core (realisation)* or *Support*. |
| **Parent Process** | For a sub-process. A process cannot be its own sub-process. |
| **Process Owner** | The person accountable. A **Process Owner** may edit the processes they own; their risks and opportunities too (Chapter 7). |
| **Next Review** | Section 6.6. |
| **Company** | Shown with several companies. |
| Purpose | The purpose of the process, under the title. |
| **With what (resources)** | Equipment, systems, facilities and budget. |
| **With whom (people)** | Roles and competence. |
| **How (methods)** | Procedures and work instructions. |
| **Inputs and outputs** | One line each: **Direction** (*Input* or *Output*), **What**, **From / To Process** (another process) and **From / To (External)** (a customer, supplier or authority). |
| **Measures (objectives)** | The objectives of the process with their target, last value and status. Read-only; objectives are created under `Planning ▸ Objectives` (Chapter 7). |
| **Risks** | The risks of the process with their level. Read-only; see Chapter 7. |
| Tab **Sub-processes** | The processes whose parent this is. |
| Tab **Clauses** | Usually 4.4.1 and the clauses the process carries out. |

Linking inputs and outputs to other processes (**From / To Process**) records how the processes interact: the demo
*[SAL] Sales and order handling* sends a *Production order* to *[PRD] Fabrication and welding*.

![FIG-06-04] caption: The turtle of the fabrication process | shoot: Screenshot the process form | nav: ISO Compliance ▸ Planning ▸ Processes ▸ [PRD] Fabrication and welding | capture: Code, Kind, Process Owner, purpose, the turtle cells, inputs and outputs, measures and risks | data: Demo process "[PRD] Fabrication and welding"

### 6.4.1 Procedure: map a process

**Purpose.** Add a process with its turtle.

**Navigation.** `ISO Compliance ▸ Planning ▸ Processes`

**Before you begin.** You need the **Manager** role to create a process. A **Process Owner** can complete the turtle of a
process they own.

**Steps**

1. Click **New**.
2. Type the **Process** name and the **Code**.
3. Choose the **Kind**, the **Parent Process** if any, and the **Process Owner**.
4. Set the **Next Review** date.
5. Type the purpose.
6. Fill **With what (resources)**, **With whom (people)** and **How (methods)**.
7. Under **Inputs and outputs**, click **Add a line**, choose the **Direction**, type **What**, and choose the **From / To
   Process** or type the **From / To (External)** party. Repeat for each input and output.
8. In the **Clauses** tab, link clause *4.4.1*.
9. Save.

**Result.** The process is in the register. Its risks and objectives appear in the turtle as they are created with this
process (Chapter 7); documents, equipment and nonconformities can be assigned to it.

## 6.5 Policies

Clause 5.2 asks top management to set a policy, keep it as documented information, communicate it and make it available to
interested parties. In the app a policy is approved by an electronic signature, then marked communicated once it is
published as a controlled document and you have recorded who received it. A change is a new revision: an approved policy
is never edited.

Open `ISO Compliance ▸ Planning ▸ Policies`. The list shows **Policy**, **Kind**, **Owner**, **Communicated On**,
**Signature** and **Status**.

| Field | Meaning |
|---|---|
| Smart button **Signatures** | Shown once signed; opens the signatures (Chapter 22). |
| Ribbon *Superseded* | Shown on a policy replaced by a newer revision. |
| **Policy** | The name, for example *Quality Policy*. Required. |
| **Kind** | *Quality*, *Environmental*, *Occupational health and safety* or *Integrated*. |
| **Owner** | Who maintains the policy. Receives the review reminders. |
| **Previous Revision** | Shown on a revision: the policy it replaces. |
| **Controlled Document** | The controlled document that publishes the policy (Chapter 8). Needed to mark it communicated. |
| **Communicated On** | When the policy was communicated. |
| **Next Review** | Section 6.6. |
| **Signature** | Shown once signed: *Signature valid* or *Signature broken*. |
| **Company** | Shown with several companies. |
| Tab **Statement** | The **Policy Statement**. Needed to approve. |
| Tab **Communication** | **Communicated To**: who received it and how (intranet, notice boards, induction, supplier portal). |
| Tab **Clauses** | Usually 5.2 (5.2.1 in ISO 9001). |

Once approved, the policy is locked: only **Communicated On**, **Communicated To**, **Next Review**, **Controlled Document**
and the clause links can still change.

### Life cycle

| Status | Button | Who | Checks | Result |
|---|---|---|---|---|
| **Draft** | **Approve** | **Top Management** or **Manager**, with a signature *Approved* when the company requires it | The **Policy Statement** is written | **Approved**; locked. Every other approved or communicated policy of the same kind and company becomes **Superseded**, with the reason *"Replaced by …"* in the audit trail. |
| **Approved** | **Communicated** | **Top Management** or **Manager** | **Communicated On** and **Communicated To** are filled, and the **Controlled Document** is *Effective* | **Communicated** |
| **Approved**, **Communicated** | **New Revision** | **Manager** | — | A new **Draft** copy, with **Previous Revision** set and the communication fields empty; it opens |
| **Approved**, **Communicated** | (automatic) | — | A newer revision of the same kind is approved | **Superseded** |

```
Draft ──Approve (sign)──▶ Approved ──Communicated──▶ Communicated
                             │                            │
                             └── New Revision ──▶ new Draft ──Approve──▶ old one: Superseded
```

### 6.5.1 Procedure: write and approve a policy

**Purpose.** Approve the policy with top management's signature.

**Navigation.** `ISO Compliance ▸ Planning ▸ Policies`

**Before you begin.** A **Manager** creates the policy; a **Top Management** user or a **Manager** approves it. The approver
needs their login and password.

**Steps**

1. Click **New** (or open the draft, for example the demo *Quality Policy*).
2. Type the **Policy** name and choose the **Kind** and the **Owner**.
3. In the **Statement** tab, write the **Policy Statement**.
4. In the **Clauses** tab, link the policy clause (*5.2.1* for ISO 9001).
5. Save.
6. Click **Approve**.
7. In the **Sign** window, check **You Sign These Values** (name, kind and statement), type the **Reason**, for example
   *Approved at the management meeting*.
8. Type your **Login** and **Password**, then click **Sign**.

**Result.** The policy is **Approved**, locked and signed. The **Signatures** smart button appears. An earlier approved policy
of the same kind is now **Superseded**.

![FIG-06-05] caption: Approving the quality policy with a signature | shoot: Screenshot the Sign window over the policy | nav: ISO Compliance ▸ Planning ▸ Policies ▸ Quality Policy ▸ Approve | capture: Record, Meaning Approved, New Status, You Sign These Values, Reason, Login and Password | data: Demo draft "Quality Policy"

### 6.5.2 Procedure: record that the policy was communicated

**Purpose.** Show the auditor that the policy reached the people it concerns (clause 5.2.2 of ISO 9001, 5.2 of ISO 14001
and ISO 45001).

**Navigation.** `ISO Compliance ▸ Planning ▸ Policies ▸ the approved policy`

**Before you begin.** **Top Management** or **Manager** role. The policy is published as an effective controlled document
(Chapter 8).

**Steps**

1. Choose the **Controlled Document**.
2. Set **Communicated On**.
3. In the **Communication** tab, type **Communicated To**, for example *Intranet, notice boards in both halls, induction
   pack, supplier portal*.
4. Save.
5. Click **Communicated**.

**Result.** The policy is **Communicated**.

![FIG-06-06] caption: A communicated policy | shoot: Screenshot the policy form after communication | nav: ISO Compliance ▸ Planning ▸ Policies ▸ Quality Policy | capture: Status bar on Communicated, Controlled Document, Communicated On, Signature valid and the Communication tab | data: Demo "Quality Policy" after procedures 6.5.1 and 6.5.2

### 6.5.3 Procedure: revise a policy

**Purpose.** Change an approved policy.

**Navigation.** `ISO Compliance ▸ Planning ▸ Policies ▸ the approved or communicated policy`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Click **New Revision**.
2. Edit the **Policy Statement** of the new draft.
3. Save.
4. Approve and communicate it as in procedures 6.5.1 and 6.5.2.

**Result.** On approval of the revision, the previous one becomes **Superseded**. Both stay in the register, linked by
**Previous Revision**.

> [!WARNING] Approving any policy supersedes every approved or communicated policy of the same **Kind** in the company. If
> you run separate policies per standard, give them different kinds (Quality, Environmental, Occupational health and
> safety), or use one *Integrated* policy.

## 6.6 Periodic reviews

Context issues, interested parties, processes and policies, like risks, opportunities, documents, the communication plan,
environmental aspects and hazards, have a **Next Review** date. The standards expect these registers to be kept up to date;
the date is how you plan it.

| What | How it works |
|---|---|
| **Review Due** filter | On context issues and interested parties (and on documents, aspects and hazards): records whose **Next Review** is today or past. |
| Reminder | Every day the scheduled action *ISO: Review Reminders* gives the **Owner** (or, without one, the creator) an activity *ISO: Review* with the summary *"Review …"*, due on the review date, once the date is seven days away or less. A record gets one open reminder at a time. Archived records get none. |
| After the review | Nothing moves by itself: set the next **Next Review** date and mark the activity done. |

### 6.6.1 Procedure: review a register entry

**Purpose.** Keep the context and its parties current, and leave a trace of the review.

**Navigation.** `ISO Compliance ▸ Planning ▸ Context Issues` (or **Interested Parties**)

**Before you begin.** You own the record or may edit it.

**Steps**

1. Click **Filters ▸ Review Due**, or open the record from your *ISO: Review* activity.
2. Read the record and update what changed, for example **Effect on Intended Results** or a need.
3. Set the next **Next Review** date, for example one year ahead.
4. Save.
5. In the chatter, mark the *ISO: Review* activity as done, with a short note of what you checked.

**Result.** The record leaves the **Review Due** filter. The changes and the activity note stay in the chatter as evidence
of the review.

> [!NOTE] An issue no longer relevant is archived (**Action ▸ Archive**), not deleted: it stays available under the
> **Archived** filter for the next audit.

## 6.7 Links to clauses, risks and objectives

| From | To | Where |
|---|---|---|
| Context issue | Risks and opportunities raised from it | Tab **Risks and Opportunities**; on the risk, field **Context Issue** (Chapter 7) |
| Interested party | Risks raised from it | On the risk, field **Interested Party** (Chapter 7) |
| Process | Its risks, opportunities and objectives | Turtle cells **Risks** and **Measures (objectives)**; on those records, field **Process** |
| Policy | Objectives that follow from it | On the objective, field **Policy** (Chapter 7) |
| Policy | The controlled document that publishes it | Field **Controlled Document** (Chapter 8) |
| Any of the four | The clauses they evidence | Tab **Clauses** (Chapter 5, section 5.9) |

## 6.8 Rules and messages

| Message | Cause |
|---|---|
| "A legal requirement is always an obligation: tick "We Adopt It" for *need*." | A need with **Source** *Law or regulation* without **We Adopt It** |
| "Process codes are unique per company." | Two processes with the same **Code** |
| "A process cannot be its own sub-process." | A **Parent Process** that loops back to the process |
| "Write the policy statement before approving it." | **Approve** with an empty **Policy Statement** |
| "Record when and to whom the policy was communicated." | **Communicated** without **Communicated On** or **Communicated To** |
| "Publish the policy as an effective controlled document first." | **Communicated** without a **Controlled Document**, or with one that is not *Effective* |
| "*policy* is locked. Reopen it to change: *fields*" | Editing a field of an approved, communicated or superseded policy other than the communication fields, **Next Review**, **Controlled Document** or clauses: use **New Revision** |
| "Locked records cannot be deleted." | Deleting an approved, communicated or superseded policy |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting a policy that is not a draft |

# 7 Risks, opportunities, objectives and changes

This chapter covers the planning records of clause 6 of the standards: the risk matrix your risks are scored on, the risks
and opportunities themselves (ISO 9001 clause 6.1, ISO 14001 clause 6.1, ISO 45001 clause 6.1.2), the objectives and
the plans to reach them (clause 6.2 of all three standards), and planned changes (ISO 9001 clause 6.3).

| Screen | Menu | Clause |
|---|---|---|
| Risk matrix | `ISO Compliance ▸ Configuration ▸ Risk Matrix` | 6.1 |
| Risks | `ISO Compliance ▸ Planning ▸ Risks` | 6.1 |
| Opportunities | `ISO Compliance ▸ Planning ▸ Opportunities` | 6.1 |
| Objectives | `ISO Compliance ▸ Planning ▸ Objectives` | 6.2 |
| Changes | `ISO Compliance ▸ Planning ▸ Changes` | 6.3 |

All four records share the same building blocks, which this chapter explains once:

- **Status buttons** in the header. Every status change, from a button, a Kanban drag or an import, runs the same checks
  and is written to the audit trail (Chapter 22).
- **Signatures** on some steps: accepting a risk, approving and closing a change, and reopening any locked record. These
  steps open the **Sign** dialog (section 7.3, *Procedure: accept a risk*).
- **Locks**: closed, realised, rejected, achieved, missed and cancelled records are read-only. Only a signed **Reopen**
  unlocks them.
- **Tasks**: treatment actions, opportunity actions and implementation tasks are tasks in the Project app, in the
  project *ISO Management System* that the app creates for each company.
- The **Clauses** tab, which links the record to the clauses it is evidence for (Chapter 5).

## 7.1 Who may do what

| ISO role | Risk matrix | Risks and opportunities | Objectives | Changes |
|---|---|---|---|---|
| **Reader** | Reads (no menu) | Reads | Reads | Reads |
| **User**, **Document Controller**, **Auditor** | Reads (no menu) | Creates; edits and moves the ones they own, or whose process they own | Reads | Creates; edits and moves the ones they own |
| **Process Owner** | Reads (no menu) | As User | Creates, edits and moves every objective, its plan and its measurements | As User |
| **Top Management** | Reads (no menu) | Reads opportunities; edits and moves every risk, to accept it | Reads | Edits and moves every change, to approve it |
| **Manager**, **Administrator** | Creates, edits, deletes | Everything, including delete | Everything | Everything |

"Edits and moves" includes pressing the status buttons: a status change is an edit of the record. Reopening a locked
record also needs the group set in **Who May Reopen** in the settings (by default **Administrator**, Chapter 4).

## 7.2 The risk matrix

### What it is for

The risk matrix is the grid a risk is scored on: likelihood times impact gives a score, and score bands turn the score
into a level (*Low*, *Medium*, *High* or *Critical*). Each company has one active matrix; the app creates it when it is
installed or when a company is created, with a 5 × 5 scale and the bands below. Changing the matrix changes the level of
every risk scored on it at once.

Open `ISO Compliance ▸ Configuration ▸ Risk Matrix` and click the matrix.

### What the screen holds

| Field | Meaning |
|---|---|
| **Name** | The matrix's name. Default *Risk Matrix*. |
| **Scale (3 to 5)** | The number of steps of likelihood and of impact. Default 5. |
| **Company** | The company the matrix belongs to. Shown only with several companies. |
| **Active** | Ticked for the matrix in use. A company may have only one active matrix. |
| **Likelihood Labels** | The names of the likelihood steps, separated by commas, from 1 up. Default *Rare, Unlikely, Possible, Likely, Almost certain*. A missing label shows as its number. |
| **Impact Labels** | The same for impact. Default *Negligible, Minor, Moderate, Major, Severe*. |
| Tab **Heatmap** | The grid, likelihood from high (top) to low, impact from low (left) to high. Each cell shows its score, its level colour and, in bold, the number of open risks that sit in it now (residual position when the residual is scored, otherwise inherent). |
| Tab **Score Bands** | One line per band: **From Score**, **To Score**, **Level**. |

The bands created with a new matrix, and the bands the app suggests for the other scales:

| Scale | Low | Medium | High | Critical |
|---|---|---|---|---|
| 3 × 3 | 1–2 | 3–4 | 5–6 | 7–9 |
| 4 × 4 | 1–3 | 4–6 | 7–11 | 12–16 |
| 5 × 5 (default) | 1–4 | 5–9 | 10–16 | 17–25 |

![FIG-07-01] caption: The company's risk matrix with its heatmap of open risks | shoot: Screenshot the risk matrix form on the Heatmap tab | nav: ISO Compliance ▸ Configuration ▸ Risk Matrix ▸ Risk Matrix | capture: Name, Scale, Likelihood Labels, Impact Labels and the 5 × 5 heatmap with counts | data: The demo company's matrix with the four demo risks

![FIG-07-02] caption: The score bands that turn a score into a level | shoot: Screenshot the Score Bands tab | nav: ISO Compliance ▸ Configuration ▸ Risk Matrix ▸ Risk Matrix ▸ Score Bands | capture: The four bands with From Score, To Score and Level | data: Default bands 1–4, 5–9, 10–16, 17–25

### Procedure: adapt the risk matrix

**Purpose.** Use your own scale, labels or bands, for example a 4 × 4 matrix with your company's wording.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Risk Matrix`

**Before you begin.** You need the **Manager** role. Decide the scale before you score risks (see the warning below).

**Steps**

1. Click the matrix.
2. In **Scale (3 to 5)**, type the new scale, for example *4*.
3. In **Likelihood Labels**, type the labels from 1 up, separated by commas, for example *Rare,Possible,Likely,Frequent*.
4. In **Impact Labels**, type the impact labels the same way.
5. Open the **Score Bands** tab and change **From Score**, **To Score** and **Level** of each line so that the bands cover
   every score from 1 to the scale squared, without overlap. Use **Add a line** for a missing band and the bin icon to
   remove one.
6. Click **Save**.

**Result.** The **Heatmap** tab shows the new grid. Every risk on the matrix gets the level of its new band straight
away. The change is written to the matrix's chatter and to the audit trail.

> [!WARNING] Changing the scale does not change the scores of existing risks. A risk scored 5 on a 5 × 5 matrix stays at
> 5 after you reduce the scale to 4, and cannot be saved again until you rescore it. Set the scale before you start
> scoring, or rescore every open risk afterwards.

> [!NOTE] Do not create a second matrix to replace the first: a company may have only one active matrix, and existing
> risks stay on the matrix they were scored on. Change the existing matrix instead.

### Procedure: print the Risk and Opportunity Register

**Purpose.** Print the register of open risks and opportunities, for a management review or an auditor.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Risk Matrix`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Tick the check box in front of the matrix.
2. Click **Print** and choose **Risk and Opportunity Register**.

**Result.** A PDF named *Risk register - company* downloads, in landscape. It starts with the number of open risks, of
critical, high, and medium / low risks, and of open opportunities. It then holds two heatmaps, **Inherent** and
**Residual**, with
the number of open risks in each cell, the table of open risks (**Reference**, **Risk**, **Process**, **Inherent**,
**Residual**, **Level**, **Treatment**, **Owner**, **Status**), highest score first, and the table of open opportunities
(**Reference**, **Opportunity**, **Benefit × feasibility**, **Owner**, **Status**). Closed risks, and realised or rejected
opportunities, are left out. The register has no sign-off block.

![FIG-07-03] caption: The Risk and Opportunity Register | shoot: Screenshot the first page of the printed register | nav: ISO Compliance ▸ Configuration ▸ Risk Matrix ▸ select ▸ Print ▸ Risk and Opportunity Register | capture: The inherent and residual heatmaps and the top of the risks table | data: Demo company's matrix

### Rules for the matrix

When the scale is outside 3 to 5:

> The scale goes from 3 to 5.

When a band's **From Score** is higher than its **To Score**:

> Band *level*: the lowest score is above the highest.

When two bands share a score:

> Score bands overlap.

When a score has no band:

> The bands must cover every score from 1 to *scale squared*.

When you activate or create a second matrix for the same company:

> A company has one active risk matrix.

## 7.3 Risks

### What they are for

A risk record holds one risk to the management system: what could happen, its cause and its consequence, how likely and
how severe it is before your controls (inherent) and after treatment (residual), how you treat it and the actions that
carry out the treatment. This is the evidence for ISO 9001 clause 6.1 (actions to address risks), ISO 14001 clause 6.1 and
ISO 45001 clause 6.1.2. Hazards of ISO 45001 have their own register (Chapter 17); environmental aspects too (Chapter 16).

### The register, the list and the search

`ISO Compliance ▸ Planning ▸ Risks` opens on the **register**, with the **Open** filter: closed risks are hidden. The register
has three parts:

| Part | What it shows |
|---|---|
| **Where the risks are** | The risk matrix, likelihood up the side and impact along the bottom, each cell coloured by its level. Every risk is a dot with its number (*RSK/2026/0004* shows as *4*): a solid dot where it is now, and a dashed dot where its residual score after treatment puts it. A risk with no residual score, or whose residual cell is the same, has only its solid dot. |
| **Risk list** | The risks sorted by current score, highest first, with the owner, the score (*16 → 6* when the residual score differs), the status chip and the next review date (red when due). |
| **Risk card** | The selected risk: reference, level, title, **Now** and **After treatment** with likelihood × impact, treatment, treatment plan, next review, and **Open** to open its form. |

Click a solid dot on the matrix or a row of the list to show that risk's card; the selected dot gets a ring. The first card
shown is the risk with the highest score.

The **List** view, from the view switcher, has the columns **Reference**, **Risk**, **Process**, **Source** (hidden by
default), **Inherent Score**, **Residual Score**, **Level** (green Low, orange Medium, red High and Critical),
**Treatment**, **Owner**, **Next Review** (hidden by default) and **Status**, sorted by current score.

| Search option | Shows |
|---|---|
| **My Risks** | Risks you own |
| **Open** | Risks not closed (on by default) |
| **High and Critical** | Risks whose current level is High or Critical |
| **Review Due** | Risks whose **Next Review** date is today or past |
| Group by **Level**, **Process**, **Status** | In the list view |

![FIG-07-04] caption: The risk register: the matrix, the list by score and the selected risk | shoot: Screenshot the Risks register | nav: ISO Compliance ▸ Planning ▸ Risks | capture: The matrix with the dots of the four demo risks, the list sorted by score with the status chips, and the card of the highest risk | data: The four demo risks

![FIG-07-05] caption: The risks in the list view | shoot: Screenshot the Risks list | nav: ISO Compliance ▸ Planning ▸ Risks ▸ List | capture: The Open filter, the scores, the coloured Level badges, Treatment and Status | data: The four demo risks

> [!NOTE] Opportunities keep their own list and Kanban views (section 7.4). The register is for risks only.

### What the form holds

| Field | Meaning |
|---|---|
| Smart button **Actions** | The number of corrective, improvement and risk actions linked to the risk; opens them (*Risk actions with an effectiveness check* below). |
| Smart button **Signatures** | Shown once the risk has been signed; opens its signatures. |
| **Reference** | Given on save: *RSK/year/number*. Read-only. |
| **Risk** | A short title, for example *Key supplier fails to deliver*. Required. |
| **Source** | Where the risk comes from: *Context issue*, *Interested party*, *Process* (default), *Planned change*, *Hazard*, *Environmental aspect* or *Other*. Required. |
| **Context Issue** | Shown when the source is *Context issue*. The issue of Chapter 6 the risk comes from. |
| **Interested Party** | Shown when the source is *Interested party*. |
| **Change Request** | Shown when the source is *Planned change*. Filled for you when you add the risk from a change (section 7.6). |
| **Process** | The process the risk belongs to. Its owner may edit the risk. |
| **Owner** | The person responsible for the risk. Default: you. Gets the review reminders. |
| **Matrix** | The risk matrix the risk is scored on. Default: the company's active matrix. |
| **Level** | The level of the current score: the residual score once residual likelihood and impact are both filled, otherwise the inherent score. Read-only. |
| **Next Review** | When the risk is next reviewed. The owner gets a review activity a week before (*Review reminders* in section 7.3). |
| **Company** | Shown only with several companies. |
| Description (no label) | Cause, event and consequence. |
| Tab **Assessment**, group **Before controls (inherent)** | The clickable heat map (*The heat map on the form* below), **Likelihood**, **Impact** and **Inherent Level**. |
| Tab **Assessment**, group **After treatment (residual)** | A second heat map, **Residual Likelihood** and **Residual Impact**. |
| Tab **Assessment**, controls (no label) | **Controls in Place**: the controls that already exist. |
| Tab **Treatment**, **Treatment** | *Avoid*, *Reduce*, *Transfer or share* or *Accept*. When you choose *Accept*, a blue note says: "Accepting a risk is signed for: moving it to monitoring opens the signature dialog." |
| Tab **Treatment**, plan (no label) | **Treatment Plan**: how the risk is avoided, reduced or transferred. |
| Tab **Treatment**, tasks list | **Treatment Actions**: tasks in the ISO project, with **Title**, **Assignees**, **Deadline** and **Stage**. |
| Tab **Clauses** | The clauses the risk is evidence for. **Link Clauses** opens the clause picker (Chapter 5). |

The scores are computed: **Inherent Score** is likelihood × impact, **Residual Score** is residual likelihood × residual
impact. They show in the list and on the heat maps.

### The heat map on the form

Each of the two groups on the **Assessment** tab starts with the risk matrix as a grid of buttons: likelihood up the
side, impact along the bottom, each cell coloured by its level and showing its score. Point at a cell to read, for
example, *Likelihood 4 (Likely) × Impact 3 (Moderate) = 12, High*.

- Click a cell to set both values at once: in the inherent grid, **Likelihood** and **Impact**; in the residual grid,
  **Residual Likelihood** and **Residual Impact**.
- The chosen cell shows a check mark. Under the grid you read *Likelihood ↑ · Impact →* and the score with its level.
- The cells cannot be clicked when the risk is locked or you may not edit it.
- Without a **Matrix**, the grid shows "Choose a risk matrix to score the risk on it."

You can also type the numbers into the four fields; they must lie between 1 and the matrix's scale.

![FIG-07-06] caption: Scoring a risk on the heat map: inherent and residual | shoot: Screenshot the Assessment tab of a monitored risk | nav: ISO Compliance ▸ Planning ▸ Risks ▸ Paint cures out of specification on heat days | capture: Both heat maps with the selected cells (3 × 3 and 2 × 2), the score lines, Inherent Level, and the Level badge in the header group | data: Demo risk "Paint cures out of specification on heat days"

### Life cycle

```
Identified ──Assessed──▶ Assessed ──Treat──▶ Treating ──Monitor──▶ Monitoring ──Close──▶ Closed
                         Assessed ──Monitor (treatment chosen, or Accept + signature)──▶ Monitoring
Treating, Monitoring ──Reassess──▶ Assessed
Identified, Assessed ──Close──▶ Closed
Closed ──Reopen (signed)──▶ Assessed
```

| Status | Button (shown when) | What the app checks | What happens |
|---|---|---|---|
| **Identified** | — | — | Every new risk starts here. |
| → **Assessed** | **Assessed** (Identified) | **Likelihood** and **Impact** are filled | — |
| → **Treating** | **Treat** (Assessed, and **Treatment** is not *Accept*) | A treatment other than *Accept* is chosen; a **Treatment Plan** or at least one treatment action exists | — |
| → **Monitoring** | **Monitor** (Assessed or Treating) | A treatment is chosen; no treatment action is still open; residual likelihood and impact are filled, unless the treatment is *Accept* | With treatment *Accept*: the **Sign** dialog opens with the meaning *Accepted risk* (when that meaning is required in the settings) |
| → **Assessed** | **Reassess** (Treating or Monitoring) | — | Back to assessment, for example after a change of circumstances |
| → **Closed** | **Close** (Identified, Assessed or Monitoring) | — | The risk is locked |
| **Closed** → **Assessed** | **Reopen** (Closed) | You are in the **Who May Reopen** group | The **Sign** dialog opens with the meaning *Reopened* |

A task counts as open until it is marked *Done* or *Cancelled* in the Project app.

### Procedure: record and assess a risk

**Purpose.** Add a risk to the register and score it before controls.

**Navigation.** `ISO Compliance ▸ Planning ▸ Risks`

**Before you begin.** You need the **User** role or higher (Top Management cannot create risks). The process and, if
needed, the context issue or interested party exist (Chapter 6).

**Steps**

1. Click **New**.
2. Type the **Risk**, for example *Key supplier fails to deliver*.
3. Choose the **Source**, for example *Process*. For *Context issue*, *Interested party* or *Planned change*, choose the
   record in the field that appears.
4. Choose the **Process** and, if it is not you, the **Owner**.
5. Type the cause, event and consequence in the description box under the header fields.
6. On the **Assessment** tab, in **Before controls (inherent)**, click the cell for the likelihood and impact, for
   example likelihood 4 and impact 4.
7. Type the existing controls in the box under the two heat maps.
8. Type a **Next Review** date.
9. Click **Save**.
10. Click **Assessed**.

**Result.** The risk gets its reference, its **Inherent Score** (16) and its **Level** (*High* on the default matrix), and
moves to **Assessed**. The status change is in the chatter and the audit trail.

### Procedure: treat a risk with actions

**Purpose.** Decide how to reduce, avoid or transfer the risk and follow the actions that do it.

**Navigation.** `ISO Compliance ▸ Planning ▸ Risks ▸ the risk`

**Before you begin.** The risk is **Assessed**. You own the risk or its process, or you are Top Management or Manager.

**Steps**

1. Open the **Treatment** tab.
2. Choose the **Treatment**: *Avoid*, *Reduce* or *Transfer or share*.
3. Type the treatment plan in the box under it.
4. Under the plan, click **Add a line**.
5. In the dialog, click **New**, type the task **Title**, choose the **Assignees** and a **Deadline**, and click
   **Save & Close**. To link a task that already exists, tick it in the dialog and click **Select** instead.
6. Repeat steps 4–5 for each action.
7. Click **Save**.
8. Click **Treat**.

**Result.** The risk moves to **Treating**. The tasks are in the project *ISO Management System* in the Project app,
where the assignees see them and set them to *Done*.

![FIG-07-07] caption: A risk under treatment with its plan and treatment actions | shoot: Screenshot the Treatment tab of a risk in Treating | nav: ISO Compliance ▸ Planning ▸ Risks ▸ Single supplier of castings fails to deliver | capture: Status bar on Treating, the Treatment radio on Reduce, the treatment plan and the Treatment Actions list | data: Demo risk "Single supplier of castings fails to deliver" (add one task first)

### Procedure: score the residual risk and monitor it

**Purpose.** Record the risk left after treatment and move the risk to monitoring.

**Navigation.** `ISO Compliance ▸ Planning ▸ Risks ▸ the risk`

**Before you begin.** The risk is **Assessed** or **Treating**, has a treatment, and every treatment action is *Done* or
*Cancelled*.

**Steps**

1. Open the **Assessment** tab.
2. In **After treatment (residual)**, click the cell for the residual likelihood and impact.
3. Click **Save**.
4. Click **Monitor**.

**Result.** The risk moves to **Monitoring**. **Level** now shows the level of the residual score, and the risk moves to
its residual cell on the matrix heatmap.

### Procedure: accept a risk

**Purpose.** Record the decision to live with a risk instead of treating it. The decision is signed.

**Navigation.** `ISO Compliance ▸ Planning ▸ Risks ▸ the risk`

**Before you begin.** The risk is **Assessed** or **Treating**, and every treatment action is closed. Acceptance is
usually a decision of **Top Management**; the owner and the Manager can also sign it. You know your login and password,
and your authenticator code if your company asks for one (Chapter 22).

**Steps**

1. Open the **Treatment** tab and choose **Accept**. The note about the signature appears.
2. Type why the risk is accepted in the plan box.
3. Click **Save**.
4. Click **Monitor**. The **Sign** dialog opens with **Meaning** *Accepted risk*, the **New Status** *Monitoring* and,
   under **You Sign These Values**, the reference, likelihood, impact, residual likelihood, residual impact and treatment.
5. Type the **Reason**.
6. Type your **Login** and **Password** (and **Authenticator Code** when shown).
7. Click **Sign**.

**Result.** The risk moves to **Monitoring**. The **Signatures** smart button appears. A residual score is not needed for
an accepted risk.

> [!IMPORTANT] When *Accepted risk* is not ticked in **Signature Required For** in the settings (Chapter 4), **Monitor**
> moves the risk without a signature.

![FIG-07-08] caption: Signing the acceptance of a risk | shoot: Screenshot the Sign dialog | nav: ISO Compliance ▸ Planning ▸ Risks ▸ Weld defects reach customers ▸ Treatment: Accept ▸ Monitor | capture: Record, Meaning Accepted risk, New Status, You Sign These Values, Reason, Login, Password | data: Demo risk "Weld defects reach customers" (Assessed)

### Procedure: reassess, close and reopen a risk

**Purpose.** Send a risk back to assessment, take it off the register, or correct a closed risk.

**Navigation.** `ISO Compliance ▸ Planning ▸ Risks ▸ the risk`

**Before you begin.** To reassess or close: you may edit the risk. To reopen: you are in the **Who May Reopen** group.

**Steps**

1. To reassess a risk in **Treating** or **Monitoring**, click **Reassess**. Change the scores or the treatment and move
   it on again.
2. To close a risk in **Identified**, **Assessed** or **Monitoring**, click **Close**.
3. To reopen a **Closed** risk, click **Reopen**, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** **Reassess** puts the risk back in **Assessed**. **Close** locks the risk: every field becomes read-only
except the clause links. **Reopen** moves it back to **Assessed** with a *Reopened* signature.

> [!WARNING] A closed risk cannot be edited, archived or deleted until it is reopened, and reopening is signed and
> recorded in the audit trail. Close a risk only when it no longer applies.

### Risk actions with an effectiveness check

The **Actions** smart button opens the corrective actions linked to the risk. Clicking **New** there creates an action of
type *Risk action* for this risk, with its title, process and company filled. Unlike a treatment task, such an action has
an effectiveness check (ISO 9001 clause 6.1.2 b). Chapter 12 describes it. The demo risk *Single supplier of castings
fails to deliver* has one: *Qualify a second casting supplier*.

### Review reminders

When a risk has a **Next Review** date, the daily scheduled action *ISO: Review Reminders* gives the **Owner** an activity
*ISO: Review*, "Review *reference and title*", due on that date, from seven days before it. The owner gets one such
activity at a time. After the review, mark the activity done and type the next **Next Review** date. The **Review Due**
filter lists the risks whose date has come.

### Rules and messages

When a score is out of the matrix's scale:

> *Field* goes from 1 to *scale*.

When **Assessed** is pressed without both scores:

> Score the likelihood and impact before assessing *risk*.

When **Treat** is pressed without a treatment, or with *Accept*:

> Choose how the risk is treated; an accepted risk goes straight to monitoring.

When **Treat** is pressed without a plan and without actions:

> Describe the treatment plan or add treatment actions.

When **Monitor** is pressed without a treatment:

> Choose a treatment before monitoring the risk.

When **Monitor** is pressed with open tasks:

> *count* treatment actions are still open.

When **Monitor** is pressed without a residual score and the treatment is not *Accept*:

> Score the residual risk after treatment.

The general workflow messages of section 7.7 also apply.

## 7.4 Opportunities

### What they are for

Clause 6.1 asks you to address opportunities as well as risks. The app keeps them apart from risks, with their own rating,
decision and outcome: you rate the benefit and the feasibility, decide whether to pursue, defer or reject the
opportunity, and record what it brought.

`ISO Compliance ▸ Planning ▸ Opportunities` opens with the **Open** filter (realised and rejected opportunities hidden),
highest priority first. The list shows **Reference**, **Opportunity**, **Process**, **Benefit**, **Feasibility**,
**Priority**, **Owner** and **Status**. The Kanban view has one column per status. Filters: **My Opportunities**,
**Open**; group by **Status** or **Process**.

![FIG-07-09] caption: The opportunities, highest priority first | shoot: Screenshot the Opportunities list | nav: ISO Compliance ▸ Planning ▸ Opportunities | capture: Benefit, Feasibility, Priority and Status columns | data: Demo opportunities "Offer frame repair services to existing customers" and "Solar panels on the workshop roof"

### What the form holds

| Field | Meaning |
|---|---|
| Smart button **Actions** | Improvement actions linked to the opportunity; **New** there creates one of type *Improvement* (Chapter 12). |
| **Reference** | Given on save: *OPP/year/number*. |
| **Opportunity** | A short title. Required. |
| **Context Issue** | The issue the opportunity comes from (Chapter 6). |
| **Process** | Its owner may edit the opportunity. |
| **Owner** | Default: you. |
| **Benefit** | *1 - Very low* to *5 - Very high*. |
| **Feasibility** | *1 - Very low* to *5 - Very high*. |
| **Priority** | Benefit × feasibility, 1 to 25. Read-only. |
| **Next Review** | The owner gets a review activity a week before, as for risks (*Review reminders* in section 7.3). |
| **Company** | Shown only with several companies. |
| Description (no label) | The opportunity and what it would bring. |
| Tab **Decision and Actions** | **Decision Reason** (why it is pursued, deferred or rejected) and the **Actions** tasks list (**Title**, **Assignees**, **Deadline**, **Stage**), in the ISO project. |
| Tab **Outcome** | **Realised Outcome**: what was achieved. |
| Tab **Clauses** | Clause links (Chapter 5). |

![FIG-07-10] caption: An evaluated opportunity | shoot: Screenshot the opportunity form | nav: ISO Compliance ▸ Planning ▸ Opportunities ▸ Offer frame repair services to existing customers | capture: Header buttons Pursue, Defer, Reject; Benefit 4, Feasibility 3, Priority 12; the Decision and Actions tab | data: Demo opportunity "Offer frame repair services to existing customers"

### Life cycle

```
Identified ──Evaluated──▶ Evaluated ──Pursue──▶ Pursuing ──Realised──▶ Realised
                          Evaluated ──Defer──▶ Deferred ──Evaluated──▶ Evaluated
Identified, Evaluated, Deferred, Pursuing ──Reject──▶ Rejected
Realised, Rejected ──Reopen (signed)──▶ Evaluated
```

| Status | Button (shown when) | What the app checks |
|---|---|---|
| **Identified** | — | Every new opportunity starts here. |
| → **Evaluated** | **Evaluated** (Identified or Deferred) | **Benefit** and **Feasibility** are filled |
| → **Pursuing** | **Pursue** (Evaluated) | — |
| → **Deferred** | **Defer** (Evaluated) | A **Decision Reason** is typed |
| → **Realised** | **Realised** (Pursuing) | A **Realised Outcome** is typed; no action task is still open. The opportunity is locked. |
| → **Rejected** | **Reject** (any status but Realised and Rejected) | A **Decision Reason** is typed. The opportunity is locked. |
| **Realised** or **Rejected** → **Evaluated** | **Reopen** | **Who May Reopen** group; the **Sign** dialog opens with *Reopened* |

The status bar shows **Identified**, **Evaluated**, **Pursuing** and **Realised**; **Deferred** and **Rejected** appear
only when the opportunity is in them.

### Procedure: evaluate and pursue an opportunity

**Purpose.** Rate an opportunity and decide to act on it.

**Navigation.** `ISO Compliance ▸ Planning ▸ Opportunities`

**Before you begin.** You need the **User** role or higher; to change an existing opportunity you own it or its process,
or you are Manager.

**Steps**

1. Click **New** and type the **Opportunity**.
2. Choose the **Context Issue** and **Process** if they apply.
3. Choose the **Benefit** and **Feasibility**.
4. Click **Save**, then **Evaluated**.
5. On the **Decision and Actions** tab, type the **Decision Reason**.
6. Click **Add a line** and add the action tasks, as for risk treatment actions (section 7.3, *Procedure: treat a risk with actions*, steps 4–6).
7. Click **Save**, then **Pursue**.

**Result.** The opportunity is **Pursuing**, with its tasks in the ISO project.

### Procedure: defer, reject or realise an opportunity

**Purpose.** Record the decision or the result.

**Navigation.** `ISO Compliance ▸ Planning ▸ Opportunities ▸ the opportunity`

**Before you begin.** As in *Procedure: evaluate and pursue an opportunity*.

**Steps**

1. To defer or reject: type the **Decision Reason** on the **Decision and Actions** tab, click **Save**, then **Defer**
   or **Reject**.
2. To realise: make sure every action task is *Done* or *Cancelled*, type the **Realised Outcome** on the **Outcome**
   tab, click **Save**, then **Realised**.
3. To take up a deferred opportunity again, click **Evaluated**.

**Result.** A deferred opportunity stays open. A realised or rejected one is locked and drops out of the **Open** filter
and the register; only a signed **Reopen** brings it back to **Evaluated**.

### Rules and messages

> Rate the benefit and feasibility first.

> Say why the opportunity is deferred.

> Say why the opportunity is rejected.

> Describe the outcome that was realised.

> Some actions are still open.

## 7.5 Objectives

### What they are for

An objective is a measurable target with a deadline and a plan, as clause 6.2 of all three standards asks: what will be
done, what resources are needed, who is responsible, when it will be completed and how the results are evaluated
(clause 6.2.2). You record measurements by hand, or link an approved KPI that measures the objective once per period.

`ISO Compliance ▸ Planning ▸ Objectives` lists **Objective**, **Kind**, **Process**, **Target**, **Last Value**, **Unit**,
**Progress** (a bar), **To**, **Owner** and **Status**, ending soonest first. Filters: **My Objectives** and
**In Progress**; group by **Kind** or **Process**.

![FIG-07-11] caption: Objectives with their progress | shoot: Screenshot the Objectives list | nav: ISO Compliance ▸ Planning ▸ Objectives | capture: Target, Last Value, Unit, Progress bars, To and Status | data: Demo objectives "On-time delivery at 95 %" and "No more than 5 customer complaints per quarter"

### What the form holds

| Field | Meaning |
|---|---|
| **Objective** | What is to be achieved, for example *On-time delivery at 98 %*. Required. |
| **Kind** | *Quality* (default), *Environmental* or *Occupational health and safety*. |
| **Policy** | The policy the objective is consistent with (Chapter 6). |
| **Process** | The process it belongs to. |
| **Owner** | Default: you. |
| **Target** and unit | The target value, and the unit next to it, for example *%*, *days*, *complaints per 1,000 orders*. |
| **Baseline** | The value at the start. Used for the progress. |
| **Direction** | *Higher is better* (default) or *Lower is better*. |
| **Measured By KPI** | A KPI of Chapter 19. Once the KPI is approved, it adds a measurement for each finished period (*Measurements from a KPI* below). |
| **Period** | From (default today) → To, the date by which the objective is reached. |
| **Company** | Shown only with several companies. |
| **Last Value**, **Last Measured** | The value and date of the latest measurement. Read-only. |
| **Progress (%)** | How far the last value has moved from the baseline toward the target, from 0 to 100. Read-only. |
| **On Target** | Ticked when the last value meets the target in the chosen direction. Read-only. |
| Tab **Plan (6.2.2)** | One line per action: **What Will Be Done**, **Resources**, **Who**, **When**, **How Results Are Evaluated**, **Done**. |
| Tab **Measurements** | One line per measurement: **Date**, **Value**, **Note**. New lines are added at the top. |
| Tab **Clauses** | Clause links (Chapter 5). |

Progress example: baseline 88, target 95, last value 93.5 gives 78.6 %. With *Lower is better*, baseline 9, target 5 and
last value 7 gives 50 %. When target and baseline are equal, progress is 100 % on target and 0 % otherwise.

![FIG-07-12] caption: An objective with its plan and measurements | shoot: Screenshot the objective form | nav: ISO Compliance ▸ Planning ▸ Objectives ▸ On-time delivery at 95 % | capture: Target and unit, Baseline, Direction, Period, Last Value, Progress bar, On Target; the Plan (6.2.2) tab | data: Demo objective "On-time delivery at 95 %" (In Progress, measurements 91 and 93.5)

### Life cycle

| Status | Button (shown when) | What the app checks |
|---|---|---|
| **Draft** | — | Every new objective starts here. |
| → **In Progress** | **Start** (Draft) | The **To** date is set; the plan has at least one line |
| → **Achieved** | **Achieved** (In Progress) | The last measurement meets the target (**On Target** ticked). Locks the objective. |
| → **Missed** | **Missed** (In Progress) | At least one measurement exists. Locks the objective. |
| → **Cancelled** | **Cancel** (Draft or In Progress) | — Locks the objective. |
| **Achieved**, **Missed** or **Cancelled** → **In Progress** | **Reopen** | **Who May Reopen** group; the **Sign** dialog opens with *Reopened* |

The app never closes an objective by itself: at the end of the period the owner presses **Achieved** or **Missed**.

### Procedure: set an objective and start it

**Purpose.** Create a measurable objective with its plan.

**Navigation.** `ISO Compliance ▸ Planning ▸ Objectives`

**Before you begin.** You need the **Process Owner** role or higher. Users can read objectives but not create them.

**Steps**

1. Click **New**.
2. Type the **Objective**, for example *On-time delivery at 98 %*.
3. Choose the **Kind**, the **Policy**, the **Process** and the **Owner**.
4. Type the **Target** and the unit next to it, the **Baseline**, and choose the **Direction**.
5. Optionally choose the KPI in **Measured By KPI**.
6. Type the **Period**: the start date and the end date.
7. On the **Plan (6.2.2)** tab, click **Add a line** and fill **What Will Be Done**, **Resources**, **Who**, **When** and
   **How Results Are Evaluated**. Add a line per action.
8. Click **Save**.
9. Click **Start**.

**Result.** The objective is **In Progress**.

### Procedure: record a measurement and close the objective

**Purpose.** Follow the objective and record its result.

**Navigation.** `ISO Compliance ▸ Planning ▸ Objectives ▸ the objective`

**Before you begin.** You need the **Process Owner** role or higher. The objective is **In Progress**.

**Steps**

1. Open the **Measurements** tab and click **Add a line**.
2. Type the **Date**, the **Value** and, if useful, a **Note**.
3. Tick **Done** on the plan lines that are finished.
4. Click **Save**. **Last Value**, **Progress (%)** and **On Target** update.
5. At the end of the period, click **Achieved** when the target is met, or **Missed** when it is not.

**Result.** The objective is locked in **Achieved** or **Missed**, with its plan and measurements as evidence.

### Measurements from a KPI

The daily scheduled action *ISO: Objective Measurements* looks at every objective **In Progress** whose **Measured By KPI**
is approved (Chapter 19). For each finished KPI period that ends on or after the objective's start date, it adds one
measurement dated on the last day of the period, with the KPI's value and the note "Measured by KPI *code*". A KPI adds
only one measurement per objective and period. A KPI that is not approved adds nothing. The connections with Survey
and ESG add ready-made KPIs you can link here (Chapters 23 and 24).

### Rules and messages

> Set the date by which the objective is reached.

> Plan how the objective is reached (clause 6.2.2) before starting.

> The last measurement does not meet the target yet.

> Record the final measurement first.

> A KPI measures an objective once per period.

## 7.6 Changes

### What they are for

ISO 9001 clause 6.3 asks that changes to the management system are carried out in a planned way. A change request
records why and what changes, assesses its impact area by area, is approved by signature, is implemented through tasks
and is verified afterwards: did it achieve its purpose without side effects? The same record serves as management of
change for ISO 45001 clause 8.1.3.

`ISO Compliance ▸ Planning ▸ Changes` opens with the **Open** filter (closed and rejected changes hidden). The list shows
**Reference**, **Change**, **Type**, **Planned For**, **Owner** and **Status**; the Kanban view has one column per
status. Filters: **My Changes**, **Open**, **Waiting Approval**; group by **Status** or **Type**.

![FIG-07-13] caption: Planned changes by status | shoot: Screenshot the Changes Kanban view | nav: ISO Compliance ▸ Planning ▸ Changes ▸ Kanban | capture: The Assessing Impact column with its card | data: Demo change "Move final inspection to the new assembly line"

### What the form holds

| Field | Meaning |
|---|---|
| Smart button **Signatures** | Shown once the change has been signed. |
| **Reference** | Given on save: *CR/year/number*. |
| **Change** | A short title, for example *Move final inspection to the new line*. Required. |
| **Type** | *Process* (default), *Product or service*, *Organisation or people*, *Infrastructure or equipment*, *Supplier*, *Legal or customer requirement*, *Management system* or *Other*. |
| **Owner** | Default: you. |
| **Affected Processes** | The processes the change touches. |
| **Planned For** | The planned date. |
| **Implemented On** | The date the change was carried out. Needed before verification. |
| **Signature** | *Signature valid* or *Signature broken*, shown once the change is signed. It turns broken when **Change**, **Type**, **Why**, **What Changes** or **Planned For** are edited after the signature. |
| **Company** | Shown only with several companies. |
| **Why** | Why the change is needed. |
| **What Changes** | What exactly changes. |
| Tab **Impact Assessment** | One line per area: **Area**, **Impact**, **Required Action**, **Assessed**. Read-only from **Implementing** on. |
| Tab **Risks** | Risks raised by the change: **Reference**, **Risk**, **Level**, **Status**. A risk added here gets the source *Planned change* and this change. |
| Tab **Documents** | **Documents Affected**, and the document versions that cite this change (shown when there are any, Chapter 8). |
| Tab **Implementation** | **Implementation Tasks**, in the ISO project. |
| Tab **Verification** | **Verification Result**: did the change achieve its purpose without side effects? Stays editable after closing. |
| Tab **Clauses** | Clause links (Chapter 5). |

The areas offered are *Risks and opportunities*, *Documents*, *Competence and training*, *Customers*, *Suppliers*,
*Legal and other requirements*, *Resources and infrastructure*, *Environment*, *Health and safety* and *Other*.

![FIG-07-14] caption: The impact assessment of a planned change | shoot: Screenshot the Impact Assessment tab | nav: ISO Compliance ▸ Planning ▸ Changes ▸ Move final inspection to the new assembly line | capture: Header buttons Submit for Approval and Reject; the six impact lines with Documents assessed | data: Demo change "Move final inspection to the new assembly line" (Assessing Impact)

### Life cycle

| Status | Button (shown when) | What the app checks | What happens |
|---|---|---|---|
| **Draft** | — | — | Every new change starts here. |
| → **Assessing Impact** | **Assess Impact** (Draft) | **Why** and **What Changes** are filled | When the change has no impact lines yet, six are added: *Risks and opportunities*, *Documents*, *Competence and training*, *Customers*, *Suppliers*, *Legal and other requirements* |
| → **Waiting Approval** | **Submit for Approval** (Assessing Impact) | There is at least one impact line and every line is ticked **Assessed** | — |
| → **Implementing** | **Approve** (Waiting Approval) | — | The **Sign** dialog opens with the meaning *Approved* (when required in the settings). The impact assessment is frozen. |
| → **Verifying** | **Implemented** (Implementing) | No implementation task is open; **Implemented On** is set | — |
| → **Closed** | **Close** (Verifying) | A **Verification Result** is typed | The **Sign** dialog opens with the meaning *Closed* (when required). The change is locked. |
| → **Rejected** | **Reject** (Draft, Assessing Impact or Waiting Approval) | — | The change is locked. |
| **Closed** → **Verifying** | **Reopen** (Closed only) | **Who May Reopen** group | The **Sign** dialog opens with *Reopened* |

The workflow also allows **Waiting Approval** → **Assessing Impact** and **Verifying** → **Implementing**; the form has
no button for these two moves.

### Procedure: request a change and assess its impact

**Purpose.** Record a planned change and assess what it affects.

**Navigation.** `ISO Compliance ▸ Planning ▸ Changes`

**Before you begin.** You need the **User** role or higher.

**Steps**

1. Click **New**.
2. Type the **Change**, choose the **Type**, the **Owner** and the **Affected Processes**, and type **Planned For**.
3. Type **Why** and **What Changes**.
4. Click **Save**, then **Assess Impact**. Six impact lines appear.
5. On each line of the **Impact Assessment** tab, type the **Impact** (type *none* when there is none), the
   **Required Action** if any, and tick **Assessed**. Use **Add a line** for other areas.
6. On the **Risks** tab, click **Add a line**: select a risk not yet linked to a change, or click **New** to record a risk the change creates and fill it as in section 7.3, *Procedure: record and assess a risk*.
7. On the **Documents** tab, choose the **Documents Affected**.
8. Click **Save**, then **Submit for Approval**.

**Result.** The change is **Waiting Approval** and shows under the **Waiting Approval** filter.

### Procedure: approve a change

**Purpose.** Authorise the change with a signature.

**Navigation.** `ISO Compliance ▸ Planning ▸ Changes`, filter **Waiting Approval**

**Before you begin.** You are **Top Management** or **Manager** (the owner of the change can also approve it). You know
your login and password.

**Steps**

1. Open the change and read the impact assessment.
2. Click **Approve**. The **Sign** dialog opens with **Meaning** *Approved*, **New Status** *Implementing* and the
   signed values: change, type, why, what changes and planned date.
3. Type the **Reason**, your **Login** and **Password** (and **Authenticator Code** when shown).
4. Click **Sign**.

**Result.** The change is **Implementing**; **Signature** shows *Signature valid* and the **Signatures** smart button
appears. The impact assessment can no longer be changed.

> [!WARNING] Editing the change's title, type, why, what changes or planned date after approval breaks the signature:
> **Signature** turns to *Signature broken*. Settle these fields before you submit for approval.

### Procedure: implement, verify and close a change

**Purpose.** Carry the change out and confirm it worked.

**Navigation.** `ISO Compliance ▸ Planning ▸ Changes ▸ the change`

**Before you begin.** The change is **Implementing**. You may edit it.

**Steps**

1. On the **Implementation** tab, click **Add a line** and add the tasks, as for risk treatment actions (section 7.3, *Procedure: treat a risk with actions*,
   steps 4–6).
2. When every task is *Done* or *Cancelled*, type **Implemented On**.
3. Click **Save**, then **Implemented**.
4. After a suitable time, type the **Verification Result** on the **Verification** tab and click **Save**.
5. Click **Close**, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** The change is **Closed** and locked, with a *Closed* signature. The **Verification Result** can still be
completed.

### Procedure: reject a change

**Purpose.** Stop a change that will not go ahead.

**Navigation.** `ISO Compliance ▸ Planning ▸ Changes ▸ the change`

**Before you begin.** The change is **Draft**, **Assessing Impact** or **Waiting Approval**.

**Steps**

1. Write the reason in the chatter with **Log note**.
2. Click **Reject**.

**Result.** The change is **Rejected** and locked. A rejected change cannot be reopened: the form has no **Reopen**
button for it.

### Rules and messages

When **Assess Impact** is pressed without both texts:

> Describe what changes and why before assessing the impact.

When **Submit for Approval** is pressed with lines not ticked **Assessed** (or with no line at all, *none listed*):

> Assess every impact area first: *areas*.

When an impact line is ticked **Assessed** without an impact text:

> Describe the impact on *area* ("none" is an answer).

When an impact line is changed after approval:

> The impact assessment is fixed once the change is approved.

When **Implemented** is pressed with open tasks:

> Some implementation tasks are still open.

When **Implemented** is pressed without **Implemented On**:

> Record when the change was implemented.

When **Close** is pressed without a verification result:

> Record the verification result before closing.

## 7.7 Messages common to all four records

When a status change is not allowed from the current status (for example a Kanban drag to a status out of order):

> *record* cannot go from *status* to *status*.

When a status that needs a signature is reached by a Kanban drag or an import instead of the button:

> Moving *record* to *status* needs a signature.

When an import or another program changes the status together with other fields:

> Change the status on its own, then edit the other fields.

When you delete a record that has left its first status:

> Only records still in their first status can be deleted. Archive the others instead.

When you change, or archive, a locked record:

> *record* is locked. Reopen it to change: *fields*

When you delete a locked record:

> Locked records cannot be deleted.

In the **Sign** dialog, when the reason is empty, when you are not in the **Who May Reopen** group, and when the login or
password is wrong:

> Give the reason for your signature.

> You are not allowed to reopen records.

> Wrong login, password or code. Nothing was signed.

Chapter 22 lists the other signature messages, such as the lockout after repeated failures.

{{PART|IV|Support|Controlled documents, competence and training, measuring equipment and calibration.}}

# 8 Controlled documents

Controlled documents are the documented information that ISO 9001 clause 7.5 asks you to create, control and keep: the
quality manual, procedures, work instructions, forms, policies, and the external documents you rely on. ISO 14001 and
ISO 45001 ask for the same in their clause 7.5. The app gives each document a number, sends each new revision through
review and electronic approval, puts it in force on its effective date, asks the people who must know it to confirm they
read it, and keeps every earlier revision with its signatures. Records past their retention period are listed for a
signed decision; nothing is deleted on its own.

## 8.1 How document control works

A **document** is the register entry: number, title, owner, readers. Its content lives in **versions** (revisions). Only
one version of a document is in force at a time: the **Effective** one.

```
Document type  ──  gives the number prefix, the approval route, the review period, "must be read"
     │
Document  QP-PUR-001 "Purchasing and supplier approval"
     ├── Rev. 1   Effective ──(Rev. 2 becomes effective)──▶ Superseded
     └── Rev. 2   Draft ▶ In Review ▶ In Approval ▶ Approved ▶ Effective
                          (reviewer     (each step of the
                           signs)        route signs)
```

| Object | Where | What it is |
|---|---|---|
| Document type | `ISO Compliance ▸ Configuration ▸ Document Types` | Manual, Procedure, Work Instruction…: number prefix, approval route, review period, retention, whether readers must confirm |
| Approval route | `ISO Compliance ▸ Configuration ▸ Approval Routes` | Who approves versions of a type: steps, one after the other or all at once |
| Approval delegation | `ISO Compliance ▸ Configuration ▸ Approval Delegations` | A colleague who approves in your place while you are away |
| Document | `ISO Compliance ▸ Resources ▸ Documents` | The register entry |
| Version | `ISO Compliance ▸ Resources ▸ Versions in Progress`, or from the document | One revision with its content, review, approvals and read confirmations |
| Read confirmation | `ISO Compliance ▸ Resources ▸ My Reading` | One reader's "I have read it" for one effective version |
| Controlled copy | Tab **Controlled Copies** on the document | A numbered paper copy: who holds which revision |
| Retention rule | `ISO Compliance ▸ Configuration ▸ Retention Rules` | How long a kind of ISO record is kept |
| Disposal request | `ISO Compliance ▸ Resources ▸ Disposal Requests` | A signed decision to archive or delete records past retention |

### Who may do what

| Task | Role needed (as shown on the user form) |
|---|---|
| Read the register and the effective versions; confirm reading | **Reader** and every role above it |
| See **Versions in Progress** and every version in any status | **User** or higher |
| Edit a draft version, send it for review, send it back to draft, make an approved version effective, make an effective version obsolete | **User** or higher |
| Pass the review (**Review OK**) | Only the reviewer named on the version (who needs the **User** role at least) |
| Approve a version | Whoever the open approval step names: the approver, a member of the step's group, or the approver's delegate. Any role, also **Reader** or **Top Management**. Never the author. |
| Start a new version (**New Version**) | **Process Owner** for documents they own; **Document Controller**, **Manager**, **Administrator** for every document |
| Create documents, document types, approval routes, controlled copies; import documents | **Document Controller** (also **Manager** and **Administrator**, who include it) |
| Delete a document, delete a draft version | **Manager** |
| Enter an approval delegation for anyone | **Manager** |
| Read retention rules, request a disposal | **Manager** |
| Create and change retention rules; approve and carry out a disposal | **Administrator** |

> [!NOTE] The **Configuration** menu shows only to **Manager** and **Administrator**. A **Document Controller** who is not a
> Manager has the rights to manage document types and routes but does not see the menu; give such users the **Manager**
> role or let a Manager do the configuration.

> [!NOTE] A **Reader** sees only the effective version of each document, plus the versions waiting for their approval.
> The other versions do not appear in the document's **Versions** tab for them.

## 8.2 Document types

A document type decides how documents of that kind are numbered, who approves them, how often they are reviewed and
whether their readers must confirm each new revision. The app creates six types for every company:

| Type | Prefix | Readers Must Acknowledge | External | Approval route |
|---|---|---|---|---|
| Manual | QM | Yes | No | Standard approval |
| Procedure | QP | Yes | No | Standard approval |
| Work Instruction | WI | Yes | No | Standard approval |
| Form | F | No | No | Standard approval |
| Policy | POL | Yes | No | Standard approval |
| External Document | EXT | No | Yes | — |

All six start with a review every 24 months and 10 years of retention.

Open `ISO Compliance ▸ Configuration ▸ Document Types`. The list is edited in place: there is no separate
form.

| Column | Meaning |
|---|---|
| (handle) | Drag to change the order in which types are offered. |
| **Type** | The name, for example *Procedure*. Required. Translatable. |
| **Prefix** | The start of every number of this type, for example *QP* in *QP-PUR-004*. Required; unique per company. |
| **Approval Route** | The route versions of this type follow (section 8.3). Hidden for external types, which are not approved here. |
| **Review (Months)** | **Review Every (Months)**: when a version becomes effective, the document's **Next Review** is set this many months ahead. 0: no review date. |
| **Keep (Years)** | **Keep Obsolete Versions (Years)**: shown on the document as information. The actual keeping and disposal follow the retention rules (section 8.20). |
| **Must Be Read** | **Readers Must Acknowledge**: when a version becomes effective, every reader of the document gets a read confirmation to give (section 8.12). |
| **Change Request** | **Needs a Change Request**: a version can pass its review only when it is linked to an approved change request (Chapter 7). |
| **External** | **External Documents**: standards, customer specifications, laws. Registered by edition and made effective without review or approval (section 8.15). |
| **Company** | Optional column, multi-company only. |

When a connection is installed, this list gets one more column: **Approve with Odoo Sign** (Sign), **Publish in
Knowledge** (Knowledge) or **Folder in Documents** (Documents). See Chapter 24.

![FIG-08-01] caption: The document types with their prefixes, routes and review periods | shoot: Screenshot the Document Types list | nav: ISO Compliance ▸ Configuration ▸ Document Types | capture: All columns from Type to External for the six types | data: The six default types of the demo company

### Numbering

A document gets its number when it is first saved:

```
<Prefix>-<Process code>-<Number>      QP-PUR-004   (the document has a process with a code)
<Prefix>-<Number>                     F-001        (no process, or a process without code)
```

The number runs per type, three digits, without gaps: *QP-PUR-004* is the fourth procedure of the company, whatever the
process of the other three. The process code comes from `ISO Compliance ▸ Planning ▸ Processes` (Chapter 6). Once the number
is given, the document's **Type** and **Process** can no longer be changed. Changing a type's prefix later does not
renumber existing documents.

### Procedure: create a document type

**Purpose.** Add a kind of document, for example *Specification* with prefix *SPEC*.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Document Types`

**Before you begin.** You need **Document Controller** and **Manager** (to see the menu). For an internal type, the
approval route must exist (section 8.3).

**Steps**

1. Click **New**. An empty line opens at the bottom.
2. Type the **Type**, for example *Specification*.
3. Type the **Prefix**, for example *SPEC*.
4. Choose the **Approval Route**.
5. Type the **Review (Months)** and **Keep (Years)**.
6. Tick **Must Be Read** if the readers must confirm each revision.
7. Tick **Change Request** if every revision needs an approved change request.
8. Tick **External** only for documents from outside (standards, customer documents, laws).
9. Click **Save**.

**Result.** The type is offered on new documents. Its numbering starts at 001.

> [!NOTE] Archive a type you no longer use (select it, **Actions ▸ Archive**). Only an **Administrator** can delete a
> type.

### Rules

| Message | Cause |
|---|---|
| "Review and retention periods cannot be negative." | **Review (Months)** or **Keep (Years)** below 0 |
| "Document prefixes are unique per company." | Another type of the company already uses the prefix |

## 8.3 Approval routes

An approval route says who must approve a version before it can be effective. Each route has one or more steps; a step is
approved either by one named person or by members of a group. The routes serve ISO 9001 clause 7.5.2 c (review and
approval for suitability and adequacy).

The app creates the route **Standard approval** with one step, **ISO Manager**: any one member of the **Manager** role.

Open `ISO Compliance ▸ Configuration ▸ Approval Routes`, then a route.

| Field | Meaning |
|---|---|
| **Route** | The name, for example *Procedures: process owner, then quality manager*. Required. |
| **Mode** | *One step after the other*: a step opens only when every step above it is approved. *All steps at the same time*: every step is open at once. |
| **Company** | Multi-company only. |
| **Steps** | The steps, in order (drag the handle). |
| Steps: **Step** | The step's name, shown to the approver, for example *Quality manager*. Required. |
| Steps: **Approver** | One named internal user. |
| Steps: **Any Member Of** | A user group, for example *Top Management*. Any member may approve. |
| Steps: **Approvals Needed** | For a group: how many different members must approve ("2 of 3"). For a named approver: always 1. |

Fill either **Approver** or **Any Member Of** on each step, never both.

> [!NOTE] In *One step after the other*, steps with the same sequence open together. Steps are copied onto a version when
> it enters approval: changing a route later affects only versions that enter approval afterwards.

![FIG-08-02] caption: An approval route with its steps | shoot: Screenshot the approval route form | nav: ISO Compliance ▸ Configuration ▸ Approval Routes ▸ Standard approval | capture: Route name, Mode radio buttons, the Steps list with Step, Approver, Any Member Of, Approvals Needed | data: The default route "Standard approval" with its step "ISO Manager"

### Procedure: create an approval route

**Purpose.** Define who approves a kind of document, for example the process owner and then the quality manager.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Approval Routes`

**Before you begin.** You need **Document Controller** and **Manager**. The named approvers must be internal users.

**Steps**

1. Click **New**.
2. Type the **Route** name.
3. Choose the **Mode**.
4. Under the steps, click **Add a line**.
5. Type the **Step** name, for example *Process owner*.
6. Choose the **Approver**, or choose a group in **Any Member Of** and type **Approvals Needed**.
7. Repeat steps 4 to 6 for each further step. Drag the lines into order.
8. Click **Save**.
9. Open `ISO Compliance ▸ Configuration ▸ Document Types` and choose the route in **Approval Route** on the
   types that should use it. Click **Save**.

**Result.** The next version of those types that passes its review gets one approval line per step.

### Rules

| Message | Cause |
|---|---|
| "Step *step*: choose either one approver or a group." | A step has both an approver and a group, or neither |
| "Step *step*: a single approver approves once; a group needs at least one." | **Approvals Needed** is not 1 for a named approver, or below 1 for a group |

## 8.4 Approval delegations

While an approver is away, a delegate may approve in their place. The delegate signs with their own name; the approval
line shows who actually approved.

Open `ISO Compliance ▸ Configuration ▸ Approval Delegations`. The list is edited in place. Each row shows as
*Approver → Delegate*.

| Column | Meaning |
|---|---|
| **Approver** | The person who is away. Defaults to you. |
| **Delegate** | The internal user who approves in their place. |
| **From** | First day of the delegation. Defaults to today. |
| **To** | Last day of the delegation, included. Required. |
| **Reason** | Free text, for example *Summer holiday*. |

| How it works | |
|---|---|
| What the delegate may approve | Steps that name the approver as **Approver**, from **From** to **To**. Not group steps: group members cover each other already. |
| Whom the activity goes to | The approval activity still goes to the approver, not to the delegate. The delegate finds the version under `ISO Compliance ▸ Resources ▸ Versions in Progress` with the **In Approval** filter. |
| What is recorded | Changes of approver, delegate and dates are tracked in the chatter and written to the audit trail (Chapter 22). |

![FIG-08-03] caption: An approval delegation for a holiday | shoot: Screenshot the Approval Delegations list | nav: ISO Compliance ▸ Configuration ▸ Approval Delegations | capture: Approver, Delegate, From, To, Reason | data: Mitchell Admin → Marc Demo, "Summer holiday"

### Procedure: delegate your approvals

**Purpose.** Let a colleague approve documents in your place for a period.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Approval Delegations`

**Before you begin.** **Manager** enters delegations for anyone. The delegate needs the **User** role at least, so that
they can open the versions to approve.

**Steps**

1. Click **New**.
2. Choose the **Approver**.
3. Choose the **Delegate**.
4. Set **From** and **To**.
5. Type the **Reason**.
6. Click **Save**.

**Result.** From the first day, the delegate sees **Approve** on versions waiting for a step that names the approver.

> [!IMPORTANT] A delegate who holds only the **Reader** role cannot open a version that names someone else as approver,
> so they cannot sign. Give delegates the **User** role or higher.

### Rules

| Message | Cause |
|---|---|
| "Nobody can delegate to themselves." | **Approver** and **Delegate** are the same person |
| "The delegation ends before it starts." | **To** is before **From** |

## 8.5 The document register

Open `ISO Compliance ▸ Resources ▸ Documents`. The list shows **Number**, **Title**, **Type**, **Process**, **Revision**,
**Effective Since**, **Next Review**, **Owner** and **Status**. Obsolete documents are greyed.

| Filter | Shows |
|---|---|
| **Effective** | Documents with a version in force |
| **Not Yet Effective** | Documents without an effective version (only drafts so far) |
| **Review Due** | Documents whose **Next Review** is today or past |
| **My Documents** | Documents you own |
| **External** | Documents of an external type |
| **Archived** | Archived documents |

Group by **Type** or **Process**. Search by number, title, process or owner.

![FIG-08-04] caption: The document register | shoot: Screenshot the Documents list | nav: ISO Compliance ▸ Resources ▸ Documents | capture: All columns, the Status badges, the filter panel open | data: Demo company: Quality Manual, Purchasing and supplier approval, Welding of frames, Final inspection, Inspection and calibration record, two external documents

### The document form

The header holds **New Version**, **Open Effective Version** (when a version is effective), **Change History** (print)
and the status bar: **Not yet effective**, **Effective**, and **Obsolete** when it applies.

| Status | Meaning |
|---|---|
| **Not yet effective** | No version is effective. Usually a new document whose first version is still in progress. |
| **Effective** | One version is in force. |
| **Obsolete** | The latest version was made obsolete: the document is withdrawn. |

Smart buttons: **Versions** (every version of the document) and **Read (%)** (shown when a version is effective: the share
of its readers who confirmed reading it; opens the effective version).

Under the title, once the document is saved, a header shows where the document stands:

| Part | What it shows |
|---|---|
| **Revision** | *Rev. N* and the status, with the date it became effective |
| **Next review** | How long until the next review (*2 years*, *5 months*, *12 days*) and the date. It shows **Due** in red once the date has passed. Shown when **Next Review** is set. |
| **Read** | A ring with how many readers confirmed the effective version out of all readers, and how many still have to read it. Shown when the effective version has readers. |
| **Copies to retrieve** | Controlled copies of an older revision not yet retrieved, with their location or holder (section 8.14). Shown only when there are some. |
| **Rev. N: status** | Shown while a newer version is in progress: what changed, then its steps: *Written* by the author, *Reviewed* by the reviewer, each approval step of its route with the approver, then *Effective, readers asked to read*. Done steps have a check mark; the step waiting now is highlighted. |
| **Still to read** | The first six readers who have not confirmed the effective version; the **Readers** tab and section 8.12 have the full list. |

| Field | Meaning |
|---|---|
| **Number** | Given on first save (section 8.2). Read-only. |
| **Title** | Required, for example *Purchasing procedure*. |
| **Type** | Required. Read-only once the document has its number. |
| **Process** | The process the document belongs to; its code goes into the number. Read-only once the document has its number. |
| **Owner** | The internal user responsible for the document. Defaults to you. Receives the review reminder and the activity to retrieve outdated copies. |
| **Issued By** | External documents only: standards body, customer, authority. |
| **Edition** | External documents only: the edition or date you hold, for example *2015-09, amended 2024*. |
| **Source Link** | External documents only: a web address. |
| **Revision** | *Rev. N* of the effective version. Empty while nothing is effective. |
| **Effective Since** | The **Effective From** date of the effective version. |
| **Next Review** | Set when a version becomes effective (section 8.16). You can change it by hand. |
| **Keep Obsolete Versions (Years)** | From the type, for information. |
| **Company** | Multi-company only. |

| Tab | Holds |
|---|---|
| **Versions** | Every version: **Revision**, **What Changed**, **Author**, **Effective From**, **Status**. Read-only here: click a line to open the version. |
| **Readers** | **Reader Groups** and **Readers**: who must know the document. Both together make the audience of read confirmations (section 8.12). |
| **Controlled Copies** | Numbered copies handed out (section 8.14). |
| **Changes and Clauses** | **Change Requests** that touch this document (Chapter 7) and **Clauses** it is evidence for (Chapter 5). |

The chatter on the right shows the tracked changes. Changes to **Title**, **Type**, **Process**, **Owner**, **Readers**,
**Reader Groups**, **Issued By** and **Edition** are also written to the audit trail (Chapter 22).

When the Knowledge connection is installed, the form also shows **Knowledge Article** (Chapter 24).

The document is shown as *number title (Rev. N)* in other screens, for example *QM-MGT-001 Quality Manual (Rev. 2)*.

![FIG-08-05] caption: A document with two revisions, its header and its read rate | shoot: Screenshot the document form | nav: ISO Compliance ▸ Resources ▸ Documents ▸ WI-PRD-001 Welding of frames | capture: Header buttons and status bar, Versions and Read (%) smart buttons, the header (Revision, Next review, Read ring, Copies to retrieve, Still to read), the fields, the Versions tab with Rev. 1 Superseded and Rev. 2 Effective | data: Demo document "Welding of frames"

## 8.6 Procedure: register a new document

**Purpose.** Add a document to the register and write its first version.

**Navigation.** `ISO Compliance ▸ Resources ▸ Documents`

**Before you begin.** You need **Document Controller**. The document type exists; for a number with a process code, the
process has a **Code**.

**Steps**

1. Click **New**.
2. Type the **Title**.
3. Choose the **Type**.
4. Choose the **Process**, if any.
5. Check the **Owner**.
6. Open the **Readers** tab and choose the **Reader Groups** and/or **Readers** who must know the document.
7. Click **Save**. The **Number** appears above the title.
8. Click **New Version**.

**Result.** The document is in the register with status **Not yet effective**. Its first version, **Rev. 1**, opens in
**Draft**: continue with section 8.9.

> [!NOTE] Archive a document you no longer need (**Actions ▸ Archive**) after making its effective version obsolete.

> [!WARNING] A **Manager** can delete a document, and deleting it removes all its versions, the signed ones included. A
> controlled document's history is compliance evidence: archive the document instead of deleting it.

## 8.7 The version form

Open a version from the document's **Versions** tab or smart button, from **Open Effective Version**, or from
`ISO Compliance ▸ Resources ▸ Versions in Progress`. The title shows *number title, Rev. N*.

| Field | Meaning |
|---|---|
| **Document** | Required. Read-only once the version is saved. |
| **Revision** | The revision number. Each revision exists once per document. Editable in **Draft** only. |
| **Author** | Who wrote the version. Defaults to you. Editable in **Draft** only. |
| **Reviewer** | Who checks the content before approval. Must not be the author. Editable in **Draft** only. Hidden for external documents. |
| **Change Request** | The change request this revision implements (Chapter 7). Editable in **Draft** only. Required to pass the review when the type has **Needs a Change Request**. |
| **Effective From** | The day the version comes into force once approved. Defaults to today. Editable in **Draft** and **In Review**. |
| **Content Checksum** | SHA-256 fingerprint of the content, shown once there is content. Part of what the reviewer and approvers sign. |
| **Signature** | *Signature valid* or *Signature broken*, shown once the version was signed (section 8.10). |
| **Read** / **Readers** | How many readers confirmed, out of how many. Shown once read confirmations exist. |
| **What Changed** | What changed in this revision, and why. Required from Rev. 2 on. Editable in **Draft** only. |
| Tab **Content**: **File** | An attached file, for example a PDF or a Word file. Editable in **Draft**; hidden afterwards when empty. |
| Tab **Content**: **Content** | The text, written in the editor. Editable in **Draft** only. |
| Tab **Approvals** | Shown once the version entered approval: one line per route step (section 8.9). |
| Tab **Read Confirmations** | Shown once readers must confirm: **Reader**, **Status** (*To read* / *Read*), **Confirmed On**. |

Write the content in **Content** or attach a **File**: one of the two. When both are filled, the checksum, and so the
signatures, cover the file only.

Smart button **Signatures** (shown once signed): the signatures of the version. Ribbons **Superseded** and **Obsolete** mark
versions no longer in force.

Changes to **Content**, **File**, **File Name**, **What Changed**, **Reviewer**, **Effective From** and **Change Request** are
written to the audit trail (Chapter 22).

Connections add to this form: **Send to Odoo Sign**, **Sign Request** and the signed files (Sign), **In Documents**
(Documents), both in Chapter 24.

![FIG-08-06] caption: A draft revision linked to a change request | shoot: Screenshot the version form in Draft | nav: ISO Compliance ▸ Resources ▸ Versions in Progress ▸ WI-PRD-002 Final inspection, Rev. 2 | capture: Header with Send for Review, Compare, Print and the status bar; all fields; What Changed; the Content tab | data: Demo version Final inspection Rev. 2, linked to the change "Move final inspection to the new assembly line"

### Versions in Progress

`ISO Compliance ▸ Resources ▸ Versions in Progress` (**User** and higher) lists versions with **Document**, **Revision**,
**Author**, **Reviewer**, **Effective From** and **Status**. It opens with the filter **In Progress** (Draft, In Review, In
Approval, Approved).

| Filter | Shows |
|---|---|
| **To Review** | Versions in review whose reviewer is you |
| **In Approval** | Versions waiting for approvals |
| **In Progress** | Draft, In Review, In Approval and Approved versions |

Group by **Status** to see the pipeline.

![FIG-08-07] caption: Versions in progress, grouped by status | shoot: Screenshot the Versions in Progress list grouped by Status | nav: ISO Compliance ▸ Resources ▸ Versions in Progress | capture: The groups Draft and In Approval with their versions, the filter panel | data: Demo versions Final inspection Rev. 2 (Draft) and Purchasing and supplier approval Rev. 2 (In Approval)

## 8.8 The version life cycle

| Status | Meaning | Locked |
|---|---|---|
| **Draft** | Being written. Every field editable. | No |
| **In Review** | Waiting for the reviewer. Only **Effective From** stays editable. | No |
| **In Approval** | Reviewed and signed; waiting for the approval steps. | No (but the content is read-only) |
| **Approved** | Every step approved; waiting for its effective date. | Yes |
| **Effective** | In force. | Yes |
| **Superseded** | Replaced by a later revision. | Yes |
| **Obsolete** | Withdrawn without replacement. | Yes |

```
Draft ──Send for Review──▶ In Review ──Review OK (signs "Reviewed")──▶ In Approval
  ▲                          │                                           │
  └──────── Back to Draft ───┴───────────────── Back to Draft ───────────┤
                                                                         │ every step signs "Approved"
                                                                         ▼
                                     Effective ◀── effective date ── Approved
                                       │   ▲         (hourly, or Make Effective)
     next revision effective ──▶ Superseded │
     Make Obsolete (signs "Approved") ──▶ Obsolete

External documents:  Draft ──Make Effective──▶ Effective
```

| From → To | Button | Who | What the app checks | Signature | What it creates |
|---|---|---|---|---|---|
| Draft → In Review | **Send for Review** | **User** or higher | Content or file present; a reviewer; reviewer not the author; **What Changed** filled from Rev. 2; **Effective From** set | — | Status change in the audit trail |
| In Review → In Approval | **Review OK** | The reviewer only | The type has an approval route with steps; with **Needs a Change Request**, the linked change request is Implementing, Verifying or Closed | **Reviewed** | One approval line per route step; an **ISO: Approve Document** activity for each approver of the open steps |
| In Review or In Approval → Draft | **Back to Draft** | **User** or higher | — | — | — |
| In Approval → Approved | **Approve** (by the last open step) | Approvers of the open steps; never the author | The user may approve an open step | **Approved**, one per approval | Removes the remaining approval activities |
| Approved → Effective | Automatic, or **Make Effective** | Scheduled action **ISO: Documents Become Effective** (hourly), or **User** or higher | **Effective From** reached in the company's time zone | — | See section 8.11 |
| Draft → Effective (external only) | **Make Effective** | **User** or higher | Content or file present | — | See section 8.11 |
| Effective → Superseded | Automatic | When the next revision becomes effective | — | — | Removes open read confirmations |
| Effective → Obsolete | **Make Obsolete** | **User** or higher | Confirmation *Withdraw this document? It will no longer be in force.* | **Approved** | Removes open read confirmations |

The signatures marked above are asked only when their meaning is listed in **Signature Required For**
(`ISO Compliance ▸ Configuration ▸ Settings`, Chapter 4); all meanings are listed by default. **Approve** always asks for a
signature.

Every status change is written to the audit trail with its reason, for example *Approved, effective date reached*,
*Effective date reached* or *Replaced by revision 2*.

## 8.9 Procedures: from draft to effective

### Procedure: write a version

**Purpose.** Put the content of a revision into the version and name the reviewer.

**Navigation.** `ISO Compliance ▸ Resources ▸ Documents ▸` the document `▸ New Version`, or the open draft from
`ISO Compliance ▸ Resources ▸ Versions in Progress`.

**Before you begin.** **Process Owner** of the document, or **Document Controller**, to start a version; **User** to edit
a draft.

**Steps**

1. Click **New Version** on the document. The version opens in **Draft** with the next revision number and the content of
   the latest version copied in.
2. Choose the **Reviewer**.
3. Choose the **Change Request**, if the revision implements one.
4. Set **Effective From**.
5. Type **What Changed**, for example *Two quotes for purchases above 5000 EUR*.
6. In the **Content** tab, edit the **Content**, or upload the **File**.
7. Click **Save**.

**Result.** The draft is saved. The **Content Checksum** appears.

> [!IMPORTANT] Start new revisions with **New Version** on the document. It refuses a second version while one is in
> Draft, In Review or In Approval, and it numbers and fills the new version for you. A version created with **New** in
> **Versions in Progress** starts at revision 1 and copies nothing.

### Procedure: send a version for review

**Purpose.** Hand the draft to the reviewer.

**Navigation.** The version form.

**Before you begin.** **User** or higher. The version has content, a reviewer other than the author, an **Effective From**
date and, from Rev. 2, **What Changed**.

**Steps**

1. Click **Send for Review**.

**Result.** The status is **In Review**. The content is read-only.

> [!NOTE] Sending for review creates no activity for the reviewer. Tell them, or let them use the **To Review** filter in
> `ISO Compliance ▸ Resources ▸ Versions in Progress`.

### Procedure: pass the review

**Purpose.** Confirm, as reviewer, that the content is right, and start the approvals.

**Navigation.** `ISO Compliance ▸ Resources ▸ Versions in Progress`, filter **To Review**, then the version.

**Before you begin.** You are the version's **Reviewer**. The document type has an approval route. With **Needs a Change
Request**, the linked change request is approved (Implementing, Verifying or Closed).

**Steps**

1. Read the content. To see what changed, click **Compare** (section 8.13).
2. Click **Review OK**. The **Sign** window opens.
3. Check **Record**, **Meaning** (*Reviewed*), **New Status** (*In Approval*) and **You Sign These Values**.
4. Type the **Reason**, for example *Content checked against the process*.
5. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
6. Click **Sign**.

**Result.** The status is **In Approval**. The **Approvals** tab shows one line per route step. The approvers of the open
steps get an **ISO: Approve Document** activity, "Approve *version*: *step*", due in three days. The author never gets
one.

When **Reviewed** is not listed in **Signature Required For**, step 2 moves the version at once and no window opens.

![FIG-08-08] caption: The Sign window when passing a review | shoot: Screenshot the Sign window after Review OK | nav: ISO Compliance ▸ Resources ▸ Versions in Progress ▸ a version In Review ▸ Review OK | capture: Record, Meaning, New Status, You Sign These Values, Reason, Login, Password, the Sign button | data: Demo version Final inspection Rev. 2 (author Marc Demo) sent for review, then Review OK as its reviewer Mitchell Admin

### Procedure: send a version back to draft

**Purpose.** Correct a version during review or approval.

**Navigation.** The version form.

**Before you begin.** **User** or higher. The version is **In Review** or **In Approval**.

**Steps**

1. Click **Back to Draft**.

**Result.** The status is **Draft** and the content is editable again. When the version later re-enters approval, the
approval lines still pending are cancelled and a new set is created from the route. Once you change the content, the
version's **Signature** shows *Signature broken*: the review signature no longer matches; the next review signs again.

### Procedure: approve a version

**Purpose.** Give your approval for one step of the route.

**Navigation.** Your **ISO: Approve Document** activity, or `ISO Compliance ▸ Resources ▸ Versions in Progress`, filter **In
Approval**, then the version.

**Before you begin.** An open step names you as **Approver**, names someone you stand in for (section 8.4), or names a
group you belong to. You are not the author and have not approved that step yet.

**Steps**

1. Open the version. The **Approve** button shows only when you may approve now.
2. Read the content. Open the **Approvals** tab to see the steps and **Open Now**.
3. Click **Approve**. The **Sign** window opens with the meaning *Approved*.
4. Type the **Reason**, for example *Approved for use*.
5. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
6. Click **Sign**.

**Result.** Your name is added to **Approved By** on the step and your activity is marked done. A step is **Approved** when
**Approvals Needed** members have signed. In *One step after the other*, the next step opens and its approvers get their
activity. When no step is pending, the version is **Approved**, the remaining approval activities are removed, and the
version becomes **Effective** at once if its **Effective From** date has come.

Each signature counts for one step. If you qualify for two open steps, click **Approve** again for the second.

| Approvals tab column | Meaning |
|---|---|
| **Step** | The step name from the route |
| **Approver** / **Any Member Of** | Who may approve |
| **Approvals Needed** | The quorum |
| **Approved By** | Who signed, so far |
| **Open Now** | Ticked when the step can be approved now |
| **Status** | *Pending*, *Approved*, or *Cancelled* (a line of an earlier approval round) |

![FIG-08-09] caption: A version in approval with its approval step | shoot: Screenshot the version form In Approval | nav: ISO Compliance ▸ Resources ▸ Versions in Progress ▸ QP-PUR-001 Purchasing and supplier approval, Rev. 2 | capture: The Approve and Back to Draft buttons, status bar, the Signature field, the Approvals tab | data: Demo version Purchasing and supplier approval Rev. 2, logged in as Mitchell Admin

### Procedure: make an approved version effective now

**Purpose.** Put an approved version in force at once when its date has come, without waiting for the hourly scheduled
action.

**Navigation.** The version form.

**Before you begin.** **User** or higher. The version is **Approved** and its **Effective From** is today or earlier in
the company's time zone.

**Steps**

1. Click **Make Effective**.

**Result.** The version is **Effective** (section 8.11).

### Procedure: withdraw a document

**Purpose.** Take a document out of force without a replacement.

**Navigation.** The effective version: `ISO Compliance ▸ Resources ▸ Documents ▸` the document `▸ Open Effective Version`.

**Before you begin.** **User** or higher.

**Steps**

1. Click **Make Obsolete**.
2. Confirm *Withdraw this document? It will no longer be in force.*
3. In the **Sign** window, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** The version is **Obsolete** with a red ribbon. Read confirmations still open are removed. The document's
status is **Obsolete** (when this was its latest version). Archive the document if it should leave the register list.

## 8.10 Signatures on documents

Three steps sign a version. Each signature records the signer, the date and time, the meaning, the reason, and a
fingerprint of these values of the version: **Document**, **Revision**, **Content Checksum**, **What Changed** and
**Effective From**. Because the checksum covers the content, a signature proves exactly which text was approved.

| Step | Meaning | Asked when |
|---|---|---|
| **Review OK** | Reviewed | **Reviewed** is listed in **Signature Required For** |
| **Approve** | Approved | Always |
| **Make Obsolete** | Approved | **Approved** is listed in **Signature Required For** |

The **Signature** field shows *Signature valid* while the values still match the latest signature, and *Signature broken*
when they changed (only possible after **Back to Draft**). The **Signatures** smart button lists every signature of the
version. The sign window, failed attempts, lockout and the signature list are described in Chapter 22.

## 8.11 Effective dates and publishing

A version comes into force at the start of its **Effective From** day, in the company's time zone. If the day has already
come when the last approval is signed, it becomes effective at once. Otherwise it waits in **Approved**, and the scheduled
action **ISO: Documents Become Effective**, which runs every hour, makes it effective on the day (Chapter 28).

Becoming effective does the following, in one go:

| Effect | Detail |
|---|---|
| The previous revision is superseded | The version that was effective goes to **Superseded**; its open read confirmations and their activities are removed. |
| The document is updated | **Revision**, **Effective Since** and **Status** show the new version. |
| **Next Review** is set | The later of **Effective From** and today, plus the type's **Review (Months)**. Empty when the type has 0. |
| Readers must confirm | When the type has **Readers Must Acknowledge**: one read confirmation and one **ISO: Read Document** activity ("Read *version*", due in 14 days) per reader (section 8.12). |
| Outdated copies are flagged | When controlled copies of earlier revisions were not retrieved: an **ISO: Retrieve Controlled Copies** activity for the owner, "Retrieve *count* controlled copies of earlier revisions" (section 8.14). |

Connections publish the effective version further: filed read-only in Documents, or as a Knowledge article (Chapter 24).

## 8.12 Read and understood: My Reading

When a document's type has **Readers Must Acknowledge**, each person who must know the document confirms they read every
new effective revision. This is evidence of awareness (ISO 9001 clause 7.3) and of the availability of documents at the
point of use (clause 7.5.3).

The readers are the document's **Readers** and the members of its **Reader Groups**, limited to active internal users of
the document's company. Their read confirmations are created when the version becomes effective. People added to the
readers later get a confirmation for the effective version as soon as the document is saved.

Open `ISO Compliance ▸ Resources ▸ My Reading`. Every role sees it. The list shows your confirmations, read ones in green:

| Column | Meaning |
|---|---|
| **Document** | The document |
| **Version** | The revision to read |
| **Reader** | Hidden by default; you |
| **Status** | *To read* or *Read* |
| **Confirmed On** | When you confirmed |
| **Open** | Opens the version |

The list cannot be edited. When it is empty it says *Nothing to read*.

![FIG-08-10] caption: My Reading with documents still to read | shoot: Screenshot My Reading | nav: ISO Compliance ▸ Resources ▸ My Reading | capture: Document, Version, Status, Confirmed On and the Open button | data: Logged in as Marc Demo: Quality Manual Rev. 2, Welding of frames Rev. 2 and Purchasing and supplier approval Rev. 1 to read

### Procedure: confirm you read a document

**Purpose.** Record that you read and understood an effective revision.

**Navigation.** `ISO Compliance ▸ Resources ▸ My Reading`, or your **ISO: Read Document** activity.

**Before you begin.** A read confirmation *To read* exists for you.

**Steps**

1. Click **Open** on the line.
2. Read the **Content** tab, or download the **File**.
3. Click **I Have Read It**.

**Result.** The line is *Read* with the time in **Confirmed On**, your activity is marked done, and the document's
**Read (%)** goes up.

### Procedure: follow up who has read a document

**Purpose.** See who still has to read a revision.

**Navigation.** `ISO Compliance ▸ Resources ▸ Documents ▸` the document.

**Before you begin.** **Document Controller** sees every reader's confirmations; others see their own.

**Steps**

1. Look at **Read (%)** in the smart buttons.
2. Click it to open the effective version.
3. Open the **Read Confirmations** tab.

**Result.** You see each reader with *To read* or *Read* and the confirmation time. The **Change History** print shows the
same count per revision (section 8.17).

## 8.13 Comparing versions

**Compare** shows what changed between two revisions, as a redline: added text marked as added, removed text as removed.
Text written in **Content** is compared as formatted text. Attached files are compared line by line on their text; this
works for PDF files with a text layer and plain text files.

| Field | Meaning |
|---|---|
| **Older Version** | Defaults to the revision just before. Choose another revision of the same document. |
| **Newer Version** | The version you started from. Read-only. |
| **Changes** | The redline. |

![FIG-08-11] caption: The redline between two revisions | shoot: Screenshot the Compare Versions window | nav: ISO Compliance ▸ Resources ▸ Documents ▸ WI-PRD-001 Welding of frames ▸ Open Effective Version ▸ Compare | capture: Older Version, Newer Version and the redline with the added preheat sentence | data: Demo document Welding of frames, Rev. 1 against Rev. 2

### Procedure: compare two versions

**Purpose.** See what a revision changed, before reviewing or approving it, or to answer an auditor.

**Navigation.** Any version from Rev. 2 on.

**Before you begin.** You can read both versions.

**Steps**

1. Click **Compare**. The **Compare Versions** window opens.
2. To compare with another revision, choose the **Older Version**.
3. Read the **Changes**.
4. Click **Close**, or **Attach to Change Request** (next procedure).

**Result.** Nothing is changed.

| You see | Cause |
|---|---|
| "Choose two versions." | No older version is chosen |
| "These files have no readable text (scanned images?). Compare them side by side." | Both versions are files without text, for example scans. Download and compare them yourself. |

### Procedure: keep the redline on the change request

**Purpose.** Keep the redline as evidence of the change (ISO 9001 clause 6.3, Chapter 7).

**Navigation.** The **Compare Versions** window of a version that has a **Change Request**.

**Before you begin.** The newer version is linked to a change request you can read.

**Steps**

1. Check the **Older Version**.
2. Click **Attach to Change Request**.

**Result.** The window closes. The change request's chatter has a note "Redline *number* Rev. *old* to *new*" with the
redline.

## 8.14 Controlled copies

Paper or numbered copies of a document must be withdrawn when a new revision comes into force (ISO 9001 clause 7.5.3.2 d,
preventing the use of obsolete documents). The **Controlled Copies** tab of the document lists them.

| Column | Meaning |
|---|---|
| **Copy No.** | Unique per document. Required. |
| **Held By** | Who or where holds the copy, for example *Welding cell 1*. Required. |
| **Location** | For example *Hall A*. |
| **Version Issued** | The revision printed on that copy. |
| **Issued On** | Defaults to today. |
| **Retrieved On** | When the copy came back. |
| **To Retrieve** | Ticked, and the line red, when a newer revision is effective and this copy was not retrieved yet. |

![FIG-08-12] caption: Controlled copies with one copy still to retrieve | shoot: Screenshot the Controlled Copies tab | nav: ISO Compliance ▸ Resources ▸ Documents ▸ WI-PRD-001 Welding of frames ▸ Controlled Copies | capture: The three copies, copy 2 in red with To Retrieve ticked | data: Demo document Welding of frames: copies 1 (retrieved), 2 (Rev. 1, to retrieve), 3 (Rev. 2)

### Procedure: issue and retrieve a controlled copy

**Purpose.** Record who holds a printed copy, and its return when it is outdated.

**Navigation.** `ISO Compliance ▸ Resources ▸ Documents ▸` the document `▸ Controlled Copies`

**Before you begin.** **Document Controller**. Print the effective version first (section 8.17).

**Steps**

1. Click **Add a line**.
2. Type the **Copy No.**, **Held By** and **Location**.
3. Choose the **Version Issued**.
4. Check **Issued On**.
5. Click **Save**.
6. When the copy comes back, type the **Retrieved On** date on its line and click **Save**.

**Result.** When a newer revision becomes effective, copies of earlier revisions not retrieved are marked **To Retrieve**,
and the owner gets the **ISO: Retrieve Controlled Copies** activity, due in seven days.

> [!NOTE] Copies, holders and retrieval dates are written to the audit trail (Chapter 22).

| Message | Cause |
|---|---|
| "Copy numbers are unique per document." | The copy number is already used on this document |

## 8.15 External documents

External documents are documents of external origin that you need: standards, customer specifications, laws (ISO 9001
clause 7.5.3.2). You do not approve their content; you register which edition you hold and keep it current.

Use a type with **External** ticked, such as **External Document** (*EXT*). The document form then shows **Issued By**,
**Edition** and **Source Link**. Versions of external documents have no **Reviewer** and no **Send for Review**: a draft goes
straight to **Effective** with **Make Effective**.

![FIG-08-13] caption: An external document with its issuer and edition | shoot: Screenshot an external document | nav: ISO Compliance ▸ Resources ▸ Documents ▸ EXT-001 ISO 9001:2015 Quality management systems: Requirements | capture: Issued By, Edition, Source Link, Revision, Effective Since, the Versions tab | data: Demo external document "ISO 9001:2015 Quality management systems: Requirements"

### Procedure: register an external document or a new edition

**Purpose.** Record an external document, or replace the edition you hold.

**Navigation.** `ISO Compliance ▸ Resources ▸ Documents`

**Before you begin.** **Document Controller**. A document type with **External** ticked.

**Steps**

1. Click **New**, or open the existing external document for a new edition.
2. For a new document: type the **Title** and choose the external **Type**.
3. Type **Issued By**, **Edition** and, if any, **Source Link**.
4. Click **Save**.
5. Click **New Version**.
6. Upload the **File**, or type a note in **Content**, for example *Controlled copy held by the quality manager*.
7. Type **What Changed** for a new edition.
8. Click **Make Effective**.

**Result.** The version is **Effective**; the previous edition's version is **Superseded**. No signature is asked.

## 8.16 Periodic review

Each document is reviewed at an interval set by its type, so that it stays suitable (ISO 9001 clause 7.5.2 c). When a
version becomes effective, **Next Review** is set to the later of its **Effective From** and today, plus **Review
(Months)**.

The scheduled action **ISO: Review Reminders** runs daily. A week before **Next Review**, it gives the document's owner an
**ISO: Review** activity, "Review *document*", due on the review date, unless one is open already (Chapter 28). The filter
**Review Due** in the register shows the documents whose review date has come.

### Procedure: review a document

**Purpose.** Check a document at its review date and record the outcome.

**Navigation.** Your **ISO: Review** activity, or `ISO Compliance ▸ Resources ▸ Documents`, filter **Review Due**.

**Before you begin.** You are the document's owner, or a **Document Controller**.

**Steps**

1. Open the document and its effective version, and check the content against current practice.
2. If it needs changes: click **New Version** and follow section 8.9. The next review date is set when the new revision
   becomes effective.
3. If it is still right: set **Next Review** to the next date, for example in 24 months, and click **Save**.
4. Mark the **ISO: Review** activity done, with a note of your conclusion.

**Result.** The document leaves the **Review Due** filter.

## 8.17 Printing

| Print | From | File name | Holds |
|---|---|---|---|
| **Controlled Print** | **Print** on the version, or **Print** menu of the version | *number Rev N* | The title, document type and status; **Number**, **Revision**, **Effective from**, **Owner**, **Author** and **Reviewer**; what changed in this revision; the content (or the attached file name and checksum); a **Sign-off** table of every signature: **Meaning**, **Signed by**, **When (UTC)**, **Reason**, **Method**, **Valid** (*Yes* or *BROKEN*), or, before anyone signs, empty **Prepared by**, **Reviewed by** and **Approved by** boxes |
| **Document Change History** | **Change History** on the document, or **Print** menu of the document | *History - number* | The number of revisions, current revision, effective date and **Read** (%); type, owner, process, next review; per revision: **Rev.**, **What changed**, **Author**, **Reviewer**, **Effective**, **Status**, **Read** (confirmed / total). No sign-off block |

The controlled print of an effective version says *Controlled when viewed in the system. Check the revision before use.*,
and its footer says *CONTROLLED COPY · valid only while this revision is effective.* A version in any other status prints a
**Not in force** box with *UNCONTROLLED COPY: this version is not in force.*, and its footer says *Uncontrolled when
printed: check the current version in ISO Compliance.*

The change history is also the document's page in the evidence pack for auditors (Chapter 21).

![FIG-08-14] caption: The controlled print of an effective version | shoot: Screenshot the first page of the PDF | nav: ISO Compliance ▸ Resources ▸ Documents ▸ QM-MGT-001 Quality Manual ▸ Open Effective Version ▸ Print | capture: The page header, the facts table, the controlled-copy notice, the content and the Sign-off table | data: Demo document Quality Manual, Rev. 2

![FIG-08-15] caption: The change history of a document | shoot: Screenshot the PDF | nav: ISO Compliance ▸ Resources ▸ Documents ▸ QM-MGT-001 Quality Manual ▸ Change History | capture: The title, the type and owner line, the table of both revisions with the Read column | data: Demo document Quality Manual

## 8.18 Importing existing documents

Most companies start with documents they already have. **Import Documents** takes a zip file of your files with a list
saying what each file is, and creates one controlled document with a first draft version per file.

The zip must hold a file named `documents.csv` (UTF-8, comma separated, anywhere in the zip) with these columns:

| Column | Meaning |
|---|---|
| `file` | The name of a file in the zip. Folders in the zip are ignored. |
| `title` | The document title. |
| `type` | The **Prefix** of an existing document type of the current company, for example *QP*. Capitals do not matter. |
| `process` | The **Code** of a process of the current company, for example *PUR*. Optional; an unknown code is left out. |

Example:

```
file,title,type,process
purchasing.pdf,Purchasing procedure,QP,PUR
welding.pdf,Welding of frames,WI,PRD
iso9001.pdf,ISO 9001:2015,EXT,
```

### Procedure: import documents

**Purpose.** Bring existing documents into the register in one go.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Import Documents`

**Before you begin.** **Document Controller** (and **Manager** to see the menu). The document types and process codes
exist. At most 500 lines per import. Work in the company that should own the documents.

**Steps**

1. Upload the zip in **Zip File**.
2. Click **Import**.
3. Read the **Result**: the number imported, and one line per row that could not be imported.
4. Click **Open Documents**, or **Close**.

**Result.** Each correct row is a document with its number and a **Rev. 1** in **Draft**, holding the file, with **What
Changed** *Imported*, you as author and today as **Effective From**. Choose a reviewer on each version and send it for
review (section 8.9); for external documents, click **Make Effective**.

![FIG-08-16] caption: The Import Documents window after an import | shoot: Screenshot the Import Documents window | nav: ISO Compliance ▸ Configuration ▸ Import Documents | capture: The Result text and the Open Documents button | data: A zip with documents.csv and three PDF files, one line with an unknown type prefix

| Message | Cause |
|---|---|
| "This is not a zip file." | The uploaded file is not a zip |
| "The zip needs a documents.csv with the columns file, title, type, process." | No `documents.csv` in the zip |
| "Import at most 500 documents at a time." | More than 500 lines; split the zip |
| "Line *line*: needs an existing file, a title and a known type prefix." | Shown in **Result** for a row whose file is not in the zip, whose title is empty, or whose type prefix is unknown. The other rows are imported. |
| "*count* documents imported as drafts." | First line of **Result** |

The dashboard's getting-started list links to the register with *Import your documents* until the company has a document
(Chapter 19).

## 8.19 What locks, and what you can still change

| Record | Locked | What stays possible |
|---|---|---|
| Version in **Draft** | No | Everything; a **Manager** may delete it |
| Version **In Review** | No, but the form leaves only **Effective From** editable | **Back to Draft** |
| Version **In Approval** | No, but the form shows the content read-only | **Back to Draft** |
| Version **Approved**, **Effective**, **Superseded**, **Obsolete** | Yes: every field is read-only; it cannot be deleted; it cannot be reopened | The chatter and activities; a new revision with **New Version** |
| Document | No | Owner, readers, next review, controlled copies, clause links; **Type** and **Process** are fixed once numbered |
| Disposal request **Approved**, **Done**, **Cancelled** | Yes | The chatter |

To correct an approved or effective version, start a new revision: a controlled document is never changed in place. The
lock is described in Chapter 22.

## 8.20 Retention rules

Records must be kept for a defined time and then disposed of under control (ISO 9001 clause 7.5.3.2 d, retention and
disposition). A retention rule says how long a kind of ISO record is kept. The app never deletes anything on its own: it
counts the records past retention and asks the administrators for a decision.

Open `ISO Compliance ▸ Configuration ▸ Retention Rules`. **Manager** reads the rules; **Administrator** creates
and changes them. The list shows **Rule**, **Records**, **Counted From**, **Keep (Years)**, **Legal Hold** and **Past
Retention**.

| Field | Meaning |
|---|---|
| **Rule** | The name, for example *Calibration records*. Required. |
| **Records** | The kind of ISO record, for example *Calibration*. Only ISO Compliance records; the audit trail, seals, anchors, signatures, signature attempts, KPI snapshots and signed settings changes are never offered. |
| **Counted From** | The date field the age is counted from, for example *Performed On*. Only stored date fields of the chosen records. |
| **Keep (Years)** | At least 1. Default 10. |
| **Legal Hold** | Nothing under this rule may be disposed of, whatever its age. Tracked in the chatter. |
| **Company** | Multi-company only. |

The smart button **Past Retention** counts the records whose **Counted From** date is older than **Keep (Years)**, archived
ones included, for the rule's company. It shows 0 under legal hold. Click it to list the records; the list has no
**New** button, because a record created now could never be past retention.

The header button **Request Disposal** shows to **Manager** and **Administrator** when records are past retention and the
rule is not under legal hold. The form reminds you: *Nothing is ever deleted automatically: records past retention are
listed for a decision.*

The scheduled action **ISO: Retention Review** runs weekly. For each rule not under legal hold with records past
retention, it gives the first ISO administrator of the company a to-do activity, "*count* records past retention under
*rule*: decide what to do", unless the rule has an open activity already (Chapter 28).

Changes of **Records**, **Counted From**, **Keep (Years)** and **Legal Hold** are written to the audit trail.

![FIG-08-17] caption: A retention rule with its records past retention | shoot: Screenshot the retention rule form | nav: ISO Compliance ▸ Configuration ▸ Retention Rules ▸ Document versions | capture: Request Disposal button, Past Retention smart button, Records, Counted From, Keep (Years), Legal Hold | data: Demo rule "Document versions" with Keep (Years) set to 1 on a test database, so that three versions are past retention

### Procedure: create a retention rule

**Purpose.** Set how long a kind of record is kept.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Retention Rules`

**Before you begin.** **Administrator**. Know your retention period, for example from customer or legal requirements.

**Steps**

1. Click **New**.
2. Type the **Rule** name.
3. Choose the **Records**.
4. Choose **Counted From**.
5. Type **Keep (Years)**.
6. Tick **Legal Hold** if the records must not be disposed of, for example during a dispute.
7. Click **Save**.

**Result.** **Past Retention** shows how many records are already older than the period.

> [!WARNING] A rule counts every record whose date is older than the period, whatever its status. A rule on document
> versions counted from **Effective From** also counts versions that are still effective. Check the list behind **Past
> Retention** before you request a disposal: deleted records cannot be brought back.

### Rules

| Message | Cause |
|---|---|
| "Keep records for at least a year." | **Keep (Years)** below 1 |
| "Integrity records are kept for good: no retention rule may cover them." | **Records** is one of the integrity records (audit trail, seals, signatures…) |
| "The rule is under legal hold." | **Request Disposal** on a rule under legal hold |
| "No records are past retention under this rule." | **Request Disposal** when nothing is past retention (or every such record is already archived) |

## 8.21 Disposal requests

A disposal request archives or deletes the records past retention under one rule. It takes effect only after **two ISO
Administrators other than the requester** have signed. A deleted record leaves a tombstone: its last values stay in the
sealed audit trail.

Requests are created only from a retention rule with **Request Disposal**; the list
`ISO Compliance ▸ Resources ▸ Disposal Requests` has no **New** button. It shows **Reference**, **Retention
Rule**, **Disposal**, **Records Count**, **Requested By** and **Status**.

| Field | Meaning |
|---|---|
| **Reference** | *DSP/year/number*, given on creation. |
| **Retention Rule** | The rule. Read-only. |
| **Kind of Record** | The kind of records the rule covers, for example *Document Version*. |
| **Records Count** | How many records the request covers: those past retention and not archived when the request was made. |
| **Disposal** | *Archive*, or *Delete (a tombstone stays in the trail)*. Proposed as *Archive* when the records can be archived, else *Delete*. Editable in **Draft**. |
| **Requested By** | Who made the request. |
| **Approved By** | The administrators who signed. |
| **Carried Out** | When the disposal was done. |
| **Company** | Multi-company only. |
| **Reason** | Proposed as "*count* records past the retention period of *rule*." Required. Editable in **Draft**. |

### Life cycle

| From → To | Button | Who | Checks | Signature |
|---|---|---|---|---|
| Draft → **Waiting for Approvals** | **Ask for Approvals** | **Manager** | Rule not under legal hold; records still exist; *Archive* possible for these records | — |
| Waiting for Approvals → **Approved** | **Approve**, by the second approver | **Administrator**, not the requester, once each | Two different approvers | **Approved**, each |
| Approved → **Done** | **Carry Out**, after confirming *The records are archived or deleted now. Continue?* | **Administrator** | Rule not under legal hold | — |
| Draft, Waiting for Approvals, Approved → **Cancelled** | **Cancel** | **Manager** | — | — |

Once asked for approvals, the rule, disposal, records and reason cannot change. The request is locked from **Approved** on.
Every approval is a signature on these values (Chapter 22). Carrying out writes one audit trail entry with the disposal, the
records and the approvers; each deleted record also leaves its last values in the trail.

![FIG-08-18] caption: A disposal request waiting for its second approval | shoot: Screenshot the disposal request form | nav: ISO Compliance ▸ Resources ▸ Disposal Requests ▸ DSP/2026/002 | capture: Header buttons and status bar, Retention Rule, Kind of Record, Records Count, Disposal, Requested By, Approved By with one administrator, Reason, the note on two signatures | data: A request made from the test rule "Document versions" (Keep 1 year) by a Manager, approved by Mitchell Admin; cancel it afterwards

### Procedure: request a disposal

**Purpose.** Propose to archive or delete the records past retention under a rule.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Retention Rules ▸` the rule

**Before you begin.** **Manager**. **Past Retention** is above 0 and the rule is not under legal hold.

**Steps**

1. Click **Past Retention** and check the records listed. Go back to the rule.
2. Click **Request Disposal**. The new request opens in **Draft**.
3. Check **Disposal** and edit the **Reason**.
4. Click **Save**.
5. Click **Ask for Approvals**.

**Result.** The request is **Waiting for Approvals**. Tell two ISO administrators other than yourself.

### Procedure: approve a disposal

**Purpose.** Give one of the two signatures a disposal needs.

**Navigation.** `ISO Compliance ▸ Resources ▸ Disposal Requests ▸` the request

**Before you begin.** **Administrator**. You did not make the request and have not approved it yet.

**Steps**

1. Check **Retention Rule**, **Records Count**, **Disposal** and **Reason**.
2. Click **Approve**.
3. In the **Sign** window, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** Your name is in **Approved By**. After the second approval the request is **Approved**.

> [!IMPORTANT] A disposal needs two administrators besides the requester. With fewer administrators, the request cannot
> be approved: let a Manager who is not an approver make the request.

### Procedure: carry out a disposal

**Purpose.** Archive or delete the records once the request is approved.

**Navigation.** `ISO Compliance ▸ Resources ▸ Disposal Requests ▸` the request

**Before you begin.** **Administrator**. The request is **Approved**.

**Steps**

1. Click **Carry Out**.
2. Confirm *The records are archived or deleted now. Continue?*

**Result.** The request is **Done** with the time in **Carried Out**. The records are archived, or deleted with their last
values kept in the audit trail.

> [!WARNING] Deletion cannot be undone. Only the trail keeps the deleted records' values. Prefer *Archive* when the
> records can be archived.

### Procedure: cancel a disposal request

**Purpose.** Drop a request that should not go ahead.

**Navigation.** The request.

**Before you begin.** **Manager**. The request is not **Done**.

**Steps**

1. Click **Cancel**.

**Result.** The request is **Cancelled** and locked. Nothing was archived or deleted.

### Rules

| Message | Cause |
|---|---|
| "The request was submitted for approval: send it back to draft to change it." | A change of rule, disposal, records or reason after **Ask for Approvals** |
| "The retention rule is under legal hold: nothing may be disposed of." | **Ask for Approvals** on a rule under legal hold |
| "No records to dispose of." | The records no longer exist |
| "*model* records cannot be archived: choose deletion." | *Archive* chosen for records that have no archive |
| "2 administrators other than the requester must sign." | The request was moved to **Approved** with fewer than two approvals |
| "The retention rule went under legal hold: nothing may be disposed of." | **Carry Out** after the rule was put under legal hold |
| "The requester cannot approve their own disposal request." | The requester clicked **Approve** |
| "You already approved this request." | Second approval by the same administrator |
| "Only ISO administrators approve disposals." | Approval by a user without the **Administrator** role |
| "The request is not waiting for approvals." | **Approve** on a request in another status |

## 8.22 Rules and messages for documents and versions

| Message | Cause |
|---|---|
| "*document* already has a version in progress." | **New Version** while a version is in Draft, In Review or In Approval |
| "*document* has no effective version yet." | **Open Effective Version** without an effective version |
| "Each revision exists once per document." | Two versions of a document with the same **Revision** |
| "Write the content or attach the file first." | **Send for Review**, or **Make Effective** on an external draft, without content or file |
| "Choose a reviewer." | **Send for Review** without **Reviewer** |
| "The author cannot review their own version." | **Reviewer** is the **Author** |
| "Say what changed in this revision." | **Send for Review** from Rev. 2 with **What Changed** empty |
| "Set the date from which the version will be effective." | **Send for Review** without **Effective From** |
| "Only the reviewer *reviewer* can pass the review." | **Review OK** by someone else |
| "Give document type *type* an approval route." | **Review OK** when the type has no route, or a route without steps |
| "*type* documents change only through an approved change request." | **Review OK** when the type needs a change request and the linked one is missing or not yet Implementing, Verifying or Closed |
| "You have no approval step to sign on *version*." | **Approve** without an open step for you (already signed, step not open yet, you are the author) |
| "Waiting for: *steps*." | The version was moved to Approved with steps still pending |
| "Internal documents become effective only after approval." | **Make Effective** on a draft of an internal document |
| "*version* becomes effective on *day*." | **Make Effective** before the **Effective From** date |
| "You have nothing to confirm on *version*." | **I Have Read It** without an open read confirmation for you |
| "*record* cannot go from *from* to *to*." | A status change the life cycle does not allow |
| "Moving *record* to *to* needs a signature." | A signed step attempted without the Sign window, for example by import |
| "Change the status on its own, then edit the other fields." | A status written together with other fields, for example by import |
| "*record* is locked. Reopen it to change: *fields*" | A change to an Approved, Effective, Superseded or Obsolete version |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting a version that is not in Draft |
| "Locked records cannot be deleted." | Deleting a locked version |
| "This version is not linked to a change request." | **Attach to Change Request** without a change request |
| "Give the reason for your signature." | **Sign** with an empty **Reason** |
| "Wrong login, password or code. Nothing was signed." | Wrong credentials in the Sign window (Chapter 22) |

## 8.23 Documents elsewhere in the app

| Where | Link to documents | Chapter |
|---|---|---|
| Policies | A policy is published only when its **Controlled Document** is effective | 6 |
| Changes | A change request lists the documents it affects and the versions that implement it; a type may require it | 7 |
| Training sessions | **Documents Covered** by a training | 9 |
| Nonconformities | A document can be the source of a nonconformity | 11 |
| Environmental aspects | Control documents of a significant aspect | 16 |
| Dashboard | Documents read on time, reviews overdue and documents to approve, in **People, Documents & Instruments** | 19 |
| Evidence pack | Each document's change history | 21 |
| Readiness | The clauses linked in **Changes and Clauses** | 5 |
| Documents, Knowledge, Sign | Filing, publishing and signing effective versions | 24 |

# 9 Competence and training

This chapter covers who must know what, who does, and how you close the gaps: the competence catalogue, roles, people's
qualifications, the competence matrix, training sessions with their effectiveness check (ISO 9001, ISO 14001 and
ISO 45001 clause 7.2), the qualifications of your internal auditors (ISO 9001 clause 9.2.2 and ISO 19011), and the
communication plan (clause 7.4 of all three standards). Awareness of documents, clause 7.3, is covered by reading
acknowledgements in Chapter 8.

The pieces fit together like this:

```
Competence Catalogue      what the organisation relies on (skills, certificates, licences ...)
        │
Roles ── People           who holds each role
   └── Required Competence   which competence, at which level, each role needs
        │
Qualifications            what each person holds, at which level, until when (with evidence)
        │
Competence Matrix         every person of every role against every requirement: Met, Expiring,
        │                 Below level, Expired, Missing
Training Sessions         close the gaps: attendees get the qualification when the training is held;
                          later you record whether it worked
```

The menus are under `ISO Compliance ▸ Resources ▸ Competence`: **Competence Matrix**, **Roles**, **Qualifications**,
**Training Sessions** and **Auditor Qualifications**. The catalogue is under `ISO Compliance ▸ Configuration ▸
Competence Catalogue`. `ISO Compliance ▸ Reporting ▸ Training Matrix` opens the same screen as **Competence Matrix**.
The communication plan is `ISO Compliance ▸ Resources ▸ Communication Plan`.

When the Employees app is installed, the HR connection adds job positions to roles, links competences to employee
skills and shows qualifications and gaps on the employee form (Chapter 23).

## 9.1 Who may do what

| ISO role | Catalogue, roles, training sessions, communication plan | Qualifications | Competence Matrix | Auditor Qualifications |
|---|---|---|---|---|
| **Reader**, **Top Management** | Read (the catalogue has no menu for them) | Read only their own | No access | Read |
| **User**, **Document Controller**, **Auditor** | Read | Read all | Read | Read |
| **Process Owner** | Create and edit, not delete | Create and edit, not delete | Read | Read |
| **Manager**, **Administrator** | Everything, including delete | Everything | Read | Create, edit, delete |

The **Competence Catalogue** menu is under **Configuration**, which only the **Manager** sees. A Process Owner can still
add a competence from the **Competence** box of a role (section 9.3).

## 9.2 The competence catalogue

### What it is for

The catalogue lists every skill, qualification, certificate, licence and training the organisation relies on, once, with
how long it stays valid. Roles and qualifications choose from it.

### What the screen holds

Open `ISO Compliance ▸ Configuration ▸ Competence Catalogue`. The list is edited in place.

| Field | Meaning |
|---|---|
| **Competence** | Its name, for example *MAG welding (ISO 9606-1)*. Required. Translatable. |
| **Kind** | *Skill* (default), *Qualification*, *Certificate or licence*, *Training* or *Auditor qualification*. |
| **Valid For (Months)** | How long a qualification in it stays valid. Empty: it does not expire. |
| **Description** | Free text. |

![FIG-09-01] caption: The competence catalogue | shoot: Screenshot the Competence Catalogue list | nav: ISO Compliance ▸ Configuration ▸ Competence Catalogue | capture: Competence, Kind, Valid For (Months), Description | data: Demo competences "MAG welding (ISO 9606-1)", "Forklift licence", "Visual weld inspection (ISO 17637)", "Dye penetrant testing, level 2 (ISO 9712)", "Internal auditor ISO 9001"

### Procedure: add a competence

**Purpose.** Add something people must know or hold, for example a forklift licence valid five years.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Competence Catalogue`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Click **New**. A new line opens at the bottom.
2. Type the **Competence**, for example *Forklift licence*.
3. Choose the **Kind**, for example *Certificate or licence*.
4. Type **Valid For (Months)**, for example *60*. Leave it empty for a competence that does not expire.
5. Click **Save**.

**Result.** The competence can be required by roles and held by people. To retire one, select it and use
**Actions ▸ Archive**; a competence still required by a role cannot be deleted.

## 9.3 Roles

### What they are for

A role is a job or function in the management system, with its responsibilities, the processes it works in, the people
who hold it and the competence it requires (clause 7.2 a; clause 5.3 for responsibilities and authorities). People are
Odoo resources, so workers without a user account count too.

`ISO Compliance ▸ Resources ▸ Roles` lists **Role**, **Processes**, **People** and **Gaps**, in red when the
role has gaps.

### What the form holds

| Field | Meaning |
|---|---|
| Smart button **Gaps** | The number of requirements a person of the role does not meet: *Missing*, *Expired* or *Below level*. Opens the role's lines of the competence matrix. Shown to **User** and above: the **Reader** and **Top Management** roles do not see people's competence (the **Gaps** column and the printed Competence Matrix are hidden for them too). |
| **Role** | The name, for example *Welder*. Required. |
| **Processes** | The processes the role works in. |
| **People** | The people who hold the role. |
| **Company** | Shown only with several companies. |
| Responsibilities (no label) | The responsibilities and authorities of the role. |
| **Required Competence** | One line per competence: **Competence**, **Level Needed** (*Basic*, *Competent* (default) or *Expert*), **Mandatory** (ticked by default). |

The HR connection adds **Job Positions** and an **Add Their Employees** button above **People** (Chapter 23).

![FIG-09-02] caption: A role with its people and required competence | shoot: Screenshot the role form | nav: ISO Compliance ▸ Resources ▸ Roles ▸ Welder | capture: The Gaps smart button, Processes, People and the Required Competence lines | data: Demo role "Welder" (Marta Kowalski, Jon Berg, Ali Hassan)

### Procedure: define a role

**Purpose.** Record a role, who holds it and what it requires.

**Navigation.** `ISO Compliance ▸ Resources ▸ Roles`

**Before you begin.** You need the **Process Owner** role or higher. The competences exist in the catalogue, or you add
them from the **Competence** box.

**Steps**

1. Click **New**.
2. Type the **Role**, for example *Final inspector*.
3. Choose the **Processes**.
4. In **People**, choose each person who holds the role.
5. Type the responsibilities in the box under the fields.
6. Under **Required Competence**, click **Add a line**, choose the **Competence** and the **Level Needed**, and untick
   **Mandatory** for a competence that is only desirable.
7. Repeat step 6 for each competence.
8. Click **Save**.

**Result.** The **Gaps** smart button shows how many requirements the people of the role do not yet meet, and the
competence matrix has a line for each person and each required competence.

> [!NOTE] **Mandatory** is for information. A desirable competence that a person lacks still counts as a gap.

### Procedure: print the competence matrix of roles

**Purpose.** Print, per role, who meets which requirement, for an auditor or a management review.

**Navigation.** `ISO Compliance ▸ Resources ▸ Roles`

**Before you begin.** You need the **User** role or higher.

**Steps**

1. Tick the check boxes in front of the roles to print.
2. Click **Print** and choose **Competence Matrix**.

**Result.** A PDF downloads, in landscape, named *Competence matrix* for one role and *Competence Matrix* for several. It
starts with the number of roles, people, requirements met, expiring and gaps. Then each role has a numbered section with
its description and a table: **Person**, **Competence** (*Optional* under a competence that is not mandatory), **Needed**,
**Held**, **Expires** and **Status**. It has no sign-off block.

![FIG-09-03] caption: The printed competence matrix | shoot: Screenshot the first page of the Competence Matrix PDF | nav: ISO Compliance ▸ Resources ▸ Roles ▸ select both ▸ Print ▸ Competence Matrix | capture: The Welder and Final inspector tables with their statuses | data: Demo roles "Welder" and "Final inspector"

## 9.4 Qualifications

### What they are for

A qualification is the evidence that a person holds a competence at a level, from a date and until an expiry date:
clause 7.2 d asks you to retain documented information as evidence of competence. Attach the certificate, the test
result or the assessment to it.

`ISO Compliance ▸ Resources ▸ Qualifications` lists **Person**, **Competence**, **Level**, **Obtained On**,
**Expires On** and **Status**, soonest expiry first. Expiring lines are orange, expired lines red. Filters: **Expiring**
and **Expired**; group by **Competence** or **Person**. A Reader sees only their own qualifications here.

![FIG-09-04] caption: Qualifications, with expiring and expired ones highlighted | shoot: Screenshot the Qualifications list | nav: ISO Compliance ▸ Resources ▸ Qualifications | capture: The status badges, the orange and the red line | data: Demo: Sofia Lind's expired dye penetrant certificate, Jon Berg's MAG welding expiring in 30 days

### What the form holds

| Field | Meaning |
|---|---|
| **Person** | Who holds it. Required. |
| **Competence** | From the catalogue. Required. |
| **Level** | *Basic*, *Competent* (default) or *Expert*. |
| **Assessed By** | The user who assessed the person. |
| **Obtained On** | Default today. Required. |
| **Expires On** | Filled for you from **Obtained On** plus the competence's **Valid For (Months)** when you choose the competence or change the date; you can overwrite it. Empty: does not expire. |
| **Status** | *Valid*; *Expiring* from 60 days before the expiry date; *Expired* after it. Read-only. |
| **From Training** | Shown when the qualification was created by a training session. |
| **Company** | Shown only with several companies. |
| **Evidence** | Files: certificates, test results. Click the **Evidence** button with the paperclip to add one. |
| **Notes** | Free text. |

The HR connection adds **Employee** and **From Employee Skills** (Chapter 23).

![FIG-09-05] caption: A qualification with its evidence | shoot: Screenshot a qualification form | nav: ISO Compliance ▸ Resources ▸ Qualifications ▸ MAG welding (ISO 9606-1) · Jon Berg | capture: Person, Competence, Level, Obtained On, Expires On, Status Expiring, Evidence | data: Demo qualification of Jon Berg (attach a sample PDF first)

### Procedure: record a qualification

**Purpose.** Record that a person holds a competence, with the evidence.

**Navigation.** `ISO Compliance ▸ Resources ▸ Qualifications`

**Before you begin.** You need the **Process Owner** role or higher. The competence is in the catalogue.

**Steps**

1. Click **New**.
2. Choose the **Person** and the **Competence**.
3. Choose the **Level** and the **Assessed By** user.
4. Type **Obtained On**. **Expires On** fills itself; correct it if the certificate says otherwise.
5. Click the **Evidence** button (paperclip) and choose the certificate file.
6. Click **Save**.

**Result.** The qualification counts in the competence matrix at once.

### Procedure: renew a qualification

**Purpose.** Record a renewed certificate.

**Navigation.** `ISO Compliance ▸ Resources ▸ Qualifications`

**Before you begin.** You need the **Process Owner** role or higher.

**Steps**

1. Record the renewal as a new qualification, as in *Procedure: record a qualification*, with the new dates and the new
   certificate.
2. Open the old qualification and use **Actions ▸ Archive** if you no longer want it in the list.

**Result.** The matrix uses the new qualification. The old one keeps its evidence. A new record also gets its own expiry
notices; an old record whose expiry date you only move later does not send its notices again.

### Expiry notices

The daily scheduled action *ISO: Qualification Expiry* gives an activity *ISO: Qualification Expiry*, "*competence ·
person* expires in *days* days", due on the expiry date, 60, 30 and 7 days before a qualification expires: each notice
once. It goes to the person's user; for a person without a user account, to a **Manager** of the company (or the
administrator).

### Rules and messages

When **Expires On** is before **Obtained On**:

> A qualification cannot expire before it was obtained.

## 9.5 The competence matrix

### What it is for

The competence matrix puts every person of every active role against every competence the role requires and tells you
whether the requirement is met. It is the gap analysis of clause 7.2 and the screen auditors ask for. It is read-only:
you change it by changing roles, requirements and qualifications.

Open `ISO Compliance ▸ Resources ▸ Competence Matrix`. It opens grouped by **Role**.

| Column | Meaning |
|---|---|
| **Role** | The role. |
| **Person** | A person who holds the role. |
| **Competence** | A competence the role requires. |
| **Needed** | The level the role needs. |
| **Held** | The level of the person's qualification, empty when there is none. |
| **Expires On** | The expiry date of that qualification. |
| **Status** | See the table below. Green Met; orange Expiring and Below level; red Missing and Expired. |

The status is decided in this order:

| Status | When |
|---|---|
| **Missing** | The person has no active qualification in the competence |
| **Expired** | The qualification's expiry date is past |
| **Below level** | The level held is lower than the level needed |
| **Expiring** | The qualification expires within 60 days |
| **Met** | Otherwise |

When a person holds several qualifications in the same competence, the matrix uses the one that does not expire, or else
the one that expires last. *Missing*, *Expired* and *Below level* are gaps; they make up the **Gaps** count of the role.

| Search option | Shows |
|---|---|
| **Gaps** | Missing, Expired and Below level lines |
| **Expiring** | Expiring lines |
| Group by **Role**, **Person** | |

The **Pivot** view counts the lines per person (rows) and status (columns).

![FIG-09-06] caption: The competence matrix grouped by role | shoot: Screenshot the Competence Matrix list | nav: ISO Compliance ▸ Resources ▸ Competence Matrix | capture: Both role groups expanded, Needed, Held, Expires On and the coloured Status badges | data: Demo: Welder (Met, Expiring, Below level) and Final inspector (Met, Expired, Missing)

![FIG-09-07] caption: Competence status per person in the pivot view | shoot: Screenshot the Competence Matrix pivot | nav: ISO Compliance ▸ Resources ▸ Competence Matrix ▸ Pivot | capture: Rows per person, columns per status | data: Demo roles

### Procedure: find and close competence gaps

**Purpose.** See who lacks what, and plan the training or assessment that closes the gap.

**Navigation.** `ISO Compliance ▸ Resources ▸ Competence Matrix`

**Before you begin.** You need the **User** role or higher to see the matrix, **Process Owner** to act on it.

**Steps**

1. Click the search box and choose the **Gaps** filter.
2. Read each line's **Person**, **Competence**, **Needed** and **Status**.
3. For a person who has the competence but no record, record the qualification (section 9.4).
4. For a person who must learn it, plan a training session for the competence (section 9.6).
5. Choose the **Expiring** filter and plan the renewals the same way.

**Result.** Each line turns to *Met* as soon as a valid qualification at the needed level is recorded, by hand or by a
training session marked **Held**.

## 9.6 Training sessions

### What they are for

A training session records a training given to people and, later, whether it worked: clause 7.2 c asks you to take
actions to acquire the necessary competence and to evaluate their effectiveness. When the session is held, each attendee
gets the competence it teaches; when the effectiveness check is due, the responsible person gets an activity.

`ISO Compliance ▸ Resources ▸ Training Sessions` lists **Training**, **Competence Gained**, **Held On**,
**Attendees**, **Check Effectiveness By**, **Verdict** and **Status**, most recent first.

### What the form holds

| Field | Meaning |
|---|---|
| **Training** | The name, for example *Weld inspection to ISO 5817*. Required. |
| **Competence Gained** | The competence attendees get when the training is held. Empty: no qualification is created. |
| **Level** | Shown when a competence is chosen. The level attendees get. Default *Competent*. |
| **Trainer** | Free text: a person or a training provider. |
| **Responsible** | The user who organises the training and checks its effectiveness. Default: you. |
| **Held On** | The date of the training. Needed to mark it held. |
| **Check Effectiveness By** | The due date of the effectiveness check. When empty, set to 90 days after **Held On** when the training is marked held. |
| **Company** | Shown only with several companies. |
| Tab **Attendees** | **Attendees**: the people trained. Once held, the **Qualifications** created, with **Person**, **Competence** and **Expires On**. |
| Tab **Effectiveness** | **How Effectiveness Is Checked** (for example observation at work, a test, fewer defects), **Verdict** (*Effective*, *Partly effective*, *Not effective*) and **Effectiveness Result**. |
| Tab **Documents and Clauses** | **Documents Covered** (controlled documents of Chapter 8) and **Clauses** (Chapter 5). |

### Life cycle

```
Planned ──Held──▶ Held ──Effectiveness Checked──▶ Evaluated
Planned ──Cancel──▶ Cancelled
Evaluated ──Reopen (signed)──▶ Held
```

| Status | Button (shown when) | What the app checks | What happens |
|---|---|---|---|
| **Planned** | — | — | Every new session starts here. |
| → **Held** | **Held** (Planned) | **Held On** and at least one attendee | **Check Effectiveness By** is set if empty; each attendee who has no qualification from this session gets one in **Competence Gained**, at the session's **Level**, obtained on **Held On**, assessed by the **Responsible**, expiring after the competence's validity; the **Responsible** gets the activity *ISO: Training Effectiveness*, "Check whether *training* worked", due on **Check Effectiveness By** |
| → **Evaluated** | **Effectiveness Checked** (Held) | A **Verdict** and an **Effectiveness Result** | The effectiveness activity is marked done. The session is locked. |
| → **Cancelled** | **Cancel** (Planned) | — | The session is locked. |
| **Evaluated** → **Held** | **Reopen** (Evaluated) | **Who May Reopen** group | The **Sign** dialog opens with *Reopened*. Attendees added since get their qualification, and a new effectiveness activity is scheduled. |

A cancelled session cannot be reopened. Only a **Planned** session can be deleted.

![FIG-09-08] caption: Training sessions and their effectiveness checks | shoot: Screenshot the Training Sessions list | nav: ISO Compliance ▸ Resources ▸ Training Sessions | capture: One session in each of Planned, Held and Evaluated; Check Effectiveness By and Verdict | data: Demo sessions "MAG welding, level 2 course", "Visual weld inspection refresher", "Forklift safety"

### Procedure: plan a training

**Purpose.** Plan a training to close a competence gap.

**Navigation.** `ISO Compliance ▸ Resources ▸ Training Sessions`

**Before you begin.** You need the **Process Owner** role or higher.

**Steps**

1. Click **New**.
2. Type the **Training**.
3. Choose the **Competence Gained** and its **Level**.
4. Type the **Trainer** and choose the **Responsible**.
5. On the **Attendees** tab, choose the **Attendees**.
6. On the **Effectiveness** tab, type **How Effectiveness Is Checked**.
7. On the **Documents and Clauses** tab, choose the **Documents Covered**.
8. Click **Save**.

**Result.** The session is **Planned**. Nothing changes in the competence matrix yet.

### Procedure: record that a training was held

**Purpose.** Record the training and give the attendees their qualification.

**Navigation.** `ISO Compliance ▸ Resources ▸ Training Sessions ▸ the session`

**Before you begin.** You need the **Process Owner** role or higher. The session is **Planned**.

**Steps**

1. Type **Held On**.
2. On the **Attendees** tab, correct the **Attendees** to those who actually came.
3. Optionally type **Check Effectiveness By**; otherwise it is set to 90 days after **Held On**.
4. Click **Save**.
5. Click **Held**.

**Result.** The session is **Held**. The **Attendees** tab lists the new qualifications; the competence matrix shows the
attendees as *Met* for that competence (when the level is enough). The **Responsible** has an effectiveness activity due
on **Check Effectiveness By**.

![FIG-09-09] caption: A held training with the qualifications it created | shoot: Screenshot the Attendees tab of a held session | nav: ISO Compliance ▸ Resources ▸ Training Sessions ▸ Visual weld inspection refresher | capture: Status bar on Held, the Effectiveness Checked button, Attendees and the Qualifications list; the activity in the chatter | data: Demo session "Visual weld inspection refresher"

### Procedure: record the effectiveness check

**Purpose.** Record whether the training worked.

**Navigation.** `ISO Compliance ▸ Resources ▸ Training Sessions ▸ the session`, or the activity *Check
whether ... worked* in your activities.

**Before you begin.** You need the **Process Owner** role or higher. The session is **Held**.

**Steps**

1. Open the **Effectiveness** tab.
2. Choose the **Verdict**: *Effective*, *Partly effective* or *Not effective*.
3. Type the **Effectiveness Result**: what changed in practice, and how you know.
4. Click **Save**.
5. Click **Effectiveness Checked**.

**Result.** The session is **Evaluated** and locked, and the effectiveness activity is done. If the training was not
effective, plan another session or raise an action (Chapter 12).

![FIG-09-10] caption: The effectiveness of a training, recorded | shoot: Screenshot the Effectiveness tab of an evaluated session | nav: ISO Compliance ▸ Resources ▸ Training Sessions ▸ Forklift safety | capture: How Effectiveness Is Checked, Verdict Effective, Effectiveness Result; status Evaluated | data: Demo session "Forklift safety"

### Procedure: cancel or reopen a training

**Purpose.** Cancel a training that will not take place, or correct an evaluated one.

**Navigation.** `ISO Compliance ▸ Resources ▸ Training Sessions ▸ the session`

**Before you begin.** To cancel: **Process Owner** or higher, session **Planned**. To reopen: you are in the **Who May
Reopen** group, session **Evaluated**.

**Steps**

1. To cancel, click **Cancel**.
2. To reopen, click **Reopen**, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** A cancelled session is locked and cannot be reopened. A reopened session is back in **Held**; correct it and
click **Effectiveness Checked** again.

> [!WARNING] An evaluated session is locked evidence of clause 7.2 c. Reopening it is signed and written to the audit
> trail (Chapter 22).

### Rules and messages

When **Held** is pressed without the date or the attendees:

> Record the date and the attendees.

When **Effectiveness Checked** is pressed without a verdict or result:

> Record how effective the training was, and why.

The common workflow messages of section 7.7 (status changes, deletion, locks, signatures) apply here too.

## 9.7 Auditor qualifications

### What they are for

Internal auditors must be competent and objective (ISO 9001 clause 9.2.2, ISO 19011 clause 7). An auditor qualification
records which user may audit which standards, whether as lead auditor, and until when. Audits check it: a first-party
audit cannot be planned when a lead auditor or auditor of its team has no valid qualification (Chapter 18).

`ISO Compliance ▸ Resources ▸ Auditor Qualifications` lists **Auditor**, **Standards**, **Lead Auditor**,
**Valid Until** and **Valid**; lapsed qualifications are greyed.

### What the form holds

| Field | Meaning |
|---|---|
| **Auditor** | The user. Required. |
| **Standards** | The standards the auditor may audit. Empty: every standard. |
| **Lead Auditor** | Ticked: may lead an audit. |
| **Valid Until** | The end of the qualification. Empty: no end. |
| **Valid** | Ticked while **Valid Until** is empty, today or later. Read-only. |
| **Company** | Shown only with several companies. |
| **Evidence** | Course certificates, records of audits done. |
| **Training and Experience** | Free text, for example *Lead auditor course (40 h), 12 audits.* |

For an audit, a team member counts as qualified when they have a qualification in the audit's company, valid on the
audit's start date, for the audit's standard (or for every standard), and, for the lead auditor, with **Lead Auditor**
ticked.

![FIG-09-11] caption: Who may audit what | shoot: Screenshot the Auditor Qualifications list | nav: ISO Compliance ▸ Resources ▸ Auditor Qualifications | capture: Auditor, Standards ISO 9001, Lead Auditor, Valid Until, Valid | data: Demo qualifications of Mitchell Admin (lead) and Marc Demo

### Procedure: qualify an internal auditor

**Purpose.** Allow a user to be put on audit teams.

**Navigation.** `ISO Compliance ▸ Resources ▸ Auditor Qualifications`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Click **New**.
2. Choose the **Auditor**.
3. Choose the **Standards**, or leave it empty for all.
4. Tick **Lead Auditor** if the user may lead audits.
5. Type **Valid Until**.
6. Click the **Evidence** button (paperclip) and choose the course certificate.
7. Type the **Training and Experience**.
8. Click **Save**.

**Result.** The user counts as qualified on audit teams until **Valid Until**. When the date passes, the line is greyed
and **Valid** is unticked.

The message an audit shows when a team member has no valid qualification:

> No valid auditor qualification for *users* (Competence › Auditor Qualifications).

## 9.8 The communication plan

### What it is for

Clause 7.4 asks you to decide what you communicate, when, with whom, how and who does it, internally and externally. Each
line of the communication plan answers those questions for one subject, and tells its owner when it is due next.

### What the screen holds

Open `ISO Compliance ▸ Resources ▸ Communication Plan`. The list is edited in place, internal lines first.

| Field | Meaning |
|---|---|
| **What** | The subject, for example *Quality KPIs and objectives*. Required. |
| **Direction** | *Internal* (default) or *External*. |
| **To Whom** | The audience, for example *All staff*. Required. |
| **How** | *Meeting* (default), *Email*, *Notice board*, *Intranet or portal*, *Report* or *Other*. |
| **How Often** | *Weekly*, *Monthly* (default), *Quarterly*, *Yearly* or *When needed*. |
| **Who** | The user who does it. Default: you. Gets the reminders. |
| **Last Done** | When it last happened. |
| **Next Due** | When it is due next. Set by **Done Today**, or typed. |
| **Done Today** (button) | Records that it happened today. |

![FIG-09-12] caption: The communication plan | shoot: Screenshot the Communication Plan list | nav: ISO Compliance ▸ Resources ▸ Communication Plan | capture: Internal and external lines, How Often, Last Done, Next Due and the Done Today buttons | data: Demo lines "Quality KPIs and objectives", "Management review results", "Status of open complaints", "Changes to legal requirements"

### Procedure: add a line to the communication plan

**Purpose.** Plan a recurring communication.

**Navigation.** `ISO Compliance ▸ Resources ▸ Communication Plan`

**Before you begin.** You need the **Process Owner** role or higher.

**Steps**

1. Click **New**. A new line opens.
2. Type **What**.
3. Choose the **Direction**.
4. Type **To Whom**.
5. Choose **How** and **How Often**.
6. Choose **Who**.
7. Type the first **Next Due** date.
8. Click **Save**.

**Result.** The line is in the plan. A week before **Next Due**, **Who** gets a reminder.

### Procedure: record that a communication took place

**Purpose.** Keep the evidence that the communication happened and set the next date.

**Navigation.** `ISO Compliance ▸ Resources ▸ Communication Plan`

**Before you begin.** You need the **Process Owner** role or higher.

**Steps**

1. On the line, click **Done Today**.

**Result.** **Last Done** shows today. **Next Due** moves to today plus one week, one month, three months or one year,
following **How Often**; for *When needed* it is cleared. The open reminder activity of the line, if any, is marked done
with the feedback "Done on *date*". The change is tracked in the line's history and the audit trail.

### Reminders

The daily scheduled action *ISO: Review Reminders* gives **Who** an activity *ISO: Review*, "Review *What → To Whom*",
due on **Next Due**, from seven days before it, one at a time. **Done Today** closes it.

# 10 Measuring equipment and calibration

## 10.1 What this area is for

Results are only as good as the instruments that measured them. ISO 9001 clause 7.1.5 (and clause 9.1.1 of ISO 14001 and
ISO 45001) asks you to calibrate measuring equipment at set intervals against traceable standards, to keep it identified
and protected, and, when an instrument is found out of tolerance, to decide whether earlier results are still valid. The
app keeps the register of measuring equipment, records every calibration with the error *as found* and *as left*, and turns
an out-of-tolerance finding into an impact assessment that a person must decide and sign before the instrument is used
again.

Open `ISO Compliance ▸ Resources ▸ Equipment and Calibration`. It has three menus:

| Menu | Holds |
|---|---|
| **Measuring Equipment** | The register: one record per instrument, gauge, test rig or measuring software |
| **Calibrations** | Every calibration of every instrument |
| **Out-of-Tolerance Assessments** | The impact assessments opened by calibrations found out of tolerance |

| Role | Equipment | Calibrations | Out-of-tolerance assessments |
|---|---|---|---|
| **Reader**, **Top Management** | Read | Read | Read |
| **User** and above (Process Owner, Document Controller, Auditor) | Register and change | Record and confirm | Assess, decide (with a signature) and raise a nonconformity |
| **Manager**, **Administrator** | Also delete | Also delete (draft only) | Also delete (open only) |

```
Register equipment ──▶ Record Calibration ──Confirm──▶ within tolerance: next due date moves on
                                              │
                                              └─ out of tolerance as found:
                                                   equipment ▶ Out of Tolerance
                                                   + Out-of-Tolerance Assessment (open)
                                                         │  list affected measurements, decide, sign
                                                         ├─ Raise Nonconformity (re-check, recall, concession)
                                                         ▼
                                                 Return to Service (last calibration left it within tolerance)
```

## 10.2 Measuring equipment

### What the form holds

| Field | Meaning |
|---|---|
| **Equipment ID** | The identification on the instrument, above the title, for example *CAL-001*. Required; unique per company. The equipment shows as *[CAL-001] Digital caliper 0-150 mm*. |
| **Description** | What it is, for example *Digital caliper 0-150 mm*. Required. |
| **Kind** | *Gauge*, *Measuring instrument* (default), *Test equipment*, *Measuring software* or *Other*. |
| **Serial No.** | The manufacturer's serial number. Searchable. |
| **Location** | Where it is kept or used, for example *Final inspection*. |
| **Process** | The process that uses it (Chapter 6). |
| **Responsible** | Who looks after it. Default: you. Receives the calibration reminders. |
| **Range** | For example *0-150 mm*. |
| **Unit** | For example *mm*, *bar*, *°C*. Shown next to the errors on a calibration. |
| **Tolerance (±)** | The largest acceptable error, in the unit above. Required, greater than zero. |
| **Uncertainty (±)** | The measurement uncertainty, for information. |
| **Calibrate Every (Days)** | The calibration interval. Default 365; greater than zero. |
| **Last Calibrated** | The date of the latest confirmed calibration. Read-only. |
| **Next Due** | **Last Calibrated** plus the interval. Read-only; empty until the first calibration. |
| **Out of Use Since** | Shown when the equipment is not in service: the last day it could be used before it left service. Read-only. |
| **Calibration** | *Calibrated*, *Due soon* (next due within 14 days), *Overdue* (next due date past) or *Never calibrated*. |
| **Company** | Shown with several companies. |
| Tab **Calibrations** | Every calibration with reference, date, error as found and as left, tolerance, result and status. Rows found out of tolerance are red. |
| Tab **Out-of-Tolerance Assessments** | Shown once there is one: reference, window, decision and status. |
| Tab **Clauses** | Usually 7.1.5.1 and 7.1.5.2 (Chapter 5, section 5.9). |

A red banner reads *"Found out of tolerance: do not use it until the impact assessment is decided and it is back within
tolerance."* while the status is **Out of Tolerance**. Changes to the ID, description, serial number, location, tolerance,
uncertainty, interval, responsible and process are tracked and written to the audit trail.

The list shows **Equipment ID**, **Description**, **Location**, **Tolerance (±)**, **Unit**, **Last Calibrated**, **Next
Due**, the **Calibration** badge and the **Status** badge. Filters: **Due Soon**, **Overdue**, **Out of Tolerance**; group by
**Status** or **Kind**.

![FIG-10-01] caption: The measuring equipment register | shoot: Screenshot the Measuring Equipment list | nav: ISO Compliance ▸ Resources ▸ Measuring Equipment | capture: The five instruments with Next Due, the Calibration badges (Calibrated, Due soon) and the Status badges (In Service, Out of Tolerance) | data: Demo equipment CAL-001, MIC-001, TH-001, PG-001, WG-001

### Statuses

| Status | Meaning | Reached by |
|---|---|---|
| **In Service** | Usable. Every new instrument starts here. | **Return to Service** |
| **Out of Tolerance** | Found out of tolerance at calibration; not to be used. | Confirming a calibration found out of tolerance while the equipment was in service (automatic) |
| **Out of Service** | Taken out of use: broken, lost, sent to the laboratory, retired. | **Take Out of Service** |

| Button | Shown | Who | What it checks | What it does |
|---|---|---|---|---|
| **Record Calibration** | Always | **User** and above | — | Opens a new calibration for this equipment (section 10.3) |
| **Take Out of Service** | In Service, Out of Tolerance | **User** and above | — | Status **Out of Service**; sets **Out of Use Since** to today unless already set |
| **Return to Service** | Out of Tolerance, Out of Service | **User** and above | Every out-of-tolerance assessment of the equipment is **Decided**; the latest confirmed calibration left it within tolerance; coming back from **Out of Service**, that calibration is dated on or after the day it left service | Status **In Service**; clears **Out of Use Since** |
| **Calibration Log** | Always | Anyone who can read it | — | Prints the calibration log (section 10.5) |

Every status change is written to the audit trail with its reason. None needs a signature.

![FIG-10-02] caption: A pressure gauge found out of tolerance | shoot: Screenshot the equipment form | nav: ISO Compliance ▸ Resources ▸ Measuring Equipment ▸ [PG-001] Pressure gauge 0-16 bar | capture: Header buttons, status bar on Out of Tolerance, the red banner, Tolerance, Calibrate Every (Days) 180, Out of Use Since, and the Calibrations and Out-of-Tolerance Assessments tabs | data: Demo equipment PG-001, found 0.6 bar out with a tolerance of ±0.25 bar

### 10.2.1 Procedure: register a measuring instrument

**Purpose.** Add an instrument to the register so it is calibrated on time.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** You need the **User** role or higher.

**Steps**

1. Click **New**.
2. Type the **Equipment ID**, for example *GAUGE-012*, and the **Description**.
3. Choose the **Kind**, type the **Serial No.** and the **Location**.
4. Choose the **Process** and the **Responsible**.
5. Type the **Range** and the **Unit**.
6. Type the **Tolerance (±)** and, if known, the **Uncertainty (±)**.
7. Type **Calibrate Every (Days)**, for example *365*.
8. In the **Clauses** tab, link *7.1.5.1* and *7.1.5.2*.
9. Save.

**Result.** The instrument is **In Service** with **Calibration** *Never calibrated*. Record its first calibration (procedure
10.3.1) before relying on it.

> [!IMPORTANT] An instrument that has never been calibrated has no **Next Due** date, so it gets no reminder. Use the
> **Calibration** column (red *Never calibrated*) to find such instruments.

## 10.3 Calibrations

A calibration records the largest error measured before any adjustment (**Error As Found**) and after it (**Error As
Left**). The app compares both, as absolute values, with the tolerance the equipment had on the day.

The Calibrations list has filters for **Draft**, **Done**, **Out of Tolerance**, **Adjusted**, **External Laboratory** and
**Calibrated On**, and groups by **Equipment**, **Result**, **Status** and **Month**. The Auditor Qualifications and
Communication Plan lists (Chapter 9) have their own filters, such as **Lead Auditors**, **Valid**, **Expired**, **My
Communications**, **Internal** and **External**.

### What the form holds

| Field | Meaning |
|---|---|
| **Reference** | Numbered *CAL/year/nnnn* on save. |
| **Equipment** | The instrument. |
| **Calibrated On** | Date of the calibration. Default today. |
| **Calibrated By** | The person who calibrated. Default: you. |
| **External Laboratory** | Ticked when a laboratory calibrated it. |
| **Laboratory** | Shown and required when **External Laboratory** is ticked. |
| **Certificate No.** | The calibration certificate number. Required for an external calibration. |
| **Certificate** | The certificate file. |
| **Traceable To** | The reference or national standard used, for example *Gauge blocks set GB-01*. |
| **Error As Found** | The largest error measured before any adjustment, in the equipment's unit. |
| **Error As Left** | The largest error after adjustment. Equal to **Error As Found** when nothing was adjusted. |
| **Tolerance (±)** | Copied from the equipment while the calibration is a draft. You may correct it for this calibration. |
| **Result** | *Within tolerance*, *Within tolerance, adjusted* or *Out of tolerance as found* (table below). |
| **Out-of-Tolerance Assessment** | Shown when confirming opened one. |
| **Company** | Shown with several companies. |

| Result | When |
|---|---|
| **Out of tolerance as found** | The error as found is larger than the tolerance |
| **Within tolerance, adjusted** | The error as found is within tolerance and the error as left differs from it |
| **Within tolerance** | The error as found is within tolerance and nothing was adjusted |

While a draft shows **Out of tolerance as found**, a red banner warns: *"Out of tolerance as found: confirming opens an
impact assessment and takes the equipment out of use."*

![FIG-10-03] caption: An external calibration with the laboratory certificate | shoot: Screenshot a confirmed calibration | nav: ISO Compliance ▸ Resources ▸ Calibrations ▸ the calibration of TH-001 | capture: External Laboratory, Laboratory, Certificate No., Traceable To, the errors with their unit, Tolerance and the Result badge | data: Demo calibration of TH-001 Paint booth thermometer by Nordic Metrology Lab, certificate NML-2026-0415

### Life cycle

| Status | Button | Checks | Result |
|---|---|---|---|
| **Draft** | **Confirm** | For an external calibration, **Laboratory** and **Certificate No.** are filled; a tolerance is set | **Done**; locked. The equipment's **Last Calibrated** and **Next Due** move on. If the result is **Out of tolerance as found**, see section 10.4. |
| **Draft** | **Cancel** | — | **Cancelled**; locked. It does not count for the equipment. |

> [!WARNING] A confirmed or cancelled calibration is locked and cannot be reopened or deleted. Check the errors, the date
> and the certificate before you click **Confirm**. A wrong calibration is corrected by recording a new one.

### 10.3.1 Procedure: record an in-house calibration

**Purpose.** Record a calibration done by your own staff.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** You need the **User** role or higher. The reference standard you used is traceable.

**Steps**

1. Open the instrument.
2. Click **Record Calibration**.
3. Check **Calibrated On** and **Calibrated By**.
4. Type **Traceable To**, for example *Gauge blocks set GB-01*.
5. Type the **Error As Found**.
6. If you adjusted the instrument, type the **Error As Left**; otherwise type the same value as found.
7. Check the **Result**.
8. Click **Confirm**.

**Result.** The calibration is **Done**. Back on the instrument (breadcrumb), **Last Calibrated**, **Next Due** and the
**Calibration** badge are updated. An open *ISO: Calibrate* reminder is not closed by itself: mark it done.

### 10.3.2 Procedure: record a laboratory calibration

**Purpose.** Record a calibration done by an external laboratory, with its certificate.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** You need the **User** role or higher, and the laboratory's certificate.

**Steps**

1. Open the instrument.
2. Click **Record Calibration**.
3. Set **Calibrated On** to the date on the certificate.
4. Tick **External Laboratory**.
5. Choose the **Laboratory**, for example *Nordic Metrology Lab*.
6. Type the **Certificate No.** and upload the **Certificate**.
7. Type **Traceable To**, for example *National temperature standard*.
8. Type **Error As Found** and **Error As Left** from the certificate.
9. Click **Confirm**.

**Result.** The calibration is **Done**, with the certificate kept on it. The laboratory and certificate number print on the
calibration log.

### 10.3.3 Procedure: cancel a calibration entered by mistake

**Purpose.** Remove a draft calibration from the equipment's history without deleting it.

**Navigation.** `ISO Compliance ▸ Resources ▸ Calibrations`

**Before you begin.** The calibration is a **Draft**.

**Steps**

1. Open the calibration.
2. Click **Cancel** in the header.

**Result.** The calibration is **Cancelled** and locked; it does not count for **Last Calibrated**. A **Manager** may instead
delete a draft.

## 10.4 Out-of-tolerance assessments

When a calibration is confirmed with **Out of tolerance as found**, every measurement made with the instrument since its
previous good calibration may be wrong. The app opens an **Out-of-Tolerance Assessment** for that period, and the instrument
may not return to service until a person has listed what was measured, decided what follows and signed the decision.
Assessments are only opened this way: their list has no **New** button.

### What happens on confirmation

| Situation | What the app does |
|---|---|
| The equipment was **In Service** | Opens an assessment for the period from the previous calibration to this one, sets **Out of Use Since** to the calibration date and moves the equipment to **Out of Tolerance** with the reason *"Out of tolerance as found in CAL/…"*. |
| The equipment was already **Out of Service** or **Out of Tolerance**, and was used after the previous calibration | Opens an assessment for the period from the previous calibration to the day it left service. The status does not change. |
| The equipment has not been used since the previous calibration (it left service on or before that date) | No assessment: that calibration's own result covers the period. |
| No previous calibration | The period has no start (**Used Since** is empty). |

### What the form holds

| Field | Meaning |
|---|---|
| Smart button **Nonconformities** | Shown once a nonconformity was raised from the assessment; opens them. |
| Smart button **Signatures** | Shown once signed (Chapter 22). |
| **Reference** | Numbered *OOT/year/nnn*. |
| **Equipment**, **Calibration** | The instrument and the calibration that found the error. Read-only. |
| **Error As Found**, **Tolerance (±)** | From the calibration. |
| **Used Since** | The previous calibration; empty when there was none. Editable while open. |
| **Used Until** | This calibration, or the day it left service. Editable while open. |
| **Responsible** | The equipment's **Responsible** at the time. Editable while open. |
| **Signature** | Shown once signed: *Signature valid* or *Signature broken*. |
| **Company** | Shown with several companies. |
| **Measurements Affected** | The inspections, lots, orders and test results measured with the instrument in the period. Required to decide. |
| **Decision** | *No impact: results remain valid*, *Re-check affected results*, *Recall or hold affected products* or *Accept with the customer's concession*. Required to decide. |
| **Reasoning** | Why the decision is right for those measurements. Required to decide. |

The list shows **Reference**, **Equipment**, **Used Since**, **Used Until**, **Decision**, **Responsible** and the
**Status** badge (red *Open*, green *Decided*).

![FIG-10-04] caption: A decided and signed out-of-tolerance assessment | shoot: Screenshot the assessment form | nav: ISO Compliance ▸ Resources ▸ Out-of-Tolerance Assessments ▸ the assessment of WG-001 | capture: Status bar on Decided, Signatures smart button, Equipment, Calibration, Error As Found 0.3 against Tolerance 0.1, the window, Measurements Affected, Decision and Reasoning | data: Demo assessment of WG-001 Weld gauge set, decision "No impact: results remain valid"

### Life cycle

| Status | Button | Who | Checks | Result |
|---|---|---|---|---|
| **Open** | **Decide** | **User** and above, with a signature *Verified* when the company requires it | **Measurements Affected**, **Decision** and **Reasoning** are filled | **Decided**; locked and signed |
| **Open** or **Decided** | **Raise Nonconformity** | **User** and above | Shown when the **Decision** is *Re-check*, *Recall or hold* or *Accept with the customer's concession* | Creates a nonconformity and opens it (below) |

**Raise Nonconformity** creates a nonconformity with the title *"Measured with [PG-001] Pressure gauge 0-16 bar out of
tolerance"*, **Source** *Calibration*, type *product*, the **Measurements Affected** as its description, the equipment's
process, the assessment's **Responsible** (or you, when it has none) as owner, and the equipment as its reference. The nonconformity is then
handled as in Chapter 11.

> [!NOTE] Each click on **Raise Nonconformity** creates a new nonconformity. Check the **Nonconformities** smart button
> first.

### 10.4.1 Procedure: assess and decide an out-of-tolerance finding

**Purpose.** Decide whether results measured with a faulty instrument are still valid, and put it back in use.

**Navigation.** `ISO Compliance ▸ Resources ▸ Out-of-Tolerance Assessments`

**Before you begin.** You need the **User** role or higher, and your login and password for the signature. Gather the
inspection records, lots and orders measured with the instrument in the period.

**Steps**

1. Open the **Open** assessment, for example the one of *[PG-001] Pressure gauge 0-16 bar*.
2. Check **Used Since** and **Used Until**; correct them if the instrument left use on another day.
3. Type **Measurements Affected**, for example *Pressure tests of hydraulic frames, orders 4410 to 4432.*
4. Choose the **Decision**, for example *Re-check affected results*.
5. Type the **Reasoning**.
6. Save.
7. If the decision is not *No impact*, click **Raise Nonconformity**, complete the nonconformity, and return with the
   breadcrumb.
8. Click **Decide**.
9. In the **Sign** window, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** The assessment is **Decided**, locked and signed. The instrument can now return to service.

### 10.4.2 Procedure: return an instrument to service

**Purpose.** Put an instrument back in use after an out-of-tolerance finding or a period out of service.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** You need the **User** role or higher. Every out-of-tolerance assessment of the instrument is
**Decided**. Its latest calibration left it within tolerance (**Error As Left** within the tolerance); after **Out of
Service**, that calibration is dated on or after the day it left service.

**Steps**

1. Open the instrument.
2. If needed, record a new calibration (procedure 10.3.1 or 10.3.2).
3. Click **Return to Service**.

**Result.** The status is **In Service** and **Out of Use Since** is cleared. If a condition is not met, the app says which
one (section 10.8).

### 10.4.3 Procedure: take an instrument out of service

**Purpose.** Stop an instrument from being used: damaged, lost, sent away for calibration or retired.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** You need the **User** role or higher.

**Steps**

1. Open the instrument.
2. Click **Take Out of Service**.
3. In the chatter, log a note saying why, for example *Sent to the laboratory*.

**Result.** The status is **Out of Service** and **Out of Use Since** shows today (or the earlier date it left use). A
calibration found out of tolerance afterwards only covers the period up to that date. A retired instrument can then be
archived with **Action ▸ Archive**.

## 10.5 The calibration log

The **Calibration Log** button on an instrument (also under the **Print** menu, for several instruments selected in the
list) prints a PDF named *Calibration log - WG-001* with:

- the tolerance, interval, last calibration, next due date and the number of out-of-tolerance assessments;
- the equipment ID, status, serial number, location, range, uncertainty, responsible and process;
- every confirmed calibration in date order: reference, date, laboratory or person, certificate (with what it is traceable
  to), error as found and as left, result; or *No calibration yet*;
- if any, the out-of-tolerance assessments: reference, period of use, measurements affected, decision and reasoning, status;
- the sign-off block (Chapter 25).

The evidence pack includes the calibration log of each instrument (Chapter 21).

![FIG-10-05] caption: The calibration log of a weld gauge with its out-of-tolerance assessment | shoot: Screenshot the PDF | nav: ISO Compliance ▸ Resources ▸ Measuring Equipment ▸ [WG-001] Weld gauge set ▸ Calibration Log | capture: The header line, the two calibrations (the second by Nordic Metrology Lab, certificate NML-2026-0533) and the out-of-tolerance table | data: Demo equipment WG-001 Weld gauge set

### 10.5.1 Procedure: print the calibration log

**Purpose.** Give an auditor or customer the calibration history of an instrument.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** None.

**Steps**

1. Open the instrument.
2. Click **Calibration Log**.

**Result.** The PDF downloads.

## 10.6 Reminders and where the figures show up

| What | When | Result |
|---|---|---|
| Scheduled action *ISO: Calibration Due* | Every day | For each instrument **In Service** whose **Next Due** is within 14 days or past, and that has no open reminder: an activity *ISO: Calibrate* for the **Responsible** (or the creator), due on the next due date, with the summary *"Calibrate [CAL-001] Digital caliper 0-150 mm"*. Instruments out of tolerance or out of service get none. |
| Dashboard | Always | Overdue calibrations are counted on the dashboard (Chapter 19). |
| Management review | When the inputs are collected | Overdue calibrations are one of the review inputs (Chapter 20). |

## 10.7 Connections that change these screens

| Connection | What it adds | Chapter |
|---|---|---|
| Maintenance | On the equipment: **Maintenance Equipment**, **Calibration Team**, a **Request Calibration** button that creates (or opens) a preventive maintenance request, and a **Requests** smart button; requests created ahead of the due date; **Record Calibration** on the maintenance request | 23 |
| Inventory | On the out-of-tolerance assessment: the lots measured with the instrument | 23 |
| Quality (Enterprise) | Quality control points name the equipment they need; checks wait for calibrated equipment | 24 |
| Planning (Enterprise) | A **Plan Calibration** button that plans the calibration as a shift | 24 |
| Gantt (Enterprise) | A calibration schedule as a Gantt chart | 24 |

## 10.8 Rules and messages

| Message | Cause |
|---|---|
| "Equipment IDs are unique per company." | Two instruments with the same **Equipment ID** |
| "Tolerance and calibration interval must be greater than zero." | **Tolerance (±)** or **Calibrate Every (Days)** is 0 or negative |
| "Record the laboratory and its certificate number." | **Confirm** on an external calibration without **Laboratory** or **Certificate No.** |
| "The equipment has no tolerance." | **Confirm** with **Tolerance (±)** at 0 |
| "*calibration* is locked. Reopen it to change: *fields*" | Editing a confirmed or cancelled calibration |
| "Locked records cannot be deleted." | Deleting a confirmed or cancelled calibration, or a decided assessment |
| "List the affected measurements, then record the decision and its reasoning." | **Decide** without **Measurements Affected**, **Decision** or **Reasoning** |
| "Moving *record* to Decided needs a signature." | The signature step was bypassed (Chapter 22) |
| "Decide the out-of-tolerance assessment *reference* first." | **Return to Service** while an assessment is **Open** |
| "The last calibration must leave *equipment* within tolerance." | **Return to Service** when there is no confirmed calibration, or the latest one left an error beyond the tolerance |
| "Calibrate *equipment* again before returning it to service." | **Return to Service** from **Out of Service** without a calibration dated on or after the day it left service |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting an instrument that is not **In Service**, or a calibration that is not a draft |

{{PART|V|Operation|Nonconformities, root causes and corrective actions, complaints and concerns, suppliers.}}

# 11 Nonconformities

## 11.1 What the nonconformity register is for

A nonconformity is a requirement that was not met: a cracked weld, a wrong label, a procedure nobody followed. The
register records each one, from the moment it is found to the signed closure. You contain it, decide what happens to
the affected items, find the root cause, plan and carry out actions, check that they worked, and close it. This serves
ISO 9001 clause 8.7 (control of nonconforming outputs) and clause 10.2 (nonconformity and corrective action).

Open `ISO Compliance ▸ Quality ▸ Nonconformities`.

### Who may do what

| Role | What they may do with nonconformities |
|---|---|
| **Reader** | Raise a nonconformity and read the ones they raised. They cannot change it after saving. |
| **User**, **Process Owner**, **Document Controller**, **Auditor** | Read and edit every nonconformity of their companies, press every status button, add dispositions and actions, sign. They cannot delete, and they do not see costs. |
| **Top Management** | Read every nonconformity, see the **Cost** button and the **Costs** tab (read only), open `Reporting ▸ Nonconformity Analysis`. Like a Reader, they may raise a nonconformity. |
| **Manager** | Everything a User may do, plus record costs or tick **No Costs to Record**, and delete a nonconformity that is still **Raised**. |
| **Administrator** | Everything a Manager may do. By default the only role that may reopen a closed nonconformity (Settings ▸ **Who May Reopen**, Chapter 4). |

> [!IMPORTANT] A nonconformity cannot be closed until its costs are recorded or **No Costs to Record** is ticked, and
> only a **Manager** (or Administrator) may do either. Plan for a Manager to settle the costs before the responsible
> User tries to close.

## 11.2 The Nonconformities list

The menu opens a list with the **Open** filter on, so closed and cancelled nonconformities are hidden. Remove the filter
to see them; they are shown in grey.

| Column | Meaning |
|---|---|
| **Reference** | The number, for example *NCR/2026/0003*. Given when you save. |
| **Nonconformity** | The short title. |
| **Source** | Where it was found (see the field table in 11.3). |
| **Process** | The process where it happened. |
| **Customer or Supplier** | Hidden by default; show it from the optional columns. |
| **Item Reference** | Hidden by default. |
| **Detected On** | The date it was found. |
| **Severity** | Badge: *Minor* blue, *Major* orange, *Critical* red. |
| **Repeat Of** | Hidden by default; the earlier nonconformity this one repeats. |
| **Responsible** | The person who handles it. |
| **Status** | Badge with the current status. |

The view switcher also offers the **board** (a Kanban view, below), a **Graph** (nonconformities per month, stacked by
source) and a **Pivot** (processes against severity).

Search and filter:

- Search by **Reference**, **Nonconformity**, **Item Reference**, **Customer or Supplier**, **Process** or
  **Responsible**.
- Filters: **Open**, **My Nonconformities**, **Repeats**, **Containment Not Verified**, **Waiting for Verification**,
  **Actions Overdue**, **Major and Critical**, **Detected On**, **Archived**.
- Group by: **Status**, **Source**, **Severity**, **Process**, **Month**.

### The board

The Kanban view is the nonconformity board. A row of tiles above the columns counts the open nonconformities you may
see. Each tile is the search filter of the same name: click it to turn the filter on, click it again to turn it off. The
counts do not change while filters are on.

| Tile | Counts the open nonconformities that | Filter |
|---|---|---|
| **Major and critical open** | are major or critical | **Major and Critical** |
| **Containment not verified** | are Raised or Contained and whose containment is not verified | **Containment Not Verified** |
| **Waiting for verification** | are in **Verifying** | **Waiting for Verification** |
| **Repeats** | repeat an earlier one | **Repeats** |
| **Actions overdue** | have an action planned or in progress past its due date | **Actions Overdue** |

Every open status has a column, even when it is empty: **Raised**, **Contained**, **Investigating**, **Action** and
**Verifying**. Each card shows:

- a coloured left edge for the severity (blue minor, amber major, red critical), the reference and the severity badge;
- the title, the source and the process;
- **Next:** what has to happen next, for example *Contain it*, *Start the investigation*, *Plan the actions*, *Verify the
  actions* or *Close the nonconformity*;
- a green bar of the actions verified effective, when it has actions;
- chips: the days it has been open, **Repeat**, **Action overdue** and **Supplier asked** (a supplier corrective action was
  requested), and the responsible person's avatar.

![FIG-11-01] caption: The Nonconformities list with the Open filter | shoot: Screenshot the Nonconformities list | nav: ISO Compliance ▸ Quality ▸ Nonconformities | capture: The open nonconformities with severity and status badges | data: Demo NCRs "Cracked fillet welds on frame type B", "Cracked weld on frame FR-B12, lot 2618", "Porous castings at machining", "Frames scratched in transport: no corner protection"

![FIG-11-02] caption: The nonconformity board: tiles of the day and one column per open status | shoot: Screenshot the Nonconformities board | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Kanban view | capture: The five tiles, the columns Raised to Verifying, cards with severity edge, Next step, action bar and chips | data: The demo NCRs

> [!NOTE] Dragging a card to another column runs the same checks as the buttons. A step that needs a signature (for
> example **Closed**) cannot be done by dragging: you see "Moving *record* to *status* needs a signature." Use the
> button on the form instead.

## 11.3 What the form holds

### Header buttons

The buttons change with the status. Every button is described as a procedure in 11.6.

| Button | Shown when |
|---|---|
| **Contained** | Status **Raised** |
| **Containment Verified** | Status **Contained** and the containment is not verified yet |
| **Investigate** | Status **Contained** and the containment is verified |
| **Root Cause Analysis** | Status **Investigating** and no analysis is linked |
| **Add Action** | Status **Investigating** or **Action** |
| **Actions Planned** | Status **Investigating** |
| **Actions Implemented** | Status **Action** |
| **Close** | Status **Verifying** |
| **Request Supplier Action** | Not closed or cancelled, **Customer or Supplier** is set and **Source** is *Supplier* |
| **Back** | Status **Investigating**, **Action** or **Verifying** |
| **Cancel** | Status **Raised** or **Contained** |
| **Reopen** | Status **Closed** |
| **Print** | Always |

The status bar shows **Raised**, **Contained**, **Investigating**, **Action**, **Verifying** and **Closed**.
**Cancelled** appears only on a cancelled nonconformity.

### Smart buttons

| Button | Shown when | Opens |
|---|---|---|
| **Actions** | The nonconformity has actions | Its corrective actions (Chapter 12) |
| **SCARs** | A supplier corrective action was requested | Its supplier corrective action requests (Chapter 14) |
| **Repeats** | It repeats an earlier one, or later ones repeat it | The whole chain of repeats: every nonconformity it repeats or that repeats it, directly or through another. The number counts the others in the chain. |
| **Cost** | Always, for **Top Management** and **Manager** | Its cost entries (Chapter 12) |
| **Signatures** | It has been signed | Its signatures (Chapter 22) |

### Where it stands

Under the title of a saved nonconformity, a header shows where it stands:

- **Step bar**: **Raised**, **Contained**, **Investigating**, **Action**, **Verifying**, **Closed**. Steps done are green,
  the current step is highlighted, and each step reached shows the date it was reached (Raised shows the **Detected On**
  date).
- **Key figures**: **Severity** with the source, **Affected** with the unit and item reference, **Actions** verified
  effective out of all actions (not cancelled) with a bar, **Cost** (only for **Top Management** and **Manager**) and
  **Repeats**, with the nonconformity it repeats.
- **Next step**: what to do next and the list of what the next button waits for. A green check marks what is done and a
  red cross what is still missing. The list holds the same checks the button makes, so when every line has a check the
  button works. On a closed or cancelled nonconformity the box shows the status only.

| Status | Next step | What it waits for |
|---|---|---|
| **Raised** | Contain it | Containment recorded; someone is responsible |
| **Contained** | Start the investigation | Containment verified as working |
| **Investigating** | Plan the actions | A concluded root cause analysis (major, critical or repeat), or for a minor one an analysis or a reason why none is needed; at least one correction or corrective action |
| **Action** | Verify the actions | Every action implemented; proposed dispositions approved or cancelled |
| **Verifying** | Close the nonconformity | Every action effective, or its effectiveness check date; every disposition carried out; costs recorded, or none to record |

![FIG-11-12] caption: The header of a nonconformity: step bar, key figures and next step | shoot: Screenshot the top of a nonconformity in Verifying | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked fillet welds on frame type B | capture: The step bar with dates, the five key figures and the Next step box with one action still waiting for its effectiveness check | data: Demo NCR "Cracked fillet welds on frame type B"

### The repeat banner

When the app finds that this nonconformity repeats an earlier one, an orange banner shows above the title: **Repeat of**
followed by the earlier nonconformity, and the text "A root cause analysis is required", with ", and the severity was
raised one level" when the app raised the severity. See 11.5.

### Main fields

| Field | Meaning |
|---|---|
| **Reference** | The number, shown above the title. Read-only. |
| **Nonconformity** | The title, for example *Cracked fillet welds on frame type B*. Required. |
| **Source** | Where it was found: *Audit*, *Customer complaint*, *Supplier*, *Process check* (default), *Product inspection*, *Incident*, *Concern*, *Calibration*, *Other*, and *Compliance evaluation* (set by a compliance evaluation, Chapter 15). Required. |
| **Type** | *Product or service* (default), *Process* or *Management system*. Required. |
| **Severity** | *Minor* (default), *Major* or *Critical*, as radio buttons. Major and critical nonconformities need a concluded root cause analysis. |
| **Detected On** | The day it was found. Defaults to today. Required. |
| **Detected By** | Defaults to you. |
| **Responsible** | The person who handles it. Needed before **Contained**. |
| **Process** | The process where it happened. Used to detect repeats. |
| **Customer or Supplier** | The customer who received, or the supplier who delivered, the nonconforming output. Needed for **Request Supplier Action**. |
| **Item Reference** | Part number, drawing or service reference. The same reference again within the repeat window is flagged as a repeat. Spaces before and after are removed. |
| **Quantity Affected** / **Unit** | How many items are affected, and the unit (default *Units*). |
| **Related Document** | The record this nonconformity is about: choose the kind (*Contact*, *Task*, *Equipment*, *Document*, *Process*, *Audit*, and with the Environment or OH&S features *Compliance Obligation* or *Incident*), then the record. |
| **Complaint** | Shown when the nonconformity was raised from a complaint (Chapter 13). |
| **Concern** | Shown when it was raised from a concern (Chapter 13). |
| **Out-of-Tolerance Assessment** | Shown when it was raised from an out-of-tolerance assessment (Chapter 10). |
| **Signature** | Shown once signed: *Signature valid* or *Signature broken* (Chapter 22). |
| **Company** | Shown with several companies. |
| **What Was Found** | The requirement, the evidence and where it was found. |
| **Item Description** | Which items, batches or services are affected. |

> [!NOTE] With the Product, Stock, Sales and Purchase, Manufacturing or Quality connections installed, the form gains
> fields and buttons such as **Product**, **Lot/Serial Number**, **Quarantine**, **Traceability**, **Failure
> Location**, and orders or manufacturing orders as **Related Document**. See Chapter 23 (Community) and Chapter 24
> (Quality, Enterprise).

### Tab Containment

| Field | Meaning |
|---|---|
| (text box) **Containment** | What was done at once to stop the effect: hold tags, sorting, stock checked at the customer and in transit. Editable while **Raised** or **Contained**. Needed for **Contained**. |
| **Containment Verified** | Ticked by the **Containment Verified** button. Read-only. Shown once verified. |
| **Verified By** | Who pressed **Containment Verified**. |
| **Verified On** | When. |

### Tab Dispositions

What happens to the nonconforming items (ISO 9001 clause 8.7.1). One line per decision. Section 11.7 explains the
decisions.

| Column | Meaning |
|---|---|
| (handle) | Drag to change the order. |
| **Items** | Which items the decision covers. Required. |
| **Quantity** / **Unit** | How many. Must be positive. |
| **Decision** | *Use as is*, *Rework*, *Repair*, *Regrade*, *Scrap*, *Return to supplier*, *Accept under concession*. Required. |
| **Concession Reference** | Hidden by default; show it from the optional columns. The customer's or authority's written acceptance. |
| **Reason** | Why this decision. |
| **Approved By** | The person who signed the approval. |
| **Carried Out On** | Hidden by default. |
| **Status** | *Proposed*, *Approved*, *Done*, *Cancelled*. |
| **Approve** | Button on a *Proposed* line. |
| **Record Execution** | Button on an *Approved* line; opens the disposition in a window. |

**Items**, **Quantity**, **Unit**, **Decision**, **Concession Reference** and **Reason** can be changed only while the
line is *Proposed*. The whole tab is read-only once the nonconformity is closed or cancelled.

### Tab Root Cause

| Field | Meaning |
|---|---|
| **Root Cause Analysis Needed** | Ticked by the app when the severity is *Major* or *Critical*, or when the nonconformity is a repeat. Read-only. |
| **Root Cause Analysis** | The linked analysis (Chapter 12). You may link an existing one; several nonconformities may share one analysis. |
| **Root Cause** | The analysis's conclusion. Shown when an analysis is linked. Read-only. |
| **Why No Root Cause Analysis** | Shown when no analysis is needed and none is linked. For a minor, isolated case: say why no analysis is needed, for example *one mislabelled box*. |

### Tab Actions

The corrections and corrective actions of this nonconformity: **Reference**, **Action**, **Type**, **Owner**, **Due
Date**, **Check On**, **Iteration** (hidden by default) and **Status**. Add actions with **Add Action** in the header;
click a line to open the action and edit it there.

### Tab Costs

Shown to **Top Management** and **Manager** only.

| Field | Meaning |
|---|---|
| **Cost of Quality** | The total of the cost entries of this nonconformity. |
| **Cost Entries** | How many entries there are. |
| **No Costs to Record** | Tick when this nonconformity caused no cost worth recording. Lets you close without a cost entry. |
| **Record Costs** | Button: opens the cost entries of this nonconformity, where you add new ones (Chapter 12). |

### Tab Clauses

The clauses of the standards you run that this nonconformity is evidence for. Click **Link Clauses**, search by number
or title, tick the clauses, and click **Done**. Clause links stay editable after closing. See Chapter 21.

![FIG-11-03] caption: A nonconformity waiting for the effectiveness check | shoot: Screenshot the nonconformity form | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked fillet welds on frame type B | capture: The header with Back, Close and Print, the status bar at Verifying, the smart buttons, the main fields | data: Demo NCR "Cracked fillet welds on frame type B"

## 11.4 The life cycle

```
Raised ──Contained──▶ Contained ──Containment Verified──▶ (verified)
                         │
                         └──Investigate──▶ Investigating ──Actions Planned──▶ Action
                                                                                │
                              Closed ◀──Close (signed)── Verifying ◀──Actions Implemented
                                │
                                └──Reopen (signed)──▶ Action

Back: Verifying → Action → Investigating → Contained
Cancel: from Raised or Contained → Cancelled
```

| From | Button | To | What the app checks | What it records |
|---|---|---|---|---|
| **Raised** | **Contained** | **Contained** | Containment text filled in; **Responsible** set | Status change in the chatter and the audit trail |
| **Contained** | **Containment Verified** | (stays **Contained**) | — | **Containment Verified**, **Verified By**, **Verified On** |
| **Contained** | **Investigate** | **Investigating** | Containment verified | — |
| **Investigating** | **Actions Planned** | **Action** | A concluded analysis when one is needed; otherwise an analysis or a reason why none is needed; at least one action that is not cancelled | — |
| **Action** | **Actions Implemented** | **Verifying** | No action still *Draft*, *Planned* or *In Progress*; no disposition still *Proposed* | — |
| **Verifying** | **Close** | **Closed** | Every action *Effective* or *Cancelled*; every disposition *Done* or *Cancelled*; costs recorded or waived | A signature with the meaning *Closed* (when Settings require it); the record is locked |
| **Investigating**, **Action**, **Verifying** | **Back** | One step back | — | — |
| **Raised**, **Contained** | **Cancel** | **Cancelled** | — | The record is locked |
| **Closed** | **Reopen** | **Action** | You belong to the **Who May Reopen** group | A signature with the meaning *Reopened* |

Every status change is written to the chatter and to the audit trail (Chapter 22). The app creates no activities for
nonconformities; the actions carry the activities (Chapter 12).

A **Closed** or **Cancelled** nonconformity is locked: its fields are read-only, and only the chatter and the clause
links can change.

> [!WARNING] **Cancel** cannot be undone: a cancelled nonconformity has no **Reopen** button. Cancel only a nonconformity
> raised by mistake or twice.

> [!NOTE] Which steps need a signature is set in Settings ▸ **Signature Required For** (Chapter 4). All meanings are
> required by default. When *Closed* is not required, **Close** closes at once without the **Sign** window.

## 11.5 Repeat detection

A nonconformity that keeps coming back means the earlier action did not remove the cause. The app looks for an earlier
nonconformity that this one repeats, within the **Repeat Window** set in `ISO Compliance ▸ Configuration ▸ Settings`,
block **Nonconformities and Complaints** (default 180 days).

An earlier nonconformity counts as repeated when it is of the same company, was saved before this one, is not
cancelled, was detected within the window before this one's **Detected On**, and matches on at least one of:

- the same **Item Reference** (capitals do not matter);
- the same **Process** and the same **Type**;
- the same **Customer or Supplier** (the same company, or one of its contacts);
- the same **Process** and the same **Cause Category** of the linked root cause analysis.

The app checks when you save a new nonconformity, when you change **Process**, **Type**, **Customer or Supplier**,
**Item Reference** or **Root Cause Analysis**, and when the linked analysis is concluded. It checks only while the
status is **Raised**, **Contained** or **Investigating**, and only once: a nonconformity already marked as a repeat is
not checked again.

When it finds one, it:

1. sets **Repeat Of** to the latest matching nonconformity and shows the repeat banner;
2. raises the **Severity** one level, once (*Minor* to *Major*, *Major* to *Critical*);
3. makes a root cause analysis required;
4. posts a note in the chatter: "Repeat of *earlier*. Severity: *old* → *new*.", and writes the repeat to the audit
   trail.

The check also runs for a Reader who raises a nonconformity, although the Reader cannot edit it.

![FIG-11-04] caption: A repeat: the banner and the raised severity | shoot: Screenshot a repeat nonconformity | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked weld on frame FR-B12, lot 2618 | capture: The orange "Repeat of" banner, Severity Major, the Repeats smart button, the chatter note | data: Demo NCR "Cracked weld on frame FR-B12, lot 2618" (repeat of "Cracked fillet welds on frame type B")

> [!NOTE] **Repeat Of** is read-only. If a repeat was flagged wrongly, explain it in the chatter; the link and the
> raised severity stay as evidence.

## 11.6 Procedures

### Raise a nonconformity

**Purpose.** Record a nonconformity the moment you find it.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities`

**Before you begin.** You need at least the **Reader** role. The process should exist (Chapter 6).

**Steps**

1. Click **New**.
2. Type the title in **Nonconformity**, for example *Cracked fillet welds on frame type B*.
3. Choose the **Source**, the **Type** and the **Severity**.
4. Check **Detected On** and **Detected By**.
5. Choose the **Responsible** and the **Process**.
6. Choose the **Customer or Supplier** if one is involved.
7. Type the **Item Reference**, the **Quantity Affected** and the **Unit**.
8. If the nonconformity is about another record, choose its kind and the record in **Related Document**.
9. Describe the requirement, the evidence and the place in **What Was Found**, and the affected items in **Item
   Description**.
10. If you already did something to stop the effect, describe it in the **Containment** tab.
11. Save.

**Result.** The nonconformity gets its **Reference** and the status **Raised**. If it repeats an earlier one, the repeat
banner appears (11.5).

### Record and verify the containment

**Purpose.** Show that the effect was stopped at once (ISO 9001 clause 8.7.1), and that the containment works.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The nonconformity is **Raised**.

**Steps**

1. In the **Containment** tab, describe what was done: hold, sort, segregate, warn the customer.
2. Check that **Responsible** is filled in.
3. Click **Contained**.
4. Once you have checked that the containment works (for example the held stock is really separated), click
   **Containment Verified**.

**Result.** The status is **Contained**. After step 4, the **Containment** tab shows **Containment Verified**,
**Verified By** and **Verified On**, and the **Investigate** button appears. The containment text stays editable while
the status is **Contained**.

### Start the investigation

**Purpose.** Move on to finding the cause.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The nonconformity is **Contained** and the containment is verified.

**Steps**

1. Click **Investigate**.

**Result.** The status is **Investigating**. The buttons **Root Cause Analysis**, **Add Action**, **Actions Planned** and
**Back** appear.

### Start or link a root cause analysis

**Purpose.** Find the root cause (ISO 9001 clause 10.2.1 b), or record why a minor case needs no analysis.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The nonconformity is **Investigating**.

**Steps**

1. To start a new analysis, click **Root Cause Analysis**.
2. To use an analysis that already exists (the same cause behind several nonconformities), open the **Root Cause** tab
   and choose it in **Root Cause Analysis** instead, then save.
3. For a minor nonconformity that is not a repeat and needs no analysis, open the **Root Cause** tab, type the reason in
   **Why No Root Cause Analysis**, and save.

**Result.** Step 1 creates an analysis and opens it. Its **Problem Statement** is the title and **What Was Found**; its
**Lead** is the **Responsible**; its **Method** is *5 Whys* for a minor nonconformity and *Fishbone (6M)* otherwise. The
**Root Cause Analysis** button disappears. Work on the analysis as described in Chapter 12; its conclusion appears in
**Root Cause** on the nonconformity.

### Add an action

**Purpose.** Plan the correction (fix the problem) and the corrective action (remove its cause).

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The nonconformity is **Investigating** or **Action**.

**Steps**

1. Click **Add Action**.
2. Complete the action form (Chapter 12): **Action**, **Type**, **Owner**, **Due Date**, **What Will Be Done**, and the
   effectiveness check.
3. Save.

**Result.** The new action is linked to the nonconformity. It opens with the title, process and responsible of the
nonconformity filled in, and **Type** set to *Corrective action* when a root cause analysis is needed, *Correction*
otherwise. It appears in the **Actions** tab and in the **Actions** smart button.

### Mark the actions planned

**Purpose.** Confirm that the cause is known and the actions are planned.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The nonconformity is **Investigating**. If **Root Cause Analysis
Needed** is ticked, the linked analysis is **Concluded**; otherwise an analysis is linked or **Why No Root Cause
Analysis** is filled in. At least one action exists that is not cancelled.

**Steps**

1. Click **Actions Planned**.

**Result.** The status is **Action**. The actions are carried out on their own forms (Chapter 12).

### Propose and approve a disposition

**Purpose.** Decide what happens to the nonconforming items, and record who had the authority to decide (ISO 9001
clause 8.7.2).

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity ▸ tab **Dispositions**

**Before you begin.** You need the **User** role. The nonconformity is not closed or cancelled.

**Steps**

1. Click **Add a line**.
2. Type the **Items**, for example *Frames FR-B12 with one cracked weld*.
3. Type the **Quantity** and choose the **Unit**.
4. Choose the **Decision**.
5. For *Accept under concession*, show the **Concession Reference** column (optional columns, at the right of the
   header) and type the reference of the customer's or authority's written acceptance.
6. Type the **Reason**. It is needed for *Use as is*, *Regrade* and *Accept under concession*.
7. Save the nonconformity.
8. Click **Approve** on the line.
9. In the **Sign** window, type your **Reason**, your **Login** and **Password** (and the **Authenticator Code** when
   asked), and click **Sign**.

**Result.** The line is *Approved* and **Approved By** shows your name. The decision is locked: only the execution
fields can still change.

> [!NOTE] **Approved By** is taken from the *Approved* signature. When Settings do not require the *Approved* meaning,
> **Approve** approves at once and **Approved By** stays empty.

To drop a line that is still *Proposed*, delete it with the bin icon at the end of the line. To drop an *Approved* line,
click **Record Execution** and then **Cancel** in the window.

![FIG-11-05] caption: Dispositions: rework and scrap, approved and carried out | shoot: Screenshot the Dispositions tab | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked fillet welds on frame type B ▸ Dispositions | capture: The two lines with Decision Rework and Scrap, Approved By and the Done badges | data: Demo NCR "Cracked fillet welds on frame type B"

### Record the execution of a disposition

**Purpose.** Show that the decision was carried out, and that reworked or repaired items were checked again (ISO 9001
clause 8.7.1).

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity ▸ tab **Dispositions**

**Before you begin.** You need the **User** role. The line is *Approved*.

**Steps**

1. Click **Record Execution** on the line. The disposition opens in a window.
2. Type the date in **Carried Out On**.
3. Describe in **How It Was Carried Out** who did what, where the items went, and the scrap or return document.
4. For *Rework* or *Repair*, tick **Conformity Verified Again** once the items passed the check again.
5. Optionally, choose the **Execution Document** (a *Task*; the Inventory connection adds *Transfer* and *Scrap*,
   Chapter 23).
6. Click **Carried Out**.

**Result.** The line is *Done*.

The disposition window holds:

| Field | Meaning |
|---|---|
| **Nonconformity** | The nonconformity. Read-only. |
| **Items**, **Quantity**, **Unit**, **Decision**, **Concession Reference** | The decision. Editable only while *Proposed*. |
| **Approved By** | Who signed the approval. |
| **Signature** | Shown once signed. |
| **Carried Out On** | Editable while *Approved*. |
| **Conformity Verified Again** | Shown for *Rework* and *Repair*. Editable while *Approved*. |
| **Execution Document** | The record that carried the decision out. Editable while *Approved*. |
| **Reason** | Why this decision. Editable only while *Proposed*. |
| **How It Was Carried Out** | Editable while *Approved*. |

Its header buttons: **Approve** (while *Proposed*), **Carried Out** (while *Approved*), **Cancel** (while *Proposed* or
*Approved*). The status bar shows **Proposed**, **Approved**, **Done**.

![FIG-11-06] caption: Recording how an approved rework was carried out | shoot: Screenshot the disposition window | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked weld on frame FR-B12, lot 2618 ▸ Dispositions ▸ Record Execution | capture: The window with Carried Out On, Conformity Verified Again, How It Was Carried Out and the Carried Out button | data: A Rework line proposed and approved on the demo NCR "Cracked weld on frame FR-B12, lot 2618" during the test

### Mark the actions implemented

**Purpose.** Confirm that the actions are done and the items dealt with, so the effectiveness can be verified.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The nonconformity is **Action**. No action is *Draft*, *Planned* or
*In Progress*, and no disposition is *Proposed*.

**Steps**

1. Click **Actions Implemented**.

**Result.** The status is **Verifying**. The nonconformity waits for its actions to be found effective (Chapter 12).

### Record the costs, or say there are none

**Purpose.** Capture what the nonconformity cost (rework, scrap, freight), for the cost of quality.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity ▸ tab **Costs**

**Before you begin.** You need the **Manager** role.

**Steps**

1. Click **Record Costs**. The cost entries of this nonconformity open.
2. Click **New**.
3. Type the **Date**, choose the **Category**, type **What** it was and the **Amount**, and choose the **Process** if
   useful.
4. Save the line. Repeat for each cost.
5. If the nonconformity caused no cost worth recording, tick **No Costs to Record** in the **Costs** tab instead, and
   save.

**Result.** **Cost of Quality** and **Cost Entries** show the total and the number of entries, and the **Cost** smart
button shows the total. Costs can still be added after closing, for example when a warranty claim arrives late.

![FIG-11-07] caption: The Costs tab of a nonconformity | shoot: Screenshot the Costs tab | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked fillet welds on frame type B ▸ Costs | capture: Cost of Quality 1,760.00, two cost entries, No Costs to Record, the Record Costs button | data: Demo NCR "Cracked fillet welds on frame type B" (rework labour 640, scrapped frames 1,120)

### Close a nonconformity

**Purpose.** Close the nonconformity with a signature once the actions worked.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The nonconformity is **Verifying**. Every action is *Effective* or
*Cancelled*, every disposition is *Done* or *Cancelled*, and a Manager has recorded the costs or ticked **No Costs to
Record**.

**Steps**

1. Click **Close**. The **Sign** window opens; it shows the **Record**, the **Meaning** *Closed*, the **New Status** and
   the values you sign.
2. Type the **Reason**, for example *Actions verified effective*.
3. Type your **Login** and **Password**, and the **Authenticator Code** when asked.
4. Click **Sign**.

**Result.** The status is **Closed**, the **Signatures** smart button appears and **Signature** shows *Signature
valid*. The nonconformity is locked.

> [!WARNING] A signature is bound to the values it covers: the reference, title, severity, containment, root cause
> analysis or reason, actions and dispositions. If one of them changes after a reopen, the signature shows *Signature
> broken* until the nonconformity is closed and signed again (Chapter 22).

![FIG-11-08] caption: Signing the closure of a nonconformity | shoot: Screenshot the Sign window | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ a nonconformity in Verifying ▸ Close | capture: Record, Meaning Closed, New Status Closed, You Sign These Values, Reason, Login, Password | data: The demo NCR "Cracked fillet welds on frame type B" after its action "Preheat plates over 25 mm before welding" was made effective during the test

### Go back one step

**Purpose.** Return to an earlier step, for example when an action turns out to be missing or the containment must be
changed.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The status is **Investigating**, **Action** or **Verifying**.

**Steps**

1. Click **Back**.

**Result.** **Verifying** goes back to **Action**, **Action** to **Investigating**, **Investigating** to **Contained**.
Back in **Contained**, the containment is still marked verified, so **Investigate** is available again at once.

### Cancel a nonconformity

**Purpose.** Withdraw a nonconformity raised by mistake or twice.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. The status is **Raised** or **Contained**.

**Steps**

1. Write the reason in the chatter (**Log note**).
2. Click **Cancel**.

**Result.** The status is **Cancelled** and the nonconformity is locked. It no longer counts as an earlier
nonconformity for repeat detection.

### Reopen a closed nonconformity

**Purpose.** Change a closed nonconformity, for example when the problem comes back during the follow-up.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You belong to the group set in Settings ▸ **Who May Reopen** (default **Administrator**). The
nonconformity is **Closed**.

**Steps**

1. Click **Reopen**.
2. In the **Sign** window, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** The status is **Action** and the record can be edited again. Move it on with **Actions Implemented** and
**Close** as before; closing asks for a new signature.

### Request supplier action

**Purpose.** Ask the supplier for a corrective action when the nonconformity comes from a delivery.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity

**Before you begin.** You need the **User** role. **Source** is *Supplier* and **Customer or Supplier** is the supplier.
The nonconformity is not closed or cancelled.

**Steps**

1. Click **Request Supplier Action**.

**Result.** A supplier corrective action request is created for the supplier's company, with the title, **What Was
Found** and **Item Reference** as its problem, and opens. The **SCARs** smart button appears on the nonconformity. See
Chapter 14.

### Print the nonconformity report

**Purpose.** Hand a complete record to a customer, an auditor or a meeting.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity; or select nonconformities in the list
and use **Print ▸ Nonconformity Report**.

**Before you begin.** You may read the nonconformity.

**Steps**

1. Click **Print**.

**Result.** A PDF named *NCR - Reference* downloads. It holds: status; severity (with *Raised: it came back* when raised),
quantity affected, containment (*Verified* or *Open*), actions effective and cost of quality; source, type, detection,
responsible, process, customer or supplier, item, **Repeat of**; then numbered sections: **What was found**;
**Containment** and who verified it; **Disposition of the product** with who approved it (only when there are
dispositions); **Root cause**, the root cause analysis in full (or the reason why none was made); **Actions** with their
result; then the cost of quality total; and the sign-off block with the signatures and their validity. The cost of quality
prints only for Top Management, Managers and Administrators.

![FIG-11-09] caption: The printed Nonconformity Report | shoot: Screenshot the first page of the PDF | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked fillet welds on frame type B ▸ Print | capture: The header table, containment, the disposition table and the root cause section | data: Demo NCR "Cracked fillet welds on frame type B"

### Archive or delete a nonconformity

Use **Action ▸ Archive** to hide an open nonconformity that should not be cancelled; the **Archived** filter shows it
again. A **Manager** may delete a nonconformity that is still **Raised** (**Action ▸ Delete**). A closed or cancelled
nonconformity can be neither archived nor deleted.

## 11.7 Dispositions in detail

| Decision | Use it when | Needs before approval | Needs before **Carried Out** |
|---|---|---|---|
| *Use as is* | The items are fit for use despite the deviation | **Reason** | **Carried Out On**, **How It Was Carried Out** |
| *Rework* | The items can be made conforming | — | Same, and **Conformity Verified Again** |
| *Repair* | The items can be made fit for use, not fully conforming | — | Same, and **Conformity Verified Again** |
| *Regrade* | The items are sold or used for a lower grade | **Reason** | **Carried Out On**, **How It Was Carried Out** |
| *Scrap* | The items are destroyed | — | **Carried Out On**, **How It Was Carried Out** |
| *Return to supplier* | The items go back | — | **Carried Out On**, **How It Was Carried Out** |
| *Accept under concession* | The customer or an authority accepted them in writing | **Reason** and **Concession Reference** | **Carried Out On**, **How It Was Carried Out** |

Several lines may share the affected items, for example 8 frames reworked and 4 scrapped out of 12. The app does not
compare the line quantities with **Quantity Affected**: check the split yourself.

Approval is a signature with the meaning *Approved*, so the signature records who had the authority to release the
items. With the Product and Stock connections, a disposition also takes a **Product** and a **Lot/Serial Number**, and
can be carried out in Inventory as a scrap, return or rework transfer (Chapter 23).

## 11.8 Nonconformities raised from other records

Several records raise a nonconformity with one button. The new nonconformity opens with the fields below filled in.

| Raised from | Chapter | **Source** | Link on the nonconformity |
|---|---|---|---|
| An audit finding graded as a nonconformity | 18 | *Audit* | **Related Document** is the audit; **Type** *Management system*; the finding's clause in **Clauses** |
| A customer complaint | 13 | *Customer complaint* | **Complaint**; the customer, item and severity of the complaint |
| A concern | 13 | *Concern* | **Concern** |
| An out-of-tolerance assessment | 10 | *Calibration* | **Out-of-Tolerance Assessment**; **Related Document** is the equipment |
| An OH&S incident | 17 | *Incident* | **Related Document** is the incident; the incident's root cause analysis, if any, in **Root Cause Analysis** |
| A compliance evaluation found not compliant | 15 | *Compliance evaluation* | **Related Document** is the compliance obligation; the obligation's clauses in **Clauses** |
| A stock transfer, lot, purchase order, manufacturing order or quality check | 23, 24 | Set by the connection | **Related Document** and connection fields |

## 11.9 The Nonconformity Analysis report

**Purpose.** See where nonconformities come from and where they cluster, as input to the analysis and evaluation of
ISO 9001 clause 9.1.3 and to the management review (Chapter 20).

**Navigation.** `ISO Compliance ▸ Reporting ▸ Nonconformity Analysis`

**Before you begin.** You need the **User** or **Top Management** role.

The report counts every nonconformity, open, closed and cancelled. It opens as a graph; switch to the pivot or the list
with the view buttons.

| View | What it shows |
|---|---|
| **Graph** | Bars per month of **Detected On**, stacked by **Source** |
| **Pivot** | **Process** in rows, **Severity** in columns, the count in the cells |
| **List** | The nonconformities, as in 11.2 |

Use the filters and groupings of the Nonconformities list (11.2), for example **Repeats** or **Major and Critical**
with a **Detected On** period. Click a pivot cell to open the nonconformities behind it.

![FIG-11-10] caption: Nonconformities per month by source | shoot: Screenshot the Nonconformity Analysis graph | nav: ISO Compliance ▸ Reporting ▸ Nonconformity Analysis | capture: The stacked bars with the source legend | data: All demo NCRs

![FIG-11-11] caption: Nonconformities by process and severity | shoot: Screenshot the Nonconformity Analysis pivot | nav: ISO Compliance ▸ Reporting ▸ Nonconformity Analysis ▸ Pivot view | capture: Processes in rows (Fabrication and welding, Purchasing, Sales and order handling), Minor, Major, Critical in columns | data: All demo NCRs

## 11.10 Rules and messages

| Message | Cause |
|---|---|
| "Record the containment: what was done at once to stop the effect." | **Contained** with an empty containment |
| "Choose who is responsible for *nonconformity*." | **Contained** without a **Responsible** |
| "Verify that the containment works before investigating." | **Investigate** before **Containment Verified** (by dragging the kanban card) |
| "Containment is verified once it is in place." | **Containment Verified** outside **Contained** or **Investigating** |
| "*Severity* and repeat nonconformities need a concluded root cause analysis." | **Actions Planned** on a major, critical or repeat nonconformity whose analysis is missing or not concluded |
| "Link a root cause analysis, or say why none is needed." | **Actions Planned** on a minor nonconformity with neither an analysis nor **Why No Root Cause Analysis** |
| "Plan at least one correction or corrective action." | **Actions Planned** without an action that is not cancelled |
| "These actions are not implemented yet: *actions*." | **Actions Implemented** while actions are *Draft*, *Planned* or *In Progress* |
| "Approve or cancel the proposed dispositions first." | **Actions Implemented** while a disposition is *Proposed* |
| "These actions are not verified effective: *actions*." | **Close** while an action is not *Effective* or *Cancelled* |
| "Carry out every disposition before closing." | **Close** while a disposition is not *Done* or *Cancelled* |
| "Record the cost of this nonconformity, or tick "No Costs to Record"." | **Close** with no cost entry and **No Costs to Record** not ticked |
| "*nonconformity* cannot go back from here." | **Back** from a status without a step back |
| "Set the supplier on *nonconformity* first." | **Request Supplier Action** without **Customer or Supplier** |
| "*nonconformity* is closed." | **Approve** on a disposition of a closed or cancelled nonconformity |
| "Record the customer's or authority's concession reference." | **Approve** on *Accept under concession* without **Concession Reference** |
| "Explain why the items may be used as they are." | **Approve** on *Use as is*, *Regrade* or *Accept under concession* without **Reason** |
| "Record when and how the disposition was carried out." | **Carried Out** without **Carried Out On** or **How It Was Carried Out** |
| "Reworked or repaired items must be verified again before use." | **Carried Out** on *Rework* or *Repair* without **Conformity Verified Again** |
| "The quantity of a disposition must be positive." | A disposition **Quantity** of 0 or less |
| "*record* cannot go from *status* to *status*." | A status change the life cycle does not allow (for example by dragging a kanban card) |
| "Moving *record* to *status* needs a signature." | A signed step done without the **Sign** window (kanban drag, import) |
| "Change the status on its own, then edit the other fields." | An import or another change that sets the status and other fields at once |
| "*record* is locked. Reopen it to change: *fields*" | Editing or archiving a closed or cancelled nonconformity, or an approved disposition's decision |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting a nonconformity past **Raised**, or a disposition past *Proposed* |
| "Locked records cannot be deleted." | Deleting a closed or cancelled nonconformity |
| "You are not allowed to reopen records." | **Reopen** by someone outside the **Who May Reopen** group |
| "Wrong login, password or code. Nothing was signed." | A wrong login, password or code in the **Sign** window (Chapter 22) |

# 12 Root cause analysis and corrective actions

## 12.1 Overview

ISO 9001 clause 10.2.1 asks you to find the causes of a nonconformity, take action to remove them, and review whether the
action worked. The app splits this into two records:

- a **root cause analysis**, where a team works out the cause with a 5 Whys chain, a fishbone, 8D or an Is / Is not
  comparison, and confirms it with evidence;
- one or more **actions**, each with an owner, a due date, tasks and a measurable effectiveness check. An action that
  did not work is planned again, and the failed check is kept.

Two reports follow the work: **CAPA Ageing** shows how long actions stay open, and **Cost of Quality** shows what
quality costs, by category, process and source.

### Who may do what

| Role | Root cause analyses | Actions | CAPA Ageing | Cost of Quality |
|---|---|---|---|---|
| **Reader** | No access | No access | No access | No access |
| **User**, **Process Owner**, **Document Controller**, **Auditor** | Create, edit, conclude | Create, edit, move through every status, sign | Read | No access |
| **Top Management** | Read | Read | Read | Read |
| **Manager** | As User, plus delete while **Analysing** | As User, plus delete while **Draft** | Read | Record, change, delete |
| **Administrator** | As Manager; reopen by default | As Manager; reopen by default | Read | As Manager |

Reopening a concluded analysis or an effective action needs the group set in Settings ▸ **Who May Reopen** (default
**Administrator**) and a signature (Chapter 22).

## 12.2 Root cause analyses

### What an analysis is for

The analysis records how the cause was found and which evidence confirms it, so the corrective action addresses the
cause and not the symptom (ISO 9001 clause 10.2.1 b). One analysis can serve several nonconformities, complaints and
supplier corrective actions that share a cause. Its **Cause Category** also feeds repeat detection (Chapter 11).

Open `ISO Compliance ▸ Quality ▸ Root Cause Analyses`. Most analyses are started from a nonconformity with the **Root
Cause Analysis** button (Chapter 11); you can also click **New** here.

The list shows **Reference**, **Problem Statement**, **Method**, **For** (the records that use the analysis), **Cause
Category**, **Lead** and **Status**. Filter **Analysing**; group by **Method** or **Cause Category**; search by
**Reference**, **Problem Statement** or **Root Cause**.

![FIG-12-01] caption: The Root Cause Analyses list | shoot: Screenshot the Root Cause Analyses list | nav: ISO Compliance ▸ Quality ▸ Root Cause Analyses | capture: Reference, Problem Statement, Method, For, Cause Category, Lead, Status | data: Demo analysis of the cracked welds (Fishbone (6M), Method, Concluded)

### What the form holds

Header: **Concluded** (while **Analysing**), **Reopen** (while **Concluded**), **Print**. The status bar shows
**Analysing** and **Concluded**. The heading shows the **Reference** and **For**: the references of the nonconformities,
complaints and supplier corrective actions that use the analysis.

| Field | Meaning |
|---|---|
| **Method** | *5 Whys* (default), *Fishbone (6M)*, *8D* or *Is / Is not*, as radio buttons. Decides what **Concluded** checks and which extra tab shows. |
| **Lead** | Who leads the analysis. Defaults to you. |
| **Team** | The people who take part. |
| **Cause Category** | *People*, *Machine*, *Method*, *Material*, *Measurement* or *Environment*. Filled in from the first line marked as root cause that has a category; you may set it by hand. Needed for **Concluded**. |
| **Company** | Shown with several companies. |
| **Problem Statement** | What happened, where, when, how much: facts, not causes. Required. |
| **Root Cause** (at the bottom) | The verified root cause, in one or two sentences. Needed for **Concluded**. It appears as **Root Cause** on the nonconformity. |

Tabs:

| Tab | Shown | Holds |
|---|---|---|
| **5 Whys** | Always | The chain of answers (below) |
| **Fishbone** | Always | The six bones of causes (below) |
| **Is / Is Not** | **Method** *Is / Is not* | The comparison table and **What Is Different** |
| **8D** | **Method** *8D* | **D5 Permanent Corrective Actions**, **D6 Implementation and Validation**, **D7 Prevent Recurrence**, **D8 Team Recognition** |
| **Used By** | Always | The nonconformities using the analysis (**Reference**, **Nonconformity**, **Status**), and the complaints and supplier corrective actions when there are any |

Every field is read-only once the analysis is **Concluded**.

### The answer lines: 5 Whys and Fishbone

Both widgets keep their answers as lines. Click a line to open its editor below the widget:

| Editor field | Meaning |
|---|---|
| **Answer** | The text of the answer or cause. |
| **Category** | One of the six categories, or none. |
| **Verified** | Confirmed by data or a test, not only by opinion. A tick mark shows on the line. |
| **Root cause** | This line is a root cause. A star shows on the line. |
| **Evidence** | The data, test or observation that confirms the cause. |

The editor has **Remove** (delete the line) and **Close** (hide the editor). The lines can only be changed while the
analysis is **Analysing**.

**5 Whys.** The problem statement is shown at the top. Each answer is labelled with its question: "Why did it
happen?", then "Why? (2)", "Why? (3)" and so on. Type the next answer in the box under the chain and press Enter or
click **Ask Why Again**.

**Fishbone.** The problem statement is the head of the fish. *People*, *Machine* and *Method* are above the spine;
*Material*, *Measurement* and *Environment* below. Each bone has an **Add a cause** box with an add button; press Enter
or click the button.

![FIG-12-02] caption: The fishbone of the cracked welds, with the verified root cause starred | shoot: Screenshot the analysis form on the Fishbone tab | nav: ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸ the analysis for "Cracked fillet welds on frame type B" ▸ Fishbone | capture: The six bones, the problem at the head, the starred Method cause, the Root Cause at the bottom | data: Demo analysis of NCR "Cracked fillet welds on frame type B"

![FIG-12-03] caption: The 5 Whys chain with the line editor open | shoot: Screenshot the 5 Whys tab with the fourth answer selected | nav: ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸ the analysis for "Cracked fillet welds on frame type B" ▸ 5 Whys | capture: The four answers with their questions, the editor with Answer, Category Method, Verified, Root cause and Evidence | data: Demo analysis of NCR "Cracked fillet welds on frame type B"

### Is / Is not and 8D

**Is / Is not** compares where the problem occurs with where it could occur but does not. The tab is a table with the
rows **What**, **Where**, **When** and **How much**, and the columns **Is** and **Is not**, followed by **What Is
Different**: what distinguishes the cases with the problem from those without it.

**8D** follows the eight disciplines. The tab notes: "D1 team, D2 problem and D4 root cause are above; D3 containment is
on the nonconformity." It holds D5 to D8. The **Corrective Action Report (8D)** of an action prints all eight
disciplines when the linked analysis uses 8D (12.3).

![FIG-12-04] caption: The Is / Is not comparison | shoot: Screenshot the Is / Is Not tab | nav: ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸ a test analysis with Method Is / Is not | capture: The What, Where, When, How much rows and What Is Different | data: A test analysis created during the test (no demo record uses this method)

### The life cycle

```
Analysing ──Concluded──▶ Concluded ──Reopen (signed)──▶ Analysing
```

| From | Button | To | What the app checks | What it records |
|---|---|---|---|---|
| **Analysing** | **Concluded** | **Concluded** | See the table below | The analysis is locked; linked nonconformities are checked again for repeats (Chapter 11) |
| **Concluded** | **Reopen** | **Analysing** | You belong to the **Who May Reopen** group | A signature with the meaning *Reopened* |

**Concluded** needs no signature. It checks:

| Method | Needs |
|---|---|
| Every method | **Root Cause** filled in, and a **Cause Category** |
| *5 Whys* | At least three answers in the **5 Whys** tab |
| *5 Whys*, *Fishbone (6M)* | At least one line (in either tab) marked **Root cause**, and every such line **Verified** |
| *8D* | **D5 Permanent Corrective Actions** and **D7 Prevent Recurrence** |
| *Is / Is not* | **What Is Different** |

### Procedure: work out the root cause with 5 Whys

**Purpose.** Follow a chain of "why" questions down to a cause you can act on.

**Navigation.** `ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸` the analysis

**Before you begin.** You need the **User** role. The analysis is **Analysing**; **Method** is *5 Whys*.

**Steps**

1. Check the **Problem Statement**, the **Lead** and the **Team**.
2. Open the **5 Whys** tab.
3. Type the answer to "Why did it happen?" in the box and click **Ask Why Again**.
4. Repeat for each "why" until you reach a cause you can act on (at least three answers).
5. Click the answer that is the root cause.
6. In the editor, choose the **Category**, tick **Root cause**, type the **Evidence**, and tick **Verified** once the
   evidence confirms it.
7. Click **Close**.
8. Type the **Root Cause** at the bottom of the form.
9. Save.

**Result.** The answer shows a star and a tick mark. **Cause Category** is filled in from it.

### Procedure: work out the root cause with a fishbone

**Purpose.** Collect possible causes in the six categories, then test them.

**Navigation.** `ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸` the analysis

**Before you begin.** You need the **User** role. The analysis is **Analysing**; **Method** is *Fishbone (6M)*.

**Steps**

1. Open the **Fishbone** tab.
2. On each bone, type a possible cause in **Add a cause** and press Enter.
3. Click a cause you tested; type the **Evidence**; tick **Verified** if the evidence confirms it. For a cause you ruled
   out, note why in **Evidence** and leave **Verified** clear.
4. On the confirmed root cause, tick **Root cause**.
5. Click **Close**.
6. Type the **Root Cause** at the bottom of the form.
7. Save.

**Result.** The root cause shows a star, and **Cause Category** is the category of its bone.

### Procedure: use Is / Is not or 8D

**Purpose.** Analyse with a comparison table, or document an 8D for a customer.

**Navigation.** `ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸` the analysis

**Before you begin.** You need the **User** role. The analysis is **Analysing**.

**Steps**

1. Choose the **Method** *Is / Is not* or *8D*. The matching tab appears.
2. For *Is / Is not*: fill in the **Is** and **Is not** cells of **What**, **Where**, **When** and **How much**, then
   **What Is Different**.
3. For *8D*: fill in **D5 Permanent Corrective Actions**, **D6 Implementation and Validation**, **D7 Prevent
   Recurrence** and **D8 Team Recognition**. D1 is the **Lead** and **Team**, D2 the **Problem Statement**, D4 the
   **Root Cause**; D3 is the containment on the nonconformity.
4. Choose the **Cause Category**.
5. Type the **Root Cause** at the bottom of the form.
6. Save.

**Result.** The analysis holds the method's evidence and is ready to conclude.

### Procedure: conclude the analysis

**Purpose.** Freeze the analysis once the root cause is confirmed, so the nonconformity can move on to its actions.

**Navigation.** `ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸` the analysis

**Before you begin.** You need the **User** role. The method's needs in the table above are met.

**Steps**

1. Click **Concluded**.

**Result.** The status is **Concluded** and the analysis is read-only. A nonconformity that needs an analysis may now go
to **Actions Planned**. Nonconformities using the analysis that are still **Raised**, **Contained** or **Investigating**
are checked again for repeats, now with the cause category.

### Procedure: reopen a concluded analysis

**Purpose.** Change an analysis when new facts show the cause was wrong.

**Navigation.** `ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸` the analysis

**Before you begin.** You belong to the **Who May Reopen** group. The analysis is **Concluded**.

**Steps**

1. Click **Reopen**.
2. In the **Sign** window, type the **Reason**, your **Login** and **Password**, and click **Sign**.

**Result.** The status is **Analysing** and the analysis and its lines can be changed again.

### Procedure: reuse an analysis for another record

**Purpose.** Link a second nonconformity with the same cause to an existing analysis.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the other nonconformity ▸ tab **Root Cause**

**Before you begin.** You need the **User** role.

**Steps**

1. Choose the analysis in **Root Cause Analysis**.
2. Save.

**Result.** The nonconformity shows the **Root Cause**, and the analysis lists it in **For** and in the **Used By** tab.

### Procedure: print the analysis

**Purpose.** Share the analysis with a customer or the team.

**Navigation.** `ISO Compliance ▸ Quality ▸ Root Cause Analyses ▸` the analysis

**Before you begin.** You may read the analysis.

**Steps**

1. Click **Print**.

**Result.** A PDF named *RCA - Reference* downloads. It starts with the method, the number of causes examined, the root
causes verified and whether the root cause is stated; then what it is for and the status. **1 Analysis** holds the
method, lead, team, problem, the 5 Whys and fishbone lines with category, verified, root cause and evidence, the
Is / Is not table when used, and the root cause with its category. The same block is printed inside the Nonconformity
Report. An 8D analysis adds **2 Actions and closure**: permanent actions, implementation and validation, prevent
recurrence, team recognition. The PDF ends with the sign-off block.

### Rules and messages

| Message | Cause |
|---|---|
| "State the root cause." | **Concluded** with an empty **Root Cause** |
| "Ask "why" at least 3 times." | **Concluded** on a 5 Whys analysis with fewer than three answers |
| "Mark the root cause among the answers." | **Concluded** on a 5 Whys or fishbone analysis with no line marked **Root cause** |
| "Verify these root causes with evidence first: *causes*." | A line marked **Root cause** is not **Verified** |
| "An 8D needs its permanent actions (D5) and how recurrence is prevented (D7)." | **Concluded** on an 8D without D5 or D7 |
| "Say what distinguishes the cases with the problem from those without it." | **Concluded** on an Is / Is not without **What Is Different** |
| "Choose the category of the root cause (used to detect repeats)." | **Concluded** without a **Cause Category** |
| "*analysis* is concluded. Reopen it to change its causes." | Adding, changing or removing a line of a concluded analysis |
| "*record* is locked. Reopen it to change: *fields*" | Changing a field of a concluded analysis |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting a concluded analysis |

## 12.3 Corrective actions

### What an action is for

An action is one thing someone does about a problem, with a check that it worked (ISO 9001 clauses 10.2.1 c to e). The
**Type** says what kind:

| Type | Meaning | Effectiveness check |
|---|---|---|
| *Correction* | Fixes the nonconformity itself, for example rework the frames | No: you confirm in **Result** that it was done |
| *Corrective action* | Removes the cause so it does not happen again | Yes |
| *Improvement* | Takes up an opportunity (ISO 9001 clause 10.3) | Yes |
| *Risk action* | Addresses a risk before it happens (formerly "preventive", ISO 9001 clause 6.1) | Yes |

Actions come from nonconformities (**Add Action**, Chapter 11), complaints (Chapter 13), supplier corrective actions
(Chapter 14), risks and opportunities (Chapter 7), emergency drills (Chapter 15) and management reviews (Chapter 20).
You can also create one in `ISO Compliance ▸ Quality ▸ Corrective Actions`.

### The Corrective Actions list

The list opens with the **Open** filter (hiding *Effective* and *Cancelled*). Columns: **Reference** (for example
*CAPA/2026/0002*), **Action**, **Type**, **Nonconformity**, **Owner**, **Due Date**, **Check On**, **Iteration** (hidden
by default), **Status**. *Not Effective* lines are red; effective and cancelled ones grey.

Filters: **Open**, **My Actions**, **Check Due** (implemented actions whose check date has come), **Not Effective**.
Group by **Status**, **Type** or **Owner**. A **Kanban** view groups the actions by status; dragging a card runs the same
checks as the buttons.

![FIG-12-05] caption: The Corrective Actions list | shoot: Screenshot the Corrective Actions list | nav: ISO Compliance ▸ Quality ▸ Corrective Actions | capture: Open actions with type, nonconformity, owner, due date, check date and status | data: Demo actions "Preheat plates over 25 mm before welding" (Implemented) and "Qualify a second casting supplier" (Planned)

### What the form holds

Header buttons:

| Button | Shown when |
|---|---|
| **Planned** | Status **Draft** |
| **Plan Next Iteration** | Status **Not Effective** |
| **Start** | Status **Planned** |
| **Add Task** | Status **Draft**, **Planned**, **In Progress** or **Not Effective** |
| **Implemented** | Status **In Progress** |
| **Check Effectiveness** | Status **Implemented** |
| **Effective** | Status **Checking** |
| **Not Effective** | Status **Checking** |
| **Cancel** | Status **Draft**, **Planned** or **Not Effective** |
| **Reopen** | Status **Effective** |
| **Print** | Always |

The status bar shows **Draft**, **Planned**, **In Progress**, **Implemented**, **Checking** and **Effective**. Smart
buttons: **Cost** (Top Management and Manager) and **Signatures** (once signed). On a *Not Effective* action a red
banner says: "The effectiveness check failed. Change the plan, set a new check date and plan the next iteration."

| Field | Meaning |
|---|---|
| **Reference** | The number, above the title. Read-only. |
| **Action** | The title, for example *Preheat plates over 25 mm before welding*. Required. |
| **Type** | See the table above. Default *Corrective action*. Required. |
| **Owner** | Who carries the action out. Defaults to you. Needed for **Planned**. |
| **Process** | The process the action changes. |
| **Due Date** | When the action must be done. Needed for **Planned**. |
| **Implemented On** | Set by the **Implemented** button (today in the company's time zone). Read-only. |
| **Iteration** | 1 for the first plan; one more each time a failed action is planned again. Read-only. |
| **Nonconformity** | The nonconformity it belongs to. Hidden when the action comes from a complaint, supplier action, risk or opportunity without a nonconformity. |
| **Complaint** | Shown when set. |
| **Supplier Corrective Action** | Shown when set. |
| **Risk** | Shown when set, or when **Type** is *Risk action*. |
| **Opportunity** | Shown when set, or when **Type** is *Improvement*. |
| **Management Review** | Shown when set. |
| **Emergency Drill** | Shown when the action comes from a drill (Chapter 15). |
| **Signature** | Shown once signed. |
| **Company** | Shown with several companies. |
| **What Will Be Done** | What will be done, by whom, with which resources. Needed for **Planned**. |

### Tab Effectiveness (actions other than corrections)

| Field | Meaning |
|---|---|
| **Effective When** | What will show the action worked, for example *no cracked welds in the next 500 frames*. Needed for **Planned**. |
| **Check On** | The day of the effectiveness check. Needed for **Planned**; not before the **Due Date**. |
| **Measure** | *Judged, not measured* (default), *Measured value at most the target* or *Measured value at least the target*. |
| **Target** / **Unit** | The target value and its unit, for example *0 cracked welds*. Shown when measured. |
| **Measured By KPI** | Optional KPI that fills the measured value (Chapter 19). Shown when measured. |
| **Measure Now** | Button: fills **Measured** from the KPI, from the implementation date to today. Shown while **Checking** when a KPI is chosen. |
| **Measured** | The value found at the check. Shown when measured, from **Checking** on; editable while **Checking**. |
| **Target Met** | Ticked when **Measured** meets the **Target**. Shown while **Checking** when measured. |
| (text box) **Result of the Check** | What the check showed, with the data. Editable while **Checking**. |

**Effective When**, **Check On**, **Measure**, **Target** and **Unit** can be changed while **Draft**, **Planned** or
**Not Effective**; **Measured By KPI** also while **Checking**.

### Tab Result (corrections)

A single text box, **Result of the Check**: confirm that the correction was done and the nonconformity is fixed.
Editable while **Checking**.

### Other tabs

- **Tasks**: the project tasks that carry the action out (**Title**, **Assignees**, **Deadline**, **Stage**). Editable
  while **Draft**, **Planned**, **In Progress** or **Not Effective**.
- **Earlier Iterations**: shown after a failed check; one line per failed check with **Iteration**, **Checked On**,
  **Checked By**, **Target**, **Measured** and **Result**. Read-only.
- **Clauses**: the clauses this action is evidence for (**Link Clauses**, Chapter 21).

![FIG-12-06] caption: A corrective action waiting for its effectiveness check | shoot: Screenshot the action form | nav: ISO Compliance ▸ Quality ▸ Corrective Actions ▸ Preheat plates over 25 mm before welding | capture: The header with Check Effectiveness, the status bar at Implemented, the main fields and the Effectiveness tab with Measured value at most the target, Target 0 cracked welds | data: Demo action "Preheat plates over 25 mm before welding"

### The life cycle

```
Draft ──Planned──▶ Planned ──Start──▶ In Progress ──Implemented──▶ Implemented
                     ▲                                               │
                     │                                     Check Effectiveness
                     │                                               ▼
        Plan Next Iteration ◀── Not Effective ◀──Not Effective── Checking ──Effective (signed)──▶ Effective
                                                                     ▲                               │
                                                                     └────────Reopen (signed)────────┘
Cancel: from Draft, Planned or Not Effective → Cancelled
```

| From | Button | To | What the app checks | What it does |
|---|---|---|---|---|
| **Draft** | **Planned** | **Planned** | **Owner**, **Due Date**, **What Will Be Done**; except for corrections, **Effective When** and **Check On**, with **Check On** not before **Due Date** | — |
| **Planned** | **Start** | **In Progress** | — | — |
| **In Progress** | **Implemented** | **Implemented** | No task still open | Sets **Implemented On** |
| **Implemented** | **Check Effectiveness** | **Checking** | Except for corrections, **Check On** has come | — |
| **Checking** | **Effective** | **Effective** | **Result of the Check** filled in; when measured, the target is met | A signature with the meaning *Verified* (when Settings require it); marks the effectiveness activity done; the action is locked |
| **Checking** | **Not Effective** | **Not Effective** | **Result of the Check** filled in | Saves the check in **Earlier Iterations**; schedules an activity for the owner: "Not effective: plan iteration *n* of *reference*" |
| **Not Effective** | **Plan Next Iteration** | **Planned** | As **Planned**, and **Check On** after the date of the failed check | **Iteration** goes up by one; **Implemented On**, **Measured** and **Result of the Check** are cleared |
| **Draft**, **Planned**, **Not Effective** | **Cancel** | **Cancelled** | — | The action is locked |
| **Effective** | **Reopen** | **Checking** | You belong to the **Who May Reopen** group | A signature with the meaning *Reopened* |

Every status change is written to the chatter and to the audit trail (Chapter 22).

The scheduled action **ISO: Action Effectiveness Due** runs every day. For each **Implemented** action whose **Check On**
has come (and for every implemented correction), it gives the owner an activity **ISO: Check Action Effectiveness**,
"Check whether *action* worked", due on the check date, unless the action already has one (Chapter 28).

> [!WARNING] A cancelled action cannot be reopened. Cancel only an action that is no longer needed; an action that did
> not work should be marked **Not Effective** and planned again, so the failed check stays on record.

### Procedure: create an action

**Purpose.** Plan an action outside a nonconformity, for example a risk action or an improvement.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Actions`

**Before you begin.** You need the **User** role. For actions on a nonconformity, use **Add Action** on the
nonconformity instead (Chapter 11).

**Steps**

1. Click **New**.
2. Type the **Action**.
3. Choose the **Type**.
4. Choose the **Owner**, the **Process** and the **Due Date**.
5. Choose the record it belongs to: **Nonconformity**, **Risk** or **Opportunity**.
6. Describe **What Will Be Done**.
7. In the **Effectiveness** tab, type **Effective When**, choose **Check On**, and choose the **Measure**. For a
   measured check, type the **Target** and the **Unit**, and choose the **Measured By KPI** if a KPI counts it.
8. Save.

**Result.** The action is saved as **Draft** with its **Reference**.

### Procedure: plan the action and add tasks

**Purpose.** Commit to the plan, and split the work into tasks.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Actions ▸` the action

**Before you begin.** You need the **User** role. The action is **Draft**.

**Steps**

1. Click **Add Task** for each piece of work you want to follow as a task, or add existing tasks in the **Tasks** tab.
2. Click **Planned**.

**Result.** The status is **Planned**. Each **Add Task** shows "Task added to the ISO project." and creates a task named
after the action in the company's ISO project (*ISO Management System*, created the first time), assigned to the owner, with the due date as deadline and
**What Will Be Done** as description.

### Procedure: carry the action out

**Purpose.** Record that the work started and was finished.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Actions ▸` the action

**Before you begin.** You need the **User** role. The action is **Planned**.

**Steps**

1. Click **Start**.
2. Have the tasks done and closed in Project.
3. Click **Implemented**.

**Result.** The status is **Implemented** and **Implemented On** is today. On the check date the owner gets an activity
to check the effectiveness.

### Procedure: check the effectiveness

**Purpose.** Verify, with data, that the action worked (ISO 9001 clause 10.2.1 d).

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Actions ▸` the action, or the activity **ISO: Check Action
Effectiveness**

**Before you begin.** You need the **User** role. The action is **Implemented** and its **Check On** date has come.

**Steps**

1. Click **Check Effectiveness**.
2. For a measured check, type the **Measured** value, or click **Measure Now** to take it from the KPI.
3. Check **Target Met**.
4. Describe what the check showed in **Result of the Check**.
5. Save.
6. If the action worked, click **Effective**. In the **Sign** window, type the **Reason**, your **Login** and
   **Password**, and click **Sign**.
7. If it did not, click **Not Effective**.

**Result.** After **Effective**: the status is **Effective**, the action is locked and the effectiveness activity is
marked done. After **Not Effective**: the status is **Not Effective**, the red banner appears, the check is kept in
**Earlier Iterations**, and the owner gets an activity to plan the next iteration.

> [!NOTE] For a correction, **Check Effectiveness** works at once and only **Result of the Check** (in the **Result**
> tab) is needed before **Effective**.

![FIG-12-07] caption: Signing an effective correction | shoot: Screenshot the Sign window | nav: ISO Compliance ▸ Quality ▸ Corrective Actions ▸ a correction in Checking ▸ Effective | capture: Record, Meaning Verified, New Status Effective, the signed values, Reason, Login, Password | data: A correction added and checked during the test on the demo NCR "Cracked weld on frame FR-B12, lot 2618"

### Procedure: plan the next iteration

**Purpose.** Change an action that did not work and check it again.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Actions ▸` the action

**Before you begin.** You need the **User** role. The action is **Not Effective**.

**Steps**

1. Change **What Will Be Done** and, if needed, **Effective When**, the **Measure** and the **Target**.
2. Set a new **Check On**, later than the failed check and not before the **Due Date**.
3. Change the **Due Date** if needed.
4. Add tasks for the new plan with **Add Task**.
5. Click **Plan Next Iteration**.

**Result.** The status is **Planned**, **Iteration** is one higher, and **Implemented On**, **Measured** and **Result of
the Check** are empty for the new check. The earlier check stays in **Earlier Iterations**.

![FIG-12-08] caption: An action planned again after a failed check | shoot: Screenshot the action form | nav: ISO Compliance ▸ Quality ▸ Corrective Actions ▸ a test action after Not Effective and Plan Next Iteration | capture: Iteration 2, the Earlier Iterations tab with the failed check | data: A test action marked Not Effective and planned again during the test

### Procedure: cancel or reopen an action

**Purpose.** Withdraw an action that is no longer needed, or reopen an effective one when new facts appear.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Actions ▸` the action

**Before you begin.** Cancel: you need the **User** role and the action is **Draft**, **Planned** or **Not Effective**.
Reopen: you belong to the **Who May Reopen** group and the action is **Effective**.

**Steps**

1. To cancel, write the reason in the chatter, then click **Cancel**.
2. To reopen, click **Reopen**, type the **Reason**, your **Login** and **Password** in the **Sign** window, and click
   **Sign**.

**Result.** A cancelled action is locked for good. A reopened action is back in **Checking**: record a new result and
mark it **Effective** (signed again) or **Not Effective**.

### Procedure: print the action report

**Purpose.** Send a corrective action report, in 8D form when the analysis used 8D, to a customer.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Actions ▸` the action

**Before you begin.** You may read the action.

**Steps**

1. Click **Print**.

**Result.** A PDF named *Action - Reference*, titled *Corrective Action Report* with the reference and title, downloads.
It starts with the type of action, the due date (*Overdue* when late), the iteration, the measured value against the
target (when the action has a target) and the effectiveness; then owner, what it is for, process, due, implemented and
check dates. Numbered sections follow: **Team and problem** and **Containment** (from the linked nonconformity and its
root cause analysis, when there are any), **Root cause**, **What is done**, **Effectiveness check** with the criterion,
target, measured value and result, and the earlier checks that failed. When the root cause analysis of the linked
nonconformity, complaint or supplier action uses 8D, **What is done** adds the permanent actions and their validation,
and a last section **Prevent recurrence and closure** holds the prevention and team recognition. The PDF ends with the
sign-off block.

![FIG-12-09] caption: The Corrective Action Report | shoot: Screenshot the first page of the PDF | nav: ISO Compliance ▸ Quality ▸ Corrective Actions ▸ Rework and scrap the 12 frames ▸ Print | capture: The header table, What is done, Effectiveness and the signature table | data: Demo correction "Rework and scrap the 12 frames" (Effective, signed)

### Rules and messages

| Message | Cause |
|---|---|
| "Give the action an owner, a due date and say what will be done." | **Planned** or **Plan Next Iteration** without **Owner**, **Due Date** or **What Will Be Done** |
| "Say how and when its effectiveness will be checked." | **Planned** without **Effective When** or **Check On** (not for corrections) |
| "Check the effectiveness after the action is due, not before." | **Check On** before **Due Date** |
| "Set a new check date for the next iteration." | **Plan Next Iteration** with a **Check On** not later than the failed check |
| "*n* tasks of this action are still open." | **Implemented** while linked tasks are open |
| "The effectiveness check is planned for *date*." | **Check Effectiveness** before **Check On** |
| "Record the result of the effectiveness check." | **Effective** or **Not Effective** with an empty **Result of the Check** |
| "The measured value misses the target: the action is not effective." | **Effective** on a measured check whose target is not met |
| "Choose the KPI that measures this action." | **Measure Now** without **Measured By KPI** |
| "You may not read the records this KPI counts." | **Measure Now** by a user without access to the KPI's records |
| "*action* is locked." | **Add Task** on an effective or cancelled action |
| "*record* is locked. Reopen it to change: *fields*" | Changing an effective or cancelled action |
| "Moving *record* to *status* needs a signature." | Dragging a kanban card to **Effective** |

## 12.4 The CAPA Ageing report

**Purpose.** See which actions stay open too long and which are past their due date, to follow up owners and report to
the management review (ISO 9001 clauses 9.1.3 and 10.2).

**Navigation.** `ISO Compliance ▸ Reporting ▸ CAPA Ageing`

**Before you begin.** You need the **User** or **Top Management** role.

The report holds every open action: all statuses except *Effective* and *Cancelled*, archived actions left out. It is
computed when you open it, so the ages are always today's. It cannot be edited.

| Column | Meaning |
|---|---|
| **Action** | The action. |
| **Type** | Its type. |
| **Owner** | Its owner. |
| **Process** | Its process. |
| **Status** | Its status. |
| **Opened On** | The day the action was created. Hidden by default. |
| **Due Date** | Its due date. |
| **Days Open** | Days since it was created. |
| **Days Overdue** | Days past the due date, counted only while the action is *Draft*, *Planned*, *In Progress* or *Not Effective*. An action waiting for its check is not overdue. |
| **Open** | Button: opens the action. |

Overdue lines are red. Other fields for grouping: **Age** (*0–30 days*, *31–60 days*, *61–90 days*, *91–180 days*,
*Over 180 days*) and **Stage** (*Being carried out*, *Effectiveness check* for **Implemented** and **Checking**, *Not
effective, planned again*).

| View | What it shows |
|---|---|
| **Graph** (opens first) | Bars per **Age**, stacked by **Type** |
| **Pivot** | **Owner** in rows, **Age** in columns, the largest **Days Overdue** in the cells |
| **List** | The columns above |

Filters: **Overdue**, **Waiting for the Effectiveness Check**, **My Actions**. Group by **Age**, **Owner**, **Process**,
**Type** or **Stage**. In the pivot, **Days Open** shows the average.

![FIG-12-10] caption: Open actions by age and type | shoot: Screenshot the CAPA Ageing graph | nav: ISO Compliance ▸ Reporting ▸ CAPA Ageing | capture: The bars per age bucket stacked by type | data: The open demo actions

![FIG-12-11] caption: The CAPA Ageing list with overdue actions in red | shoot: Screenshot the CAPA Ageing list | nav: ISO Compliance ▸ Reporting ▸ CAPA Ageing ▸ List view | capture: Action, Type, Owner, Status, Due Date, Days Open, Days Overdue and the Open button | data: The open demo actions, including "Preheat plates over 25 mm before welding" in stage Effectiveness check

> [!NOTE] The ages count in whole days from the database server's date, not the company's time zone. Around midnight a
> count may differ by one day from what you expect.

## 12.5 Cost of quality

### What it is for

The cost of quality shows what poor quality costs and what you spend to prevent it. Management uses it to decide where
improvement pays (ISO 9001 clauses 9.1.3 and 9.3). Each cost is one entry, in one of four categories:

| Category | Examples |
|---|---|
| *Prevention* | Training, process changes, new equipment that prevents defects |
| *Appraisal* | Inspection, testing, test kits, calibration |
| *Internal failure* | Rework, scrap, re-inspection before delivery |
| *External failure* | Replacements, freight, credit notes and warranty after delivery |

An entry either belongs to a record (a nonconformity, a complaint, a supplier corrective action or a corrective action)
or stands on its own, for example a training budget. Entries are separate from the records, so you can add a cost after
the record is closed.

### What an entry holds

| Field | Meaning |
|---|---|
| **Date** | When the cost arose. Defaults to today. Required. |
| **Category** | See the table above. Default *Internal failure*. Required. |
| **What** | For example *rework labour*, *scrapped material*, *freight*. Required. |
| **Amount** | In the company currency. Required; zero or more. |
| **Process** | The process the cost belongs to. |
| **Record** | The record the cost belongs to. Read-only; set when you add the cost from the record. |
| **Source** | *Nonconformity*, *Complaint*, *Supplier corrective action*, *Corrective action*, or *Other* for an entry on its own. Read-only. |
| **Company** | Shown with several companies. |

Every change to an entry is written to the audit trail (Chapter 22).

### Procedure: record a cost on a record

**Purpose.** Add a cost to the nonconformity, complaint, supplier action or action that caused it.

**Navigation.** The record ▸ **Cost** smart button (on a nonconformity also **Costs** tab ▸ **Record Costs**)

**Before you begin.** You need the **Manager** role.

**Steps**

1. Open the record and click **Cost**.
2. Click **New**.
3. Type the **Date**, choose the **Category**, type **What** and the **Amount**, and choose the **Process**.
4. Save the line.

**Result.** The entry carries the record in **Record** and its **Source**. The **Cost** smart button shows the new total.

### Procedure: record a cost on its own

**Purpose.** Record prevention or appraisal costs that belong to no single record.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Cost of Quality`

**Before you begin.** You need the **Manager** role.

**Steps**

1. Switch to the **List** view.
2. Click **New**.
3. Type the **Date**, choose the **Category**, type **What** and the **Amount**, and choose the **Process**.
4. Save the line.

**Result.** The entry has **Source** *Other* and counts in the report.

### The Cost of Quality report

**Navigation.** `ISO Compliance ▸ Reporting ▸ Cost of Quality` (**Top Management** and **Manager**)

| View | What it shows |
|---|---|
| **Pivot** (opens first) | **Category** in rows, quarters of **Date** in columns, the sum of **Amount** |
| **Graph** | The amount per month, stacked by **Category** |
| **List** | One line per entry, with a total; editable for Managers |
| **Form** | One entry |

Filters: **Failure Costs** (internal and external failure), **Date**. Group by **Category**, **Source**, **Process** or
**Month**. Search by **What** or **Process**.

![FIG-12-12] caption: Cost of quality by category and quarter | shoot: Screenshot the Cost of Quality pivot | nav: ISO Compliance ▸ Reporting ▸ Cost of Quality | capture: Prevention, Appraisal, Internal failure, External failure rows with quarter columns and totals | data: Demo cost entries (rework labour, scrapped frames, induction heaters, test kits, welder training, replacement frames)

![FIG-12-13] caption: The cost entries of a nonconformity | shoot: Screenshot the cost list opened from a nonconformity | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked fillet welds on frame type B ▸ Cost | capture: The two internal failure entries, Record and the total | data: Demo NCR "Cracked fillet welds on frame type B"

### Rules and messages

| Message | Cause |
|---|---|
| "Record a cost as a positive amount." | A negative **Amount** |
| "A cost entry belongs to a record (model and id) or to none." | An entry, usually imported, with only half of the record link |
| "Costs cannot be recorded on *model*." | An entry, usually imported, linked to a kind of record that has no costs |
| "Record the cost of this nonconformity, or tick "No Costs to Record"." | Closing a nonconformity without costs (Chapter 11) |

# 13 Complaints, concerns and speak-up

This chapter covers three ways problems reach the quality team:

- **Complaints** from customers, with deadlines to acknowledge and answer them (ISO 9001 clauses 8.2.1 and 9.1.2).
- **Concerns** raised by your own people under their name, from inside Odoo.
- **Speak-up reports**, made anonymously on a public page. They become concerns too.

A complaint or a concern can lead to a nonconformity (Chapter 11) and corrective actions (Chapter 12).

## 13.1 Who may do what

| Role | Complaints | Concerns |
|---|---|---|
| **Reader** | No access. The **Complaints** menu is hidden. | Raises concerns (**Raise a Concern**, **Speak Up Anonymously**). Does not see the **Concerns** list. |
| **User** (also **Process Owner**, **Document Controller**, **Auditor**) | Creates, reads and edits all complaints of their companies. Presses every status button. Does not see costs. | Sees and works only on the concerns where they are the **Investigator**. Replies to the reporter and raises nonconformities. |
| **Top Management** | Reads all complaints and their costs. | No access. |
| **Manager** | Everything a User does. Also sees and records costs, and deletes complaints that are still **New**. | Sees all concerns, triages them and assigns the investigator. Receives the triage activities. |
| **Administrator** | As Manager. By default the only role that may reopen a closed record (setting **Who May Reopen**, Chapter 22). | As Manager. The only role that sees the name of the reporter on every named concern. Deletes concerns. |

## 13.2 Complaint deadlines in Settings

Every complaint gets two deadlines when it is registered:

- **Acknowledge By**: the date and time it was received, plus a number of hours.
- **Answer By**: the date it was received, plus a number of days.

Set both under `ISO Compliance ▸ Configuration ▸ Settings`, block **Nonconformities and Complaints**, setting
**Complaint Deadlines**.

| Field | Meaning |
|---|---|
| **Acknowledge Complaints Within (Hours)** | Default 24. Sets **Acknowledge By** on each complaint. |
| **Answer Complaints Within (Days)** | Default 10. Proposes **Answer By** on each complaint. You can change the date on the complaint. |

Both settings apply per company. You need **Administrator** to open Settings.

![FIG-13-01] caption: The complaint deadlines in Settings | shoot: Screenshot the Nonconformities and Complaints block of the ISO Compliance settings | nav: ISO Compliance ▸ Configuration ▸ Settings | capture: The Repeat Window and Complaint Deadlines settings with 24 hours and 10 days | data: Demo company defaults

## 13.3 The complaint list

Open `ISO Compliance ▸ Quality ▸ Complaints`. The list opens with the **Open** filter on, so closed and cancelled
complaints are hidden. Remove the filter to see them.

- A complaint that is still **New** and missed its acknowledgement deadline is shown in red.
- Closed and cancelled complaints are shown in grey.
- **Severity** and **Status** are coloured badges.
- **Acknowledge By** and **Answer By** are optional columns, shown by default. **Justified** and **Acknowledged Late**
  are hidden by default.

The search offers the filters **Open**, **My Complaints**, **Acknowledged Late**, **Justified** and **Received**
(by date). You can group by **Customer**, **Status** and **Month**. A kanban view groups the complaints by status.

![FIG-13-02] caption: The complaint list with the open complaints | shoot: Screenshot the Complaints list | nav: ISO Compliance ▸ Quality ▸ Complaints | capture: Both columns of deadlines, the severity and status badges, the late complaint in red | data: Demo complaints "Missing material certificates" (New, late) and "Paint damage on 6 frames" (remove the Open filter to show it Closed)

## 13.4 The complaint form

The **Reference** comes from the sequence `CMP/<year>/<number>`, for example *CMP/2026/0001*.

| Field | Meaning |
|---|---|
| **Reference** | Given when you save. Read-only. |
| **Subject** | A short title, for example *Frames delivered with paint damage*. Required. |
| **Customer** | The customer who complains. Required. |
| **Received By** | How the complaint came in: *Email*, *Phone*, *Visit*, *Portal* or *Other*. Complaints from the customer portal are set to *Portal*. |
| **Received** | When it was received. Defaults to now. **Acknowledge By** and **Answer By** are counted from it. |
| **Order Reference** | The customer's order or your delivery reference. |
| **Item Reference** | The item concerned, for example a part number. |
| **Severity** | *Minor*, *Major* or *Critical*. Default *Minor*. |
| **Handled By** | The internal user who handles the complaint. Required before **Investigate**. |
| **Process** | The process the complaint concerns (Chapter 6). |
| **Acknowledge By** | **Received** plus the hours from Settings. Read-only. |
| **Acknowledged** | When **Acknowledge** was pressed. Shown once set. |
| **Answer By** | **Received** plus the days from Settings. You can change it. |
| **Answered** | When **Send Answer** was pressed. Shown once set. |
| **Signature** | *Signature valid* or *Signature broken*. Shown once the complaint is signed (Chapter 22). |
| **Company** | Shown only with several companies. |
| **Complaint** | The customer's own words: what, when, how many. Required. |
| **Item Description** | A description of the item concerned. |

The tabs:

| Tab | Field | Meaning |
|---|---|---|
| **Investigation** | **Justified** | Ticked when the complaint is founded: your product or service did not meet the requirement. |
| | **Nonconformity** | The nonconformity raised for this complaint. |
| | **Root Cause Analysis** | A root cause analysis (Chapter 12). |
| | **Actions** | Corrective actions linked to the complaint. **Add a line** lists the actions not yet linked to a complaint to pick from; **New** in that list creates a *corrective* action. |
| **Answer** | **Answer to the Customer** | The answer emailed to the customer. Read-only once the complaint is **Answered**. |
| | **Customer Reaction** | *Accepted the answer*, *Did not accept the answer* or *No reply*. Required before **Close**. |
| | **Satisfaction** | *Very unhappy* to *Very happy*. Stays editable after the complaint is closed. |
| **Costs** | **Cost of Quality** | The total of the cost entries. Visible to **Top Management** and **Manager** only. |
| | **No Costs to Record** | Tick when the complaint caused no cost worth recording. |
| | **Record Costs** | Opens the cost entries of this complaint. |
| **Clauses** | | The ISO clauses this complaint is evidence for (Chapter 21). |

Smart buttons at the top right:

- **Cost**: opens the cost entries. **Top Management** and **Manager** only.
- **Signatures**: opens the signatures. Shown once the complaint is signed.

When the complaint missed its acknowledgement deadline, a yellow banner shows at the top:

> This complaint was not acknowledged in time. The delay is recorded in the audit trail.

The connections add fields to this form: **Product**, **Lot** and **Sales Order** (Chapter 23), the satisfaction
survey (Chapter 23) and the helpdesk ticket (Chapter 24).

![FIG-13-03] caption: A complaint acknowledged late | shoot: Screenshot the complaint form | nav: ISO Compliance ▸ Quality ▸ Complaints ▸ Missing material certificates | capture: The yellow late banner, the Acknowledge button, Acknowledge By in the past | data: Demo complaint "Missing material certificates" from Nordwerk Maschinenbau GmbH

![FIG-13-04] caption: A closed complaint with its nonconformity, cost and signature | shoot: Screenshot the complaint form on the Investigation tab | nav: ISO Compliance ▸ Quality ▸ Complaints ▸ Paint damage on 6 frames (remove the Open filter) | capture: The status bar on Closed, the Cost and Signatures smart buttons, Justified ticked, the Nonconformity field | data: Demo complaint "Paint damage on 6 frames"

## 13.5 Complaint life cycle

```
New ──Acknowledge──▶ Acknowledged ──Investigate──▶ Investigating ──Send Answer──▶ Answered
New ──Cancel──▶ Cancelled
Acknowledged ──Send Answer──▶ Answered
Answered ──Investigate Further──▶ Investigating
Answered ──Close (signed)──▶ Closed
Closed ──Reopen (signed)──▶ Investigating
```

| From | Button | To | Checks | What it does |
|---|---|---|---|---|
| **New** | **Acknowledge** | **Acknowledged** | None. | Records **Acknowledged**. If it is after **Acknowledge By**, records the delay (section 13.7). If the customer has an email address, emails "We received your complaint *reference*". |
| **New** | **Cancel** | **Cancelled** | None. | Locks the complaint. |
| **Acknowledged** | **Investigate** | **Investigating** | **Handled By** is set. | |
| **Acknowledged**, **Investigating** | **Raise Nonconformity** | (no change) | Shown while no nonconformity is linked. | Creates the nonconformity, ticks **Justified** and opens the new nonconformity. |
| **Acknowledged**, **Investigating** | **Send Answer** | **Answered** | **Answer to the Customer** is filled in. | Records **Answered**. If the customer has an email address, emails "Our answer to your complaint *reference*" with your answer. |
| **Answered** | **Investigate Further** | **Investigating** | **Handled By** is set. | The answer becomes editable again. |
| **Answered** | **Close** | **Closed** | **Customer Reaction** is set. A justified complaint has a nonconformity or an action, and costs recorded or **No Costs to Record** ticked. | Asks for a signature with the meaning *Closed* (Chapter 22). Locks the complaint. |
| **Closed** | **Reopen** | **Investigating** | You are in the **Who May Reopen** group. | Asks for a signature with the meaning *Reopened*. |

Every status change is written to the audit trail (Chapter 22). **Closed** and **Cancelled** complaints are locked:
every field is read-only except **Satisfaction**, the clauses and the chatter.

> [!NOTE] A signature is needed only when its meaning is ticked in **Signature Required For** in Settings. All
> meanings are ticked by default. Without the *Closed* meaning, **Close** closes the complaint at once.

## 13.6 Procedures for complaints

### Register a complaint

**Purpose.** Record a complaint received by email, phone or visit.

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints`

**Before you begin.** You need **User**. The customer must exist as a contact. Give it an email address if you want
the acknowledgement and the answer emailed.

**Steps**

1. Click **New**.
2. Type the **Subject**.
3. Choose the **Customer**.
4. Choose how it was **Received By**, and correct **Received** if it came in earlier.
5. Type the **Order Reference** and **Item Reference** if you know them.
6. Choose the **Severity**.
7. Choose who it is **Handled By**, and the **Process**.
8. Type the customer's words in **Complaint**, and describe the item in **Item Description**.
9. Save.

**Result.** The complaint gets its reference and is **New**. **Acknowledge By** and **Answer By** are filled in.

### Acknowledge a complaint

**Purpose.** Confirm to the customer that you received the complaint.

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint

**Before you begin.** You need **User**. The complaint is **New**.

**Steps**

1. Click **Acknowledge**.

**Result.** The complaint is **Acknowledged** and **Acknowledged** shows the time. If the customer has an email
address, the acknowledgement email is sent and appears in the chatter. It gives the reference and the **Answer By**
date. If you acknowledged after **Acknowledge By**, the delay is recorded (section 13.7).

### Investigate and link a nonconformity or actions

**Purpose.** Find out whether the complaint is founded and act on it (ISO 9001 clause 10.2).

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint

**Before you begin.** You need **User**. The complaint is **Acknowledged**. **Handled By** is set.

**Steps**

1. Click **Investigate**.
2. Open the **Investigation** tab.
3. If the complaint is founded, tick **Justified**.
4. To record the problem as a nonconformity, click **Raise Nonconformity** in the header.
5. Alternatively, pick an existing nonconformity in **Nonconformity**.
6. To add a corrective action without a nonconformity, click **Add a line** under the actions and pick an existing
   action, or click **New** to create one (Chapter 12).
7. Pick a **Root Cause Analysis** if you made one.
8. Save.

**Result.** The complaint is **Investigating**. **Raise Nonconformity** creates a nonconformity and opens it. The
new nonconformity copies the subject, complaint text, customer, item, process and severity, and has the type
*Product*. Its owner is the person in **Handled By**. The complaint is linked to it and marked **Justified**. The
**Raise Nonconformity** button then disappears.

### Send the answer

**Purpose.** Tell the customer what you found and what you did.

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint ▸ **Answer** tab

**Before you begin.** You need **User**. The complaint is **Acknowledged** or **Investigating**.

**Steps**

1. Type the answer in **Answer to the Customer**.
2. Click **Send Answer**.

**Result.** The complaint is **Answered**. **Answered** shows the time. If the customer has an email address, the
email "Our answer to your complaint *reference*" is sent with your text and appears in the chatter. The answer is
now read-only.

### Record the reaction and close the complaint

**Purpose.** Close the complaint once the customer has reacted, with a signature.

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint

**Before you begin.** You need **User**. The complaint is **Answered**. For a justified complaint, you need a
nonconformity or an action, and a **Manager** must record its costs or tick **No Costs to Record** (see below).

**Steps**

1. Open the **Answer** tab.
2. Choose the **Customer Reaction**.
3. Choose the **Satisfaction**, if the customer gave one.
4. Save.
5. Click **Close**.
6. In the **Sign** dialog, check the values under **You Sign These Values**.
7. Type the **Reason**, for example *Customer accepted the replacement*.
8. Type your **Login** and **Password**, and the **Authenticator Code** if it is asked.
9. Click **Sign**.

**Result.** The complaint is **Closed** and locked. The **Signatures** smart button appears and **Signature** shows
*Signature valid*.

> [!IMPORTANT] A **User** cannot see the **Costs** tab. Before closing a justified complaint, ask a **Manager** to
> record the costs or tick **No Costs to Record**. Otherwise **Close** is refused.

### Record the costs of a complaint

**Purpose.** Record what the complaint cost (replacements, freight, credit notes) for the cost of quality report
(Chapter 19).

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint ▸ **Costs** tab

**Before you begin.** You need **Manager**. **Top Management** can only read the costs.

**Steps**

1. Click **Record Costs**.
2. Click **New**.
3. Type the **Date**, choose the **Category** (*Prevention*, *Appraisal*, *Internal failure* or *External failure*),
   type the **Description** and the **Amount**.
4. Save, and go back to the complaint.
5. If there was no cost, tick **No Costs to Record** instead, and save.

**Result.** **Cost of Quality** and the **Cost** smart button show the total. You can add costs even after the
complaint is closed.

### Investigate further

**Purpose.** Look again when the answer was not enough, for example when the customer did not accept it.

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint

**Before you begin.** You need **User**. The complaint is **Answered**.

**Steps**

1. Click **Investigate Further**.

**Result.** The complaint is back in **Investigating** and the answer can be edited. Send a new answer with **Send
Answer** when you are ready.

### Cancel a complaint

**Purpose.** Withdraw a complaint registered by mistake.

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint

**Before you begin.** You need **User**. The complaint is **New**.

**Steps**

1. Click **Cancel**.

**Result.** The complaint is **Cancelled** and locked. A cancelled complaint cannot be reopened.

### Reopen a closed complaint

**Purpose.** Change a closed complaint, for example when the customer comes back on the same problem.

**Navigation.** `ISO Compliance ▸ Quality ▸ Complaints ▸` the complaint (remove the **Open** filter)

**Before you begin.** You must be in the group set in **Who May Reopen** (by default **Administrator**).

**Steps**

1. Click **Reopen**.
2. Type the **Reason**.
3. Type your **Login** and **Password**, and the **Authenticator Code** if it is asked.
4. Click **Sign**.

**Result.** The complaint is **Investigating** again and can be edited. If you change a signed value, the old
signature shows as *Signature broken* until the complaint is closed and signed again.

> [!WARNING] A reopen is a signed event in the audit trail and cannot be undone. Reopen only to correct the record,
> never to tidy it up before an audit.

### See a customer's complaints

**Purpose.** See all complaints of a customer from its contact.

**Navigation.** `Contacts ▸` the customer

**Before you begin.** You need **User**. The customer has at least one complaint.

**Steps**

1. Click the **Complaints** smart button.

**Result.** The list shows the complaints of the customer and of its contacts, in the current company. **New**
creates a complaint for this customer.

## 13.7 Late acknowledgement

A late acknowledgement is never blocked. It is recorded. It is recorded in two cases:

- someone presses **Acknowledge** after **Acknowledge By**;
- the scheduled action **ISO: Complaint Deadlines** (every hour) finds a complaint still **New** after
  **Acknowledge By**.

Either way, and only once per complaint, the app:

- ticks **Acknowledged Late** (the list filter of the same name finds these complaints), and shows the yellow banner;
- writes a *Deadline missed* event to the audit trail;
- schedules an **ISO: Complaint** activity "Complaint *reference* was not acknowledged in time" for up to three
  users with the **Manager** role in that company.

The KPI *Complaints acknowledged in time* counts these complaints (Chapter 19).

> [!NOTE] The **Answer By** date is shown in the list, but no reminder is sent for it. Use the **Answer By** column
> to follow it.

## 13.8 Complaints on the customer portal

Customers with a portal account see their complaints under **Complaints** in their portal. They can register a new
complaint, read your answer, and accept it or not, with a rating. A portal complaint arrives as **New** with
**Received By** *Portal* and no **Handled By**. The first **Manager** of the company gets an activity to acknowledge
it and assign it. When the customer does not accept the answer, the complaint goes back to **Investigating**, if
**Handled By** is set. The handler, or a **Manager**, gets an activity to look again. The complaint pages sit in the
same frame as the supplier pages, with the customer's company, a menu with counts and their contact. See Chapter 21.

## 13.9 Concerns

A concern is a quality, safety, environmental or ethics problem raised by anyone in the company. People can report
under their name or anonymously. Acting on concerns shows a quality culture where people can speak up. This covers
ISO 9001 clause 5.1.1, ISO 14001 clause 7.4 and ISO 45001 clause 5.4, which asks for reporting without fear of
reprisal.

There are two ways to raise a concern:

| Way | Menu | Reporter |
|---|---|---|
| **Raise a Concern** | `ISO Compliance ▸ Quality ▸ Raise a Concern` | Named. Your user is stored on the concern. |
| Speak-up page | `ISO Compliance ▸ Quality ▸ Speak Up Anonymously`, or the address `/iso/speak-up` | Anonymous. Nothing about the reporter is stored. |

Every report gets a **follow-up code**. The code is shown once and stored only as a hash, so even an administrator
cannot read it back. With the code, the reporter reads the answers and replies on the follow-up page
`/iso/speak-up/follow-up`, without logging in.

### Who sees what

| Information | Who sees it |
|---|---|
| The concern itself (category, text, status, outcome) | **Manager** and **Administrator**: all concerns. **User**: only the concerns where they are the **Investigator**. |
| The name of a named reporter (**Reported By**) | **Administrator**, and the user set as **Investigator**. Everyone else reads "Hidden: only the investigator and ISO administrators see it". |
| An anonymous reporter | Nobody. **Reported By** shows *Anonymous*. |
| The answers and the outcome | The reporter, with the follow-up code. |

The app protects anonymous reporters in these ways:

- The speak-up page does not store a user, IP address, browser or email.
- Every concern, named or anonymous, is created by *OdooBot*, so the record's creator never shows the reporter.
- The audit trail records a speak-up report as made by the public speak-up page.
- A nonconformity raised from a concern never copies the reporter.

> [!IMPORTANT] Opening **Speak Up Anonymously** while you are logged in still gives an anonymous report: the page
> does not read your session. The text itself can give you away, so do not write your name in it.

### Raise a named concern

**Purpose.** Report a concern under your name from inside Odoo.

**Navigation.** `ISO Compliance ▸ Quality ▸ Raise a Concern`

**Before you begin.** You need **Reader** or any higher role.

**Steps**

1. Choose the **Category**: *Quality*, *Ethics and integrity*, *Health and safety*, *Environment* or *Other*.
2. Describe the problem in **What Happened**: what, where and when.
3. Click **Send**.
4. Copy **Your Follow-up Code** and keep it safe.
5. Click **Close**.

**Result.** The dialog shows "Thank you. Your concern *reference* was received." with **Your Follow-up Code** and
the **Follow-up Page** link. The concern is **Received**, with the reference `CON/<year>/<number>`. The first user
with the **Manager** role in the company (or the administrator when there is none) gets an activity "Triage concern
*reference*".

> [!WARNING] The follow-up code is shown only once. Once you close the dialog, nobody can show it again. Without it,
> you cannot read the answers on the follow-up page.

![FIG-13-05] caption: A named concern sent, with its follow-up code | shoot: Screenshot the Raise a Concern dialog after Send | nav: ISO Compliance ▸ Quality ▸ Raise a Concern | capture: The green confirmation, the follow-up code and the Follow-up Page link | data: A new concern, Category Health and safety, "Guard missing on press 2"

### Report anonymously on the speak-up page

**Purpose.** Report a concern without giving your name.

**Navigation.** `ISO Compliance ▸ Quality ▸ Speak Up Anonymously` (opens a new browser tab), or the address
`/iso/speak-up` from any browser, without logging in.

**Before you begin.** Nothing. The page is public.

The page opens with its promise: three chips say the report is **Anonymous**, **Read only by the team that handles
concerns**, and that you get a **Follow-up code to read our answers**. A short note explains what the page does not
record. The topic is chosen from five cards: **Quality**, **Health and safety**, **Environment**, **Ethics and
integrity** and **Other**, each with a short example.

**Steps**

1. Under **1 · What is it about?**, click the card of the topic.
2. Under **2 · What happened?**, describe where and when, what you saw and who else knows.
3. Click **Send**.
4. Write down or copy the follow-up code on the **Thank you** page.

**Result.** The page shows "Your report *reference* was received." and the follow-up code. The concern is
**Received**, **Channel** *Speak-up page*, **Anonymous** ticked. The triage activity goes to the first **Manager**,
as for a named concern.

> [!NOTE] With several companies, the page reports to the first company in the company list. To report to another
> company, add its ID to the address, for example `/iso/speak-up?company_id=2`. The **Website** connection shows the
> page in the website's layout and menu (Chapter 23).

![FIG-13-06] caption: The anonymous speak-up page | shoot: Screenshot the speak-up page in a private browser window | nav: /iso/speak-up | capture: The three promise chips, the anonymity note, the five topic cards, What happened?, Send and the follow-up link | data: Demo company

![FIG-13-07] caption: The follow-up code after an anonymous report | shoot: Screenshot the Thank you page | nav: /iso/speak-up ▸ Send | capture: The report reference and the follow-up code in its framed box | data: A new anonymous report, Category Quality

### Follow up on a report

**Purpose.** Read the status, the answers and the outcome, and reply. This works for both named and anonymous
reports.

**Navigation.** `/iso/speak-up/follow-up`, or **I already have a follow-up code** on the speak-up page.

**Before you begin.** You have the follow-up code.

**Steps**

1. Paste the code in **Follow-up code**.
2. Click **Open my report**.
3. Read the **Status**, the **Outcome** (shown once the concern is **Resolved** or **Closed**) and the **Messages**.
4. To answer, type your message under **Reply**.
5. Click **Send reply**.

**Result.** The page shows "Your reply was sent." Your message appears under **Messages** as *You*, and on the
concern's **Dialogue with Reporter** tab as *Reporter*. Once the concern is **Closed**, you can still read it but
not reply.

> [!IMPORTANT] Nobody is notified of a reporter's reply. The investigator must look at the **Dialogue with
> Reporter** tab. The reporter is not emailed either: they must come back to the follow-up page.

![FIG-13-08] caption: The follow-up page of a report | shoot: Screenshot the follow-up page after Open my report | nav: /iso/speak-up/follow-up | capture: Status, Outcome, the messages from the investigation team and the reporter, the Reply box | data: The report from FIG-13-07, after a Reply to Reporter

### The concern list and form

Open `ISO Compliance ▸ Quality ▸ Concerns`. The list opens with the **Open** filter, which hides closed concerns.
Concerns waiting for triage show in red. Other filters: **Waiting Triage** and **Assigned to Me**. You can group by
**Category** and **Status**. There is no **New** button on the list or the form: concerns come only from **Raise a
Concern** and the speak-up page.

| Field | Meaning |
|---|---|
| **Reference** | `CON/<year>/<number>`. |
| **Category** | *Quality*, *Ethics and integrity*, *Health and safety*, *Environment* or *Other*. |
| **Channel** | *Internal form* (**Raise a Concern**) or *Speak-up page*. Read-only. |
| **Anonymous** | Ticked for speak-up reports. Read-only. |
| **Reported By** | *Anonymous*, the reporter's name, or the "Hidden..." text (see *Who sees what*). |
| **Received** | When the concern was received. |
| **Severity** | *Low*, *Medium*, *High* or *Urgent*. Set at triage. Required before **Investigate**. |
| **Investigator** | The internal user who investigates. Required before **Investigate**. |
| **Process** | The process concerned. |
| **Feedback Given On** | When the team last replied to the reporter. Set by **Reply to Reporter**. Read-only. |
| **Company** | Shown only with several companies. |
| **What Happened** | The reporter's text. Always read-only. |
| **Outcome** tab | What the investigation found and what was done. Required before **Resolved**. The reporter reads it on the follow-up page. |
| **Dialogue with Reporter** tab | The messages exchanged with the reporter: **Date**, **From** (*Reporter* or *Investigation team*), **Message**. Read-only. |

The **Nonconformities** smart button shows when nonconformities were raised from the concern. **Users** see it.

![FIG-13-09] caption: The concern list | shoot: Screenshot the Concerns list as the admin | nav: ISO Compliance ▸ Quality ▸ Concerns | capture: Category, channel, anonymous flag, status badges in red for Received | data: Demo concerns "Fume extraction in welding cell 3..." (named) and "Inspection stamps are sometimes applied..." (anonymous)

![FIG-13-10] caption: A named concern under investigation | shoot: Screenshot the concern form | nav: ISO Compliance ▸ Quality ▸ Concerns ▸ the fume extraction concern | capture: The header buttons, Reported By, Severity, Investigator and the Outcome tab | data: Demo concern "Fume extraction in welding cell 3 has been weak for two weeks." after triage and Investigate

### Concern life cycle

```
Received ──Start Triage──▶ Triage ──Investigate──▶ Investigating ──Resolved──▶ Resolved ──Close──▶ Closed
Triage ──Close──▶ Closed          (for example a duplicate, after a reply to the reporter)
Closed ──Reopen (signed)──▶ Investigating
```

| From | Button | To | Checks |
|---|---|---|---|
| **Received** | **Start Triage** | **Triage** | None. |
| **Triage** | **Investigate** | **Investigating** | **Severity** and **Investigator** are set. |
| **Investigating** | **Resolved** | **Resolved** | **Outcome** is filled in. |
| **Triage**, **Resolved** | **Close** | **Closed** | The reporter got an answer (**Feedback Given On** is set). |
| **Closed** | **Reopen** | **Investigating** | You are in **Who May Reopen**. Signed with the meaning *Reopened*. |

**Reply to Reporter** is shown in every status except **Received** and **Closed**. **Raise Nonconformity** is shown
in **Triage**, **Investigating** and **Resolved**. A **Closed** concern is locked.

The scheduled action **ISO: Concern Triage SLA** runs every hour. When a concern is still **Received** 48 hours
after it came in, every **Manager** of the company gets an activity "Concern *reference* waits for triage for more
than 48 hours". This happens once per concern.

### Triage and assign a concern

**Purpose.** Decide how serious the concern is and who investigates it.

**Navigation.** `ISO Compliance ▸ Quality ▸ Concerns ▸` the concern (filter **Waiting Triage**)

**Before you begin.** You need **Manager**.

**Steps**

1. Click **Start Triage**.
2. Choose the **Severity**.
3. Choose the **Investigator**, and the **Process** if it helps.
4. Save.
5. Click **Investigate**.

**Result.** The concern is **Investigating**. The investigator now finds it under **Assigned to Me** and, for a
named concern, sees the reporter's name.

> [!NOTE] To close a concern at triage, for example a duplicate, first click **Reply to Reporter** and explain why.
> Then click **Close**.

### Reply to the reporter

**Purpose.** Thank the reporter, ask a question or give the outcome.

**Navigation.** `ISO Compliance ▸ Quality ▸ Concerns ▸` the concern

**Before you begin.** You need **Manager**, or **User** if you are the investigator. The concern is in **Triage**,
**Investigating** or **Resolved**.

**Steps**

1. Click **Reply to Reporter**.
2. Type the message. Do not include names.
3. Click **Send**.

**Result.** The message is added to **Dialogue with Reporter** as *Investigation team*. **Feedback Given On** shows
the time. The reporter reads it on the follow-up page.

![FIG-13-11] caption: The Reply to Reporter dialog | shoot: Screenshot the Reply to Reporter dialog | nav: ISO Compliance ▸ Quality ▸ Concerns ▸ the fume extraction concern ▸ Reply to Reporter | capture: The warning text and the message box | data: Demo concern "Fume extraction in welding cell 3..."

### Record the outcome and close the concern

**Purpose.** Finish the investigation and tell the reporter what was done.

**Navigation.** `ISO Compliance ▸ Quality ▸ Concerns ▸` the concern

**Before you begin.** You need **Manager**, or **User** if you are the investigator. The concern is
**Investigating**.

**Steps**

1. Open the **Outcome** tab and type what the investigation found and what was done.
2. Save.
3. Click **Resolved**.
4. Click **Reply to Reporter**, tell the reporter the outcome, and click **Send**.
5. Click **Close**.

**Result.** The concern is **Closed** and locked. The reporter sees the status, the outcome and your message on the
follow-up page.

### Raise a nonconformity from a concern

**Purpose.** Record a nonconformity the concern revealed, so it gets a root cause and corrective actions.

**Navigation.** `ISO Compliance ▸ Quality ▸ Concerns ▸` the concern

**Before you begin.** You need **User**. The concern is in **Triage**, **Investigating** or **Resolved**.

**Steps**

1. Click **Raise Nonconformity**.

**Result.** A nonconformity "From concern *reference*" opens, with the concern's text. It has the type *Process* for
a *Quality* concern and *System* for the other categories. Its source is *Concern* and its owner is the
investigator. The reporter is not copied. Each click creates a new nonconformity. Continue in Chapter 11.

### Reopen a closed concern

**Purpose.** Investigate again, for example when the reporter replies that the problem is back.

**Navigation.** `ISO Compliance ▸ Quality ▸ Concerns ▸` the concern (remove the **Open** filter)

**Before you begin.** You must be in the group set in **Who May Reopen** (by default **Administrator**).

**Steps**

1. Click **Reopen**.
2. Type the **Reason**, your **Login** and **Password** (and the **Authenticator Code** if asked).
3. Click **Sign**.

**Result.** The concern is **Investigating** again. The reporter can reply on the follow-up page again.

> [!NOTE] The follow-up codes of the demo concerns were shown only when the demo data was loaded. To test the
> follow-up page, send a new report first.

## 13.10 Rules and messages

| Message | Cause |
|---|---|
| "Choose who handles *complaint*." | **Investigate** or **Investigate Further** without **Handled By**. |
| "Write the answer to the customer." | **Send Answer** with an empty **Answer to the Customer**. |
| "Record how the customer reacted to the answer." | **Close** without **Customer Reaction**. |
| "A justified complaint needs a nonconformity or an action." | **Close** on a justified complaint with no **Nonconformity** and no action. |
| "Record the cost of this complaint, or tick "No Costs to Record"." | **Close** on a justified complaint with no cost entry and **No Costs to Record** not ticked. |
| "Set the severity and the investigator first." | **Investigate** on a concern without **Severity** or **Investigator**. |
| "Record the outcome of the investigation." | **Resolved** with an empty **Outcome**. |
| "Tell the reporter the outcome first (Reply to Reporter)." | **Close** on a concern before any **Reply to Reporter**. |
| "Describe what happened." | A concern sent with an empty text. |
| "Too many reports in the last hour. Please try again later." | The speak-up page received 30 reports in the last hour. |
| "No report matches this code." | Wrong follow-up code on the follow-up page. |
| "*record* cannot go from *status* to *status*." | A status change the life cycle does not allow, for example from an import. |
| "*record* is locked. Reopen it to change: *fields*" | An edit of a closed or cancelled complaint, or a closed concern. |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting a complaint that is no longer **New**, or a concern no longer **Received**. |
| "You are not allowed to reopen records." | **Reopen** by a user outside **Who May Reopen**. |

# 14 Suppliers

ISO 9001 clause 8.4 asks you to control external providers: decide which suppliers you may buy from and for what,
evaluate them regularly, and act when they fail. ISO Compliance does this with four records:

| Record | Menu | Purpose |
|---|---|---|
| Supplier approval | `ISO Compliance ▸ Quality ▸ Approved Suppliers` | The approved supplier list: status, scope, conditions and re-evaluation date. Approving is a signed decision. |
| Certificate | `ISO Compliance ▸ Quality ▸ Certificates` | The supplier's certificates (ISO 9001, IATF 16949, EN 1090...) with expiry reminders. |
| Evaluation | `ISO Compliance ▸ Quality ▸ Evaluations` | A periodic weighted score for quality, delivery and responsiveness. |
| Corrective action request (SCAR) | `ISO Compliance ▸ Quality ▸ Corrective Action Requests` | A request asking the supplier for containment, root cause and corrective actions, with an answer deadline. |

`ISO Compliance ▸ Reporting ▸ Supplier Scorecards` compares the scores over time.

With the **Purchase** connection, the app warns about or blocks purchase orders for suppliers that are disqualified
or overdue for re-evaluation (Chapter 23).

## 14.1 Who may do what

| Role | Approved Suppliers | Certificates | Evaluations | Corrective Action Requests |
|---|---|---|---|---|
| **Reader** | Read | Read | No menu | No menu |
| **User** (also **Process Owner**, **Document Controller**) | Read | Create and edit | Read | Create, edit, every status button |
| **Auditor** | Create, edit, every status button | Create and edit | Create, edit, **Done** | As User |
| **Top Management** | Read | Read | Read | Read, with costs |
| **Manager** | As Auditor, and delete | As Auditor, and delete | As Auditor, and delete | As User, with costs, and delete |
| **Administrator** | As Manager. By default the only role that may reopen (**Who May Reopen**, Chapter 22). | | | |

Suppliers with a portal account see their own certificates, finished evaluations and corrective action requests on
the portal (section 14.8 and Chapter 21).

## 14.2 Supplier settings

Open `ISO Compliance ▸ Configuration ▸ Settings`, block **Suppliers**. You need **Administrator**. The settings apply
per company.

| Setting | Field | Meaning |
|---|---|---|
| **Evaluation Weights** | **Quality Weight (%)** | Default 50. |
| | **Delivery Weight (%)** | Default 30. |
| | **Responsiveness Weight (%)** | Default 20. The three weights must add up to 100. They are copied to each new evaluation. |
| **Scores and Answers** | **Minimum Supplier Score** | Default 60. A finished evaluation below this score suggests probation. |
| | **Supplier Answer Time (Days)** | Default 14. Proposes the **Answer Requested By** date of a new corrective action request. |

> [!NOTE] Settings does not check that the weights add up to 100. The check happens when you finish an evaluation
> (section 14.6).

With the **Purchase** connection, this block also holds **Unapproved Suppliers on Purchase Orders** (Chapter 23).

![FIG-14-01] caption: The supplier settings | shoot: Screenshot the Suppliers block of the ISO Compliance settings | nav: ISO Compliance ▸ Configuration ▸ Settings | capture: Evaluation Weights 50/30/20, Minimum Supplier Score 60, Supplier Answer Time 14 days | data: Demo company defaults

## 14.3 Approved suppliers

### The list

Open `ISO Compliance ▸ Quality ▸ Approved Suppliers`. Each supplier has one approval per company. The
**Status** badge is green for **Approved**, blue for **Being Evaluated** and **Approved with Conditions**, orange
for **On Probation** and red for **Disqualified**.

Search filters:

- **Approved** (both approved statuses);
- **Probation or Disqualified**;
- **Critical**;
- **Re-evaluation Due**: **Re-evaluate By** within the next 30 days or already past.

You can group by **Status**.

![FIG-14-02] caption: The approved supplier list | shoot: Screenshot the Approved Suppliers list | nav: ISO Compliance ▸ Quality ▸ Approved Suppliers | capture: The four suppliers with scope, critical flag, last score and grade, Re-evaluate By and the status badges | data: Demo suppliers Nordic Castings AB (Approved), BlueCoat Finishing (Approved with Conditions), Baltic Steel Trading (On Probation), Fasteners Direct GmbH (Being Evaluated)

### The form

| Field | Meaning |
|---|---|
| **Supplier** | The supplier, a company contact. Required. Read-only once saved. |
| **Responsible** | Who follows the supplier. Gets the re-evaluation, certificate and low-score activities. Defaults to you. |
| **Critical Supplier** | Tick when the supplier's failure would directly affect product conformity. |
| **Re-evaluate By** | The date by which the supplier is evaluated again. Required, and later than today, to approve. |
| **Last Score** | The score of the latest finished evaluation. |
| **Last Grade** | Its grade, *A* to *D*. |
| **Signature** | *Signature valid* or *Signature broken*. Shown once the approval is signed. |
| **Company** | Shown only with several companies. |
| **Approved For** | What you may buy from this supplier, for example *Grey iron castings to drawing, max 40 kg*. Required to approve. |
| **Conditions** | What the supplier must do, or what you check on every delivery. Required for **Approve with Conditions**. Shown in **Being Evaluated** and **Approved with Conditions**. |
| **Reason** | Why the supplier is on probation or disqualified. Required for **Probation** and **Disqualify**. Shown in **Approved**, **Approved with Conditions**, **On Probation** and **Disqualified**. |

The **Product** connection adds **Approved Categories**, the product categories you may buy from this supplier
(Chapter 23).

The tabs:

- **Certificates**: the supplier's certificates. You can add and edit them directly in the list. Expired ones are
  red and expiring ones orange.
- **Evaluations**: the evaluations of this supplier, read-only. Use **Evaluate** to add one.
- **Clauses**: the ISO clauses this approval is evidence for (Chapter 21).

The smart buttons:

- **Nonconformities**: the nonconformities of this supplier and its contacts.
- **SCARs**: the corrective action requests.
- **Signatures**: shown once the approval is signed.

![FIG-14-03] caption: An approved critical supplier with its certificate and evaluation | shoot: Screenshot the supplier approval form | nav: ISO Compliance ▸ Quality ▸ Approved Suppliers ▸ Nordic Castings AB | capture: The header buttons, smart buttons Nonconformities, SCARs and Signatures, Last Score and Grade, the Certificates tab with the orange expiring certificate | data: Demo supplier Nordic Castings AB

![FIG-14-04] caption: A supplier on probation with its reason | shoot: Screenshot the supplier approval form | nav: ISO Compliance ▸ Quality ▸ Approved Suppliers ▸ Baltic Steel Trading | capture: The On Probation status, the Reason, Last Grade D, the Evaluations tab | data: Demo supplier Baltic Steel Trading

### Approval statuses

| Status | Meaning | Buttons shown |
|---|---|---|
| **Being Evaluated** | New supplier, or one being evaluated again. Not approved yet. | **Approve**, **Approve with Conditions**, **Evaluate**, **Disqualify**, **Scorecard** |
| **Approved** | You may buy within **Approved For**. | **Evaluate**, **Probation**, **Disqualify**, **Re-evaluate**, **Scorecard** |
| **Approved with Conditions** | You may buy, under the **Conditions**. | **Approve**, **Evaluate**, **Probation**, **Disqualify**, **Scorecard** |
| **On Probation** | Still supplying, under watch after poor performance. | **Approve**, **Evaluate**, **Disqualify**, **Scorecard** |
| **Disqualified** | You must not buy from this supplier. | **Evaluate**, **Re-evaluate**, **Scorecard** |

| Button | Moves to | Checks | What it does |
|---|---|---|---|
| **Approve** | **Approved** | **Approved For** filled in. **Re-evaluate By** later than today. | Asks for a signature with the meaning *Approved* (Chapter 22). |
| **Approve with Conditions** | **Approved with Conditions** | As **Approve**, and **Conditions** filled in. | Asks for a signature with the meaning *Approved*. |
| **Probation** | **On Probation** | **Reason** filled in. | |
| **Disqualify** | **Disqualified** | **Reason** filled in. | |
| **Re-evaluate** | **Being Evaluated** | None. | |
| **Evaluate** | (no change) | | Opens a new evaluation for this supplier (section 14.6). |
| **Scorecard** | (no change) | | Prints the supplier scorecard PDF (section 14.9). |

Every status change is written to the audit trail. The partner contact shows the status as **ISO Supplier Status**,
or *Not evaluated* when the supplier has no approval.

> [!WARNING] The approval signature covers **Supplier**, **Approved For**, **Conditions** and **Re-evaluate By**.
> These fields stay editable after approval. If you change one, **Signature** turns to *Signature broken*. To change
> the scope or extend the date, use **Re-evaluate**, make the change, and approve again with a new signature.

> [!IMPORTANT] In **Being Evaluated**, the **Reason** field is not shown, so **Disqualify** is refused with "Give
> the reason." A supplier still being evaluated cannot be disqualified from the form.

> [!NOTE] **Approved with Conditions** has no **Re-evaluate** button. From that status you can **Approve** (lift
> the conditions), put the supplier on **Probation**, or **Disqualify** it.

The scheduled action **ISO: Supplier Re-evaluation** runs daily. For each approval that is **Approved**, **Approved
with Conditions** or **On Probation**, and whose **Re-evaluate By** is within 30 days, it schedules an **ISO: Supplier
Follow-up** activity "Evaluate *supplier* again" for the **Responsible**, due on **Re-evaluate By**. This happens once
per approval period. A new approval starts a new period.

### Add a supplier to the approved supplier list

**Purpose.** Start the approval of a new supplier.

**Navigation.** `ISO Compliance ▸ Quality ▸ Approved Suppliers`

**Before you begin.** You need **Auditor**. The supplier exists as a company contact.

**Steps**

1. Click **New**.
2. Choose the **Supplier**.
3. Check the **Responsible**.
4. Tick **Critical Supplier** if its failure would affect product conformity.
5. Type what you buy from it in **Approved For**.
6. Set **Re-evaluate By**, for example one year from today.
7. Open the **Certificates** tab, click **Add a line**, and type the certificate, its **Number**, **Issued By** and
   **Expires On**.
8. Save.

**Result.** The supplier is **Being Evaluated**. The partner's **ISO Supplier** smart button shows *Being
Evaluated*.

### Approve a supplier

**Purpose.** Record the signed decision that you may buy from the supplier.

**Navigation.** `ISO Compliance ▸ Quality ▸ Approved Suppliers ▸` the supplier

**Before you begin.** You need **Auditor**. **Approved For** and a future **Re-evaluate By** are filled in.
Usually an evaluation or an audit came first.

**Steps**

1. Click **Approve**.
2. In the **Sign** dialog, check **You Sign These Values**.
3. Type the **Reason**, for example *Process audit passed*.
4. Type your **Login** and **Password**, and the **Authenticator Code** if it is asked.
5. Click **Sign**.

**Result.** The supplier is **Approved**, **Signature** shows *Signature valid* and the **Signatures** smart button
appears.

### Approve a supplier with conditions

**Purpose.** Approve a supplier that must meet extra conditions, for example 100 % inspection of the first lots.

**Navigation.** `ISO Compliance ▸ Quality ▸ Approved Suppliers ▸` the supplier

**Before you begin.** You need **Auditor**. The supplier is **Being Evaluated**.

**Steps**

1. Type the **Conditions**, for example *Material certificate 3.1 with every lot; first 5 lots inspected 100 %*.
2. Save.
3. Click **Approve with Conditions**.
4. Sign as in *Approve a supplier*.

**Result.** The supplier is **Approved with Conditions**. The conditions are part of the signature and print on the
scorecard. Click **Approve** later to lift them, again with a signature.

### Put a supplier on probation, disqualify or re-evaluate it

**Purpose.** React to poor performance, or start a new evaluation.

**Navigation.** `ISO Compliance ▸ Quality ▸ Approved Suppliers ▸` the supplier

**Before you begin.** You need **Auditor**.

**Steps**

1. Type the **Reason**, for example *Score 45 (grade D): three lots without 3.1 certificates*.
2. Save.
3. Click **Probation**, or **Disqualify**.
4. To evaluate an **Approved** or **Disqualified** supplier again, click **Re-evaluate**.

**Result.** The status changes and the change is in the audit trail. From **On Probation**, **Approve** (signed)
brings the supplier back, and **Disqualify** removes it. **Re-evaluate** puts the supplier back to **Being
Evaluated**.

### Open the approval from the contact

**Purpose.** See or start a supplier's approval from its contact.

**Navigation.** `Contacts ▸` the supplier

**Before you begin.** You need **Reader** to see the status, **Auditor** to create an approval.

**Steps**

1. Click the **ISO Supplier** smart button. It shows the status in the current company.

**Result.** The approval opens. When there is none, a new approval opens with the supplier filled in. The contact
also shows **Complaints** and **Nonconformities** smart buttons when there are any (**User** and above). The **ISO
Supplier** button is hidden on contacts that belong to a company.

![FIG-14-05] caption: The ISO Supplier smart button on a contact | shoot: Screenshot the contact form | nav: Contacts ▸ Nordic Castings AB | capture: The ISO Supplier smart button showing Approved, and the Nonconformities button | data: Demo supplier Nordic Castings AB

## 14.4 Certificates

Open `ISO Compliance ▸ Quality ▸ Certificates`. The list shows all certificates of all suppliers, with
the filters **Expiring** and **Expired**.

| Field | Meaning |
|---|---|
| **Certificate** | The certificate's name, for example *ISO 9001:2015*. Required. |
| **Supplier Approval** | The supplier it belongs to. Required. |
| **Standard** | The standard from the standards library (Chapter 5), if any. |
| **Number** | The certificate number. |
| **Issued By** | The certification body. |
| **Issued On** | The issue date. |
| **Expires On** | The expiry date. Required. |
| **Status** | *Valid*, *Expiring* (expires within 60 days) or *Expired*. Computed from **Expires On**. |
| **Copy** | The scanned certificate. |

The scheduled action **ISO: Supplier Certificate Expiry** runs daily. When a certificate expires in 60, 30 or 7
days, it:

- schedules an **ISO: Supplier Follow-up** activity "*certificate* of *supplier* expires in *n* days" for the
  approval's **Responsible**;
- emails the supplier "Your certificate *certificate* expires on *date*", if the supplier has an email address.

Each notice is sent once. Changing **Expires On** (a renewed certificate) starts the notices again. Certificates of
disqualified suppliers get no notices.

Certificates uploaded by the supplier on the portal count only once the quality team has checked them. Until then,
they get no expiry notices. The approval's **Responsible** gets an activity "Check the certificate *name* uploaded
by *supplier*".

> [!IMPORTANT] The back-end certificate form has no field or button to mark a portal upload as checked. Until that
> is added, an uploaded certificate stays "Being checked" on the portal and gets no expiry notices.

### Record a renewed certificate

**Purpose.** Keep the certificate list current when the supplier sends a renewed certificate.

**Navigation.** `ISO Compliance ▸ Quality ▸ Certificates`

**Before you begin.** You need **User**.

**Steps**

1. Click the **Expiring** filter and open the certificate.
2. Change **Issued On** and **Expires On**, and the **Number** if it changed.
3. Upload the new certificate in **Copy**.
4. Save.

**Result.** **Status** shows *Valid*. The expiry notices start again for the new date. The change is written to the
audit trail.

To add a certificate, click **New**, choose the **Supplier Approval** and fill in the fields above. Or add a line on
the approval's **Certificates** tab.

![FIG-14-06] caption: The certificate list with an expiring certificate | shoot: Screenshot the Certificates list | nav: ISO Compliance ▸ Quality ▸ Certificates | capture: The orange Expiring row and its status badge | data: Demo certificate ISO 9001:2015 of Nordic Castings AB, number Q-88412, expiring in about 25 days

![FIG-14-07] caption: A supplier certificate | shoot: Screenshot the certificate form | nav: ISO Compliance ▸ Quality ▸ Certificates ▸ ISO 9001:2015 | capture: Supplier Approval, Number, Issued By, Issued On, Expires On, Status, Copy | data: Demo certificate Q-88412 of Nordic Castings AB

## 14.5 How a supplier is scored

An evaluation scores three criteria from 0 to 100:

| Criterion | Example of evidence |
|---|---|
| **Quality** | Share of lots accepted. |
| **Delivery** | Share of deliveries on time. |
| **Responsiveness** | Answers to questions, SCARs and changes. |

**Score** = (Quality × Quality weight + Delivery × Delivery weight + Responsiveness × Responsiveness weight) / 100.

| Score | Grade |
|---|---|
| 85 or more | **A** |
| 70 to under 85 | **B** |
| 50 to under 70 | **C** |
| under 50 | **D** |

For example, with the default weights, Nordic Castings AB scores 88, 76 and 80: 0.5 × 88 + 0.3 × 76 + 0.2 × 80 =
82.8, grade **B**.

## 14.6 Evaluations

Open `ISO Compliance ▸ Quality ▸ Evaluations`.

| Field | Meaning |
|---|---|
| **Supplier Approval** | The supplier evaluated. Required. |
| **From** / **To** | The period evaluated. **To** defaults to today. Required. |
| **Evaluated By** | Defaults to you. |
| **Score** / **Grade** | Computed (section 14.5). |
| **Company** | Shown only with several companies. |
| **Quality**, **Delivery**, **Responsiveness** | The scores, 0 to 100, in the column **Score (0–100)**. |
| **Quality Weight (%)**, **Delivery Weight (%)**, **Responsiveness Weight (%)** | The weights, in the column **Weight (%)**. Copied from Settings, and editable on this evaluation. |
| **Comments** | What the scores are based on. |

All fields are read-only once the evaluation is **Done**.

| Status | Button | Checks | What it does |
|---|---|---|---|
| **Draft** | **Done** | Each score from 0 to 100. Weights add up to 100. | Moves to **Done** and locks the evaluation. **Last Score** and **Last Grade** on the approval update. If **Score** is below **Minimum Supplier Score** and the supplier is **Approved** or **Approved with Conditions**, the **Responsible** gets an activity "Score *score* is below *minimum*: consider probation for *supplier*". |

There is no **Reopen** button on an evaluation. A finished evaluation is final. Record a new one instead.

The **Quality** connection adds **Use the Quality Rate**, and the **Purchase** connection adds **Use the On-Time
Rate**. They fill in the scores from your inspections and receipts (Chapters 23 and 24).

### Evaluate a supplier

**Purpose.** Record the periodic evaluation of a supplier (ISO 9001 clause 8.4.1).

**Navigation.** `ISO Compliance ▸ Quality ▸ Approved Suppliers ▸` the supplier

**Before you begin.** You need **Auditor**. Have the evidence for the period ready: lots accepted, deliveries on
time, answers received.

**Steps**

1. Click **Evaluate**.
2. Set the period in **From** and **To**.
3. Type the **Quality**, **Delivery** and **Responsiveness** scores.
4. Leave the weights from Settings, or change them for this evaluation so they still add up to 100.
5. Type what the scores are based on under **Comments**.
6. Save.
7. Click **Done**.

**Result.** The evaluation is **Done** and appears on the approval's **Evaluations** tab. **Last Score** and **Last
Grade** show the new values. A score below the minimum gives the **Responsible** a probation activity. Decide on it
with **Probation** (section 14.3).

You can also start from `ISO Compliance ▸ Quality ▸ Evaluations` with **New**, and choose the
**Supplier Approval**.

![FIG-14-08] caption: A supplier evaluation with weighted scores | shoot: Screenshot the evaluation form | nav: ISO Compliance ▸ Quality ▸ Evaluations ▸ Nordic Castings AB | capture: The score table with the weights, Score 82.8 and Grade B, the Done status | data: Demo evaluation of Nordic Castings AB (88, 76, 80)

## 14.7 Corrective action requests (SCAR)

A SCAR asks a supplier to correct a problem it caused. It carries the supplier's containment, root cause and
corrective actions, your review, and the check that the actions worked (ISO 9001 clauses 8.4.3 and 10.2). The
reference comes from the sequence `SCAR/<year>/<number>`.

Open `ISO Compliance ▸ Quality ▸ Corrective Action Requests`. The list opens with the **Open** filter.
Overdue requests are red and closed or cancelled ones grey. Filters: **Open** and **Overdue**. You can group by
**Supplier** and **Status**.

### The form

| Field | Meaning |
|---|---|
| **Reference** | Given when you save. |
| **Supplier** | Required. Read-only once sent. |
| **Contact** | Who receives the request. When empty, the supplier itself. Editable in **Draft** and **Answered**. |
| **Nonconformity** | The nonconformity behind the request. |
| **Responsible** | Who follows the request. Defaults to you. |
| **Answer Requested By** | The date the supplier must answer by. Defaults to today plus **Supplier Answer Time (Days)**. |
| **Sent On** | When the request was last sent. Shown once set. |
| **Answered On** | When the answer was recorded. Shown once set. |
| **Signature** | Shown once signed. |
| **Company** | Shown only with several companies. |
| **Problem** | What went wrong. Required. Read-only once sent. |

The tabs:

| Tab | Field | Meaning |
|---|---|---|
| **Supplier's Answer** | **Supplier Containment** | What the supplier did with the stock at its site, in transit and at yours. Editable in **Sent** and **Answered**. |
| | **Supplier Root Cause** | The supplier's verified root cause. Required for **Answer Received**. |
| | **Supplier Corrective Actions** | The supplier's actions, with dates. Required for **Answer Received**. |
| | **Root Cause Analysis** | Your own root cause analysis, if any (Chapter 12). |
| **Our Review** | **Our Review** | Why the answer is accepted, or what is missing. Required for **Send Back**. The supplier reads it in the next request email. |
| | **Effectiveness Verified** | How you checked that the actions worked, for example *next 10 lots inspected: no defect*. Editable only in **Accepted**. Required to close. |
| | **Our Actions** | Your own corrective actions linked to the request (Chapter 12). |

The smart buttons are **Cost** (**Top Management** and **Manager**) and **Signatures**. When the answer is late, a red
banner shows:

> The supplier's answer is overdue.

![FIG-14-09] caption: The corrective action requests, with an overdue one | shoot: Screenshot the Corrective Action Requests list | nav: ISO Compliance ▸ Quality ▸ Corrective Action Requests | capture: The red overdue row, Sent On, Answer Requested By, the status badge | data: Demo SCAR to Nordic Castings AB for "Porous castings at machining"

![FIG-14-10] caption: An overdue corrective action request | shoot: Screenshot the SCAR form | nav: ISO Compliance ▸ Quality ▸ Corrective Action Requests ▸ the Nordic Castings AB request | capture: The red overdue banner, the header buttons Answer Received and Cancel, the Problem and the Supplier's Answer tab | data: Demo SCAR to Nordic Castings AB, sent, answer date two days ago

### Life cycle

```
Draft ──Send to Supplier──▶ Sent ──Answer Received (or the supplier answers on the portal)──▶ Answered
Answered ──Accept Answer (signed)──▶ Accepted ──Close (signed)──▶ Closed
Answered ──Send Back──▶ Sent
Draft, Sent ──Cancel──▶ Cancelled
Closed ──Reopen (signed)──▶ Accepted
```

| From | Button | To | Checks | What it does |
|---|---|---|---|---|
| **Draft** | **Send to Supplier** | **Sent** | The contact (or the supplier) has an email address. **Answer Requested By** is today or later. | Emails "Corrective action request *reference* from *company*" with the problem, the date and what to answer. Sets **Sent On**. |
| **Sent** | **Answer Received** | **Answered** | **Supplier Root Cause** and **Supplier Corrective Actions** filled in. | Sets **Answered On**. Marks the chase activity done. |
| **Answered** | **Accept Answer** | **Accepted** | | Asks for a signature with the meaning *Approved*. |
| **Answered** | **Send Back** | **Sent** | **Our Review** filled in. Same checks as **Send to Supplier**. | Emails the request again, with "What was missing in your last answer" and your review. |
| **Accepted** | **Close** | **Closed** | **Effectiveness Verified** filled in. | Asks for a signature with the meaning *Verified*. Locks the request. |
| **Draft**, **Sent** | **Cancel** | **Cancelled** | | Locks the request. |
| **Closed** | **Reopen** | **Accepted** | You are in **Who May Reopen**. | Asks for a signature with the meaning *Reopened*. |

The scheduled action **ISO: Supplier Answers Overdue** runs daily. When a request is **Sent** and **Answer Requested
By** is past, it schedules an **ISO: Supplier Answer** activity "*supplier* has not answered *reference*" for the
**Responsible**. This happens once per sending.

### Send a corrective action request

**Purpose.** Ask a supplier to correct a problem it caused.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` the nonconformity, or `ISO Compliance ▸ Quality ▸
Corrective Action Requests`

**Before you begin.** You need **User**. The supplier, or the contact you send to, has an email address.

**Steps**

1. On a nonconformity with the source *Supplier* and a partner, click **Request Supplier Action**. Otherwise, click
   **New** in the request list and choose the **Supplier**, the **Nonconformity** and type the **Problem**.
2. Choose the **Contact** if the request goes to a person.
3. Check **Answer Requested By**.
4. Save.
5. Click **Send to Supplier**.

**Result.** The request is **Sent**. The email appears in the chatter and **Sent On** shows today. A request made
from a nonconformity has the nonconformity's title, description and item as the **Problem**.

### Record the supplier's answer

**Purpose.** Record an answer the supplier sent by email or letter.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Action Requests ▸` the request

**Before you begin.** You need **User**. The request is **Sent**.

**Steps**

1. Open the **Supplier's Answer** tab.
2. Type the **Supplier Containment**, **Supplier Root Cause** and **Supplier Corrective Actions**.
3. Save.
4. Click **Answer Received**.

**Result.** The request is **Answered** and **Answered On** shows today. Suppliers with a portal account can answer
themselves. The request then moves to **Answered** without this procedure (section 14.8).

### Review the answer: accept or send back

**Purpose.** Decide whether the supplier's answer is good enough.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Action Requests ▸` the request

**Before you begin.** You need **User**. The request is **Answered**.

**Steps**

1. Open the **Our Review** tab and type **Our Review**.
2. Save.
3. To accept, click **Accept Answer**, type the **Reason**, your **Login** and **Password** (and the
   **Authenticator Code** if asked), and click **Sign**.
4. To refuse, check **Answer Requested By** is today or later, and click **Send Back**.

**Result.** If you accepted, the request is **Accepted** and signed. If you sent it back, the request is **Sent**
again, and the supplier receives a new email with your review.

### Verify effectiveness and close

**Purpose.** Close the request once the supplier's actions are proven to work.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Action Requests ▸` the request

**Before you begin.** You need **User**. The request is **Accepted**. Wait for evidence, for example the next lots.

**Steps**

1. Open the **Our Review** tab and type how you checked in **Effectiveness Verified**.
2. Save.
3. Click **Close**.
4. Sign with **Reason**, **Login**, **Password** (and **Authenticator Code** if asked), and click **Sign**.

**Result.** The request is **Closed**, signed and locked. To record what the problem cost, a **Manager** clicks the
**Cost** smart button (as for complaints, Chapter 13).

### Cancel or reopen a request

**Purpose.** Withdraw a request sent by mistake, or correct a closed one.

**Navigation.** `ISO Compliance ▸ Quality ▸ Corrective Action Requests ▸` the request

**Before you begin.** To cancel, you need **User** and the request is **Draft** or **Sent**. To reopen, you must be
in **Who May Reopen** and the request is **Closed**.

**Steps**

1. Click **Cancel**, or click **Reopen** and sign.

**Result.** **Cancel** locks the request as **Cancelled**. A cancelled request cannot be reopened. **Reopen** brings a
closed request back to **Accepted**.

> [!WARNING] Accepting, closing and reopening are signed events in the audit trail. Changing the problem, the
> supplier's answer or **Effectiveness Verified** after signing breaks the signature (Chapter 22).

## 14.8 The supplier portal

Suppliers with a portal account see, on their portal (Chapter 21):

- **Corrective Action Requests**: their requests, except drafts and cancelled ones. While a request is **Sent**,
  they type the containment, root cause and corrective actions, attach files and submit. The request moves to
  **Answered** and the chatter says "Answer submitted on the portal."
- **Certificates**: their certificates. They can upload a new certificate with its name, expiry date and file.
- **Evaluations**: their finished evaluations.

Every page shows the supplier's company card with its approval status and last score, a menu with the number of
requests, certificates, evaluations and complaints, and the owner of the approval as their contact. A request page says
how many days are left to answer, or how many days late the answer is.

## 14.9 Supplier Scorecards

`ISO Compliance ▸ Reporting ▸ Supplier Scorecards` shows the finished evaluations only. It opens as a pivot table:
suppliers in rows, quarters (of **To**) in columns, and the average **Score** in the cells. The graph view draws one
line per supplier over the quarters. Use the list view to see the single evaluations. You need **User** or **Top
Management**.

To print one supplier's scorecard, open the supplier in **Approved Suppliers** and click **Scorecard**, or use
**Print ▸ Supplier Scorecard**. The PDF, named *Scorecard - supplier*, holds:

- the last score and grade, the number of finished evaluations, valid certificates out of all, nonconformities and SCARs;
- the status (and *critical supplier*), **Re-evaluate By**, responsible, last evaluated, **Approved For**, **Conditions**
  and **Reason**;
- **Latest scores**: quality, delivery and responsiveness with score, weight and points, the total with its grade, and
  the comments of the last evaluation;
- **Evaluation history**, **Certificates**, the supplier's **Nonconformities** and **Corrective action requests** (a
  section with nothing to list is left out, title included);
- the sign-off block with the signatures.

The evidence pack uses the same report (Chapter 21).

![FIG-14-11] caption: Supplier Scorecards by quarter | shoot: Screenshot the Supplier Scorecards pivot | nav: ISO Compliance ▸ Reporting ▸ Supplier Scorecards | capture: Suppliers in rows, quarters in columns, the average score | data: Demo evaluations of Nordic Castings AB and Baltic Steel Trading

![FIG-14-12] caption: The printed supplier scorecard | shoot: Screenshot the first page of the Scorecard PDF | nav: ISO Compliance ▸ Quality ▸ Approved Suppliers ▸ Nordic Castings AB ▸ Scorecard | capture: The status table, evaluations, certificates, SCARs and the signature block | data: Demo supplier Nordic Castings AB

## 14.10 Rules and messages

| Message | Cause |
|---|---|
| "A supplier has one approval per company." | A second active approval for the same supplier in the same company. |
| "Say what the supplier is approved for." | **Approve** or **Approve with Conditions** with an empty **Approved For**. |
| "Set the date by which the supplier is evaluated again." | Approving with **Re-evaluate By** empty, today or past. |
| "List the conditions of the approval." | **Approve with Conditions** with empty **Conditions**. |
| "Give the reason." | **Probation** or **Disqualify** with an empty **Reason**. |
| "A certificate cannot expire before it was issued." | **Expires On** before **Issued On**. |
| "The evaluation period ends before it starts." | **To** before **From**. |
| "Scores go from 0 to 100." | **Done** with a score below 0 or above 100. |
| "The weights must add up to 100 %." | **Done** with weights that do not add up to 100. |
| "*contact* has no email address." | **Send to Supplier** or **Send Back** when the contact (or supplier) has no email. |
| "Set the date by which the supplier must answer." | **Send to Supplier** or **Send Back** with **Answer Requested By** empty or past. |
| "Say what is missing in the answer before sending it back." | **Send Back** with an empty **Our Review**. |
| "Record the supplier's root cause and corrective actions." | **Answer Received** (or a portal answer) without root cause or actions. |
| "Record how the effectiveness of the supplier's actions was verified." | **Close** with empty **Effectiveness Verified**. |
| "Set the supplier on *nonconformity* first." | **Request Supplier Action** on a nonconformity without a partner. |
| "*record* is locked. Reopen it to change: *fields*" | An edit of a finished evaluation, or a closed or cancelled request. |
| "You are not allowed to reopen records." | **Reopen** by a user outside **Who May Reopen**. |

{{PART|VI|Environment, Health and Safety|Compliance obligations, emergency preparedness, environmental aspects, hazards and incidents.}}

# 15 Compliance obligations and emergency preparedness

The **Safety and Environment** menu appears only when **Environmental Management (ISO 14001)** or **Occupational Health and Safety
(ISO 45001)** is switched on in Settings (Chapter 4). The four menus in this chapter, **Compliance Obligations**,
**Compliance Evaluations**, **Emergency Plans** and **Drills and Real Events**, show when either of the two is on. They
serve both standards at once, so an integrated management system keeps one legal register and one set of emergency
plans.

This chapter covers:

- the register of legal and other requirements (ISO 14001 and ISO 45001 clause 6.1.3; ISO 9001 clause 8.2.2 for customer requirements);
- the evaluation of compliance on a cycle (ISO 14001 and ISO 45001 clause 9.1.2);
- emergency preparedness and response: plans, drills and real events (ISO 14001 and ISO 45001 clause 8.2).

## 15.1 Who may do what

| Task | ISO role needed |
|---|---|
| Read obligations, evaluations, plans and drills | **Reader** and every role above it, **Top Management** included |
| Create and edit obligations; put them in force, retire them | **Process Owner**, **Manager**, **Administrator** |
| Create, edit and close compliance evaluations | **User** and above (**Process Owner**, **Document Controller**, **Auditor**, **Manager**, **Administrator**) |
| Create and edit emergency plans; approve and retire them | **Process Owner**, **Manager**, **Administrator** |
| Record, close and cancel drills and real events | **User** and above |
| Delete a record (only while it is still in its first status) | **Manager**, **Administrator** |
| Reopen a retired obligation, revise an approved plan | The group set in **Who May Reopen** in Settings, by default **Administrator** (Chapter 22) |

Signed steps ask for your login and password. Which steps need a signature is set in **Signature Required For** in
Settings; by default every meaning is in the list (Chapter 22). Every status change, signature and audited field change is
written to the audit trail.

In a multi-company database you see only the records of the companies you work in. Obligations, evaluations, plans and drills are offered as models for KPIs (Chapter 19).

## 15.2 Compliance obligations

A compliance obligation is a requirement the organisation must meet or has chosen to meet: a law, a permit, a customer
requirement, an industry code or a voluntary commitment. Each obligation has an owner who evaluates compliance with it on a
cycle. A permit or licence with an expiry date is chased before it expires.

Open `ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations`. The list opens with the **In Force** filter on.

| Column | Meaning |
|---|---|
| **Reference No.** | The obligation's number, for example *OBL/0001* |
| **Obligation** | Its title |
| **Source** | Where it comes from |
| **Area**, **Legal Reference** | Shown by default; can be hidden |
| **Owner** | Who evaluates compliance |
| **Valid Until** | Hidden by default |
| **Last Evaluated** | Date of the last closed evaluation |
| **Next Evaluation** | When the next evaluation is due |
| **Compliance** | Result of the last closed evaluation, as a coloured badge |
| **Status** | Hidden by default |

Row colours: red when the last result is **Not compliant**; orange when an evaluation is due or the permit expires within
60 days; grey when the obligation is retired.

Search filters: **In Force**, **Evaluation Due**, **Not Compliant** (partly or not compliant), **My Obligations**,
**Environment** (area Environment or Several areas), **Health and Safety** (area Health and safety or Several areas). Group
by **Source**, **Area** or **Compliance**.

![FIG-15-01] caption: The register of compliance obligations | shoot: Screenshot the Compliance Obligations list | nav: ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations | capture: The four demo obligations with the Compliance badges, the orange rows and the In Force filter | data: Demo obligations "Air emission permit, paint line", "Hazardous waste: storage, labelling and transport", "Machinery: guards and interlocks on the press brakes", "Customer: conflict-minerals declaration"

### The obligation form

| Field | Meaning |
|---|---|
| **Evaluations** (smart button) | The number of evaluations; opens them |
| Expiry banner | "Expires on *date*: start the renewal." Shown when **Valid Until** is within 60 days or already past |
| **Reference No.** | Given on save from the sequence *OBL/0001*. Read-only |
| **Obligation** | The title, for example *Air emission permit, paint line*. Required |
| **Source** | *Law or regulation*, *Permit or licence*, *Customer requirement*, *Industry code or standard*, *Voluntary commitment* or *Other*. Required. A law or permit makes the nonconformity raised from a failed evaluation *Major* |
| **Area** | *Environment*, *Health and safety*, *Quality* or *Several areas*. Required |
| **Issued By** | The authority, regulator, customer or body that sets the requirement |
| **Legal Reference** | Act and article, permit number, contract clause |
| **Processes** | The processes it applies to. The first one is copied to a nonconformity raised from an evaluation |
| **Owner** | The user who evaluates compliance and gets the reminders. Defaults to you. Needed before **In Force** |
| **Compliance** | *Compliant*, *Partly compliant*, *Not compliant* or *Not evaluated yet*: the result of the last evaluation in **Done**. Read-only |
| **Last Evaluated** | Date of that evaluation. Read-only |
| **Evaluate Every (Months)** | The evaluation cycle, 1 to 60. Default 12 |
| **Next Evaluation** | Read-only. Last evaluation date plus the cycle; for an obligation never evaluated, the later of **Valid From** and the day it came into force. Empty unless the obligation is in force |
| **Valid From**, **Valid Until** | The validity of a permit or licence. **Valid Until** drives the expiry banner and the renewal reminder |
| **Company** | Shown only with several companies |
| **Requirement** tab | **What Is Required** (required: limits, reports, inspections, deadlines) and **Applies To** (activities, sites, products or people concerned) |
| **Evaluations** tab | The evaluations of this obligation: reference, date, evaluator, result, nonconformity, status. Read-only |
| **Clauses** tab | The clauses this record is evidence for (Chapter 21) |

![FIG-15-02] caption: An obligation in force with its expiry banner | shoot: Screenshot the obligation form | nav: ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations ▸ Air emission permit, paint line | capture: The header buttons, the expiry banner, the Requirement and Compliance groups and the Requirement tab | data: Demo obligation "Air emission permit, paint line" (Valid Until 45 days ahead)

### Life cycle of an obligation

```
Draft ──In Force──▶ In Force ──Retire──▶ Retired (locked)
  └──────────Retire─────────────────────▶ Retired
Retired ──Reopen (signature "Reopened")──▶ In Force
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Draft** | On creation | — | Can be edited and deleted (Manager). No evaluation is possible |
| **In Force** | **In Force** button | **What Is Required** is filled in; an **Owner** is set | **Next Evaluation** is set; **Evaluate Compliance** appears; daily reminders start |
| **Retired** | **Retire** button, from Draft or In Force | No evaluation of the obligation is still in **Draft** | The record locks. It drops out of the default list (filter **In Force**) |
| **In Force** again | **Reopen** on a retired obligation | You belong to **Who May Reopen**; the In Force checks pass | Asks for a signature with the meaning *Reopened* and a reason |

### Procedure: register an obligation

**Purpose.** Add a law, permit, customer or voluntary requirement to the register.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations`

**Before you begin.** You need **Process Owner** or higher. The processes it applies to exist (Chapter 6).

**Steps**

1. Click **New**.
2. Type the **Obligation**, for example *Air emission permit, paint line*.
3. Choose the **Source** and the **Area**.
4. Type **Issued By** and **Legal Reference**.
5. Pick the **Processes** it applies to.
6. Choose the **Owner**.
7. Set **Evaluate Every (Months)**.
8. For a permit or licence, set **Valid From** and **Valid Until**.
9. On the **Requirement** tab, type **What Is Required** and **Applies To**.
10. On the **Clauses** tab, link the clauses it serves, for example ISO 14001 6.1.3 and 9.1.2.
11. Save.

**Result.** The obligation is saved in **Draft** with its number, for example *OBL/0005*. It is not yet evaluated or
reminded.

> [!NOTE] Needs that you adopt on an interested party (**We Adopt It**, Chapter 6) are not copied here automatically. Register each one as an obligation.

### Procedure: put an obligation in force

**Purpose.** Start the evaluation cycle of an obligation.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations ▸` the obligation

**Before you begin.** You need **Process Owner** or higher. The obligation is in **Draft**, with **What Is Required** and an
**Owner**.

**Steps**

1. Click **In Force**.

**Result.** The status is **In Force**. **Next Evaluation** is set; for an obligation never evaluated it is today, or
**Valid From** if that is later. So a new obligation is usually due for its first evaluation at once and shows orange in the
list.

### Procedure: evaluate compliance from the obligation

**Purpose.** Start an evaluation of an obligation in force.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations ▸` the obligation

**Before you begin.** You need **User** or higher. The obligation is **In Force**.

**Steps**

1. Click **Evaluate Compliance**.

**Result.** A new evaluation is created at once in **Draft**, for example *CEV/2026/0004*, linked to the obligation, dated
today, with you as evaluator. Its form opens. Continue with section 15.3.

> [!IMPORTANT] The evaluation is saved as soon as you click. If you do not need it, **Cancel** it; while it stays in **Draft** the obligation cannot be retired.

### Procedure: retire an obligation

**Purpose.** Take an obligation out of the register when it no longer applies: a repealed law, a permit given up, a
customer lost.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations ▸` the obligation

**Before you begin.** You need **Process Owner** or higher. No evaluation of the obligation is in **Draft**.

**Steps**

1. Click **Retire**.

**Result.** The status is **Retired** and the record is locked. **Next Evaluation** is cleared and the reminders stop. Its
evaluations stay. Remove the **In Force** filter to see it in the list.

### Procedure: reopen a retired obligation

**Purpose.** Bring a retired obligation back into force, for example a permit renewed after all.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations ▸` the obligation (remove the **In Force** filter)

**Before you begin.** You belong to the **Who May Reopen** group (by default **Administrator**).

**Steps**

1. Click **Reopen**.
2. In the **Sign** dialog, type the **Reason**.
3. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
4. Click **Sign**.

**Result.** A signature with the meaning *Reopened* is recorded and the obligation is back **In Force**. If **What Is
Required** or **Owner** is empty, the move is refused and nothing is signed.

## 15.3 Compliance evaluations

An evaluation records one check of compliance with an obligation (ISO 14001 and ISO 45001 clause 9.1.2): the date, the
result, the evidence seen and, when the result is not compliant, the nonconformity that deals with it. It is signed
*Verified* when it closes and then locked.

Open `ISO Compliance ▸ Safety and Environment ▸ Compliance Evaluations`. The list shows **Reference**, **Obligation**, **Evaluated On**,
**Evaluated By**, **Result**, **Nonconformity** and **Status**; cancelled evaluations are grey. Search filters: **Open**
(Draft) and **Not Compliant** (partly or not compliant). Group by **Result** or **Date** (year).

![FIG-15-03] caption: Compliance evaluations with their results | shoot: Screenshot the Compliance Evaluations list | nav: ISO Compliance ▸ Safety and Environment ▸ Compliance Evaluations | capture: The three demo evaluations, the Result badges and the linked nonconformity | data: Demo evaluations of the air permit, the press brake guards and the hazardous waste

### The evaluation form

| Field | Meaning |
|---|---|
| **Signatures** (smart button) | Shown once the evaluation is signed; opens the signatures |
| **Reference** | Given on save from the sequence *CEV/2026/0001*. Read-only |
| **Obligation** | The obligation evaluated. Required. Only obligations **In Force** can be evaluated |
| **Evaluated On** | Defaults to today. Cannot be in the future when you close |
| **Evaluated By** | Defaults to you |
| **Result** | *Compliant*, *Partly compliant* or *Not compliant*. Needed to close |
| **Nonconformity** | The nonconformity that deals with a result that is not compliant. Needed to close such a result |
| **Signature** | *Not signed*, *Signature valid* or *Signature broken*. Shown in **Done** |
| **Company** | Shown only with several companies |
| Evidence (no label) | The records, measurements, inspections or reports the result is based on. Needed to close |
| Evidence files (no label) | Upload reports and photos. Stays editable after the evaluation is locked |

![FIG-15-04] caption: A partly compliant evaluation with its nonconformity, signed and closed | shoot: Screenshot the evaluation form | nav: ISO Compliance ▸ Safety and Environment ▸ Compliance Evaluations ▸ the evaluation of "Hazardous waste: storage, labelling and transport" | capture: The status bar in Done, the Signatures button, Result, Nonconformity, Signature and the evidence | data: Demo evaluation of the hazardous waste obligation (Partly compliant, nonconformity raised)

### Life cycle of an evaluation

```
Draft ──Sign and Close (signature "Verified")──▶ Done (locked)
Draft ──Cancel──▶ Cancelled (locked)
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Draft** | **Evaluate Compliance** on the obligation, or **New** here | The obligation is **In Force** | Editable |
| **Done** | **Sign and Close** | A **Result**; evidence; **Evaluated On** not in the future; a **Nonconformity** when the result is not *Compliant* | Asks for a signature with the meaning *Verified*, binding obligation, date, result, evidence and nonconformity. The evaluation locks; only the evidence files can still be added. The obligation's **Compliance**, **Last Evaluated** and **Next Evaluation** are updated |
| **Cancelled** | **Cancel** | — | Locks. It is ignored for the compliance status |

An evaluation in **Done** or **Cancelled** cannot be reopened.

> [!WARNING] A closed evaluation is signed and locked for good: there is no Reopen. Check the result, the date and the evidence before you sign. If you made a mistake, record a new evaluation; the newest closed one sets the compliance status.

When the meaning *Verified* is not in **Signature Required For** (Settings), **Sign and Close** closes the evaluation
without the signature dialog.

### Procedure: record an evaluation and sign it

**Purpose.** Record the result of a compliance check and close it with your signature.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Compliance Obligations ▸` the obligation ▸ **Evaluate Compliance**, or
`ISO Compliance ▸ Safety and Environment ▸ Compliance Evaluations ▸ New`

**Before you begin.** You need **User** or higher. The obligation is **In Force**.

**Steps**

1. If you started from **New**, choose the **Obligation**.
2. Check **Evaluated On** and **Evaluated By**.
3. Choose the **Result**.
4. Type the evidence seen, for example *Stack measurement report LAB-2026-311: 31 mg/Nm³ (limit 50).*
5. Upload the reports under the evidence.
6. If the result is *Partly compliant* or *Not compliant*, raise the nonconformity first (next procedure).
7. Click **Sign and Close**.
8. In the **Sign** dialog, check **You Sign These Values**.
9. Type the **Reason**, for example *Evaluated on site*.
10. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
11. Click **Sign**.

**Result.** The evaluation is **Done**, signed *Verified* and locked. On the obligation, **Compliance** shows the result,
**Last Evaluated** the date, and **Next Evaluation** moves on by the cycle.

### Procedure: raise a nonconformity for a result that is not compliant

**Purpose.** Open the nonconformity that deals with a partly or not compliant result (ISO 14001 and ISO 45001 clause 10.2).

**Navigation.** The evaluation in **Draft**

**Before you begin.** You need **User** or higher. The **Result** is *Partly compliant* or *Not compliant* and no
**Nonconformity** is linked.

**Steps**

1. Click **Raise Nonconformity**.

**Result.** A nonconformity is created and opens, with:

| Field on the nonconformity | Value |
|---|---|
| Title | "Not compliant: *obligation*" |
| **Source** | *Compliance evaluation* |
| **Severity** | *Major* when the obligation's source is a law or a permit; *Minor* otherwise |
| **Type** | *Management system* |
| Description | What the obligation requires, followed by the evidence |
| **Responsible** | The obligation's owner |
| **Process** | The obligation's first process |
| Clauses | The obligation's clauses |
| **Related Document** | The obligation |

The evaluation's **Nonconformity** is filled in. Go back to the evaluation (breadcrumb) and close it. You can also pick an
existing nonconformity in **Nonconformity** instead. Handling the nonconformity is described in Chapter 11.

### Procedure: cancel an evaluation

**Purpose.** Drop an evaluation started by mistake.

**Navigation.** The evaluation in **Draft**

**Before you begin.** You need **User** or higher.

**Steps**

1. Click **Cancel**.

**Result.** The evaluation is **Cancelled**, grey in the list and locked. It does not count for the compliance status, and
the obligation can be retired again.

## 15.4 Reminders for obligations

The scheduled action **ISO: Compliance Obligation Reminders** runs every day (Chapter 28). For each obligation **In Force**
with an **Owner** it schedules a To-Do activity for the owner when:

| Situation | Activity summary | Deadline |
|---|---|---|
| **Next Evaluation** falls within 14 days, or is past | "Evaluate compliance with *obligation* by *date*" | **Next Evaluation** (today when already past) |
| Otherwise, **Valid Until** falls within 60 days, or is past | "*obligation* expires on *date*: renew it" | **Valid Until** (today when already past) |

An obligation that already has an open To-Do activity gets no new one.

> [!IMPORTANT] Mark the To-Do done once you have evaluated or renewed. While any To-Do activity is open on the obligation, including one you added yourself, the daily job adds no new reminder.

## 15.5 Emergency plans

An emergency plan says how the organisation prepares for and responds to one emergency (ISO 14001 and ISO 45001 clause
8.2): the scenario, its possible consequences, the response step by step and the resources. The plan is approved with a
signature and tested by drills on a cycle. A revision goes through the same approval.

Open `ISO Compliance ▸ Safety and Environment ▸ Emergency Plans`. The list opens with the **Current** filter (not retired) and shows
**Reference**, **Emergency**, **Area**, **Site or Area**, **Responsible**, **Last Drill**, **Next Drill** and **Status**
(green when approved, orange under revision). The **Drill Due** filter shows plans whose next drill date is today or past.
Group by **Area** or **Status**.

![FIG-15-05] caption: The emergency plans with their drill dates | shoot: Screenshot the Emergency Plans list | nav: ISO Compliance ▸ Safety and Environment ▸ Emergency Plans | capture: The three demo plans, Last Drill, Next Drill and the Status badges | data: Demo plans "Fire in the paint store", "Hydraulic oil spill at the press brakes", "Gas leak at the welding station"

### The emergency plan form

| Field | Meaning |
|---|---|
| **Drills** (smart button) | The number of drills and real events; opens them |
| **Signatures** (smart button) | Shown once the plan has a signature |
| **Reference** | Given on save from the sequence *EMP/001*. Read-only |
| **Emergency** | The title, for example *Fire in the paint store*. Required |
| **Area** | *Environment*, *Health and safety*, *Quality* or *Several areas*. Default *Several areas* |
| **Site or Area** | Where it can happen |
| **Process** | The process concerned; copied to the actions created from drills |
| **Responsible** | Who owns the plan and gets the drill reminders. Needed to approve |
| **Drill Every (Months)** | The test cycle, 1 to 36. Default 12 |
| **Last Drill** | Date of the latest drill in **Done**. Read-only |
| **Next Drill** | Read-only. Last drill plus the cycle; for a plan never tested, the date it was approved plus the cycle. Empty in **Draft** and **Retired** |
| **Signature** | *Not signed*, *Signature valid* or *Signature broken*. Shown when **Approved** or **Retired** |
| **Company** | Shown only with several companies |
| **Scenario** tab | **Scenario** (required: what could happen, where, what sets it off) and **Possible Consequences** (to people, the environment and the site) |
| **Response** tab | **Response**, formatted text: alarm, evacuation, containment, who calls whom. Needed to approve |
| **Resources** tab | **Resources**: extinguishers, spill kits, first-aid kit, emergency contacts, assembly point |
| **Drills** tab | The drills and real events: reference, date, kind, result, status. Read-only |
| **Clauses** tab | The clauses this plan is evidence for |

![FIG-15-06] caption: An approved emergency plan with its response | shoot: Screenshot the emergency plan form | nav: ISO Compliance ▸ Safety and Environment ▸ Emergency Plans ▸ Fire in the paint store | capture: Plan a Drill, Revise and Retire buttons, the status bar, Drills and Signatures buttons, the drill dates and the Response tab | data: Demo plan "Fire in the paint store" (Approved, one full drill)

### Life cycle of an emergency plan

```
Draft ──Approve (signature "Approved")──▶ Approved (locked)
Approved ──Revise (signature "Reopened")──▶ Under Revision ──Approve (signature "Approved")──▶ Approved
Draft / Under Revision / Approved ──Retire──▶ Retired (locked)
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Draft** | On creation | — | Editable; deletable by a Manager |
| **Approved** | **Approve**, from Draft or Under Revision | **Response** is filled in; a **Responsible** is set | Signature *Approved*, bound to emergency, scenario, consequences, response, resources and responsible. The plan locks. **Next Drill** is set; **Plan a Drill** appears; reminders start |
| **Under Revision** | **Revise** on an approved plan | You belong to **Who May Reopen** | Signature *Reopened* with your reason. The plan is editable again; drills keep their dates and reminders continue |
| **Retired** | **Retire** | — | Locks. **Next Drill** is cleared and reminders stop |

> [!IMPORTANT] An approved plan is locked. To change a phone number or an assembly point, someone in **Who May Reopen** (by default an **Administrator**) must click **Revise**, and the plan needs a new **Approve** signature afterwards.

### Procedure: write an emergency plan

**Purpose.** Prepare the response to one emergency scenario.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Emergency Plans`

**Before you begin.** You need **Process Owner** or higher.

**Steps**

1. Click **New**.
2. Type the **Emergency**, for example *Hydraulic oil spill at the press brakes*.
3. Choose the **Area**, type the **Site or Area** and pick the **Process**.
4. Choose the **Responsible**.
5. Set **Drill Every (Months)**.
6. On the **Scenario** tab, type the **Scenario** and the **Possible Consequences**.
7. On the **Response** tab, write the response step by step.
8. On the **Resources** tab, list the equipment and contacts.
9. On the **Clauses** tab, link ISO 14001 8.2 and/or ISO 45001 8.2.
10. Save.

**Result.** The plan is saved in **Draft**, for example *EMP/004*.

### Procedure: approve an emergency plan

**Purpose.** Approve the plan so that it is in use and can be tested.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Emergency Plans ▸` the plan

**Before you begin.** You need **Process Owner** or higher. The plan is in **Draft** or **Under Revision**, with a
**Response** and a **Responsible**.

**Steps**

1. Click **Approve**.
2. In the **Sign** dialog, check **You Sign These Values**.
3. Type the **Reason**, for example *Plan reviewed with the safety committee*.
4. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
5. Click **Sign**.

**Result.** The plan is **Approved**, signed and locked. **Next Drill** shows when the first drill is due.

To test the check, open the demo plan *Gas leak at the welding station*, which has no response, and click **Approve**.

### Procedure: revise an approved plan

**Purpose.** Change an approved plan, for example after a drill showed a gap.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Emergency Plans ▸` the plan

**Before you begin.** You belong to **Who May Reopen** (by default **Administrator**). The plan is **Approved**.

**Steps**

1. Click **Revise**.
2. In the **Sign** dialog, type the **Reason**, for example *Spill kit check added after drill*.
3. Type your **Login** and **Password**, and click **Sign**.
4. Edit the plan.
5. Click **Approve** and sign again (procedure above).

**Result.** The plan goes **Under Revision**, then back to **Approved** with a new signature. The audit trail keeps both
signatures and every change between them.

### Procedure: retire an emergency plan

**Purpose.** Withdraw a plan whose scenario no longer exists, for example a store that was closed.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Emergency Plans ▸` the plan

**Before you begin.** You need **Process Owner** or higher.

**Steps**

1. Click **Retire**.

**Result.** The plan is **Retired**, locked and grey in the list; remove the **Current** filter to see it. Drill reminders
stop. There is no button to bring a retired plan back; write a new plan instead.

## 15.6 Drills and real events

A drill tests an emergency plan: a tabletop exercise, a partial drill or a full drill. A real emergency is recorded the
same way. Each record says how the response worked and what was learned. A response that did not fully work needs its
lessons and an action to improve the plan before it is closed.

Open `ISO Compliance ▸ Safety and Environment ▸ Drills and Real Events`. The list shows **Reference**, **Emergency Plan**, **Date**, **Kind**,
**Participants**, **Duration (Minutes)**, **Result** and **Status**. Search filters: **Planned**, **Real Emergencies**,
**Did Not Work** (partly worked or did not work). Group by **Plan** or **Result**.

### The drill form

| Field | Meaning |
|---|---|
| **Reference** | Given on save from the sequence *DRL/2026/001*. Read-only |
| **Emergency Plan** | The plan tested. Required |
| **Date** | When the drill or event took place. Defaults to today; cannot be in the future when you close |
| **Kind** | *Tabletop exercise*, *Partial drill*, *Full drill* or *Real emergency*. Default *Full drill* |
| **Participants** | How many people took part |
| **Duration (Minutes)** | For example the time to evacuate or to contain |
| **Result** | *The response worked*, *Partly worked* or *Did not work*. Needed to close |
| **Company** | Shown only with several companies |
| **What Happened** tab | **What Happened** (needed to close: how the alarm, evacuation and response went, times measured) and the photos and reports, which stay editable after the drill is locked |
| **Lessons and Actions** tab | **Lessons Learned** (needed when the response did not fully work) and **Actions**: the corrective actions created from the drill, read-only |

![FIG-15-07] caption: A drill that partly worked, with its lesson and action | shoot: Screenshot the drill form | nav: ISO Compliance ▸ Safety and Environment ▸ Drills and Real Events ▸ the drill of "Hydraulic oil spill at the press brakes" | capture: Status Done, Kind, Participants, Duration, Result and the Lessons and Actions tab with the action | data: Demo partial drill of the oil spill plan (Partly worked, action "Improve the response: Hydraulic oil spill at the press brakes")

### Life cycle of a drill

```
Planned ──Done──▶ Done (locked)
Planned ──Cancel──▶ Cancelled (locked)
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Planned** | **Plan a Drill** on an approved plan, or **New** here | — | Editable |
| **Done** | **Done** | A **Result** and **What Happened**; **Date** not in the future; when the result is not *The response worked*: **Lessons Learned** and at least one action | Locks. The plan's **Last Drill** and **Next Drill** are updated |
| **Cancelled** | **Cancel** | — | Locks |

Drills are not signed. A drill in **Done** or **Cancelled** cannot be reopened.

> [!WARNING] Closing a drill cannot be undone: check the date, the result and the observations before you click **Done**. Only photos and reports can be added afterwards.

### Procedure: plan a drill

**Purpose.** Schedule the next test of an approved plan.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Emergency Plans ▸` the plan

**Before you begin.** You need **User** or higher. The plan is **Approved** (the button is not shown under revision).

**Steps**

1. Click **Plan a Drill**.

**Result.** A drill is created at once in **Planned**, dated the plan's **Next Drill** (today if none), and its form opens.
Set the **Kind** and save.

> [!NOTE] A drill dated in the future cannot be closed before that date. If the drill took place earlier, change the **Date** to the real day before you click **Done**.

### Procedure: record the result of a drill and close it

**Purpose.** Record how the response worked.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Drills and Real Events ▸` the drill

**Before you begin.** You need **User** or higher. The drill is **Planned** and has taken place.

**Steps**

1. Check the **Date** and the **Kind**.
2. Type **Participants** and **Duration (Minutes)**.
3. Choose the **Result**.
4. On the **What Happened** tab, describe what happened and upload photos or reports.
5. If the result is *Partly worked* or *Did not work*: on the **Lessons and Actions** tab, type the **Lessons Learned**, then create an action (next procedure).
6. Click **Done**.

**Result.** The drill is **Done** and locked. On the plan, **Last Drill** shows the drill date and **Next Drill** moves on by
the cycle.

### Procedure: create an action from a drill

**Purpose.** Improve the plan, the training or the equipment after a response that did not fully work.

**Navigation.** The drill in **Planned**

**Before you begin.** You need **User** or higher. The **Result** is *Partly worked* or *Did not work*. Type the
**Lessons Learned** first: they become the action's **What Will Be Done**.

**Steps**

1. Click **Create Action**.

**Result.** A corrective action opens, with:

| Field on the action | Value |
|---|---|
| **Action** (title) | "Improve the response: *plan*" |
| **Type** | *Corrective action* |
| **Owner** | The plan's **Responsible**, or you |
| **What Will Be Done** | The lessons learned, else what happened, else the plan's scenario |
| **Process** | The plan's process |
| **Emergency Drill** | This drill (shown on the action form only when set) |

The action appears on the drill's **Lessons and Actions** tab. Each click creates another action. Planning and closing the
action is described in Chapter 12.

### Procedure: record a real emergency

**Purpose.** Keep the record of a real emergency and how the plan worked.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Drills and Real Events`

**Before you begin.** You need **User** or higher. The emergency plan exists.

**Steps**

1. Click **New**.
2. Choose the **Emergency Plan**.
3. Set the **Date** of the event.
4. Choose **Kind** *Real emergency*.
5. Fill in **Participants**, **Duration (Minutes)**, **Result** and **What Happened**, as for a drill.
6. Save, then follow the close procedure above.

**Result.** The event is **Done** and counts as the plan's latest test. The filter **Real Emergencies** finds it.

> [!NOTE] An injury or near miss during the event is also an incident: report it under `ISO Compliance ▸ Safety and Environment ▸ Incidents` (Chapter 17).

### Procedure: cancel a drill

**Purpose.** Drop a planned drill that will not take place.

**Navigation.** The drill in **Planned**

**Before you begin.** You need **User** or higher.

**Steps**

1. Click **Cancel**.

**Result.** The drill is **Cancelled**, grey and locked. It does not change the plan's drill dates.

## 15.7 Reminders for drills

The scheduled action **ISO: Emergency Drill Reminders** runs every day (Chapter 28). For each plan **Approved** or **Under
Revision** with a **Responsible**, whose **Next Drill** falls within one month or is past, it schedules a To-Do activity
"Run a drill of *plan*" for the responsible, due on **Next Drill** (today when already past). A plan that already has an
open To-Do activity gets no new one.

## 15.8 Rules and messages

When you click **In Force** on an obligation without a requirement:

> Say what the obligation requires.

When you click **In Force** on an obligation without an owner:

> Give the obligation an owner who evaluates compliance.

When **Evaluate Every (Months)** is below 1 or above 60:

> Evaluate compliance at least every 60 months.

When you retire an obligation that has an evaluation in **Draft**:

> Finish or delete the open evaluation first.

When you evaluate an obligation that is not in force, or save an evaluation of one:

> Only obligations in force are evaluated.

When you click **Sign and Close** on an evaluation, in this order:

> Record the result of the evaluation.

> Record the evidence the result is based on.

> An evaluation cannot be dated in the future.

> Raise a nonconformity for what is not compliant first.

When you approve a plan without a response, or without a responsible:

> Describe the response before the plan is approved.

> Name who is responsible for the plan.

When **Drill Every (Months)** is below 1 or above 36:

> Test the plan at least every 36 months.

When you plan a drill of a plan that is not approved:

> Drills test an approved plan.

When you click **Done** on a drill, in this order:

> Record what happened and whether the response worked.

> A drill cannot be recorded before it took place.

> Record the lessons learned.

> A response that did not work needs an action to improve the plan.

Messages common to all ISO records, explained in Chapter 22:

| Message | Cause |
|---|---|
| "*record* is locked. Reopen it to change: *fields*" | You edited a retired obligation, an approved or retired plan, or a closed evaluation or drill |
| "Locked records cannot be deleted." | You deleted a locked record |
| "Only records still in their first status can be deleted. Archive the others instead." | You deleted a record past **Draft** or **Planned** |
| "*record* cannot go from *from* to *to*." | The step is not allowed from the current status |
| "You are not allowed to reopen records." | You are not in **Who May Reopen** |
| "Give the reason for your signature." | The **Reason** in the **Sign** dialog is empty |
| "Wrong login, password or code. Nothing was signed." | Shown in the **Sign** dialog; failed attempts count towards the lockout |

# 16 Environmental aspects (ISO 14001)

The **Safety and Environment** menu appears only when **Environmental Management (ISO 14001)** or **Occupational Health and Safety (ISO 45001)**
is switched on in Settings (Chapter 4). The **Environmental Aspects** menu itself needs **Environmental Management
(ISO 14001)**.

An environmental aspect is the part of an activity, product or service that interacts with the environment, for example
the solvent vapour from spray painting. Its impact is the change it causes, for example summer smog. ISO 14001 clause 6.1.2
asks you to identify the aspects over the life cycle, under normal, abnormal and emergency conditions, and to decide which
are significant. Significant aspects need operational controls (clause 8.1) and are considered when you set environmental
objectives (clause 6.2).

## 16.1 Who may do what

| Task | ISO role needed |
|---|---|
| Read aspects and print the register | **Reader** and every role above it, **Top Management** included |
| Identify, edit, evaluate and make aspects obsolete | **User** and above (**Process Owner**, **Document Controller**, **Auditor**, **Manager**, **Administrator**) |
| Delete an aspect (only while **Identified**) | **Manager**, **Administrator** |
| Reopen an obsolete aspect | The group set in **Who May Reopen** in Settings, by default **Administrator** (Chapter 22) |
| Set the significance threshold | **Administrator** (Settings) |

Environmental aspects are offered as a model for KPIs (Chapter 19).

## 16.2 How significance is decided

An aspect is **Significant** when at least one of three reasons applies. The **Why** field (and the banner on the form)
lists every reason that applies.

| Reason shown in **Why** | When it applies |
|---|---|
| "score *score* of *threshold*" | **Severity** × **Frequency** (each 1 to 5, so the score is 1 to 25) reaches the company's threshold |
| "compliance obligation" | At least one compliance obligation is linked in **Compliance Obligations** (Chapter 15) |
| "interested parties" | **Interested Parties Concerned** is ticked |

The threshold is set per company in Settings (**Significant From**, default 12). Significance is worked out again as soon as
you change the severity, the frequency, the obligations, the tick box or the threshold.

| Severity or frequency | Label |
|---|---|
| 1 | *1 - Very low* |
| 2 | *2 - Low* |
| 3 | *3 - Medium* |
| 4 | *4 - High* |
| 5 | *5 - Very high* |

For an abnormal or emergency condition, **Frequency** means how likely the case is.

Examples from the demo data, with the default threshold 12:

| Aspect | S × F | Score | Significant | Why |
|---|---|---|---|---|
| VOC emissions from spray painting | 4 × 5 | 20 | Yes | score 20, at or above 12, compliance obligation |
| Electricity for laser cutting and welding | 3 × 5 | 15 | Yes | score 15, at or above 12 |
| Hazardous waste: paint sludge and waste oil | 4 × 3 | 12 | Yes | score 12, at or above 12, compliance obligation |
| Noise from the press brakes | 2 × 3 | 6 | No | — |
| Hydraulic oil spill (emergency) | 5 × 1 | 5 | No | — |
| Diesel exhaust from deliveries | not rated | 0 | Yes | interested parties |

> [!NOTE] Changing the threshold changes the significance of every aspect of the company at once, evaluated ones included. An aspect that becomes significant this way is not checked again for operational controls; review the **Significant** filter after you change the threshold.

### Procedure: set the significance threshold

**Purpose.** Decide from which score an aspect is significant.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings`, section **Management Systems**

**Before you begin.** You need **Administrator**. **Environmental Management (ISO 14001)** is ticked.

**Steps**

1. Under **Environmental Management (ISO 14001)**, type the score in **Significant From**, between 1 and 25.
2. Click **Save**.

**Result.** Every aspect's **Significant** and **Why** are worked out again with the new threshold. The change is written to
the audit trail as a settings change.

![FIG-16-01] caption: The Management Systems settings with the significance threshold | shoot: Screenshot the Settings page | nav: ISO Compliance ▸ Configuration ▸ Settings | capture: The Management Systems block with both switches ticked and Significant From 12 with its explanation | data: Demo company

## 16.3 The aspects list

Open `ISO Compliance ▸ Safety and Environment ▸ Environmental Aspects`. The list opens with the **Current** filter (not obsolete), significant
aspects first, then by score. Significant rows are bold; obsolete rows are grey.

| Column | Meaning |
|---|---|
| **Reference** | For example *ASP/0001* |
| **Aspect** | Its title |
| **Activity, Product or Service**, **Process** | Shown by default; can be hidden |
| **Impact On** | The environmental category |
| **Condition** | Shown by default |
| **Life Cycle Stage** | Hidden by default |
| **Score** | Severity × frequency |
| **Significant** | A toggle, read-only |
| **Why** | Hidden by default |
| **Owner**, **Status** | Who owns it; Identified, Evaluated or Obsolete |

Search filters: **Current**, **Significant**, **Abnormal or Emergency**, **Review Due**. Group by **Impact On**, **Process**
or **Life Cycle Stage**. The pivot view counts aspects by **Impact On** (rows) and **Significant** (columns).

![FIG-16-02] caption: The environmental aspects, significant ones first | shoot: Screenshot the Environmental Aspects list | nav: ISO Compliance ▸ Safety and Environment ▸ Environmental Aspects | capture: The six demo aspects with Score, the Significant toggles and the Status badges | data: Demo aspects from "VOC emissions from spray painting" to "Diesel exhaust from deliveries"

![FIG-16-03] caption: The aspects pivot by impact category and significance | shoot: Screenshot the pivot view | nav: ISO Compliance ▸ Safety and Environment ▸ Environmental Aspects ▸ pivot view | capture: Rows by Impact On, columns Significant yes/no, counts | data: Demo aspects

## 16.4 The aspect form

| Field | Meaning |
|---|---|
| Significance banner | "Significant: *why*. It needs operational controls and is considered for objectives." Shown when the aspect is significant |
| **Reference** | Given on save from the sequence *ASP/0001*. Read-only |
| **Aspect** | The title, for example *VOC emissions from spray painting*. Required |
| **Activity, Product or Service** | Where the aspect comes from, for example *Spray painting of frames*. Required |
| **Process** | The process it belongs to |
| **Impact On** | *Air*, *Water*, *Soil and land*, *Waste*, *Use of resources*, *Energy*, *Climate*, *Biodiversity*, *Noise and vibration* or *Other*. Required, default *Air* |
| **Condition** | *Normal*, *Abnormal* (start-up, shutdown, maintenance) or *Emergency*. Required, default *Normal* |
| **Life Cycle Stage** | *Raw materials*, *Design*, *Production*, *Transport and delivery*, *Use* or *End-of-life treatment*. Required, default *Production* |
| **Control** | *We control it*, or *We can influence it* (suppliers, customers) |
| **Owner** | Who keeps the aspect up to date and gets the review reminder. Defaults to you |
| **Severity**, **Frequency** | 1 to 5. Both needed to evaluate |
| **Score** | Severity × frequency. Read-only |
| **Interested Parties Concerned** | Tick when neighbours, authorities, customers or other parties are concerned. Makes the aspect significant |
| **Compliance Obligations** | The obligations that apply (Chapter 15). Any one makes the aspect significant |
| **Significant** | Read-only, worked out as in section 16.2 |
| **Next Review** | The date of the next review. A reminder is sent a week before (section 16.6) |
| **Company** | Shown only with several companies |
| Environmental impact (no label, under the groups) | The change to the environment. Needed to evaluate |
| **Controls** tab | The operational controls (no label: filters, bunding, procedures, monitoring, training), **Control Documents** (controlled documents, Chapter 8), **Emergency Plan** (shown when **Condition** is *Emergency*) |
| **Objectives** tab | The objectives that address the aspect (Chapter 7). **Add a line** lists the existing objectives to pick from; **New** creates one, of kind *Environmental* |
| **Clauses** tab | The clauses this aspect is evidence for, for example ISO 14001 6.1.2 and 8.1 |

![FIG-16-04] caption: A significant aspect with its reasons and controls | shoot: Screenshot the aspect form | nav: ISO Compliance ▸ Safety and Environment ▸ Environmental Aspects ▸ VOC emissions from spray painting | capture: The significance banner, the Aspect and Significance groups, the impact and the Controls tab | data: Demo aspect "VOC emissions from spray painting" (score 20, linked to the air emission permit)

## 16.5 Life cycle of an aspect

```
Identified ──Evaluated──▶ Evaluated ──Obsolete──▶ Obsolete (locked)
Identified ──Obsolete──▶ Obsolete
Obsolete ──Reopen (signature "Reopened")──▶ Evaluated
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Identified** | On creation | — | Editable; deletable by a Manager |
| **Evaluated** | **Evaluated** button | **Severity** and **Frequency** rated; the impact described; a significant aspect has operational controls (text or a control document); an emergency aspect has an **Emergency Plan** | The aspect is in the register. It stays editable |
| **Obsolete** | **Obsolete** button, from Identified or Evaluated | — | Locks. It drops out of the default list |
| **Evaluated** again | **Reopen** on an obsolete aspect | You belong to **Who May Reopen**; the Evaluated checks pass | Asks for a signature with the meaning *Reopened* and a reason |

Evaluating an aspect needs no signature. Every change of the audited fields (title, activity, impact, category, condition,
stage, severity, frequency, interested parties, obligations, controls, significance) is kept in the audit trail
(Chapter 22).

## 16.6 Review reminders

Give each aspect a **Next Review** date. The scheduled action **ISO: Review Reminders** (Chapter 28) gives the **Owner** an
activity "Review *aspect*" a week before that date, one at a time. The **Review Due** filter shows aspects whose review date
is today or past. After the review, set the next date.

## 16.7 Procedures

### Procedure: identify an aspect

**Purpose.** Add an aspect of an activity, product or service to the register.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Environmental Aspects`

**Before you begin.** You need **User** or higher. The process exists (Chapter 6).

**Steps**

1. Click **New**.
2. Type the **Aspect**, for example *Hydraulic oil spill*.
3. Type the **Activity, Product or Service**, for example *Press brakes*.
4. Pick the **Process**.
5. Choose **Impact On**, for example *Soil and land*.
6. Choose the **Condition**, the **Life Cycle Stage** and **Control**.
7. Choose the **Owner**.
8. Under the groups, describe the environmental impact.
9. Save.

**Result.** The aspect is saved as **Identified**, for example *ASP/0007*.

### Procedure: rate the significance

**Purpose.** Score the aspect and record what else makes it significant.

**Navigation.** The aspect form

**Before you begin.** You need **User** or higher.

**Steps**

1. Choose the **Severity**.
2. Choose the **Frequency**.
3. Tick **Interested Parties Concerned** if they are.
4. In **Compliance Obligations**, add the obligations that apply.
5. Save.

**Result.** **Score** and **Significant** update as you type. When the aspect is significant, the orange banner names the
reasons.

### Procedure: record the operational controls

**Purpose.** Say how a significant aspect is controlled today (ISO 14001 clause 8.1).

**Navigation.** The aspect form ▸ **Controls** tab

**Before you begin.** You need **User** or higher. The control procedures are in **Documents** (Chapter 8) if you want to
link them; the environmental objectives exist (Chapter 7) if you want to link them.

**Steps**

1. Describe the controls, for example *Activated-carbon filter on the paint booth; yearly stack measurement*.
2. In **Control Documents**, add the procedures or work instructions.
3. Open the **Objectives** tab and click **Add a line**: select the objectives that address the aspect, or click **New** to create one (its **Kind** is already *Environmental*).
4. If the **Condition** is *Emergency*, choose the **Emergency Plan** (Chapter 15).
5. Save.

**Result.** The controls are recorded. A description or one control document is enough for the evaluation check.

### Procedure: evaluate an aspect

**Purpose.** Confirm the aspect's rating and controls and put it in the register.

**Navigation.** The aspect form

**Before you begin.** You need **User** or higher. The aspect is **Identified**, rated, with its impact; a significant aspect
has its controls; an emergency aspect has its plan.

**Steps**

1. Click **Evaluated**.

**Result.** The status is **Evaluated**. If a check fails, a message names what is missing (section 16.8). To try it, open
the demo aspect *Diesel exhaust from deliveries*, which is not rated, and click **Evaluated**.

### Procedure: make an aspect obsolete

**Purpose.** Take out an aspect that no longer exists, for example after an activity stopped.

**Navigation.** The aspect form

**Before you begin.** You need **User** or higher.

**Steps**

1. Click **Obsolete**.

**Result.** The aspect is **Obsolete**, locked and grey. Remove the **Current** filter to see it.

### Procedure: reopen an obsolete aspect

**Purpose.** Bring back an aspect made obsolete by mistake or because the activity restarted.

**Navigation.** The aspect form (remove the **Current** filter to find it)

**Before you begin.** You belong to **Who May Reopen** (by default **Administrator**).

**Steps**

1. Click **Reopen**.
2. In the **Sign** dialog, type the **Reason**.
3. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
4. Click **Sign**.

**Result.** The aspect is **Evaluated** again and editable. If the Evaluated checks fail, nothing is signed and the message
names what is missing.

### Procedure: print the aspects register

**Purpose.** Print the register of aspects for an auditor or the management review.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Environmental Aspects`

**Before you begin.** You need **Reader** or higher.

**Steps**

1. Keep the **Current** filter, so that obsolete aspects are left out.
2. Tick the aspects you want in the register, for example every aspect whose **Status** is *Evaluated*. To take all the aspects shown, tick the box in the list header.
3. Click **Print ▸ Environmental Aspects Register**.

**Result.** A PDF downloads, in landscape, named *Environmental Aspects Register* (*Environmental aspects register* for a
single aspect). It starts with the number of aspects, significant aspects, abnormal or emergency aspects, and the
significance threshold (of 25). It explains the significance rule with the company's threshold, then lists the aspects,
significant ones first and then by score, with the columns **Ref.**, **Activity**, **Aspect**, **Impact** (category and
description), **Condition**, **Stage**, **Severity**, **Frequency**, **Score**, **Significant** (*Yes* with the reasons,
or *No*) and **Controls** (text and control documents). It has no sign-off block.

> [!NOTE] The register prints exactly the aspects you select, whatever their status. You can also print one aspect from its form with **Print ▸ Environmental Aspects Register**.

![FIG-16-05] caption: The environmental aspects register PDF | shoot: Screenshot the first page of the PDF | nav: ISO Compliance ▸ Safety and Environment ▸ Environmental Aspects ▸ select all ▸ Print ▸ Environmental Aspects Register | capture: The heading, the significance note with threshold 12 and the table | data: The five evaluated demo aspects

## 16.8 Rules and messages

When you click **Evaluated** (or reopen an obsolete aspect), in this order:

> Rate the severity and frequency first.

> Describe the environmental impact.

> A significant aspect needs its operational controls (a description or a control document).

> An aspect of an emergency needs its emergency plan.

When **Significant From** in Settings is below 1 or above 25:

> The significance threshold is a score between 1 and 25.

When you edit an obsolete aspect, Odoo shows the locked message "*record* is locked. Reopen it to change: *fields*"
(Chapter 22).

# 17 Occupational health and safety (ISO 45001)

The **Safety and Environment** menu appears only when **Environmental Management (ISO 14001)** or **Occupational Health and Safety (ISO 45001)**
is switched on in Settings (Chapter 4). The three menus of this chapter, **Hazards**, **Incidents** and **Worker
Consultation**, need **Occupational Health and Safety (ISO 45001)**. Compliance obligations and emergency plans, which
ISO 45001 also asks for, are in Chapter 15.

This chapter covers:

- hazard identification and the assessment of OH&S risks (ISO 45001 clause 6.1.2), with the hierarchy of controls (clause 8.1.2);
- incidents, near misses and their investigation (clause 10.2);
- consultation and participation of workers (clause 5.4).

## 17.1 Who may do what

| Task | ISO role needed |
|---|---|
| Read hazards and worker consultations | **Reader** and every role above it, **Top Management** included |
| Report an incident and read the incidents you reported | **Reader** and above |
| Identify, assess and make hazards obsolete; add and change their controls | **User** and above (**Process Owner**, **Document Controller**, **Auditor**, **Manager**, **Administrator**) |
| Read every incident; investigate, close and cancel incidents | **User** and above |
| Record and close worker consultations | **User** and above |
| Delete a record (only while it is in its first status) | **Manager**, **Administrator** |
| Reopen an obsolete hazard or a closed incident | The group set in **Who May Reopen** in Settings, by default **Administrator** (Chapter 22) |

> [!NOTE] A **Reader** (and **Top Management**, which includes the Reader rights) sees only the incidents they reported themselves, and cannot change an incident once it is saved.

Hazards, incidents and worker consultations are offered as models for KPIs (Chapter 19).

## 17.2 Hazards

A hazard is a source of possible injury or ill health: crushing at a press brake, welding fumes, manual handling, work
pressure. For each hazard you record the task, who is exposed and the possible harm, rate the risk on the company's risk
matrix before and after controls, and list the controls along the hierarchy (ISO 45001 clauses 6.1.2 and 8.1.2).

### The company risk matrix

Hazards are rated on the same risk matrix as the risks of Chapter 7 (`ISO Compliance ▸ Configuration ▸ Risk Matrix`). The
matrix sets the scale (3 to 5), the axis labels and the score bands. On a new hazard **Matrix** is the company's matrix.
With the default 5 × 5 matrix:

| Score (likelihood × severity) | Level |
|---|---|
| 1 to 4 | *Low* |
| 5 to 9 | *Medium* |
| 10 to 16 | *High* |
| 17 to 25 | *Critical* |

The likelihood axis uses the matrix's **Likelihood Labels** (*Rare* to *Almost certain*), the severity axis its **Impact
Labels** (*Negligible* to *Severe*).

### The hierarchy of controls

Every control has a level. The levels run from the most effective to the least:

| Level | Example |
|---|---|
| *1. Elimination* | Remove the task or the hazard |
| *2. Substitution* | Use a less hazardous material or process |
| *3. Engineering control* | Guards, light curtains, fume extraction, lifting aids |
| *4. Administrative control* | Procedures, checks, training, signs, rotas |
| *5. Personal protective equipment* | Gloves, respirators, hearing protection |

**Best Control** shows the highest level among the hazard's controls, planned or in place. When the risk before controls is
*High* or *Critical* and the best control is only administrative or PPE, the hazard cannot be assessed until **Why Nothing
Higher** says why elimination, substitution and engineering controls are not feasible.

### The hazards list

Open `ISO Compliance ▸ Safety and Environment ▸ Hazards`. The list opens with the **Current** filter (not obsolete), highest score first.

| Column | Meaning |
|---|---|
| **Reference** | For example *HAZ/0001* |
| **Hazard** | Its title |
| **Activity or Task** | Shown by default; can be hidden |
| **Type** | The kind of hazard |
| **Who Is Exposed** | Shown by default |
| **Risk Before Controls** | Hidden by default |
| **Score** | The residual score when rated, else the score before controls |
| **Level** | The level of **Score**: green Low, blue Medium, orange High, red Critical |
| **Best Control**, **Owner** | Shown by default |
| **Status** | Identified, Assessed or Obsolete |

Search filters: **Current**, **High or Critical**, **Psychosocial**, **Review Due**. Group by **Type**, **Level** or
**Process**.

![FIG-17-01] caption: The hazards, highest risk first | shoot: Screenshot the Hazards list | nav: ISO Compliance ▸ Safety and Environment ▸ Hazards | capture: The four demo hazards with Type, Score, the Level badges and Best Control | data: Demo hazards "Crushing of hands at the press brake", "Manual handling of frames", "Welding fumes", "Work pressure in the order peak"

### The hazard form

| Field | Meaning |
|---|---|
| **Incidents** (smart button) | The number of incidents linked to the hazard; opens them |
| **Reference** | Given on save from the sequence *HAZ/0001*. Read-only |
| **Hazard** | The title, for example *Crushing at the press brake*. Required |
| **Activity or Task** | For example *Bending frames on press brake 2*. Required |
| **Task** | *Routine* or *Non-routine*. Required |
| **Type** | *Mechanical*, *Physical (noise, heat, vibration, radiation)*, *Chemical*, *Biological*, *Ergonomic*, *Psychosocial (workload, harassment, stress)*, *Electrical*, *Fire and explosion* or *Other*. Required |
| **Process** | The process the task belongs to |
| **Location** | Where the hazard is |
| **Who Is Exposed** | Operators, maintenance, contractors, visitors |
| **Owner** | Who keeps the hazard up to date and gets the review reminder. Defaults to you |
| **Matrix** | The risk matrix used. Required; defaults to the company's matrix |
| **Before Controls** | **Likelihood** × **Severity** = **Risk Before Controls**, and its level as a badge. Both ratings are needed to assess |
| **With Controls** | **Residual Likelihood** × **Residual Severity** = **Residual Risk**, and the current **Level** as a badge. Optional; when it is empty, **Level** is the level before controls |
| **Best Control** | The highest level among the controls. Read-only |
| **Compliance Obligations** | The legal and other requirements that apply (Chapter 15) |
| **Emergency Plan** | The emergency plan for this hazard, if any (Chapter 15) |
| **Next Review** | The date of the next review. A reminder is sent a week before |
| **Company** | Shown only with several companies |
| Possible harm (no label, under the groups) | Injuries, ill health |
| **Risk Matrix** tab | Two heat maps, **Before controls** and **With controls** (next section) |
| **Controls** tab | The controls, one line each: **Level**, **Control** (required), **Status** (*In place* or *Planned*), **Owner**, **Due**; then **Why Nothing Higher** |
| **Clauses** tab | The clauses this hazard is evidence for, for example ISO 45001 6.1.2.1 and 8.1.2 |

Ratings go from 1 to the size of the matrix.

![FIG-17-02] caption: A hazard rated before and after controls | shoot: Screenshot the hazard form | nav: ISO Compliance ▸ Safety and Environment ▸ Hazards ▸ Crushing of hands at the press brake | capture: The Hazard and Risk groups with 3 × 5 = 15 High and 1 × 5 = 5 Medium, Best Control and the Compliance Obligations | data: Demo hazard "Crushing of hands at the press brake"

### The Risk Matrix page

The **Risk Matrix** tab shows the matrix twice, as heat maps: **Before controls** sets **Likelihood** and **Severity**,
**With controls** sets **Residual Likelihood** and **Residual Severity**. Likelihood runs upwards, severity to the right.
Every cell shows its score in its level's colour; hover over a cell to read, for example, "Likelihood 3 (Possible) ×
Severity 5 (Severe) = 15, High". The chosen cell carries a check mark, and the line under the map repeats the score and the
level.

While you edit the hazard, clicking a cell sets both ratings of that map at once. The cells cannot be clicked on an obsolete
hazard. Without a matrix the tab says "Choose a risk matrix to score the risk on it."

![FIG-17-03] caption: The two heat maps of a hazard | shoot: Screenshot the Risk Matrix tab | nav: ISO Compliance ▸ Safety and Environment ▸ Hazards ▸ Welding fumes ▸ Risk Matrix | capture: Both heat maps with the selected cells (4 × 4 = 16 before, 2 × 4 = 8 with controls) and the score lines | data: Demo hazard "Welding fumes"

![FIG-17-04] caption: The controls of a hazard along the hierarchy | shoot: Screenshot the Controls tab | nav: ISO Compliance ▸ Safety and Environment ▸ Hazards ▸ Manual handling of frames ▸ Controls | capture: The planned vacuum lifter (engineering) and the two-person lift (administrative), Status and Due | data: Demo hazard "Manual handling of frames"

### Life cycle of a hazard

```
Identified ──Assessed──▶ Assessed ──Obsolete──▶ Obsolete (locked)
Identified ──Obsolete──▶ Obsolete
Obsolete ──Reopen (signature "Reopened")──▶ Assessed
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Identified** | On creation | — | Editable; deletable by a Manager |
| **Assessed** | **Assessed** button | **Likelihood** and **Severity** rated; at least one control; for a *High* or *Critical* risk before controls whose best control is administrative or PPE, **Why Nothing Higher** filled in | The hazard is in the register. It stays editable, controls included |
| **Obsolete** | **Obsolete** button, from Identified or Assessed | — | Locks. The controls can no longer change |
| **Assessed** again | **Reopen** on an obsolete hazard | You belong to **Who May Reopen**; the Assessed checks pass | Asks for a signature with the meaning *Reopened* and a reason |

Assessing a hazard needs no signature. The audit trail keeps every change of the ratings, the justification, the
obligations and of each control (level, description, status, owner, due date).

### Review reminders

The scheduled action **ISO: Review Reminders** (Chapter 28) gives the hazard's **Owner** an activity "Review *hazard*" a
week before **Next Review**. The **Review Due** filter shows hazards whose review date is today or past.

### Procedure: identify a hazard

**Purpose.** Add a hazard of a routine or non-routine task to the register.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Hazards`

**Before you begin.** You need **User** or higher. The company has a risk matrix (it is created with the company).

**Steps**

1. Click **New**.
2. Type the **Hazard**, for example *Crushing at the press brake*.
3. Type the **Activity or Task**.
4. Choose **Task** and **Type**.
5. Pick the **Process** and type the **Location**.
6. Type **Who Is Exposed**.
7. Choose the **Owner**.
8. Under the groups, describe the possible harm.
9. Save.

**Result.** The hazard is saved as **Identified**, for example *HAZ/0005*.

### Procedure: rate the risk before and after controls

**Purpose.** Put the hazard on the risk matrix.

**Navigation.** The hazard form ▸ **Risk Matrix** tab

**Before you begin.** You need **User** or higher. The hazard is not obsolete.

**Steps**

1. In **Before controls**, click the cell of the likelihood and severity without controls.
2. In **With controls**, click the cell of the likelihood and severity with the controls in place.
3. Save.

**Result.** **Risk Before Controls**, **Residual Risk**, both level badges and **Level** update. You can also type the four
ratings in **Before Controls** and **With Controls** on the form.

### Procedure: record the controls

**Purpose.** List the controls along the hierarchy (ISO 45001 clause 8.1.2).

**Navigation.** The hazard form ▸ **Controls** tab

**Before you begin.** You need **User** or higher. The hazard is not obsolete.

**Steps**

1. Click **Add a line**.
2. Choose the **Level**, for example *3. Engineering control*.
3. Type the **Control**, for example *Light curtains with interlock*.
4. Choose the **Status**: *In place* or *Planned*.
5. For a planned control, choose the **Owner** and the **Due** date.
6. Repeat for each control.
7. If the risk before controls is *High* or *Critical* and no control is at elimination, substitution or engineering level, type **Why Nothing Higher**.
8. Save.

**Result.** **Best Control** shows the highest level recorded.

> [!NOTE] A planned control counts for **Best Control** and for the hierarchy check in the same way as one in place. Keep its **Due** date and **Owner** up to date, and set it to *In place* when it is done.

### Procedure: assess a hazard

**Purpose.** Confirm the rating and the controls, and put the hazard in the register.

**Navigation.** The hazard form

**Before you begin.** You need **User** or higher. The hazard is **Identified**, rated before controls, with at least one
control.

**Steps**

1. Click **Assessed**.

**Result.** The status is **Assessed**. If a check fails, a message names what is missing (section 17.5).

### Procedure: make a hazard obsolete

**Purpose.** Take out a hazard that no longer exists, for example after a machine was removed.

**Navigation.** The hazard form

**Before you begin.** You need **User** or higher.

**Steps**

1. Click **Obsolete**.

**Result.** The hazard is **Obsolete**, locked and grey; its controls are frozen. Remove the **Current** filter to see it.

### Procedure: reopen an obsolete hazard

**Purpose.** Bring back a hazard made obsolete by mistake.

**Navigation.** The hazard form (remove the **Current** filter to find it)

**Before you begin.** You belong to **Who May Reopen** (by default **Administrator**).

**Steps**

1. Click **Reopen**.
2. In the **Sign** dialog, type the **Reason**.
3. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
4. Click **Sign**.

**Result.** The hazard is **Assessed** again and editable.

### Procedure: see the incidents of a hazard

**Purpose.** Check whether the controls work by looking at what happened.

**Navigation.** The hazard form

**Before you begin.** You need **User** or higher.

**Steps**

1. Click the **Incidents** smart button.

**Result.** The incidents linked to the hazard open. **New** there creates an incident already linked to the hazard.

## 17.3 Incidents

An incident is an event at work that caused, or could have caused, injury or ill health: a near miss, a first-aid case, a
lost-time injury, a work-related illness, a dangerous occurrence or a fatality (ISO 45001 clause 10.2). Every incident is
reported, investigated, acted on and closed with a signature.

| Kind | Serious |
|---|---|
| *Near miss* | No |
| *First aid* | No |
| *Medical treatment* | Yes |
| *Lost-time injury* | Yes |
| *Work-related ill health* | Yes |
| *Dangerous occurrence* | Yes |
| *Fatality* | Yes |

A serious incident needs a concluded root cause analysis before it is closed, and a nonconformity raised from it is
*Major*.

Open `ISO Compliance ▸ Safety and Environment ▸ Incidents`. The list opens with the **Open** filter (not closed or cancelled) and shows
**Reference**, **Incident**, **Kind**, **Occurred At**, **Location**, **Days Lost**, **Reportable to the Authority** (hidden
by default), **Investigator** and **Status**. Open serious incidents are red. Search filters: **Open**, **Serious**, **Near
Misses**, **Reportable**. Group by **Kind** or **Month**. The graph view shows incidents per month, stacked by kind.

![FIG-17-05] caption: The open incidents | shoot: Screenshot the Incidents list | nav: ISO Compliance ▸ Safety and Environment ▸ Incidents | capture: The open demo incidents, the red serious row and the Status badges | data: Demo incidents "Forklift nearly hit a pedestrian at the hall B gate" and "Back strain lifting a frame"

![FIG-17-06] caption: Incidents per month, by kind | shoot: Screenshot the graph view without the Open filter | nav: ISO Compliance ▸ Safety and Environment ▸ Incidents ▸ graph view | capture: The stacked bars of the near miss, the first-aid case and the lost-time injury | data: The three demo incidents

### The incident form

| Field | Meaning |
|---|---|
| Serious banner | "A serious incident: it needs a concluded root cause analysis before it is closed." Shown for a serious incident until it is closed or cancelled |
| **Reference** | Given on save from the sequence *INC/2026/0001*. Read-only |
| **Incident** | The title, for example *Forklift nearly hit a pedestrian in hall B*. Required |
| **Kind** | See the table above. Required, default *Near miss* |
| **Occurred At** | Date and time. Required, defaults to now; cannot be in the future |
| **Location**, **Process** | Where it happened |
| **Hazard** | The hazard involved (section 17.2) |
| **People Involved** | The people hurt or involved, chosen from the company's resources (every employee with the Employees app) |
| **Days Lost** | Shown when **Kind** is *Lost-time injury* or *Work-related ill health* |
| **Investigator** | Who investigates. Needed to start the investigation |
| **Reportable to the Authority** | Tick when the law requires a report to the authority |
| **Reported On**, **Authority Reference** | Shown when reportable. Both needed to close a reportable incident |
| **Root Cause Analysis** | The analysis (Chapter 12). For a serious incident it must be *Concluded* to close |
| **Nonconformity** | The nonconformity raised from the incident (Chapter 11). It must be closed or cancelled to close the incident |
| **Signature** | *Not signed*, *Signature valid* or *Signature broken*. Shown when closed |
| **Company** | Shown only with several companies |
| **What Happened** tab | The sequence of events. Required |
| **Immediate Actions** tab | First aid given, area made safe, machine stopped. Needed to start the investigation |
| **Clauses** tab | The clauses this incident is evidence for, for example ISO 45001 10.2 |

![FIG-17-07] caption: A serious incident under investigation | shoot: Screenshot the incident form | nav: ISO Compliance ▸ Safety and Environment ▸ Incidents ▸ Back strain lifting a frame | capture: The header buttons, the serious banner, Kind, Days Lost, Hazard, Investigator and Root Cause Analysis | data: Demo incident "Back strain lifting a frame" (Lost-time injury, 4 days lost, Investigating, analysis started)

### Life cycle of an incident

```
Reported ──Investigate──▶ Investigating ──Actions Decided──▶ Actions ──Sign and Close (signature "Closed")──▶ Closed (locked)
Reported ──Cancel──▶ Cancelled (locked)
Closed ──Reopen (signature "Reopened")──▶ Actions
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Reported** | On creation | **Occurred At** not in the future | Editable; deletable by a Manager |
| **Investigating** | **Investigate** | **Immediate Actions** filled in; an **Investigator** chosen | **Root Cause Analysis** and **Raise Nonconformity** appear |
| **Actions** | **Actions Decided** | — | **Sign and Close** appears |
| **Closed** | **Sign and Close** | A serious incident has a *Concluded* root cause analysis; a reportable incident has **Reported On** and **Authority Reference**; the linked nonconformity is closed or cancelled | Signature *Closed*, bound to reference, incident, kind, occurred at, days lost, reportable, analysis and nonconformity. The incident locks |
| **Cancelled** | **Cancel**, from Reported only | — | Locks. For a report made in error or twice |
| **Actions** again | **Reopen** on a closed incident | You belong to **Who May Reopen** | Signature *Reopened* with your reason; editable again |

### Procedure: report an incident or near miss

**Purpose.** Record what happened, as soon as possible.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Incidents`

**Before you begin.** You need **Reader** or higher.

**Steps**

1. Click **New**.
2. Type the **Incident**, a short title.
3. Choose the **Kind**.
4. Check **Occurred At**.
5. Type the **Location** and pick the **Process**.
6. Pick the **Hazard** if it is in the register.
7. Add the **People Involved**.
8. For a lost-time injury or ill health, type **Days Lost**.
9. On the **What Happened** tab, describe the events.
10. On the **Immediate Actions** tab, say what was done at once.
11. Save.

**Result.** The incident is saved as **Reported**, for example *INC/2026/0004*. A serious kind shows the orange banner.

### Procedure: start the investigation

**Purpose.** Hand the incident to an investigator.

**Navigation.** The incident form

**Before you begin.** You need **User** or higher. The incident is **Reported**.

**Steps**

1. Choose the **Investigator**.
2. Check that **Immediate Actions** is filled in.
3. Click **Investigate**.

**Result.** The status is **Investigating**. The buttons **Root Cause Analysis** and **Raise Nonconformity** appear.

### Procedure: analyse the root cause

**Purpose.** Find why the incident happened (required for a serious incident).

**Navigation.** The incident form

**Before you begin.** You need **User** or higher. The incident is **Investigating** or **Actions**.

**Steps**

1. Click **Root Cause Analysis**.
2. Work through the analysis and conclude it (Chapter 12).
3. Go back to the incident (breadcrumb).

**Result.** The first click creates the analysis and links it in **Root Cause Analysis**: the **Lead** is the investigator
(or you), the **Problem Statement** is the title and what happened, and the **Method** is *Fishbone (6M)* for a serious
incident and *5 Whys* otherwise. Later clicks open the same analysis. You can also pick an existing analysis in **Root Cause
Analysis**.

### Procedure: raise a nonconformity from an incident

**Purpose.** Handle the corrective action through a nonconformity (Chapter 11).

**Navigation.** The incident form

**Before you begin.** You need **User** or higher. The incident is **Investigating** or **Actions** and has no
nonconformity yet.

**Steps**

1. Click **Raise Nonconformity**.

**Result.** A nonconformity is created and opens, with:

| Field on the nonconformity | Value |
|---|---|
| Title | "Incident *reference*: *incident*" |
| **Source** | *Incident* |
| **Severity** | *Major* for a serious incident, *Minor* otherwise |
| **Type** | *Process* |
| Description | What happened |
| **Process** | The incident's process |
| **Responsible** | The investigator, or you |
| **Related Document** | The incident |
| **Root Cause Analysis** | The incident's analysis, if any |

The incident's **Nonconformity** is filled in. The incident cannot be closed until this nonconformity is closed or
cancelled.

### Procedure: record the report to the authority

**Purpose.** Keep the proof that a reportable incident was reported in time.

**Navigation.** The incident form

**Before you begin.** You need **User** or higher. The incident is not closed.

**Steps**

1. Tick **Reportable to the Authority**.
2. Type **Reported On**.
3. Type the **Authority Reference**.
4. Save.

**Result.** The **Reportable** filter finds the incident; it can be closed once the other checks pass.

### Procedure: record that the actions are decided

**Purpose.** Mark the end of the investigation.

**Navigation.** The incident form

**Before you begin.** You need **User** or higher. The incident is **Investigating**.

**Steps**

1. Click **Actions Decided**.

**Result.** The status is **Actions**. **Sign and Close** appears.

### Procedure: sign and close an incident

**Purpose.** Close the incident with your signature once its actions are done.

**Navigation.** The incident form

**Before you begin.** You need **User** or higher. The incident is in **Actions**. A serious incident has a concluded
analysis; a reportable incident has its report recorded; the nonconformity, if any, is closed or cancelled.

**Steps**

1. Click **Sign and Close**.
2. In the **Sign** dialog, check **You Sign These Values**.
3. Type the **Reason**, for example *Deburring step added; no further action*.
4. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
5. Click **Sign**.

**Result.** The incident is **Closed**, signed and locked. It leaves the default list. To test the check, open the demo
incident *Back strain lifting a frame*: its analysis is still *Analysing*, so it cannot be closed.

When the meaning *Closed* is not in **Signature Required For** (Settings), **Sign and Close** closes the incident without the
dialog.

### Procedure: reopen a closed incident

**Purpose.** Correct or complete a closed incident, for example when the injury turns out to be more serious.

**Navigation.** The incident form (remove the **Open** filter to find it)

**Before you begin.** You belong to **Who May Reopen** (by default **Administrator**).

**Steps**

1. Click **Reopen**.
2. In the **Sign** dialog, type the **Reason**.
3. Type your **Login** and **Password**, and click **Sign**.

**Result.** The incident is back in **Actions** and editable. Close it again with a new signature when done.

> [!WARNING] Once you change a signed value of a reopened incident, its **Signature** shows *Signature broken* until you sign and close it again. Close it again so that a new signature covers the corrected values.

### Procedure: cancel an incident

**Purpose.** Drop an incident reported in error or twice.

**Navigation.** The incident form

**Before you begin.** You need **User** or higher. The incident is **Reported**.

**Steps**

1. Click **Cancel**.

**Result.** The incident is **Cancelled**, grey and locked. There is no button to reopen it.

## 17.4 Worker consultation

ISO 45001 clause 5.4 asks that workers, non-managerial workers included, are consulted and take part in decisions on
health and safety. A consultation record keeps what was discussed, with whom, and what came of it.

Open `ISO Compliance ▸ Safety and Environment ▸ Worker Consultation`. The list shows **Reference**, **Topic**, **Kind**, **Subject**, **Held
On**, **Non-Managerial Workers Took Part** and **Status**; cancelled records are grey.

| Field | Meaning |
|---|---|
| **Reference** | Given on save from the sequence *CON/2026/001*. Read-only |
| **Topic** | For example *New light curtains on the press brakes*. Required |
| **Kind** | *Health and safety committee*, *Consultation* (workers' views are sought before a decision) or *Participation* (workers take part in the decision). Required |
| **Subject** | *Hazards and risks*, *Controls and their changes*, *Incidents and their investigation*, *Objectives and plans*, *Legal and other requirements*, *Training and competence*, *Contractors and procurement*, *Policy* or *Other*. Required |
| **Held On** | The date. Needed to record it as held |
| **Workers and Representatives** | The people who took part. Needed to record it as held |
| **Non-Managerial Workers Took Part** | Must be ticked to record it as held |
| **Company** | Shown only with several companies |
| Outcome (no label) | Views given, decisions taken, actions agreed. Needed to record it as held |

![FIG-17-08] caption: A safety committee meeting recorded as held | shoot: Screenshot the consultation form | nav: ISO Compliance ▸ Safety and Environment ▸ Worker Consultation ▸ Safety committee: light curtains and the vacuum lifter | capture: Status Held, Kind, Subject, Held On, the workers and the outcome | data: Demo consultation "Safety committee: light curtains and the vacuum lifter"

### Life cycle of a consultation

```
Planned ──Held──▶ Held (locked)
Planned ──Cancel──▶ Cancelled (locked)
```

| Status | How it gets there | Checks | What it does |
|---|---|---|---|
| **Planned** | On creation | — | Editable; deletable by a Manager |
| **Held** | **Held** | **Held On** and the outcome; at least one worker or representative; **Non-Managerial Workers Took Part** ticked | Locks |
| **Cancelled** | **Cancel** | — | Locks |

Consultations are not signed and cannot be reopened.

> [!WARNING] A consultation recorded as held cannot be changed or reopened. Check the date, the people and the outcome before you click **Held**.

### Procedure: plan a consultation

**Purpose.** Record an upcoming committee meeting or consultation.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Worker Consultation`

**Before you begin.** You need **User** or higher.

**Steps**

1. Click **New**.
2. Type the **Topic**.
3. Choose the **Kind** and the **Subject**.
4. Type the planned date in **Held On** if you know it.
5. Save.

**Result.** The consultation is saved as **Planned**, for example *CON/2026/002*.

### Procedure: record a consultation as held

**Purpose.** Keep the evidence of the consultation and its outcome.

**Navigation.** `ISO Compliance ▸ Safety and Environment ▸ Worker Consultation ▸` the consultation

**Before you begin.** You need **User** or higher. The consultation is **Planned** and took place.

**Steps**

1. Set **Held On** to the real date.
2. Add the **Workers and Representatives**.
3. Tick **Non-Managerial Workers Took Part**.
4. Type the outcome.
5. Click **Held**.

**Result.** The consultation is **Held** and locked.

### Procedure: cancel a consultation

**Purpose.** Drop a consultation that will not take place.

**Navigation.** The consultation form

**Before you begin.** You need **User** or higher. The consultation is **Planned**.

**Steps**

1. Click **Cancel**.

**Result.** The consultation is **Cancelled**, grey and locked.

## 17.5 Rules and messages

When you click **Assessed** on a hazard (or reopen an obsolete one), in this order:

> Rate the likelihood and severity of the risk before controls.

> Record the controls along the hierarchy (8.1.2).

> This risk is controlled only by procedures or PPE: say why elimination, substitution and engineering controls are not feasible.

When a rating is outside the matrix scale:

> Scores go from 1 to *size* on this matrix.

When you add, change or delete a control of an obsolete hazard:

> The hazard is obsolete: its controls cannot change.

When **Occurred At** is in the future:

> An incident cannot be reported before it happened.

When you click **Investigate**:

> Record the immediate actions taken.

> Choose who investigates.

When you click **Sign and Close** on an incident, in this order:

> A serious incident needs a concluded root cause analysis.

> Record when the incident was reported to the authority, and its reference.

> Close the nonconformity *nc* first.

When you click **Held** on a consultation, in this order:

> Record when it was held and its outcome.

> Record the workers or representatives who took part.

> Consultation and participation include non-managerial workers (5.4).

Messages common to all ISO records, such as "*record* is locked. Reopen it to change: *fields*", "You are not allowed to
reopen records." and "Wrong login, password or code. Nothing was signed.", are explained in Chapter 22 and listed in
Chapter 29.

{{PART|VII|Check|Internal audits, KPIs and reports, management review, evidence for auditors and the portal.}}

# 18 Internal audits

## 18.1 What the audit area is for

Internal audits check whether the management system conforms to your own requirements and to the standard, and whether it
is effectively implemented and maintained (ISO 9001 clause 9.2; the same clause in ISO 14001 and ISO 45001). The app follows
the audit method of ISO 19011: a programme plans the audits of the year, each audit has a qualified and independent team, a
plan, a checklist scored with evidence, findings, and a report signed by the lead auditor. Nonconformity findings become
nonconformities in the register (Chapter 11).

The area has three menus and one configuration list:

| Menu | What it holds |
|---|---|
| `ISO Compliance ▸ Audits and Reviews ▸ Audit Programmes` | The audit programme of each year (ISO 9001 clause 9.2.2) and the audits it proposes |
| `ISO Compliance ▸ Audits and Reviews ▸ Audits` | Internal, supplier and certification audits: team, plan, checklist, findings, conclusion |
| `ISO Compliance ▸ Audits and Reviews ▸ Audit Findings` | Every finding of every audit, with its nonconformity |
| `ISO Compliance ▸ Configuration ▸ Audit Checklists` | The checklists shipped with each edition, and your own copies |

Internal, supplier and certification audits use the same form. The **Party** field tells them apart: *Internal (first
party)*, *Supplier (second party)* or *Certification (third party)*.

### Who may do what

| ISO role | Programmes | Audits, team and checklist lines | Findings | Audit checklists |
|---|---|---|---|---|
| Reader (and User, Process Owner, Document Controller, Top Management) | Read | Read | Read | Read (the Configuration menu is not shown) |
| Auditor | Create and edit | Create, edit, plan, run, report | Create and edit, raise NCRs | Create and edit (the menu sits under **Configuration**, which only Managers see) |
| Manager, Administrator | Also delete | Also delete | Also delete | Also delete; the **Configuration** menu |

Two steps are tied to a person, not to a role:

- **Sign and Close** may only be pressed by the audit's lead auditor.
- **Reopen** needs the group set in **Who May Reopen** in Settings (*Administrator* by default; Chapter 22).

> [!NOTE] A record can be deleted only while it is in its first status (**Draft**), and only by a Manager. Archive the
> others instead (**Action ▸ Archive**).

## 18.2 Audit checklists

A checklist is a list of questions, one per clause, written in plain words: what the auditor looks for. The app ships one
system-audit checklist per edition. They belong to no company and every company may use them.

| Checklist | Edition | Questions |
|---|---|---|
| ISO 9001:2015 system audit | ISO 9001:2015 | 65 |
| ISO 9001:2026 system audit | ISO 9001:2026 | 66 |
| ISO 14001:2015 system audit | ISO 14001:2015 | 32 |
| ISO 14001:2026 system audit | ISO 14001:2026 | 34 |
| ISO 45001:2018 system audit | ISO 45001:2018 | 40 |

Open `ISO Compliance ▸ Configuration ▸ Audit Checklists`. The list shows **Checklist**, **Edition** and **Questions
Count**.

| Field | Meaning |
|---|---|
| **Checklist** | The checklist's name, for example *ISO 9001:2026 system audit*. Required. |
| **Edition** | The edition it belongs to. An audit offers only the checklists of its standard's edition. |
| **Company** | Empty for the shipped checklists; your company on your copies. Shown only with several companies. |
| Questions: **Clause** | The clause the question covers. |
| Questions: **What to Look For** | The question. Required. Drag the handle on the left to change the order. |

![FIG-18-01] caption: A shipped checklist: one question per clause | shoot: Screenshot the checklist form | nav: ISO Compliance ▸ Configuration ▸ Audit Checklists ▸ ISO 9001:2015 system audit | capture: Name, Edition and the first questions with clause and What to Look For | data: The shipped ISO 9001:2015 system audit

### Procedure: adapt a checklist to your company

**Purpose.** Make your own version of a shipped checklist, for example with questions about your welding process.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Audit Checklists`

**Before you begin.** You need the **Manager** role to see the Configuration menu.

**Steps**

1. Open the shipped checklist, for example *ISO 9001:2015 system audit*.
2. Click **Action ▸ Duplicate**.
3. Change the **Checklist** name, which now ends in *(copy)*.
4. In the questions, click **Add a line**, choose the **Clause** and type **What to Look For**.
5. Change or delete the questions you do not need.
6. Save.

**Result.** The copy belongs to your company and keeps the edition. Audits of that edition offer it in their **Checklist**
field.

> [!IMPORTANT] Adapt a copy, not the shipped checklist. The shipped checklists are shared by every company.

## 18.3 Audit programmes

The programme of a year says which audits are made, how often, and on what basis (ISO 9001 clause 9.2.2). A risk-based
programme proposes audits from each process's risks and recent nonconformities.

### What the programme holds

| Field | Meaning |
|---|---|
| **Audits** (smart button) | The programme's audits, as a list, kanban or form. **New** from there fills in the programme. |
| **Programme** | The programme's name, for example *Internal audit programme 2027*. Required. |
| **Year** | The year it covers. This year by default. Proposals stop at 31 December of this year. |
| **Programme Manager** | The person responsible. You by default. |
| **Frequency** | *Fixed: every process once a year*, or *Risk-based: by risk level and recent nonconformities* (the default). |
| **Standards** | The standards the programme covers, from Standards We Run (Chapter 5). Needed to activate. The first one becomes the **Standard** of the audits it proposes. |
| **Company** | Shown only with several companies. |
| **Programme Objectives** | What the programme must show, for example conformity, effectiveness or readiness for the 2026 edition. |
| Audits list | Read-only: **Reference**, **Audit**, **From**, **Lead Auditor**, **Proposed by the Programme**, **Status**. |

The list (`Audits and Reviews ▸ Audit Programmes`) shows **Programme**, **Year**, **Frequency**, **Audit Count**, **Programme Manager**
and **Status**.

![FIG-18-02] caption: The audit programme with its proposed and planned audits | shoot: Screenshot the programme form | nav: ISO Compliance ▸ Audits and Reviews ▸ Audit Programmes ▸ Internal audit programme 2026 | capture: The header with Propose Audits and Close, the Audits smart button, Frequency, Standards, Objectives and the audits list | data: Demo "Internal audit programme 2026" (active, ISO 9001)

### Life cycle

| Status | How it is reached | Checks |
|---|---|---|
| **Draft** | When the programme is created | None |
| **Active** | **Activate** | **Standards** is filled: "Choose the standards the programme covers." |
| **Closed** | **Close** (from Active) | None |

**Propose Audits** shows only while the programme is **Active**. Every status change is written to the audit trail
(Chapter 22).

### How the programme proposes audits

**Propose Audits**, and the monthly scheduled action *ISO: Propose Audits (Risk-Based)*, go through every process of the
company (`Planning ▸ Processes`) and create a draft audit for each process that falls due in the programme year:

1. A process that already has an audit in **Draft** or **Planned** gets no new proposal.
2. The interval between audits comes from the frequency (table below).
3. The due date is the last audit of the process (an audit **In Progress**, **Reporting** or **Closed**, by its start
   date) plus the interval. A process never audited is due today.
4. A process due after 31 December of the programme year gets no proposal.

| Frequency | Highest level of the process's open risks | Months between audits |
|---|---|---|
| Fixed | (not used) | 12 |
| Risk-based | Critical or High | 6 |
| Risk-based | Medium | 12 |
| Risk-based | Low | 24 |
| Risk-based | No open risk | 12 |

On a risk-based programme, a process with three or more nonconformities detected in the last 12 months is audited twice
as often, but never more often than every 3 months.

Each proposed audit is a **Draft** with: **Audit** *Process audit:* followed by the process, **Type** *Process*, the
process in **Processes**, the programme's first standard, the due date (today at the earliest) in **From**, and a scope
such as *Process [PUR] Purchasing, every 12 months (risk-based).* It has no team and no checklist yet. In the Audits list
it shows in blue, and its form shows the banner:

> Proposed by the audit programme: check the date, the team and the scope.

The scheduled action runs once a month for the **Active** programmes with a **Risk-based** frequency. A fixed programme
proposes only when you click **Propose Audits**.

### Procedure: create and activate an audit programme

**Purpose.** Plan the internal audits of a year.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audit Programmes`

**Before you begin.** You need the **Auditor** role. The standards you run are set up in Standards We Run (Chapter 5) and
your processes exist (Chapter 6); for a risk-based programme, the risks are assessed (Chapter 7).

**Steps**

1. Click **New**.
2. Type the **Programme** name, for example *Internal audit programme 2027*.
3. Check the **Year** and the **Programme Manager**.
4. Choose the **Frequency**.
5. Choose the **Standards**.
6. Type the **Programme Objectives**.
7. Click **Activate**.

**Result.** The programme is **Active** and shows **Propose Audits** and **Close**.

### Procedure: propose the audits that fall due

**Purpose.** Let the programme draft the audits of the processes that are due.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audit Programmes ▸` the programme

**Before you begin.** The programme is **Active**. You need the **Auditor** role.

**Steps**

1. Click **Propose Audits**.

**Result.** The audits list of the programme shows the new draft audits, with **Proposed by the Programme** ticked. Open
each one, check the date, the scope and the team, and plan it (18.6). Click the button again at any time: processes that
already have a draft or planned audit are skipped.

### Procedure: close a programme

**Purpose.** End the programme at the end of its year.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audit Programmes ▸` the programme

**Before you begin.** The programme is **Active**. You need the **Auditor** role.

**Steps**

1. Click **Close**.

**Result.** The programme is **Closed**. Its audits are not changed, and the monthly action no longer proposes audits for
it.

## 18.4 The audit form

Open `ISO Compliance ▸ Audits and Reviews ▸ Audits`. The list opens with the **Open** filter (everything except **Closed** and
**Cancelled**) and shows **Reference**, **Audit**, **Party**, **Type** (optional), **From**, **Lead Auditor**, **Compliance
(%)**, **Nonconformities** and **Status**. Closed and cancelled audits are grey; proposed drafts are blue. Other filters:
**Proposed**, **My Audits** (you are in the team); group by **Status** or **Programme**. The kanban view groups the audits
by status.

![FIG-18-03] caption: The audits list with a closed, a planned and the proposed audits | shoot: Screenshot the Audits list | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits (remove the Open filter) | capture: Reference, Audit, Party, From, Lead Auditor, Compliance, Nonconformities and the status badges; the blue proposed rows | data: Demo audits "Process audit: fabrication and welding" (closed), "Process audit: sales and order handling" (planned) and the proposed audits

### Header

| Button | Shown when |
|---|---|
| **Load Checklist** | **Draft** or **Planned**, and a **Checklist** is chosen |
| **Planned** | **Draft** |
| **Start (Opening Meeting Held)** | **Planned** |
| **Run Audit**, **Report** | **In Progress** |
| **Sign and Close** | **Reporting** |
| **Back to Draft** | **Planned** |
| **Cancel** | **Draft** or **Planned** |
| **Reopen** | **Closed** |
| **Audit Plan** | Always |
| **Audit Report** | **Reporting** or **Closed** |

Smart buttons: **Findings** (the audit's findings) and **Signatures** (once the audit is signed).

### Fields

| Field | Meaning |
|---|---|
| **Reference** | *AUD/year/number*, given when the audit is saved. |
| **Audit** | The audit's title, for example *Process audit: welding*. Required. |
| **Programme** | The programme it belongs to. |
| **Party** | *Internal (first party)*, *Supplier (second party)* or *Certification (third party)*. Required. Auditor qualifications are checked for internal audits only. |
| **Type** | *System*, *Process*, *Product*, *Supplier* or *Transition*. Required. |
| **Standard** | The standard audited, from Standards We Run. Its edition decides which checklists you can choose. |
| **Checklist** | The checklist to load. Only checklists of the standard's edition are offered. |
| **Supplier or Certification Body** | Shown when **Party** is not *Internal (first party)*. |
| **Dates** | **From** and **To**. **From** is needed to plan the audit. |
| **Opening Meeting** | When the opening meeting took place. Needed to start the audit. |
| **Closing Meeting** | When the closing meeting took place. Needed to close the audit. |
| **Lead Auditor** | Read-only: the team member with the role *Lead auditor*. |
| **Compliance (%)** | Shown once the audit has checklist lines: compliant lines divided by scored lines, lines scored *Not applicable* left out. |
| **Signature** | *Signature valid* or *Signature broken*, once the audit is signed (Chapter 22). |
| **Company** | Shown only with several companies. |
| **Scope** | Processes, sites, shifts and requirements covered. Needed to plan the audit. |
| **Processes** | The processes audited. They decide independence (18.5). |
| **Criteria Clauses** | Optional. When filled, **Load Checklist** loads only these clauses (18.6). |

### Tabs

| Tab | What it holds |
|---|---|
| **Team** | **Member**, **Role**, **Independent**, **Qualified**. Editable in **Draft** and **Planned** only. |
| **Plan** | **Audit Plan**: the timetable, for example *09:00 opening meeting · 09:30 welding cells (auditee: line leader)*. |
| **Checklist** | The checklist lines: **Clause No.**, **What to Look For**, **Process**, **Auditee**, **Score**, **Evidence Seen**. Nonconformities are red, observations orange, *Not applicable* grey. |
| **Findings** | **Reference**, **Grade**, **Clause**, **Finding**, **Nonconformity**, and a **Raise NCR** button on nonconformity findings without an NCR. |
| **Conclusion** | The overall conclusion on conformity and effectiveness of the audited scope. Needed to close. |
| **Evidence** | Files kept with the audit. Stays editable after the audit is closed. |
| **Clauses** | The clauses this audit is evidence for (Chapter 21). |

Changes to the title, party, type, scope, processes, standard, dates, meetings, conclusion and supplier are written to the
audit trail, unless Settings keep a minimal trail (Chapter 22).

![FIG-18-04] caption: A planned audit: team, dates, scope and processes | shoot: Screenshot the audit form | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Process audit: sales and order handling | capture: The header buttons and status bar, the Findings smart button, the fields and the Team tab with Independent and Qualified | data: Demo audit "Process audit: sales and order handling" (Planned, lead auditor Mitchell Admin)

### Life cycle

```
Draft ──Planned──▶ Planned ──Start (Opening Meeting Held)──▶ In Progress ──Report──▶ Reporting ──Sign and Close──▶ Closed
  ▲                  │                                                                   ▲                          │
  └─Back to Draft────┘                                                                   └──────────Reopen──────────┘
Draft or Planned ──Cancel──▶ Cancelled
```

| Move | Button | Who | What it checks | What it creates |
|---|---|---|---|---|
| Draft → Planned | **Planned** | Auditor | Scope and **From** filled; a lead auditor in the team; every lead auditor and auditor is independent; for internal audits, every lead auditor and auditor is qualified (18.5) | An audit trail entry |
| Planned → Draft | **Back to Draft** | Auditor | None | An audit trail entry |
| Planned → In Progress | **Start (Opening Meeting Held)** | Auditor | **Opening Meeting** filled; at least one checklist line | An audit trail entry; the team is now fixed |
| In Progress → Reporting | **Report** | Auditor | Every checklist line is scored | An audit trail entry; scores are now fixed |
| Reporting → Closed | **Sign and Close** | The lead auditor only | Each nonconformity finding has its NCR; **Conclusion** written; **Closing Meeting** filled | The *Approved* signature (when required); the audit is locked |
| Draft or Planned → Cancelled | **Cancel** | Auditor | None | The audit is locked |
| Closed → Reporting | **Reopen** | The group in **Who May Reopen** | Your signature with the meaning *Reopened* | The *Reopened* signature; the lock is lifted |

## 18.5 The audit team

ISO 19011 asks for auditors who are competent and objective. The app checks both for each member of the **Team** tab.

| Field | Meaning |
|---|---|
| **Member** | An internal user. A person can be in the team once: "A person is once in the audit team." |
| **Role** | *Lead auditor*, *Auditor* (the default), *Observer* or *Technical expert*. |
| **Independent** | Ticked when the member owns none of the audited **Processes** (the **Process Owner** on the process). Observers and technical experts are always independent. |
| **Qualified** | Ticked when the member has a valid auditor qualification (see below). |

**Lead Auditor** on the form shows the first team member with the role *Lead auditor*.

A member is **Qualified** when an auditor qualification (`Resources ▸ Auditor Qualifications`, Chapter 9)
exists for that user in the audit's company, and:

- its **Valid Until** is empty or not before the audit's **From** date (today when **From** is empty);
- its **Standards** is empty or includes the standard of the audit's **Standard**;
- for the role *Lead auditor*, its **Lead Auditor** box is ticked.

The **Planned** button refuses the audit when:

| Rule | Message |
|---|---|
| No team member is *Lead auditor* | "The audit team needs a lead auditor." |
| A member who is not an observer or technical expert owns an audited process | "These team members own an audited process and cannot audit it: *users*." |
| Internal audit: a lead auditor or auditor has no valid qualification | "No valid auditor qualification for *users* (Competence › Auditor Qualifications)." |

Observers and technical experts need no qualification. Supplier and certification audits do not check qualifications.

Once the audit is **In Progress**, the team cannot change: "The audit team is fixed once the audit has started."

> [!NOTE] In the demo database, Marc Demo owns the processes *[SAL] Sales and order handling* and *[PRD] Fabrication and
> welding*, and is qualified as an auditor (not a lead) for ISO 9001. Add him as *Auditor* to the sales audit to see the
> independence check refuse the plan.

## 18.6 Planning an audit

### Procedure: create and plan an audit

**Purpose.** Prepare an audit: scope, dates, team, checklist and timetable.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits`

**Before you begin.** You need the **Auditor** role. The lead auditor has an auditor qualification with **Lead Auditor**
ticked (Chapter 9).

**Steps**

1. Click **New**, or open a proposed audit.
2. Type the **Audit** title, for example *Process audit: purchasing*.
3. Choose the **Programme**, the **Party** and the **Type**.
4. Choose the **Standard**, then the **Checklist**.
5. For a supplier or certification audit, choose the **Supplier or Certification Body**.
6. Type the **From** and **To** dates.
7. Type the **Scope** and choose the **Processes**.
8. Optional: choose the **Criteria Clauses** to limit the audit to some clauses.
9. In the **Team** tab, click **Add a line**, choose the **Member** and the **Role** *Lead auditor*.
10. Add the other members the same way. Check that **Independent** and **Qualified** are ticked for the auditors.
11. In the **Plan** tab, type the timetable.
12. Save.
13. Click **Load Checklist** (see the next procedure).
14. Click **Planned**.

**Result.** The audit is **Planned**. **Start (Opening Meeting Held)**, **Back to Draft** and **Cancel** show in the header.

### Procedure: load the checklist

**Purpose.** Turn the chosen checklist into the audit's checklist lines.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit

**Before you begin.** The audit is **Draft** or **Planned** and has a **Checklist**. You need the **Auditor** role.

**Steps**

1. Click **Load Checklist**.

**Result.** The **Checklist** tab shows one line per question, in the checklist's order:

- When **Criteria Clauses** is empty, every question of the checklist is loaded.
- When **Criteria Clauses** is filled, only the questions of those clauses are loaded, plus one line for each criteria
  clause that has no question. That line's question is the clause's guidance, or its title.
- A clause that already has a line is not loaded again, so you can press the button again after adding criteria clauses.
- When the audit has exactly one process, every line gets that process.

You can also add lines by hand in the **Checklist** tab with **Add a line**, and fill **Process** and **Auditee** for each
line while you plan. The **Audit Plan** PDF lists the lines with their auditees (18.11).

> [!IMPORTANT] Before the audit starts, the **Score** and the question of a line cannot be changed: "Score the checklist
> while the audit is in progress." To change a loaded question before the start, delete the line and add a new one.

### Procedure: check a proposed audit

**Purpose.** Turn an audit proposed by the programme into a planned audit.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits`, filter **Proposed**

**Before you begin.** You need the **Auditor** role.

**Steps**

1. Open the proposed audit. The blue banner reminds you what to check.
2. Change the **From** date if needed, and type the **To** date.
3. Adapt the **Scope**.
4. Choose the **Checklist**.
5. Fill the **Team** tab.
6. Click **Load Checklist**.
7. Click **Planned**.

**Result.** The audit is **Planned** and the banner disappears. **Proposed by the Programme** stays ticked.

## 18.7 Starting the audit

### Procedure: hold the opening meeting and start

**Purpose.** Record the opening meeting and start the audit, so the checklist can be scored.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit

**Before you begin.** The audit is **Planned** and has checklist lines. You need the **Auditor** role.

**Steps**

1. Type the date and time in **Opening Meeting**.
2. Click **Start (Opening Meeting Held)**.

**Result.** The audit is **In Progress**. **Run Audit** and **Report** show in the header. The **Team** tab is read-only.

## 18.8 Running the audit

### The audit runner

**Run Audit** opens the runner, made for a computer, a tablet or a phone. It has two parts.

On the left (on top on a phone):

- **Checklist · N of M scored** and a progress bar for the whole audit;
- **All questions**, then each clause of the checklist with its number, title and *scored / total*. Click a clause to show
  only its questions; click it again, or **All questions**, to show them all;
- the number of lines scored **Compliant**, **Nonconformity** (in red when there are any), **Observation** and **Not
  applicable**.

On the right, one card per checklist line, with the question, the clause number, the process and the auditee. While the
audit is **In Progress** the card has:

- four score buttons in one row: **Compliant**, **Observation**, **Nonconformity** and **Not applicable**. One tap scores
  the line; the button of the current score is highlighted;
- a box for the evidence you saw. What you type is saved when you leave the box, and before a score button is pressed;
- the number of photos and files, and the link **Add evidence or a photo**;
- a **Finding opened** chip once the line has opened a finding.

When the audit is no longer in progress, the card shows the score instead of the buttons and the evidence box is
read-only.

The runner opens with the **Not Scored** filter, so a card leaves the screen once it is scored and the counts on the left
go up. Remove the filter to see every line; the **Nonconformities** filter shows the lines scored as nonconformities. The
runner also has a list view.

![FIG-18-05] caption: The audit runner: clauses and counts on the left, one card per question, scored with one tap | shoot: Screenshot the runner | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Process audit: sales and order handling ▸ Run Audit | capture: The checklist progress, the clause list with scored / total, the counts per score, and three cards with question, clause chip, the four score buttons, the evidence box and the Add evidence or a photo link | data: The demo sales audit, started in 18.7, with one line already scored Compliant

### The checklist line form

Tap the question on a card to open its line form full screen, or tap **Add evidence or a photo** to open it in a dialog
called **Evidence**. From the runner's list view, clicking a line opens the same form.

| Field | Meaning |
|---|---|
| Header buttons | **Compliant**, **Nonconformity**, **Observation**, **N/A**: score the line. Shown while the audit is **In Progress**. |
| Score status bar | **Not scored**, **Compliant**, **Nonconformity**, **Observation**. Click a step to score the line; this also works offline (18.9). Read-only unless the audit is **In Progress**. |
| **Audit** | Read-only. |
| **Clause** | The clause of the question. |
| **Process** | The process audited on this line. |
| **Auditee** | The person interviewed. |
| **What to Look For** | The question. |
| **Evidence Seen** | Records, interviews and observations: the objective evidence. |
| **Photos and Files** | Photos and files of the evidence. On a phone, the upload opens the camera. |
| Findings | Read-only: the finding the line opened, with **Reference**, **Grade**, **Finding** and **Nonconformity**. |

The scores are *Not scored*, *Compliant*, *Nonconformity*, *Observation* and *Not applicable* (the **N/A** button). Changes
to **Score**, **Evidence Seen** and **Auditee** are written to the audit trail (Chapter 22).

![FIG-18-06] caption: A checklist line with the score status bar, the evidence and a photo | shoot: Screenshot a line form | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Process audit: sales and order handling ▸ Run Audit ▸ a card | capture: The header buttons, the score status bar, Evidence Seen, Photos and Files with one photo, the findings list | data: A line of the demo sales audit scored Nonconformity, with an evidence note and a photo

### Procedure: score a checklist line

**Purpose.** Record what you found for one question.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit `▸ Run Audit`

**Before you begin.** The audit is **In Progress**. You need the **Auditor** role.

**Steps**

1. To show only the questions of one clause, click the clause on the left.
2. On the card, type what you saw in the evidence box.
3. For a photo, a file or the auditee, tap **Add evidence or a photo**, choose the **Auditee**, upload or take a photo
   under **Photos and Files**, and close the dialog.
4. Tap **Compliant**, **Observation**, **Nonconformity** or **Not applicable** on the card.

**Result.** The line is scored, leaves the runner (filter **Not Scored**) and the counts on the left go up. A
*Nonconformity* or *Observation* opens a finding at once (18.10). When a line is clearly compliant, one tap on
**Compliant** is enough.

> [!IMPORTANT] Type the evidence before you score a nonconformity or an observation. The finding copies the evidence note
> at the moment of scoring; a note typed later stays on the line only.

You can also score lines in the **Checklist** tab of the audit form, in the **Score** column.

## 18.9 Working offline on a phone

Odoo 20 keeps working when the connection drops (offline mode): the screens you opened online stay available, field edits
and saves are queued, and Odoo sends them when the connection is back. The runner is built for this.

| Works offline | Needs a connection |
|---|---|
| Opening a line form you opened online before | Opening the runner or a line form for the first time |
| Scoring with the score status bar: **Not scored**, **Compliant**, **Nonconformity**, **Observation** | The card buttons and the header buttons **Compliant**, **Nonconformity**, **Observation**, **N/A** (Odoo disables them offline) |
| Typing **Evidence Seen** and changing the **Auditee** on a line form | The evidence box on the card, and **Add evidence or a photo** |
| Saving (the save is queued) | Adding **Photos and Files** (Odoo needs the server to store a file) |
| | Scoring *Not applicable* (only the **N/A** button sets it) |

### Procedure: score the checklist without a connection

**Purpose.** Audit an area with no network, for example a cellar or a remote site.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit `▸ Run Audit`

**Before you begin.** The audit is **In Progress**. You need the **Auditor** role. You are still online.

**Steps**

1. Online, click **Run Audit**.
2. Remove the **Not Scored** filter, so every card is shown.
3. Tap the question of each card you will score, then go back to the runner. Odoo keeps these screens for offline use.
4. Go to the area without a connection. The buttons on the cards are now disabled.
5. Tap the question of a card to open its line form.
6. Type what you saw in **Evidence Seen**.
7. Click a step of the score status bar: **Compliant**, **Nonconformity** or **Observation**.
8. Save, and go back to the runner for the next question.
9. Back online, wait until Odoo has sent the queued changes.
10. Open each line that needs a photo, tap **Add evidence or a photo**, and upload it under **Photos and Files**.
11. Score the *Not applicable* lines with **N/A**.

**Result.** The scores and evidence notes reach the server when the connection returns. The findings of the lines scored
*Nonconformity* or *Observation* are created at that moment, exactly as when you score online.

> [!IMPORTANT] A line you did not open online cannot be opened offline. Open every line you will need before you lose the
> connection.

> [!WARNING] Queued changes live only in the browser of that phone until they are sent. Do not log out, clear the browser
> data or switch to another device before the phone has been online again.

## 18.10 Findings and nonconformities

A finding is a statement of what the audit found, graded. Nonconformity findings need a nonconformity report (NCR) before
the audit can close.

### How findings are created

- Scoring a line *Nonconformity* creates a finding with **Grade** *Minor nonconformity*.
- Scoring a line *Observation* creates a finding with **Grade** *Observation*.
- The finding takes the line's clause and process; **Finding** is the question and **Objective Evidence** is the line's
  evidence note.
- A line opens one finding only. Scoring it again does not change the finding or delete it: change its **Grade** by hand.
- You can also add findings by hand: from the **Findings** smart button, the **Findings** tab, or `Audits and Reviews ▸ Audit Findings`.

| Grade | Use | Needs an NCR |
|---|---|---|
| *Major nonconformity* | A requirement not met, with a system-wide or serious effect | Yes |
| *Minor nonconformity* | A requirement not met, isolated | Yes |
| *Observation* | Not a nonconformity yet; could become one | No |
| *Opportunity for improvement* | A way to do better | No |
| *Positive finding* | A strength worth keeping | No |

### The finding form

| Field | Meaning |
|---|---|
| **Raise Nonconformity** (header) | Shown for a major or minor nonconformity without an NCR. |
| **Reference** | *FND/year/number*. |
| **Audit** | The audit. Required. |
| **Grade** | See the table above. *Minor nonconformity* by default. |
| **Clause** | The clause not met. |
| **Process** | The process concerned. |
| **Checklist Line** | Read-only: the line that opened the finding. |
| **Nonconformity** | The NCR raised for it. |
| **Finding** | The requirement and what was not met. Required. |
| **Objective Evidence** | What the auditor saw. |

The `Audits and Reviews ▸ Audit Findings` list shows **Reference**, **Audit**, **Grade**, **Clause**, **Process**, **Finding** and
**Nonconformity**. Filters: **Nonconformities**, **Without NCR**; group by **Grade** or **Clause**. Changes to the grade,
clause, process, finding, evidence and NCR are written to the audit trail.

![FIG-18-07] caption: The findings of a closed audit: one minor nonconformity with its NCR, one observation | shoot: Screenshot the Findings tab | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Process audit: fabrication and welding ▸ Findings tab | capture: The two findings with grade badges, clause, statement and the NCR | data: Demo audit "Process audit: fabrication and welding" (preheat nonconformity, tagged frames observation)

![FIG-18-08] caption: A nonconformity finding before its NCR is raised | shoot: Screenshot a finding form | nav: ISO Compliance ▸ Audits and Reviews ▸ Audit Findings ▸ a minor nonconformity without NCR | capture: Raise Nonconformity in the header, Grade, Clause, Process, Checklist Line, Finding and Objective Evidence | data: A finding of the demo sales audit scored Nonconformity in 18.8

### Procedure: raise the NCR for a finding

**Purpose.** Put a nonconformity finding in the nonconformity register, where it is contained, analysed and corrected
(Chapters 11 and 12).

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit `▸ Findings` tab, or `Audits and Reviews ▸ Audit Findings ▸` the
finding

**Before you begin.** The finding is graded *Major nonconformity* or *Minor nonconformity* and has no NCR. You need the
**Auditor** role.

**Steps**

1. Check the **Grade**: change it to *Major nonconformity* if needed.
2. Click **Raise NCR** on the finding's row, or **Raise Nonconformity** on the finding form.

**Result.** A new nonconformity opens, linked in the finding's **Nonconformity** field:

| NCR field | Value |
|---|---|
| Title | *Audit* followed by the audit reference and the finding reference |
| **Source** | *Audit* |
| **Type** | *Management system* |
| **Severity** | *Major* or *Minor*, from the grade |
| **Process** | The finding's process |
| Description | The finding and its objective evidence |
| **Responsible** | The process owner; else the lead auditor; else you |
| **Related Document** | The audit |
| Clauses | The finding's clause |

> [!NOTE] Once the audit is closed, a finding can no longer change, except its **Nonconformity** link: "The audit is
> closed: its findings cannot change."

## 18.11 Reporting, closing and the PDFs

### Procedure: move to reporting

**Purpose.** End the fieldwork once every line is scored.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit

**Before you begin.** The audit is **In Progress** and every checklist line has a score. You need the **Auditor** role.

**Steps**

1. Click **Report**.

**Result.** The audit is **Reporting**. Scores can no longer change. **Sign and Close** and **Audit Report** show in the
header.

### Procedure: write the conclusion and sign the report

**Purpose.** Record the closing meeting and the conclusion, and sign the audit report as lead auditor.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit

**Before you begin.** The audit is **Reporting**. You are the audit's **Lead Auditor**. Every major or minor nonconformity
finding has its NCR (filter **Without NCR** in `Audits and Reviews ▸ Audit Findings`).

**Steps**

1. In the **Conclusion** tab, write whether the audited scope is conforming and effective, its strengths and weaknesses.
2. Type the date and time in **Closing Meeting**.
3. Save.
4. Click **Audit Report** and check the PDF.
5. Click **Sign and Close**. The **Sign** dialog opens.
6. Check **You Sign These Values**: **Reference**, **Audit**, **Scope**, **Conclusion**, **Compliance (%)** and
   **Findings**.
7. Type the **Reason**, for example *Audit report agreed at the closing meeting*.
8. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
9. Click **Sign**.

**Result.** The audit is **Closed** and locked. The **Signatures** smart button and **Signature** *Signature valid*
appear. The audit report PDF now carries the signature table.

![FIG-18-09] caption: The lead auditor signs the audit report | shoot: Screenshot the Sign dialog | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ an audit in Reporting ▸ Sign and Close | capture: Record, Meaning Approved, New Status Closed, You Sign These Values, Reason, Login and Password | data: The demo sales audit after scoring and raising its NCRs, signed by Mitchell Admin

The **Sign and Close** button checks, in this order:

| Rule | Message |
|---|---|
| You are the lead auditor | "Only the lead auditor *lead* signs the audit report." |
| Each nonconformity finding has an NCR | "Raise a nonconformity for each nonconformity finding: *findings*." |
| The conclusion is written | "Write the audit conclusion." |
| The closing meeting is recorded | "Record when the closing meeting took place." |

The dialog does not open when one of them fails, so nobody types a password for a step that would be refused. A wrong
password shows "Wrong login, password or code. Nothing was signed." and the dialog stays open; too many failures block
signing for a while (Chapter 22).

> [!NOTE] The signature is asked only when the meaning *Approved* is in **Signature Required For** in Settings (all
> meanings by default). Without it, **Sign and Close** closes the audit at once, after the same checks.

### What a closed audit allows

| Still possible | Not possible |
|---|---|
| Adding files in the **Evidence** tab | Changing any other field: "*record* is locked. Reopen it to change: *fields*" |
| Linking clauses in the **Clauses** tab | Changing, adding or deleting checklist lines: "The audit is closed: its checklist cannot change." |
| Linking a finding to its NCR | Changing findings: "The audit is closed: its findings cannot change." |
| Printing the plan and the report | Deleting the audit: "Locked records cannot be deleted." |

> [!WARNING] A signature covers the values shown in the Sign dialog. If they change after a reopen, the signature shows
> as *Signature broken* until the lead auditor signs again. Reopen only to correct a real error; the reopen itself is
> signed and kept in the audit trail.

### Procedure: reopen a closed audit

**Purpose.** Correct a closed audit, for example a conclusion that missed a finding.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits ▸` the audit

**Before you begin.** The audit is **Closed**. You belong to the group in **Who May Reopen** (*Administrator* by default):
otherwise "You are not allowed to reopen records."

**Steps**

1. Click **Reopen**. The **Sign** dialog opens with the meaning *Reopened*.
2. Type the **Reason**.
3. Type your **Login** and **Password**.
4. Click **Sign**.

**Result.** The audit is back in **Reporting** and editable. The lead auditor corrects it and clicks **Sign and Close**
again.

### The audit plan and audit report PDFs

| PDF | Button | Content |
|---|---|---|
| **Audit Plan** (*Audit plan - AUD/…*) | **Audit Plan**, any status | The number of checklist questions, processes audited, team members and independent auditors; type and party, dates, standard, lead auditor, processes, criteria (the criteria clauses, else the checklist); **1 Scope**; **2 Audit team** with role, **Independent** (*Yes* or *NO*) and **Qualified**; **3 Timetable** from the **Plan** tab; **4 Checklist** with clause, question, process and auditee; the sign-off block (empty boxes until the audit report is signed) |
| **Audit Report** (*Audit report - AUD/…*) | **Audit Report**, in **Reporting** or **Closed** | Status; compliance (% of the number of questions), questions scored, compliant, observations, nonconformities and findings raised; type and party, standard, opening and closing meetings, team; **1 Scope**; **2 Conclusion**; **3 Findings**, majors first, with clause, evidence and their NCR; **4 Checklist results** with score and evidence seen; the sign-off block with the signatures |

Both are also in the **Print** menu of the audit list and form. Send the plan to the auditees before the opening meeting.

![FIG-18-10] caption: The audit plan sent to the auditees | shoot: Screenshot the first page of the Audit Plan PDF | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Process audit: fabrication and welding ▸ Audit Plan | capture: The header table, the team with Independent and Qualified, the timetable and the start of the checklist | data: Demo audit "Process audit: fabrication and welding"

![FIG-18-11] caption: The signed audit report | shoot: Screenshot the Audit Report PDF | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Process audit: fabrication and welding ▸ Audit Report | capture: Compliance, meetings, conclusion, the findings table with the NCR, the checklist results and the signature table | data: Demo audit "Process audit: fabrication and welding" (50 % compliant: 2 of 4 lines, signed by Mitchell Admin)

## 18.12 Cancelling, archiving and deleting

| Action | When | How |
|---|---|---|
| Cancel | **Draft** or **Planned** | **Cancel**. A cancelled audit is locked. |
| Back to draft | **Planned** | **Back to Draft**, for example to change the team after the plan was sent. |
| Archive | Not locked (not **Closed** or **Cancelled**) | **Action ▸ Archive** |
| Delete | **Draft** only, Manager role | **Action ▸ Delete**. Otherwise: "Only records still in their first status can be deleted. Archive the others instead." |

## 18.13 Rules and messages

| Message | Cause |
|---|---|
| "Choose the standards the programme covers." | **Activate** on a programme without **Standards** |
| "Give the audit a scope and a start date." | **Planned** without **Scope** or **From** |
| "The audit team needs a lead auditor." | **Planned** without a *Lead auditor* in the team |
| "These team members own an audited process and cannot audit it: *users*." | A lead auditor or auditor owns one of the **Processes** |
| "No valid auditor qualification for *users* (Competence › Auditor Qualifications)." | Internal audit: a lead auditor or auditor without a valid qualification for the standard and date |
| "A person is once in the audit team." | The same member added twice |
| "The audit team is fixed once the audit has started." | Changing the team after **Start (Opening Meeting Held)** |
| "Load the checklist before the audit starts." | **Load Checklist** after the start (only reachable through automation or the API) |
| "Record when the opening meeting took place." | **Start (Opening Meeting Held)** without **Opening Meeting** |
| "Load the checklist or add the questions first." | **Start (Opening Meeting Held)** without checklist lines |
| "Score the checklist while the audit is in progress." | Changing a score, question or clause while the audit is not **In Progress** |
| "*count* checklist lines are not scored yet." | **Report** with unscored lines |
| "Only the lead auditor *lead* signs the audit report." | **Sign and Close** by someone else |
| "Raise a nonconformity for each nonconformity finding: *findings*." | **Sign and Close** with a major or minor finding without NCR |
| "Write the audit conclusion." | **Sign and Close** with an empty **Conclusion** |
| "Record when the closing meeting took place." | **Sign and Close** without **Closing Meeting** |
| "Only nonconformity findings become nonconformities." | Raising an NCR for another grade (the button is hidden; through the API) |
| "The audit is closed: its checklist cannot change." | Editing lines of a closed or cancelled audit |
| "The audit is closed: its findings cannot change." | Editing findings of a closed or cancelled audit, other than the NCR link |
| "*record* cannot go from *from* to *to*." | A status change the life cycle does not allow (import, API) |

## 18.14 Connections

- With the Gantt connection (Enterprise), `Audits and Reviews ▸ Audit Schedule` shows the audits on a Gantt chart by programme; moving a
  bar moves the audit's dates. See Chapter 24.
- With the Planning connection (Enterprise), the audit form gets **Plan in Planning**, which books shifts for the team
  over the audit's days, and a **Shifts** smart button. See Chapter 24.
- The dashboard shows the next certification audit and the audit findings without a nonconformity (Chapter 19); the evidence pack includes the audit reports (Chapter 21); the weekly
  digest counts the audits planned or in progress (Chapter 28).

# 19 KPIs, dashboard and reports

ISO 9001 clause 9.1 asks you to decide what you monitor and measure, how and when, and to analyse and evaluate the
results. ISO 14001 and ISO 45001 ask the same in their clause 9.1.1. ISO Compliance answers with four tools: a dashboard
of live figures, KPIs measured from your Odoo records, KPI snapshots that freeze the values for the record, and a
**Reporting** menu of analyses. This chapter describes all four, and the **Exports** list where long exports wait for you.

## 19.1 The dashboard

`ISO Compliance ▸ Dashboard` opens the **ISO Dashboard**. It shows how ready you are for certification, what needs
someone now, and the trends behind it, in seven sections. Almost every figure, bar, dot and table row is a link: click it
and a list opens with exactly the records that were counted. The figures are counted as you, for the companies selected in
Odoo's company switcher, so you see only what your role lets you read. A section, a figure or a chart your role may not
read is left out.

### How the page is laid out

On the left, a side menu titled **ISO Assurance** lists the sections. On the right, the selected section fills the page,
under a header with its title, a short question it answers, the period buttons and **Export**.

| Part | What it does |
|---|---|
| Side menu | The sections, in three groups: **Overview**; **Operations** (Problem Control, Customer Response, Supplier Quality, Production & Delivery); **Assurance** (Risk, Safety & Obligations; People, Documents & Instruments). Click a section to show it. At the bottom, the period shown. |
| Number on a menu line | How many rows wait in that section's table: **Problem Control** the actions at risk, **Supplier Quality** the suppliers to review (both red), **People, Documents & Instruments** the instruments out of tolerance (amber). At most 12. |
| **Collapse the menu** | The panel button next to **ISO Assurance** folds the menu to icons; click it again to open it. Your browser remembers the choice. On a narrow screen the menu is icons only by itself; on a phone it is hidden and the menu button **Open the menu** at the top left slides it in (click outside it to close it). |
| Header | On **Overview**, a greeting with your first name (*Good morning, Mitchell*); on the other sections, the group name. Then the section title and its question. |
| Period buttons | **Today**, **Week**, **Month**, **Quarter**, **Year**, **All time** and **Custom** (next table). The chip next to them shows the dates of the period, for example *Oct 27 – Nov 25*. |
| **Export** | Downloads the figures of the section you are on as a CSV file (next section). |

| Section | The question it answers | Shown |
|---|---|---|
| **Overview** | Where your management system stands today | Always |
| **Problem Control** | Are problems contained fast and fixed for good? | Always |
| **Customer Response** | Do customers hear back on time, and are they satisfied? | When you may read complaints (not to the **Reader** role) |
| **Supplier Quality** (title **Supplier Quality & Risk**) | Which suppliers to keep ordering from, and which to review first | Always |
| **Production & Delivery** | How many defects leave the plant, and where they come from | When Inventory is installed and you may read its stock moves |
| **Risk, Safety & Obligations** | Are risks, people's safety and legal duties under control? | Always |
| **People, Documents & Instruments** | Are people qualified, documents read and instruments trusted? | Always |

Money figures (cost of quality, failure cost, the cost column of **Actions at risk**) are shown only to the **Manager**,
**Administrator** and **Top Management** roles. Figures that need another Odoo app (Sales, Purchase, Inventory,
Manufacturing, Maintenance, Products, Surveys) appear only when its connection is installed; without it the dashboard
shows a simpler figure instead, never an invented one.

### Periods and comparisons

The dashboard opens on **Month**. The period sets the figures "of the period", the comparison with the period before, and
the trend periods of the charts. Open counts (overdue actions, open complaints, Needs attention) are always today's.

| Button | The period | Trend periods in the charts |
|---|---|---|
| **Today** | Today | The last 12 days |
| **Week** | The last 7 days, up to today | The last 12 weeks |
| **Month** | The last 30 days, up to today | The last 12 periods of 30 days |
| **Quarter** | The last 91 days, up to today | The last 8 quarters |
| **Year** | The last 365 days, up to today | The last 5 years |
| **All time** | From the first dated ISO record (nonconformity, complaint, cost record, corrective action or audit) up to today | The whole history cut into 8 equal parts |
| **Custom** | The dates you choose in **From** and **to**, then **Apply** | 8 periods of the same length |

A key figure that is measured per period shows its change against the period of the same length just before: for
example *▲ 12.0% vs last month*, or *vs yesterday* for **Today**. Percentages move in points (*▼ 3.5 pts*). The change
is green when it is better, red when it is worse and grey (■) when it is flat. **All time** has nothing before it, so it
shows no change.

### Statuses and colours

Most figures carry a status chip, worked out from fixed warning lines that are built into the app (they are listed in
the tables below and drawn as dashed lines on several charts):

| Chip | Meaning |
|---|---|
| **On track** (green) | Better than the warning line |
| **Watch** (amber) | Past the warning line |
| **Act now** (red) | Past the action line. In the Overview strip the figure itself turns red. |
| **No data** (grey) | No value yet. A figure that has no warning line (for example **Complaints received**) shows its value without a chip. |

The promises used on the **Customer Response** charts (hours to acknowledge, days to answer) and the minimum supplier
score come from Settings (Chapter 4). The colours of the page are set in **Dashboard Colours** (section 4.11). The status
colours green, amber and red never change with the palette.

### Overview

**Quick actions.** At the top, up to four buttons open a new form: **Report a nonconformity**, **Plan an audit**,
**Record a calibration** and **Log a complaint**. Each shows only when your role may create that record. Under them,
ISO managers may see the **Get started** card (*The get-started checklist* below).

**Headline strip.** Up to four figures; click one to open its records.

| Figure | What it counts | Watch / Act now | Opens |
|---|---|---|---|
| **Clause readiness** | Readiness of the clauses of the current editions: ready counts in full, partly ready counts half. Not-applicable clauses are left out. | Below 85 % / 70 % or less | **Clauses still to close** (partly ready and gaps) |
| **Gaps to close per week** | Clauses still partly ready or a gap, plus open major and critical nonconformities, divided by the weeks left until the next certification audit. Without a planned audit the line reads *No certification audit planned*. | From 3 / from 6 a week | **Clauses still to close** |
| **Cost of poor quality** | Internal and external failure cost of the period as a share of confirmed sales. Without the Sales connection the figure is **Failure cost**, the amount itself, with no status. Manager, Administrator and Top Management only. | From 2 % / from 4 % | **Failure costs** |
| **Corrective actions overdue** | The share of open corrective actions that are Planned or In Progress and past their **Due Date**. Left out when your role may not read corrective actions. | From 10 % / from 20 % | **Overdue actions** |

**Standards.** One card per standard the company runs, with its edition name, its readiness in %, a status chip, *n ready
· n partly · n gaps* and a bar in green, amber and red. Click a card to open that standard's readiness lines (Chapter 5).
**Plan an audit** next to the heading opens a new audit. With no standard yet, the card reads *No standard set up yet.
Add one under Configuration › Standards We Run.*

**Readiness by chapter.** The readiness of each chapter of the standard (4 Context, 5 Leadership, and so on), with the
score in % above it.

| Control | What it does |
|---|---|
| Standard list | **All standards**, or one standard |
| **Chart** | Stacked bars per chapter: ready, partly and gap. Click a bar to open the clauses of that chapter that are not ready yet. |
| **Table** | The same as a table: **Chapter**, **Ready**, **Partly**, **Gap** and **Readiness** with a status chip. Click a row to open the clauses not ready yet. |

The chart opens each time you open the dashboard; the choice of standard and of chart or table is not kept.

**Next certification audit.** The next third-party (certification) audit that is still a draft or planned and starts
today or later. The card shows its title, the certification body, the number of auditors and of days on site, a ring
with the readiness of its standard, the **Opening meeting** date with *in n days*, and *n of n clauses ready for this
standard* with a bar. Click it to open the audit. Without one it reads *No certification audit planned.*

**Cost of quality.** Manager, Administrator and Top Management only. The total of the period, the **Failure share**
(internal and external failure as a share of the total), **Per 1,000 of sales** (with the Sales connection) and the
change against the period before (green when the cost went down). A bar and a legend split the total into Prevention,
Appraisal, Internal failure and External failure; click a part or a legend line to open those cost records.

**Nonconformities raised and closed.** Per trend period, a bar of nonconformities raised (by **Detected On**) and a bar
of those closed, with a dashed line for the open backlog at the end of each period. **All** or **Major & critical**
switches the chart. Click a bar to open those nonconformities. A nonconformity counts as closed on the day its status
changed to **Closed** in the audit trail.

**Needs attention.** What is late or due now, worst first, with a coloured dot and a count. The line under the title
reads *n to act on now · n to watch*. With one record, its name shows under the line; otherwise *n records*. Click a line
to open its records. When nothing is late or due it reads *Nothing late or due. Well done.*

| Line | Dot | Counts |
|---|---|---|
| **Major problems not contained yet** | Red | Major and critical nonconformities still in draft without verified containment |
| **Supplier answers late** | Red | Supplier action requests sent and past their answer date |
| **Instruments out of tolerance** | Red | Instruments in the out-of-tolerance state |
| **Corrective actions overdue** | Red | Planned or In Progress actions past their **Due Date** |
| **Complaints acknowledged late** | Amber | Open complaints that missed the acknowledgement deadline |
| **Effectiveness checks due** | Amber | Implemented actions whose check date is today or earlier, or has no date |
| **Supplier certificates expiring or expired** | Amber | Supplier certificates expiring soon or expired |
| **Calibrations overdue** | Amber | Instruments overdue for calibration, except those out of service |
| **Audit findings without a nonconformity** | Blue | Major and minor findings not raised as a nonconformity yet |
| **Legal duties due for evaluation** | Blue | Active compliance obligations due for evaluation |

Lines you may not read are left out.

![FIG-19-01] caption: The Overview of the ISO dashboard | shoot: Screenshot the dashboard, scrolled to the top | nav: ISO Compliance ▸ Dashboard | capture: The side menu with its three groups, the greeting, the period buttons with Month selected, Export, the four quick-action buttons, the headline strip and the Standards cards | data: claude_iso20_manual, demo company, logged in as Mitchell Admin, period Month

![FIG-19-02] caption: Readiness by chapter, the next certification audit, cost of quality and Needs attention | shoot: Screenshot the lower part of the Overview | nav: ISO Compliance ▸ Dashboard ▸ scroll down | capture: Readiness by chapter (Chart) with All standards, the Next certification audit card, the Cost of quality card, Nonconformities raised and closed, and Needs attention with its coloured dots | data: claude_iso20_manual, demo company, logged in as Mitchell Admin, period Month

### Problem Control, Customer Response and the other sections

The six other sections have the same form: a row of key figure cards, then charts, then (in three sections) a table of
the records to act on. Each key figure card shows its title and what it measures, a status icon, the value, the change
against the period before (or *This period*), a small line of the last 8 trend periods when the figure is measured per
period, where the figure comes from (*From nonconformities*, *From complaints*…) and the status chip. Click a card to
open its records. Click a bar, a dot or a row of a chart to open the records behind it. A chart with nothing to show
reads *Nothing to show for this period.*

**Problem Control**

| Figure | What it measures | Watch / Act now |
|---|---|---|
| **Corrective actions overdue** | Open actions past their due date, as a share of open actions | From 10 % / from 20 % |
| **Days to contain** | Median days from detection to verified containment, major and critical nonconformities raised in the period | From 2 / from 5 days |
| **Problems that came back** | Share of the nonconformities raised in the period that are a recurrence (*Repeats within n days*, the recurrence window in Settings) | From 10 % / from 20 % |
| **Actions that worked** | Share of the effectiveness checks done in the period that found the action effective (failed checks count too, also when the action was planned again) | Below 80 % / 60 % or less |
| **Actions older than 90 days** | Share of open actions created more than 90 days ago | From 10 % / from 25 % |
| **Failure cost per problem** | Internal and external failure cost divided by the nonconformities raised. Cost roles only. | From 2,000 / from 3,000 (company currency) |

The four action figures are left out when your role may not read corrective actions.

| Chart or table | What it shows |
|---|---|
| **Nonconformities by severity** | Nonconformities raised per trend period, stacked minor, major (amber) and critical (red), with the 6-period average as a line |
| **Days to contain, by process** | The median days to contain per process, coloured by status, with the Watch and Act now lines |
| **Open actions by age** | Open corrective actions in four groups: 0–30, 31–60, 61–90 and over 90 days |
| **Actions at risk** | Up to 12 actions, the longest late first: **Action**, **Problem** (the nonconformity and its severity), **Owner**, **Days**, **Cost** (cost roles: the cost of the nonconformity) and **Why it is here**: *Not effective: a new action is needed*, *Failed its effectiveness check n times*, *n days past its due date*, *Effectiveness check due n days ago* or *The same problem came back*. Click a row or **Open** to open the action. |

![FIG-19-09] caption: Problem Control: key figures, charts and the actions at risk | shoot: Screenshot the Problem Control section | nav: ISO Compliance ▸ Dashboard ▸ side menu ▸ Problem Control | capture: The key figure cards with their status chips and small trend lines, Nonconformities by severity, Days to contain by process, Open actions by age and the Actions at risk table with the red number on the menu line | data: claude_iso20_manual, demo company, logged in as Mitchell Admin, period Quarter

**Customer Response**

| Figure | What it measures | Watch / Act now |
|---|---|---|
| **Acknowledged on time** | Complaints of the period acknowledged within the promise (*Within n hours*, from Settings) | Below 95 % / 85 % or less |
| **Answered on time** | Complaints of the period answered within the promise (*Within n days*) | Below 90 % / 75 % or less |
| **Complaints per 100 orders** | Complaints linked to a confirmed sales order, per 100 confirmed orders (Sales connection). Without it: **Complaints received** in the period, with no status. | From 2.0 / from 2.5 |
| **Satisfaction after closing** | Average customer score of the complaints closed in the period, 0–100: the closing survey's score (Surveys connection), otherwise the customer's **Rating** on the complaint (1 to 5 stars × 20) | Below 80 / 65 or less |
| **Complaints we caused** | Justified complaints as a share of those answered or closed | From 60 % / from 75 % |

| Chart | What it shows |
|---|---|
| **Complaints per 100 orders, by product** | Per product category, over the trend periods, with the average as a line (Sales and Products connections). Without them: **Complaints by process**, the number per process. |
| **Time to acknowledge and answer** | Average hours to acknowledge and days to answer per trend period, with the two promises from Settings as dashed lines. Not clickable. |
| **Does answering fast keep customers happy?** | One dot per answered complaint: days to answer against the customer's score (survey score, otherwise the rating). Click a dot to open that complaint. |
| **All complaints** | The button **Open complaints (n)** opens Odoo's list of open complaints, with its filters and grouping. |

**Supplier Quality & Risk**

| Figure | What it measures | Watch / Act now |
|---|---|---|
| **Supplier defects** | Parts affected in supplier nonconformities per million parts received (Inventory). Without it: **Supplier nonconformities** raised in the period, with no status. | From 500 / from 2,000 PPM |
| **On-time delivery** | Suppliers' on-time rate, weighted by purchase value of the period (Purchase and Inventory) | Below 95 % / 90 % or less |
| **Purchase value at risk** | Open purchase orders with suppliers that need review; the line under it gives the share of purchasing. The status follows that share. Without Purchase: **Suppliers to review**, the number, with no status. | From 1 % / from 5 % of purchasing |
| **Supplier answers overdue** | Supplier action requests past the answer time, as a share of those sent | From 10 % / from 25 % |
| **Top 3 suppliers' share** | The three suppliers with the most defects, as a share of all supplier defects of the period | From 50 % / from 70 % |

| Chart or table | What it shows |
|---|---|
| **Defects by supplier** | Parts per million per supplier, worst first, with the Watch and Act now lines (Inventory); otherwise the number of nonconformities per supplier |
| **Score against on-time delivery** | One bubble per scored supplier: on time from its receipts (Inventory), otherwise the delivery score of its last evaluation; sized by what you buy from them (Purchase); with lines at 95 % on time and at the minimum score from Settings |
| **Why purchase value is at risk** | Open order value per reason (Purchase); otherwise **Why suppliers need review**, the number of suppliers per reason |
| **Suppliers to review before the next order** | Up to 12 suppliers: **Supplier**, **Open orders** (Purchase), **Score**, **Days** and **Why it is here**: not approved (*Status: …*), score below the minimum, certificate expired or answer overdue |

**Production & Delivery** (Inventory)

| Figure | What it measures | Watch / Act now |
|---|---|---|
| **Defects per 1,000 shipped** | Parts affected in nonconformities per 1,000 units delivered, compared with the period before. Nonconformities of goods received from suppliers are left out (they are in **Supplier Quality**). | From 3.5 / from 5 |
| **Orders with a defect** | Share of finished production orders with a nonconformity (Manufacturing) | From 5 % / from 10 % |
| **Value on hold** | Value of the stock in the quarantine locations, with the number of units | From 10,000 / from 50,000 |
| **Scrap & rework per 1,000** | Failure cost per 1,000 units shipped. Cost roles only. | From 400 / from 600 |

| Chart | What it shows |
|---|---|
| **Defects per 1,000 units shipped** | Per trend period, with the 6-period average and the Watch and Act now lines |
| **Where defects come from** | Nonconformities per product (Products connection), most first, with the running share and an 80 % line |
| **What happened to the bad parts** | Dispositions carried out per trend period: Rework (rework, repair, regrade), Scrap, Use as is (use as is, concession) and Return to supplier |

**Risk, Safety & Obligations**

| Figure | What it measures | Watch / Act now |
|---|---|---|
| **Risks above appetite** | Share of open risks that are high or critical now | From 10 % / from 20 % |
| **Risk taken out by treatment** | Average fall from inherent to residual score | Below 30 % / 15 % or less |
| **Near misses per injury** | Near misses against first aid and lost-time injuries over the last 3 trend periods; higher is better | Below 10 / 3 or less |
| **Lost-time injury rate** | Lost-time injuries per million hours worked. The hours are estimated: people × the company's hours per day × working days. | From 2 / from 4 |
| **Legal duties overdue** | Share of active obligations whose evaluation is past due | From 5 % / from 15 % |

| Chart | What it shows |
|---|---|
| **How much treatment takes out of each risk** | The 8 open risks with the highest inherent score: a red dot before treatment, a green dot after |
| **Incidents by type** | Per trend period: near miss; first aid (with medical treatment); lost time (with ill health, dangerous occurrences and fatalities) |
| **Legal and other obligations** | Active obligations by the result of their latest evaluation (Compliant, Partly compliant, Not compliant, Not evaluated yet) and **Evaluation overdue** |

**People, Documents & Instruments**

| Figure | What it measures | Watch / Act now |
|---|---|---|
| **Competence coverage** | Required skills held, from the competence matrix (User role and above) | Below 90 % / 80 % or less |
| **Qualifications expiring** | Qualifications that expire in the next 60 days | From 5 / from 12 |
| **Read and understood** | Reading confirmations done on effective document versions | Below 90 % / 75 % or less |
| **Instruments you can trust** | Instruments in service, in tolerance and not overdue, out of those in service or out of tolerance | Below 98 % / 95 % or less |
| **Calibrations due, no request** | Instruments due in the next 14 days without an open maintenance request (Maintenance connection) | From 10 % / from 30 % |

| Chart or table | What it shows |
|---|---|
| **Competence coverage by role** | Skills held per role, with the 90 % line |
| **Read and understood, by document type** | Confirmations done per document type |
| **Calibrations due in the next 8 weeks** | Instruments coming due, week by week (overdue ones in the first week); with Maintenance, split into **Request open** and **No request yet** |
| **Instruments out of tolerance** | Open out-of-tolerance assessments: **Instrument**, **Found** (the error found and the limit), **Lots measured**, **Open for** and *Decision on the product open for n days* |

### Export, refresh and messages

**Export** downloads a CSV file named after the section and the period, for example
*iso-dashboard-overview-2026-10-27-2026-11-25.csv*. It has one line per figure: **Section**, **Measure**, **Value**,
**Before** (the period before) and **Status**. On **Overview** it holds the headline strip; elsewhere the key figures.

The dashboard counts afresh each time it loads: when you open it, and when you click a period button. Moving between
sections does not count again. To see a change you have just made, click the selected period button again or reload the
page.

| Message | When |
|---|---|
| *Nothing to show here with your access rights.* | The section is not available to your role |
| *Nothing to show for this period.* | A chart has no records in the period |
| *No clause assessed yet.* | Readiness by chapter has no clause with a readiness yet |
| *The dashboard could not load. Reload the page to try again.* | The figures could not be fetched, for example when the connection dropped |

### The get-started checklist

ISO managers (the **Manager** and **Administrator** roles) see a **Get started** card on the Overview until the selected
company is set up. It reads *Get started: n of 6 steps done*, with a progress bar and six steps; each step is a link to
the screen where you do it, and a step done is struck through.

| Step | Done when | Opens |
|---|---|---|
| **Choose your standards and editions** | The company runs at least one standard | Standards We Run (Chapter 5) |
| **Write the scope of each standard** | Every standard has its scope statement | Standards We Run |
| **Invite the process owners** | At least two active ISO users work in the company | Users |
| **Map your processes (or load the template)** | The company has at least three processes | Processes (Chapter 6) |
| **Import your documents** | The company has at least one controlled document | Documents (Chapter 8) |
| **Plan the first audit programme** | The company has an audit programme | Audit Programmes (Chapter 18) |

The card leaves the dashboard by itself when all six steps are done, or when you click **Hide**.

> [!NOTE] **Hide** is for the whole company and there is no button to bring the card back. The demo database already
> meets all six steps, so the card does not show there; to see it, switch to a company with no ISO records.

![FIG-19-03] caption: The get-started checklist for a new company | shoot: Screenshot the Get started card | nav: ISO Compliance ▸ Dashboard | capture: The title with the count of steps done, the progress bar, the six steps, the Load the template button and Hide | data: claude_iso20_manual, a second company with no ISO records, logged in as Mitchell Admin

### Procedure: read the dashboard and open the records behind a figure

**Purpose.** See what needs attention and go straight to the records.

**Navigation.** `ISO Compliance ▸ Dashboard`

**Before you begin.** Any ISO role. You see only the sections, figures and records your role lets you read (Chapter 2).

**Steps**

1. Open the dashboard. It shows **Overview** for the period **Month**.
2. Click **Quarter** or **Year** to count over a longer time. For your own dates, click **Custom**, choose **From** and
   **to**, and click **Apply**.
3. Read the headline strip and **Needs attention**. A red figure or a red dot needs action now.
4. Click a figure, a standard card, a bar, a table row or a line of **Needs attention**, for example
   **Corrective actions overdue**. A list opens with exactly the records counted.
5. Work on the records in the list.
6. Click **ISO Dashboard** in the breadcrumb to go back. The dashboard opens again on **Overview** for **Month**.
7. In the side menu, click a section, for example **Problem Control**, and click a row of **Actions at risk** to open
   that action.
8. In **Readiness by chapter**, choose a standard and click **Table** to read the chapters as a table.
9. To keep the figures of a section, click **Export**.

**Result.** You see the figures for the chosen period and the records behind each one.

### Procedure: work through the get-started checklist

**Purpose.** Set up a new company step by step.

**Navigation.** `ISO Compliance ▸ Dashboard`

**Before you begin.** You are an ISO **Manager** or **Administrator**, and the new company is selected in the company
switcher.

**Steps**

1. In the **Get started** card, click the first step that is not struck through.
2. Do the step on the screen that opens, then go back to the dashboard.
3. On **Map your processes (or load the template)**, click **Load the template** to create a typical process map
   instead of entering processes by hand.
4. Repeat for each step.
5. To remove the card before all steps are done, click **Hide**.

**Result.** Each finished step is struck through and the count goes up. **Load the template** creates nine processes:
MGT Management and planning, SAL Sales and customer service, DES Design and development, PRD Production or service
delivery, QC Inspection and testing, PUR Purchasing and suppliers, HRM People and competence, MNT Maintenance and
infrastructure, and IMP Audits, nonconformities and improvement. A code that already exists is skipped.

If someone without the **Manager** role reaches **Hide** or **Load the template** another way, the app refuses:

> Only ISO managers set up the management system.

### The weekly digest

Once a week the scheduled action **ISO: Weekly Digest** emails each company's ISO managers who have an email address
(active internal users with the **Manager** role in that company). The subject is *ISO weekly digest: company*. Under
*What needs attention this week* the email lists open nonconformities, effectiveness checks due, complaints acknowledged
late and still open, instruments overdue for calibration, supplier answers overdue, and audits planned or in progress.
It also lists the KPIs of the company's latest snapshot, with the snapshot's period, each KPI's value and *on target* or
*off target (target n)*. The digest counts the whole company, not just the records one manager may read, and it does not
use the dashboard's figures.

----

## 19.2 KPIs

A KPI turns Odoo records into one number per period: for example the number of nonconformities raised this month, or the
percentage of complaints acknowledged in time. You define it once. The app measures it live on screen and freezes it in
snapshots (section 19.3). This serves ISO 9001 clause 9.1.1 (what to measure, when, and how to evaluate it) and clause
6.2 (objectives measured by a KPI, Chapter 7).

Open `ISO Compliance ▸ Audits and Reviews ▸ KPIs`. The list shows **Code**, **KPI**, **Records**, **Measure**, **Period**,
**Target**, **Unit** and **Approved By**. The handle on the left sets
the order in snapshots.

### What the KPI form holds

| Field | Meaning |
|---|---|
| **Code** | A short, stable key, for example *NCR_RAISED*. Snapshots store values under this key. Required, unique per company. |
| **KPI** | The name, for example *Nonconformities raised*. Required, translatable. |
| *What It Measures* | |
| **Records** | The kind of record counted, for example *Nonconformity*. You can choose only the models in the company's **KPI Models** list (section 19.2.4). Required. |
| **Dated By** | The date field that decides the period a record falls in, for example **Detected On**. Only stored date and date-time fields of the chosen model. Required. |
| **Measure** | **Count**, **Sum of a field**, **Average of a field** or **Percentage meeting a condition**. |
| **Field** | The number field to sum or average. Shown only for **Sum of a field** and **Average of a field**. Only stored whole-number, decimal and money fields. |
| *Target* | |
| **Period** | **Month**, **Quarter** or **Year**: the period the KPI is measured over. |
| **Direction** | **Higher is better** or **Lower is better**. |
| **Target** | The value to reach. Changes are tracked in the chatter. |
| **Unit** | Shown after the value, for example *%*. |
| **Process** | The process the KPI belongs to. |
| **Owner** | The person responsible for the KPI. Internal users only. |
| **Approved By** | The ISO manager who approved the definition. Read-only. |
| **Approved On** | When. Shown once the KPI is approved. |
| **Company** | Shown with several companies. |
| **Which Records** | A filter, edited with Odoo's domain editor: only the records that match are counted. Empty counts all. |
| **Condition** | For **Percentage meeting a condition** only: the records, among those above, that count as meeting it. |
| *Description* | Free text below the fields: what the number tells, and what to do when it is off target. |

When the KPI is not approved, a yellow bar at the top of the sheet reads: *Not approved: snapshots and objective
measurements skip it until an ISO manager approves it.*

The header has two buttons:

| Button | Who sees it | What it does |
|---|---|---|
| **Approve** | ISO **Manager** and above, while the KPI is not approved | Records you as **Approved By**, with the time |
| **Records This Period** | Everyone | Opens the records counted in the KPI's current period |

![FIG-19-04] caption: A KPI form: what it measures and its target | shoot: Screenshot the KPI form | nav: ISO Compliance ▸ Audits and Reviews ▸ KPIs ▸ Complaints acknowledged in time | capture: The Approve and Records This Period buttons, What It Measures, Target, Which Records and Condition | data: Demo KPI CMP_ON_TIME, approved by Mitchell Admin

### How a value is worked out

1. The app takes the records of **Records** whose **Dated By** date falls in the KPI's period: the month, quarter or
   year that contains today (on screen) or the snapshot day (in a snapshot). A date-time field counts the whole last day.
2. It keeps the records that match **Which Records**. If the model has a company, it keeps only the KPI's company.
3. It applies the **Measure**:

| Measure | Value |
|---|---|
| **Count** | The number of records |
| **Sum of a field** | The total of **Field**, rounded to two decimals |
| **Average of a field** | The average of **Field**, rounded to two decimals |
| **Percentage meeting a condition** | 100 × records that also match **Condition** ÷ all records, one decimal; 0 when there are no records |

A KPI is **on target** when the value is at least the target (**Higher is better**) or at most the target (**Lower is
better**).

Who the records are counted for matters:

| Where | Counted as |
|---|---|
| **Records This Period** | You: only the records you may read. |
| Snapshots and objective measurements | The ISO manager who approved the KPI, so the number does not depend on who looks |

In **Which Records** and **Condition** you may use `uid` (your user ID), `user`, `company_id` and `company_ids`.

### The starting KPIs

Every company gets eight KPIs when the app is installed or the company is created. They are not approved: an ISO
manager reviews and approves each one before snapshots use it.

| Code | KPI | Records, dated by | Measure | Direction, target, period |
|---|---|---|---|---|
| NCR_RAISED | Nonconformities raised | Nonconformity, **Detected On** | Count | Lower, 5, month |
| NCR_REPEAT | Repeat nonconformities | Nonconformity, **Detected On**; only repeats | Count | Lower, 0, month |
| CAPA_FIRST_TIME | Actions effective at the first check | Corrective action, **Implemented On**; Effective or Not Effective ones | % effective at the first try | Higher, 80 %, quarter |
| CMP_RECEIVED | Customer complaints | Complaint, **Received** | Count | Lower, 3, month |
| CMP_ON_TIME | Complaints acknowledged in time | Complaint, **Received** | % not acknowledged late | Higher, 95 %, month |
| COPQ | Cost of poor quality | Cost of quality entry, **Date**; internal and external failure | Sum of **Amount** | Lower, 5000 (company currency), month |
| AUDIT_NC | Audit nonconformities | Audit finding, created on; major and minor | Count | Lower, 2, quarter |
| CONCERNS | Concerns raised (speak-up) | Concern, created on | Count | Higher, 1, month |

Connections add their own KPIs, unapproved, when they are installed: the Survey connection adds *Customer satisfaction
after complaints* and *Quality culture survey*, and the ESG connection adds four emission KPIs (Chapters 23 and 24).

In the demo database all eight starting KPIs are approved by Mitchell Admin, and the objective *No more than 5 customer
complaints per quarter* is measured by CMP_RECEIVED.

### The KPI Models list

A KPI can count only the models in the company's **KPI Models** list, at `Settings ▸ ISO Compliance ▸ Audit Trail ▸
KPI Models`. This stops a KPI from reading records the management system has no business counting, such as payroll.

| Item | Behaviour |
|---|---|
| At install | Every ISO Compliance model, except the integrity records (audit trail, seals, anchors, signatures, signature attempts, KPI snapshots, signed settings changes and exports) |
| Switching on Environment or OH&S, installing a connection | Adds that area's models by itself, recorded in the audit trail |
| Removing a model | Applies when you save |
| Adding a model | Weakens a control, so Settings creates a signed settings change that an ISO **Administrator** must sign before it applies (Chapter 22) |

### Life cycle of a KPI definition

A KPI has no status bar. What counts is whether it is approved.

```
 Created (not approved) ──Approve──▶ Approved
        ▲                               │
        └── a change to Records, Dated By, Which Records,
            Condition, Measure, Field or Owner clears the approval
```

Changing **Target**, **Unit**, **Period**, **Direction** or the name keeps the approval. Every
change to the definition, the target and the approval is written to the audit trail.

### Procedure: review and approve a KPI

**Purpose.** Confirm that a KPI measures the right thing, so snapshots and objectives use it.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ KPIs`

**Before you begin.** You are an ISO **Manager** or **Administrator**.

**Steps**

1. Open a KPI whose **Approved By** is empty.
2. Check **Records**, **Dated By**, **Measure** and **Which Records**.
3. Click **Records This Period** and check that the list holds the records you expect.
4. Go back to the KPI with the breadcrumb.
5. Set the **Target**, then save.
6. Click **Approve**.

**Result.** **Approved By** and **Approved On** show your name and the time, the yellow bar disappears and **Approve**
is hidden. From now on, snapshots include the KPI and objectives measured by it get their monthly measurement.

### Procedure: create a KPI

**Purpose.** Measure something the starting KPIs do not, for example overdue calibrations per month.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ KPIs`

**Before you begin.** You are an ISO **Manager** or **Administrator**. The model you want to count is in **KPI
Models**.

**Steps**

1. Click **New**.
2. Type the **Code**, for example *CAL_OVERDUE*, and the **KPI** name.
3. Choose **Records**, for example *Calibration*.
4. Choose **Dated By**.
5. Choose the **Measure**. For a sum or an average, choose the **Field**.
6. Under **Which Records**, add the filter rules.
7. For a percentage, add the rules of the records that meet the **Condition**.
8. Choose the **Period** and the **Direction**, and type the **Target** and the **Unit**.
9. Choose the **Process** and the **Owner**.
10. Type what the number tells in the description.
11. Save.
12. Click **Approve**.

**Result.** The KPI appears in the list. It is in the next snapshot.

### Procedure: change a KPI's target

**Purpose.** Tighten or relax a target after a management review.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ KPIs`

**Before you begin.** You are an ISO **Manager** or **Administrator**.

**Steps**

1. Open the KPI.
2. Type the new **Target**.
3. Save.

**Result.** The change is logged in the chatter and the audit trail. The approval stays. Snapshots already taken keep
the old target.

### Procedure: add a model to KPI Models

**Purpose.** Let KPIs count records of another Odoo app.

**Navigation.** `Settings ▸ ISO Compliance`

**Before you begin.** You are an ISO **Administrator** with access to Settings.

**Steps**

1. In the **Audit Trail** block, find **KPI Models**.
2. Type the model's name and choose it.
3. Click **Save**.
4. Sign the settings change that opens (Chapter 22).

**Result.** The model is in the list once the change is signed. Until then it shows under `ISO Compliance ▸
Configuration ▸ Signed Settings Changes` as pending.

### Rules and messages

| Message | Cause |
|---|---|
| "Only ISO managers may define what a KPI measures." | Someone without the **Manager** role changed **Records**, **Dated By**, **Which Records**, **Condition**, **Measure**, **Field** or **Owner** |
| "Use Approve to approve a KPI." | **Approved By** or **Approved On** was written directly, not with **Approve** |
| "Only ISO managers approve KPIs." | **Approve** called by a user without the **Manager** role |
| "*model* is not in the KPI model allowlist (Settings)." | The model chosen in **Records** is not in **KPI Models** |
| "Choose the field to sum or average." | **Sum of a field** or **Average of a field** without a **Field** |
| "The condition *domain* is not valid: *error*" | **Which Records** or **Condition** cannot be read or names a field that does not exist |
| "KPI codes are unique per company." | Another KPI of the company has the same **Code** |
| "Turning a control off needs an administrator's signature (Settings asks for it): *controls*." | A model was added to **KPI Models** outside Settings |

## 19.3 KPI snapshots

A snapshot freezes the values of the company's approved KPIs at one moment. Management reviews and the weekly digest
point at a snapshot, so their numbers never move afterwards. A snapshot cannot be changed or deleted, and it carries a hash of its content so that any tampering shows. This gives you
retained evidence of the monitoring results (ISO 9001 clause 9.1.1, last paragraph).

Open `ISO Compliance ▸ Audits and Reviews ▸ KPI Snapshots`. The list shows **Period**, **Kind**, **Taken At**, **Taken By** and
**Hash Verified**, with **Company** as an optional column. A snapshot's name is its period and kind, for example
*2026-09 · Scheduled*.

| Field | Meaning |
|---|---|
| **Period** | The month the snapshot belongs to, for example *2026-09* |
| **Kind** | **Scheduled** (the monthly job) or **On demand** (**Take a Snapshot Now** or a management review) |
| **From**, **To** | The first and last day of that month |
| **Taken At**, **Taken By** | When and by whom (the scheduled job runs as the system user) |
| **Content Hash** | The SHA-256 fingerprint of the company, kind, period and values |
| **Hash Verified** | Ticked when the stored values still give the stored hash. Worked out each time you open the snapshot. |
| *KPI table* | Each KPI: **KPI**, **Value** with its unit, **Target**, **Status** (*on target* or *off target*) |

Each KPI in a snapshot is valued over its own period that contains the snapshot day: a quarterly KPI in the September
snapshot covers the third quarter up to its end, a monthly one covers September.

### When snapshots are taken

| Trigger | Kind | Day valued | Who may |
|---|---|---|---|
| Scheduled action **ISO: Monthly KPI Snapshot**, once a month | Scheduled | The last day of the month that just ended | Automatic. Skipped when the month already has a scheduled snapshot, or the company has no approved KPI. |
| `ISO Compliance ▸ Audits and Reviews ▸ Take a Snapshot Now` | On demand | Today | ISO **Manager** and above |
| A management review moves to Scheduled (Chapter 20) | On demand | Today | Whoever schedules the review |

Only approved KPIs go into a snapshot, each evaluated as the manager who approved it. A KPI that manager may not read
shows *-* as its value.

![FIG-19-05] caption: A KPI snapshot with its verified hash | shoot: Screenshot the snapshot form | nav: ISO Compliance ▸ Audits and Reviews ▸ KPI Snapshots ▸ last month's Scheduled snapshot | capture: Period, Kind, From, To, Taken At, Taken By, Content Hash, Hash Verified ticked, and the KPI table | data: The demo snapshot of last month, kind Scheduled

### Procedure: take a snapshot now

**Purpose.** Freeze today's KPI values, for example before an audit or a board meeting.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Take a Snapshot Now`

**Before you begin.** You are an ISO **Manager** or **Administrator**. Approve the KPIs you want in the snapshot first.
With several companies, select the company in the company switcher: the snapshot is for the current company.

**Steps**

1. Click the menu item.

**Result.** The new snapshot opens, of kind **On demand**, with today's values of the approved KPIs. If no KPI is approved, the snapshot is empty.

### Procedure: check a snapshot

**Purpose.** Show an auditor that a snapshot was not changed since it was taken.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ KPI Snapshots`

**Before you begin.** You are an ISO **User**, **Top Management** or above.

**Steps**

1. Open the snapshot.
2. Look at **Hash Verified**.

**Result.** **Hash Verified** ticked means the values are those taken on **Taken At**. Not ticked means the stored
values were altered outside Odoo: tell the ISO administrator, and run the integrity check (Chapter 22).

### Rules and messages

| Message | Cause |
|---|---|
| "Only ISO managers take KPI snapshots." | **Take a Snapshot Now** run by a user without the **Manager** role |
| "KPI snapshots are taken with Snapshot Now or by the monthly job." | Someone tried to create a snapshot another way, for example by import |
| "One scheduled snapshot per company and period." | A second scheduled snapshot for the same month |

> [!WARNING] A snapshot can never be corrected or removed. If a KPI was wrong when the snapshot was taken, fix and
> re-approve the KPI and take a new on-demand snapshot; the old one stays as it is.

## 19.4 Where KPI values are used

| Where | How | Chapter |
|---|---|---|
| Objectives | An objective with a **Measured By KPI** gets one measurement per finished period from the daily scheduled action **ISO: Objective Measurements**, using approved KPIs only | 7 |
| Corrective actions | On an action with a **Measured By KPI**, **Measure Now** fills the measured value with the KPI over the time since the action was implemented, counted as you | 12 |
| Management review | The review points at the snapshot taken when it was scheduled, shown as **KPIs at the Review** | 20 |
| Weekly digest | Lists the KPIs of the latest snapshot | 19.1 |
| Evidence pack | Includes the snapshots of the period | 21 |

## 19.5 The Reporting menu

The **Reporting** menu holds the analyses that answer the questions of clause 9.1.3. Each opens in Odoo's graph, pivot
and list views, so you can filter, group, expand and download them to a spreadsheet as usual.

| Menu | Who sees it | Question it answers | Views | Details |
|---|---|---|---|---|
| **Nonconformity Analysis** | User, Top Management and above | Where and how often do nonconformities arise, and how serious are they? | Graph: per month of **Detected On**, stacked by **Source**. Pivot: **Process** down, **Severity** across. List. All nonconformities, closed ones included. | Chapter 11 |
| **CAPA Ageing** | User, Top Management and above | Which actions have been open too long, and who owns them? | Graph: actions per age bucket, stacked by type. Pivot: **Owner** down, **Age** across, largest **Days Overdue**. List, red when overdue, with an **Open** button. | Chapter 12 |
| **Cost of Quality** | Top Management, Manager and above | What does poor quality cost, and is prevention paying off? | Pivot: **Category** down, quarter across, **Amount**. Graph: per month, stacked by category. List. | Chapters 11, 13 and 14 |
| **Supplier Scorecards** | User, Top Management and above | How do our suppliers perform over time? | Pivot: supplier down, quarter across, average **Score**. Graph: score per quarter and supplier. List. Finished evaluations only. | Chapter 14 |
| **Training Matrix** | User and above | Who meets the competence their role needs? | The competence matrix grouped by role; list and pivot | Chapter 9 |

The same menu also holds **Evidence Pack**, **Evidence Shares** (Chapter 21), **Exports** (section 19.6), **Audit
Trail** and **Signatures** (Chapter 22).

### CAPA Ageing in more detail

CAPA Ageing lists every open correction, corrective action, improvement and risk action (all actions not Effective or
Cancelled), worked out each time you open it.

| Column | Meaning |
|---|---|
| **Action** | The action |
| **Type** | Correction, corrective action, improvement or risk action |
| **Owner**, **Process** | As on the action |
| **Status** | The action's status |
| **Opened On** (optional) | The day the action was created |
| **Due Date** | As on the action |
| **Days Open** | Days since it was created |
| **Days Overdue** | Days past the due date, for actions still being carried out or planned again; 0 otherwise |
| **Age** | 0–30 days, 31–60 days, 61–90 days, 91–180 days, Over 180 days |

Filters: **Overdue**, **Waiting for the Effectiveness Check**, **My Actions**. Group by **Age**, **Owner**, **Process**,
**Type**, **Stage** (Being carried out, Effectiveness check, Not effective, planned again).

![FIG-19-06] caption: CAPA Ageing: open actions by age and type | shoot: Screenshot the CAPA Ageing graph | nav: ISO Compliance ▸ Reporting ▸ CAPA Ageing | capture: The bars per age bucket stacked by type, and the filter panel | data: Demo actions, including the preheat corrective action and the second casting supplier risk action

### Cost of Quality in more detail

Failure costs come from nonconformities, complaints and supplier corrective action requests (Chapters 11, 13 and 14).
Prevention and appraisal costs, such as training or calibration fees, you enter here.

| Field | Meaning |
|---|---|
| **Date** | When the cost arose. Required. |
| **Category** | Prevention, Appraisal, Internal failure, External failure |
| **What** | What the cost is, for example *rework labour*. Required. |
| **Amount** | In the company currency. Required. |
| **Process** | The process it belongs to |
| **Record** | The record the cost was booked on, if any. Read-only. |
| **Source** | Nonconformity, Complaint, Supplier corrective action, Corrective action or Other. Read-only. |

Filters: **Failure Costs** and **Date**. Group by **Category**, **Source**, **Process**, **Month**. Top Management reads
the entries; ISO **Manager** and above create, change and delete them. Every change is written to the audit trail.

![FIG-19-07] caption: Cost of Quality by category and quarter | shoot: Screenshot the Cost of Quality pivot | nav: ISO Compliance ▸ Reporting ▸ Cost of Quality | capture: Categories as rows, quarters as columns, the totals | data: Demo cost entries, including the 2150 external failure cost of the paint damage complaint

### Procedure: record a prevention or appraisal cost

**Purpose.** Show what you spend on preventing and finding problems, next to what failures cost.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Cost of Quality`

**Before you begin.** You are an ISO **Manager** or **Administrator**.

**Steps**

1. Switch to the list view.
2. Click **New**.
3. Set the **Date**, choose the **Category**, for example *Appraisal*, and type **What**.
4. Type the **Amount** and choose the **Process**.
5. Save.

**Result.** The entry counts in the pivot, the graph and the dashboard's **Cost of quality** card for its period.

## 19.6 Exports

Long exports, today the evidence pack (Chapter 21), do not make you wait on screen. They run in the background, and you
get a message in your Odoo inbox with the download link when the file is ready. `ISO Compliance ▸ Reporting ▸ Exports`
lists your own exports; you do not see other people's.

The list shows **Job**, **Requested**, **Finished**, **Status** and a **Download** button on finished rows.

| Field | Meaning |
|---|---|
| **Job** | What was asked for, for example *Evidence pack ISO 9001:2015 · YourCompany, 2026-01-01 to 2026-10-26* |
| **Requested By** | You |
| **Requested** | When the export was asked for |
| **Finished** | When it finished or failed |
| **Result** | The zip file |
| **Manifest Hash** | The SHA-256 of the evidence pack's manifest (Chapter 21) |
| **Error** | Why the export failed. Shown when it failed. |

While the export waits or runs, a blue bar reads *The export runs in the background. You get a message with the
download link when it is ready.*

### Life cycle of an export

| Status | Meaning | Next |
|---|---|---|
| **Queued** | Waiting for the scheduled action **ISO: Background Jobs**, which is started at once when you ask | Running |
| **Running** | Being built, as you and in your company | Done or Failed |
| **Done** | The file is ready; **Download** appears | — |
| **Failed** | Something went wrong; **Error** says what | — |

When the export ends, a message is posted on it and sent to your inbox: *job name: file name* as a download link, or
*The job failed: error*.

A large evidence pack can take longer than the server allows a scheduled action to run (Odoo's time limit). The server
then stops it, and the next run of **ISO: Background Jobs** marks it **Failed** with *The server stopped the job: it took
longer than the server allows. Choose a shorter period, some clauses or one process, or ask the administrator to raise
the time limit.* Ask for the pack again for a shorter period, a few clauses or one process. A record linked to several
clauses is printed once.

> [!IMPORTANT] The export runs only when Odoo's scheduled actions run. On a server without cron workers, a queued export
> waits for the daily run of **ISO: Background Jobs**. To start it by hand, an administrator opens `Settings ▸ Technical
> ▸ Scheduled Actions ▸ ISO: Background Jobs` and clicks **Run Manually**.

### Procedure: download an export

**Purpose.** Get the file of a finished export.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Exports`

**Before you begin.** You are an ISO **Manager** or **Administrator** and asked for the export yourself.

**Steps**

1. Find the export with the status **Done**.
2. Click **Download** on the row, or open it and click **Download** in the header.

**Result.** The browser saves the zip file. You can also click the link in the inbox message.

Pressing **Download** on an export with no file gives:

> The job has no result yet.

![FIG-19-08] caption: The Exports list with a finished evidence pack | shoot: Screenshot the Exports list | nav: ISO Compliance ▸ Reporting ▸ Exports | capture: Job, Requested, Finished, the Done badge and the Download button | data: An evidence pack for ISO 9001:2015 generated as Mitchell Admin

## 19.7 Who may do what

| Task | Reader | User, Process Owner, Document Controller, Auditor | Top Management | Manager | Administrator |
|---|---|---|---|---|---|
| Open the dashboard | Yes | Yes | Yes | Yes | Yes |
| See the **Cost of quality** card | — | — | Yes | Yes | Yes |
| See and use the get-started checklist | — | — | — | Yes | Yes |
| Read KPIs, **Records This Period** | Yes | Yes | Yes | Yes | Yes |
| Create, change, approve KPIs | — | — | — | Yes | Yes |
| Read KPI snapshots | — | Yes | Yes | Yes | Yes |
| **Take a Snapshot Now** | — | — | — | Yes | Yes |
| Nonconformity Analysis, CAPA Ageing, Supplier Scorecards | — | Yes | Yes | Yes | Yes |
| Training Matrix | — | Yes | — | Yes | Yes |
| Read Cost of Quality | — | — | Yes | Yes | Yes |
| Enter Cost of Quality | — | — | — | Yes | Yes |
| Exports (own only) | — | — | — | Yes | Yes |
| Receive the weekly digest | — | — | — | Yes | Yes |
| Add a model to **KPI Models** (signing) | — | — | — | — | Yes |

# 20 Management review

## 20.1 What the management review is for

Top management reviews the management system at planned intervals to make sure it stays suitable, adequate, effective and
aligned with the strategic direction (ISO 9001 clause 9.3; the same clause in ISO 14001 and ISO 45001). The standard lists
the inputs the review must consider (9.3.2) and the decisions it must produce (9.3.3). The app prepares the inputs from its
own records and a KPI snapshot, records what the meeting said about each one, turns the decisions into owned actions, and
has the chair sign the minutes.

Open `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews`. The menu shows for the **User** and **Top Management** roles and above.

### Who may do what

| ISO role | Management reviews | Inputs and decisions |
|---|---|---|
| User (and Process Owner, Document Controller, Auditor) | Read | Read |
| Top Management | Create, edit, schedule, record the meeting | Edit |
| Manager, Administrator | Also delete | Also delete |

Two steps are tied to a person or a group:

- **Sign Minutes** may only be pressed by the review's **Chair**.
- **Reopen** needs the group set in **Who May Reopen** in Settings (*Administrator* by default; Chapter 22).

The follow-up buttons of a decision (**Action**, **Change**, **Task**) create a corrective action, a change request or a
project task. They need the **User** role or above: give a top manager both **Top Management** and **User** if they create
the follow-ups themselves.

## 20.2 The review form

The list shows **Reference**, **Review**, **Period From**, **Period To**, **Meeting**, **Chair** and **Status**.

### Header

| Button | Shown when |
|---|---|
| **Schedule** | **Draft** |
| **Prepare Inputs** | **Draft** or **Scheduled** |
| **Meeting Held** | **Scheduled** |
| **Sign Minutes** | **Held** |
| **Cancel** | **Draft** or **Scheduled** |
| **Reopen** | **Closed** |
| **Minutes** | Always (prints the minutes PDF) |

The **Signatures** smart button appears once the minutes are signed.

### Fields

| Field | Meaning |
|---|---|
| **Reference** | *MR/year/number*, given when the review is saved. |
| **Review** | The review's title, for example *Management review 2026*. Required. |
| **Period** | **Period From** and **Period To**: the period the review looks back on. Both required. The prepared inputs count the records of this period. |
| **Meeting** | Date and time of the meeting. Needed to schedule. |
| **Standards** | The standards the review covers. |
| **Chair** | The top manager who chairs the meeting and signs the minutes. Needed to schedule. |
| **Attendees** | The people at the meeting. |
| **KPI Snapshot** | Read-only: the frozen KPI values taken when the review was scheduled. |
| **Signature** | *Signature valid* or *Signature broken*, once the minutes are signed (Chapter 22). |
| **Company** | Shown only with several companies. |

### Tabs

| Tab | What it holds |
|---|---|
| **Inputs (9.3.2)** | One line per input: **Topic**, **From the System** (read-only, prepared by the app) and **Discussion** (what the meeting concluded). Lines cannot be added or deleted by hand. The order can be changed until the meeting is held. |
| **KPIs** | Shown when there is a KPI snapshot: each KPI with its value, target and *on target* or *off target*. |
| **Decisions (9.3.3)** | **Kind**, **Decision**, **Owner**, **Due**, **Action**, **Change Request** (optional column), **Task** (optional column), **Done**, and the buttons **Action**, **Change** and **Task**. |
| **Conclusion** | Whether the system is suitable, adequate, effective and aligned with the strategic direction. Needed to sign. |
| **Clauses** | The clauses this review is evidence for (Chapter 21). |

Changes to the title, period, meeting, chair, attendees, conclusion and snapshot, to the inputs' summaries and discussions,
and to the decisions are written to the audit trail, unless Settings keep a minimal trail (Chapter 22).

![FIG-20-01] caption: The management reviews: the signed first half-year and the scheduled second half-year | shoot: Screenshot the Management Reviews list | nav: ISO Compliance ▸ Audits and Reviews ▸ Management Reviews | capture: Reference, Review, Period From, Period To, Meeting, Chair and the status badges | data: Demo reviews "Management review, first half-year" (Closed) and "Management review, second half-year" (Scheduled)

![FIG-20-02] caption: A scheduled review: the inputs prepared from the system, waiting for the meeting | shoot: Screenshot the review form on the Inputs tab | nav: ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸ Management review, second half-year | capture: The header buttons and status bar, Period, Meeting, Chair, Attendees, KPI Snapshot and the Inputs list with Topic and From the System | data: Demo review "Management review, second half-year" (Scheduled, chair Mitchell Admin)

## 20.3 Life cycle

```
Draft ──Schedule──▶ Scheduled ──Meeting Held──▶ Held ──Sign Minutes──▶ Closed
                                                  ▲                      │
                                                  └────────Reopen────────┘
Draft or Scheduled ──Cancel──▶ Cancelled
```

| Move | Button | Who | What it checks | What it creates |
|---|---|---|---|---|
| Draft → Scheduled | **Schedule** | Top Management, Manager | **Meeting** and **Chair** filled | A KPI snapshot (*On demand*) when the review has none; the inputs prepared again; an audit trail entry |
| Scheduled → Held | **Meeting Held** | Top Management, Manager | The inputs exist and each one has a **Discussion** | An audit trail entry |
| Held → Closed | **Sign Minutes** | The chair only | **Conclusion** written; every decision has an **Owner** and a **Due** date | The *Approved* signature (when required); the review is locked |
| Draft or Scheduled → Cancelled | **Cancel** | Top Management, Manager | None | The review is locked |
| Closed → Held | **Reopen** | The group in **Who May Reopen** | Your signature with the meaning *Reopened* | The *Reopened* signature; the lock is lifted |

The app sends no invitation: put the meeting in your calendar as usual.

## 20.4 The inputs prepared from the system

Each time you click **Prepare Inputs**, the app writes one line per input in **From the
System**. Scheduling the review does not prepare them: click **Prepare Inputs** when you choose, often just before the
meeting. To add a topic of your own, click **Add a line** in the **Inputs (9.3.2)** tab and choose the input. It counts the records of the review's company, most of them in the review period (from **Period From** to **Period To**),
whatever the access rights of the person who clicks. The **Discussion** of a line is never overwritten.

| Topic | What **From the System** says |
|---|---|
| Status of actions from previous management reviews | How many decisions of the previous signed review are done, and which are still open. The previous review is the latest **Closed** review whose period ends before this one starts. Without one: *First management review: no earlier decisions.* |
| Changes in external and internal issues, including climate change | The context issues changed since the period start, and how many are climate-related (Chapter 6) |
| Customer satisfaction and feedback from relevant interested parties | Complaints received in the period, how many justified and acknowledged late, and the average satisfaction rating out of 5 (Chapter 13) |
| Extent to which quality objectives have been met | Objectives in progress, achieved or missed, and how many are on target (Chapter 7) |
| Process performance and conformity of products and services | The nonconformities of the period, by process |
| Nonconformities and corrective actions | Nonconformities raised (and repeats) and closed; actions verified effective; effectiveness checks that failed (Chapters 11 and 12) |
| Monitoring and measurement results | The KPI snapshot: how many KPIs are on target. Without snapshot values: *No KPI snapshot.* (Chapter 19) |
| Audit results | Audits closed in the period, and their findings by grade (Chapter 18) |
| Performance of external providers | Supplier evaluations done, their average score, and the supplier corrective action requests (Chapter 14) |
| Adequacy of resources | Competence gaps in the matrix and instruments overdue for calibration (Chapters 9 and 10) |
| Effectiveness of actions taken to address risks and opportunities | Open risks (high or critical among them) and risk actions verified effective (Chapter 7) |
| Opportunities for improvement | Opportunities being evaluated or pursued (Chapter 7) |
| Quality culture and ethical behaviour: concerns raised and acted on | Concerns raised in the period, how many anonymous, how many closed with feedback (Chapter 13) |

The last input is the quality culture evidence that ISO 9001:2026 adds. All inputs must be discussed before the meeting
can be marked held.

The **KPI Snapshot** is taken once, when the review is first scheduled. It freezes the approved KPIs over their current
periods at that moment, not over the review period. A later **Prepare Inputs** keeps the same snapshot.

![FIG-20-03] caption: The KPIs frozen when the review was scheduled | shoot: Screenshot the KPIs tab | nav: ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸ Management review, second half-year ▸ KPIs tab | capture: The KPI table with value, target and on or off target | data: Demo review "Management review, second half-year" and its on-demand snapshot

## 20.5 Procedures

### Procedure: prepare and schedule a review

**Purpose.** Plan the meeting and let the app prepare its inputs.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews`

**Before you begin.** You need the **Top Management** or **Manager** role. For a meaningful **Monitoring and measurement
results** input, the KPIs are approved (Chapter 19).

**Steps**

1. Click **New**.
2. Type the **Review** title, for example *Management review 2026*.
3. Type **Period From** and **Period To**.
4. Type the **Meeting** date and time.
5. Choose the **Standards**.
6. Choose the **Chair** and the **Attendees**.
7. Save.
8. Click **Schedule**.
9. When you want the inputs, often just before the meeting, click **Prepare Inputs**.

**Result.** The review is **Scheduled**, **KPI Snapshot** is filled and the **KPIs** tab appears. After step 9 the
**Inputs (9.3.2)** tab lists the thirteen inputs with their **From the System** summaries. Send the **Minutes** PDF to the
attendees as the agenda if you wish.

### Procedure: prepare or refresh the inputs

**Purpose.** Write the summaries, or update them with records added since, for example just before the meeting.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review

**Before you begin.** The review is **Draft** or **Scheduled**. You need the **Top Management** or **Manager** role.

**Steps**

1. Click **Prepare Inputs**.

**Result.** **From the System** is written for every input. The discussions you already typed stay. After the meeting is
held the button is gone: "Inputs are prepared before the meeting."

### Procedure: record the meeting

**Purpose.** Record what the meeting concluded on each input.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review `▸ Inputs (9.3.2)` tab

**Before you begin.** The review is **Scheduled**. You need the **Top Management** or **Manager** role.

**Steps**

1. Click the **Discussion** cell of the first input.
2. Type what was concluded, for example *Weld cracks on thick plates: preheat must become a fixed step.*
3. Do the same for every input. Type *Reviewed; no action needed.* where nothing was decided.
4. Save.
5. Click **Meeting Held**.

**Result.** The review is **Held**. **Sign Minutes** shows in the header. Discussions can still be corrected until the
minutes are signed.

### Procedure: record the decisions

**Purpose.** Record the outputs of the review (9.3.3) with an owner and a due date.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review `▸ Decisions (9.3.3)` tab

**Before you begin.** The review is not **Closed** or **Cancelled**. You need the **Top Management** or **Manager** role.

**Steps**

1. Click **Add a line**.
2. Choose the **Kind**: *Opportunity for improvement*, *Change to the management system* or *Resource need*.
3. Type the **Decision**, for example *Buy a second preheat torch for cell 3*.
4. Choose the **Owner**.
5. Type the **Due** date.
6. Repeat for each decision, then save.

**Result.** The decisions are listed with **Done** unticked. Their follow-ups can be created now or after signing (next
procedure).

![FIG-20-04] caption: The decisions of a signed review, with their follow-ups | shoot: Screenshot the Decisions tab | nav: ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸ Management review, first half-year ▸ Decisions (9.3.3) tab (show the Task column) | capture: Kind, Decision, Owner, Due, Action, Task, Done and the Action, Change and Task buttons on the decision without follow-up | data: Demo review "Management review, first half-year": the preheat check (action), the torch (task) and the second casting supplier (no follow-up yet)

### Procedure: create the follow-up of a decision

**Purpose.** Turn a decision into the record that carries it out, so its progress can be followed.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review `▸ Decisions (9.3.3)` tab

**Before you begin.** The decision is saved and has no follow-up yet. You need the **User** role or above (see 20.1). This
works before and after the minutes are signed.

**Steps**

1. On the decision's row, click **Action** for a corrective action (Chapter 12), **Change** for a change request
   (Chapter 7), or **Task** for a project task.

**Result.** **Action** and **Change** open the new record; **Task** stays on the review. The new record is linked in the
decision's **Action**, **Change Request** or **Task** column, and the three buttons disappear from that row. The follow-up gets the decision as its title (first 120 characters) and description,
and the decision's owner (else you) and due date:

| Button | Creates | Also |
|---|---|---|
| **Action** | A corrective action, **Type** *Improvement* | Its **Management Review** field points to the review |
| **Change** | A change request | Its reason reads *Decision of management review* and the review reference |
| **Task** | A project task assigned to the owner, deadline the due date | In the company's *ISO Management System* project |

A decision is **Done** when its action is *Effective*, its change request is *Closed*, or its task is closed. The next
review reports the open decisions in its first input.

### Procedure: write the conclusion and sign the minutes

**Purpose.** Conclude on the system and sign the minutes as chair.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review

**Before you begin.** The review is **Held**. You are its **Chair**. Every decision has an **Owner** and a **Due** date.

**Steps**

1. In the **Conclusion** tab, write whether the system is suitable, adequate, effective and aligned with the strategic
   direction, and why.
2. Save.
3. Click **Minutes** and check the PDF.
4. Click **Sign Minutes**. The **Sign** dialog opens.
5. Check **You Sign These Values**: **Reference**, **Period From**, **Period To**, **Conclusion**, **Inputs**,
   **Decisions** and **KPI Snapshot**.
6. Type the **Reason**, for example *Minutes agreed by the management team*.
7. Type your **Login** and **Password** (and the **Authenticator Code** when asked).
8. Click **Sign**.

**Result.** The review is **Closed** and locked. The **Signatures** smart button and **Signature** *Signature valid*
appear, and the minutes PDF carries the signature table.

![FIG-20-05] caption: The chair signs the minutes | shoot: Screenshot the Sign dialog | nav: ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸ a review in Held ▸ Sign Minutes | capture: Record, Meaning Approved, New Status Closed, You Sign These Values, Reason, Login and Password | data: The demo second half-year review after its meeting is recorded, chair Mitchell Admin

The **Sign Minutes** button checks, in this order:

| Rule | Message |
|---|---|
| You are the chair | "The chair *chair* signs the minutes." |
| The conclusion is written | "Write the conclusion on suitability, adequacy, effectiveness and alignment." |
| Every decision has an owner and a due date | "Give every decision an owner and a due date." |

The dialog does not open when one of them fails. A wrong password shows "Wrong login, password or code. Nothing was
signed." and the dialog stays open (Chapter 22).

> [!NOTE] The signature is asked only when the meaning *Approved* is in **Signature Required For** in Settings (all
> meanings by default). Without it, **Sign Minutes** closes the review at once, after the same checks.

### Procedure: print the minutes

**Purpose.** Produce the minutes, as agenda before the meeting or as the signed record after it.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review

**Before you begin.** None; any status.

**Steps**

1. Click **Minutes**.

**Result.** The PDF *Management review - MR/…* opens. It holds the status and the number of inputs discussed, decisions,
decisions done and attendees; the period, meeting, chair, KPI snapshot, attendees and standards; **1 Inputs** with
**From the System** and **Discussion**; when the review has a KPI snapshot, **2 KPIs at the review**, a table with
**KPI**, **Period**, **Value**, **Target** and *On target* or *Off target*; **Decisions** with kind, owner, due date,
follow-up and *Done* or *Open*; **Conclusion**; and the sign-off block with the signatures. It is also in the **Print** menu as **Management Review Minutes**, and
in the evidence pack (Chapter 21).

![FIG-20-06] caption: The signed management review minutes | shoot: Screenshot the minutes PDF | nav: ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸ Management review, first half-year ▸ Minutes | capture: The header table, the inputs with their discussion, the decisions with follow-up and the signature table | data: Demo review "Management review, first half-year" (signed by Mitchell Admin)

### Procedure: cancel a review

**Purpose.** Drop a review that will not take place.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review

**Before you begin.** The review is **Draft** or **Scheduled**. You need the **Top Management** or **Manager** role.

**Steps**

1. Click **Cancel**.

**Result.** The review is **Cancelled** and locked. A **Draft** review can instead be deleted by a Manager (**Action ▸
Delete**).

### Procedure: reopen signed minutes

**Purpose.** Correct signed minutes, for example a decision recorded with the wrong owner.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Management Reviews ▸` the review

**Before you begin.** The review is **Closed**. You belong to the group in **Who May Reopen** (*Administrator* by
default): otherwise "You are not allowed to reopen records."

**Steps**

1. Click **Reopen**. The **Sign** dialog opens with the meaning *Reopened*.
2. Type the **Reason**.
3. Type your **Login** and **Password**.
4. Click **Sign**.

**Result.** The review is back in **Held** and editable. The chair corrects it and clicks **Sign Minutes** again.

> [!WARNING] The chair's signature covers the values shown in the Sign dialog. If they change after a reopen, it shows as
> *Signature broken* until the chair signs again. The reopen is signed and kept in the audit trail.

## 20.6 What signed minutes allow

| Still possible | Not possible |
|---|---|
| Creating a decision's follow-up (**Action**, **Change**, **Task**) and linking it | Changing the inputs: "The minutes are signed: the inputs cannot change." |
| Linking clauses in the **Clauses** tab | Changing, adding or deleting decisions: "The minutes are signed: the decisions cannot change." |
| Printing the minutes | Changing any other field: "*record* is locked. Reopen it to change: *fields*" |
| | Deleting the review: "Locked records cannot be deleted." |

## 20.7 Rules and messages

| Message | Cause |
|---|---|
| "The review period ends before it starts." | **Period To** before **Period From** |
| "Set the meeting date and the chair." | **Schedule** without **Meeting** or **Chair** |
| "Inputs are prepared before the meeting." | **Prepare Inputs** after the meeting is held (through automation or the API) |
| "Record the discussion of every input: *inputs*." | **Meeting Held** with inputs without discussion; *inputs* reads *prepare the inputs* when there are none |
| "The chair *chair* signs the minutes." | **Sign Minutes** by someone other than the chair |
| "Write the conclusion on suitability, adequacy, effectiveness and alignment." | **Sign Minutes** with an empty **Conclusion** |
| "Give every decision an owner and a due date." | **Sign Minutes** with a decision without **Owner** or **Due** |
| "The minutes are signed: the inputs cannot change." | Editing inputs of a closed or cancelled review |
| "The minutes are signed: the decisions cannot change." | Editing decisions of a closed or cancelled review, other than their follow-up links |
| "Only records still in their first status can be deleted. Archive the others instead." | Deleting a review that is not **Draft** |
| "*record* cannot go from *from* to *to*." | A status change the life cycle does not allow (import, API) |

## 20.8 Connections

- The KPI snapshots are described in Chapter 19; the evidence pack, which includes the minutes, in Chapter 21.

# 21 Evidence for auditors and the portal

Sooner or later someone outside the company needs to see your records: a certification auditor before a surveillance
audit, a customer following a complaint, a supplier answering a corrective action request. ISO 9001 clause 7.5.3 asks
that documented information is available where it is needed and protected from loss of integrity and improper use.
ISO Compliance gives you three ways to share, each read-only for the outsider and each recorded in the audit trail.

| Way | For | What they get | Section |
|---|---|---|---|
| **Evidence pack** | You, to hand over or archive | A zip with the records behind each clause, their attachments, their audit trail, the KPI snapshots and a manifest of fingerprints | 21.1 |
| **Evidence share** | An external auditor | A secret link to a read-only evidence page, valid for a few days, every view logged | 21.2 |
| **Portal** | Customers and suppliers with a portal login | Their own complaints, corrective action requests, certificates and evaluations under `/my` | 21.3 |

## 21.1 The evidence pack

An evidence pack collects, for one standard and one period, everything an auditor asks for clause by clause. You
generate it in the background and download it as a zip file. It serves ISO 9001 clauses 7.5 and 9.2, and the
certification audit itself.

### What goes in

The pack covers the standard's edition in force. For each clause, it takes the records linked to that clause (the
clause links you set on risks, processes, documents, nonconformities and the rest, the same links the readiness view
counts, Chapter 5) that existed by the end of the period. Records created after the period end are left out; records
created earlier are included, whatever their date.

| You set | Effect |
|---|---|
| **Only These Clauses** | Only these clauses. Empty: every clause of the edition. |
| **Only This Process** | Only records of this process. Records of a kind that has no **Process** field are kept; records with an empty process are left out. |

The pack shows the whole system: it is built with full read rights, not limited to what you may read.

```
evidence_ISO9001-2015_2026-01-01_2026-10-26.zip
├── readiness.pdf                         the readiness report of the standard
├── clauses/
│   ├── 8.7.1/
│   │   ├── nonconformity_NCR_2026_0001_....pdf   one PDF per record that has a report
│   │   └── risk_....json                         other records: their key fields as JSON
│   └── ...
├── attachments/
│   └── nonconformity_12/photo.jpg       the files attached to each record
├── audit_trail.csv                       the trail entries of every record in the pack
├── kpi_snapshots/
│   └── 2026-09_scheduled_3.json          every KPI snapshot that overlaps the period
└── manifest.json                         the list of files and their SHA-256
```

Records that get a PDF: nonconformities, corrective actions, root cause analyses, documents (their history), measuring
equipment (the calibration log), audits (the audit report), management reviews and supplier approvals (the scorecard).
If the server is set to render reports as HTML instead of PDF, the file is an HTML page. A record linked to several clauses appears in each
clause folder; its attachments and trail are included once.

**audit_trail.csv** has the columns `id`, `at_utc`, `user`, `actor`, `model`, `record_id`, `event`, `payload`,
`entry_hash` and `seal` (the seal number, Chapter 22).

**manifest.json** holds:

| Key | Content |
|---|---|
| `company`, `standard`, `edition` | Whose evidence and for which standard |
| `period` | The first and last day |
| `generated_at`, `generated_by` | When (UTC) and by whom |
| `records` | The number of records in the pack |
| `files` | One line per file: `path`, `sha256`, and for a record file the `model`, `id`, `name` and `signature_status` |
| `trail` | The head of the sealed trail when the pack was made: `chain_head_seq`, `chain_head_hash`, and the `last_anchor` hash |

The SHA-256 of the manifest itself is stored on the export as **Manifest Hash**, and the export is written to the audit
trail as an **Exported** entry on the standard. So you can prove later that a pack in someone's hands is the one you made.

### The Evidence Pack dialog

| Field | Meaning |
|---|---|
| **Standard** | The standard the company runs, for example *ISO 9001:2015 · YourCompany*. Required. |
| **Period** | **From** and **To**. Start on 1 January of this year and today. Required. |
| **Only These Clauses** | Clauses of the standard's edition. Optional. |
| **Only This Process** | Optional. |

The buttons are **Generate** and **Cancel**. The dialog opens from `ISO Compliance ▸ Reporting ▸ Evidence Pack`, or from
the **Evidence Pack** button on a standard (`ISO Compliance ▸ Configuration ▸ Standards We Run`), which fills in the
standard.

### Life cycle

**Generate** creates an export (Chapter 19, section 19.6) and opens it:

```
 Generate ──▶ Queued ──▶ Running ──▶ Done    (Download; message in your inbox)
                                 └─▶ Failed  (Error; message in your inbox)
```

### Procedure: generate an evidence pack

**Purpose.** Give an auditor, or your archive, the evidence of one standard over a period.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Evidence Pack`

**Before you begin.** You are an ISO **Manager** or **Administrator**. The company runs the standard and its records
are linked to clauses (Chapter 5).

**Steps**

1. Open the menu. The **Evidence Pack** dialog opens.
2. Choose the **Standard**.
3. Set the **Period**.
4. To narrow the pack, choose **Only These Clauses** and/or **Only This Process**.
5. Click **Generate**.
6. Wait for the message in your inbox, or reload the export until its status is **Done**.
7. Click **Download**.

**Result.** The browser saves *evidence_ISO9001-2015_from_to.zip*. The export keeps the file and the **Manifest Hash**,
and the trail has an **Exported** entry on the standard.

![FIG-21-01] caption: The Evidence Pack dialog | shoot: Screenshot the dialog with a standard chosen | nav: ISO Compliance ▸ Reporting ▸ Evidence Pack | capture: Standard, Period, Only These Clauses, Only This Process, Generate | data: Demo standard ISO 9001:2015, period 1 January to today, logged in as Mitchell Admin

![FIG-21-02] caption: A finished evidence pack export | shoot: Screenshot the export form after the job is done | nav: ISO Compliance ▸ Reporting ▸ Exports ▸ Evidence pack ISO 9001:2015 | capture: The Done status, Download, Result, Manifest Hash and the chatter message with the link | data: The pack generated in FIG-21-01

### Procedure: check a file of the pack against the manifest

**Purpose.** Show that a file in the pack was not changed after it left Odoo.

**Navigation.** The unzipped pack on your computer.

**Before you begin.** You have the zip and a terminal (on Windows, PowerShell).

**Steps**

1. Unzip the pack.
2. Open `manifest.json` and find the file's line under `files`.
3. Work out the file's SHA-256: `shasum -a 256 path/to/file` (macOS, Linux) or `Get-FileHash path\to\file` (Windows).
4. Compare the result with the line's `sha256`.
5. To check the manifest itself, work out the SHA-256 of `manifest.json` and compare it with the export's **Manifest
   Hash** in `ISO Compliance ▸ Reporting ▸ Exports`.

**Result.** Equal values mean the file is as the app made it.

### Rules and messages

| Message | Cause |
|---|---|
| "The period ends before it starts." | **To** is before **From** |
| "The job has no result yet." | **Download** on an export that is not done |
| "The job failed: *error*" | Inbox message when the export failed; the same text is in **Error** |
| "The server stopped the job: it took longer than the server allows. …" | A pack too large for the server's time limit: ask again for a shorter period, some clauses or one process |

## 21.2 Evidence shares

An evidence share gives an external auditor read-only access to one standard's evidence over a period, through a secret
link, without an Odoo login. The link works until it expires or you revoke it. The app shows the link once, when you
create the share, and keeps only a fingerprint of it, so nobody can read it back from the database. Every page the
auditor opens is written to the audit trail with their IP address.

### The Share Evidence dialog

You start a share from the standard: `ISO Compliance ▸ Configuration ▸ Standards We Run`, open the standard, click
**Share with Auditor**.

| Field | Meaning |
|---|---|
| **Standard** | Filled in from the standard. Required. |
| **Period** | **From** and **To**. Start on 1 January of this year and today. Required. |
| **Certification Body or Auditor** | The contact. Fills in **Send the Link To** with its email. |
| **Send the Link To** | The email address the link goes to. Empty: no email is sent; you pass the link on yourself. |
| **Valid For (Days)** | 1 to 90. Default 14. |
| **Include an Evidence Pack** | Ticked (the default): an evidence pack of the same standard and period is generated, and the auditor can download it from the page. |

After **Share**, the same dialog shows *The link was sent. Copy it now: it is not stored and cannot be shown again.*
with the **Link** and a copy button. **Close** closes it.

![FIG-21-03] caption: The Share Evidence dialog showing the link once | shoot: Screenshot the dialog after Share | nav: ISO Compliance ▸ Configuration ▸ Standards We Run ▸ ISO 9001:2015 ▸ Share with Auditor ▸ Share | capture: The message "Copy it now" and the Link field with its copy button | data: Example Certification Body, 14 days, Include an Evidence Pack ticked, logged in as Mitchell Admin

### What the share holds

`ISO Compliance ▸ Reporting ▸ Evidence Shares` lists every share, revoked ones included: **Shared With**, **Standard**,
**From**, **To**, **Expires**, **Views**, **Last Viewed** and **Status**. Shares are created only from **Share with
Auditor**; the list has no **New** button.

| Field | Meaning |
|---|---|
| **Shared With** | The contact's name, else the email, else *External auditor* |
| **Standard**, **From**, **To** | What is shared. Read-only. |
| **Certification Body or Auditor** | The contact |
| **Email** | Where the link was sent |
| **Expires** | When the link stops working |
| **Status** | **Active**, **Expired** or **Revoked** |
| **Views** | How many pages the auditor opened |
| **Last Viewed** | When the auditor last opened a page |
| **Evidence Pack** | The export made for this share, if any |

Under the fields: *Every view of the shared evidence is recorded in the audit trail with the visitor's IP address.*
The chatter records *Link sent to email, valid until date.* (or *nobody* when no email was given).

| Status | When | The link |
|---|---|---|
| **Active** | Not revoked and **Expires** still ahead | Works |
| **Expired** | **Expires** has passed | Shows *Not Found* |
| **Revoked** | Someone clicked **Revoke** | Shows *Not Found* |

Changes to the standard, the period, the contact, the email, the expiry and revoking are written to the audit trail.

> [!NOTE] The demo database has one share, *Example Certification Body: surveillance audit*. Its link was never shown,
> so you cannot open it. To test the auditor's page, create a new share.

![FIG-21-04] caption: An evidence share with its views | shoot: Screenshot the share form after the auditor opened the page | nav: ISO Compliance ▸ Reporting ▸ Evidence Shares ▸ Example Certification Body | capture: Revoke, Status Active, Expires, Views, Last Viewed, Evidence Pack, the chatter line "Link sent to" | data: The share created in FIG-21-03, opened twice in a private window

### Procedure: share evidence with an auditor

**Purpose.** Let the certification body read your evidence before or during an audit.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Standards We Run`

**Before you begin.** You are an ISO **Manager** or **Administrator**. Outgoing email works if you want the app to send
the link.

**Steps**

1. Open the standard, for example *ISO 9001:2015*.
2. Click **Share with Auditor**.
3. Set the **Period**.
4. Choose the **Certification Body or Auditor**, or type the address in **Send the Link To**.
5. Set **Valid For (Days)**.
6. Leave **Include an Evidence Pack** ticked to give the auditor the zip too.
7. Click **Share**.
8. Click the copy button next to **Link** and keep the link if you need it.
9. Click **Close**.

**Result.** The share appears under **Evidence Shares** as **Active**. If you gave an address, the auditor receives an
email *Evidence for standard from company* with the link, the period and the expiry date. If you ticked the pack, an
evidence pack export is queued and linked to the share.

> [!WARNING] The link cannot be shown again. If it is lost, revoke the share and create a new one. Anyone who has the
> link can read the evidence until it expires, so send it only to the auditor.

### What the auditor sees

The link opens a page at `/iso/evidence/…` without an Odoo login.

| Part | Content |
|---|---|
| Cover | A readiness ring (the share of clauses covered: green ready, amber partial, red gaps), *Evidence for name*, the heading *Evidence: standard*, and the line *Period from to to · n records · this link expires date. Every view is recorded.* |
| **Download the evidence pack (zip)** | On the cover, shown once the share's evidence pack is done |
| Filter buttons | **All**, **Ready**, **Partial** and **Gap**, each with its count. Click one to show only the clauses with that readiness. |
| Clauses by chapter | Each chapter of the edition in force (§ 4 *Context of the organization* …), then its clauses with **Clause**, **Title** and the readiness chip. This is today's readiness. |
| Records | Under each clause, its records in the share's scope (as for the evidence pack), with their kind. A record that has a report is a link that opens its PDF in a new tab; the others are listed by name. Records whose clause is not in the readiness list show under **Other records**, so nothing shared is hidden. |

The page works on a phone too. Without JavaScript, the filter buttons do nothing and every clause shows.

The auditor can only read. Opening the page, a record or the pack each counts as a view and adds an **Evidence share
viewed** entry to the audit trail, with what was opened and the IP address. A record outside the share's scope cannot
be opened, even by changing the address.

When the Website app is installed, the page uses the website's layout (Chapter 23).

![FIG-21-05] caption: The auditor's evidence page | shoot: Screenshot the shared evidence page in a private browser window | nav: The link copied in FIG-21-03 | capture: The cover with the ring, heading, expiry line and download button, the filter buttons, and the first chapter with its clauses and records | data: The share created in FIG-21-03, after its evidence pack is done

### Procedure: test the link as the auditor

**Purpose.** Check what the auditor sees before you send the link.

**Navigation.** A private browser window.

**Before you begin.** You copied the link when you created the share.

**Steps**

1. Open a private window, so that you are not logged in.
2. Paste the link and press Enter.
3. Click a record under **Records**.
4. Click **Download the evidence pack (zip)** if it shows.
5. In Odoo, open the share under `ISO Compliance ▸ Reporting ▸ Evidence Shares`.

**Result.** The page shows the evidence. On the share, **Views** went up by one per page, record and download, and
**Last Viewed** is now.

### Procedure: revoke a share

**Purpose.** Stop an auditor's access before the link expires.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Evidence Shares`

**Before you begin.** You are an ISO **Manager** or **Administrator**.

**Steps**

1. Open the share.
2. Click **Revoke**.
3. Confirm the question *The auditor's link stops working at once. Revoke?*

**Result.** **Status** is **Revoked** and **Revoke** is hidden. The link shows *Not Found*. The share stays in the list
with its views.

### Procedure: see who opened the evidence

**Purpose.** Know what the auditor looked at, and when.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Audit Trail`

**Before you begin.** You are an ISO **Auditor**, **Manager** or **Administrator**.

**Steps**

1. Click **Group By ▸ Event** and open the group **Evidence share viewed**.
2. Open an entry. Its **Details** show what was opened (`index` for the page, the record, or `pack`) and the IP address.

**Result.** One entry per view, done by **Evidence share**. Chapter 22 describes the audit trail.

### Rules and messages

| Message | Cause |
|---|---|
| "A share is valid for 1 to 90 days." | **Valid For (Days)** below 1 or above 90 |
| "The period ends before it starts." | **To** before **From** with **Include an Evidence Pack** ticked |
| *Not Found* page | The link is wrong, expired or revoked, or the record or pack asked for is not part of the share |

Only an ISO **Administrator** may delete a share.

## 21.3 The portal

Customers and suppliers who have a portal login find ISO Compliance pages in their Odoo portal, under `/my`. They see only
the records of their own company, and they can do only a few fixed things: file a complaint and react to the answer,
answer a corrective action request, upload a renewed certificate. Everything they do is written to the audit trail with
**Portal** as the actor. This serves ISO 9001 clauses 8.2.1 (customer communication and complaints), 9.1.2 (customer
satisfaction), 8.4.3 (information for external providers) and 8.4.1 (supplier evaluation).

### Giving a customer or supplier access

Portal access is Odoo's own: open the contact (a person of the customer or supplier company, with an email) and use
**Grant portal access** from its action menu. The person receives an invitation email and chooses a password. A portal
user sees the records of their whole company: complaints of the customer company, and the corrective action requests,
certificates and evaluations of the supplier company.

> [!NOTE] The demo database has no portal users. To test the portal, grant access to a contact of *Nordwerk Maschinenbau
> GmbH* (customer) and of *Nordic Castings AB* (supplier), and log in as them in a private window.

### The cards on /my

| Card | Group | Shows when | Opens |
|---|---|---|---|
| **My Complaints** — *Report a problem with our products or services and follow its handling* | Customers | Always, so a customer can file a first complaint | `/my/iso/complaints` |
| **Corrective Action Requests** — *Answer our requests for corrective action* | Suppliers | The supplier has a request that was sent | `/my/iso/scars` |
| **My Certificates** — *Your certificates on file with us, and upload renewed ones* | Suppliers | The supplier has a certificate | `/my/iso/certificates` |
| **My Evaluations** — *How we rate your quality, delivery and responsiveness* | Suppliers | The supplier has a finished evaluation | `/my/iso/evaluations` |

![FIG-21-06] caption: The portal home with the ISO cards | shoot: Screenshot /my as a supplier contact | nav: /my | capture: The Corrective Action Requests, My Certificates and My Evaluations cards with their counts, and My Complaints | data: Portal user of Nordic Castings AB

### The frame of the ISO pages

Every ISO page of the portal (complaints, corrective action requests, certificates, evaluations) sits in the same frame,
in the company's colours (Chapter 4, section 4.11):

| Part | What it shows |
|---|---|
| Company card | The customer's or supplier's company with its initials; for a supplier, its approval status and last score |
| Menu | **Corrective action requests**, **Certificates** and **Evaluations** (suppliers only) and **Complaints**, each with its count. The page you are on is highlighted. |
| **Your contact** | The person at your company who looks after them (for a supplier, the owner of its approval), with email and phone |

On a phone the company card comes first and the menu becomes a row of buttons.

![FIG-21-09] caption: The frame of the ISO portal pages on a phone | shoot: Screenshot a corrective action request as the supplier at phone width (about 390 px) | nav: /my/iso/scars ▸ the request about porous castings | capture: The company card, the menu as a row of buttons, the request header with the days late | data: Portal user of Nordic Castings AB; the demo request, status Sent and overdue

### Uploaded files

Customers and suppliers can attach files to a complaint, a corrective action request answer and a certificate.

| Rule | Message |
|---|---|
| Each file at most 10 MB | "*file* is larger than 10 MB." |
| Only images, PDF, plain text, CSV and Word or Excel files; never programs, scripts, HTML or SVG | "*file*: this type of file is not accepted." |

### Customers: complaints

**Complaints** (`/my/iso/complaints`) lists the company's complaints: **Reference**, **Subject**, **Received** and
**Status**, newest first, with a **New Complaint** button. With none yet, it reads *You have not sent us any complaint.*

The complaint page shows the reference and subject with the status, then **Received**, **Order** (when given), **Your
complaint**, and **Answer expected by** while the complaint is New, Acknowledged or Investigating. Once answered, **Our
answer** shows the answer. Below is the message thread: the customer and your team can write to each other there.

When the complaint is **Answered**, the page asks *Does this answer settle the matter?* with:

| Field | Meaning |
|---|---|
| **How satisfied are you with how we handled it?** | Very happy, Happy, Neutral, Unhappy, Very unhappy, or *-*. Optional. Stored as the complaint's **Satisfaction**. |
| **Comment** | Optional. Posted in the message thread. |
| **Yes, thank you** | Sets **Customer Reaction** to *Accepted the answer* |
| **No, please look again** | Sets **Customer Reaction** to *Did not accept the answer* and reopens the complaint |

![FIG-21-07] caption: A complaint on the portal, waiting for the customer's reaction | shoot: Screenshot the complaint page as the customer | nav: /my/iso/complaints ▸ the answered complaint | capture: The Answered badge, Our answer, the satisfaction list, Comment, Yes, thank you and No, please look again | data: Portal user of Nordwerk Maschinenbau GmbH; a complaint of theirs answered as in Chapter 13

#### Procedure: file a complaint on the portal

**Purpose.** A customer reports a problem themselves.

**Navigation.** `/my ▸ My Complaints`

**Before you begin.** The customer has a portal login.

**Steps**

1. Click **New Complaint**.
2. Type the **Subject**.
3. Describe the problem under **What happened**.
4. Type **Your order or our delivery reference** and the **Item reference**, if known.
5. Under **Photos or documents (PDF, images, Office; 10 MB each)**, choose the files.
6. Click **Send**.

**Result.** The complaint page opens with the status **New** and the date by which the customer can expect an answer.
Inside Odoo, the complaint has **Received By** *Portal*, the customer's company as **Customer**, and the files attached.
Nobody handles it yet, so the first ISO manager of the company gets a to-do *New complaint from customer on the portal:
acknowledge and assign it*, due by the **Acknowledge By** time. Chapter 13 describes the handling.

If the subject or the description is missing, the form shows again with:

> Give your complaint a subject and describe it.

#### Procedure: react to the answer

**Purpose.** The customer tells you whether the answer settles the complaint.

**Navigation.** `/my ▸ My Complaints ▸ the complaint`

**Before you begin.** The complaint is **Answered**.

**Steps**

1. Choose how satisfied you are.
2. Type a comment, if you wish.
3. Click **Yes, thank you** or **No, please look again**.

**Result.** The page shows *Thank you, we received your reply.* The comment appears in the message thread.

| Reaction | What happens inside Odoo |
|---|---|
| **Yes, thank you** | **Customer Reaction** is *Accepted the answer*. The handler can now close the complaint (Chapter 13). |
| **No, please look again** | **Customer Reaction** is *Did not accept the answer*. The complaint goes back to **Investigating** with the reason *The customer did not accept the answer*, when it has a handler. The handler, or else the first ISO manager, gets a to-do *customer did not accept the answer: look again*. |

### Suppliers: corrective action requests

**Corrective Action Requests** (`/my/iso/scars`) lists the supplier's requests, except drafts and cancelled ones:
**Reference**, **Answer requested by** (with a red **Overdue** badge when late) and **Status**. With none, it reads
*There is no corrective action request for you.*

The request page opens with a header: the reference, the status chip, the problem's first line as the title, and on the
right how much time is left: *n days left*, *Due today* or *n days late* (in red), over *Please answer by date.* Beside the
answer, a **The problem** card shows the problem and the dates the request was sent and must be answered. When you sent the
request back with a review note, a yellow box shows *What was missing in your last answer:* and the note. While the
request is **Sent**, the supplier fills in a form; afterwards the page shows their **Containment**, **Root cause** and
**Corrective actions** read-only. The message thread is below.

Above the three answer boxes, a stepper (**1 · Containment**, **2 · Root cause**, **3 · Actions**) ticks each step as its
box is filled. All three boxes stay on the page. The evidence files go into a drop zone: drop the files on it or click it
to choose them.

| Field | Meaning |
|---|---|
| **1. Containment: what you did with the stock at your site, in transit and at ours** | Optional |
| **2. Root cause, and how you verified it** | Required |
| **3. Corrective actions, with dates** | Required |
| **Evidence (PDF, images, Office; 10 MB each)** | Files attached to the request |

![FIG-21-08] caption: A supplier answers a corrective action request on the portal | shoot: Screenshot the request page as the supplier | nav: /my/iso/scars ▸ the request about porous castings | capture: The header with the days late, The problem card, the stepper, the three answer fields, the evidence drop zone and Send the answer | data: Portal user of Nordic Castings AB; the demo request on the porous CB-220 castings, status Sent and overdue

#### Procedure: answer a corrective action request

**Purpose.** The supplier sends containment, root cause and actions in a structured way.

**Navigation.** `/my ▸ Corrective Action Requests ▸ the request`

**Before you begin.** The supplier has a portal login and the request is **Sent** (Chapter 14).

**Steps**

1. Describe the containment.
2. Describe the root cause and how it was verified.
3. List the corrective actions with their dates.
4. Under **Evidence**, choose the files.
5. Click **Send the answer**.

**Result.** The page shows *Thank you, your answer was sent to us.* and the answer read-only. Inside Odoo the request is
**Answered**, the files are attached, *Answer submitted on the portal.* is in the chatter, and the follow-up activity of
the request is marked done. You then accept the answer or send it back (Chapter 14).

If the root cause or the actions are missing, the page shows:

> Record the supplier's root cause and corrective actions.

### Suppliers: certificates

**Certificates** (`/my/iso/certificates`) lists the supplier's certificates on file: **Certificate**, **Number**,
**Expires** and **Status**:

| Status | Meaning |
|---|---|
| **Being checked** | Uploaded but not yet verified by you |
| **Expired** | Past its expiry date |
| **Expiring** | Expires soon |
| **Valid** | Verified and in date |

When the supplier is on the approved supplier list (not disqualified), the page has a card **Upload a renewed
certificate** with **Certificate** (required), **Number**, **Issued by**, **Expires on** (required) and **File (PDF or
image, 10 MB)** (required), and an **Upload** button.

#### Procedure: upload a renewed certificate

**Purpose.** The supplier sends their new ISO certificate before the old one expires.

**Navigation.** `/my ▸ My Certificates`

**Before you begin.** The supplier has a portal login and an approval that is not disqualified (Chapter 14).

**Steps**

1. Under **Upload a renewed certificate**, type the **Certificate**, for example *ISO 9001:2015*.
2. Type the **Number** and **Issued by**.
3. Set **Expires on**.
4. Choose the **File**.
5. Click **Upload**.

**Result.** The page shows *Thank you: we check the certificate and add it to your file.* and the certificate with the
status **Being checked**. Inside Odoo the certificate is on the supplier's approval, not verified and marked as
submitted on the portal, and the approval's owner gets an activity *Check the certificate name uploaded by supplier*.

If a required entry is missing:

> Give the certificate's name, its expiry date and the file.

### Suppliers: evaluations

**Evaluations** (`/my/iso/evaluations`) lists the supplier's finished evaluations, newest first: **Period**,
**Quality**, **Delivery**, **Responsiveness**, **Score** (with a small bar) and **Grade**. With none, it reads *No
evaluation yet.* The
supplier can only read them. Chapter 14 describes how evaluations are made.

### What portal users cannot do

| They cannot | Because |
|---|---|
| See another company's records | They read only records of their own company |
| Change a complaint after sending it, other than reacting to the answer | The pages write only a fixed list of fields |
| Answer a request that is not **Sent** | The form shows only while it is **Sent** |
| See your internal notes, costs, root cause analyses or the audit trail | These are not on the portal |

## 21.4 Who may do what

| Task | Who |
|---|---|
| Generate an evidence pack, see own exports | ISO **Manager**, **Administrator** |
| Create a share (**Share with Auditor**), change or revoke it | ISO **Manager**, **Administrator** |
| Delete a share | ISO **Administrator** |
| Read the shared evidence | Whoever holds an active link, without a login |
| See **Evidence share viewed** entries | ISO **Auditor**, **Manager**, **Administrator** (Audit Trail) |
| File complaints and react to answers on the portal | Portal users of the customer company |
| Answer requests, upload certificates, read evaluations on the portal | Portal users of the supplier company |

{{PART|VIII|Integrity|Electronic signatures, record locks and the sealed audit trail.}}

# 22 Signatures, locks and the audit trail

ISO 9001 clause 7.5.3 asks you to protect documented information against loss of integrity and unintended alteration, and
to keep it as evidence. ISO Compliance does this with three mechanisms that work in every chapter of this manual:

| Mechanism | What it does |
|---|---|
| **Electronic signatures** | Key steps ask for your login and password (and, if set, an authenticator code). The signature records who, when, what it means, why, and a fingerprint of the values signed. |
| **Locks** | A record in a final status (closed, approved, effective…) refuses changes and deletion. Only a signed reopen lifts the lock. |
| **Audit trail** | Every status change, signature and, depending on the setting, field change is written to an append-only trail. Entries are chained into seals every minute, checked every night and anchored outside the database. |

The design follows the usual rules for electronic records and signatures (such as US FDA 21 CFR Part 11): a signature is
re-entered each time, is bound to what was signed, and cannot be changed or removed. The settings that govern all three are
in `ISO Compliance ▸ Configuration ▸ Settings` (Chapter 4, sections 4.4, 4.5 and 4.9).

## 22.1 When a step needs a signature

A step asks for a signature when its signature meaning is ticked in **Signature Required For** (Chapter 4, section 4.4).
By default all meanings are ticked. Three kinds of step always ask, whatever the setting:

- approving a document version on its approval route (Chapter 8);
- approving a disposal request (Chapter 8);
- reopening a locked record (section 22.8).

| Meaning | Typical steps |
|---|---|
| **Reviewed** | **Review OK** on a document version |
| **Approved** | Approving a document version, a policy, a disposition, a supplier, a change request, an emergency plan, a transition, a supplier's corrective action plan; closing an audit or a management review; applying a signed settings change |
| **Verified** | A corrective action found effective, an out-of-tolerance assessment decided, a compliance evaluation done, a supplier corrective action request closed |
| **Closed** | Closing a nonconformity, a complaint, a change request or an incident |
| **Accepted risk** | Moving a risk whose treatment is *accept* to monitoring |
| **Reopened** | Reopening a locked record |

You may sign only a step you are allowed to do: the signature does not grant rights. The step's own checks run before the
**Sign** window opens, so you never type your password for a step that would be refused. They run again when you click
**Sign**.

## 22.2 The Sign window

| Field | Meaning |
|---|---|
| (red banner) | Shown after a failed attempt: *Wrong login, password or code. Nothing was signed.* |
| **Record** | The record you sign. |
| **Meaning** | What your signature means, for example *Approved*. |
| **New Status** | The status the record moves to when you sign. Shown when the step changes the status. |
| **You Sign These Values** | The values your signature covers, one per line (for example the title, severity and containment of a nonconformity). A dash means the field is empty. |
| **Reason** | Required. Why you sign, in a few words. Stored with the signature and in the trail. |
| **Login** | Your own login. Another person's login counts as a failed attempt. |
| **Password** | Your password. |
| **Authenticator Code** | The six-digit code from your authenticator app. Shown when a code is required (section 22.3). |

Under the fields the window explains: *Your signature records your name, the date and time, its meaning and your reason, and
is bound to the values shown above. It is equivalent to your handwritten signature.* The buttons are **Sign** and
**Cancel**. The login, password and code are checked and never stored.

### Procedure: sign a step

**Purpose.** Carry out a step that needs your electronic signature. The example approves a document version.

**Navigation.** `ISO Compliance ▸ Resources ▸ Versions in Progress`

**Before you begin.** You need the right to do the step; for the example, an approval step on the version (the demo route
**Standard approval** asks any **Manager**). If an authenticator code is required, set up two-factor authentication first
(section 22.3).

**Steps**

1. Open `ISO Compliance ▸ Resources ▸ Versions in Progress`.
2. Click the version in **In Approval**, for example *Purchasing and supplier approval, Rev. 2*.
3. Click **Approve**. The **Sign** window opens.
4. Check **Record**, **Meaning** and **You Sign These Values**.
5. In **Reason**, type for example *Approved for use*.
6. In **Login**, type your login.
7. In **Password**, type your password.
8. If **Authenticator Code** is shown, type the code from your app.
9. Click **Sign**.

**Result.** The window closes and the step is done: here the approval line is signed and, once every step of the route is
approved, the version becomes **Approved**. The **Signatures** smart button on the record counts one more. The trail holds a
**Signed** entry and, when the status changed, a **Status change** entry with your reason.

If you click **Cancel**, nothing is signed and nothing changes.

![FIG-22-01] caption: The Sign window | shoot: Screenshot the Sign window opened from Approve | nav: ISO Compliance ▸ Resources ▸ Versions in Progress ▸ Purchasing and supplier approval, Rev. 2 ▸ Approve | capture: Record, Meaning Approved, You Sign These Values, Reason, the Confirm It Is You section with Login and Password, the text below and the Sign and Cancel buttons | data: Demo version "Purchasing and supplier approval" Rev. 2 in In Approval, logged in as admin

## 22.3 Authenticator code

The **Sign** window asks for an **Authenticator Code** when any of these is true:

- you have switched on two-factor authentication on your own account (then the code is always asked);
- **Authenticator Code for Signers** is ticked in Settings;
- **Field History** is *Regulated* in Settings.

When a code is required and you have not set up two-factor authentication, signing is refused:

> Set up two-factor authentication on your account before signing.

### Procedure: set up two-factor authentication

**Purpose.** Be able to sign when an authenticator code is required.

**Navigation.** Avatar (top right) ▸ **My Preferences**

**Before you begin.** Install an authenticator app on your phone (for example Google Authenticator or Microsoft
Authenticator).

**Steps**

1. Click your avatar, then **My Preferences**.
2. Open the **Security** tab.
3. Click **Enable 2FA**.
4. Follow Odoo's steps: confirm your password, scan the QR code with the app, type the code the app shows and activate.

**Result.** Odoo asks for a code at each login, and the **Sign** window shows **Authenticator Code** every time you sign.

## 22.4 Failed signatures and the lockout

Every attempt to sign, successful or not, is recorded as a signature attempt. A failed attempt (wrong login, password or
code):

- shows the **Sign** window again with *Wrong login, password or code. Nothing was signed.*;
- writes a **Failed signature** entry to the audit trail;
- counts towards the lockout.

When a user reaches the number of **Failed Signatures Before Lockout** in a row within the **Lockout Window (Minutes)**
(default 3 within 15 minutes), signing is blocked for that user:

> Signing is blocked after too many failed attempts. Try again later or ask an administrator.

Every ISO Administrator gets a To-Do activity *Signing locked for* *user*, noting the record of the last failure. A
successful signature resets the count. The block lifts by itself once fewer failures than the limit fall within the window,
counted back from now. There is no button to lift it sooner.

### Procedure: review signature attempts

**Purpose.** See who tried to sign, when and from where, for example after a lockout activity.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Signature Attempts`

**Before you begin.** You need the ISO **Administrator** role.

**Steps**

1. Open `Configuration ▸ Signature Attempts`.
2. Read the columns **When**, **User**, **Succeeded** and **IP Address**. Failed attempts
   are shown in red.

**Result.** You see every attempt. Attempts cannot be created, changed or deleted by hand.

![FIG-22-02] caption: A failed attempt in the Sign window | shoot: Screenshot the Sign window after typing a wrong password | nav: ISO Compliance ▸ Quality ▸ Complaints ▸ Paint damage on 6 frames ▸ Reopen ▸ Sign with a wrong password | capture: The red banner "Wrong login, password or code. Nothing was signed." above the fields | data: Demo complaint "Paint damage on 6 frames", logged in as admin

![FIG-22-03] caption: The signature attempts with a failure in red | shoot: Screenshot the Signature Attempts list | nav: ISO Compliance ▸ Configuration ▸ Signature Attempts | capture: The list with the failed attempt in red and a later successful one | data: After FIG-22-02 and one successful signature

## 22.5 Signatures on a record

Signable records show two things:

| Item | Meaning |
|---|---|
| **Signatures** smart button | The number of signatures on the record. Shown when there is at least one; opens the list of those signatures. |
| **Signature** field | *Signature valid*: the values covered by the latest signature are unchanged. *Signature broken*: at least one of those values changed after signing. Hidden while the record is *Not signed*. |

A signature is bound to the values in **You Sign These Values**: the app stores a hash (fingerprint) of them. A locked
record cannot change, so a broken signature means the record was reopened and edited, or changed outside the app. A
reopened and edited record is signed again at its next signed step, and the new signature is the latest.

### The signature record

| Field | Meaning |
|---|---|
| (red banner) | *The signed values changed after this signature: the signature is broken.* Shown when **Still Valid** is unticked. |
| **Record** | The record signed, by name at the time of signing. |
| **Meaning** | What the signature means. |
| **Reason** | The reason the signer typed. |
| **Signed By** | The signer. |
| **Signed At** | Date and time of signing, in your time zone. |
| **Method** | *Login and password*, *Login, password and authenticator code*, *Qualified electronic signature* or *Odoo Sign* (with the Sign connection, Chapter 24), or *Demo data (no identity check)* for the signatures of the demo data. |
| **Still Valid** | Ticked while the signed values are unchanged. |
| **Company** | Shown with several companies. |
| **What Was Signed** | The fields the signature covers, by their labels. |
| **Content Hash** | The SHA-256 hash of the signed values. |

### Procedure: review signatures

**Purpose.** Find who signed what, for example to show an auditor the approvals of a period.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Signatures`

**Before you begin.** Any ISO role. You see the signatures of the companies selected in the company switcher.

**Steps**

1. Open `ISO Compliance ▸ Reporting ▸ Signatures`. The list shows **Signed At**, **Signed By**, **Meaning**,
   **Record**, **Reason**, **Still Valid** and, optionally, **Method**.
2. To narrow the list, type in the search box and choose **Record**, **Signed By** or **Meaning**, or use the **Date**
   filter.
3. To group, choose **Meaning** or **Signed By** under **Group By**.
4. Click a line to open the signature.

**Result.** The signature form with its fields above. From a record, the **Signatures** smart button opens the same list
limited to that record.

![FIG-22-04] caption: The Signatures report | shoot: Screenshot the Signatures list | nav: ISO Compliance ▸ Reporting ▸ Signatures | capture: Columns Signed At, Signed By, Meaning, Record, Reason, Still Valid; several meanings visible | data: claude_iso20_manual demo signatures (Mitchell Admin, "Approved for use", "Customer accepted the replacement")

![FIG-22-05] caption: One signature | shoot: Screenshot a signature form | nav: ISO Compliance ▸ Reporting ▸ Signatures ▸ the Closed signature of "Paint damage on 6 frames" | capture: Record, Meaning, Reason, Signed By, Signed At, Method, Still Valid, Company, What Was Signed, Content Hash | data: Demo complaint "Paint damage on 6 frames", reason "Customer accepted the replacement"

### Signature meanings

`ISO Compliance ▸ Configuration ▸ Signature Meanings` lists the meanings with **Meaning** and **Code** in an
editable list. An Administrator may rename a meaning (the name printed on signatures and in the **Sign** window) and reorder
them by dragging the handle. Do not change a **Code**: the steps find their meaning by its code, and a changed code breaks
the step. Each code exists once:

> Each meaning code exists once.

Meanings cannot be deleted. A new meaning is not used by any step; it only appears in **Signature Required For**.

## 22.6 How statuses change

Every ISO record with a status follows the same rules, whichever way the change is attempted: a button, dragging a card in
a kanban view, an import, an automated action or an integration.

| Rule | Message |
|---|---|
| A new record always starts in its first status (for example **Raised** for a nonconformity), whatever status an import gives it. | — |
| A record moves only along the steps its workflow allows. | "*record* cannot go from *status* to *status*." |
| A step that needs a signature can only be done through its button and the **Sign** window. | "Moving *record* to *status* needs a signature." |
| The status cannot be changed in the same save as other fields (for example in an import file). | "Change the status on its own, then edit the other fields." |
| Each step has its own checks, described in the chapter of the record. | The step's message |
| Only a record still in its first status can be deleted; the others are cancelled or archived. | "Only records still in their first status can be deleted. Archive the others instead." |

Every status change writes a **Status change** entry to the trail with the old status, the new one and the reason (the
signature reason for a signed step). The status bar is also tracked in the record's chatter.

## 22.7 Locks

A record in a locked status shows all its fields read-only and refuses edits and deletion. The table lists the locked
statuses and where a reopen takes the record.

| Record | Locked in | Reopen moves it to | Button |
|---|---|---|---|
| Nonconformity | Closed, Cancelled | Action | **Reopen** (on Closed) |
| Root cause analysis | Concluded | Analysing | **Reopen** |
| Corrective action | Effective, Cancelled | Checking | **Reopen** (on Effective) |
| Complaint | Closed, Cancelled | Investigating | **Reopen** (on Closed) |
| Supplier corrective action request | Closed, Cancelled | Accepted | **Reopen** (on Closed) |
| Risk | Closed | Assessed | **Reopen** |
| Opportunity | Realised, Rejected | Evaluated | **Reopen** |
| Objective | Achieved, Missed, Cancelled | In Progress | **Reopen** |
| Change request | Closed, Rejected | Verifying | **Reopen** (on Closed) |
| Concern | Closed | Investigating | **Reopen** |
| Training session | Evaluated, Cancelled | Held | **Reopen** (on Evaluated) |
| Audit | Closed, Cancelled | Reporting | **Reopen** (on Closed) |
| Management review | Closed, Cancelled | Held | **Reopen** (on Closed) |
| Compliance obligation | Retired | In Force | **Reopen** |
| Emergency plan | Approved, Retired | Under Revision | **Revise** (on Approved) |
| Environmental aspect | Obsolete | Evaluated | **Reopen** |
| Hazard | Obsolete | Assessed | **Reopen** |
| Incident | Closed, Cancelled | Actions | **Reopen** (on Closed) |
| Supplier evaluation | Done | Draft | No button |
| Policy | Approved, Communicated, Superseded | — | Write a new policy (Chapter 6) |
| Document version | Approved, Effective, Superseded, Obsolete | — | Start a new revision (Chapter 8) |
| Disposition, calibration, out-of-tolerance assessment, compliance evaluation, drill, worker consultation, transition assessment, disposal request, signed settings change | Their final and cancelled statuses | — | Cannot be reopened; record a new one |

Some things stay possible on a locked record:

- the chatter: messages, notes, followers and activities;
- the **Clauses** a record is evidence for (linking it to clauses does not change it);
- moving on along the workflow, for example a policy from **Approved** to **Communicated**;
- a few fields per record that are filled after the lock: on a policy **Communicated On**, **Communicated To**, **Next
  Review** and **Controlled Document**; on a complaint **Satisfaction**; on an audit **Evidence**; on a change request
  **Verification Result**; on a disposition **Carried Out On**, **How It Was Carried Out**, **Conformity Verified Again**
  and **Execution Document**; on a drill **Photos and Reports**; on a compliance evaluation **Evidence Files**;
- archiving or deleting it through a disposal request with two Administrator approvals, when its retention period is over
  (Chapter 8).

Anything else is refused:

> *record* is locked. Reopen it to change: *fields*

> Locked records cannot be deleted.

## 22.8 Reopening a locked record

Reopening needs three things: membership of the group in **Who May Reopen** (default **Administrator**, Chapter 4), a
reason, and a signature with the meaning **Reopened**. The person also needs the right to edit the record. Reopening moves
the record to the status in the table above; it can then be corrected and taken through its steps again, with new
signatures.

### Procedure: reopen a locked record

**Purpose.** Correct a closed or approved record, leaving a signed reason in the trail.

**Navigation.** The record's form, for example `ISO Compliance ▸ Quality ▸ Complaints`

**Before you begin.** You are in the **Who May Reopen** group (by default the ISO **Administrator** role). The record is in
a locked status with a **Reopen** (or **Revise**) button.

**Steps**

1. Open `ISO Compliance ▸ Quality ▸ Complaints`.
2. Click the closed complaint, for example *Paint damage on 6 frames*.
3. Click **Reopen**. The **Sign** window opens with **Meaning** *Reopened* and **New Status** *Investigating*.
4. In **Reason**, type why the record is reopened, for example *Customer reports two more damaged frames*.
5. Type your **Login** and **Password**, and the **Authenticator Code** if shown.
6. Click **Sign**.

**Result.** The complaint is in **Investigating** and its fields can be edited again. The trail holds a **Signed** entry
with the meaning *reopened* and your reason, and a **Status change** entry from **Closed** to **Investigating**. The earlier
closing signature stays in the list of signatures; once you change a signed value, the record shows **Signature broken**
until it is closed and signed again.

These messages can appear:

| Message | Cause |
|---|---|
| "You are not allowed to reopen records." | You are not in the **Who May Reopen** group. |
| "This record cannot be reopened." | The record is not locked any more, or the target status does not match. Reload the page. |
| "Only locked records can be reopened." | The record is not in a locked status, or its kind of record cannot be reopened. |

![FIG-22-06] caption: A closed, locked complaint with its Reopen button | shoot: Screenshot the closed complaint | nav: ISO Compliance ▸ Quality ▸ Complaints ▸ Paint damage on 6 frames | capture: Status bar on Closed, the Reopen button, read-only fields, the Signatures smart button and Signature valid | data: Demo complaint "Paint damage on 6 frames"

![FIG-22-07] caption: Reopening asks for a reason and a signature | shoot: Screenshot the Sign window after Reopen | nav: ISO Compliance ▸ Quality ▸ Complaints ▸ Paint damage on 6 frames ▸ Reopen | capture: Meaning Reopened, New Status Investigating, Reason filled in, Login and Password | data: Demo complaint "Paint damage on 6 frames", logged in as admin

## 22.9 The audit trail

The audit trail is the record of everything that happened to the ISO records. It is written by the system only: nobody can
add, change or delete an entry.

### What is written

| Event | Written when |
|---|---|
| **Created** | A record is created, with the values of its recorded fields |
| **Changed** | A recorded field changes, with the old and new value |
| **Deleted** | A record is deleted, with its name and last values |
| **Status change** | The status changes, with the old and new status and the reason |
| **Signed** | A signature is made, with its meaning, reason, method and content hash |
| **Failed signature** | A signing attempt fails |
| **Settings changed** | One of the eight integrity settings changes (Chapter 4, section 4.9) |
| **Anchor exported** | The daily anchor is made (section 22.11) |
| **Integrity verified** | The trail is checked, with the result |
| **Maintenance** | A disposal request archives or deletes records |
| **Exported** | An evidence pack is exported (Chapter 21) |
| **Evidence share viewed** | An external auditor opens a shared link, with the IP address (Chapter 21) |
| **Deadline missed** | A complaint is acknowledged late (Chapter 13) |
| **Repeat detected** | A nonconformity is flagged as a repeat (Chapter 11) |
| **Group change** | Listed, but not written by this version |

Which field changes are recorded depends on **Field History** in Settings, for the company you are working in:

| Field History | Created, Changed and Deleted entries hold |
|---|---|
| *Minimal: status changes and signatures* | No field values; the entries still show that a record was created or deleted. |
| *Standard: key fields of each record* | The fields that matter for each kind of record, for example on a nonconformity the title, description, severity, process, owner, containment and root cause. |
| *Regulated: every stored field* | Every stored field, except lists of lines and chatter fields. Every signer must also enter an authenticator code. |

Status changes, signatures and the other events are written with every profile. The trail records the values even where the
person who made the change may not read them (for example costs).

**Done By** says who acted: *User*, *Scheduled action*, *Portal*, *Public form*, *System* or *Evidence share*. **User** is always the Odoo user under whose account it happened.

### The trail entry

| Field | Meaning |
|---|---|
| **When** | Date and time of the event, in your time zone. |
| **User** | The Odoo user. |
| **Done By** | The kind of actor (above). |
| **Actor Reference** | The actor's identifier, for example the user's number or the agent's name. |
| **Event** | The event (above). |
| **Kind of Record** | The kind of record, for example *Customer Complaint*. |
| **Record ID** | The record, by its reference and name. |
| **Company** | Shown with several companies. |
| **Seal** | The seal that holds the entry; empty for the first minute after the event. |
| **Entry Hash** | The SHA-256 hash of the entry. |
| **What Happened** | The event in plain words, one line per field: its label and value, for example *Status: Responded → Closed*. In developer mode the stored entry itself shows under **Stored Entry**. |

### Procedure: look up the history of a record

**Purpose.** See everything that happened to one record, for example during an audit.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Audit Trail`

**Before you begin.** You need the **Auditor**, **Manager** or **Administrator** role. Open the record first and note the
number at the end of the web address (the record ID).

**Steps**

1. Open `ISO Compliance ▸ Reporting ▸ Audit Trail`. The newest entries are at the top.
2. In the search box, type the kind of record, for example *complaint*, and choose **Search Kind of Record for: …**.
3. Type the record ID and choose **Search Record ID for: …**.
4. To see only part of the history, open the filter menu and choose **Field Changes**, **Status Changes**, **Signatures**
   or **Integrity**, or set the **Date** filter.
5. To group, choose **Event**, **User** or **Day** under **Group By**.
6. Click an entry to read **What Happened**.

**Result.** The list of entries for the record, with **When**, **User**, **Event**, **Kind of Record**, **Record ID** and
**Seal**. The **Not Sealed Yet** filter shows the entries of the last minute that wait for the sealer. You can also search
the stored details, for example for a word in a reason.

![FIG-22-08] caption: The audit trail of one complaint | shoot: Screenshot the Audit Trail list searched on the complaint | nav: ISO Compliance ▸ Reporting ▸ Audit Trail ▸ search Kind of Record *complaint* and its Record ID | capture: Created, Status change and Signed entries with their Seal | data: Demo complaint "Paint damage on 6 frames"

![FIG-22-09] caption: One trail entry | shoot: Screenshot a Status change entry | nav: ISO Compliance ▸ Reporting ▸ Audit Trail ▸ a Status change entry of the complaint | capture: When, User, Done By, Event, Kind of Record, Record ID, Seal, Entry Hash and What Happened with the status change and reason | data: The Closed status change of "Paint damage on 6 frames"

### Procedure: print a trail extract

**Purpose.** Give an auditor a printed, readable extract of the trail, for example the history of one record.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Audit Trail`

**Before you begin.** You need the **Auditor**, **Manager** or **Administrator** role.

**Steps**

1. Search and filter the entries you want, as in the previous procedure.
2. Tick the entries to print. To take every entry shown, tick the box in the list header.
3. Click **Print ▸ Audit Trail Extract**.

**Result.** A PDF in landscape downloads, named *Audit Trail Extract* (*Audit trail extract* for a single entry). The page
header shows the range of entry numbers as the reference, and *Verified* or *Not verified* as the status. The first page
names the company, the number of entries and their first and last time (UTC), and shows *Integrity check passed* or
*Integrity check not passed*. It shows the number of entries, of sealed entries and of users, the result and date of the
last integrity check, the last seal of the chain and its fingerprint. Then comes one row per entry, oldest first:
**#**, **When (UTC)**, **User**, **Record** (its name and kind), **Event**, **Details and entry fingerprint** and **Seal**.
The details print in plain words, field label and value, for example *Status: Open → Closed* and *Reason: …*; after six
lines the rest is counted as *and N more*.

> [!NOTE] The integrity result on the extract is the company's last check (section 22.10), not a new check of the printed
> entries. Run **Verify Now** first when the auditor needs a fresh result.

![FIG-22-12] caption: A printed trail extract | shoot: Screenshot the first page of the Audit Trail Extract PDF | nav: ISO Compliance ▸ Reporting ▸ Audit Trail ▸ search Kind of Record *complaint* and its Record ID ▸ select all ▸ Print ▸ Audit Trail Extract | capture: The header with the entry range and Verified, the counts, the seal fingerprint and the entries with their plain-word details | data: Demo complaint "Paint damage on 6 frames", after Verify Now in Settings

## 22.10 Seals and the nightly check

Each trail entry carries its own hash. Every minute the scheduled action **ISO: Seal Audit Trail** gathers the new entries
of each company (up to 10,000 at a time) into a seal:

```
Seal n:  Entries Hash      = hash of the entries in the seal (their numbers and hashes)
         Previous Seal Hash = Seal Hash of seal n-1   (64 zeros for seal 1)
         Seal Hash          = hash of (Previous Seal Hash, company, n, Entries Hash)
```

Each seal includes the hash of the one before it, so the seals form a chain. Changing, adding or removing a single entry
anywhere breaks the chain from that point on.

Every night the scheduled action **ISO: Verify Audit Trail** recomputes, for each company, every entry hash, every seal and
the whole chain, compares the seals with the anchors (section 22.11), and looks for entries unsealed for more than an hour.
The result shows under **Integrity Check** in Settings: **Passed** or **FAILED**, the date and the message. The check itself
is written to the trail as **Integrity verified**. When it fails, every ISO Administrator with an email address receives
*ISO audit trail check FAILED:* *company*, with the problems found.

| Problem reported | Meaning |
|---|---|
| "Seal *n* is missing." | A seal number is skipped. |
| "The chain is broken before seal *n*." | The seal does not include the hash of the seal before it. |
| "Entry *n* was changed after it was written." | An entry's content no longer matches its hash. |
| "Entries were added to or removed from seal *n*." | The entries of the seal no longer match its entries hash. |
| "Seal *n* was changed after it was written." | The seal's own hash no longer matches. |
| "Seal *n* no longer matches the anchor of *date*." | The seal differs from the copy sent out that day. |
| "*n* entries are still unsealed after an hour: check the sealer." | The sealing scheduled action is not running. |

A passed check reads *N entries in N seals verified.*

### Procedure: check the trail now

**Purpose.** Run the integrity check at once, for example before an external audit.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings`

**Before you begin.** You need the ISO **Administrator** role and **Administration: Settings**. Select the company in the
company switcher.

**Steps**

1. Scroll to the **Audit Trail** block.
2. Under **Integrity Check**, click **Verify Now**.

**Result.** Waiting entries are sealed first, then the trail of the company is checked. A green notification reads *Audit
trail verified: N entries in N seals.*, or a red one *Audit trail check FAILED. See the last check result.* The page reloads
with the new **Passed** or **FAILED** line and message.

### Procedure: seal waiting entries now

**Purpose.** Seal the latest entries without waiting for the next minute, for example before exporting evidence.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings`

**Before you begin.** As for the previous procedure.

**Steps**

1. Scroll to the **Audit Trail** block.
2. Under **Integrity Check**, click **Seal Now**.

**Result.** A notification reads *N trail entries sealed.* Seal Now seals the waiting entries of all companies.

### The seals screen

`ISO Compliance ▸ Configuration ▸ Seals` (Administrator) lists the seals with **Seal No.**, **Sealed At**, **Entries**, **Seal Hash** and, optionally, **First Entry** and **Last Entry**. The form adds **Entries Hash** and
**Previous Seal Hash**. Auditors reach a seal through the **Seal** field of a trail entry.

![FIG-22-10] caption: The chain of seals | shoot: Screenshot the Seals list | nav: ISO Compliance ▸ Configuration ▸ Seals | capture: Seal No., Sealed At, Entries and Seal Hash for several seals | data: claude_iso20_manual after a few minutes of use

### Procedure: respond to a failed check

**Purpose.** Handle a **FAILED** integrity check without destroying evidence.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Settings` and `ISO Compliance ▸ Configuration ▸ Integrity`

**Before you begin.** You received the *ISO audit trail check FAILED* email, or Settings shows **FAILED**. You need the ISO
**Administrator** role.

**Steps**

1. In Settings, read the message under **Integrity Check**. It names the seals or entries concerned.
2. If the only problem is entries still unsealed after an hour, open `Settings ▸ Technical ▸ Scheduled Actions` (developer
   mode) and check that **ISO: Seal Audit Trail** is active (Chapter 28). Then click **Verify Now**.
3. For any other problem, open `Configuration ▸ Seals` and `Anchors` and compare the **Seal Hash** of the seals
   named with the anchor emails you kept.
4. Change nothing in the trail. Contact your Odoo administrator and keep the email and the anchors for the investigation.

**Result.** You know from which seal the trail can no longer be trusted. The anchors outside the database show which
version of each seal is genuine.

## 22.11 Anchors

Every night the scheduled action **ISO: Anchor Audit Trail** copies the latest seal hash of each company into an anchor,
once a day, and emails it to the **Anchor Email** of Settings (Chapter 4). The email, *ISO audit trail anchor:* *company*,
*date*, holds the company, the date, the seal number and the seal hash, and asks you to keep it. Without an anchor email the
anchor stays in the database only, which proves less.

`ISO Compliance ▸ Configuration ▸ Anchors` (Administrator) lists **Date**, **Seal No.**, **Seal Hash**, **Sent
To** and **Sent At**. Each anchor is also in the trail as **Anchor exported**.

Because the anchor email leaves the database, someone who rewrote the trail and all its seals would still not match the
hashes already in your mailbox: the nightly check reports "Seal *n* no longer matches the anchor of *date*.", and you can
compare by hand.

![FIG-22-11] caption: The daily anchors | shoot: Screenshot the Anchors list | nav: ISO Compliance ▸ Configuration ▸ Anchors | capture: Date, Seal No., Seal Hash, Sent To and Sent At | data: claude_iso20_manual with an Anchor Email set and at least one night passed

## 22.12 What can never be changed

| Record | Change | Delete | Protected by |
|---|---|---|---|
| Audit trail entries | Never (only their **Seal** is set, once) | Never | The app and the database |
| Seals | Never | Never | The app and the database |
| Signatures | Never | Never | The app and the database |
| Signature attempts | Never | Never | The app |
| Anchors | Never | Never | The app |
| Locked records | Only after a signed reopen | Only through a disposal request | The app |
| Signed settings changes, once **Applied** or **Cancelled** | Never | Never | The app |

None of these can be created by hand either: trail entries, seals, anchors, signatures and attempts are written by the
system and the **Sign** window only.

> [!WARNING] The protection is part of the database itself: a direct SQL change to the trail, the seals or the signatures
> is refused, and a change made around it is found by the nightly check. Never try to "repair" the trail. A broken chain is
> evidence of tampering and stays visible for every later audit.

These messages appear when something tries anyway:

| Message | Record |
|---|---|
| "Audit trail entries are written by the system only." / "Audit trail entries cannot be changed." / "Audit trail entries cannot be deleted." | Trail entry |
| "Seals are written by the sealer only." / "Seals cannot be changed." / "Seals cannot be deleted." | Seal |
| "Anchors are written by the system only." / "Anchors cannot be changed." / "Anchors cannot be deleted." | Anchor |
| "Signatures are created by the signature wizard only." / "Signatures cannot be changed." / "Signatures cannot be deleted." | Signature |
| "Signature attempts are recorded by the signature wizard only." / "Signature attempts cannot be changed." / "Signature attempts cannot be deleted." | Signature attempt |

## 22.13 Messages of the Sign window

| Message | Cause and fix |
|---|---|
| "Give the reason for your signature." | **Reason** is empty. Type a reason. |
| "Wrong login, password or code. Nothing was signed." | Shown in the window. Type your own login, your password and a fresh code. Counts towards the lockout. |
| "Signing is blocked after too many failed attempts. Try again later or ask an administrator." | Lockout (section 22.4). Wait for the window to pass. |
| "Set up two-factor authentication on your account before signing." | A code is required (section 22.3). |
| "This signature does not match the requested step." | The record changed status meanwhile. Close the window and reload the record. |
| "The record to sign no longer exists." | The record was deleted meanwhile. |
| "Unknown signature meaning." | The meaning's code was changed under Signature Meanings. Restore it. |
| "You are not allowed to reopen records." / "This record cannot be reopened." | Section 22.8. |

{{PART|IX|Connections|The connections with Odoo Community and Enterprise apps.}}

# 23 Connections with Community apps

ISO Compliance works on its own. When you also use other Odoo apps, small connection modules link the two, so that
an ISO record can point at the order, product, lot or employee it is about, and so that people in those apps can raise
an ISO record without leaving their screen. This chapter covers the nine connections with apps of Odoo Community.
Chapter 24 covers the connections with Odoo Enterprise apps.

## 23.1 How a connection installs

Each connection is a separate module. You do not have to install it yourself.

| Way | What happens |
|---|---|
| By itself | When ISO Compliance and the Odoo app a connection needs are both installed, Odoo installs the connection at once, in whichever order you installed the two. |
| From Settings | `Settings ▸ ISO Compliance ▸ Connections with Odoo Apps` has one tick box per connection. Ticking it and clicking **Save** installs the connection and, with it, the Odoo app it needs (section 4.8). |

The table lists the nine connections, the tick box in Settings and what makes each install by itself.

| Connection | Tick box in Settings | Installs by itself when |
|---|---|---|
| ISO Compliance - Products | **Products Connection** | the Products module is installed (Inventory, Sales or Purchase bring it) |
| ISO Compliance - Sales and Purchase | **Sales and Purchase Connection** | Sales and Purchase are both installed |
| ISO Compliance - Inventory | **Inventory Connection** | Inventory is installed |
| ISO Compliance - Manufacturing | **Manufacturing Connection** | Manufacturing is installed |
| ISO Compliance - Employees and Skills | **Employees and Skills Connection** | Employees is installed with Skills Management (Odoo adds Skills Management to Employees by itself) |
| ISO Compliance - Maintenance | **Maintenance Connection** | Maintenance is installed |
| ISO Compliance - Surveys | **Surveys Connection** | Surveys is installed |
| ISO Compliance - Website | **Website Connection** | Website is installed |
| ISO Compliance - Dashboards | **Dashboards Connection** | Dashboards is installed |

Some connections build on others: Sales and Purchase, and Inventory, need the Products connection; Manufacturing needs
the Inventory connection. Odoo installs the one needed first.

> [!NOTE] Settings can only install a connection whose module is on the server. When one is missing, the line
> **Not on the Server** appears at the top of the block and names it. Copy the missing ISO Compliance modules into the
> addons path of the server, update the apps list, and open Settings again.

![FIG-23-01] caption: The Connections with Odoo Apps block in Settings | shoot: Screenshot the connections block of the ISO Compliance settings | nav: Settings ▸ ISO Compliance ▸ Connections with Odoo Apps | capture: The nine tick boxes with their help texts, all ticked | data: claude_iso20_manual, every Community connection installed

## 23.2 Products

**What it connects.** Products of Odoo to nonconformities, dispositions, complaints and supplier approvals. The
product fills in the item reference, so repeat nonconformities on the same product are found (ISO 9001 clause 8.7
and 10.2). Product categories describe what a supplier is approved for (clause 8.4).

**How it installs.** By itself with the Products module, or with **Products Connection** in Settings.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Nonconformity form, before **Item Reference** | **Product** | Choosing a product fills **Item Reference** with the product's internal reference (or its name when it has none), **Unit** with the product's unit, and **Item Description** with the product's name when it is empty. Changes are tracked in the chatter. |
| Nonconformity form, **Dispositions** tab | **Product** column | The product of each disposition. A new disposition takes the nonconformity's product and its unit. Read-only once the disposition is no longer **Proposed**. |
| Nonconformity list and search | **Product** column and search field | Shown by default; search nonconformities by product. |
| Disposition form, before **Items** | **Product** | As in the list; read-only once the disposition is no longer **Proposed**. |
| Complaint form, before **Item Reference** | **Product** | Fills **Item Reference** as on a nonconformity. **Raise Nonconformity** on the complaint carries the product to the new nonconformity. |
| Supplier approval form, after **Approved For** | **Approved Categories** | Product categories you may buy from this supplier. |
| Product form, smart buttons | **Nonconformities** | The nonconformities of the product (all its variants). Shown to the Reader role and above, only when there is at least one. |
| Product form, smart buttons | **Complaints** | The complaints about the product. Shown to the User role and above, only when there is at least one. |

> [!NOTE] Repeat detection compares the **Item Reference** of nonconformities (Chapter 11). With this connection the
> reference comes from the product, so two nonconformities on the same product are found as repeats without anyone
> typing the part number.

![FIG-23-02] caption: A nonconformity with its product and the reference it filled in | shoot: Screenshot the nonconformity form, top part | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ (a new nonconformity) | capture: The Product field with Item Reference, Unit and Item Description filled from it | data: A new nonconformity on any demo product with an internal reference, e.g. a product from Odoo's demo data

### Procedure: record the product on a nonconformity

**Purpose.** Tie a nonconformity to the product it is about.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities`

**Before you begin.** You need at least the Reader role to raise a nonconformity; the product must exist.

**Steps**

1. Open the nonconformity, or click **New**.
2. In **Product**, choose the product.
3. Check **Item Reference**, **Unit** and **Item Description**, which are now filled in; change them if needed.
4. Type the **Quantity Affected**.
5. Save.

**Result.** The nonconformity shows the product. It is counted on the product's **Nonconformities** smart button, and
the app checks it for repeats of the same item reference.

### Procedure: see the nonconformities of a product

**Purpose.** Check the quality history of a product.

**Navigation.** `Inventory ▸ Products ▸ Products` (or the same menu in Sales or Purchase)

**Before you begin.** You need at least the Reader role for nonconformities, the User role for complaints.

**Steps**

1. Open the product.
2. Click the **Nonconformities** smart button, or **Complaints**.

**Result.** A list of the nonconformities (or complaints) on the product. **New** in that list starts a record with the
product filled in.

### Procedure: set the approved categories of a supplier

**Purpose.** Record which kinds of product you may buy from a supplier, next to the free text **Approved For**.

**Navigation.** `ISO Compliance ▸ Quality ▸ Approved Suppliers`

**Before you begin.** You need the Auditor role or above to change a supplier approval.

**Steps**

1. Open the supplier approval.
2. In **Approved Categories**, add one or more product categories.
3. Save.

**Result.** The categories show as tags on the approval.

## 23.3 Sales and Purchase

**What it connects.** Customer complaints and nonconformities to sales orders, and supplier nonconformities and the
approved supplier list to purchase orders (ISO 9001 clauses 8.2, 8.4 and 9.1.2). A purchase order shows whether the
vendor is approved, and confirming an order from a supplier that is not approved can be blocked or recorded.

**How it installs.** By itself when Sales and Purchase are both installed, or with **Sales and Purchase Connection** in
Settings. It also installs the Products connection (section 23.2).

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Sales order, header | **Register Complaint** | Shown on a confirmed sales order to the User role and above. Opens a new complaint with the order filled in. |
| Sales order, smart buttons | **Complaints** | The complaints registered on the order. Shown when there is at least one. |
| Sales order, smart buttons | **Nonconformities** | Nonconformities whose **Related Document** is this order. Shown when there is at least one. |
| Complaint form, before **Order Reference** | **Sales Order** | Choosing an order fills **Customer** with the order's company and **Order Reference** with the customer's reference (or the order number). |
| Purchase order, after **Vendor** | **Supplier Approval** | A badge with the vendor's status on the approved supplier list: **Not evaluated**, **Being Evaluated**, **Approved**, **Approved with Conditions**, **On Probation** or **Disqualified**. Shown to the Reader role and above. |
| Purchase order, above the form | **Supplier Warning** | A yellow bar while the order is not yet confirmed, when the vendor is disqualified or overdue for re-evaluation. |
| Purchase order, header | **Raise NCR** | Shown to the User role and above once the order is past the request-for-quotation stage (**To Approve** or **Purchase Order**). |
| Purchase order, smart buttons | **Nonconformities** | Nonconformities whose **Related Document** is this order. |
| Nonconformity form | **Related Document** | Gains the choices **Sales Order** and **Purchase Order**. |
| Supplier evaluation, header | **Use the On-Time Rate** | Shown on a draft evaluation. Fills **Delivery** from Odoo's on-time delivery rate of the supplier. |
| `Settings ▸ ISO Compliance ▸ Suppliers` | **Purchase Orders** | The setting **Unapproved Suppliers on Purchase Orders**, per company (below). |

The setting decides what happens when someone confirms a purchase order for a supplier that is disqualified, or
whose **Re-evaluate By** date has passed:

| Choice | Effect |
|---|---|
| **Do not check** | Nothing. |
| **Record a warning on the order** (default) | The order is confirmed. Its chatter gets the note **Confirmed for a supplier that is not approved:** followed by the reason. |
| **Block the confirmation** | The order cannot be confirmed (message below). |

> [!NOTE] A supplier **On Probation** or **Approved with Conditions** is not flagged: you may still buy from it. A
> vendor with no approval at all (**Not evaluated**) is not flagged either. The check uses the approval of the order's
> company.

![FIG-23-03] caption: A purchase order with the supplier's approval status and the warning bar | shoot: Screenshot a request for quotation of a supplier overdue for re-evaluation | nav: Purchase ▸ Orders ▸ Requests for Quotation ▸ (the RFQ) | capture: The yellow warning bar, the Supplier Approval badge next to Vendor | data: An RFQ for Baltic Steel Trading after setting its approval's Re-evaluate By date in the past

![FIG-23-04] caption: A confirmed sales order with Register Complaint and its smart buttons | shoot: Screenshot a confirmed sales order | nav: Sales ▸ Orders ▸ Orders ▸ (a confirmed order) | capture: The Register Complaint button in the header, the Complaints and Nonconformities smart buttons | data: Any confirmed demo sales order with one complaint registered on it

### Procedure: register a complaint from a sales order

**Purpose.** Record a customer complaint about a delivered order without retyping the order details.

**Navigation.** `Sales ▸ Orders ▸ Orders`

**Before you begin.** You need the ISO User role. The order must be confirmed (status **Sales Order**).

**Steps**

1. Open the sales order.
2. Click **Register Complaint**.
3. Check **Customer**, **Sales Order** and **Order Reference**, which are filled in.
4. Type the **Subject** and the **Complaint**, and choose how it was **Received By**.
5. Save.

**Result.** A new complaint with status **New** and its own reference (CMP/…). The sales order shows a **Complaints**
smart button. The complaint is handled as in Chapter 13.

### Procedure: raise a supplier nonconformity from a purchase order

**Purpose.** Record a problem with what a supplier delivered, linked to the order.

**Navigation.** `Purchase ▸ Orders ▸ Purchase Orders`

**Before you begin.** You need the ISO User role. The order must be confirmed or waiting for approval.

**Steps**

1. Open the purchase order.
2. Click **Raise NCR**.

**Result.** A new nonconformity opens, already saved, with:

| Field | Value |
|---|---|
| **Nonconformity** | *Supplier problem:* followed by the order number |
| **Source** | **Supplier** |
| **Type** | **Product or service** |
| **Customer or Supplier** | The vendor |
| **Related Document** | The purchase order |
| **Responsible** | You |

Complete the description, product and quantity, then handle it as in Chapter 11. The order shows a
**Nonconformities** smart button.

### Procedure: choose how purchase orders are checked

**Purpose.** Decide whether orders to suppliers that are not approved are blocked, recorded or let through.

**Navigation.** `Settings ▸ ISO Compliance ▸ Suppliers ▸ Purchase Orders`

**Before you begin.** You need the ISO Administrator role. With several companies, choose the company first.

**Steps**

1. In **Unapproved Suppliers on Purchase Orders**, choose **Do not check**, **Record a warning on the order** or
   **Block the confirmation**.
2. Click **Save**.

**Result.** The choice applies to every purchase order of the company confirmed from now on.

### Procedure: take the delivery score from the on-time rate

**Purpose.** Use Odoo's own measure of on-time deliveries in a supplier evaluation instead of typing a score.

**Navigation.** `ISO Compliance ▸ Quality ▸ Evaluations`

**Before you begin.** You need the Auditor role or above. Inventory must be installed (it measures receipts). The
evaluation must be **Draft**.

**Steps**

1. Open the evaluation.
2. Click **Use the On-Time Rate**.

**Result.** **Delivery** shows the supplier's on-time delivery rate in per cent, rounded to one decimal. The total
score and grade are recalculated. Finish the evaluation as in Chapter 14.

### Rules and messages

| Message | Cause |
|---|---|
| > *order* cannot be confirmed: *supplier* is disqualified on the approved supplier list. | **Block the confirmation** is set and the vendor is disqualified. |
| > *order* cannot be confirmed: *supplier* was due for re-evaluation on *date*. | **Block the confirmation** is set and the approval's **Re-evaluate By** date has passed. |
| > The on-time delivery rate comes with Inventory: install it to use it here. | **Use the On-Time Rate** without Inventory. |
| > No receipts of *supplier* yet to measure on-time delivery. | The supplier has no received purchase lines to measure. |

## 23.4 Inventory

**What it connects.** Lots and serial numbers, transfers and warehouses to nonconformities, dispositions, complaints
and out-of-tolerance assessments. You can quarantine the affected stock from the nonconformity, follow where a lot
went, and carry out an approved disposition as a scrap, a return or a transfer (ISO 9001 clauses 8.5.2 and 8.7).

**How it installs.** By itself with Inventory, or with **Inventory Connection** in Settings. It also installs the
Products connection.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Nonconformity form, after **Product** | **Lot/Serial Number** | Shown once a product is set; offers the lots of that product. Choosing a lot of another product changes **Product** to the lot's product. |
| Nonconformity form, header | **Quarantine** | Shown to Inventory users when the nonconformity has a product and a **Quantity Affected**, until it is closed or cancelled. Creates a transfer into quarantine. |
| Nonconformity form, header | **Traceability** | Shown to Inventory users when a lot is set. Opens Odoo's traceability report of the lot. |
| Nonconformity form, smart buttons | **Transfers** | The quarantine transfers and the transfers made for its dispositions. Inventory users. |
| Nonconformity form, **Dispositions** tab | **Lot/Serial Number** column (hidden by default) and **In Inventory** row button | The button shows on approved dispositions, for Inventory users. |
| Disposition form, after **Product** | **Lot/Serial Number** | Taken from the nonconformity on a new disposition; read-only once no longer **Proposed**. |
| Disposition form, header | **Carry Out in Inventory** | Shown on an approved disposition to Inventory users. Same as **In Inventory**. |
| Disposition form | **Execution Document** | Gains the choices **Transfer** and **Scrap**; filled in by **Carry Out in Inventory**. |
| Complaint form, after **Product** | **Lot/Serial Number** | **Raise Nonconformity** carries the lot to the nonconformity. |
| Out-of-tolerance assessment, after **Tolerance (±)** | **Lots Possibly Affected** | Lots measured with the instrument while it was out of tolerance (Chapter 10). |
| Transfer form (receipt, delivery, internal), header | **Raise NCR** | Shown to the Reader role and above once the transfer is no longer draft. |
| Transfer form, smart buttons | **Nonconformities** | Nonconformities whose **Related Document** is this transfer. |
| Lot/serial number form, smart buttons | **Nonconformities** and **Raise NCR** | The lot's nonconformities; raise a new one. Reader role and above. |
| Warehouse form, after the stock location | **Quarantine Location** | Where nonconforming stock waits for its disposition. Shown when storage locations are switched on in Inventory. Created as *Quarantine* under the warehouse the first time it is needed. |
| Nonconformity form | **Related Document** | Gains the choices **Transfer** and **Lot**. |

What **Carry Out in Inventory** creates depends on the disposition's **Decision**:

| Decision | What opens | From | To |
|---|---|---|---|
| **Scrap** | Odoo's scrap form, in a dialog, filled in with product, quantity, unit, lot and the nonconformity as source document | The quarantine location when the nonconformity has a quarantine transfer and the warehouse a quarantine location; otherwise the warehouse stock | The company's scrap location |
| **Return to supplier** | A delivery to the supplier, confirmed | As above | The supplier's vendor location |
| **Use as is**, **Rework**, **Repair**, **Regrade**, **Accept under concession** | An internal transfer, confirmed | As above | The warehouse stock |

The operation becomes the disposition's **Execution Document**: the transfer at once, the scrap when you click
**Confirm** in the scrap dialog. The warehouse is the first warehouse of the nonconformity's company.

![FIG-23-05] caption: A nonconformity with its lot, the Quarantine and Traceability buttons | shoot: Screenshot the nonconformity form with product, lot and quantity set | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ (the nonconformity) | capture: Header with Quarantine and Traceability, the Transfers smart button, Product and Lot/Serial Number | data: A nonconformity raised with Raise NCR from a lot of a demo product tracked by lots

![FIG-23-06] caption: An approved disposition ready to be carried out in Inventory | shoot: Screenshot the Dispositions tab of a nonconformity | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ (the nonconformity) ▸ Dispositions | capture: An approved Scrap line with the In Inventory button | data: The same nonconformity with an approved Scrap disposition

### Procedure: raise a nonconformity from a transfer or a lot

**Purpose.** Record a problem found at receipt, in stock or at delivery, with the product, lot and quantity filled
in.

**Navigation.** `Inventory ▸ Operations ▸ Transfers` (or `Inventory ▸ Products ▸ Lots/Serial Numbers`)

**Before you begin.** You need at least the ISO Reader role. A transfer must not be in draft.

**Steps**

1. Open the transfer or the lot.
2. Click **Raise NCR**.

**Result.** A new nonconformity opens, already saved:

| Field | From a transfer | From a lot |
|---|---|---|
| **Nonconformity** | *Nonconforming goods:* and the transfer number | *Nonconforming lot* and the lot number |
| **Source** | **Supplier** for a receipt, otherwise **Product inspection** | **Product inspection** |
| **Customer or Supplier** | The transfer's partner (its company) | Empty |
| **Product**, **Lot/Serial Number** | The first product of the transfer and its first lot | The lot's product and the lot |
| **Quantity Affected** | That line's quantity done, or its demand | The lot's quantity on hand |
| **Related Document** | The transfer | The lot |
| **Type**, **Responsible** | **Product or service**, you | **Product or service**, you |

### Procedure: quarantine the affected stock

**Purpose.** Contain a nonconformity by moving the affected quantity out of usable stock (ISO 9001 clause 8.7.1).

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities`

**Before you begin.** You need the ISO User role and Inventory's **User** right. The nonconformity needs a
**Product** and a **Quantity Affected**; set the **Lot/Serial Number** when the product is tracked.

**Steps**

1. Open the nonconformity.
2. Click **Quarantine**.
3. In the transfer that opens, check the quantity and the lot.
4. Click **Validate** when the goods have been moved.

**Result.** An internal transfer from the warehouse stock to the quarantine location, with the nonconformity's
reference as source document. It shows under the **Transfers** smart button of the nonconformity. Record the
containment itself on the **Containment** tab (Chapter 11).

### Procedure: follow a lot

**Purpose.** Find where a nonconforming lot came from and where it went, for example to decide on a recall.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities`

**Before you begin.** Inventory **User** right. The nonconformity has a **Lot/Serial Number**.

**Steps**

1. Open the nonconformity.
2. Click **Traceability**.

**Result.** Odoo's traceability report for the lot: receipts, manufacturing and deliveries.

### Procedure: carry out a disposition in Inventory

**Purpose.** Turn an approved disposition into the stock operation that executes it, with a link between the two.

**Navigation.** `ISO Compliance ▸ Quality ▸ Nonconformities ▸` (the nonconformity) `▸ Dispositions`

**Before you begin.** Inventory **User** right. The disposition is **Approved** (Chapter 11). For **Return to
supplier**, the nonconformity's **Customer or Supplier** is set.

**Steps**

1. On the disposition's line, click **In Inventory** (or open the disposition and click **Carry Out in
   Inventory**).
2. For a scrap: check the dialog and click **Confirm**.
3. For a return or a transfer: check the transfer that opens and click **Validate** when the goods have moved.
4. Back on the disposition, record **Carried Out On**, **How It Was Carried Out** and, for rework or repair,
   **Conformity Verified Again**, then click **Carried Out** (Chapter 11).

**Result.** The scrap or transfer is the disposition's **Execution Document**. The disposition is **Done** once you
click **Carried Out**; Inventory does not do that for you.

### Procedure: set the quarantine location of a warehouse

**Purpose.** Use your own location for nonconforming stock instead of the one the app creates.

**Navigation.** `Inventory ▸ Configuration ▸ Warehouses`

**Before you begin.** Inventory **Administrator** right; **Storage Locations** switched on in the Inventory settings.

**Steps**

1. Open the warehouse.
2. In **Quarantine Location**, choose an internal location.
3. Save.

**Result.** Quarantine transfers of this warehouse go to that location. Without a choice, the first quarantine
creates a location named *Quarantine* under the warehouse and fills the field.

### Rules and messages

| Message | Cause |
|---|---|
| > Set the product and the quantity affected first. | **Quarantine** on a nonconformity without product or quantity. |
| > *company* has no warehouse. | The nonconformity's company has no warehouse. |
| > Set the lot first. | **Traceability** without a lot. |
| > Only an approved disposition is carried out. | **Carry Out in Inventory** on a disposition that is not **Approved**. |
| > Set the product of the disposition first. | Neither the disposition nor its nonconformity has a product. |
| > Set the supplier on the nonconformity first. | A **Return to supplier** disposition without **Customer or Supplier** on the nonconformity. |

## 23.5 Manufacturing

**What it connects.** Manufacturing orders to nonconformities: a problem found in production is raised from the order
with its product, lot and quantity (ISO 9001 clauses 8.5.1 and 8.7).

**How it installs.** By itself with Manufacturing, or with **Manufacturing Connection** in Settings. It also installs
the Inventory connection.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Manufacturing order, header | **Raise NCR** | Shown to the ISO Reader role and above unless the order is draft or cancelled. |
| Manufacturing order, smart buttons | **Nonconformities** | Nonconformities whose **Related Document** is this order. |
| Nonconformity form | **Related Document** | Gains the choice **Manufacturing Order**. |

![FIG-23-07] caption: A manufacturing order with Raise NCR and its nonconformities | shoot: Screenshot a confirmed manufacturing order | nav: Manufacturing ▸ Operations ▸ Manufacturing Orders ▸ (a confirmed order) | capture: Raise NCR in the header, the Nonconformities smart button | data: Any confirmed demo manufacturing order with one nonconformity raised from it

### Procedure: raise a nonconformity from a manufacturing order

**Purpose.** Record a production problem against the order.

**Navigation.** `Manufacturing ▸ Operations ▸ Manufacturing Orders`

**Before you begin.** At least the ISO Reader role. The order is confirmed, in progress or done.

**Steps**

1. Open the manufacturing order.
2. Click **Raise NCR**.

**Result.** A new nonconformity opens, already saved, with **Nonconformity** *Nonconforming production:* and the order
number, **Source** **Process check**, **Type** **Process**, the order's product, the first lot produced, the quantity
to produce as **Quantity Affected**, the order as **Related Document**, and you as **Responsible**.

## 23.6 Employees and Skills

**What it connects.** Job positions and employee skills to ISO roles, competences and qualifications. People in a job
become members of the matching ISO role, and qualifications follow the skills recorded on the employees (ISO 9001
clause 7.2).

**How it installs.** By itself with Employees (Odoo adds Skills Management to it), or with **Employees and Skills
Connection** in Settings.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Role form, above **People** | **Job Positions** | The job positions that hold this role. |
| Role form, next to **Job Positions** | **Add Their Employees** | Shown once a job position is set. Adds the employees of those positions, in the role's company, to **People**. Members already there stay. |
| Competence Catalogue list | **Odoo Skill** column | The Odoo skill the competence follows. |
| Competence Catalogue list, action | **Update from Employee Skills** | Shown when you select rows. Creates and updates qualifications from employee skills for the selected competences. |
| Qualification list | **Employee** (hidden by default), **From Employee Skills** | The employee behind the person; whether the qualification is kept up to date from skills. |
| Qualification form, after **Person** | **Employee**, **From Employee Skills** | Shown when set. |
| Employee form, smart buttons | **ISO Qualifications** | The employee's qualifications. ISO User role and above. |
| Employee form, smart buttons | **Competence Gaps** | The employee's lines in the competence matrix with status **Missing**, **Expired** or **Below level**. Shown when there is at least one; ISO User role and above. |
| Scheduled action | **ISO: Qualifications from Employee Skills** | Runs every day and does what **Update from Employee Skills** does, for every competence with an Odoo skill. |

How a skill becomes a qualification:

| On the employee's skill | On the ISO qualification |
|---|---|
| Level progress under 50 % | **Level** **Basic** |
| Level progress 50 % to under 90 % | **Level** **Competent** |
| Level progress 90 % or more | **Level** **Expert** |
| Valid until | **Expires On** |
| Valid from (or today) | **Obtained On** |
| Skill and level | **Notes**: *From the employee's skills (skill, level).* |

Only skills still valid today are read. The employee must belong to the competence's company.

> [!IMPORTANT] A qualification someone recorded by hand is never changed by the update; only qualifications with
> **From Employee Skills** ticked follow the skills. A qualification made from a skill is not removed when the skill is
> removed from the employee: archive it yourself.

![FIG-23-08] caption: The competence catalogue with the Odoo skill each competence follows | shoot: Screenshot the competence catalogue list with two rows selected | nav: ISO Compliance ▸ Configuration ▸ Competence Catalogue | capture: The Odoo Skill column and the Update from Employee Skills button | data: Demo competences "MAG welding (ISO 9606-1)" and "Forklift licence", each mapped to an Odoo skill

![FIG-23-09] caption: An employee with the ISO Qualifications and Competence Gaps smart buttons | shoot: Screenshot the employee form, top part | nav: Employees ▸ (an employee who holds an ISO role) | capture: The two smart buttons with their counts | data: A demo employee who is member of a role with a missing competence

### Procedure: fill a role from job positions

**Purpose.** Make everyone in a job position a member of the ISO role, without picking people one by one.

**Navigation.** `ISO Compliance ▸ Resources ▸ Roles`

**Before you begin.** Process Owner role or above. The employees have their **Job Position** set in Employees.

**Steps**

1. Open the role.
2. In **Job Positions**, add the positions.
3. Click **Add Their Employees**.
4. Save.

**Result.** **People** lists the employees of those positions in the role's company. New hires are not added later by
themselves: click **Add Their Employees** again.

### Procedure: let a competence follow an Odoo skill

**Purpose.** Keep qualifications up to date from the skills HR records on employees.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Competence Catalogue`

**Before you begin.** Process Owner role or above. The skill exists in Employees, with levels.

**Steps**

1. Click the competence's row.
2. In **Odoo Skill**, choose the skill.
3. Save the row.
4. Tick the row, then click **Update from Employee Skills**.

**Result.** Each employee with that skill gets a qualification for the competence, with **From Employee Skills**
ticked, a level and an expiry date taken from the skill. From then on the daily scheduled action keeps them up to
date.

### Rules and messages

| Message | Cause |
|---|---|
| > Choose the job positions of *role* first. | **Add Their Employees** without job positions. |

## 23.7 Maintenance

**What it connects.** Measuring equipment to Odoo Maintenance. Calibrations that fall due become preventive
maintenance requests for the maintenance team, and the calibration is recorded from the request (ISO 9001
clause 7.1.5).

**How it installs.** By itself with Maintenance, or with **Maintenance Connection** in Settings.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Measuring equipment form, header | **Request Calibration** | Shown unless the equipment is **Out of Service**, to Maintenance managers and the ISO User role. Opens the open calibration request, or creates one. |
| Measuring equipment form, smart buttons | **Requests** | The equipment's calibration requests. Shown when there is at least one. |
| Measuring equipment form, after **Calibrate Every (Days)** | **Maintenance Equipment** | The same instrument in Maintenance. Needed for requests. |
| Measuring equipment form | **Calibration Team** | The team that gets the requests. Empty: the maintenance equipment's team. |
| Maintenance request form, header | **Record Calibration** | Shown on a request for measuring equipment until it is done or cancelled; ISO User role and above. Opens a new calibration. |
| Maintenance request form, after **Equipment** | **Measuring Equipment** | Shown when the request is for a measuring instrument. |
| Maintenance request form, smart buttons | **Calibrations** | Shown on a request for a measuring instrument; ISO Reader role and above. Lists every calibration of the instrument, earlier ones included. |
| Calibration form, after **Certificate No.** | **Maintenance Request** | The request the calibration answers. Shown when set. |
| `Settings ▸ ISO Compliance ▸ Calibration` | **Maintenance Requests** | **Calibration Requests Ahead (Days)**, per company. Default 14. |
| Scheduled action | **ISO: Calibration Maintenance Requests** | Runs every day (below). |

A calibration request is a maintenance request of type preventive:

| Field | Value |
|---|---|
| Subject | *Calibration:* followed by the equipment ID and description |
| Equipment | The **Maintenance Equipment** |
| Team | The **Calibration Team**, else the maintenance equipment's team |
| Scheduled date | The equipment's **Next Due** at 08:00, or today when it was never calibrated |
| Description | *Calibrate* the equipment ID *(tolerance ±…)* *and record the result as a calibration in ISO Compliance.* |

Every day, the scheduled action creates a request for each instrument that is **In Service**, has a **Maintenance
Equipment**, and is due within the lead time (or was never calibrated), unless it already has an open request. So a
request is created once per due date.

![FIG-23-10] caption: A measuring instrument linked to Maintenance, with its calibration requests | shoot: Screenshot the measuring equipment form | nav: ISO Compliance ▸ Resources ▸ Measuring Equipment ▸ CAL-001 | capture: Request Calibration in the header, the Requests smart button, Maintenance Equipment and Calibration Team | data: Demo instrument "CAL-001 Digital caliper 0-150 mm" linked to a maintenance equipment

![FIG-23-11] caption: A calibration request in Maintenance with Record Calibration | shoot: Screenshot the maintenance request | nav: Maintenance ▸ Maintenance ▸ Maintenance Requests ▸ Calibration: CAL-001 … | capture: The Record Calibration button, the Calibrations smart button and the Measuring Equipment field | data: The request created for CAL-001

### Procedure: link an instrument to Maintenance

**Purpose.** Let the maintenance team receive the instrument's calibrations.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** ISO User role. The instrument exists in `Maintenance ▸ Equipment`.

**Steps**

1. Open the measuring equipment.
2. In **Maintenance Equipment**, choose the instrument.
3. In **Calibration Team**, choose the team, or leave it empty to use the equipment's team.
4. Save.

**Result.** The next daily run creates a request when the calibration is due within the lead time.

### Procedure: request a calibration now

**Purpose.** Ask Maintenance for a calibration without waiting for the daily run.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** ISO User role or Maintenance manager. **Maintenance Equipment** is set.

**Steps**

1. Open the measuring equipment.
2. Click **Request Calibration**.

**Result.** The open calibration request opens, or a new one is created and opened.

### Procedure: record a calibration from the request

**Purpose.** Let the technician record the result where the work was asked.

**Navigation.** `Maintenance ▸ Maintenance ▸ Maintenance Requests`

**Before you begin.** ISO User role. The request is for a measuring instrument and not done.

**Steps**

1. Open the request.
2. Click **Record Calibration**.
3. Fill in the calibration form (Chapter 10); **Calibrated By** is the request's technician.
4. Click **Confirm**.
5. Close the request in Maintenance as usual.

**Result.** The calibration is linked to the request (**Maintenance Request**) and updates the instrument's next due
date.

### Procedure: set the lead time

**Purpose.** Decide how many days before the due date requests are created.

**Navigation.** `Settings ▸ ISO Compliance ▸ Calibration ▸ Maintenance Requests`

**Before you begin.** ISO Administrator role.

**Steps**

1. Type the number of days in **Calibration Requests Ahead (Days)**.
2. Click **Save**.

**Result.** The next daily run uses the new lead time.

### Rules and messages

| Message | Cause |
|---|---|
| > Link *equipment ID* to its maintenance equipment first. | **Request Calibration** without **Maintenance Equipment**. |
| > This request is not for a measuring instrument. | **Record Calibration** on a request without **Measuring Equipment**. |

## 23.8 Surveys

**What it connects.** Odoo Surveys to complaints and KPIs. When a complaint is closed, the customer receives a short
satisfaction survey and its score shows on the complaint. A second survey measures the quality culture among
employees. Both scores become KPIs (ISO 9001 clauses 9.1.2 and 7.3).

**How it installs.** By itself with Surveys, or with **Surveys Connection** in Settings. Installing it creates the two
surveys, adds survey answers to the **KPI Models** allowed in Settings, and creates two KPIs per company, not yet
approved.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| `Surveys` | *Your complaint: how did we do?* | Three questions on a five-point scale from *Very unhappy* to *Very happy*: the handling, the time it took, and whether the customer will keep ordering. Sent with a personal link. |
| `Surveys` | *Quality culture check* | Four statements on a five-point scale from *Strongly disagree* to *Strongly agree*. Public link, for employees. |
| `Settings ▸ ISO Compliance ▸ Nonconformities and Complaints` | **Survey After a Complaint** | The survey sent when a complaint is closed, per company. Set to the survey above. Empty: no survey is sent. |
| Complaint form, after **Order Reference** | **Satisfaction Survey**, **Survey Status** | The invitation sent and its status (**New**, **In Progress**, **Completed**). Shown once sent. |
| Complaint form | **Satisfaction (%)** | The score of the completed survey. Shown when **Survey Status** is **Completed**. |
| `ISO Compliance ▸ Audits and Reviews ▸ KPIs` | **Customer satisfaction after complaints** (code CSAT_SURVEY) | The average score of completed complaint surveys, per quarter, target 80 %, higher is better. |
| `ISO Compliance ▸ Audits and Reviews ▸ KPIs` | **Quality culture survey** (code CULTURE_SURVEY) | The average score of completed culture surveys, per quarter, target 70 %, higher is better. |

The survey is sent when the complaint moves to **Closed**, once, to the complaint's **Customer**, and only when the
customer has an email address and the survey is active.

> [!IMPORTANT] The two KPIs count only once an ISO Manager has approved them (**Approve** on the KPI form, Chapter 19).
> Until then they are not in snapshots or objectives.

> [!NOTE] The culture survey has no names in it, and anyone with the link can answer without logging in. Odoo does
> record the person on an answer given while logged in to Odoo. For anonymous answers, share the public link and ask
> people to open it in a private browser window.

![FIG-23-12] caption: A closed complaint with its satisfaction survey and score | shoot: Screenshot the complaint form, top part | nav: ISO Compliance ▸ Quality ▸ Complaints ▸ Paint damage on 6 frames | capture: Satisfaction Survey, Survey Status and Satisfaction (%) | data: Demo complaint "Paint damage on 6 frames" of Nordwerk Maschinenbau GmbH, closed, survey answered

### Procedure: choose the survey sent after a complaint

**Purpose.** Use your own survey, or none.

**Navigation.** `Settings ▸ ISO Compliance ▸ Nonconformities and Complaints ▸ Survey After a Complaint`

**Before you begin.** ISO Administrator role. Your survey exists in Surveys.

**Steps**

1. In **Survey After a Complaint**, choose the survey, or clear the field to send none.
2. Click **Save**.

**Result.** Complaints closed from now on send that survey.

> [!NOTE] The KPI **Customer satisfaction after complaints** measures the survey it was created for. If you choose
> another survey, change the KPI's **Which Records** condition too (Chapter 19).

### Procedure: run the quality culture survey

**Purpose.** Ask employees how quality works in practice.

**Navigation.** `Surveys`

**Before you begin.** Surveys **User** right.

**Steps**

1. Open *Quality culture check*.
2. Click **Share** and copy the link.
3. Send the link to the employees, for example in a Discuss channel or an email.

**Result.** Completed answers feed the KPI **Quality culture survey**, once approved.

## 23.9 Website

**What it connects.** Your Odoo website to complaints and the speak-up channel. Customers can report a problem on a
public form, and the anonymous speak-up page shows in the website's layout and menu (ISO 9001 clauses 9.1.2 and
5.1; ISO 45001 clause 5.4).

**How it installs.** By itself with Website, or with **Website Connection** in Settings.

### What it adds

| Where | Label | What it does |
|---|---|---|
| Website main menu | **Report a Problem** | Opens the public complaint form at `/complaint`. |
| Website main menu | **Speak Up** | Opens the anonymous speak-up page at `/iso/speak-up` (Chapter 13). |
| `/complaint` | *Report a problem* | The public complaint form (below). |
| Complaint form | **Received By** | Gains the choice **Website form**. |
| Speak-up and evidence pages | | Shown in the website's header and footer instead of a plain page. The evidence page for external auditors is Chapter 21. |

The complaint form asks for:

| Field on the page | Required | Goes to |
|---|---|---|
| **Your name**, **Email** | Yes | The contact. A known email address is matched to its contact; a new one creates a contact. |
| **Company** | No | For a new contact: a company contact it belongs to. |
| **Phone** | No | The new contact's phone. |
| **Order or delivery reference** | No | **Order Reference** |
| **Subject** | Yes | **Subject** |
| **What happened?** | Yes | **Complaint** |
| **Photos or documents** | No | Attachments of the complaint. PDF, images, text and Office files, 10 MB each. |

After **Send my complaint**, the visitor sees *Thank you* with the complaint's reference. The complaint is created in the website's
company with status **New** and **Received By** **Website form**, and an ISO Manager gets a to-do activity
*New complaint from* the customer *on the website: acknowledge and assign it*, due on the **Acknowledge By** date. The
acknowledgement email goes to the customer when the complaint is acknowledged (Chapter 13).

> [!NOTE] The form is protected against robots by a hidden field, and the whole website accepts at most 30 complaints
> per hour. A logged-in customer finds their name and email filled in.

![FIG-23-13] caption: The public complaint form on the website | shoot: Screenshot the /complaint page | nav: Website ▸ Report a Problem | capture: The whole form with the Send button | data: claude_iso20_manual website, not logged in

![FIG-23-14] caption: The thank-you page with the complaint reference | shoot: Screenshot the page after sending the form | nav: Website ▸ Report a Problem ▸ Send | capture: The Thank you message with the CMP reference | data: A test complaint sent from the form

### Procedure: report a problem on the website (as a customer)

**Purpose.** Test the public complaint form the way a customer uses it.

**Navigation.** Your website, menu **Report a Problem**

**Before you begin.** None: the page is public.

**Steps**

1. Type **Your name** and **Email**.
2. Optionally type **Company**, **Phone** and **Order or delivery reference**.
3. Type the **Subject** and describe **What happened?**.
4. Optionally add **Photos or documents**.
5. Click **Send my complaint**.

**Result.** The thank-you page with the reference (CMP/…). In ISO Compliance the complaint appears under
`ISO Compliance ▸ Quality ▸ Complaints` with the attachments, and an ISO Manager has the activity.

### Rules and messages

These messages show in red at the top of the form; what was typed stays.

| Message | Cause |
|---|---|
| > Give your name, a valid email, a subject and a description. | A required field is empty or the email is not valid. |
| > Too many complaints were sent in the last hour. Please try again later or write to us. | 30 complaints arrived from the website in the last hour. |
| > *file* is larger than 10 MB. | An attachment is too large. |
| > *file*: this type of file is not accepted. | An attachment is a program or another refused type. |

## 23.10 Dashboards

**What it connects.** Odoo Dashboards to ISO Compliance: a ready-made quality dashboard for managers (ISO 9001
clause 9.1.3).

**How it installs.** By itself with Dashboards, or with **Dashboards Connection** in Settings.

### What it adds

A section **Quality** in `Dashboards` with the dashboard **ISO Quality**, shown to the ISO roles Manager,
Administrator and Top Management. A **Period** filter at the top (this year by default) applies to every chart.

| Chart | Shows | Dated by |
|---|---|---|
| **Nonconformities raised** | Nonconformities per month | **Detected On** |
| **Open NCRs by severity** | Nonconformities not closed or cancelled, by **Severity** | **Detected On** |
| **CAPAs by status** | Corrective actions not cancelled, by status | Creation date |
| **Customer complaints** | Complaints per month | **Received** |
| **Audit findings by grade** | Audit findings by grade | Creation date |
| **Cost of quality** | Cost entries by category | Date of the cost |

Each chart counts only the records the viewer may read. Click a chart to open the records behind it.

![FIG-23-15] caption: The ISO Quality dashboard | shoot: Screenshot the whole dashboard | nav: Dashboards ▸ Quality ▸ ISO Quality | capture: The Period filter and the six charts | data: claude_iso20_manual demo data, Period this year

### Procedure: open the quality dashboard

**Purpose.** See the quality figures of a period at a glance, for example before a management review.

**Navigation.** `Dashboards`

**Before you begin.** ISO Manager, Administrator or Top Management role.

**Steps**

1. In the left column, under **Quality**, click **ISO Quality**.
2. In **Period**, choose the period.

**Result.** The six charts for that period.

> [!NOTE] When you uninstall the Dashboards connection, the **Quality** section and its dashboard are removed, unless
> people have put their own dashboards in that section: then the section stays, with theirs.

# 24 Connections with Enterprise apps

These eight connections link ISO Compliance with apps that exist only in Odoo Enterprise: Quality, Helpdesk,
Documents, Knowledge, Sign, ESG, Planning and the Gantt view. **Each needs Odoo Enterprise**: on Odoo Community the
apps they connect to do not exist, and the connections cannot be installed.

## 24.1 How a connection installs

As in Chapter 23: each connection installs by itself as soon as ISO Compliance and its Odoo app are both installed.
You can also tick it in `Settings ▸ ISO Compliance ▸ Odoo Enterprise` and click **Save**; this installs the Odoo app
too (section 4.8). On Odoo Community the tick boxes carry an **Enterprise** label and offer the upgrade instead.

| Connection | Tick box in Settings | Installs by itself when |
|---|---|---|
| ISO Compliance - Quality | **Quality Connection** | Quality is installed (Odoo also installs Inventory and the Inventory connection, section 23.4) |
| ISO Compliance - Helpdesk | **Helpdesk Connection** | Helpdesk is installed |
| ISO Compliance - Documents | **Documents Connection** | Documents is installed |
| ISO Compliance - Knowledge | **Knowledge Connection** | Knowledge is installed |
| ISO Compliance - Sign | **Sign Connection** | Sign is installed |
| ISO Compliance - ESG | **ESG Connection** | ESG is installed (ESG needs Accounting) |
| ISO Compliance - Planning | **Planning Connection** | Planning is installed |
| ISO Compliance - Gantt | **Gantt Schedules Connection** | The Gantt view of Odoo Enterprise is present, which is always the case on Enterprise |

![FIG-24-01] caption: The Odoo Enterprise block of the ISO Compliance settings | shoot: Screenshot the Odoo Enterprise block | nav: Settings ▸ ISO Compliance ▸ Odoo Enterprise | capture: The eight connection tick boxes with their help texts | data: claude_iso20_manual

## 24.2 Quality

**What it connects.** Odoo Quality to nonconformities, supplier evaluations and measuring equipment. A failed quality
check or a quality alert becomes a nonconformity with one click, a supplier's quality rate feeds its evaluation, and
a control point can refuse checks made with an instrument that is not calibrated (ISO 9001 clauses 7.1.5, 8.4, 8.6
and 8.7).

**How it installs.** By itself with Quality, or with **Quality Connection** in Settings. Needs Odoo Enterprise.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Quality check form, header | **Raise NCR** | Shown on a failed check without a nonconformity, to the ISO Reader role and above. |
| Quality check form, smart buttons | **Nonconformity** | Opens the check's nonconformity. Shown once there is one. |
| Quality check form, after **Failure Location** | **Nonconformity** | The nonconformity raised from the check. |
| Quality alert form, header | **Raise NCR** | Shown while the alert has no nonconformity. ISO Reader role and above. |
| Quality alert form, smart buttons | **Nonconformity** | Opens the alert's nonconformity. |
| Control point form, after **Team** | **Measuring Equipment** | The instruments this control needs. |
| Nonconformity form, after **Related Document** | **Failure Location** | Where Quality moved the failed quantity. Shown when set. |
| Nonconformity form | **Related Document** | Gains the choices **Quality Check** and **Quality Alert**. |
| Supplier evaluation, header | **Use the Quality Rate** | Shown on a draft evaluation. Fills **Quality** from Odoo's quality rate of the supplier. |

What **Raise NCR** fills in:

| Field | From a failed check | From a quality alert |
|---|---|---|
| **Nonconformity** | *Failed check* and the check's reference and title | *Quality alert* and the alert's reference and title |
| **What Was Found** | The failure message; for a measure, also *Measured* value, unit and *tolerance* range | The alert's description |
| **Product**, **Lot/Serial Number** | The check's product and first lot | The alert's product and first lot |
| **Customer or Supplier** | The check's partner | The alert's partner |
| **Quantity Affected** | The failed quantity (1 when none is given) | 1 when a product is set |
| **Failure Location** | The check's failure location | Empty |
| **Source**, **Type**, **Responsible** | **Product inspection**, **Product or service**, you | the same |
| **Related Document** | The check | The alert |

Each check or alert gets one nonconformity. Once it exists, **Raise NCR** disappears and the **Nonconformity** smart
button opens it.

**Calibrated equipment on control points.** When a control point names **Measuring Equipment**, its checks cannot be
passed, failed or measured while one of those instruments is not fit for use: status other than **In Service**
(**Out of Tolerance** or **Out of Service**), or calibration **Overdue** or **Never calibrated** (Chapter 10).

![FIG-24-02] caption: A failed quality check with Raise NCR | shoot: Screenshot a failed quality check | nav: Quality ▸ Quality Control ▸ Quality Checks ▸ (a failed check) | capture: Raise NCR in the header, the Failure Location field | data: A failed measure check on a receipt in claude_iso20_manual

![FIG-24-03] caption: A control point that needs calibrated equipment | shoot: Screenshot the control point form | nav: Quality ▸ Quality Control ▸ Control Points ▸ (the control point) | capture: The Measuring Equipment field under Team | data: A control point with "CAL-001 Digital caliper 0-150 mm"

### Procedure: raise a nonconformity from a failed check or an alert

**Purpose.** Handle a quality failure under the ISO nonconformity procedure.

**Navigation.** `Quality ▸ Quality Control ▸ Quality Checks` (or `Quality Alerts`)

**Before you begin.** At least the ISO Reader role. A check must be failed.

**Steps**

1. Open the failed check or the alert.
2. Click **Raise NCR**.

**Result.** The new nonconformity opens, already saved, filled in as in the table above. Handle it as in Chapter 11.

### Procedure: require calibrated equipment on a control point

**Purpose.** Stop results from instruments that are not fit for use (ISO 9001 clause 7.1.5).

**Navigation.** `Quality ▸ Quality Control ▸ Control Points`

**Before you begin.** Quality **Administrator** right and the ISO Reader role (to see the field). The instruments exist
under `ISO Compliance ▸ Resources ▸ Measuring Equipment`.

**Steps**

1. Open the control point.
2. In **Measuring Equipment**, add the instruments.
3. Save.

**Result.** **Pass**, **Fail** and the measure of every check of this point are refused while one of the instruments
is not fit for use.

### Procedure: take the quality score from the quality rate

**Purpose.** Use the share of passed checks on the supplier's receipts as its quality score.

**Navigation.** `ISO Compliance ▸ Quality ▸ Evaluations`

**Before you begin.** Auditor role or above. The evaluation is **Draft**.

**Steps**

1. Open the evaluation.
2. Click **Use the Quality Rate**.

**Result.** **Quality** shows the supplier's quality rate over the last 12 months, rounded to one decimal; the total
score and grade are recalculated.

### Rules and messages

| Message | Cause |
|---|---|
| > Only a failed check is raised as a nonconformity. | **Raise NCR** on a check that is not failed. |
| > *check* needs calibrated equipment: *equipment* is not fit for use. | Passing, failing or measuring a check while an instrument of its control point is not fit for use. |
| > No quality checks on receipts of *supplier* in the last 12 months. | **Use the Quality Rate** for a supplier without checks. |

## 24.3 Helpdesk

**What it connects.** Helpdesk tickets to customer complaints. An agent escalates a ticket that is really a complaint;
the complaint is then handled under the ISO procedure, and the ticket shows its status (ISO 9001 clauses 9.1.2 and
10.2).

**How it installs.** By itself with Helpdesk, or with **Helpdesk Connection** in Settings. Needs Odoo Enterprise.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Ticket form, header | **Escalate to Complaint** | Shown to Helpdesk users while the ticket has no complaint. Asks *The ticket becomes a customer complaint, handled under the ISO procedure. Continue?* |
| Ticket form, above the form | *Customer complaint* with **Complaint** | A blue bar with the complaint's reference and status, for example *CMP/2026/0004 · Acknowledged*. Every Helpdesk user sees it, also without ISO rights. |
| Ticket form, smart buttons | **Complaint** | Opens the ticket's complaints. ISO User role and above. |
| Ticket chatter | Notes | *Escalated to complaint* …; later *Complaint* … *: the customer got our answer.* and *Complaint* … *is closed.* |
| Complaint form, after **Received By** | **Helpdesk Ticket** | The ticket the complaint came from. Shown to Helpdesk users. |
| Complaint form | **Received By** | Gains the choice **Helpdesk ticket**. |

What the escalation fills in:

| Complaint field | From the ticket |
|---|---|
| **Subject** | The ticket's title |
| **Complaint** | The ticket's description (or its title) |
| **Customer** | The ticket's customer (its company) |
| **Received By** | **Helpdesk ticket** |
| **Received** | When the ticket was created |
| **Order Reference** | The ticket's reference |
| Attachments | Copies of the ticket's files |

An ISO Manager gets a to-do activity *Complaint from helpdesk ticket* … *: acknowledge and assign it*, due on the
**Acknowledge By** date.

> [!IMPORTANT] **Received** is the ticket's creation date, so the acknowledgement deadline runs from when the customer
> first wrote. A ticket escalated late may already be past **Acknowledge By**, and the complaint is then recorded as
> **Acknowledged Late** (Chapter 13).

![FIG-24-04] caption: A ticket escalated to a complaint, with the complaint's status | shoot: Screenshot the ticket form | nav: Helpdesk ▸ Tickets ▸ (the ticket) | capture: The blue Customer complaint bar, the Complaint smart button, the chatter note | data: A demo ticket escalated in claude_iso20_manual

### Procedure: escalate a ticket to a complaint

**Purpose.** Hand a customer's dissatisfaction from the helpdesk to the ISO complaint process.

**Navigation.** `Helpdesk ▸ Tickets`

**Before you begin.** Helpdesk **User** right; no ISO role is needed. The ticket has a **Customer**.

**Steps**

1. Open the ticket.
2. Click **Escalate to Complaint**.
3. Click **Ok** in the confirmation.

**Result.** A new complaint with status **New**. An agent with the ISO User role sees it open at once; others stay on
the ticket, which now shows the bar with the complaint's reference and status.

### Rules and messages

| Message | Cause |
|---|---|
| > This ticket is already a complaint. | The ticket already has a complaint that is not cancelled. |
| > Set the customer on the ticket first. | The ticket has no customer. |

## 24.4 Documents

**What it connects.** Controlled documents to the Documents app. When a version becomes effective, a read-only copy is
filed in Documents for the people who look for files there. The controlled copy stays in ISO Compliance (ISO 9001
clause 7.5.3).

**How it installs.** By itself with Documents, or with **Documents Connection** in Settings. Needs Odoo Enterprise.

### What it adds

| Where | Label | What it does |
|---|---|---|
| Documents | Folder **ISO Documents** | One per company, with a sub-folder per document type. Every employee may view; no link sharing. Created the first time a version becomes effective. |
| Documents | Tags **ISO: Effective**, **ISO: Superseded**, **ISO: Obsolete** | The status of each filed version. |
| Document version form, after **Content Checksum** | **In Documents** | The filed copy. Shown once filed. |
| Document Types list | **Folder in Documents** (hidden by default) | The type's folder. |

What happens to a version:

| The version becomes | In Documents |
|---|---|
| **Effective** | Its file is filed in the type's folder, tagged **ISO: Effective**. A version written in Odoo is filed as its printed PDF. |
| **Superseded** (a newer revision is effective) | Its copy is tagged **ISO: Superseded**. |
| **Obsolete** | Its copy is tagged **ISO: Obsolete**. |

Nothing is filed before a version is effective. Versions that were already effective when the connection was installed
are filed only at their next change of status.

![FIG-24-05] caption: The ISO Documents folder in Documents | shoot: Screenshot the Documents app on the ISO Documents folder | nav: Documents ▸ ISO Documents ▸ Work Instructions | capture: The folder tree, the files with their ISO tags | data: Demo document "Welding of frames" with an effective and a superseded revision

### Procedure: find the effective version in Documents

**Purpose.** Check what an employee sees in Documents.

**Navigation.** `Documents`

**Before you begin.** Any internal user.

**Steps**

1. Open the folder **ISO Documents**, then the folder of the document type.
2. Filter on the tag **ISO: Effective**.

**Result.** The effective revisions, read-only. To change a document, use `ISO Compliance ▸ Resources ▸ Documents`
(Chapter 8).

## 24.5 Knowledge

**What it connects.** Controlled procedures and work instructions to Knowledge. Each effective revision is published as
a locked, read-only article, so employees read procedures where they read the rest of the company's knowledge (ISO
9001 clause 7.5.3).

**How it installs.** By itself with Knowledge, or with **Knowledge Connection** in Settings. Needs Odoo Enterprise.

### What it adds

| Where | Label | What it does |
|---|---|---|
| Knowledge | Article **ISO Procedures** (*company*) | One per company, readable by every employee, locked. Only OdooBot writes in it. |
| Knowledge, under it | One article per controlled document | Named with the document's code and title, locked. Shows the effective revision. |
| Document form, after **Effective Since** | **Knowledge Article** | The document's article. Shown once published. |
| Document Types list | **Publish in Knowledge** | Ticked by default. Untick it for types that should not be published. Not offered for external document types. |

Each article starts with a blue box: the document code, *Revision* … *, effective since* …, and *Read-only copy for
information; the controlled document is in ISO Compliance:* with a link. The content follows. For a version kept as a
file the article says *This document is kept as a file* (…)*; open it from the controlled document.*

| The version becomes | In Knowledge |
|---|---|
| **Effective** | The article is created, or its text replaced by the new revision. |
| **Obsolete**, with no other effective version of the document | The article is archived. |

![FIG-24-06] caption: A controlled work instruction published in Knowledge | shoot: Screenshot the Knowledge article | nav: Knowledge ▸ ISO Procedures (…) ▸ (the work instruction) | capture: The blue revision box with the link, the content, the lock | data: Demo document "Welding of frames", effective revision

### Procedure: stop publishing a document type

**Purpose.** Keep for example forms out of Knowledge.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Document Types`

**Before you begin.** Document Controller role or above.

**Steps**

1. Click the type's row.
2. Untick **Publish in Knowledge**.
3. Save the row.

**Result.** New effective revisions of that type are no longer published. Articles already published stay until their
document becomes obsolete; archive them in Knowledge if needed.

## 24.6 Sign

**What it connects.** Document approval to Odoo Sign. For the document types you choose, approvers sign the version's
PDF in Sign instead of in Odoo; each signature is recorded as their ISO approval signature (ISO 9001 clause 7.5.2;
21 CFR Part 11 style electronic signatures, Chapter 22).

**How it installs.** By itself with Sign, or with **Sign Connection** in Settings. Needs Odoo Enterprise. Installing it
creates five roles in Sign, **ISO Approver 1** to **ISO Approver 5**, one per approval step.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Document Types list | **Approve with Odoo Sign** | Approvers of this type sign in Odoo Sign. Not offered for external document types. |
| Document version form, header | **Send to Odoo Sign** | Shown to the Document Controller role while the version is **In Approval**, its type is approved with Sign, and it has no sign request yet. |
| Document version form, after **Content Checksum** | **Sign Request** | The request in Sign. Shown once sent. |
| Document version form | **Signed PDF** | The signed PDF and Sign's certificate of completion. Shown once the request is fully signed. |

How the request is built:

- The PDF is the version's attached file when it is a PDF, otherwise the version printed as PDF.
- Each pending approval step needs a named approver; a step for a group cannot go to Sign. At most five steps.
- One signature field per approver at the bottom of the last page, with the roles **ISO Approver 1**, **2** and so
  on in step order.
- When the approval route's **Mode** is **One step after the other**, the approvers sign in that order; with **All
  steps at the same time**, all at once.
- The chatter of the version notes *Sent to Odoo Sign for approval by* and the names.

When an approver signs in Sign, the app records their ISO signature with the meaning *approved*, bound to the
version's content, with the reason *Signed in Odoo Sign* (and the request), and adds it to the sealed audit trail
(Chapter 22). Their approval step is done as if they had signed in Odoo. When every step is signed, the version is
**Approved** and becomes effective as usual (Chapter 8).

> [!WARNING] The identity check is the one set on the roles **ISO Approver 1** to **5** in Sign: by default none. Set
> their **Authentication** to **Unique Code via SMS**, or, with Sign's itsme module, to a qualified signature, before
> you rely on Sign for approvals. A company that asks for an **Authenticator Code for Signers**, or whose **Field
> History** is **Regulated**, accepts Sign only with a qualified signature on those roles.

![FIG-24-07] caption: A document version in approval, sent to Odoo Sign | shoot: Screenshot the document version form | nav: ISO Compliance ▸ Resources ▸ Versions in Progress ▸ (the version) | capture: The status bar on In Approval, the Sign Request field | data: A new revision of demo document "Purchasing and supplier approval" whose type is approved with Odoo Sign

### Procedure: approve a document type with Odoo Sign

**Purpose.** Let the approvers of one type of document sign its PDF in Sign.

**Navigation.** `ISO Compliance ▸ Configuration ▸ Document Types`

**Before you begin.** Document Controller role or above. The type's approval route names a person on every step
(Chapter 8).

**Steps**

1. Click the type's row.
2. Tick **Approve with Odoo Sign**.
3. Save the row.

**Result.** Versions of this type in approval show **Send to Odoo Sign**.

### Procedure: send a version to Odoo Sign

**Purpose.** Collect the approval signatures in Sign.

**Navigation.** `ISO Compliance ▸ Resources ▸ Versions in Progress`

**Before you begin.** Document Controller role. The version is **In Approval**.

**Steps**

1. Open the version.
2. Click **Send to Odoo Sign**.

**Result.** The approvers receive Sign's email and sign there. Each signature appears on the version's **Signatures**
smart button; once all have signed, the version is **Approved** and **Signed PDF** holds the signed document.

### Rules and messages

| Message | Cause |
|---|---|
| > Only a version in approval, of a type approved with Odoo Sign, goes to Odoo Sign. | The version is not **In Approval**, or its type is not approved with Sign. |
| > *version* is already in Odoo Sign. | A request is already running for the version. |
| > Name an approver on every step to use Odoo Sign: *steps*. | A pending step is for a group, not a person. |
| > Odoo Sign takes up to *count* approvers per version. | More than five pending steps. |
| > This company requires an authenticator code for signatures: Odoo Sign is accepted only with a qualified signature on the ISO Approver roles. | The company asks for authenticator codes, or keeps a regulated field history, and the roles have no qualified signature. |
| > *version* could not be printed as a PDF to sign. | The version could not be printed. |

If something prevents recording a signature made in Sign, Sign is not interrupted; the version's chatter gets the note
*… signed in Odoo Sign, but the approval was not recorded:* and the reason, for example *… has no user to approve
with.* when the signer is not an Odoo user. The Document Controller then follows it up.

## 24.7 ESG

**What it connects.** Odoo ESG's carbon emissions to ISO KPIs, so emission figures can measure environmental
objectives (ISO 14001 clauses 6.2 and 9.1.1).

**How it installs.** By itself with ESG, or with **ESG Connection** in Settings. Needs Odoo Enterprise; ESG itself
needs Accounting.

### What it adds

Installing it adds ESG's carbon emission report to the **KPI Models** allowed in Settings and creates four KPIs per
company under `ISO Compliance ▸ Audits and Reviews ▸ KPIs`, not yet approved:

| KPI | Code | Measures |
|---|---|---|
| **Emissions, scope 1 (t CO2e)** | CO2E_SCOPE1 | Direct emissions |
| **Emissions, scope 2 (t CO2e)** | CO2E_SCOPE2 | Indirect emissions |
| **Emissions, scope 3 (t CO2e)** | CO2E_SCOPE3 | Other indirect emissions |
| **Emissions, total (t CO2e)** | CO2E_TOTAL | All scopes |

Each sums the emissions in tonnes of CO2e, per month, dated by the emission's date, with **Lower is better**. No target is set.

> [!IMPORTANT] Set a **Target** and have an ISO Manager click **Approve** on each KPI you want to use (Chapter 19). Only
> approved KPIs count in snapshots and objectives. Whoever approves or reads these KPIs needs read access to ESG, or
> sees no figures.

### Procedure: use an emissions KPI for an environmental objective

**Purpose.** Measure an objective such as *Cut scope 2 emissions by 10 %* with ESG's figures.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ KPIs`

**Before you begin.** ISO Manager role and read access to ESG.

**Steps**

1. Open **Emissions, scope 2 (t CO2e)**.
2. Type the **Target**.
3. Click **Approve**.
4. Open the objective under `ISO Compliance ▸ Planning ▸ Objectives` and choose the KPI in **Measured By KPI**
   (Chapter 7).

**Result.** The objective gets one measurement per finished month from ESG's figures.

## 24.8 Planning

**What it connects.** Audits and calibrations to Odoo Planning: the audit team and the calibration of an instrument
are planned as shifts, so they show in people's schedules (ISO 9001 clauses 9.2 and 7.1.5).

**How it installs.** By itself with Planning, or with **Planning Connection** in Settings. Needs Odoo Enterprise.
Installing it creates the Planning roles **Auditor** and **Calibration**.

### What it adds

| Screen | Label | What it does |
|---|---|---|
| Audit form, header | **Plan in Planning** | Shown to the Auditor role and above on a **Draft** or **Planned** audit with dates. |
| Audit form, smart buttons | **Shifts** | The audit's shifts. Shown to Planning users once there are some. |
| Measuring equipment form, header | **Plan Calibration** | Shown to the ISO User role and above when the equipment is not **Out of Service** and has a **Next Due** date. |
| Measuring equipment form, after **Calibrate Every (Days)** | **Calibration Shift** | The shift planned for the calibration. Shown once planned. |

| Button | Shift created |
|---|---|
| **Plan in Planning** | One shift per team member who is an employee of the audit's company, from 08:00 on the first day to 17:00 on the last day, in the employee's time zone, role **Auditor**, named *Audit* with the reference and title. Planning again deletes the audit's shifts and makes new ones. |
| **Plan Calibration** | One shift for the employee of the equipment's **Responsible**, on the **Next Due** date from 08:00 to 12:00, role **Calibration**, named *Calibrate* and the equipment. Planning again moves the same shift. |

The shifts are drafts: a Planning manager publishes them. The audit's chatter notes *Planned* … *draft shifts in
Planning; a planning manager publishes them.* and, when needed, *Not planned, no employee:* with the names of
members who are not employees.

![FIG-24-08] caption: An audit planned in Planning | shoot: Screenshot the audit form after planning | nav: ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Process audit: sales and order handling | capture: Plan in Planning in the header, the Shifts smart button, the chatter note | data: Demo audit "Process audit: sales and order handling" (Planned)

### Procedure: plan an audit team in Planning

**Purpose.** Book the auditors' time for the audit.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audits`

**Before you begin.** Auditor role or above. The audit is **Draft** or **Planned**, has its dates and its team. The
team members are employees.

**Steps**

1. Open the audit.
2. Click **Plan in Planning**.
3. Ask a Planning manager to publish the shifts, or publish them yourself in `Planning`.

**Result.** Draft shifts for the team, listed under the **Shifts** smart button. When the dates or the team change,
click **Plan in Planning** again.

### Procedure: plan a calibration in Planning

**Purpose.** Book time for the person responsible for the instrument on its due date.

**Navigation.** `ISO Compliance ▸ Resources ▸ Measuring Equipment`

**Before you begin.** ISO User role. The **Responsible** is an employee of the equipment's company.

**Steps**

1. Open the measuring equipment.
2. Click **Plan Calibration**.

**Result.** **Calibration Shift** shows the draft shift. After the next calibration, click **Plan Calibration** again to
move it to the new due date.

### Rules and messages

| Message | Cause |
|---|---|
| > Set the audit's dates first. | **Plan in Planning** on an audit without dates. |
| > Only an audit that has not started is planned. | The audit is past **Planned**. |
| > *equipment* has no calibration due date. | **Plan Calibration** without **Next Due**. |
| > *user*, responsible for *equipment*, is not an employee of *company*. | The responsible person has no employee in that company. |

## 24.9 Gantt

**What it connects.** Audits and measuring equipment to Odoo Enterprise's Gantt view: two schedules to see the audit
year and the calibration year on a time line (ISO 9001 clauses 9.2.2 and 7.1.5).

**How it installs.** By itself on Odoo Enterprise, where the Gantt view is always present, or with **Gantt Schedules
Connection** in Settings. Needs Odoo Enterprise.

### What it adds

| Menu | Shows |
|---|---|
| `ISO Compliance ▸ Audits and Reviews ▸ Audit Schedule` | Audits with dates, by **Programme**, a quarter at a time, with a total row. Colours: **Planned** blue, **In Progress** and **Reporting** orange, **Closed** green, **Cancelled** grey. |
| `ISO Compliance ▸ Resources ▸ Calibration Schedule` | Measuring equipment not out of service, on its **Next Due** date, by **Responsible**, a quarter at a time. **Overdue** red, **Due soon** orange. Read-only. |

Both menus are shown to the ISO Reader role and above; both also offer a list and the form.

In the audit schedule, dragging an audit's bar, or stretching it, changes its **From** and **To** dates; drawing a new
bar starts a new audit with those dates. Your role must allow you to change audits (Auditor or above).

![FIG-24-09] caption: The audit schedule | shoot: Screenshot the Gantt chart | nav: ISO Compliance ▸ Audits and Reviews ▸ Audit Schedule | capture: The quarter view grouped by programme, coloured bars | data: Demo audit programme with "Process audit: fabrication and welding" and "Process audit: sales and order handling"

![FIG-24-10] caption: The calibration schedule | shoot: Screenshot the Gantt chart | nav: ISO Compliance ▸ Resources ▸ Calibration Schedule | capture: Instruments by responsible, red and orange bars | data: Demo instruments CAL-001, MIC-001, TH-001, PG-001, WG-001

### Procedure: move an audit in the schedule

**Purpose.** Reschedule an audit by dragging it.

**Navigation.** `ISO Compliance ▸ Audits and Reviews ▸ Audit Schedule`

**Before you begin.** Auditor role or above.

**Steps**

1. Find the audit's bar.
2. Drag it to the new start day, or drag its end to change its length.

**Result.** The audit's **From** and **To** dates change, exactly as if you had changed them on the form. Shifts planned in
Planning (section 24.8) do not move: click **Plan in Planning** again.

{{PART|X|Reference|Printed reports, the menu map, statuses, automation, every message, the glossary and the appendices.}}

# 25 Printed reports

ISO Compliance prints sixteen PDF reports. Each one gives a record, or a set of records, to someone who does not work in
the app: an auditor, a customer, a supplier, top management. All of them share the same page layout, so a reader sees at
once which report it is, which record, which revision, and whether the copy is controlled.

This chapter shows the parts every report shares, lists the sixteen reports with where you print them, and says who may
print. What each report holds is described in the chapter of its record.

## 25.1 What every report shares

**Paper.** A4. Registers and matrices print in landscape (risk register, competence matrix, environmental aspects
register, audit trail extract); the others in portrait.

**Page header (every page).**

| Part | What it shows |
|---|---|
| Left | The company logo, or the company name when there is no logo |
| Centre | The name of the report, for example *NONCONFORMITY REPORT*, and the record's reference, for example *NCR/2026/0001* |
| Right: the document control block | **Reference** (the record's reference), **Revision** (the revision for the controlled print and the change history; *—* on the other reports), **Status** (the record's status; *—* on the registers and the competence matrix) and **Page** *n* of *N* |

**Title block (first page).** The kind of report, the title of the record in large type with a line under it, the status
as a word in a frame on the right, and the ISO clauses the report answers, for example *ISO 9001 · 8.7 and 10.2*.

**Summary figures.** Most reports start with a row of four or five figures, for example **Severity**, **Quantity
affected**, **Containment**. A figure prints in green, amber or red when it is good, needs attention, or is a problem.

**Facts.** A table of label and value pairs: owner, dates, process, and so on.

**Numbered sections.** Each section has a number, a title and, on the right, the ISO clause it covers. Some reports leave
out a section that has nothing to show (said in their chapter); the numbers then close up.

**Sign-off block.** Eleven reports end with a **Sign-off** block:

- When the record has electronic signatures (Chapter 22), a table of them: **Meaning**, **Signed by**, **When (UTC)**,
  **Reason**, **Method** and **Valid** (*Yes*, or *BROKEN* when the signed values have changed since).
- When it has none yet, three empty boxes to sign by hand: **Prepared by**, **Reviewed by** and **Approved by**, each
  with *Name · Date · Signature*.

The change history, the competence matrix, the risk register, the environmental aspects register and the audit trail
extract have no sign-off block.

**Page footer (every page).**

| Part | What it shows |
|---|---|
| Left | *Uncontrolled when printed: check the current version in ISO Compliance.* For the controlled print of an effective document version: *CONTROLLED COPY · valid only while this revision is effective.* Under it: *Printed* date and time (in your time zone) *by* your name. |
| Centre | The company name and the standards the company runs, for example *ISO 9001:2015, ISO 14001:2015* |
| Right | **Page** *n* **of** *N* |

**Colours.** The report uses one accent colour: the main colour of the company's **Look** settings (section 4.11), made
darker for print. It colours the table header rows, the section rules and the signature lines; label cells get a light
tint of it. Status words print in muted green, amber or red with a thin frame, so they still read on a black-and-white
printer. Text is black and grey in a plain business font.

**Dates.** Dates print as year-month-day, for example *2026-11-25*. Signature and trail times are in UTC and say so.

![FIG-25-01] caption: The page header and title block shared by every ISO report | shoot: Screenshot the top of the first page of the PDF | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ Cracked fillet welds on frame type B ▸ Print | capture: Logo, report name and reference, the document control block (Reference, Revision, Status, Page), the title block with the status and clause, and the row of summary figures | data: claude_iso20_manual, demo NCR "Cracked fillet welds on frame type B"

![FIG-25-02] caption: The sign-off block and the page footer | shoot: Screenshot the bottom of the last page of the PDF | nav: ISO Compliance ▸ Quality ▸ Corrective Actions ▸ Rework and scrap the 12 frames ▸ Print | capture: The Sign-off table with Meaning, Signed by, When (UTC), Reason, Method and Valid, and the footer with the uncontrolled line, printed by, company and standards, and the page number | data: claude_iso20_manual, demo correction "Rework and scrap the 12 frames" (Effective, signed)

## 25.2 The sixteen reports

Paths start at `ISO Compliance`. "Print menu" means the **Print** menu of the list (with records ticked) or of the form
(gear menu). Every report is in the Print menu of its record, even when a button also prints it.

| Report | Where you print it | File name | Described in |
|---|---|---|---|
| **Certification Readiness** | `Configuration ▸ Standards We Run ▸` the standard, Print menu | *Readiness - ISO 9001:2015 · YourCompany* | 5.6.5 |
| **Transition Gap Report** | `Audits and Reviews ▸ Transitions ▸` the assessment, **Gap Report** | *Transition gap - TRA/2026/001* | 5.10.4 |
| **Risk and Opportunity Register** | `Configuration ▸ Risk Matrix`, tick the matrix, Print menu | *Risk register - YourCompany* | 7.2 |
| **Controlled Print** | `Resources ▸ Documents ▸` the document ▸ **Open Effective Version** (or `Resources ▸ Versions in Progress ▸` the version), **Print** | *QM-MGT-001 Rev 2* | 8.17 |
| **Document Change History** | `Resources ▸ Documents ▸` the document, **Change History** | *History - QM-MGT-001* | 8.17 |
| **Competence Matrix** | `Resources ▸ Roles`, tick the roles, Print menu | *Competence matrix* | 9.3 |
| **Calibration Log** | `Resources ▸ Measuring Equipment ▸` the instrument, **Calibration Log** | *Calibration log - WG-001* | 10.5 |
| **Nonconformity Report** | `Quality ▸ Nonconformities ▸` the nonconformity, **Print** | *NCR - NCR/2026/0001* | 11.6 |
| **Root Cause Analysis** | `Quality ▸ Root Cause Analyses ▸` the analysis, **Print** | *RCA - reference* | 12.2 |
| **Corrective Action Report (8D)** | `Quality ▸ Corrective Actions ▸` the action, **Print** | *Action - reference* | 12.3 |
| **Supplier Scorecard** | `Quality ▸ Approved Suppliers ▸` the supplier, **Scorecard** | *Scorecard - Nordic Castings AB* | 14.9 |
| **Environmental Aspects Register** | `Safety and Environment ▸ Environmental Aspects`, tick the aspects, Print menu | *Environmental aspects register* | 16.7 |
| **Audit Plan** | `Audits and Reviews ▸ Audits ▸` the audit, **Audit Plan** | *Audit plan - AUD/…* | 18.11 |
| **Audit Report** | `Audits and Reviews ▸ Audits ▸` the audit, **Audit Report** (in **Reporting** or **Closed**) | *Audit report - AUD/…* | 18.11 |
| **Management Review Minutes** | `Audits and Reviews ▸ Management Reviews ▸` the review, **Minutes** | *Management review - MR/2026/…* | 20.5 |
| **Audit Trail Extract** | `Reporting ▸ Audit Trail`, tick the entries, Print menu | *Audit trail extract* | 22.9 |

The file name in the table is the name for **one** record. When you print several records at once, the file takes the
name of the report, for example *Nonconformity Report.pdf*, and each record starts on a new page. The competence matrix,
the environmental aspects register and the audit trail extract instead print all the selected records in one report.

The evidence pack (Chapter 21) contains the readiness report and, for each record in it, the nonconformity report, the
corrective action report, the root cause analysis, the document change history, the calibration log, the audit report,
the management review minutes or the supplier scorecard.

![FIG-25-03] caption: The Print menu of a list with records ticked | shoot: Screenshot the list with the Print menu open | nav: ISO Compliance ▸ Quality ▸ Nonconformities ▸ tick two nonconformities ▸ Print | capture: The ticked rows, the selection count and the Print menu with Nonconformity Report | data: claude_iso20_manual, demo nonconformities

## 25.3 Procedure: print a report

**Purpose.** Get a record, or a set of records, as a PDF to send, file or sign by hand.

**Navigation.** The menu of the record; see the table in section 25.2.

**Before you begin.** You may open the record.

**Steps**

1. Open the record.
2. Click the print button in the header, for example **Print**, **Minutes** or **Calibration Log**. If there is none,
   open the gear menu, then **Print**, and choose the report.
3. To print several records, go back to the list, tick them, click **Print** and choose the report.

**Result.** The browser downloads the PDF. Open it and check the status in the document control block before you hand it
out.

> [!NOTE] Print again after a change: a PDF shows the record as it was at the time printed in its footer. Only an
> effective document version prints as a controlled copy; every other report says *Uncontrolled when printed*.

## 25.4 Languages

A report prints in the language of the user who prints it (avatar ▸ **My Preferences** ▸ **Language**; section 4.10):
the report name, the labels, the status words and the plain-word details of the audit trail extract. Text your users
typed, such as titles, descriptions and conclusions, prints as typed.

> [!NOTE] Arabic reports are not fully laid out for reading right to left: some text stays aligned to the left
> (Appendix B).

## 25.5 Who may print

There is no separate right to print. If you can open a record, you can print its reports in every status, locked and
signed records included (section 2.4). What you can see in ISO Compliance decides what you can print:

| Report | Who can print it |
|---|---|
| Nonconformity Report | Everyone who can open the nonconformity. The cost of quality figures print only for **Top Management**, **Manager** and **Administrator**. |
| Audit Trail Extract | **Auditor**, **Manager** and **Administrator**, the roles that see the audit trail |
| All other reports | Everyone who can open the record (Chapter 2 and the menu map in Chapter 26) |

A report shows only what you may read: for example, the nonconformities and corrective action requests on a supplier
scorecard are those of your company.

# 26 Menu map

This chapter shows every menu of ISO Compliance and who sees it. Odoo shows a menu only when two things are true:
the user has the role the menu asks for, and the user may read the records the menu opens. A menu without any
record you may read is hidden, so the same database looks different for a Reader and for a Manager.

Roles are set on the user form (Chapter 2). The roles build on each other: **Reader** < **User** < **Process
Owner**, **Document Controller**, **Auditor** < **Manager** < **Administrator**. **Top Management** builds on
**Reader** only: it sees the management menus (reviews, costs, actions) but not the daily work of a User.

## 26.1 The menu tree

In the tree, a branch without a note is shown to every ISO role (Reader and above). A note names the lowest role
that sees the branch, or the switch or connection that adds it. "User and above" includes Process Owner, Document
Controller, Auditor, Manager and Administrator.

```
ISO Compliance                                  Reader and above
├── Dashboard                                   opens the dashboard
├── Planning
│   ├── Context
│   │   ├── Context Issues
│   │   ├── Interested Parties
│   │   ├── Processes
│   │   └── Policies
│   ├── Risks and Opportunities
│   │   ├── Risks
│   │   └── Opportunities
│   └── Objectives and Changes
│       ├── Objectives
│       └── Changes
├── Quality
│   ├── Problems
│   │   ├── Nonconformities
│   │   ├── Corrective Actions                  User and above, Top Management
│   │   └── Root Cause Analyses                 User and above, Top Management
│   ├── Customers
│   │   └── Complaints                          User and above, Top Management
│   ├── Suppliers
│   │   ├── Approved Suppliers
│   │   ├── Evaluations                         User and above, Top Management
│   │   ├── Certificates
│   │   └── Corrective Action Requests          User and above, Top Management
│   └── Concerns and Speak Up
│       ├── Concerns                            User and above
│       ├── Raise a Concern
│       └── Speak Up Anonymously                opens the public page /iso/speak-up
├── Safety and Environment                      switch: ISO 14001 or ISO 45001 on
│   ├── Legal Compliance
│   │   ├── Compliance Obligations
│   │   └── Compliance Evaluations
│   ├── Environment                             switch: Environmental Management (ISO 14001)
│   │   └── Environmental Aspects
│   ├── Health and Safety                       switch: Occupational Health and Safety (ISO 45001)
│   │   ├── Hazards
│   │   ├── Incidents
│   │   └── Worker Consultation
│   └── Emergencies
│       ├── Emergency Plans
│       └── Drills and Real Events
├── Resources
│   ├── Documents
│   │   ├── Documents
│   │   ├── Versions in Progress                User and above
│   │   ├── My Reading
│   │   └── Disposal Requests
│   ├── Competence
│   │   ├── Competence Matrix                   User and above
│   │   ├── Roles
│   │   ├── Qualifications
│   │   ├── Training Sessions
│   │   └── Auditor Qualifications
│   ├── Equipment and Calibration
│   │   ├── Measuring Equipment
│   │   ├── Calibrations
│   │   ├── Calibration Schedule                Gantt Schedules Connection (Enterprise)
│   │   └── Out-of-Tolerance Assessments
│   └── Communication
│       └── Communication Plan
├── Audits and Reviews
│   ├── Audits
│   │   ├── Audit Programmes
│   │   ├── Audits
│   │   ├── Audit Schedule                      Gantt Schedules Connection (Enterprise)
│   │   └── Audit Findings
│   ├── Certification
│   │   ├── Readiness
│   │   └── Transitions
│   ├── Performance
│   │   ├── KPIs
│   │   ├── KPI Snapshots                       User and above, Top Management
│   │   └── Take a Snapshot Now                 Manager and above
│   └── Management Review
│       ├── Management Reviews                  User and above, Top Management
├── Reporting
│   ├── Analysis
│   │   ├── Nonconformity Analysis              User and above, Top Management
│   │   ├── CAPA Ageing                         User and above, Top Management
│   │   ├── Cost of Quality                     Top Management, Manager and above
│   │   ├── Supplier Scorecards                 User and above, Top Management
│   │   └── Training Matrix                     User and above
│   ├── Evidence for Auditors
│   │   ├── Evidence Pack                       Manager and above
│   │   ├── Evidence Shares                     Manager and above
│   │   └── Exports                             Manager and above
│   └── Traceability
│       ├── Audit Trail                         Auditor and above
│       └── Signatures
└── Configuration                               Manager and above
    ├── Settings                                Administrator
    ├── Standards
    │   ├── Standards We Run
    │   ├── Standards Library
    │   ├── Editions
    │   ├── Clauses
    │   └── Crosswalk
    ├── Risks, Audits and Competence
    │   ├── Risk Matrix
    │   ├── Audit Checklists
    │   └── Competence Catalogue
    ├── Documents
    │   ├── Document Types
    │   ├── Approval Routes
    │   ├── Approval Delegations
    │   ├── Retention Rules
    │   └── Import Documents                    Manager and above (Document Controller role)
    ├── Integrity                               Administrator
    │   ├── Signature Meanings
    │   ├── Signature Attempts
    │   ├── Signed Settings Changes
    │   ├── Seals
    │   └── Anchors
```

![FIG-26-01] caption: The ISO Compliance menu bar with the Quality menu open | shoot: Screenshot the ISO Compliance app with the Quality menu dropped down | nav: ISO Compliance ▸ Quality | capture: The whole top menu bar (Dashboard to Configuration, with Safety and Environment) and the open Quality menu with its sections | data: Demo database claude_iso20_manual, logged in as admin (Administrator)

> [!NOTE] **Process Owner**, **Document Controller** and **Auditor** see the same menus as **User**, except
> **Audit Trail**, which the Auditor also sees. What they may change inside the menus differs: see Chapter 2.
> **Import Documents** asks for the Document Controller role, but it sits under **Configuration**, which needs
> the Manager role, so in practice only Managers and Administrators see it.

## 26.2 What each role sees

A short view of the tree above, for checking a user's access at a glance.

| Role | Menus in addition to the role before it |
|---|---|
| **Reader** | Dashboard, Readiness, Transitions, Planning (all), Resources without Versions in Progress and Competence Matrix, Quality ▸ Nonconformities, Approved Suppliers and Certificates, Safety and Environment when switched on, Audits and Reviews ▸ Audit Programmes, Audits, Audit Findings and KPIs, Reporting ▸ Signatures |
| **User** | Versions in Progress, Competence Matrix, Corrective Actions, Root Cause Analyses, Complaints, supplier Evaluations and Corrective Action Requests, Concerns, Management Reviews, KPI Snapshots, Nonconformity Analysis, CAPA Ageing, Supplier Scorecards, Training Matrix |
| **Process Owner** | Same menus as User |
| **Document Controller** | Same menus as User (Import Documents stays hidden: its parent Configuration needs the Manager role) |
| **Auditor** | Reporting ▸ Audit Trail |
| **Top Management** | From Reader: Corrective Actions, Root Cause Analyses, Complaints, supplier Evaluations and Corrective Action Requests, Management Reviews, KPI Snapshots, Nonconformity Analysis, CAPA Ageing, Cost of Quality, Supplier Scorecards. Not: Versions in Progress, Competence Matrix, Training Matrix, Concerns |
| **Manager** | Take a Snapshot Now, Cost of Quality, Evidence Pack, Evidence Shares, Exports, Configuration (without Settings and Integrity) |
| **Administrator** | Configuration ▸ Settings and Configuration ▸ Integrity; the ISO Compliance block of Odoo's Settings |

## 26.3 Menu and chapter

| Menu | Chapter |
|---|---|
| `Dashboard` | 19 |
| `Audits and Reviews ▸ Readiness` | 5 |
| `Audits and Reviews ▸ Transitions` | 5 |
| `Quality ▸ Raise a Concern` | 13 |
| `Quality ▸ Speak Up Anonymously` | 13 |
| `Planning ▸ Context Issues`, `Interested Parties`, `Processes`, `Policies` | 6 |
| `Planning ▸ Risks`, `Opportunities`, `Objectives`, `Changes` | 7 |
| `Resources ▸ Documents`, `Versions in Progress`, `My Reading` | 8 |
| `Resources ▸ Competence` (all items) | 9 |
| `Resources ▸ Communication Plan` | 9 |
| `Resources ▸ Equipment and Calibration` (all items) | 10 |
| `Resources ▸ Calibration Schedule` | 10, 24 |
| `Quality ▸ Nonconformities` | 11 |
| `Quality ▸ Corrective Actions`, `Root Cause Analyses` | 12 |
| `Quality ▸ Complaints`, `Concerns` | 13 |
| `Quality ▸ Suppliers` (all items) | 14 |
| `Safety and Environment ▸ Compliance Obligations`, `Compliance Evaluations`, `Emergency Plans`, `Drills and Real Events` | 15 |
| `Safety and Environment ▸ Environmental Aspects` | 16 |
| `Safety and Environment ▸ Hazards`, `Incidents`, `Worker Consultation` | 17 |
| `Audits and Reviews ▸ Audit Programmes`, `Audits`, `Audit Findings` | 18 |
| `Audits and Reviews ▸ Audit Schedule` | 18, 24 |
| `Audits and Reviews ▸ Management Reviews` | 20 |
| `Audits and Reviews ▸ KPIs`, `KPI Snapshots`, `Take a Snapshot Now` | 19 |
| `Reporting ▸ Nonconformity Analysis`, `CAPA Ageing`, `Supplier Scorecards`, `Training Matrix` | 19 |
| `Reporting ▸ Cost of Quality` | 19, 11 |
| `Reporting ▸ Evidence Pack`, `Evidence Shares`, `Exports` | 21 |
| `Reporting ▸ Audit Trail`, `Signatures` | 22 |
| `Configuration ▸ Settings` | 4 |
| `Configuration ▸ Standards We Run` | 5 |
| `Configuration ▸ Risk Matrix` | 7 |
| `Configuration ▸ Document Types`, `Approval Routes`, `Approval Delegations`, `Import Documents` | 8 |
| `Configuration ▸ Retention Rules`, `Disposal Requests` | 8 |
| `Configuration ▸ Competence Catalogue` | 9 |
| `Configuration ▸ Audit Checklists` | 18 |
| `Configuration ▸ Standards` (all items) | 5 |
| `Configuration ▸ Seals`, `Anchors`, `Signature Attempts`, `Signature Meanings` | 22 |
| `Configuration ▸ Signed Settings Changes` | 4, 22 |

## 26.4 Entry points outside the ISO Compliance menu

| Where | What | Who | Chapter |
|---|---|---|---|
| `Settings ▸ ISO Compliance` | Management systems switches, signatures, audit trail, deadlines, supplier scores, connections | Administrator | 4 |
| `Settings ▸ Users & Companies ▸ Users` ▸ user form | The ISO Compliance roles | Odoo Settings administrators | 2 |
| Public page `/iso/speak-up` and `/iso/speak-up/follow-up` | Anonymous report and follow-up with the code | Anyone, no login | 13 |
| Public page `/iso/evidence/<token>` | Evidence shared with an external auditor | Holder of the link | 21 |
| Portal ▸ **My Complaints** (`/my/iso/complaints`) | Customer complaints and their answers | Portal customers | 13, 21 |
| Portal ▸ **Corrective Action Requests**, **My Certificates**, **My Evaluations** (`/my/iso/scars`, `/my/iso/certificates`, `/my/iso/evaluations`) | Supplier side of SCARs, certificates and scores | Portal suppliers | 14, 21 |
| Website menu **Report a Problem** (`/complaint`) and **Speak Up** | Public complaint form and speak-up page | Website visitors (Website Connection) | 23 |
| `Dashboards ▸ Quality ▸ ISO Quality` | Ready-made quality dashboard | Manager and above, Top Management (Dashboards Connection) | 23 |
| `Documents ▸ ISO Documents` | Read-only copies of effective documents | Employees (Documents Connection) | 24 |
| `Knowledge ▸ ISO Procedures (company name)` | Read-only procedure articles | Employees (Knowledge Connection) | 24 |
| Buttons on Odoo records (purchase orders, transfers, manufacturing orders, quality checks, helpdesk tickets, maintenance requests, employees and job positions) | Raise a nonconformity, escalate, plan, record a calibration | See the connection | 23, 24 |

# 27 Status reference

This chapter lists every record of ISO Compliance that moves through statuses: what each status means, what moves a
record into it and whether the record is locked there. Use it to check what you see on screen, and to plan the
order of a test. The procedures themselves are in the chapters named in each heading.

## 27.1 How statuses work

The same rules apply to every record in this chapter.

- **The status bar is read-only.** You change a status with the buttons at the top of the form, never by clicking
  the status bar. Imports, the external API and automated actions go through the same checks as the buttons.
- **A new record always starts in its first status**, whatever an import or a default says.
- **Only allowed moves work.** Each table below gives the moves. Any other move is refused with
  "*Record* cannot go from *status* to *status*."
- **Each move checks the record first.** A missing entry stops the move with a message that says what to record
  (Chapter 29 lists every message).
- **Some moves need a signature.** The Sign dialog opens and asks for your login and password (and an
  authenticator code when Settings asks for one). The move happens only when the signature is accepted. A
  signature is needed only when its meaning is ticked in **Signature Required For** (`Settings ▸ ISO Compliance`,
  Chapter 4); after installation all meanings are ticked. Approvals of document versions and disposal requests
  always use the Sign dialog.
- **Each move is written to the audit trail** with the old and new status and the reason (Chapter 22).
- **Locked statuses** make the form read-only and refuse saving and deletion. Messages, activities and the
  **Clauses** links stay editable on a locked record; some records keep a few more fields open (named in the
  tables).
- **Reopen** (on emergency plans: **Revise**) opens the Sign dialog with the meaning **Reopened**. Only members of
  the group in **Who May Reopen** (Settings; after installation **Administrator**) may reopen. The record goes back
  to the status named "reopen to" in the table.
- **Deleting** is possible only in the first status. Archive the others instead.
- **When you change the status, change nothing else in the same save.** Save your edits first, then press the
  button.

### Signature meanings

| Meaning | Signed when |
|---|---|
| **Approved** | A policy, emergency plan, supplier approval, change request, disposition or transition is approved; an audit report or management review minutes are signed; a document version is obsoleted; an approval step of a document version or a disposal request is signed; a weakened integrity setting is applied |
| **Reviewed** | The reviewer passes a document version to approval (**Review OK**) |
| **Verified** | A corrective action is effective; a supplier corrective action request is closed; an out-of-tolerance assessment or a compliance evaluation is decided |
| **Closed** | A nonconformity, complaint, OH&S incident or change request is closed |
| **Accepted risk** | A risk with the treatment **Accept** goes to monitoring |
| **Reopened** | Any **Reopen** or **Revise** |
| **Authored** | Defined, not used by any step at present |

## 27.2 Standards and transitions (Chapter 5)

### Standard We Run

Buttons need the **Manager** role. Never locked.

| Status | Meaning | How it is reached |
|---|---|---|
| **Implementing** | You are building the management system for this edition | First status |
| **Certified** | You hold a valid certificate | **Mark Certified** (from Implementing or Suspended). Needs **Certification Body**, **Certificate No.** and the climate change determination. Also set automatically when a transition is completed |
| **Transitioning** | You are moving to a newer edition | **Start Transition** and its dialog, from Certified. From Implementing, the dialog sets the target edition and the status stays Implementing |
| **Suspended** | The certification body suspended the certificate | **Suspended** (from Certified or Transitioning) |
| **Withdrawn** | You no longer run this standard | **Withdraw** (from any status). No way back |

### Transition

Buttons need the **Manager** role.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | The gap list was created | First status; made by **Start Transition** | No |
| **In Progress** | You are working through the changed clauses | **Start** (needs at least one changed clause); **Back to Work** from Ready | No |
| **Ready** | Every changed clause is done or not needed | **Ready** (no clause line still open) | No |
| **Transitioned** | The company runs the new edition | **Complete Transition**, signature **Approved**. The standard switches to the new edition, loads its clauses, archives the old edition's lines and returns to Certified | Yes, no reopen |

Transition lines have the status **Open**, **In progress**, **Done** or **Not needed**; they cannot change once the
transition is complete. Editions have **Draft (not yet published)**, **Current**, **Superseded** or **Withdrawn**,
set by the Administrator in the Standards Library. Clause lines of a standard show their readiness: **Ready**,
**Partial**, **Gap** or **Not applicable**.

## 27.3 Plan (Chapters 6 and 7)

### Policy

Buttons need **Top Management** or **Manager**. Policies are never reopened: **New Revision** (on an approved or
communicated policy) makes a new draft copy.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being written | First status | No |
| **Approved** | Top management approved it | **Approve**; needs the **Policy Statement**; signature **Approved**. Earlier approved or communicated policies of the same kind become Superseded | Yes, except **Communicated On**, **Communicated To**, **Next Review** and the controlled document |
| **Communicated** | People were told | **Communicated**; needs **Communicated On**, **Communicated To**, and the controlled document must be effective | Yes, same exceptions |
| **Superseded** | Replaced by a newer revision | Automatic, when a newer policy of the same kind is approved | Yes |

### Risk

Buttons need **User** (on risks you own, or of a process you own), **Top Management** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Identified** | Raised, not yet scored | First status | No |
| **Assessed** | Likelihood and impact scored | **Assessed** (needs **Likelihood** and **Impact**); **Reassess** from Treating or Monitoring; reopen to here | No |
| **Treating** | Treatment actions under way | **Treat** (hidden when the **Treatment** is Accept); needs a treatment plan or treatment actions | No |
| **Monitoring** | Treated or accepted; watched | **Monitor** (from Assessed or Treating); no treatment action still open; residual scores unless accepted. With the treatment Accept: signature **Accepted risk** | No |
| **Closed** | No longer relevant | **Close** (from Identified, Assessed or Monitoring) | Yes; reopen to Assessed |

### Opportunity

Buttons need **User** (own opportunities, or of a process you own) or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Identified** | Raised | First status | No |
| **Evaluated** | Benefit and feasibility rated | **Evaluated** (from Identified or Deferred); reopen to here | No |
| **Pursuing** | Being acted on | **Pursue** | No |
| **Deferred** | Put off for later | **Defer**; needs the reason | No |
| **Realised** | The benefit was obtained | **Realised**; needs the **Realised Outcome** and no open action | Yes; reopen to Evaluated |
| **Rejected** | Not pursued | **Reject** (from any open status); needs the reason | Yes; reopen to Evaluated |

### Objective

Buttons need **Process Owner** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being planned | First status | No |
| **In Progress** | Being worked on and measured | **Start**; needs the end date and at least one plan line (clause 6.2.2); reopen to here | No |
| **Achieved** | Target met | **Achieved**; the last measurement meets the target | Yes; reopen to In Progress |
| **Missed** | Target not met by the end | **Missed**; needs at least one measurement | Yes; reopen to In Progress |
| **Cancelled** | Dropped | **Cancel** (from Draft or In Progress) | Yes; reopen to In Progress |

### Change request

Buttons need **User** (own change requests), **Top Management** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Requested | First status | No |
| **Assessing Impact** | Effects being assessed | **Assess Impact**; needs what changes and why. Six impact areas are added (risks and opportunities, documents, competence and training, customers, suppliers, legal) | No |
| **Waiting Approval** | Impact assessed | **Submit for Approval**; every impact area assessed | No |
| **Implementing** | Approved; being carried out | **Approve**, signature **Approved**. The impact assessment is now fixed | No |
| **Verifying** | Done; result being checked | **Implemented**; implementation tasks closed and **Implemented On** set; reopen to here | No |
| **Closed** | Verified | **Close**; needs the **Verification Result**; signature **Closed** | Yes, except **Verification Result**; reopen to Verifying |
| **Rejected** | Refused | **Reject** (from Draft, Assessing Impact or Waiting Approval) | Yes; no **Reopen** button |

## 27.4 Support (Chapters 8, 9 and 10)

### Document version

Buttons need **User** (review), **Process Owner** (own documents) or **Document Controller**. Approval steps are
signed by the approvers named on the route, whatever their role.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being written | First status; **Back to Draft** from In Review or In Approval | No |
| **In Review** | With the reviewer | **Send for Review** (internal documents); needs content or a file, a reviewer who is not the author, **What Changed** from revision 2, and **Effective From** | No |
| **In Approval** | With the approvers | **Review OK**, by the reviewer only; signature **Reviewed**. The document type needs an approval route, and an approved change request when the type asks for one. One approval line per route step; each approver gets an activity | No |
| **Approved** | Every step signed | Automatic when the last step is signed with **Approve** (signature **Approved**). Becomes Effective at once when **Effective From** has come | Yes |
| **Effective** | In force | Automatic (above, or the hourly job), or **Make Effective** (approved version on its date; external document from Draft). The earlier effective version becomes Superseded; the next review date is set; readers get read confirmations | Yes |
| **Superseded** | Replaced by a newer revision | Automatic | Yes |
| **Obsolete** | Withdrawn | **Make Obsolete** (from Effective); signature **Approved** | Yes |

Versions are never reopened: start a new revision with **New Version** on the document. The document itself shows
**Not yet effective**, **Effective** or **Obsolete**. Approval steps are **Pending**, **Approved** or
**Cancelled**; read confirmations are **To read** or **Read**.

### Disposal request

Buttons need the **Manager** role; **Approve** and **Carry Out** need the **Administrator** role.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being prepared | First status | No |
| **Waiting for Approvals** | Submitted | **Ask for Approvals**; the retention rule is not under legal hold, records are past retention, and archiving is possible for that kind of record. The request can no longer be edited | No (but edits refused) |
| **Approved** | Two administrators agreed | Automatic once two ISO Administrators other than the requester signed **Approve** (signature **Approved**) | Yes |
| **Done** | Records archived or deleted | **Carry Out** (not under legal hold) | Yes |
| **Cancelled** | Dropped | **Cancel** (any status before Done) | Yes |

### Training session

Buttons need **Process Owner** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Planned** | Scheduled | First status | No |
| **Held** | Took place | **Held**; needs **Held On** and **Attendees**. When a competence is set, attendees get it as qualifications; the effectiveness check is due 90 days later, with an activity for the responsible person; reopen to here | No |
| **Evaluated** | Effectiveness checked | **Effectiveness Checked**; needs the **Verdict** and the result | Yes; reopen to Held |
| **Cancelled** | Not held | **Cancel** (from Planned) | Yes; no **Reopen** button |

Qualifications show **Valid**, **Expiring** (within 60 days) or **Expired**. The competence matrix shows **Met**, **Expiring**,
**Below level**, **Expired** or **Missing**.

### Measuring equipment

Buttons need **User** or **Manager**. Never locked.

| Status | Meaning | How it is reached |
|---|---|---|
| **In Service** | May be used | First status; **Return to Service** (out-of-tolerance assessments decided, last calibration left within tolerance, and calibrated again after being taken out of service) |
| **Out of Tolerance** | Found out of tolerance | Automatic, when a calibration is confirmed with the result out of tolerance |
| **Out of Service** | Not to be used | **Take Out of Service** |

The **Calibration** column shows **Calibrated**, **Due soon** (within 14 days), **Overdue** or **Never calibrated**.

### Calibration and out-of-tolerance assessment

Buttons need **User** or **Manager**.

| Record | Status | How it is reached | Locked |
|---|---|---|---|
| Calibration | **Draft** | First status | No |
| Calibration | **Done** | **Confirm**; an external calibration needs the laboratory and certificate number; the equipment needs a tolerance. Found out of tolerance: an assessment is created and the equipment goes to Out of Tolerance | Yes, no reopen |
| Calibration | **Cancelled** | **Cancel** | Yes |
| Out-of-tolerance assessment | **Open** | Created automatically by the calibration | No |
| Out-of-tolerance assessment | **Decided** | **Decide**; needs **Measurements Affected**, the **Decision** and its reasoning; signature **Verified** | Yes, no reopen |

## 27.5 Operation (Chapters 11 to 14)

### Nonconformity

Buttons need **User** or **Manager**. A Reader may raise a nonconformity but not move it.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Raised** | Reported | First status | No |
| **Contained** | The effect is stopped | **Contained**; needs the **Containment** and an owner. **Containment Verified** then ticks the check (no status change); **Back** from Investigating | No |
| **Investigating** | Cause being found | **Investigate** (only after the containment is verified); **Back** from Action | No |
| **Action** | Actions planned | **Actions Planned**. Major, critical and repeat nonconformities need a concluded root cause analysis; minor ones an analysis or **Why No Root Cause Analysis**; at least one action not cancelled. **Back** from Verifying; reopen to here | No |
| **Verifying** | Actions done; effect being checked | **Actions Implemented**; no action still Draft, Planned or In Progress; no disposition still Proposed | No |
| **Closed** | Finished | **Close**; every action Effective or Cancelled, every disposition Done or Cancelled, a cost entry or **No Costs to Record**; signature **Closed** | Yes; reopen to Action |
| **Cancelled** | Not a nonconformity | **Cancel** (from Raised or Contained) | Yes; no **Reopen** button |

### Disposition of nonconforming output

Buttons need **User** with write access to the nonconformity.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Proposed** | Decision proposed | First status | No |
| **Approved** | Decision approved | **Approve**; the nonconformity is not closed; a concession needs its reference; use as is, concession and regrade need the reason; signature **Approved** | Yes, except the execution fields (**Carried Out On**, **How It Was Carried Out**, **Conformity Verified Again**, the execution document) |
| **Done** | Carried out | **Carried Out**; needs the date and how; rework and repair need **Conformity Verified Again** | Yes |
| **Cancelled** | Dropped | **Cancel** (from Proposed or Approved) | Yes |

### Root cause analysis

Buttons need **User** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Analysing** | Analysis under way | First status; reopen to here | No |
| **Concluded** | Root cause stated | **Concluded**; needs the root cause, the **Cause Category** and the method's own entries (5 Whys: three answers, a marked and verified root cause; Fishbone: a marked and verified root cause; 8D: D5 and D7; Is / Is not: what is different). Linked nonconformities are checked again for repeats | Yes; reopen to Analysing |

### Corrective action

Buttons need **User** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Proposed | First status | No |
| **Planned** | Owner, date and plan set | **Planned** (from Draft) or **Plan Next Iteration** (from Not Effective). Needs owner, due date and what will be done; when a check is needed, **Effective When** and **Check On**, after the due date | No |
| **In Progress** | Being carried out | **Start** | No |
| **Implemented** | Done, waiting for the check | **Implemented**; no task still open. **Implemented On** is set | No |
| **Checking** | Effectiveness being checked | **Check Effectiveness**; the check date has come; reopen to here | No |
| **Effective** | It worked | **Effective**; the result is recorded and the measured value meets the target; signature **Verified** | Yes; reopen to Checking |
| **Not Effective** | It did not work | **Not Effective**; the result is recorded. The iteration is kept and the owner gets an activity to plan the next one | No |
| **Cancelled** | Dropped | **Cancel** (from Draft, Planned or Not Effective) | Yes; no **Reopen** button |

**CAPA Ageing** groups open actions by stage: **Being carried out**, **Effectiveness check** and **Not effective,
planned again**.

### Complaint

Buttons need **User** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **New** | Received | First status (also from the portal, website or helpdesk) | No |
| **Acknowledged** | Receipt confirmed | **Acknowledge**. Late against the deadline: recorded as missed. The customer gets the email "Complaint Received" when they have an email address | No |
| **Investigating** | Being looked into | **Investigate** (from Acknowledged) or **Investigate Further** (from Answered); needs the handler. Also automatic when the customer does not accept the answer on the portal; reopen to here | No |
| **Answered** | Answer sent | **Send Answer** (from Acknowledged or Investigating); needs the **Answer to the Customer**. The customer gets the answer by email | No |
| **Closed** | Finished | **Close**; needs the **Customer Reaction**; a justified complaint needs a nonconformity or an action, and a cost entry or **No Costs to Record**; signature **Closed** | Yes, except **Satisfaction**; reopen to Investigating |
| **Cancelled** | Not a complaint | **Cancel** (from New) | Yes; no **Reopen** button |

### Concern

Buttons need **User** (concerns assigned to you) or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Received** | Reported (named, anonymous or speak-up) | First status | No |
| **Triage** | Being sorted | **Start Triage** | No |
| **Investigating** | Being investigated | **Investigate**; needs the **Severity** and the **Investigator**; reopen to here | No |
| **Resolved** | Outcome known | **Resolved**; needs the **Outcome** | No |
| **Closed** | Finished | **Close** (from Triage or Resolved); the reporter must have been told the outcome (**Reply to Reporter** sets **Feedback Given On**) | Yes, except **Feedback Given On**; reopen to Investigating |

### Supplier approval

Buttons need **Auditor** or **Manager**. Never locked.

| Status | Meaning | How it is reached |
|---|---|---|
| **Being Evaluated** | Not yet approved | First status; **Re-evaluate** (from Approved or Disqualified) |
| **Approved** | On the approved supplier list | **Approve** (from Being Evaluated, Approved with Conditions or On Probation); needs **Approved For** and a future **Re-evaluate By**; signature **Approved** |
| **Approved with Conditions** | Approved, with conditions to meet | **Approve with Conditions** (from Being Evaluated); also needs **Conditions**; signature **Approved** |
| **On Probation** | Approved, under watch | **Probation** (from Approved or Approved with Conditions); needs the **Reason** |
| **Disqualified** | Not to be used | **Disqualify** (from any other status); needs the **Reason** |

The contact shows **ISO Supplier Status** with the same values plus **Not evaluated**. Supplier certificates show
**Valid**, **Expiring** (within 60 days) or **Expired**.

### Supplier evaluation

Buttons need **Auditor** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being scored | First status; reopen to here | No |
| **Done** | Scored | **Done**; scores from 0 to 100, weights adding up to 100. A total below **Minimum Supplier Score** on an approved supplier gives the owner an activity to consider probation | Yes; reopen to Draft |

### Supplier corrective action request (SCAR)

Buttons need **User** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being written | First status | No |
| **Sent** | With the supplier | **Send to Supplier** (needs the supplier's email and an **Answer Requested By** date that is not past; the supplier gets the request by email) or **Send Back** from Answered (needs **Our Review**) | No |
| **Answered** | Supplier answered | **Answer Received**, or the supplier's answer on the portal; needs the supplier's root cause and actions | No |
| **Accepted** | Answer accepted | **Accept Answer**, signature **Approved**; reopen to here | No |
| **Closed** | Effectiveness verified | **Close**; needs **Effectiveness Verified**; signature **Verified** | Yes; reopen to Accepted |
| **Cancelled** | Dropped | **Cancel** (from Draft or Sent) | Yes; no **Reopen** button |

## 27.6 EHS (Chapters 15, 16 and 17)

### Compliance obligation and compliance evaluation

Obligation buttons need **Process Owner** or **Manager**; evaluation buttons **User** or **Manager**.

| Record | Status | How it is reached | Locked |
|---|---|---|---|
| Obligation | **Draft** | First status | No |
| Obligation | **In Force** | **In Force**; needs **What Is Required** and an owner; reopen to here. **Evaluate Compliance** opens an evaluation | No |
| Obligation | **Retired** | **Retire** (from Draft or In Force); no evaluation still in draft | Yes; reopen to In Force |
| Evaluation | **Draft** | First status; only for obligations in force | No |
| Evaluation | **Done** | **Sign and Close**; needs the **Result**, the **Evidence**, a date not in the future, and a nonconformity when not compliant; signature **Verified** | Yes, except the evidence files |
| Evaluation | **Cancelled** | **Cancel** | Yes |

### Emergency plan and drill

Plan buttons need **Process Owner** or **Manager**; drill buttons **User** or **Manager**.

| Record | Status | How it is reached | Locked |
|---|---|---|---|
| Plan | **Draft** | First status | No |
| Plan | **Under Revision** | **Revise** (reopen, signature **Reopened**) | No |
| Plan | **Approved** | **Approve** (from Draft or Under Revision); needs the response and a responsible person; signature **Approved**. **Plan a Drill** shows here | Yes; revise to Under Revision |
| Plan | **Retired** | **Retire** | Yes |
| Drill | **Planned** | First status (**Plan a Drill**) | No |
| Drill | **Done** | **Done**; needs the result and what happened, a date not in the future; a response that did not fully work needs the lessons learned and an action (**Create Action**) | Yes, except the evidence files |
| Drill | **Cancelled** | **Cancel** | Yes |

### Environmental aspect (ISO 14001)

Buttons need **User** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Identified** | Listed | First status | No |
| **Evaluated** | Rated | **Evaluated**; needs **Severity**, **Frequency** and the **Environmental Impact**; a significant aspect needs **Operational Controls** or a control document; an emergency condition needs its **Emergency Plan**; reopen to here | No |
| **Obsolete** | No longer applies | **Obsolete** | Yes; reopen to Evaluated |

### OH&S hazard, incident and worker consultation (ISO 45001)

Buttons need **User** or **Manager**.

| Record | Status | How it is reached | Locked |
|---|---|---|---|
| Hazard | **Identified** | First status | No |
| Hazard | **Assessed** | **Assessed**; needs likelihood, severity and controls; a high or critical risk controlled only by administrative controls or PPE needs **Why Nothing Higher**; reopen to here | No |
| Hazard | **Obsolete** | **Obsolete** | Yes, controls included; reopen to Assessed |
| Incident | **Reported** | First status | No |
| Incident | **Investigating** | **Investigate**; needs **Immediate Actions** and the investigator | No |
| Incident | **Actions** | **Actions Decided**; reopen to here | No |
| Incident | **Closed** | **Sign and Close**; a serious incident needs a concluded root cause analysis; a reportable one needs **Reported On** and **Authority Reference**; a linked nonconformity must be closed; signature **Closed** | Yes; reopen to Actions |
| Incident | **Cancelled** | **Cancel** (from Reported) | Yes |
| Consultation | **Planned** | First status | No |
| Consultation | **Held** | **Held**; needs **Held On**, the **Outcome**, the **Workers and Representatives** and **Non-Managerial Workers Took Part** | Yes, no reopen |
| Consultation | **Cancelled** | **Cancel** | Yes |

## 27.7 Check (Chapters 18, 19 and 20)

### Audit programme

Buttons need **Auditor** or **Manager**. Never locked.

| Status | Meaning | How it is reached |
|---|---|---|
| **Draft** | Being planned | First status |
| **Active** | Running; proposes audits | **Activate**; needs the **Standards** it covers. **Propose Audits** creates draft audits |
| **Closed** | Finished | **Close** |

### Audit

Buttons need **Auditor** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being prepared | First status; **Back to Draft** from Planned | No |
| **Planned** | Scope, date and team fixed | **Planned**; needs **Scope**, the start date and a **Lead Auditor**; no team member may own an audited process; first-party auditors need a valid auditor qualification | No |
| **In Progress** | Being carried out | **Start (Opening Meeting Held)**; needs **Opening Meeting** and checklist lines. The team is now fixed; lines are scored with **Run Audit** | No |
| **Reporting** | Report being written | **Report**; every checklist line scored; reopen to here | No |
| **Closed** | Report signed | **Sign and Close**, by the lead auditor only; every nonconformity finding has its nonconformity; **Conclusion** and **Closing Meeting** recorded; signature **Approved** | Yes, except the evidence files; reopen to Reporting |
| **Cancelled** | Not held | **Cancel** (from Draft or Planned) | Yes |

Checklist lines are scored **Not scored**, **Compliant**, **Nonconformity**, **Observation** or **Not
applicable**. A line scored Nonconformity or Observation gets a finding. Findings are graded **Major
nonconformity**, **Minor nonconformity**, **Observation**, **Opportunity for improvement** or **Positive
finding**.

### Management review

Buttons need **Top Management** or **Manager**.

| Status | Meaning | How it is reached | Locked |
|---|---|---|---|
| **Draft** | Being prepared | First status | No |
| **Scheduled** | Date and chair set | **Schedule**; needs **Meeting** and **Chair**. A KPI snapshot is taken and the inputs prepared | No |
| **Held** | Meeting took place | **Meeting Held**; every mandatory input has its discussion; reopen to here | No |
| **Closed** | Minutes signed | **Sign Minutes**, by the chair only; needs the **Conclusion**; every decision has an owner and a due date; signature **Approved** | Yes, inputs and decisions included; reopen to Held |
| **Cancelled** | Not held | **Cancel** (from Draft or Scheduled) | Yes |

### KPIs and snapshots

KPIs have no status bar. A KPI counts in snapshots and objective measurements only once a Manager presses
**Approve**; any change to its definition clears the approval. Snapshots cannot be changed or deleted.

## 27.8 Integrity and exports (Chapters 21 and 22)

| Record | Statuses | How they are reached |
|---|---|---|
| Signed settings change | **Waiting for Signature**, **Applied**, **Cancelled** | Created when Settings weakens a control; **Sign and Apply** (Administrator, signature **Approved**) or **Cancel**. Applied and Cancelled are locked |
| Export (background job) | **Queued**, **Running**, **Done**, **Failed** | Set by the background job; **Download** when Done |
| Evidence share | **Active**, **Expired**, **Revoked** | Computed: **Revoke**, or the expiry date passed |

# 28 Scheduled actions and automation

ISO Compliance does part of its work by itself: scheduled actions (Odoo's "cron" jobs) send reminders, make
approved documents effective and keep the audit trail sealed; some button presses and saves create records,
activities and emails as a side effect. This chapter lists all of them, so you know what to expect and what to
check when something did not happen.

## 28.1 Scheduled actions

You find them in `Settings ▸ Technical ▸ Scheduled Actions` (developer mode), all named "ISO: …". Times are the
first run after installation, in the server's time; later runs follow the interval.

| Name | Runs | What it does | Chapter |
|---|---|---|---|
| **ISO: Seal Audit Trail** | Every minute | Seals the new audit trail entries of each company into the chain of seals | 22 |
| **ISO: Anchor Audit Trail** | Daily, 01:00 | Records the latest seal of each company as the day's anchor and emails it to the **Anchor Email** (Settings). Without an address the anchor stays in the database only | 22 |
| **ISO: Verify Audit Trail** | Daily, 02:00 | Recomputes every entry, seal and anchor; stores the result in Settings (**Integrity Check**); on failure emails the ISO Administrators | 22 |
| **ISO: Review Reminders** | Daily, 04:00 | An "ISO: Review" activity for the owner (or the creator) when a record's **Next Review** date is 7 days away or past: context issues, interested parties, processes, policies, risks, opportunities, aspects, hazards, communication plan lines, documents and the other records with a review date | 6, 7, 8 |
| **ISO: Transition Deadlines** | Weekly | An "ISO: Transition Deadline" activity on a transition in Draft or In Progress with open clause lines when its deadline is 90 days away or past | 5 |
| **ISO: Concern Triage SLA** | Hourly | A concern still **Received** 48 hours after it came in: an "ISO: Triage Concern" activity for every ISO Manager, once | 13 |
| **ISO: Documents Become Effective** | Hourly | Moves approved document versions to **Effective** when their **Effective From** date has come in the company's time zone | 8 |
| **ISO: Qualification Expiry** | Daily, 04:30 | An "ISO: Qualification Expiry" activity 60, 30 and 7 days before a qualification expires, each once; to the person's user, else an ISO Manager | 9 |
| **ISO: Calibration Due** | Daily, 05:00 | An "ISO: Calibrate" activity for the equipment's responsible person when equipment in service is due within 14 days or overdue | 10 |
| **ISO: Retention Review** | Weekly | A To-Do for an ISO Administrator when records under a retention rule (not on legal hold) are past retention. Nothing is deleted | 8, 22 |
| **ISO: Action Effectiveness Due** | Daily, 05:10 | An "ISO: Check Action Effectiveness" activity for the owner of an **Implemented** action whose **Check On** date has come | 12 |
| **ISO: Complaint Deadlines** | Hourly | A complaint still **New** after its acknowledgement deadline is marked as missed (trail event "deadline missed") and up to three ISO Managers get an "ISO: Complaint" activity, once | 13 |
| **ISO: Supplier Certificate Expiry** | Daily, 05:20 | 60, 30 and 7 days before a verified certificate expires: an "ISO: Supplier Follow-up" activity and the email "ISO: Supplier Certificate Expiring" to the supplier, each once | 14 |
| **ISO: Supplier Re-evaluation** | Daily, 05:30 | An "ISO: Supplier Follow-up" activity a month before an approval's **Re-evaluate By** date, once per approval period | 14 |
| **ISO: Supplier Answers Overdue** | Daily, 05:40 | An "ISO: Supplier Answer" activity to chase a supplier whose answer to a sent SCAR is late, once | 14 |
| **ISO: Propose Audits (Risk-Based)** | Monthly | Active programmes with a risk-based frequency propose the audits that fall due (same as **Propose Audits**) | 18 |
| **ISO: Monthly KPI Snapshot** | Monthly | Freezes the approved KPIs of the month that ended, once per company | 19 |
| **ISO: Objective Measurements** | Daily | Objectives **In Progress** measured by an approved KPI get one measurement per finished period | 7, 19 |
| **ISO: Weekly Digest** | Weekly | Emails "ISO: Weekly Digest" to the ISO Managers of each company: KPIs of the last snapshot, open nonconformities, effectiveness checks due, late complaints, overdue calibrations, overdue SCARs, audits planned | 19 |
| **ISO: Background Jobs** | Daily, and at once when an export is queued | Runs queued exports (evidence packs), 20 at a time, each as the user who asked for it | 21 |
| **ISO: Compliance Obligation Reminders** | Daily | A To-Do for the owner of an obligation in force when its next evaluation is within 14 days, or its permit expires within 60 days | 15 |
| **ISO: Emergency Drill Reminders** | Daily | A To-Do for the responsible person a month before an approved plan's next drill falls due | 15 |
| **ISO: Qualifications from Employee Skills** | Daily | Employees and Skills Connection: creates and updates the qualifications that follow employee skills; qualifications entered by hand are never changed | 23 |
| **ISO: Calibration Maintenance Requests** | Daily | Maintenance Connection: a preventive maintenance request for linked equipment in service that is due within **Calibration Requests Ahead (Days)** (14 by default) or never calibrated, one open request at a time | 23 |

![FIG-28-01] caption: The scheduled actions of ISO Compliance | shoot: Screenshot the Scheduled Actions list filtered on "ISO:" | nav: Settings ▸ Technical ▸ Scheduled Actions, search "ISO:" | capture: The list with the columns Name, Next Execution Date and Interval, all ISO rows visible | data: Demo database claude_iso20_manual, developer mode on

> [!IMPORTANT] Scheduled actions run only when the Odoo server runs its cron workers. On a server started with
> `--max-cron-threads=0`, or with cron disabled, no reminder is sent, approved documents do not become effective
> on their date and the audit trail is not sealed. The integrity check then reports "entries are still unsealed
> after an hour". You can seal and verify by hand with **Seal Now** and **Verify Now** in
> `Settings ▸ ISO Compliance ▸ Integrity Check`.

## 28.2 Automatic emails

Each email uses an Odoo email template (`Settings ▸ Technical ▸ Email Templates`, search "ISO:"). You may change
their wording there.

| Template | Sent when | To |
|---|---|---|
| **ISO: Complaint Received** | A complaint moves to **Acknowledged** | The customer, when they have an email address |
| **ISO: Complaint Answer** | A complaint moves to **Answered** (**Send Answer**) | The customer, when they have an email address |
| **ISO: Supplier Corrective Action Request** | A SCAR is sent (**Send to Supplier**, **Send Back**) | The supplier |
| **ISO: Supplier Certificate Expiring** | 60, 30 and 7 days before a certificate expires (scheduled action) | The supplier, when they have an email address |
| **ISO: Weekly Digest** | Weekly (scheduled action) | The ISO Managers of the company who have an email address |
| **ISO: Audit Trail Anchor** | Daily (scheduled action) | The **Anchor Email** set in Settings |
| **ISO: Audit Trail Integrity Alert** | The integrity check fails (daily, or **Verify Now**) | The ISO Administrators of the company who have an email address |
| Survey invitation (Odoo's own template) | A complaint is closed | The customer, when **Survey After a Complaint** is set and they have an email address (Surveys Connection, Chapter 23) |

Odoo also sends its usual notification email for each activity assigned to a user, depending on the user's
notification preference.

## 28.3 Automatic activities

| Activity type | Created when | Assigned to | Summary on screen |
|---|---|---|---|
| **ISO: Triage Concern** | A concern is reported; again after 48 hours without triage | The first ISO Manager (else the administrator); then every ISO Manager | "Triage concern *name*"; "Concern *name* waits for triage for more than 48 hours" |
| **ISO: Approve Document** | A version enters **In Approval**, and for each next step | Each approver of the open steps (not the author) | "Approve *version*: *step*" |
| **ISO: Read Document** | A version becomes effective and its type has **Readers Must Acknowledge** | Each reader in the document's audience | "Read *document*" |
| **ISO: Retrieve Controlled Copies** | A new version becomes effective while controlled copies of older versions are out | The document owner | "Retrieve *count* controlled copies of earlier revisions" |
| **ISO: Review** | Next review date within 7 days | The record's owner, else its creator | "Review *name*" |
| **ISO: Transition Deadline** | Transition deadline within 90 days, clause lines still open | The transition owner, else its creator | "*count* changed clauses open, transition deadline *date*" |
| **ISO: Qualification Expiry** | 60, 30 and 7 days before expiry | The person's user, else an ISO Manager | "*qualification* expires in *days* days" |
| **ISO: Training Effectiveness** | A training session is **Held** | The session's responsible person, due 90 days later | "Check whether *training* worked" |
| **ISO: Calibrate** | Calibration due within 14 days or overdue | The equipment's responsible person | "Calibrate *equipment*" |
| **ISO: Check Action Effectiveness** | An implemented action reaches **Check On**; an action is **Not Effective** | The action owner | "Check whether *action* worked"; "Not effective: plan iteration *n* of *action*" |
| **ISO: Complaint** | A complaint is acknowledged late, or not at all by the deadline | Up to three ISO Managers | "Complaint *name* was not acknowledged in time" |
| **ISO: Supplier Answer** | A SCAR answer is late | The SCAR owner | "*supplier* has not answered *SCAR*" |
| **ISO: Supplier Follow-up** | Re-evaluation due within a month; certificate expiring; evaluation score below the minimum; certificate uploaded on the portal | The approval owner | "Evaluate *supplier* again"; "*certificate* of *supplier* expires in *days* days"; "Score *score* is below *minimum*: consider probation for *supplier*"; "Check the certificate *name* uploaded by *supplier*" |
| To-Do | A new complaint arrives from the portal, the website or a helpdesk ticket | ISO Managers | "New complaint from *customer* on the portal: acknowledge and assign it" (or "on the website", or "Complaint from helpdesk ticket *ticket*: acknowledge and assign it") |
| To-Do | A customer does not accept the answer on the portal | The complaint handler | "*customer* did not accept the answer: look again" |
| To-Do | Records past retention | An ISO Administrator | "*count* records past retention under *rule*: decide what to do" |
| To-Do | Obligation evaluation due or permit expiring | The obligation owner | "Evaluate compliance with *obligation* by *date*" or "*obligation* expires on *date*: renew it" |
| To-Do | Drill due within a month | The plan's responsible person | "Run a drill of *plan*" |
| To-Do | Too many failed signatures | Every ISO Administrator | "Signing locked for *user*" |

Activities created by the app are marked done by the app when the work is done: the approval activity when the
step is signed, the read activity when the reader presses **I Have Read It**, the effectiveness activity when the
action or training is checked, the SCAR activity when the answer comes in.

## 28.4 Automatic changes when you save or press a button

| When | What happens | Chapter |
|---|---|---|
| A nonconformity is created, or its item reference, process, type, partner or analysis changes | Repeat check: an earlier nonconformity within **Repeat Window (Days)** with the same item, process and type, partner, or cause category is linked; the severity goes up one level (once); a note and a trail event are written | 11 |
| A root cause analysis is concluded | Its nonconformities are checked again for repeats | 12 |
| A document version is approved | Effective at once when **Effective From** has come, else on that date (hourly action) | 8 |
| A document version becomes effective | The earlier effective version is superseded; **Next Review** is set from the type's review period; read confirmations are created when the type asks for them | 8 |
| A policy is approved | Earlier approved or communicated policies of the same kind are superseded | 6 |
| A change request enters **Assessing Impact** | Six impact areas are added | 7 |
| A calibration is confirmed out of tolerance | An out-of-tolerance assessment is created and the equipment goes to **Out of Tolerance** | 10 |
| A training session is **Held** | Qualifications for the attendees (when a competence is set), effectiveness due date 90 days later | 9 |
| A corrective action is **Not Effective** | The iteration is stored; the next planning starts a new iteration | 12 |
| A checklist line is scored **Nonconformity** or **Observation** | A finding is created (minor nonconformity or observation) | 18 |
| A management review is **Scheduled** | A KPI snapshot is taken and the inputs are prepared | 20 |
| A transition is **Transitioned** | The standard switches edition, loads the new clauses, archives the old ones and is Certified again | 5 |
| A disposal request is **Done** | The records are archived or deleted and a trail event lists them | 22 |
| A weakening change in `Settings ▸ ISO Compliance` is saved | A **Signed Settings Change** waits for an Administrator's signature; stricter values apply at once | 4, 22 |
| A complaint is closed (Surveys Connection) | The customer is invited to the satisfaction survey | 23 |
| A complaint is answered or closed (Helpdesk Connection) | The helpdesk ticket gets a message | 24 |
| A version becomes effective, superseded or obsolete (Documents and Knowledge Connections) | The copy in Documents is filed or re-tagged; the Knowledge article is updated or archived | 24 |
| Every status change, signature, settings change and tracked field | An audit trail entry | 22 |

# 29 Troubleshooting and error messages

This chapter lists every message ISO Compliance and its connections show when they refuse an action, grouped by
area, with what causes it and what to do. Words in *italics* stand for the name, number or value Odoo fills in.
The last section covers common situations that show no message at all: a missing menu, a form you cannot edit, a
connection you cannot find.

Most messages appear in Odoo's red error dialog when you press a button or save. Close the dialog, record what the
message asks for, save, and press the button again. Nothing was changed by the refused action.

## 29.1 Statuses, locks and deletion

These messages come from the rules every record shares (Chapter 27).

| Message | When it appears | What to do |
|---|---|---|
| "Change the status on its own, then edit the other fields." | A save (usually an import or an API call) changes the status together with other fields | Save the other fields first, then change the status with its button |
| "Only records still in their first status can be deleted. Archive the others instead." | You delete a record past its first status | Archive it (**Action ▸ Archive**). Records in the audit trail are never deleted |
| "*Record* cannot go from *status* to *status*." | The move is not allowed from the current status: another user moved the record, the screen was out of date, or an import set a wrong status | Reload the page and use the buttons shown. Chapter 27 lists the allowed moves |
| "Moving *record* to *status* needs a signature." | The move was attempted without the Sign dialog (import, API, automated action) while its meaning is required in Settings | Press the button on the form and sign |
| "*Record* is locked. Reopen it to change: *fields*" | You save a change on a record in a locked status (closed, effective, signed) | Leave it as it is, or press **Reopen** (needs the **Who May Reopen** group) and sign |
| "Locked records cannot be deleted." | You delete a locked record | Locked records are evidence. Archive them, or use a retention rule and a disposal request (Chapter 8) |
| "Only locked records can be reopened." | **Reopen** on a record that is not locked, or has no reopen status | Nothing to reopen: edit the record directly |

## 29.2 Signatures

The Sign dialog asks for your login and password, plus an authenticator code when Settings asks for one
(Chapter 22).

| Message | When it appears | What to do |
|---|---|---|
| "Wrong login, password or code. Nothing was signed." | Shown inside the Sign dialog (not a red dialog): the login is not yours, or the password or code is wrong. The failed attempt is recorded | Type your own login and password again. After the number of **Failed Signatures Before Lockout** (3 by default) within the **Lockout Window (Minutes)** (15 by default), signing is blocked |
| "Signing is blocked after too many failed attempts. Try again later or ask an administrator." | Too many failed signatures in the lockout window. The ISO Administrators get a "Signing locked for *user*" To-Do | Wait until the lockout window has passed, or ask an Administrator to check `Configuration ▸ Signature Attempts` |
| "Give the reason for your signature." | **Sign** with an empty reason | Type why you sign (for example "Report agreed at the closing meeting") |
| "Set up two-factor authentication on your account before signing." | Settings asks for an authenticator code (**Authenticator Code for Signers**, or the field history **Regulated**) and your user has none | Set up two-factor authentication in your user preferences (**My Profile ▸ Security**), then sign |
| "You are not allowed to reopen records." | **Reopen** by a user outside the **Who May Reopen** group | Ask a member of that group (after installation: ISO Administrators) |
| "This record cannot be reopened." | The record is no longer locked, or its reopen status changed while the dialog was open | Reload the record |
| "This signature does not match the requested step." | The Sign dialog was opened for a different step than the record now needs (stale screen) | Close the dialog, reload and press the button again |
| "Unknown signature meaning." | The signature meaning was archived or deleted | An Administrator restores it in `Configuration ▸ Signature Meanings` |
| "The record to sign no longer exists." | The record was deleted, or you lost access to it, while the dialog was open | Reload; check the record still exists |

## 29.3 Settings and integrity records

| Message | When it appears | What to do |
|---|---|---|
| "Turning a control off needs an administrator's signature (Settings asks for it): *controls*." | A control was weakened by a direct write (import, API, another app) instead of through Settings | Change it in `Settings ▸ ISO Compliance`; Settings creates a signed settings change |
| "Only ISO administrators sign changes to the integrity settings." | **Sign and Apply** on a signed settings change by a user who is not an ISO Administrator | An ISO Administrator signs it in `Configuration ▸ Signed Settings Changes` |
| "Audit trail entries are written by the system only." | Someone tries to create a trail entry by hand or by import | Nothing to do: the app writes the trail |
| "Audit trail entries cannot be changed." | An edit of a trail entry | Not possible by design |
| "Audit trail entries cannot be deleted." | A delete of a trail entry | Not possible by design |
| "Seals are written by the sealer only." | A seal created by hand | Use **Seal Now** in Settings, or let the scheduled action run |
| "Seals cannot be changed." | An edit of a seal | Not possible by design |
| "Seals cannot be deleted." | A delete of a seal | Not possible by design |
| "Anchors are written by the system only." | An anchor created by hand | The daily scheduled action writes anchors |
| "Anchors cannot be changed." | An edit of an anchor | Not possible by design |
| "Anchors cannot be deleted." | A delete of an anchor | Not possible by design |
| "Signatures are created by the signature wizard only." | A signature created by hand or by import | Sign with the button on the record |
| "Signatures cannot be changed." | An edit of a signature | Not possible by design |
| "Signatures cannot be deleted." | A delete of a signature | Not possible by design |
| "Signature attempts are recorded by the signature wizard only." | A signature attempt created by hand | Nothing to do |
| "Signature attempts cannot be changed." | An edit of a signature attempt | Not possible by design |
| "Signature attempts cannot be deleted." | A delete of a signature attempt | Not possible by design |

**Seal Now** and **Verify Now** in `Settings ▸ ISO Compliance ▸ Integrity Check` show a notice instead of an error:

| Notice | Meaning |
|---|---|
| "*count* trail entries sealed." | The new entries were sealed |
| "Audit trail verified: *entries* entries in *seals* seals." | The check found nothing wrong |
| "Audit trail check FAILED. See the last check result." | The check found a problem. The result under **Integrity Check** lists it (below), and the Administrators got an alert email |

The last check result can hold these lines. Each one means the audit trail may have been changed outside Odoo.
Do not try to repair it: keep the database as it is, export the result and ask your Odoo administrator and the
supplier to examine it (Chapter 22).

| Result line | Meaning |
|---|---|
| "*entries* entries in *seals* seals verified." | All correct |
| "Seal *number* is missing." | A seal in the chain was deleted |
| "The chain is broken before seal *number*." | A seal does not follow the one before it |
| "Entry *id* was changed after it was written." | A trail entry differs from its hash |
| "Entries were added to or removed from seal *number*." | The entries of a seal changed |
| "Seal *number* was changed after it was written." | A seal differs from its hash |
| "Seal *number* no longer matches the anchor of *date*." | A sealed part of the chain differs from what was anchored that day |
| "*count* entries are still unsealed after an hour: check the sealer." | The scheduled action **ISO: Seal Audit Trail** does not run (Chapter 28). Press **Seal Now** and check the cron workers |

## 29.4 Standards, editions and transitions (Chapter 5)

| Message | When it appears | What to do |
|---|---|---|
| "Before marking *standard* certified, record: *missing*." | **Mark Certified** without **Certification Body**, **Certificate No.** or the climate change determination (clauses 4.1 and 4.2) | Fill the listed fields on the standard, then press the button again |
| "Start the transition from the button so a target edition is set." | The standard was moved to Transitioning without a target edition | Use **Start Transition** |
| "A transition starts from an implementing or certified standard." | **Start Transition**, or **Confirm** in its dialog, on a suspended or withdrawn standard | Mark the standard certified first, or keep it as it is |
| "A transition is already in progress for *standard*." | A second transition while one is not complete | Open the running one in `Audits and Reviews ▸ Transitions` |
| "*edition* has no clauses yet: it is loaded when the standard is published." | The target edition has no clauses in the library | Wait for the standards update that publishes the edition's clauses |
| "There are no changed clauses to assess. Check the crosswalk of *edition*." | **Start** on a transition with no lines | An Administrator checks `Configuration ▸ Crosswalk` |
| "*count* changed clauses are still open." | **Ready** while lines are Open or In progress | Set each line to Done or Not needed |
| "*standard* no longer runs *edition*." | **Complete Transition** when the standard was switched to another edition in the meantime | Check the standard's edition; cancel the outdated transition work |
| "Record the finding before closing *line*." | A transition line set to Done without its finding | Write what you found, then close the line |
| "The transition is complete; its lines can no longer change." | An edit of a line of a transitioned assessment | The record is final |
| "The edition must belong to *standard*." | A standard we run is given an edition of another standard | Choose an edition of the same standard |
| "The transition target must be another edition of the same standard." | The target edition is the current one or of another standard | Choose a newer edition of the same standard |
| "A transition goes between two editions of the standard it belongs to." | A transition with editions of another standard (import) | Correct the editions |
| "Explain why clause *clause* does not apply." | A clause line set to not applicable without **Justification** | Write the justification (ISO 9001 clause 4.3) |
| "A clause and its parent must belong to the same edition." | Library editing: a clause under a clause of another edition | Choose a parent in the same edition |
| "A crosswalk row needs a clause on at least one side." | Library editing: an empty crosswalk row | Set the old clause, the new clause, or both |
| "A new clause has no clause in the older edition." | A crosswalk row marked new with an old clause | Remove the old clause or change the kind of change |
| "A removed clause has no clause in the newer edition." | A crosswalk row marked removed with a new clause | Remove the new clause or change the kind of change |
| "A crosswalk row links editions of the same standard." | A crosswalk row between two standards | Choose clauses of one standard |
| "An edition can only supersede an edition of the same standard." | Library editing: **Supersedes** points to another standard | Choose an edition of the same standard |

## 29.5 Context, interested parties, processes and policies (Chapter 6)

| Message | When it appears | What to do |
|---|---|---|
| "A legal requirement is always an obligation: tick "We Adopt It" for *need*." | A need with the source legal is saved with **We Adopt It** off | Tick **We Adopt It** |
| "A process cannot be its own sub-process." | The parent process is the process itself, or one of its sub-processes | Choose another parent |
| "Write the policy statement before approving it." | **Approve** with an empty **Policy Statement** | Write the statement |
| "Record when and to whom the policy was communicated." | **Communicated** without **Communicated On** or **Communicated To** | Fill both fields |
| "Publish the policy as an effective controlled document first." | **Communicated** while the linked controlled document is not effective | Publish the document (Chapter 8) and link it |

## 29.6 Risks, opportunities, objectives and changes (Chapter 7)

| Message | When it appears | What to do |
|---|---|---|
| "*field* goes from 1 to *size*." | A likelihood or impact score outside the risk matrix scale | Use a score within the scale |
| "Score the likelihood and impact before assessing *risk*." | **Assessed** without both scores | Score **Likelihood** and **Impact** |
| "Choose how the risk is treated; an accepted risk goes straight to monitoring." | **Treat** without a **Treatment**, or with Accept | Choose a treatment; for Accept press **Monitor** |
| "Describe the treatment plan or add treatment actions." | **Treat** with no **Treatment Plan** and no action | Write the plan or add actions |
| "Choose a treatment before monitoring the risk." | **Monitor** without a treatment | Choose the **Treatment** |
| "*count* treatment actions are still open." | **Monitor** while treatment tasks are open | Close the tasks first |
| "Score the residual risk after treatment." | **Monitor** of a treated risk without residual scores | Fill **Residual Likelihood** and residual impact |
| "The scale goes from 3 to 5." | A risk matrix with another size | Use **Scale (3 to 5)** between 3 and 5 |
| "Band *level*: the lowest score is above the highest." | A band's limits are reversed | Swap the limits |
| "Score bands overlap." | Two bands share a score | Make the bands follow each other |
| "The bands must cover every score from 1 to *max*." | A gap in the bands | Extend the bands to cover every score |
| "Rate the benefit and feasibility first." | **Evaluated** on an opportunity without both ratings | Rate **Benefit** and **Feasibility** |
| "Say why the opportunity is deferred." | **Defer** without the reason | Write the decision reason |
| "Say why the opportunity is rejected." | **Reject** without the reason | Write the decision reason |
| "Describe the outcome that was realised." | **Realised** without **Realised Outcome** | Describe it |
| "Some actions are still open." | **Realised** while actions are open | Close the actions |
| "Set the date by which the objective is reached." | **Start** without the end date | Set the date |
| "Plan how the objective is reached (clause 6.2.2) before starting." | **Start** without plan lines | Add at least one line to **Plan** |
| "The last measurement does not meet the target yet." | **Achieved** while the last measurement misses the target | Record a new measurement, or press **Missed** at the end |
| "Record the final measurement first." | **Missed** without any measurement | Add the measurement |
| "Describe what changes and why before assessing the impact." | **Assess Impact** without the description or reason | Fill both |
| "Assess every impact area first: *areas*." | **Submit for Approval** with areas not assessed | Assess each listed area |
| "Describe the impact on *area* ("none" is an answer)." | An impact area ticked as assessed with an empty impact | Write the impact, or "none" |
| "The impact assessment is fixed once the change is approved." | Editing impact areas after approval | Raise a new change request if the impact changed |
| "Some implementation tasks are still open." | **Implemented** while tasks are open | Close the tasks |
| "Record when the change was implemented." | **Implemented** without **Implemented On** | Set the date |
| "Record the verification result before closing." | **Close** without **Verification Result** | Write the result |

## 29.7 Controlled documents, retention and disposal (Chapter 8)

| Message | When it appears | What to do |
|---|---|---|
| "*document* already has a version in progress." | **New Version** while a draft, review or approval version exists | Open it in `Resources ▸ Versions in Progress` |
| "*document* has no effective version yet." | **Open Effective Version** before any version is effective | Wait for the approval, or open the version in progress |
| "Write the content or attach the file first." | **Send for Review** (or **Make Effective** for an external document) with no content and no file | Write the content or attach the file |
| "Choose a reviewer." | **Send for Review** without **Reviewer** | Choose one |
| "The author cannot review their own version." | The reviewer is the author | Choose another reviewer |
| "Say what changed in this revision." | Revision 2 or later without **What Changed** | Fill **What Changed** |
| "Set the date from which the version will be effective." | **Send for Review** without **Effective From** | Set the date |
| "Only the reviewer *reviewer* can pass the review." | **Review OK** by someone else | The named reviewer presses it |
| "Give document type *type* an approval route." | **Review OK** when the type has no route steps | A Manager sets the route in `Configuration ▸ Document Types` |
| "*type* documents change only through an approved change request." | **Review OK** when the type has **Needs a Change Request** and the linked change request is not approved | Link a change request in Implementing, Verifying or Closed |
| "Waiting for: *steps*." | The version was moved to Approved while steps are pending | Wait for the listed approvers |
| "You have no approval step to sign on *version*." | **Approve** by a user without an open step (not an approver, the author, already approved, or a later sequential step) | Check the approval lines; ask the listed approver or their delegate |
| "Internal documents become effective only after approval." | **Make Effective** on a draft internal document | Send it for review |
| "*version* becomes effective on *date*." | **Make Effective** before **Effective From** | Wait: the hourly action makes it effective on that date |
| "You have nothing to confirm on *version*." | **I Have Read It** without a pending read confirmation | Nothing to do |
| "Review and retention periods cannot be negative." | A document type with a negative period | Use 0 or more |
| "Step *step*: choose either one approver or a group." | A route step with both or neither | Set one of them |
| "Step *step*: a single approver approves once; a group needs at least one." | **Approvals Needed** wrong for the step | 1 for a single approver; 1 or more for a group |
| "Nobody can delegate to themselves." | **Delegate** is the delegator | Choose another user |
| "The delegation ends before it starts." | **To** before **From** | Correct the dates |
| "This version is not linked to a change request." | **Attach to Change Request** in the compare dialog | Link the version to a change request first |
| "The zip needs a *documents.csv* with the columns file, title, type, process." | **Import** of a zip without the map file | Add `documents.csv` with those columns |
| "Import at most *count* documents at a time." | More than 500 rows in the map file | Split the zip |
| "This is not a zip file." | The uploaded file is not a zip | Upload a .zip |
| "Keep records for at least a year." | A retention rule with **Keep (Years)** below 1 | Use 1 or more |
| "Integrity records are kept for good: no retention rule may cover them." | A rule on trail entries, seals, anchors, signatures or similar | Choose another kind of record |
| "The rule is under legal hold." | **Request Disposal** on a rule with **Legal Hold** | Lift the hold first, if allowed |
| "No records are past retention under this rule." | **Request Disposal** with nothing due | Nothing to do |
| "The request was submitted for approval: send it back to draft to change it." | Editing a disposal request after **Ask for Approvals** | Cancel it and create a new one (the form has no back-to-draft button) |
| "The retention rule is under legal hold: nothing may be disposed of." | **Ask for Approvals** on a rule under legal hold | Lift the hold, if allowed |
| "No records to dispose of." | **Ask for Approvals** with no record due | Nothing to do |
| "*model* records cannot be archived: choose deletion." | Action archive for a kind of record that cannot be archived | Choose deletion |
| "*count* administrators other than the requester must sign." | The request was moved to Approved with fewer than two approvals | Two other Administrators press **Approve** |
| "The requester cannot approve their own disposal request." | **Approve** by the requester | Another Administrator approves |
| "You already approved this request." | A second **Approve** by the same Administrator | Another Administrator approves |
| "Only ISO administrators approve disposals." | **Approve** by a non-Administrator | An Administrator approves |
| "The request is not waiting for approvals." | **Approve** on a request in another status | Reload the request |
| "The retention rule went under legal hold: nothing may be disposed of." | **Carry Out** after the rule was put on hold | Cancel the request, or lift the hold |

## 29.8 Competence and training (Chapter 9)

| Message | When it appears | What to do |
|---|---|---|
| "A qualification cannot expire before it was obtained." | **Expires On** before the obtained date | Correct the dates |
| "Record the date and the attendees." | **Held** without **Held On** or **Attendees** | Fill both |
| "Record how effective the training was, and why." | **Effectiveness Checked** without the **Verdict** or the result | Fill both |

## 29.9 Measuring equipment and calibration (Chapter 10)

| Message | When it appears | What to do |
|---|---|---|
| "Tolerance and calibration interval must be greater than zero." | **Tolerance (±)** or **Calibrate Every (Days)** is 0 or less | Enter positive values |
| "Decide the out-of-tolerance assessment *name* first." | **Return to Service** while an assessment is open | Decide the assessment (signature **Verified**) |
| "The last calibration must leave *equipment* within tolerance." | **Return to Service** when the last calibration did not leave it within tolerance | Record a calibration that leaves it within tolerance |
| "Calibrate *equipment* again before returning it to service." | **Return to Service** of equipment out of service with no calibration since | Record a new calibration |
| "Record the laboratory and its certificate number." | **Confirm** on an external calibration without **Laboratory** or the certificate number | Fill both |
| "The equipment has no tolerance." | **Confirm** when no tolerance is known | Set the equipment's **Tolerance (±)** |
| "List the affected measurements, then record the decision and its reasoning." | **Decide** without **Measurements Affected**, **Decision** or the reasoning | Fill all three |

## 29.10 Nonconformities and costs (Chapter 11)

| Message | When it appears | What to do |
|---|---|---|
| "Record the containment: what was done at once to stop the effect." | **Contained** without **Containment** | Describe the containment |
| "Choose who is responsible for *nonconformity*." | **Contained** without an owner | Choose the owner |
| "Containment is verified once it is in place." | **Containment Verified** before Contained | Press **Contained** first |
| "Verify that the containment works before investigating." | **Investigate** without **Containment Verified** | Press **Containment Verified** |
| "*severity* and repeat nonconformities need a concluded root cause analysis." | **Actions Planned** on a major, critical or repeat nonconformity without a concluded analysis | Open **Root Cause Analysis** and conclude it (Chapter 12) |
| "Link a root cause analysis, or say why none is needed." | **Actions Planned** on a minor one with neither | Start an analysis or fill **Why No Root Cause Analysis** |
| "Plan at least one correction or corrective action." | **Actions Planned** without an action | **Add Action** |
| "These actions are not implemented yet: *actions*." | **Actions Implemented** while actions are open | Implement them (Chapter 12) |
| "Approve or cancel the proposed dispositions first." | **Actions Implemented** with a proposed disposition | Approve or cancel it |
| "These actions are not verified effective: *actions*." | **Close** while actions are not Effective or Cancelled | Finish the effectiveness checks |
| "Carry out every disposition before closing." | **Close** with dispositions not done | Press **Carried Out** on each |
| "Record the cost of this nonconformity, or tick "No Costs to Record"." | **Close** without a cost entry or **No Costs to Record** | Add a cost, or tick the box. Only Managers and Top Management see the cost fields |
| "*nonconformity* cannot go back from here." | **Back** in Raised, Contained or Closed | Use the buttons shown |
| "Set the supplier on *nonconformity* first." | **Request Supplier Action** without a partner | Set the supplier |
| "The quantity of a disposition must be positive." | A disposition with quantity 0 or less | Enter the quantity |
| "*nonconformity* is closed." | **Approve** on a disposition of a closed nonconformity | Reopen the nonconformity if the decision is still needed |
| "Record the customer's or authority's concession reference." | **Approve** of a concession without **Concession Reference** | Fill it |
| "Explain why the items may be used as they are." | **Approve** of use as is, concession or regrade without the reason | Write the reason |
| "Record when and how the disposition was carried out." | **Carried Out** without the date or how | Fill both |
| "Reworked or repaired items must be verified again before use." | **Carried Out** of rework or repair without **Conformity Verified Again** | Verify the items, then tick it |
| "A cost entry belongs to a record (model and id) or to none." | A cost entry with only half of its link (import) | Link it to a record fully, or not at all |
| "Costs cannot be recorded on *model*." | A cost entry linked to a kind of record without costs | Link it to a nonconformity, action, complaint or SCAR |
| "Record a cost as a positive amount." | **Amount** 0 or less | Enter a positive amount |

## 29.11 Root cause analysis and corrective actions (Chapter 12)

| Message | When it appears | What to do |
|---|---|---|
| "State the root cause." | **Concluded** without the root cause | Write it |
| "Ask "why" at least *count* times." | 5 Whys with fewer than three answers | Add answers |
| "Mark the root cause among the answers." | 5 Whys or fishbone without a line marked as root cause | Mark one |
| "Verify these root causes with evidence first: *causes*." | A root cause line not verified | Record the evidence and tick verified |
| "An 8D needs its permanent actions (D5) and how recurrence is prevented (D7)." | 8D without D5 or D7 | Fill both |
| "Say what distinguishes the cases with the problem from those without it." | Is / Is not without **What Is Different** | Fill it |
| "Choose the category of the root cause (used to detect repeats)." | No **Cause Category** | Choose one |
| "*analysis* is concluded. Reopen it to change its causes." | Editing the causes of a concluded analysis | Reopen it (signature) |
| "Give the action an owner, a due date and say what will be done." | **Planned** with one of these missing | Fill them |
| "Say how and when its effectiveness will be checked." | **Planned** without **Effective When** or **Check On** | Fill both |
| "Check the effectiveness after the action is due, not before." | **Check On** before the due date | Move the check date |
| "Set a new check date for the next iteration." | **Plan Next Iteration** with the old check date | Set a later **Check On** |
| "*count* tasks of this action are still open." | **Implemented** with open tasks | Close the tasks |
| "The effectiveness check is planned for *date*." | **Check Effectiveness** before **Check On** | Wait for the date |
| "Record the result of the effectiveness check." | **Effective** or **Not Effective** without the result | Write **Result of the Check** |
| "The measured value misses the target: the action is not effective." | **Effective** while the measured value misses the target | Press **Not Effective** |
| "Choose the KPI that measures this action." | **Measure Now** without a KPI | Choose the KPI |
| "You may not read the records this KPI counts." | **Measure Now** by a user who may not read the KPI's records | Ask a Manager to measure |
| "*action* is locked." | **Add Task** on an effective or cancelled action | Reopen the action first |

## 29.12 Complaints, concerns and speak-up (Chapter 13)

| Message | When it appears | What to do |
|---|---|---|
| "Choose who handles *complaint*." | **Investigate** without the handler | Set **Handled By** |
| "Write the answer to the customer." | **Send Answer** without the answer | Write **Answer to the Customer** |
| "Record how the customer reacted to the answer." | **Close** without **Customer Reaction** | Fill it |
| "A justified complaint needs a nonconformity or an action." | **Close** of a justified complaint with neither | **Raise Nonconformity**, or add an action |
| "Record the cost of this complaint, or tick "No Costs to Record"." | **Close** of a justified complaint without cost | Add a cost or tick the box (Managers, Top Management) |
| "Give your complaint a subject and describe it." | Portal: a new complaint without subject or description | The customer fills both |
| "Give your name, a valid email, a subject and a description." | Website form `/complaint` incomplete (Website Connection) | The visitor fills every field |
| "Too many complaints were sent in the last hour. Please try again later or write to us." | Website form: more than 30 complaints in an hour | Wait an hour |
| "Describe what happened." | **Raise a Concern** or the speak-up page without a description | Describe it |
| "Too many reports in the last hour. Please try again later." | Speak-up page: more than 30 anonymous reports in an hour | Wait an hour |
| "No report matches this code." | Shown on the follow-up page: the code is wrong | Type the code exactly as shown when the report was sent |
| "Set the severity and the investigator first." | **Investigate** on a concern without **Severity** or **Investigator** | Fill both |
| "Record the outcome of the investigation." | **Resolved** without **Outcome** | Fill it |
| "Tell the reporter the outcome first (Reply to Reporter)." | **Close** without feedback to the reporter | **Reply to Reporter** first |

## 29.13 Suppliers (Chapter 14)

| Message | When it appears | What to do |
|---|---|---|
| "Say what the supplier is approved for." | **Approve** or **Approve with Conditions** without **Approved For** | Fill it |
| "Set the date by which the supplier is evaluated again." | No **Re-evaluate By**, or a date not in the future | Set a future date |
| "List the conditions of the approval." | **Approve with Conditions** without **Conditions** | Fill them |
| "Give the reason." | **Probation** or **Disqualify** without **Reason** | Write the reason |
| "A certificate cannot expire before it was issued." | **Expires On** before **Issued On** | Correct the dates |
| "The evaluation period ends before it starts." | Supplier evaluation period reversed | Correct the dates |
| "Scores go from 0 to 100." | **Done** with a score outside 0–100 | Correct the scores |
| "The weights must add up to 100 %." | **Done** when the three weights do not add up to 100 | Correct the weights |
| "*supplier* has no email address." | **Send to Supplier** without an email on the supplier | Add the email on the contact |
| "Set the date by which the supplier must answer." | **Send to Supplier** without **Answer Requested By**, or with a past date | Set the date |
| "Say what is missing in the answer before sending it back." | **Send Back** without **Our Review** | Write what is missing |
| "Record the supplier's root cause and corrective actions." | **Answer Received** without them | Fill **Supplier Root Cause** and **Supplier Corrective Actions** |
| "Record how the effectiveness of the supplier's actions was verified." | **Close** without **Effectiveness Verified** | Fill it |
| "Give the certificate's name, its expiry date and the file." | Portal: a supplier uploads a certificate without one of these | The supplier fills all three |

## 29.14 Compliance obligations and emergency preparedness (Chapter 15)

| Message | When it appears | What to do |
|---|---|---|
| "Evaluate compliance at least every 60 months." | **Evaluate Every (Months)** outside 1–60 | Use 1 to 60 |
| "Say what the obligation requires." | **In Force** without **What Is Required** | Fill it |
| "Give the obligation an owner who evaluates compliance." | **In Force** without an owner | Choose one |
| "Finish or delete the open evaluation first." | **Retire** with a draft evaluation | Close or delete it |
| "Only obligations in force are evaluated." | **Evaluate Compliance**, or a new evaluation, on an obligation not in force | Press **In Force** first |
| "Record the result of the evaluation." | **Sign and Close** without **Result** | Fill it |
| "Record the evidence the result is based on." | **Sign and Close** without **Evidence** | Fill it |
| "An evaluation cannot be dated in the future." | The evaluation date is after today | Correct the date |
| "Raise a nonconformity for what is not compliant first." | **Sign and Close** of a non-compliant result without a nonconformity | **Raise Nonconformity** |
| "Test the plan at least every 36 months." | **Drill Every (Months)** outside 1–36 | Use 1 to 36 |
| "Describe the response before the plan is approved." | **Approve** without the response | Write it |
| "Name who is responsible for the plan." | **Approve** without a responsible person | Choose one |
| "Drills test an approved plan." | **Plan a Drill** on a plan that is not approved | Approve the plan first |
| "Record what happened and whether the response worked." | **Done** without the result or **What Happened** | Fill both |
| "A drill cannot be recorded before it took place." | **Done** for a drill dated in the future | Wait, or correct the date |
| "Record the lessons learned." | **Done** of a drill that did not fully work, without **Lessons Learned** | Fill it |
| "A response that did not work needs an action to improve the plan." | Same, without an action | **Create Action** |

## 29.15 Environmental aspects (Chapter 16)

| Message | When it appears | What to do |
|---|---|---|
| "Rate the severity and frequency first." | **Evaluated** without both | Rate them |
| "Describe the environmental impact." | **Evaluated** without **Environmental Impact** | Describe it |
| "A significant aspect needs its operational controls (a description or a control document)." | **Evaluated** of a significant aspect without controls | Fill **Operational Controls** or link a document |
| "An aspect of an emergency needs its emergency plan." | Condition Emergency without **Emergency Plan** | Link the plan |
| "The significance threshold is a score between 1 and 25." | Settings: **Significant From** outside 1–25 | Use 1 to 25 |

## 29.16 Occupational health and safety (Chapter 17)

| Message | When it appears | What to do |
|---|---|---|
| "Scores go from 1 to *size* on this matrix." | A hazard score outside the matrix scale | Use a score within the scale |
| "Rate the likelihood and severity of the risk before controls." | **Assessed** without both | Rate them |
| "Record the controls along the hierarchy (8.1.2)." | **Assessed** without controls | Add controls |
| "This risk is controlled only by procedures or PPE: say why elimination, substitution and engineering controls are not feasible." | **Assessed** of a high or critical risk with only administrative controls or PPE | Fill **Why Nothing Higher**, or add a higher control |
| "The hazard is obsolete: its controls cannot change." | Editing controls of an obsolete hazard | Reopen the hazard |
| "An incident cannot be reported before it happened." | The incident's date and time are in the future | Correct the date and time |
| "Record the immediate actions taken." | **Investigate** without **Immediate Actions** | Fill it |
| "Choose who investigates." | **Investigate** without the investigator | Choose one |
| "A serious incident needs a concluded root cause analysis." | **Sign and Close** of a serious incident without a concluded analysis | Conclude the analysis |
| "Record when the incident was reported to the authority, and its reference." | **Sign and Close** of a reportable incident without **Reported On** or **Authority Reference** | Fill both |
| "Close the nonconformity *nonconformity* first." | **Sign and Close** while the linked nonconformity is open | Close it |
| "Record when it was held and its outcome." | **Held** without **Held On** or **Outcome** | Fill both |
| "Record the workers or representatives who took part." | **Held** without **Workers and Representatives** | Add them |
| "Consultation and participation include non-managerial workers (5.4)." | **Held** without **Non-Managerial Workers Took Part** | Involve them, then tick it |

## 29.17 Internal audits (Chapter 18)

| Message | When it appears | What to do |
|---|---|---|
| "Choose the standards the programme covers." | **Activate** without **Standards** | Choose them |
| "Give the audit a scope and a start date." | **Planned** without **Scope** or the start date | Fill both |
| "The audit team needs a lead auditor." | **Planned** without a lead | Add a team member with the lead role |
| "These team members own an audited process and cannot audit it: *users*." | **Planned** with a team member who owns an audited process | Replace them |
| "No valid auditor qualification for *users* (Competence › Auditor Qualifications)." | **Planned** of a first-party audit with an unqualified auditor | Record a valid auditor qualification, or replace them |
| "Record when the opening meeting took place." | **Start (Opening Meeting Held)** without **Opening Meeting** | Fill it |
| "Load the checklist or add the questions first." | **Start** without checklist lines | **Load Checklist** or add questions |
| "*count* checklist lines are not scored yet." | **Report** with unscored lines | Score them with **Run Audit** |
| "Only the lead auditor *lead* signs the audit report." | **Sign and Close** by someone else | The lead auditor signs |
| "Raise a nonconformity for each nonconformity finding: *findings*." | **Sign and Close** with nonconformity findings without a nonconformity | **Raise Nonconformity** on each finding |
| "Write the audit conclusion." | **Sign and Close** without **Conclusion** | Write it |
| "Record when the closing meeting took place." | **Sign and Close** without **Closing Meeting** | Fill it |
| "Load the checklist before the audit starts." | Loading a checklist into an audit in progress or later | Add questions by hand |
| "The audit team is fixed once the audit has started." | Editing the team after **Start** | Keep the team |
| "Score the checklist while the audit is in progress." | Scoring or editing a question outside In Progress | Score during the audit |
| "The audit is closed: its checklist cannot change." | Editing lines of a closed audit | Reopen the audit |
| "The audit is closed: its findings cannot change." | Editing findings of a closed audit (the nonconformity link stays open) | Reopen the audit |
| "Only nonconformity findings become nonconformities." | **Raise Nonconformity** on an observation or other grade | Change the grade, if it is a nonconformity |

## 29.18 KPIs and dashboard (Chapter 19)

| Message | When it appears | What to do |
|---|---|---|
| "Only ISO managers may define what a KPI measures." | A non-Manager edits a KPI's definition | Ask a Manager |
| "Use Approve to approve a KPI." | The approval was set by import or API | Press **Approve** |
| "*model* is not in the KPI model allowlist (Settings)." | A KPI on a kind of record not in **KPI Models** | An Administrator adds it in Settings |
| "Choose the field to sum or average." | A sum or average KPI without a field | Choose the field |
| "The condition *condition* is not valid: *error*" | The KPI's condition cannot be read | Correct the condition |
| "Only ISO managers approve KPIs." | **Approve** by a non-Manager | A Manager approves |
| "KPI snapshots are taken with Snapshot Now or by the monthly job." | A snapshot created by hand or by import | Use **Take a Snapshot Now** |
| "Only ISO managers take KPI snapshots." | **Take a Snapshot Now** by a non-Manager | A Manager takes it |
| "Only ISO managers set up the management system." | A non-Manager uses the setup checklist of the dashboard | A Manager completes the setup |

## 29.19 Management review (Chapter 20)

| Message | When it appears | What to do |
|---|---|---|
| "The review period ends before it starts." | Review period reversed | Correct the dates |
| "Inputs are prepared before the meeting." | **Prepare Inputs** after the meeting | The inputs are fixed |
| "Set the meeting date and the chair." | **Schedule** without **Meeting** or **Chair** | Fill both |
| "Record the discussion of every input: *inputs*." | **Meeting Held** with mandatory inputs not discussed (or no inputs: "prepare the inputs") | Write the discussion of each listed input |
| "The chair *chair* signs the minutes." | **Sign Minutes** by someone else | The chair signs |
| "Write the conclusion on suitability, adequacy, effectiveness and alignment." | **Sign Minutes** without the conclusion | Write it |
| "Give every decision an owner and a due date." | **Sign Minutes** with incomplete decisions | Fill owner and due date |
| "The minutes are signed: the inputs cannot change." | Editing inputs of a closed review | Reopen the review |
| "The minutes are signed: the decisions cannot change." | Editing decisions of a closed review | Reopen the review |

## 29.20 Evidence, exports and the portal (Chapter 21)

| Message | When it appears | What to do |
|---|---|---|
| "The period ends before it starts." | Evidence Pack: dates reversed | Correct the period |
| "The job has no result yet." | **Download** before the export is done | Wait for the status Done |
| "A share is valid for 1 to 90 days." | **Share** with a validity outside 1–90 days | Choose a validity in that range |
| "*file* is larger than 10 MB." | Portal upload over 10 MB | Upload a smaller file |
| "*file*: this type of file is not accepted." | Portal upload of another type than PDF, image, text or Office file | Convert the file |

## 29.21 Community connections (Chapter 23)

| Message | When it appears | What to do |
|---|---|---|
| "Choose the job positions of *role* first." | **Add Their Employees** on a role without job positions (Employees and Skills) | Set the job positions |
| "Link *equipment* to its maintenance equipment first." | **Request Calibration** on unlinked equipment (Maintenance) | Link the maintenance equipment |
| "This request is not for a measuring instrument." | **Record Calibration** on another maintenance request | Use it on calibration requests only |
| "The on-time delivery rate comes with Inventory: install it to use it here." | **Use the On-Time Rate** without Inventory (Sales and Purchase) | Install Inventory |
| "No receipts of *supplier* yet to measure on-time delivery." | **Use the On-Time Rate** with no receipts | Enter the score by hand |
| "*order* cannot be confirmed: *issue*" | Confirming a purchase order for a disqualified supplier or one overdue for re-evaluation, with **Unapproved Suppliers on Purchase Orders** set to block. *issue* is "*supplier* is disqualified on the approved supplier list." or "*supplier* was due for re-evaluation on *date*." | Choose another supplier, or re-evaluate the supplier (Chapter 14) |
| "*company* has no warehouse." | **Quarantine** or an inventory action in a company without a warehouse (Inventory) | Create a warehouse |
| "Set the product and the quantity affected first." | **Quarantine** without product or quantity | Fill both on the nonconformity |
| "Set the lot first." | **Traceability** without a lot | Set the lot |
| "Only an approved disposition is carried out." | **Carry Out in Inventory** on a disposition not approved | Approve it first |
| "Set the product of the disposition first." | **Carry Out in Inventory** without product | Set it |
| "Set the supplier on the nonconformity first." | **Carry Out in Inventory** of a return without supplier | Set the supplier |

## 29.22 Enterprise connections (Chapter 24)

| Message | When it appears | What to do |
|---|---|---|
| "This ticket is already a complaint." | **Escalate to Complaint** a second time (Helpdesk) | Open the linked complaint |
| "Set the customer on the ticket first." | **Escalate to Complaint** without customer | Set the customer |
| "Set the audit's dates first." | **Plan in Planning** without dates (Planning) | Set the dates |
| "Only an audit that has not started is planned." | **Plan in Planning** on an audit in progress or later | Plan it in Planning by hand |
| "*equipment* has no calibration due date." | **Plan Calibration** without due date | Record a calibration or set the interval |
| "*user*, responsible for *equipment*, is not an employee of *company*." | **Plan Calibration** when the responsible user has no employee | Create the employee |
| "Only a failed check is raised as a nonconformity." | **Raise NCR** on a check that did not fail (Quality) | Only failed checks |
| "*check* needs calibrated equipment: *equipment* is not fit for use." | Passing or failing a quality check with equipment out of service, overdue or never calibrated | Calibrate the equipment or use other equipment |
| "No quality checks on receipts of *supplier* in the last 12 months." | **Use the Quality Rate** with no checks | Enter the score by hand |
| "*version* could not be printed as a PDF to sign." | **Send to Odoo Sign** when the PDF fails (Sign) | Check the content and the report setup |
| "Name an approver on every step to use Odoo Sign: *steps*." | A route step with a group | Use named approvers |
| "Odoo Sign takes up to *count* approvers per version." | More than five approvers | Shorten the route |
| "This company requires an authenticator code for signatures: Odoo Sign is accepted only with a qualified signature on the ISO Approver roles." | Authenticator codes are required and the ISO Approver roles in Sign are not qualified | Set qualified identity checks on the roles, or approve in ISO Compliance |
| "Only a version in approval, of a type approved with Odoo Sign, goes to Odoo Sign." | **Send to Odoo Sign** in another status or type | Check the status and the type |
| "*version* is already in Odoo Sign." | A second **Send to Odoo Sign** | Follow the open request in Sign |
| "*partner* has no user to approve with." | A Sign signer without an Odoo user | Sign with a user account |

## 29.23 Common situations

| Situation | Cause | What to do |
|---|---|---|
| The **ISO Compliance** app is missing | The user has no ISO role | Give the user at least **Reader** (Chapter 2) |
| A menu is missing | The role is too low (Chapter 26), or the user may not read those records | Compare the user's roles with Chapter 26 |
| The **Safety and Environment** menu, **Environmental Aspects** or **Hazards** is missing | The switch is off | `Settings ▸ ISO Compliance ▸ Management Systems`: switch on **Environmental Management (ISO 14001)** or **Occupational Health and Safety (ISO 45001)** |
| **Configuration** is missing | Needs **Manager** | Give the Manager role |
| **Settings** or **Integrity** is missing | Needs **Administrator** | Give the Administrator role |
| A form is grey and cannot be edited | The record is locked (closed, effective, signed) | See Chapter 27; **Reopen** with signature, or start a new revision |
| A button is missing | The record is in another status, or the role is too low | Chapter 27 lists the buttons per status |
| The **No Costs to Record** box is not visible | Only Managers and Top Management see the cost fields | Ask a Manager to tick it or to record the cost |
| A connection is missing in Settings, or **Not on the Server** lists it | The connection module is not in the server's addons path | Copy the module to the addons path, update the apps list, then tick the connection |
| A connection did not install | It installs only with its Odoo app | Install the Odoo app, or tick the connection in Settings |
| Reminders and approvals on a date never happen | The scheduled actions do not run | Chapter 28 |
| The Sign dialog keeps refusing the password | Wrong login, or an authenticator code is needed | Section 29.2 |
| A document is approved but not effective | **Effective From** is in the future | It becomes effective on that date (hourly) |
| A reader does not see a document | Only effective versions are shown to Readers | Check the version is effective |
| An email was not sent | The customer or supplier has no email, or the outgoing mail server is not set | Check the contact and `Settings ▸ Technical ▸ Emails` |

# 30 Glossary

ISO terms and the app's own words, as they are used in ISO Compliance. Bold words in an explanation have their own
entry.

| Term | Meaning |
|---|---|
| **8D** | A root cause method in eight disciplines (team, problem, containment, root cause, permanent actions D5, implementation, prevention of recurrence D7, closure). One of the four methods of a **root cause analysis** |
| **Acknowledge (complaint)** | Confirm to the customer that the complaint was received. Must happen within **Acknowledge Complaints Within (Hours)** |
| **Acknowledge (document)** | See **read confirmation** |
| **Anchor** | A copy of the day's last **seal** hash, sent by email outside the database. If the trail were rewritten later, the anchor would no longer match |
| **Applicability** | Whether a clause of a standard applies to the company. A clause that does not apply needs a **Justification** (ISO 9001 clause 4.3) |
| **Approval route** | The steps a document version passes through to be approved, set per document type: a named approver or a group per step, in order or all at once |
| **Approved supplier list** | The suppliers with the status Approved, Approved with Conditions or On Probation (ISO 9001 clause 8.4) |
| **Archive** | Hide a record without deleting it. Records past their first status are archived, not deleted |
| **Aspect (environmental)** | An element of the company's activities, products or services that interacts with the environment, such as VOC emissions from painting (ISO 14001 clause 6.1.2) |
| **Audit finding** | A result of an audit, graded major or minor nonconformity, observation, opportunity for improvement or positive finding |
| **Audit programme** | The plan of audits for a year, by process, at a frequency based on risk or set by hand (ISO 9001 clause 9.2.2) |
| **Audit runner** | The checklist of an audit as question cards grouped by clause, scored with one tap (**Run Audit**); its lines can also be scored offline from their form |
| **Audit trail** | The append-only log of every status change, signature, settings change and tracked field change, protected by **seals** and **anchors** |
| **CAPA** | Corrective and preventive action. In the app: a **corrective action** record, of the type correction, corrective action, improvement or risk action |
| **Concession** | Permission from the customer or an authority to use or release nonconforming output; recorded with its reference on a **disposition** |
| **Concern** | A report of a problem by an employee or anonymously (speak-up), handled confidentially |
| **Containment** | What is done at once to stop the effect of a nonconformity (for example hold tags), before the cause is known |
| **Context issue** | An internal or external factor that affects the management system's results, such as energy prices or climate change (ISO 9001 clause 4.1) |
| **Controlled copy** | A numbered printed copy of a document held at a place; retrieved when a newer revision becomes effective |
| **Controlled document** | A document whose versions are reviewed, approved, made effective and replaced under control (ISO 9001 clause 7.5) |
| **Correction** | Action to remove a detected nonconformity (rework, scrap), as opposed to a **corrective action** |
| **Corrective action** | Action to remove the cause of a nonconformity so that it does not happen again (ISO 9001 clause 10.2) |
| **Cost of quality** | Costs of prevention, appraisal, internal failure and external failure, recorded as cost entries on nonconformities, actions, complaints and SCARs |
| **Crosswalk** | The table that maps the clauses of one edition of a standard to the next: unchanged, changed, new or removed |
| **Delegation** | Approval rights handed to another user for a date range, for example during a holiday |
| **Disposal request** | A request to archive or delete records past their retention period; needs two Administrators' signatures |
| **Disposition** | The decision on what to do with nonconforming items: use as is, rework, repair, regrade, scrap, return to supplier or accept under **concession** (ISO 9001 clause 8.7) |
| **Edition** | A version of a standard, such as ISO 9001:2015 or ISO 9001:2026 |
| **Effective** | In force. An effective document version is the one people work to |
| **Effectiveness check** | The check, on a set date, that an action or a training achieved what it was meant to |
| **Emergency plan** | The prepared response to a potential emergency, tested by **drills** (ISO 14001 and ISO 45001 clause 8.2) |
| **Drill** | A test of an **emergency plan**, or a real event recorded the same way |
| **Evidence pack** | A zip of the records and reports that support the clauses of a standard over a period, for an auditor |
| **Evidence share** | A link that lets an external auditor read the evidence of a standard for 1 to 90 days, without an Odoo account; every view is logged |
| **Hierarchy of controls** | The order of OH&S controls, most effective first: elimination, substitution, engineering control, administrative control, personal protective equipment (ISO 45001 clause 8.1.2) |
| **Interested party** | A person or organisation that can affect or is affected by the company, with its needs and expectations (ISO 9001 clause 4.2) |
| **Is / Is not** | A root cause method that compares where the problem occurs with where it could occur but does not |
| **Iteration** | One round of plan, implement and check of a corrective action. A not effective action is planned again as the next iteration |
| **KPI** | Key performance indicator: a count, sum, average or ratio over ISO records per period, approved by a Manager before it is measured |
| **KPI snapshot** | The KPI values of a month frozen with a hash; never changed afterwards |
| **Lead auditor** | The auditor who leads the audit team and signs the audit report |
| **Legal hold** | A block on a retention rule: nothing under it may be disposed of |
| **Lock** | A record in a final status (closed, effective, signed) cannot be edited or deleted; only a signed **reopen** lifts it |
| **Management review** | Top management's periodic review of the management system, with fixed inputs and decisions (ISO 9001 clause 9.3) |
| **NCR** | Nonconformity report: the record of a **nonconformity** |
| **Nonconformity** | Non-fulfilment of a requirement, in a product or service, a process or the management system (ISO 9001 clauses 8.7 and 10.2) |
| **Obligation (compliance obligation)** | A legal or other requirement the company must or chooses to comply with, such as a permit (ISO 14001 and ISO 45001 clause 6.1.3) |
| **Observation** | An audit finding that is not a nonconformity but deserves attention |
| **OH&S** | Occupational health and safety (ISO 45001) |
| **Opportunity** | A possible improvement or advantage to pursue (ISO 9001 clause 6.1) |
| **Out of tolerance (OOT)** | A calibration found the instrument outside its tolerance; an **out-of-tolerance assessment** decides what this means for past measurements (ISO 9001 clause 7.1.5.2) |
| **Portal** | Odoo's customer and supplier area (`/my`), where complaints, SCARs, certificates and evaluations are shown to the outside party |
| **Process owner** | The person responsible for a process, its objectives and its risks; also an ISO role |
| **Read confirmation** | A reader's confirmation (**I Have Read It**) that they read an effective version |
| **Readiness** | How far each clause of a standard is met: Ready (evidence linked and self-assessed as met), Partial, Gap or Not applicable |
| **Reopen** | Lift the lock of a record with a signature with the meaning Reopened, by a member of **Who May Reopen** |
| **Repeat (recurrence)** | A nonconformity with the same item, process, partner or cause as an earlier one within the **Repeat Window (Days)**; its severity is raised one level |
| **Residual risk** | The risk score after treatment |
| **Retention rule** | How many years records of a kind are kept before they may be disposed of |
| **Risk** | The effect of uncertainty, scored by likelihood and impact on the company's **risk matrix** (ISO 9001 clause 6.1) |
| **Risk matrix** | The scale (3 to 5) and score bands (low to critical) used to score risks and hazards |
| **RCA** | Root cause analysis: finding the cause of a problem with 5 Whys, Fishbone (6M), 8D or Is / Is not |
| **SCAR** | Supplier corrective action request: a request to a supplier to find and remove the cause of a problem they caused |
| **Seal** | A hash over a batch of audit trail entries, chained to the previous seal, so that a change to any entry is detected |
| **Signature** | An electronic signature with a meaning (approved, reviewed, verified, closed, accepted risk, reopened), confirmed by login and password, with a hash of the signed values |
| **Significance** | Whether an environmental aspect is significant: severity × frequency reaches the threshold, an obligation applies, or interested parties are concerned |
| **Snapshot** | See **KPI snapshot** |
| **Speak-up** | The anonymous reporting page `/iso/speak-up`; the reporter follows up with a code |
| **Standard we run** | A standard the company runs, with its edition, certificate and clause lines |
| **Supersede** | Replace by a newer revision. A superseded version is kept as history |
| **Transition** | Moving the company from one edition of a standard to the next, by working through the changed clauses of the **crosswalk** |
| **Treatment (risk)** | How a risk is handled: **Avoid**, **Reduce**, **Transfer or share** or **Accept**. Moving an accepted risk to monitoring is signed with the meaning Accepted risk |
| **Two-factor authentication (TOTP)** | An authenticator app code asked in addition to the password when signing, when Settings requires it |
| **Who May Reopen** | The group whose members may reopen locked records (Settings) |

# 31 Appendices

## 31.1 Appendix A: Demo data

Installed with demo data, ISO Compliance builds a small metal fabrication company that makes steel frames, runs
ISO 9001:2015 (certified, moving to ISO 9001:2026), and has ISO 14001 and ISO 45001 switched on. Every demo
record reached its status through the same buttons and checks a user would use; demo signatures are real signature
records with the method "Demo data (no identity check)". All records belong to the main company.

### Logins

| Login | Password | User | ISO role | Use it for |
|---|---|---|---|---|
| `admin` | `admin` | Mitchell Admin | **Administrator** | Everything, signing, settings |
| `demo` | `demo` | Marc Demo | **Process Owner** (and so **User**, **Reader**) | Work as a process owner; check what a non-manager sees and may do |

Both are Odoo's standard demo users; ISO Compliance creates no other users. Dates are relative to the day the
database was created ("21 days ago", "in 20 days").

### Plan (Chapters 6 and 7)

| Record | Demo content |
|---|---|
| Processes | **MGT** Management and planning, **SAL** Sales and order handling, **PRD** Fabrication and welding, **PUR** Purchasing |
| Context issues | "Energy prices stay high" (review due in 5 days), "More extreme heat days in summer" (climate relevant), "Experienced welders retire within three years" |
| Interested parties | "Machine builders (key customers)" (two needs adopted), "Labour inspectorate" (legal need), "Employees" (climate-related expectation) |
| Policy | "Quality Policy", **Draft** |
| Risks | "Single supplier of castings fails to deliver" (**Treating**), "Weld defects reach customers" (**Assessed**), "Paint cures out of specification on heat days" (**Monitoring**), "Loss of welding know-how" (**Identified**, not scored) |
| Opportunities | "Offer frame repair services to existing customers" (**Evaluated**), "Solar panels on the workshop roof" (**Identified**) |
| Objectives | "On-time delivery at 95 %" (**In Progress**, two measurements), "No more than 5 customer complaints per quarter" (**Draft**, measured by the KPI Customer complaints) |
| Change request | "Move final inspection to the new assembly line" (**Assessing Impact**, only the documents area assessed) |
| Concerns | A named safety concern about fume extraction in welding cell 3 (reported by Marc Demo), and an anonymous speak-up report about inspection stamps |

### Support (Chapters 8, 9 and 10)

| Record | Demo content |
|---|---|
| Document types | Manual (QM), Procedure (QP), Work Instruction (WI), Form (F), Policy (POL), External Document (EXT); approval route "Standard approval" (one step, group ISO Manager) |
| Documents | "Quality Manual" (revision 2 effective, read by the administrator); "Purchasing and supplier approval" (revision 1 effective, revision 2 **In Approval**, effective in 7 days); "Welding of frames" (revision 2 effective, controlled copies in hall A, copy 2 of revision 1 not yet retrieved); "Final inspection" (revision 1 effective, revision 2 **Draft** linked to the change request); "Inspection and calibration record"; external "ISO 9001:2015 Quality management systems: Requirements" and "Customer welding specification KS-114" |
| Delegation | Mitchell Admin to Marc Demo, from 20 to 34 days ahead ("Summer holiday") |
| Retention rules | "Document versions" and "Calibration records", 10 years each |
| Competences | MAG welding (ISO 9606-1), Forklift licence, Visual weld inspection (ISO 17637), Dye penetrant testing level 2 (ISO 9712), Internal auditor ISO 9001 |
| Roles and people | Welder (Marta Kowalski, Jon Berg, Ali Hassan), Final inspector (Sofia Lind, Marc Demo). The matrix shows every status: Jon Berg's MAG qualification expires in 30 days, Sofia Lind's penetrant certificate expired, Ali Hassan is below the level needed |
| Training sessions | "Forklift safety" (**Evaluated**), "Visual weld inspection refresher" (**Held**, check due), "MAG welding, level 2 course" (**Planned**) |
| Auditor qualifications | Mitchell Admin (lead auditor), Marc Demo (internal auditor), both for ISO 9001 |
| Communication plan | Four lines (quality KPIs, management review results, open complaints to key customers, legal changes) |
| Measuring equipment | CAL-001 Digital caliper, MIC-001 Outside micrometer, TH-001 Paint booth thermometer (external laboratory "Nordic Metrology Lab"), PG-001 Pressure gauge (**Out of Tolerance**, open assessment raised as a nonconformity), WG-001 Weld gauge set (back **In Service** after a decided assessment) |

### Operation (Chapters 11 to 14)

| Record | Demo content |
|---|---|
| Suppliers | Nordic Castings AB (**Approved**, critical, ISO 9001 certificate expiring in 25 days), BlueCoat Finishing (**Approved with Conditions**), Baltic Steel Trading (**On Probation** after a low score), Fasteners Direct GmbH (**Being Evaluated**) |
| Nonconformities | "Cracked fillet welds on frame type B" (major, **Verifying**: dispositions done, analysis concluded, correction effective, corrective action implemented, costs recorded); "Cracked weld on frame FR-B12, lot 2618" (**Raised**, detected as a repeat, severity raised to major); "Porous castings at machining" (supplier, **Contained**); "Frames scratched in transport: no corner protection" (from the paint complaint); a nonconformity from the pressure gauge's out-of-tolerance assessment; one from the waste compliance evaluation |
| Root cause analysis | Fishbone analysis of the cracked welds, **Concluded**: no preheat step for plates over 25 mm |
| Corrective actions | "Rework and scrap the 12 frames" (**Effective**), "Preheat plates over 25 mm before welding" (**Implemented**, check in 20 days), "Qualify a second casting supplier" (risk action, **Planned**), an improvement from the management review |
| SCAR | Request to Nordic Castings AB about the porous castings, **Sent**, answer overdue |
| Complaints | From Nordwerk Maschinenbau GmbH: "Paint damage on 6 frames" (**Closed**, cost recorded), "Missing material certificates" (**New**, acknowledgement deadline missed) |
| Cost of quality | Rework, scrap, induction heaters, test kits, welder training, replacement frames |

### EHS (Chapters 15, 16 and 17)

| Record | Demo content |
|---|---|
| Compliance obligations | "Air emission permit, paint line" (expires in 45 days), "Hazardous waste: storage, labelling and transport", "Machinery: guards and interlocks on the press brakes", "Customer: conflict-minerals declaration"; all **In Force**. Evaluations: permit and guards compliant, waste partly compliant with a nonconformity |
| Emergency plans | "Fire in the paint store" and "Hydraulic oil spill at the press brakes" (**Approved**), "Gas leak at the welding station" (**Draft**, no response yet) |
| Drills | Fire drill 3 months ago (worked), spill drill 10 days ago (partly worked, with an action) |
| Environmental aspects | VOC emissions, hazardous waste, electricity, press brake noise, hydraulic oil spill (all **Evaluated**); "Diesel exhaust from deliveries" (**Identified**, interested parties concerned) |
| Hazards | Crushing of hands at the press brake, manual handling of frames, welding fumes, work pressure in the order peak (all **Assessed**) |
| Incidents | Forklift near miss at the hall B gate (**Investigating**), cut on a sharp frame edge (**Closed**), back strain lifting a frame (lost time, **Investigating**, root cause analysis started) |
| Worker consultation | Safety committee on light curtains and the vacuum lifter (**Held**) |

### Check (Chapters 5, 18 to 21)

| Record | Demo content |
|---|---|
| Standard we run | ISO 9001:2015, **Transitioning** to ISO 9001:2026 (certificate DEMO-9001-0042 from "Example Certification Body"); clause 8.3.1 not applicable; a transition assessment in **Draft** |
| KPIs | The eight starting KPIs, approved; last month frozen in a snapshot |
| Audit programme | "Internal audit programme *year*", risk-based, **Active**, with proposed audits |
| Audits | "Process audit: fabrication and welding" (**Closed**: one nonconformity, one observation), "Process audit: sales and order handling" (**Planned**, in 20 days) |
| Management reviews | "Management review, first half-year" (**Closed**, three decisions followed up), "Management review, second half-year" (**Scheduled**) |
| Evidence share | "Example Certification Body: surveillance audit", valid 14 days |

## 31.2 Appendix B: Limitations

| Limitation | Detail | What to do instead |
|---|---|---|
| Fresh installation only | No migration scripts exist yet between versions of the app | Install on a new database; ask the supplier before upgrading |
| Photos and files offline | The line forms of the audit runner score lines and take notes offline, but Odoo needs the server to store a file | Add photos and files once back online |
| Enterprise connections | Quality, Helpdesk, Documents, Knowledge, Sign, ESG, Planning and Gantt work only on Odoo Enterprise; ESG only with Accounting | Use the core features |
| Odoo Sign | Up to five named approvers per version; group steps are not possible | Use the ISO signature dialog for group steps |
| Documents connection | The files in Documents are read-only copies, but Odoo lets document managers edit files there | Treat ISO Compliance as the controlled copy |
| Audit trail anchors | Sent by email only, to one address | Keep the anchor mailbox outside the company's control |
| Root cause analysis | Causes are one level deep (no sub-causes) | Write sub-causes in the cause text |
| Portal uploads | 10 MB per file; PDF, images, text and Office files only | Send larger files another way |
| Public pages | At most 30 speak-up reports, and 30 website complaints, per hour | Wait and try again |
| Document import | At most 500 documents per zip | Split the zip |
| Evidence shares | Valid 1 to 90 days | Issue a new share |
| Scheduled work | Reminders, effective dates and sealing need the cron workers | Chapter 28 |
| Uninstalling | Odoo logs failed deletes while evidence still references standards and signatures; they disappear at the end | Expected; not an error |
| Disposal requests | The form has no button to send a submitted request back to draft | Cancel it and create a new one |
| Arabic reports | The PDF reports print in Arabic, but they are not fully laid out for reading right to left: some text stays aligned to the left | None at present; the screens are right to left |

## 31.3 Appendix C: Manual test plan

Run the tests in this order on a fresh demo database (`claude_iso20_manual`, Odoo Enterprise with every connection). Log in as
`admin` unless the test says `demo`. Sign with login `admin`, password `admin` and any reason. A test marked
"refused" expects the message shown in Chapter 29 and no change to the record.

| # | Ch. | Goal | Steps | Expected result |
|---|---|---|---|---|
| 1 | 2 | Roles show the right menus | Log in as `demo`; open ISO Compliance | No **Configuration**; Quality shows Corrective Actions and Concerns; Reporting has no Cost of Quality |
| 2 | 2 | Roles on the user form | As `admin`: `Settings ▸ Users & Companies ▸ Users ▸ Marc Demo` | ISO Compliance shows **User** and **Process Owner** |
| 3 | 3 | Quick start path works | Follow Chapter 3 with the demo data | Each step gives the result described |
| 4 | 4 | Settings open | `Configuration ▸ Settings` | The ISO Compliance block with Management Systems, Electronic Signatures, Audit Trail, Nonconformities and Complaints, Suppliers, connections |
| 5 | 4 | A switch hides its menus | Untick **Occupational Health and Safety (ISO 45001)**, **Save**; reload; then tick it again and save | EHS loses Hazards, Incidents and Worker Consultation, then shows them again |
| 6 | 4, 22 | Weakening a control needs a signature | Untick one meaning in **Signature Required For**, **Save** | The Sign dialog opens; after signing the change applies and is listed in `Configuration ▸ Signed Settings Changes`. Tick the meaning again: applied at once, no signature |
| 7 | 5 | Standard and readiness | `Configuration ▸ Standards We Run ▸ ISO 9001`; **Print ▸ Certification Readiness**; `Audits and Reviews ▸ Readiness` | Status Transitioning; the readiness report; clause 8.3.1 not applicable with its justification |
| 8 | 5 | Transition work | `Audits and Reviews ▸ Transitions`, open the draft; **Start**; **Ready** | In Progress; Ready is refused: "*count* changed clauses are still open." **Gap Report** prints |
| 9 | 6 | Context and parties | Open "More extreme heat days in summer" and "Machine builders (key customers)" | Climate relevant; two needs adopted |
| 10 | 6 | Legal need rule | On "Labour inspectorate", untick **We Adopt It** on its legal need, save | Refused: "A legal requirement is always an obligation…" |
| 11 | 6 | Approve the policy | `Planning ▸ Policies ▸ Quality Policy` ▸ **Approve**, sign | Approved; a signature in `Reporting ▸ Signatures`; the form is read-only |
| 12 | 6 | Communicate needs its fields | **Communicated** on the approved policy | Refused: "Record when and to whom the policy was communicated." |
| 13 | 7 | Risk needs scores | "Loss of welding know-how" ▸ **Assessed** | Refused; score Likelihood 3, Impact 4, **Assessed** again: Assessed |
| 14 | 7 | Accepting a risk is signed | Same risk: **Treatment** Accept, save, **Monitor** | Sign dialog with meaning Accepted risk; Monitoring |
| 15 | 7 | Objective needs a plan | "No more than 5 customer complaints per quarter" ▸ **Start** | Refused: plan needed; add a plan line, **Start**: In Progress |
| 16 | 7 | Change impact | "Move final inspection to the new assembly line" ▸ **Submit for Approval** | Refused, listing the unassessed areas; assess them, submit, **Approve** with signature: Implementing |
| 17 | 8 | Approval and effective date | `Resources ▸ Versions in Progress`, "Purchasing and supplier approval" revision 2 ▸ **Approve**, sign | Approved, not yet effective; **Make Effective** refused: "… becomes effective on *date*." |
| 18 | 8 | Reviewer rule | Log in as `demo`; open "Final inspection" revision 2; **Send for Review** | In Review (reviewer Mitchell Admin); **Review OK** as `demo` is refused, as `admin` it opens the Sign dialog |
| 19 | 8 | Reading and copies | As `demo`: `Resources ▸ My Reading`; open the "Welding of frames" document | Read confirmations to do; copy 2 still out; owner has the "Retrieve controlled copies" activity |
| 20 | 8 | New version and compare | "Quality Manual" ▸ **New Version**; then on revision 2 **Compare** | A draft revision 3; the comparison with revision 1 |
| 21 | 8 | Retention | `Configuration ▸ Retention Rules ▸ Document versions` | **Request Disposal** hidden or refused: nothing past 10 years |
| 22 | 9 | Competence matrix | `Resources ▸ Competence Matrix` | Jon Berg Expiring, Sofia Lind Expired, Ali Hassan Below level, Marta Kowalski Met |
| 23 | 9 | Training effectiveness | "Visual weld inspection refresher" ▸ **Effectiveness Checked** | Refused; set **Verdict** and result: Evaluated, locked |
| 24 | 10 | Out of tolerance blocks use | PG-001 ▸ **Return to Service** | Refused: "Decide the out-of-tolerance assessment … first." |
| 25 | 10 | Calibration | CAL-001 ▸ **Record Calibration**, enter errors within tolerance, **Confirm**; **Calibration Log** | Done; next due date moves; the log prints |
| 26 | 11 | Repeat detection | Open "Cracked weld on frame FR-B12, lot 2618" | Severity Major, linked as a repeat; note "Repeat of …" in the chatter |
| 27 | 11 | Closing checks | "Cracked fillet welds on frame type B" ▸ **Close** | Refused: the preheat action is not verified effective |
| 28 | 11 | Containment flow | Repeat NC: **Contained** (write containment), **Containment Verified**, **Investigate** | Investigating; **Actions Planned** refused until an analysis is concluded |
| 29 | 11 | Disposition | On the repeat NC add a disposition Rework, **Approve** (sign), fill **Carried Out On** and **How It Was Carried Out**, leave **Conformity Verified Again** unticked, **Carried Out** | Refused: reworked items must be verified again |
| 30 | 12 | Analysis rules | **Root Cause Analysis** on the repeat NC; **Concluded** with nothing filled | Refused: "State the root cause." |
| 31 | 12 | Effectiveness date | "Preheat plates over 25 mm before welding" ▸ **Check Effectiveness** | Refused: "The effectiveness check is planned for *date*." |
| 32 | 12 | CAPA ageing | `Reporting ▸ CAPA Ageing` | Open actions by stage |
| 33 | 13 | Complaint flow | "Missing material certificates" ▸ **Acknowledge**; **Send Answer** | Acknowledged, email in the chatter; Send Answer refused until the answer is written |
| 34 | 13 | Raise a concern | `Quality ▸ Raise a Concern`, write a description, **Send** | A follow-up code; the concern appears in `Quality ▸ Concerns` (Received) |
| 35 | 13 | Speak up anonymously | Log out; open `/iso/speak-up`, send a report; follow up with the code | Code shown once; the follow-up page shows the report's status |
| 36 | 13 | Concern triage | Fume extraction concern ▸ **Start Triage**, **Investigate** | Refused until Severity and Investigator are set |
| 37 | 14 | Supplier approval | Fasteners Direct GmbH ▸ **Approve** | Refused: re-evaluation date needed; set it, approve with signature |
| 38 | 14 | Evaluation and scorecard | Nordic Castings AB ▸ **Evaluate**, scores of 40, **Done**; **Scorecard** | Done; the owner gets an activity to consider probation (below 60); the scorecard prints |
| 39 | 14 | SCAR answer | Porous castings SCAR ▸ **Answer Received** | Refused until the supplier root cause and actions are recorded |
| 40 | 14 | Certificate expiry | Nordic Castings AB ▸ certificates | ISO 9001 certificate Expiring |
| 41 | 15 | Obligation evaluation | "Machinery: guards …" ▸ **Evaluate Compliance**, fill result Compliant and evidence, **Sign and Close** | Evaluation Done, signed |
| 42 | 15 | Emergency plan checks | "Gas leak at the welding station" ▸ **Approve** | Refused: "Describe the response before the plan is approved." |
| 43 | 15 | Drill | "Fire in the paint store" ▸ **Plan a Drill**; record result, **Done** | Drill Done |
| 44 | 16 | Aspect evaluation | "Diesel exhaust from deliveries" ▸ **Evaluated** | Refused: rate severity and frequency; then Significant (interested parties concerned) needs controls |
| 45 | 16 | Register | `Safety and Environment ▸ Environmental Aspects`, select all, **Print ▸ Environmental Aspects Register** | Register PDF |
| 46 | 17 | Hierarchy of controls | New hazard, likelihood and severity high, only a PPE control, **Assessed** | Refused: say why nothing higher works |
| 47 | 17 | Incident closing | Forklift near miss ▸ **Actions Decided**, **Sign and Close** | Closed after signature |
| 48 | 17 | Serious incident | Back strain ▸ **Actions Decided**, **Sign and Close** | Refused: concluded root cause analysis needed |
| 49 | 18 | Audit run | "Process audit: sales and order handling": choose a checklist, **Load Checklist**, set **Opening Meeting**, **Start (Opening Meeting Held)**, **Run Audit**, score every line, **Report**, write **Conclusion** and **Closing Meeting**, **Sign and Close** | Closed; findings for Nonconformity lines need **Raise Nonconformity** before closing |
| 50 | 18 | Independence | New audit of Fabrication and welding with a scope, a start date, Mitchell Admin as lead and Marc Demo (its process owner) as auditor, **Planned** | Refused: team member owns an audited process |
| 51 | 18 | Programme | Audit programme ▸ **Propose Audits** | Draft audits for processes due |
| 52 | 19 | Dashboard and KPIs | `Dashboard`; `Audits and Reviews ▸ Take a Snapshot Now` | The Overview (headline strip, Standards, Needs attention) and the six other sections; a new on-demand snapshot in KPI Snapshots |
| 53 | 19 | KPI rights | As `demo`, edit a KPI's definition | Refused or read-only: only managers define KPIs |
| 54 | 20 | Management review | "Management review, second half-year" ▸ **Meeting Held** | Refused: record the discussion of every input |
| 55 | 20 | Minutes | First half-year review ▸ **Minutes** | Signed minutes PDF |
| 56 | 21 | Evidence pack | `Reporting ▸ Evidence Pack`, standard ISO 9001, period this year, **Generate**; `Reporting ▸ Exports` | Job Done (after the background job); **Download** gives a zip |
| 57 | 21 | Evidence share | Standard ▸ **Share with Auditor**, **Share**; open the link in a private window | Evidence page; the share's view count rises |
| 58 | 21 | Portal | Give Nordwerk Maschinenbau GmbH portal access; log in as that portal user; **My Complaints** | The two complaints and their answers |
| 59 | 22 | Locks | Try to delete the closed audit, then edit its scope | Delete refused (past its first status, locked); the form is read-only |
| 60 | 22 | Reopen rights | As `demo`, open the closed complaint "Paint damage on 6 frames", **Reopen**, fill the dialog, **Sign** | Refused: "You are not allowed to reopen records." |
| 61 | 22 | Lockout | Sign anything with a wrong password three times | Each try shows "Wrong login, password or code. Nothing was signed."; after the third, Administrators get a To-Do and the next try is refused: "Signing is blocked …"; `Configuration ▸ Signature Attempts` lists the attempts. Wait 15 minutes before going on |
| 62 | 22 | Trail integrity | `Settings ▸ ISO Compliance ▸ Integrity Check` ▸ **Seal Now**, **Verify Now**; `Reporting ▸ Audit Trail` | "Audit trail verified …"; trail entries of tests 1–61 |
| 63 | 23 | Purchase check | Disqualify Fasteners Direct GmbH (Reason), create and confirm a purchase order for it | Confirmed with a warning in the chatter (default "Record a warning on the order") |
| 64 | 23 | Inventory and other Community connections | Run the procedures of Chapter 23 on the demo NCs | As described there |
| 65 | 24 | Enterprise connections | Run Chapter 24 (for example **Escalate to Complaint** on a helpdesk ticket; `Audits and Reviews ▸ Audit Schedule`) | As described there |
| 67 | 26 | Menu map | Compare the menus as `admin` and `demo` with Chapter 26 | Matches the tree |
| 68 | 27 | Status reference | Spot-check three tables of Chapter 27 against records moved above | Statuses and buttons match |
| 69 | 28 | Scheduled actions | Developer mode; `Settings ▸ Technical ▸ Scheduled Actions` ▸ "ISO: Complaint Deadlines" ▸ **Run Manually** | No error; late complaints get the activity once only |
| 70 | 29 | Messages | Review the refused actions of this plan against Chapter 29 | Each message is listed with its cause |

## 31.4 Appendix D: Checks on your own installation

After installing ISO Compliance on your own database, check these points before people start working.

| # | Check | Where | Expected |
|---|---|---|---|
| 1 | Every ISO user has a role; at least one Administrator besides the system administrator | User forms (Chapter 2) | Roles set; nobody has more rights than needed |
| 2 | The company time zone is right | `Settings ▸ Companies` | Effective dates and deadlines follow this day |
| 3 | The management systems you run are switched on | `Settings ▸ ISO Compliance ▸ Management Systems` | EHS menus appear only when needed |
| 4 | Signature settings | **Signature Required For**, **Authenticator Code for Signers**, **Lockout**, **Who May Reopen** | As your procedures require; all meanings ticked by default; reopen by Administrators |
| 5 | Audit trail | **Field History**, **Anchor Email**, **Integrity Check** ▸ **Verify Now** | An anchor address outside the company's control; check OK |
| 6 | Cron workers run | `Settings ▸ Technical ▸ Scheduled Actions` | "ISO: Seal Audit Trail" ran within the last minutes |
| 7 | Outgoing email works | `Settings ▸ Technical ▸ Outgoing Mail Servers` | Test email arrives (needed for complaints, SCARs, anchors, alerts) |
| 8 | Deadlines | **Repeat Window**, **Complaint Deadlines**, supplier weights and **Minimum Supplier Score** | Your values |
| 9 | Standards we run | `Configuration ▸ Standards We Run`: edition, **Load Clauses**, certificate data | Clause lines loaded; exclusions justified |
| 10 | Risk matrix | `Configuration ▸ Risk Matrix` | The scale and bands of your risk procedure |
| 11 | Document types and approval route | `Configuration ▸ Documents` | Six types and "Standard approval" (group ISO Manager) adapted to your approvers |
| 12 | Starting KPIs | `Audits and Reviews ▸ KPIs` | Reviewed and approved by a Manager (they are not measured before) |
| 13 | ISO project | `Project ▸ ISO Management System` | Exists; ISO users can create tasks |
| 14 | Connections | `Settings ▸ ISO Compliance ▸ Connections with Odoo Apps` | The connections of your installed apps are ticked; **Not on the Server** empty or understood |
| 15 | Portal | Portal user of a customer and a supplier | **My Complaints**, **Corrective Action Requests**, **My Certificates**, **My Evaluations** shown when they have records |
| 16 | Public pages | `/iso/speak-up` while logged out | The page opens; a test report creates a concern (delete or close it afterwards) |
| 17 | Translations | User language | Labels in the user's language (Arabic, French, German, Spanish) |
