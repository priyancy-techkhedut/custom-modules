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
