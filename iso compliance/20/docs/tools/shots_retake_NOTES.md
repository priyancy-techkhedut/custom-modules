# Re-take after the plain-words release (2026-11-25)

Script: `docs/tools/shots_retake.py` (CDP port 9384). It reuses the specs of shots_a/b/c and runs
`CDP_PORT=9384 python3 shots_retake.py [FIG-…]`. Server :8097, database `claude_iso20_manual`. I looked at every PNG.

## Figures re-taken (28)

FIG-01-01, 04-06, 04-07, 06-05, 07-08, 08-08, 08-18, 10-03, 11-08, 12-07, 16-04, 16-05 (PDF), 18-09, 19-01, 19-02,
19-03, 19-04, 19-09, 20-05, 22-01, 22-02, 22-03, 22-04, 22-05, 22-07, 22-08, 22-10, 26-01.

How the figures with a gone state were made:

- **FIG-06-05**: the demo Quality Policy is Communicated. A temporary draft copy (same name, kind and statement, owner
  Mitchell Admin) was created, the Approve Sign window was shot on it, and the copy was deleted again.
- **FIG-08-18**: a new request, **DSP/2026/002**: rule "Document versions" set to 1 year, request made and sent by Paul
  Manager, approved (signed) once by Mitchell Admin, shot, then cancelled, and the rule set back to 10 years.
  DSP/2026/001 keeps its old reason text ("3 records older than 1 years (Document versions).").
- **FIG-18-09**: AUD/2026/002 is Closed. The Sign window was opened with the context that Sign and Close passes (meaning
  Approved, new status Closed), as FIG-11-08 already does. The values are the same as before closing. Behind the window,
  the header shows **Reopen** and the status bar is on Closed.
- **FIG-19-03**: as in shots_c.py, Mitchell Admin's default company was set to My Company (Chicago) for the shot only.
- **FIG-04-06, 07-08, 08-08, 11-08, 12-07, 20-05, 22-01, 22-07**: their state is still there, or it was rebuilt with the
  group's own setup steps and put back afterwards. Nothing was signed.

## Figures left as they were

- **FIG-03-02**: the signed values of CAPA/2026/0009 did not change. It has no list, HTML or settings field. Kept as is.
- **FIG-22-09: blocked by an app bug.** The audit trail entry form does not open. Console:
  `Many2OneReferenceField: model_field must be in view (res_model)`. The form in `views/iso_audit_log_view.xml` shows
  `res_id` (a Many2oneReference) but no longer contains `res_model`. It needs
  `<field name="res_model" invisible="1"/>`. The old PNG still shows Model and the JSON Details, so it is **out of
  date**. My first try overwrote it with the crashed screen; I put the old PNG back from `docs/manual/figures/`.
  Re-take it only after the fix (`CDP_PORT=9384 python3 shots_retake.py FIG-22-09`): a run before the fix overwrites it again.
- **FIG-22-12 (trail extract PDF), FIG-25-02**: these were not in the change list, so they were not re-taken.

## Data changes in claude_iso20_manual (admin, RPC)

| What | Why | Figure |
|---|---|---|
| Aspects ASP/0001, 0002, 0003: Severity written again with the same value | Their stored "Why" text still had the old wording ("score 20 of 12"). Writing the field again made Odoo work it out anew ("score 20, at or above 12"). No trail entry was made | FIG-16-04, 16-05 |
| Settings change 4 (Field History → Minimal) left waiting by the Sign window, then cancelled | Sign window | FIG-04-06 |
| Temporary draft "Quality Policy" created, then deleted (the trail keeps the create and delete entries) | Sign window on a draft | FIG-06-05 |
| Risk "Weld defects reach customers": Treatment Accept, then empty again | Sign window | FIG-07-08 |
| WI-PRD-002 Rev. 2 sent for review as Marc Demo, then Back to Draft | Sign window | FIG-08-08 |
| Retention rule 1 year → DSP/2026/002 (requested by Paul Manager, one signed approval by Mitchell Admin) → cancelled, rule back to 10 years | Disposal request | FIG-08-18 |
| One more failed signature attempt on "Paint damage on 6 frames" (Nov 25, 6:03 PM). FIG-22-03 was shot before it | Red banner | FIG-22-02 |

## For the lead: captions and texts

- **FIG-04-07**: nav says "Settings change 1". The record is Settings change 2. The capture text says **New Values**; the
  screen shows **New Settings** ("Failed Signatures Before Lockout: 5").
- **FIG-04-06**: the Sign window record is "Settings change 4". The values read "New Values: Field History: Minimal:
  status changes and signatures". The label is still **New Values**, and the line has two colons, because the option's
  own label contains one.
- **FIG-08-18**: the record is **DSP/2026/002**, not 001. The form shows **Kind of Record** "Document Version". The
  reason reads "3 records past the retention period of Document versions."
- **FIG-10-03**: an empty certificate is no longer shown at all: there is no Certificate line on the form.
- **FIG-18-09**: the background shows the audit Closed with **Reopen** (see above).
- **FIG-19-03**: the dashboard now follows the company switcher. The manual can say "switch to the new company in the
  company switcher". The shot shows My Company (Chicago).
- **FIG-19-09**: **Actions that worked** still shows a grey **No data** chip. This is correct: that figure has a
  warning line and no value yet.
- **FIG-22-05**: the capture text lists "Model, Record ID … Signed Fields". The screen shows Record, Meaning, Reason,
  Signed By, **Signed At**, Method, Still Valid, Company, **What Was Signed** and Content Hash.
- **FIG-22-08**: nav says "search Model tk.iso.complaint and its Record ID". The new wording is "search Kind of Record
  *complaint* and its Record ID". The **Record ID** column now shows the record's name (for example "CMP/2026/0001
  Paint damage on 6 frames"), not a number. The table in 22.x says "The record's number in the database". The top two
  rows are failed signatures.
- **FIG-22-09**: capture "Model … the Details box with from, to and reason" should become "Kind of Record … What
  Happened" (once the form opens).
- **FIG-22-12** nav also says "search Model tk.iso.complaint".
- **Text near FIG-22-10**: "**Sealed At (UTC)**" should become **Sealed At**.
- **FIG-22-04**: the **Still Valid** column header is cut off to "Stil…" at 1440 px.

## Other points seen on the new screens

- In the Sign window, dates are printed as 2026-11-06 / 2027-01-09 (ISO), not in the user's format
  (FIG-08-08, 20-05, 22-01).
- In the Sign window of a document version (FIG-08-08, 22-01), **Content Checksum** shows a 64-character hash, and
  **Document** shows the effective revision "(Rev. 1)" while Rev. 2 is being signed.
- Stored texts written before the release keep the old wording until the record changes: the aspect "Why" (fixed here by
  hand), and the reason of DSP/2026/001. An upgraded database needs a recompute, or the module stays fresh-install
  only.
- The name of an audit trail entry is still technical: "tk.iso.complaint,3 · Status change". It shows in the
  breadcrumb of the entry form (FIG-22-09), once the form opens.
