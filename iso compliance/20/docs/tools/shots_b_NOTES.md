# Group b: chapters 10 to 17 (FIG-10-* to FIG-17-*)

Script: `docs/tools/shots_b.py` (CDP port 9382). Output: `docs/screenshots/manual-1.4.0/`.

- `python3 shots_b.py [FIG-..]`: screens, PDFs and Settings blocks on the demo data as it is.
- `python3 shots_b.py --extra [FIG-..]`: FIG-11-06, 11-08, 12-04, 12-07, 12-08, 13-05, 13-07, 13-08, 13-10, 13-11.
  It makes the data first, takes the shots, then archives its test records again. Re-taking FIG-13-07 or FIG-13-08
  always sends a new anonymous report, because the follow-up code is shown only once.
- FIG-13-09 must not be re-taken after `--extra`: it shows both demo concerns still *Received*.

## Figures taken

All 73 figures are taken. I looked at every PNG, and the tool reported no console errors.

## Figures not taken

None.

## Data changes (all in claude_iso20_manual, as admin through RPC or the normal UI)

| Figure | Change | Left as |
|---|---|---|
| FIG-11-06 | A disposition on NCR/2026/0002: *Rework*, "Frame FR-B12, lot 2618", qty 1, approved with the admin's signature (meaning *Approved*). The Record Execution window was opened, not confirmed. | Approved on NCR/2026/0002. The model has no archive. |
| FIG-12-04 | RCA/2026/0003, method *Is / Is not* (paint blisters, line 2), still *Analysing*. | Archived |
| FIG-12-07 | CAPA/2026/0006 "Grind out and weld again the cracked gusset", a correction on NCR/2026/0002, moved to *Checking* with a result. The Sign window was opened, not signed. | Archived (in *Checking*) |
| FIG-12-08 | CAPA/2026/0007 "Retrain the night-shift welders on the preheat step", with no nonconformity: checked *Not Effective* (measured 3, target 0), then planned again, so it is iteration 2. | Archived (*Planned*). Its activity "plan iteration 2" for Mitchell Admin is still open. |
| FIG-13-05 | CON/2026/0003, a named concern (*Health and safety*, "Guard missing on press 2") sent with Raise a Concern | Archived (*Received*) |
| FIG-13-07/08 | CON/2026/0006, an anonymous speak-up report (*Quality*, inspection stamps). Then: triage (*Medium*, investigator Mitchell Admin), one team message, the reporter's reply through the public follow-up page, the outcome, *Resolved*. CON/2026/0004 and 0005 come from two earlier tries. 0004 went through the same steps. 0005 stayed *Received* because its code was lost. | All three archived |
| FIG-13-10/11 | Demo concern CON/2026/0001 (fume extraction): Start Triage, Severity *High*, Investigator *Marc Demo*, Investigate. The Reply to Reporter dialog was opened, not sent. | **Investigating**, which cannot be undone. Its old "Triage concern" activity is still open. |
| FIG-11-08 | No change. To close, CAPA/2026/0002 must be *Effective*, and its check is due Dec 15. Making it effective would change NCR/2026/0001, CAPA/2026/0002 and CAPA Ageing for FIG-11-03, 11-12, 12-06, 12-11 and other chapters. So the Sign window was opened with the same context the Close button passes (`tk.iso.sign.wizard`, meaning *closed*, target *closed*). It looks the same as after Close and was not signed. | - |

## Differences between screen and manual (for the lead)

- **FIG-10-03**: the empty **Certificate** file field shows the word `false`.
- **FIG-11-01**: the *Open* filter shows 7 NCRs: the 4 named in the manual and 3 raised automatically (calibration NCR/0005, audit NCR/0006, compliance evaluation NCR/0007).
- **FIG-11-02**: when I re-took it at full width, another group had created NCR/2026/0008 to 0012 ("Burrs on bracket mounting holes", "Desk delivered with a scratched top", "Nonconforming production: WH/MO/00001", "Nonconforming lot …"). They show in *Raised* and change the tiles (7 / 9 / 1 / 4 / 0). Re-take with `python3 shots_b.py FIG-11-02` once they are gone. The window is 1840 px wide so the *Verifying* column fits.
- **FIG-11-05**: the chatter is removed before the shot. At 1440 px, the dispositions table would otherwise cut off **Approved By** and the *Done* badges.
- **FIG-11-06**: the window header has **Carried Out**, **Cancel** and **Carry Out in Inventory** (Inventory connection). The footer has **Save** and **Discard**.
- **FIG-11-08 and the Sign window in general**: under **You Sign These Values**, the lines read `Actions: [1, 2]` and `Dispositions: [1, 2]`. These are database ids, not names, and break the owner rule of no technical words.
- **FIG-11-10**: every demo NCR is in November 2026, so the graph has one stacked bar. The legend adds *Sum*.
- **FIG-11-11**: there is no *Critical* column, because no demo NCR is critical. There is an extra *None* process row (NCR/0007).
- **FIG-12-03**: RCA/2026/0001 is *Concluded*, so the line editor is read-only. It shows only **Close**, not **Remove**.
- **FIG-12-08 and FIG-15-04**: at 1440 px, a long record title overflows the sheet and is cut off ("…on the prehe", "…and transpo"). Both are shot at 1700 px.
- **FIG-12-10**: every open action is in the *0–30 days* bucket, because the demo data was created today.
- **FIG-12-11**: there are no overdue actions, so there are no red rows. *Days Overdue* is 0 for every action, including CAPA/2026/0002, which was due Nov 15 and is *Implemented*. Its **Status** is *Implemented*, not a stage called "Effectiveness check". There is an extra **Process** column. Shot at 1600 px, but *Days Open* and *Days Overdue* are still cut to "Days O…" and "Days Ov…".
- **FIG-12-13**: **Record** is a column (the source record), not a button.
- **FIG-13-04**: the two mails in the chatter show the red "not sent" icon (no mail server).
- **FIG-13-06/07/08**: with the Website connection, the pages use the website header and footer. The shots are cut above the footer.
- **FIG-13-07**: the follow-up code box is light grey with a blue border, not yellow.
- **FIG-13-10**: after triage, the activity "Triage concern CON/2026/0001" stays open.
- **FIG-14-05**: there is no Contacts app in this database, so the partner form was opened as `/odoo/res.partner/<id>` and has no ISO menu bar. At 1440 px, **ISO Supplier** (*Approved*) and **Nonconformities** sit under the **More** dropdown, which is opened for the shot.
- **FIG-14-09/10**: in the demo SCAR, *Sent On* is Nov 25 (today), but *Answer Requested By* is Nov 23. The mail in the chatter says "Please answer by 2026-12-09".
- **FIG-14-12**: the scorecard shows *Certificates valid 0 / 1*, but the certificate is *Expiring*, so it is valid until Dec 20.
- **FIG-14-03/04**: **Last Grade** and **Signature** show a dropdown arrow, as if they could be edited.
- **FIG-16-02**: ASP/0006 "Diesel exhaust" is *Identified* with score 0, but its *Significant* toggle is on.
- **FIG-16-04**: the banner reads "Significant: score 20 of 12, compliance obligation" (12 is the threshold). The Controls tab heading **Control Documents** sits above a table of objectives (Objective, Target, Last Value, Progress, To, Owner, Status).
- **FIG-17-02/03**: under each heat map there is an empty rounded box after "Score 15" and "Score 5".
- **FIG-17-07**: the serious-incident banner is yellow.
- **PDFs**: FIG-10-05, 12-09, 14-12 and 16-05 are cropped below the last section. FIG-11-09 is page 1 of 2, uncropped.
