# Group c notes: chapters 18 to 28 (manual 1.4.0)

Script: `docs/tools/shots_c.py` (CDP port 9383). Database `claude_iso20_manual` on :8097.

## Data changes (in the order made, all as admin through RPC or the UI)

1. **AUD/2026/002 Process audit: sales and order handling** (for FIG-18-04 to 18-09, 24-08): set **To** 2026-12-16,
   **Standard** ISO 9001:2015, **Checklist** ISO 9001:2015 system audit, **Criteria Clauses** 8.2.1, 8.2.2, 8.2.3.1,
   8.2.3.2, 8.2.4, 9.1.2 and a timetable in **Plan**; clicked **Load Checklist** (6 lines, process [SAL]); set
   **Auditee** Marc Demo on the 6 lines. The demo audit had no standard, checklist or lines, so it could not be started.
2. **AUD/2026/002**: clicked **Plan in Planning** while Planned (1 draft shift). Then **Opening Meeting** 2026-11-25
   08:00 UTC, **Start (Opening Meeting Held)**, evidence note on line 8.2.1 and scored it **Compliant** (FIG-18-05).
   Mistake on my side: I started the audit before shooting FIG-24-08, so Plan in Planning was no longer shown on it;
   FIG-24-08 is shot on the certification audit of change 4 instead (see figures).
3. **Portal users** (FIG-21-06 to 21-09; the manual says the demo has none): new contacts *Lena Berg* (Quality Manager,
   child of Nordic Castings AB) and *Jonas Keller* (Purchasing, child of Nordwerk Maschinenbau GmbH), each with a portal
   user, login = password = their email (`lena.berg@nordic-castings.example.com`, `jonas.keller@nordwerk.example.com`).
   Also a new complaint for the portal page FIG-21-07, so the demo complaints stay as they are: **CMP/2026/0003 Weld
   spatter on 4 frames** (Nordwerk, minor, handled by Marc Demo, process [SAL]), Acknowledge, Investigate, Justified +
   answer, **Send Answer** → Answered.
4. **Certification audit** for the dashboard's *Next certification audit* (FIG-19-01/02) and FIG-24-08: new audit
   **AUD/2026/005 Surveillance audit ISO 9001 by the certification body**, Party *Certification (third party)*, Type
   System, body *Example Certification Body*, ISO 9001:2015, 2027-02-15 to 2027-02-17, programme *Internal audit
   programme 2026*, scope + plan text, team Mitchell Admin (Lead auditor), no processes (Mitchell owns [MGT] and [PUR],
   so with processes the independence check refuses the plan). **Planned**, then **Plan in Planning** (1 shift).
5. **Competence catalogue** (FIG-23-08): new Odoo skill type *Production skills* (levels Basic 30 %, Competent 70 %,
   Expert 100 %) with skills *MAG welding (ISO 9606-1)* and *Forklift licence*; set **Odoo Skill** on the competences
   *MAG welding (ISO 9606-1)* and *Forklift licence* (the demo had no mapping).
6. **CAL-001 and Maintenance** (FIG-23-10/11): new maintenance equipment *Digital caliper 0-150 mm* (serial CAL-001,
   team Metrology); on CAL-001 set **Maintenance Equipment** to it and **Calibration Team** Metrology; clicked **Request
   Calibration** → maintenance request *Calibration: CAL-001 Digital caliper 0-150 mm*.
7. **Sales order with a complaint** (FIG-23-04): on confirmed demo order **S00024** (Gemini Furniture) **Register
   Complaint** → CMP/2026/0004 *Desk delivered with a scratched top*; **Raise Nonconformity** on it → NCR/2026/0009, whose
   **Related Document** I set to S00024 (Raise Nonconformity links the complaint, not the order, so without it the
   order has no Nonconformities smart button).
8. **Manufacturing order** (FIG-23-07): **Raise NCR** on demo order WH/MO/00001 → NCR/2026/0010 *Nonconforming
   production: WH/MO/00001*, description added.
9. **Lot nonconformity** (FIG-23-05/06): demo lot *0000000010001* (Drawer Black) had no company, and **Raise NCR** on it
   fails (see differences); set its company to My Company (San Francisco), then **Raise NCR** → NCR/2026/0012
   *Nonconforming lot 0000000010001*; Quantity Affected 6 and a description; **Quarantine** (transfer created); new
   disposition *Drawer fronts with paint runs*, 6, **Scrap**, approved and signed by Mitchell Admin.
   My first RPC attempt to sign this approval passed the password the wrong way and was recorded as a **failed
   signature attempt** of Mitchell Admin on the disposition (it shows in Signature Attempts, FIG-22-03).
10. **AUD/2026/002** (FIG-18-06/08/09): line 8.2.3.1 got an evidence note and a photo (a picture of an order
    confirmation I drew, *SO-4512 order confirmation.jpg*) and was scored **Nonconformity** → finding FND/2026/0003;
    the other lines scored with evidence notes (8.2.2, 8.2.3.2, 9.1.2 Compliant; 8.2.4 Observation → FND/2026/0004);
    **Report** → Reporting; **Raise NCR** on FND/2026/0003 → NCR/2026/0014; Conclusion and Closing Meeting written.
    FIG-18-09 shows the Sign dialog filled in but not signed.
    Mistake on my side: a re-run of the script re-took FIG-18-06 and FIG-18-08 after these steps. FIG-18-08 was taken
    again by unlinking NCR/2026/0014 from FND/2026/0003 for the shot and linking it back at once (2 trail entries).
    FIG-18-06 could not go back: it now shows the line after **Report** (no score buttons in the header, read-only
    status bar). The script now has a FROZEN list so a plain re-run no longer re-takes state figures.
11. **MR/2026/02 Management review, second half-year** (FIG-20-05), after FIG-20-01/02/03 were taken: typed a
    **Discussion** on all 13 inputs, **Meeting Held** → Held, wrote the **Conclusion**. FIG-20-05 shows the Sign dialog
    filled in, not signed: the review stays **Held**.
12. **Signatures** (FIG-22-02/03): in the Reopen dialog of *Paint damage on 6 frames* signed with a wrong password (one
    failed attempt, the complaint did not change). Then, as the successful signature after it, **Sign and Close** of
    AUD/2026/002 with Mitchell Admin's password → the sales audit is **Closed**, signature valid.
13. **Anchors** (FIG-22-11): set **Anchor Email** `trail-anchors@yourcompany.example.com` in Settings (company My Company
    (San Francisco)), then ran **ISO: Anchor Audit Trail** once by hand (Run Manually) → one anchor per company today
    (only San Francisco's is sent). No night has passed, so the list has one row for today.
14. **Verify Now** in Settings before FIG-22-12 (passed: 775 entries in 19 seals). Seals come from the running
    *ISO: Seal Audit Trail* job (every minute), nothing done by hand.
15. **Evidence pack** (FIG-21-01/02, 19-08): clicked **Generate** in the FIG-21-01 dialog (ISO 9001:2015, 1 Jan to
    today, no filter). The export never finished: the job ran longer than the server's time limit for scheduled
    actions, the cron worker was killed (log: `Job 'ISO: Background Jobs' (61) timed out`) and the queued job was
    picked up again at every trigger, killing the only cron worker every 2 minutes. Jobs cannot be deleted, so I set
    that export (job 1) to **Failed** with the error *The server stopped the job: it ran longer than the time limit…*
    by RPC. Then generated a pack limited to **Only These Clauses** 8.2.1, 8.2.2, 8.2.3.1, 8.2.3.2, 8.2.4, 9.1.2
    (job 2): done in 13 s. FIG-21-02 and FIG-19-08 show that one (FIG-19-08 also shows the failed row).
16. **Evidence share** (FIG-21-03/04/05): **Share with Auditor** on ISO 9001:2015, Example Certification Body, 14
    days, Include an Evidence Pack ticked → share *Example Certification Body*, link
    `http://127.0.0.1:8097/iso/evidence/Xb4-UC5m2FTAI5BTNuI2T454s-W7yviDPf-x4OPqepY` (kept in the script, needed to
    re-take FIG-21-05). Opened it twice without login (the FIG-21-05 shot and one plain GET) → Views 2. Its pack
    (job 3, full standard) hit the same time limit and looped; set to **Failed** the same way. So the auditor page
    has no *Download the evidence pack* button.
17. **FIG-19-03**: the dashboard ignores the company switcher (see differences), so for this one shot Mitchell
    Admin's default company was set to My Company (Chicago) by RPC and set back to San Francisco right after (about
    15 s). My Company (Chicago) already existed with no ISO records; no company was created.
18. **Baltic Steel Trading** (FIG-23-03): new RFQ **P00021** (500 × [CONS_89957] Bolt, draft). For the shot only, the
    approval's **Re-evaluate By** was set to 2026-11-01, then put back to 2027-02-23 (the other chapters keep the demo
    value). FIG-23-03 is FROZEN for that reason.
19. **Website form** (FIG-23-14): sent the public form not logged in → **CMP/2026/0005** *Two brackets with cracked
    welds* from a new contact *Anna Novak* (Novak Fabrications).
20. **Quality** (FIG-24-02/03): new control point **QCP00024 Seat height of office chairs** (Measure, norm 450 mm,
    445 to 455, Receipts, [FURN_7777] Office Chair, failure location WH/Quarantine, **Measuring Equipment** CAL-001);
    check **QC00025** on receipt WH/IN/00013, measured 462 → **Failed**, 3 units to WH/Quarantine.
21. **Helpdesk** (FIG-24-04): **Escalate to Complaint** on demo ticket *Table legs are unbalanced* (#15) →
    CMP/2026/0006 (New).
22. **Documents, Knowledge, Sign** (FIG-24-05/06/07): the demo versions were effective before the connections were
    installed, so nothing was filed or published; to leave *Welding of frames* (used by other chapters) untouched I made
    a new work instruction **WI-PRD-004 Painting of frames** (process [PRD], owner Marc Demo): Rev. 1 and Rev. 2
    reviewed and approved with Mitchell Admin's signature → Rev. 2 Effective, Rev. 1 Superseded (both filed, Knowledge
    article published). Rev. 3 sent for review and approval; on its approval step I set **Approver** Mitchell Admin
    (the route step is a group, which Sign refuses), ticked **Approve with Odoo Sign** on the type *Work Instruction*,
    clicked **Send to Odoo Sign** (sign request created), shot, and unticked the type again.
23. **Satisfaction survey** (FIG-23-12): *Paint damage on 6 frames* was closed before the Surveys connection was
    installed, so no survey was ever sent. Sent the complaint survey to Nordwerk Maschinenbau GmbH (Surveys › Share ›
    invite), answered it through its link (Happy, Happy, Very happy → 83.33 %), and linked that answer to the complaint
    by RPC (the closing step would have done this; the field is allowed on a locked complaint, its signature stays
    valid).
24. Corrected my own text on NCR/2026/0010 and NCR/2026/0012: I had first written their description as HTML in a plain
    text field.

## Figures taken

All 77: FIG-18-01 to 18-11, FIG-19-01 to 19-09, FIG-20-01 to 20-06, FIG-21-01 to 21-09, FIG-22-01 to 22-12,
FIG-23-01 to 23-15, FIG-24-01 to 24-10, FIG-25-01 to 25-03, FIG-26-01, FIG-28-01. Every PNG was looked at; all shots
logged `console: clean`. FIG-19-01 and FIG-25-01 were re-taken by this script.

Re-run: `cd docs/tools && python3 shots_c.py` re-takes every figure except the FROZEN ones (their state is gone); a
figure named on the command line is always re-taken. Not taken as asked, or with a substitute:

| Figure | What it shows instead |
|---|---|
| FIG-18-06 | The line after **Report** (no score buttons, read-only status bar), see change 10 |
| FIG-19-06 | There is no filter panel; the Filters / Group By dropdown is open instead |
| FIG-19-09 | No **Actions at risk** table and no red number: no action is at risk in the demo data |
| FIG-20-06 | Page 1 and the top of page 2 stacked (the signature table is on page 2) |
| FIG-21-02, 19-08 | A pack limited to six clauses (the full pack never finishes, change 15); 19-08 also shows the failed full pack |
| FIG-21-05 | No *Download the evidence pack* button: the share's pack failed (change 16) |
| FIG-21-07 | New complaint CMP/2026/0003 of Nordwerk (the demo ones are New and Closed) |
| FIG-23-04 | Demo order S00024 (Gemini Furniture) |
| FIG-24-05/06/07 | New document WI-PRD-004 Painting of frames instead of *Welding of frames* / *Purchasing and supplier approval* (change 22) |
| FIG-24-08 | AUD/2026/005 (the certification audit) instead of the sales audit (change 2) |
| FIG-24-09 | Quarter scale, 1920 px wide, 17 Nov to 17 Dec: the two proposed audits and the sales audit; the fabrication audit (31 Oct) does not fit |
| FIG-24-10 | Quarter scale: only MIC-001 (5 Dec) falls in view; CAL-001 is due 29 Jan, the others in 2027 |

## Differences between the screen and the manual (for the lead)

**Bugs / behaviour to check**

- **Evidence pack, whole standard, does not finish** on this server: the job runs longer than the scheduled-action time
  limit, the cron worker is killed and the queued job is picked up again at every trigger, blocking the only cron
  worker every 2 minutes (log `Job 'ISO: Background Jobs' (61) timed out`). A job cannot be cancelled or deleted in
  the UI. Affects 21-01/02/05 and every share with *Include an Evidence Pack*.
- **Dashboard ignores the company switcher** (FIG-19-03): the data route is called without the active companies, so
  switching to My Company (Chicago) changes nothing. With Chicago as the user's *default* company the Get started card
  is Chicago's, but the headline strip, Standards, Readiness and Next certification audit still show San Francisco.
- **Raise NCR on a lot without a company fails** (FIG-23-05): "Missing required field 'Company'". Odoo's demo lots have
  no company; `_raise_ncr` takes `record.company_id`.
- **You Sign These Values** shows raw HTML and ids (FIG-18-09, 20-05, 22-02, 22-07): *Conclusion: &lt;p&gt;…&lt;/p&gt;*,
  *Answer to the Customer: &lt;p&gt;…*, *Findings: [3, 4]*, *Inputs: [14, 15, …]*, *Decisions: []*.
- **Times labelled (UTC) are local times** on screen: Audit Trail *When (UTC)*, Seals *Sealed At (UTC)*, Signatures
  *Signed At (UTC)*, Signature Attempts *When (UTC)* show 3:29 PM where the PDFs show 09:59 UTC (FIG-22-03/04/05/08/10).
- Technical words on screen: FIG-22-05 *Signed Fields* `name,partner_id,subject,…`; FIG-22-09 *Details* raw JSON
  `{"from":"responded",…,"to":"closed"}`; FIG-22-12 *Meaning: closed*, *Method: demo*, *&lt;p&gt;* in the answer.
- **Meeting Held** is accepted although the review's meeting date is 9 May 2027 (FIG-20-05).
- FIG-24-07: **Approve** stays in the header after the version was sent to Odoo Sign.
- FIG-18-02: **Year** shows *2,026*.
- FIG-23-14: the green circle of the thank-you page is empty (icon missing).
- FIG-23-12 data: the complaint survey's end page says *You scored 83.33 % … Congratulations, you have passed the test!*
- FIG-21-08 demo data: the request shows *Sent to you 11/25/2026* but *Answer by 11/23/2026* (2 days late), while the
  email in its thread says *Please answer by 2026-12-09*.
- FIG-24-08 chatter: *Planned 1 draft shifts in Planning*.
- Gantt (FIG-24-09/10): the quarter scale has one column per day (about a month fits), the year scale draws an empty
  grid; bars are grey, not coloured.

**Labels and texts that differ from the manual**

- FIG-26-01: the menu bar is *Dashboard, Planning, Quality, Safety and Environment, Resources, Audits and Reviews,
  Reporting, Configuration*; there is no *Overview*, *EHS* or *Operate* menu. The Quality menu holds Problems,
  Customers, Suppliers, Concerns and Speak Up (caption says Quality, capture text says Operate).
- FIG-19-04: **Approve** is not shown: the demo KPI is already approved (capture lists it).
- FIG-19-05: *Taken By* OdooBot; the period is the title, not a labelled **Period** field.
- FIG-20-02: the inputs column is headed **Input**, not **Topic**.
- FIG-21-03: no **Link** label (the link and its copy icon only); it says *The link was sent* although no address was
  given (chatter: *Link sent to nobody*).
- FIG-18-07: the demo findings have no **Clause**; grade badges are cut (*Minor n…*, *Observa…*).
- FIG-18-04/06, 23-05: at 1440 px the status bar folds to the current step only.
- FIG-18-06: the photo shows as a file card (*JPG*), not as a picture.
- FIG-23-13: button **Send my complaint** (manual: **Send**); field **Order or delivery** (manual: *Order or delivery
  reference*).
- FIG-24-05: the folder is **Work Instruction** (manual: *Work Instructions*).
- FIG-22-11: one anchor (today); no night has passed.
- FIG-28-01: 24 ISO scheduled actions; shot 1180 px tall to show them all.
