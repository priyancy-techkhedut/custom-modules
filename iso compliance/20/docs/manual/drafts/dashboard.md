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
| Period buttons | **Today**, **Week**, **Month**, **Quarter**, **Year**, **All time** and **Custom** (next table). The chip next to them shows the period, for example *Nov 2026*. |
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
| **No data** (grey) | No value yet, or a figure that has no warning line (for example **Complaints received**) |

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
| **Actions that worked** | Share of the effectiveness checks of the period that met their target | Below 80 % / 60 % or less |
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
| **Satisfaction after closing** | Average closing-survey score, 0–100 (Surveys connection) | Below 80 / 65 or less |
| **Complaints we caused** | Justified complaints as a share of those answered or closed | From 60 % / from 75 % |

| Chart | What it shows |
|---|---|
| **Complaints per 100 orders, by product** | Per product category, over the trend periods, with the average as a line (Sales and Products connections). Without them: **Complaints by process**, the number per process. |
| **Time to acknowledge and answer** | Average hours to acknowledge and days to answer per trend period, with the two promises from Settings as dashed lines. Not clickable. |
| **Does answering fast keep customers happy?** | Surveys connection: one dot per closed complaint, days to answer against survey score. Click a dot to open that complaint. |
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
| **Score against on-time delivery** | Purchase and Inventory: one bubble per scored supplier, sized by what you buy from them, with lines at 95 % on time and at the minimum score from Settings |
| **Why purchase value is at risk** | Open order value per reason (Purchase); otherwise **Why suppliers need review**, the number of suppliers per reason |
| **Suppliers to review before the next order** | Up to 12 suppliers: **Supplier**, **Open orders** (Purchase), **Score**, **Days** and **Why it is here**: not approved (*Status: …*), score below the minimum, certificate expired or answer overdue |

**Production & Delivery** (Inventory)

| Figure | What it measures | Watch / Act now |
|---|---|---|
| **Defects per 1,000 shipped** | Parts affected in nonconformities per 1,000 units delivered, compared with the 6-period average | From 3.5 / from 5 |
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

## 4.11 additions

**Replace the first paragraph of 4.11** (the palette no longer colours the dashboard):

The **Look** block sits under **Management Systems**. **Palette** sets the colours of the app's own screens: the
nonconformity board, the risk register, the audit runner, Readiness, and the headers of the nonconformity and document
forms. It also sets the colours of the pages people outside the company see: the customer and supplier portal, the Speak
Up page and the auditor's evidence page. These colours apply to the company selected in the company switcher. The ISO
Dashboard has its own setting, **Dashboard Colours**, which applies to every company.

**Add this row to the settings table, after Soft Motion:**

| Setting | What it does | Default |
|---|---|---|
| **Dashboard Colours** | The colours of the ISO Dashboard (`ISO Compliance ▸ Dashboard`), for every company and every user. Choose *Pine & Ember*, *Pine & Ember (dark)*, *Iris*, *Azure*, *Evergreen*, *Orchid*, *Graphite*, *Ember*, *Iris (dark)*, *Azure (dark)*, *Evergreen (dark)*, *Orchid (dark)*, *Graphite (dark)* or *Ember (dark)*. A *(dark)* palette gives the dashboard a dark background; the others keep it light. The dashboard does not follow Odoo's dark mode: choose a *(dark)* palette for that. | Pine & Ember |

**Add after the paragraph "Status colours never follow the palette…":**

*Pine & Ember* is deep pine green with orange highlights; the other names match the six palettes above. On the dashboard,
too, the status colours stay green, amber and red; on a dark palette they are lighter shades of the same colours.

**In "Procedure: change the colours of the ISO screens", add a step after step 3 (renumber Save to 5):**

4. In **Dashboard Colours**, choose the colours of the dashboard, for example *Azure*, or *Azure (dark)* for a dark
   dashboard.

**Add to the Result of that procedure:** The dashboard shows its new colours the next time you open it.

**Replace FIG-04-08:**

![FIG-04-08] caption: The Look block of the ISO Compliance settings | shoot: Screenshot the Look block | nav: ISO Compliance ▸ Configuration ▸ Settings | capture: The Look block with Palette set to Azure, Soft Motion ticked and Dashboard Colours set to Pine & Ember, between Management Systems and Electronic Signatures | data: claude_iso20_manual, default colours

<!-- NOTES FOR THE LEAD
- Old 19.1 parts are gone from the code: the KPI table (KPIs ticked On the Dashboard), the risk heat map, My work,
  Coming up, Transitions, the readiness rings and Competence met. The new dashboard does not read tk.iso.kpi at all.
  Other places of the manual still describe them and need a change: line ~10401 (On the Dashboard "is in the
  dashboard's KPI table"), ~10442 ("the dashboard shows no access"), ~10492, ~10534/10539 (KPI shows "in the
  dashboard's KPI table"), ~10638 (snapshot refreshes the dashboard), ~13526, ~2373 (risk "on the dashboard" heat map),
  ~3574 and ~4084 (dashboard shows your documents to read / versions to approve: My work is gone), ~15089 (five-minute
  cache: no longer true, see next point), ~15153 test row 52 (readiness rings, key figures, Needs attention and Coming
  up), and the FIG-01-01 caption ("dashboard tiles"). Whether the On the Dashboard field should stay is an owner call.
- Caching: controllers/dashboard.py computes every time; the five-minute cache in models/evaluation/iso_dashboard.py
  (dashboard_data, _tk_iso_compute and the _card_* methods except _card_onboarding) is no longer called by anything I
  could find, so it looks like dead code. I wrote "counts afresh each time it loads".
- Settings help text bug: views/res_config_settings_view.xml, setting tk_iso_theme ("Colours") still says the palette
  colours "the ISO screens (dashboard, boards, …)". The new dashboard only uses Dashboard Colours (data-theme from the
  config parameter). The help should drop "dashboard".
- Dashboard Colours is a config parameter (database-wide), not company-dependent like the other Look settings; I
  wrote that. It does not follow Odoo's dark mode (dashboard.scss uses fixed colours keyed on data-theme/data-mode); I
  did not check this in a browser.
- Period labels look misleading: Month is the last 30 days but the chip shows "Nov 2026"; Year is the last 365 days but
  shows "2026" (controllers/dashboard.py _range_label). Possible bug / owner call.
- Defects per 1,000 shipped (Production): "prev" is the 6-period average, but the card text says "vs last month", so the
  change compares with the average while saying the last period (controllers/dashboard.py _production + dashboard.js
  delta/vsText).
- Status chip "No data" is shown for figures that have a value but no warning line (Complaints received, Supplier
  nonconformities, Suppliers to review, Failure cost) (dashboard.js statusOf with th null). Looks like a bug; I
  described it as it is.
- Needs attention: tone "info" lines (blue) are counted in neither number of "n to act on now · n to watch"; each line
  counts at most 200 records (limit=200). The section badges count at most 12 (queue[:12]).
- Gaps to close per week adds open major/critical nonconformities to the gaps, but its click opens only the clauses.
- Going back by the breadcrumb resets the section and period (state is not kept in the client action) — read from the
  code, not tried in a browser.
- Production & Delivery shows only when stock.move is readable; "Near misses"/"Lost-time" figures show whenever the role
  may read OH&S incidents, even if the OH&S switch is off (no check on the switch in _risk). Not confirmed on screen.
- Demo data has no third-party audit, so Next certification audit reads "No certification audit planned." and Gaps to
  close per week shows "—" in FIG-19-01/02 unless the shooter plans one.
- New figure FIG-19-09 (Problem Control); FIG-19-04..08 are used later in chapter 19, so 09 is the next free number.
-->
