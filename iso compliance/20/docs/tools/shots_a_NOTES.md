# Group a — chapters 1 to 9 (FIG-01-* to FIG-09-*), notes

Script: `docs/tools/shots_a.py` (CDP port 9381). Output: `docs/screenshots/manual-1.4.0/`. Server :8097,
database `claude_iso20_manual`. Date: 2026-11-25.

## Figures taken

All 76 figures, every PNG looked at:

- FIG-01-01
- FIG-02-01, 02-02
- FIG-03-01 to 03-03
- FIG-04-01 to 04-08
- FIG-05-01 to 05-12
- FIG-06-01 to 06-06
- FIG-07-01 to 07-14
- FIG-08-01 to 08-18
- FIG-09-01 to 09-12

The tool reported no console errors, except on the first try of FIG-05-09 (see the app bug below).

How some figures were made:

- **Settings figures (FIG-04-02/03/04/05/08):** cut from one tall shot of the settings page. Each runs from the first
  block's title to the end of the last block.
- **FIG-05-06:** page 1 of the PDF down to the clause table, with the rows around 8.3.1 from page 2 added below it.
  On page 1 the table stops at 5.1.2, so 8.3.1 is not on it.
- **FIG-05-07:** sorted by Owner (descending), then Applicable. This brings 8.3.1 and the five owned, Met lines to the
  top. It is shot 1800 px wide so the titles are readable.
- **FIG-05-12, FIG-08-15:** cropped to the content of the page.

## Figures not taken as described

- **FIG-05-09, edition list:** the picker is shown on ISO 9001:2015, with 4.1 linked and ticked. Switching the edition
  list to ISO 9001:2026 throws an "Oops! Something went wrong" error, so the "Changed in 2026" badges cannot be shown.
  Console: `TypeError: ctx.parseInt is not a function`. Cause: `iso_fields.xml` line 82,
  `t-on-change="(ev) => this.state.editionId = parseInt(ev.target.value)"`. Owl 3 templates cannot use `parseInt`.
  **App bug, needs a fix.**
- **FIG-03-01 to 03-03, process:** these use the process [MGT] Management and planning, not [PUR] Purchasing. With
  Purchasing, the demo NCR/2026/0003 (Purchasing, Product type) makes the new NC a repeat. That raises it to Major
  and requires a root cause analysis, so step 3.5 fails with "Major and repeat nonconformities need a concluded root
  cause analysis." The first try (NCR/2026/0008) is archived. The figures show NCR/2026/0013.

## Data changes in claude_iso20_manual

All changes were made through RPC as admin, unless noted.

| What | Why | Figure |
|---|---|---|
| New users `reader` / Rita Reader (ISO Reader) and `manager` / Paul Manager (ISO Manager). Company San Francisco; each password is the same as the login | A Reader login; a Manager to request the disposal (it must not be the approver) | FIG-02-01, FIG-08-18 |
| NCR/2026/0008 "Burrs on bracket mounting holes" (Purchasing) created. It became a repeat and is now archived, left in Investigating | First quick start try | FIG-03-* |
| NCR/2026/0013 created and run through the quick start: contained, investigated, correction CAPA/2026/0009 (signed Effective), closed with a signature. Left Closed | Quick start | FIG-03-01/02/03 |
| Settings: Verify Now once | Integrity Check "Passed" with its date | FIG-04-03 |
| Settings change 2: Lockout 3 → 5, signed and Applied. Lockout then set back to 3 (stricter, no signature). The company value is 3 again | A signed settings change. Id 1 was used up by a failed call, so it is "Settings change 2" | FIG-04-07 |
| Settings change 3: Field History → Minimal, made from the Settings screen. The Sign window was closed, then the change was Cancelled. Field History is still Standard | Sign window | FIG-04-06 |
| ISO 14001:2015 Standard We Run created (Implementing), then deleted again | Start Transition wizard | FIG-05-10 |
| Quality Policy: approved (signed), Controlled Document = QM-MGT-001 Quality Manual (no policy document exists), Communicated On today, Communicated To filled in, set to Communicated. **Left Communicated** | Communicated policy | FIG-06-06 |
| Risk "Weld defects reach customers": Treatment set to Accept by the Monitor button (Sign window closed), then set back to empty. Still Assessed | Sign window | FIG-07-08 |
| Project task "Audit Foundry B and approve it as second casting supplier" (project ISO Management System, Mitchell Admin) added as a treatment action on "Single supplier of castings fails to deliver". **Left in place** | "add one task first" | FIG-07-07 |
| WI-PRD-002 Final inspection Rev. 2: Send for Review as Marc Demo, Sign window opened as admin and closed, then Back to Draft. Draft again | Sign window | FIG-08-08 |
| Import of a zip (documents.csv + 3 PDFs, one line with the unknown prefix REC). Created "Order review" (QP) and "Painting of frames" (WI) as drafts, then deleted them | Import result | FIG-08-16 |
| Retention rule "Document versions": Keep (Years) 10 → 1 (3 versions past retention), then back to 10 | Past Retention | FIG-08-17/18 |
| DSP/2026/001: requested and sent for approvals by Paul Manager, approved (signed) once by Mitchell Admin, then Cancelled | Disposal waiting for its second approval | FIG-08-18 |
| Attachment "MAG welding certificate Jon Berg.pdf" added as Evidence on Jon Berg's MAG welding qualification. **Left in place** | "attach a sample PDF first" | FIG-09-05 |

Other groups also add data to this database. For example, NCR/2026/0009, 0010 and 0012 were made by others.

## Differences between screen and manual text

- **1.1 table (around FIG-01-01):** the menus are named Overview, Plan, Support, Operate, EHS, Check, Reporting,
  Configuration. The screen shows Dashboard, Planning, Quality, Safety and Environment, Resources, Audits and Reviews,
  Reporting, Configuration.
- **FIG-02-01:** the capture text says "the Operate menu showing only Nonconformities and Suppliers". The menu is
  **Quality**, and a Reader sees Nonconformities, Approved Suppliers, Certificates, Raise a Concern and Speak Up
  Anonymously. The Reader's Nonconformities list is empty and still shows a **New** button.
- **FIG-02-02:** the ISO Compliance section shows "ISO Compliance" with the greyed value "User" for Marc Demo, who has
  Process Owner only. The heading is upper case: "ISO COMPLIANCE".
- **FIG-03-01 (3.3 step 3):** the example process Purchasing makes the quick start a repeat with the demo data (see
  above). Suggest another example process, or a note.
- **FIG-03-03:** the chatter shows the status changes but no signature line. The signature appears as the Signatures
  smart button and "Signature valid" on the form.
- **FIG-04-01:** the Apps card is titled "ISO Compliance | ISO 9001 | ISO 14001 | ISO 45001 | Integrated Management
  System". Its button is **Learn More**, not Activate or Installed.
- **FIG-04-04:** a **Calibration** block (Maintenance Requests 14) sits between Nonconformities and Complaints and
  Suppliers, so the figure shows three blocks.
- **FIG-04-05:** the Odoo Enterprise block shows no "Enterprise" badges, only ticked checkboxes.
- **FIG-04-07:** the record is "Settings change 2", not 1. New Values is raw JSON (`{"tk_iso_lockout_attempts": 5}`).
  The Sign window of FIG-04-06 also shows `New Values: {"tk_iso_audit_profile": "minimal"}`. These are technical names
  on a user screen.
- **FIG-05-03:** the clause title is cut off in the form header ("Understanding the orga"). The tabs are Guidance and
  Licensed Text.
- **FIG-05-06:** the report shows readiness "8 %". The form's smart button shows 7.81, and the Readiness view (FIG-05-08)
  shows "56 % covered". The three screens give three different numbers.
- **FIG-05-07:** the Clauses tab mixes the 2015 and 2026 lines (131 lines). The **Applicable** column header is cut off
  to "Ap".
- **FIG-05-09:** see the app bug above.
- **FIG-06-05:** You Sign These Values shows the policy statement with raw HTML: `Policy Statement: <p>We deliver …</p>`.
- **FIG-07-06:** an empty white box follows "Score 9" and "Score 4" under each heat map.
- **FIG-08-11:** the redline does not mark only the added preheat sentence. The whole new text is green (inserted) and
  the whole old text is struck through.
- **FIG-08-14:** the controlled-copy notice is the footer "CONTROLLED COPY · valid only while this revision is
  effective". There is also the line "Controlled when viewed in the system. Check the revision before use."
- **FIG-08-18:** the form shows **Model** `tk.iso.document.version`, a technical name on a user screen. The Reason reads
  "3 records older than 1 years". The request proposed **Delete**, not Archive, because document versions cannot be
  archived.
- **FIG-09-07:** the pivot opens with rows per **role** (the menu's Role grouping) and columns per status. The figure
  regroups the rows by Person (Total row header ▸ Person), so it matches the capture text. The manual could say this
  step.
- **FIG-09-11:** the Standards column shows the full name "ISO 9001 Quality management s…", cut off.
