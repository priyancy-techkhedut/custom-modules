# ISO Compliance — Progress Tracker

> **Read this file first** when starting a new session. It says where we are, what is done, and what is next.
> Plan and architecture: `ISO_Compliance_Odoo20_Plan_and_Architecture.md` (revised 2026-10-22: design fixes F1–F10, Odoo 20 corrections, phases re-cut).

## Quick status

| Item | Value |
|------|-------|
| Current phase | **Phase 6 — Enterprise bridges, AI, offline** |
| Phase state | **Phase 6 done 2026-10-26, waiting for the user's OK** (Enterprise connections, AI add-on, offline runner, three-product layout D88; Gate and isolation green). Next: Phase 7 (industry packs, first pack per Q4) |
| Last updated | 2026-11-24 (PDF reports redesign, release package) |
| Module(s) | `tk_iso_compliance` (core, `20.0.1.0`: standards ISO 9001/14001/45001, EHS, Environment and OH&S switched on in Settings, D88), 9 Community connections and 8 Enterprise connections (auto-install, also installable from Settings), `tk_iso_compliance_ai` (opt-in, sold separately), `test_tk_iso_compliance` (test-only, never published) |
| Test database | `iso20_test` (Community, every add-on, demo) and `iso20_ee_test` (Enterprise) on PostgreSQL 16, port 5433; both rebuilt by each Gate run |
| Addons path | `odoo/addons,addons,dev-apps/iso_compliance` (add `ent_20` for Enterprise checks) |
| Ports | tests 8391 (Enterprise 8392), browser 8095 |
| Tests | Gate 2026-10-26: Community without demo 255 tests (322 by Odoo's stats), every Community add-on with demo 285, Enterprise 315 (one browser tour hit a Chrome start failure under load, then passed with all 9 tours rerun together); 0 warnings in the Community runs. Isolation: 20 cases, each installs alone, passes its tests and uninstalls cleanly |
| Rule | Stop after each phase and wait for user OK |

## How to run

All commands run from `/Users/apple/Workspace/odoo-20.0` against **PostgreSQL 16 on port 5433** (PostgreSQL 14 stays on 5432 for the other projects).

```bash
cd /Users/apple/Workspace/odoo-20.0
# update the modules and run their tests (different port from the running server)
./odoo-bin -d iso20_test --db_port=5433 --addons-path=odoo/addons,addons,dev-apps/iso_compliance -u tk_iso_compliance,test_tk_iso_compliance --test-tags /tk_iso_compliance,/test_tk_iso_compliance --stop-after-init --http-port=8094
# fresh install check (what Gate runs use): drop and recreate, then once more with --with-demo
dropdb -p 5433 iso20_test && ./odoo-bin -d iso20_test --db_port=5433 --addons-path=odoo/addons,addons,dev-apps/iso_compliance -i tk_iso_compliance,test_tk_iso_compliance --test-tags /tk_iso_compliance,/test_tk_iso_compliance --stop-after-init --http-port=8094
# Enterprise check: a throwaway DB, dropped afterwards (8096 is used by another project)
./odoo-bin -d iso20_ee_test --db_port=5433 --addons-path=odoo/addons,addons,ent_20,dev-apps/iso_compliance -i web_enterprise,tk_iso_compliance,test_tk_iso_compliance --test-tags /tk_iso_compliance,/test_tk_iso_compliance --stop-after-init --http-port=8092 && dropdb -p 5433 iso20_ee_test
# start a server to try it in the browser
./odoo-bin -d iso20_test --db_port=5433 --addons-path=odoo/addons,addons,dev-apps/iso_compliance --http-port=8095 --db-filter='^iso20_test$'
# regenerate the standards add-ons after editing tools/standards_content.py
cd dev-apps/iso_compliance && python3 tools/build_standards_data.py
# Gate: three fresh installs on PostgreSQL 16 (without demo, with demo, with web_enterprise); logs in $S
S=/tmp/iso_gate_logs bash dev-apps/iso_compliance/tools/dev/gate.sh
# translations: re-export each add-on's template, then rebuild its four .po files (loop in tools/i18n/README.md)
./odoo-bin i18n export -c dev-apps/iso_compliance/tools/i18n/i18n.conf -d iso20_test -o dev-apps/iso_compliance/tk_iso_compliance/i18n/tk_iso_compliance.pot tk_iso_compliance
cd dev-apps/iso_compliance && python3 tools/i18n/build_po.py tk_iso_compliance/i18n/tk_iso_compliance.pot tk_iso_compliance/i18n de fr es ar
# Gate 4: each add-on alone with its Odoo app, its tests, a clean uninstall; then everything together (logs in $S)
S=/tmp/iso_isolation_logs bash dev-apps/iso_compliance/tools/dev/isolation.sh            # or name cases: ... isolation.sh hr website
# store page (D87: the design team owns it; kept only as a draft they may use): retake the screens, render the images
SHOTS_SCALE=2 SHOTS_DB=iso20_test python3 dev-apps/iso_compliance/tools/dev/shots.py /tmp/iso_store_shots dev-apps/iso_compliance/tools/store/shots.json
python3 dev-apps/iso_compliance/tools/store/build_store_images.py /tmp/iso_store_shots
# the spreadsheet dashboard after editing its charts
cd dev-apps/iso_compliance && python3 tools/build_spreadsheet_dashboards.py
```

The test DB `iso20_test` (PostgreSQL 16) has demo data and every module installed. Login `admin` / `admin` (ISO Administrator). Test users exist only inside test runs.

**Environment:** PostgreSQL 16.15 (Homebrew `postgresql@16`, keg-only, service `sh.brew.postgresql@16`, data `/usr/local/var/postgresql@16`, **port 5433**) runs next to PostgreSQL 14.17 (port 5432, unchanged, used by the other projects). Use `/usr/local/opt/postgresql@16/bin/psql -p 5433` for a PostgreSQL 16 shell; `dropdb -p 5433` works with either client.

**pgvector (2026-10-23):** Odoo 20's `ai` needs the PostgreSQL `vector` extension. Homebrew's `pgvector` only builds for PostgreSQL 17 and 18, so v0.8.1 was built from source for 16: `git clone --branch v0.8.1 https://github.com/pgvector/pgvector && make PG_CONFIG=/usr/local/opt/postgresql@16/bin/pg_config OPTFLAGS='' install` (files in the `postgresql@16` keg; remove them to undo). A Homebrew upgrade of `postgresql@16` drops it: build again.

---

## Phases overview

| Phase | Scope | Gate | State |
|-------|-------|------|-------|
| Prep | Plan fixes F1–F10, Odoo 20 corrections, phases re-cut, core skeleton, this tracker; `tk_` prefix and TechKhedut layout | — | ✅ Done 2026-10-22 |
| 0 Foundation | Permits, mixins, sealed trail, triggers, signatures, reopen, anchors, settings | 1 | ✅ Done 2026-10-22, Gate 1 passed on PG 16 |
| 1 Standards and Plan | Editions, crosswalk, data add-ons, readiness, transition; context, parties, processes, risks, opportunities, objectives, changes, concerns | 2 | ✅ Built 2026-10-22 (Gate 2 needs a lead auditor and a pilot: Q9) |
| 2 Support | Documents and approval routes, competence, communication, calibration and OOT | — | ✅ Done 2026-10-22 |
| 3 Operate | NCR, disposition, RCA, CAPA, recurrence, complaints, suppliers and SCAR, cost of quality | — | ✅ Done 2026-10-22 |
| 4 Check, reports, portal | Audits and findings, MR, KPI engine, dashboard, PDFs, evidence pack, portal, demo, tours | 3 (9001 early access) | ✅ Done 2026-10-23 |
| 5 Scope add-ons and CE bridges | EMS, OH&S, product, sale/purchase, stock/MRP, hr, maintenance, survey, website, spreadsheet | 4 (**Release 1.0**) | — |
| 6 EE bridges, AI, offline | Quality, Helpdesk, Documents, Knowledge, Sign, ESG, Planning, Gantt, AI agents, MCP tools, offline runner | 5 | — |
| 7 Industry packs | IATF 16949, AS9100, ISO 13485, ISO 27001, ISO 22000, SPC, D&D, integrated audits | — | — |

### Definition of done (every phase)

- Fresh install of every add-on touched, once without and once with demo data (`--with-demo`); all tests green.
- No warning or error from our add-ons in the log.
- `tests/access_matrix.py` covers every new model; each new guard has a pass and a fail test; each design fix touched has its regression test.
- Static checks pass: no `fa-`, only shipped icon names, no `t-esc`, no `get_param`/`set_param`, no `env.context` read in a security decision.
- The architecture doc is updated if the design changed; this file is updated; then **stop for OK**.

---

## Phase 0 — Foundation ✅

Goal: the integrity platform every later model builds on. Closes P0-2 and P0-11; proves fixes F1–F4, F7 and F9.

- [x] 0.1 **Skeleton**: TechKhedut manifest and copyright headers, `security/groups.xml` (own app category, privileges, the 8 groups: levels share one privilege, each combinable role has its own), PDCA menu tree with `web_icon`, app icon (`icon.png`/`icon.svg`), placeholder store page (`index.html`), `IsoCommon` test base, F9 dependency tests.
- [x] 0.2 **Permits** `tools/permits.py`: `iso_permit`, `has_permit`, `iso_actor`, `current_actor`. Tests: exact-record scope, block exit, exceptions, nesting, forged context keys (`test_permits.py`); real JSON-RPC with every forged key (`test_rpc.py`).
- [x] 0.3 **Test add-on** `test_tk_iso_compliance`: `tk.iso.test.record` uses all four mixins (draft → open → closed, cancelled; closing needs a signature and a description; closed and cancelled are locked; reopen goes to open), plus a form view for the browser tour.
- [x] 0.4 **Workflow mixin** `tk.iso.workflow.mixin`: `create` forces the first status, a state-only `write` (kanban, import, offline replay, API) goes through `_iso_move`, mixed writes refused, same-status write is a no-op, guards `_iso_guard_<state>`, signature check through the `("signed", meaning)` permit, delete only in the first status, `_iso_action_move` for buttons.
- [x] 0.5 **Trail entries** `tk.iso.audit.log`: canonical JSON, `entry_hash`, `_append` (batch, no lock), actor kind and reference; **audited mixin**: create (values), write (old → new, only real changes), unlink (full snapshot); profiles minimal / standard / regulated.
- [x] 0.6 **Sealer** `tk.iso.audit.seal`: `_seal_entries`, `_seal_company` (advisory lock per company, batches of 10,000), cron every minute. Tests: chain, late-committing entry joins the next seal, two real transactions append without waiting (F4).
- [x] 0.7 **DB triggers** from `init()` on `tk_iso_audit_log`, `tk_iso_audit_seal`, `tk_iso_signature`: row UPDATE/DELETE + statement TRUNCATE; only the sealer's single `seal_id` update passes; maintenance switch `SET LOCAL tk_iso.trail_maintenance = 'on'`; FKs `ondelete='restrict'`. Tests: blocks, allowed update, triggers intact after `init()` again and after a real `-u`, user deletion refused by the FK (F3).
- [x] 0.8 **Signatures**: `tk.iso.signature.meaning` (7 data records), `tk.iso.signature` (content hash, still-valid check), `tk.iso.signature.attempt`; sign wizard with login + password (+ authenticator code when the user has it or the company requires it); lockout 3 in 15 minutes with an activity for each ISO administrator; signable mixin (Valid / Broken / Not signed). Tests: sign and close, wrong login with right password, wrong password, lockout, meaning must match the step, reason required, broken after edits and valid after re-signing (F7, F1).
- [x] 0.9 **Lock mixin and reopen**: locked statuses refuse edits and deletion except chatter, activities and declared evidence fields; status moves between locked statuses allowed; reopen through the sign wizard (meaning "reopened", reopen group, reason) to the model's reopen status.
- [x] 0.10 **Anchors and Verify Integrity**: `tk.iso.anchor` daily (email when an address is set), verify cron + "Verify Now": recomputes entries, seals, chain and anchors, reports stale unsealed entries, records the result on the company and in the trail, emails ISO administrators on failure. Tamper tests: changed entry, deleted entry, rewritten seal caught by the anchor.
- [x] 0.11 **Settings** (Settings › ISO Compliance): signature meanings, authenticator code for signers, lockout, who may reopen, field-history profile, anchor email, last check result with Verify Now / Seal Now. Every change is written to the trail. Install sets the defaults on companies that already existed.
- [x] 0.12 **Trail UI and access**: Reporting › Audit Trail and Signatures; Configuration › Settings and Integrity (Seals, Anchors, Signature Attempts, Signature Meanings); `ir.access.csv` with company restrictions; `tests/access_matrix.py` and `test_access_matrix.py` (every model must be listed; plain employees get nothing).
- [x] 0.13 **Static checks** `test_static.py`: no Font Awesome, only shipped icon names, no `t-esc`, no `get_param`/`set_param`, no `context.get("iso_…")`, no `_sql_constraints`, no `ir.model.access`/`ir.rule`, TechKhedut header on every Python file.

**Gate 1 result (2026-10-22):** fresh install on CE without demo ✅, with demo ✅, and CE + `web_enterprise` ✅: 61/61 tests each time, no warning or error from our add-ons. Upgrade (`-u`) keeps the triggers ✅. Access matrix and the F1–F4, F7, F9 regression tests are green. **PostgreSQL 16 (2026-10-22, after Phase 1):** the same three fresh installs pass 105/105 with zero warnings or errors. Gate 1 is closed.

**Carried forward:** signing a settings change that weakens a control (plan: "turning a control off is itself a signed event") is logged but not yet signed: lands with the settings polish in Phase 4 (done, D44). The verification schedule is set through the scheduled action, not a settings field. F10's statusbar test arrives with the first real model in Phase 1.

### Try it (browser)

1. `./odoo-bin -d iso20_test --addons-path=odoo/addons,addons,dev-apps/iso_compliance --http-port=8095 --db-filter='^iso20_test$'` and open http://127.0.0.1:8095 as `admin` / `admin`.
2. **ISO Compliance › Reporting › Audit Trail**: the install wrote the first settings events; filter "Not Sealed Yet" empties within a minute (the sealer runs every minute).
3. **Configuration › Settings**: change "Failed Signatures Before Lockout", save, and see the "Settings changed" entry in the trail. Press **Verify Now**: "Audit trail verified".
4. Signing (test record): open `/odoo/action-test_tk_iso_compliance.action_tk_iso_test_record/new`, create a record with a description, press **Open**, then **Close**: the sign wizard asks for the reason, login and password. Try a wrong password three times to see the lockout and the administrator activity.
5. **Configuration › Integrity › Seals / Anchors / Signature Attempts / Signature Meanings**.

## Phase 1 — Standards and Plan ✅

Closes P0-1, P0-3, P0-4, P0-5, P0-6. Proves F8.

- [x] 1.1 **Standards engine**: `tk.iso.standard`, `tk.iso.standard.edition` (one current per standard, `content_reviewed` flag), `tk.iso.clause` (padded sort key, `parent_path`, headings, own-words guidance, `licensed_text` for the customer's own copy), `tk.iso.clause.map` (crosswalk with relation rules); `tk.iso.clause.mixin` on context issues, parties, processes, policies, risks, opportunities, objectives and changes. The clause tree widget moves to Phase 4; Phase 1 uses tags limited to the editions the company runs.
- [x] 1.2 **Data add-ons** generated by `tools/build_standards_data.py` from `tools/standards_content.py`: `tk_iso_std_9001` (2015: 91 clauses, 2026: 92, crosswalk: 5.1.1 strengthened, 6.1 split into 6.1.1–6.1.3, 6.3, 7.3, 9.3.2 strengthened), `tk_iso_std_14001` (2015: 45, 2026: 47, new 6.3, 6.1.4/6.1.5 restructured), `tk_iso_std_45001` (2018 + Amd 1:2024: 56; next edition as a draft without clauses). They auto-install with the core. Audit checklist templates move to Phase 4 with the audits.
- [x] 1.3 **Company standards** (`edition_id` + `target_edition_id`, one live row per standard, F8; certificate; climate determination as a guard for "certified"), **applicability** (requirement clauses only, exclusions need a justification, owner, self-assessment), **readiness** SQL views (`tk_iso_clause_evidence` rebuilt by every clause-mixin model's `init()`; readiness = evidence + owner says "met"), Certification Readiness PDF.
- [x] 1.4 **Transition**: wizard (loads the new edition's clauses, marks a certified standard "transitioning", one assessment at a time), assessment with one line per non-"same" crosswalk row, tasks in the company's ISO project, "Complete Transition" signed ("approved") switches the edition and archives the old lines, Transition Gap Report PDF, weekly deadline reminder.
- [x] 1.5 **Context issues** (PESTLE, SWOT, climate flag), **interested parties** with needs (legal needs are always obligations), **processes** (turtle form: resources, people, methods, inputs/outputs, objectives, risks), **policies** (signed approval, revisions supersede).
- [x] 1.6 **Risk matrix** (3–5, bands that must cover every score, server-rendered heatmap with counts), **risks** (inherent and residual, level from the bands, treatment actions as project tasks, accepting a risk is signed "accepted"), **opportunities** (benefit × feasibility, reasons for defer/reject, outcome).
- [x] 1.7 **Objectives** with 6.2.2 plan lines and measurements, progress and on-target for "higher" and "lower is better".
- [x] 1.8 **Change requests** (default impact areas, approval and close signed, impacts frozen after approval, implementation tasks, verification).
- [x] 1.9 **Concerns** (speak-up): backend "Raise a Concern" (named) and public `/iso/speak-up` (anonymous, created as OdooBot, no IP), follow-up code shown once and stored hashed, reporter visible only to ISO administrators and the investigator, dialogue with the reporter, triage SLA escalation after 48 h, database-wide hourly limit.
- [x] Review reminders (`tk.iso.review.mixin`): activity to the owner a week before `review_on`.
- [x] Demo (`models/demo_data.py`, every status reached through `_iso_move`): a steel fabrication company with processes, context, parties, risks, opportunities, objectives, a change, two concerns; the ISO 9001 add-on makes it certified on 2015 and starts the transition to 2026.
- [x] Tests: standards engine, transition end to end (permit and real sign wizard), readiness, planning models, concerns, speak-up over HTTP, statusbar/transition consistency (F10), integrity of the installed standards content, demo, access matrix for all 37 models, Phase 1 browser tour.

**Gate 2 (open):** a lead auditor reviews `tools/standards_content.py` (2026 editions and crosswalks are built from the published scope of the revisions) and ticks "Content Reviewed" on each edition; a pilot customer completes a 9001:2026 gap assessment. Both need people (Q9).

### Try it (browser, Phase 1)

1. Start the server (How to run) and log in as `admin` / `admin` on `iso20_test` (demo data).
2. **Configuration › Standards We Run › ISO 9001:2015**: certified, transitioning to 2026; readiness badges and the Clauses tab (8.3.1 excluded with a reason).
3. **Overview › Transitions › TRA/…/001**: seven changed clauses; write a finding, set Done, "Create task", then Ready and Complete Transition (signature).
4. **Plan › Processes › Fabrication and welding**: the turtle. **Configuration › Risk Matrix**: the heatmap with your open risks.
5. **Plan › Risks**: accept a risk and move it to monitoring: the signature dialog asks for login and password.
6. **Overview › Speak Up Anonymously** (opens `/iso/speak-up`), send a report, keep the code, answer it from **Operate › Concerns**, then read the answer on the follow-up page.

## Phase 2 — Support ✅

Closes P0-7, P0-9.

- [x] 2.1 **Documents**: types with a no-gap number per type (`QP-PUR-004`, D24), every company gets six types and a "Standard approval" route; versions draft → review (reviewer ≠ author, signed "reviewed") → approval → approved → effective → superseded / obsolete (signed "approved"), content checksum signed, locked from approved, "what changed" required from revision 2, change request required where the type says so; **approval routes** sequential or parallel, a user or a group with a quorum, one approval line per step and version, every approval a signature, the author never approves, one person counts once, **delegation** by date range (D25); approved on or after the effective date = effective at once, otherwise the hourly cron in the company's time zone (F10); review date and reminders from the type; policy and change-request links to documents.
- [x] 2.2 **Read confirmations** for the audience (users and groups) when the type requires it, "I Have Read It", My Reading, read rate; pending ones dropped when the version is replaced (D27); **controlled copies** with "to retrieve" and an owner activity; **external documents** (issuer, edition, link; draft → effective); **retention rules** flag records past retention, legal hold, weekly activity, never delete (D23).
- [x] 2.3 **Redline compare** wizard: HTML content through Odoo's diff, PDF and text files line by line; "Attach to Change Request" posts the redline as a note (D22).
- [x] 2.4 **Competence**: catalogue (validity months), roles with people (`resource.resource`) and required levels, qualifications (expiry from validity, notices at 60/30/7 days once each), **competence matrix** SQL view (met, expiring, below level, expired, missing) and gap count per role; **training sessions** planned → held (qualifications created, effectiveness activity) → evaluated (verdict required); **auditor qualifications**.
- [x] 2.5 **Communication plan** (7.4): what, to whom, how, how often, who; "Done Today" sets the next due date; review reminders.
- [x] 2.6 **Measuring equipment**: tolerance, interval, calibration status (calibrated, due soon, overdue, never), due-date reminders; **calibrations** with as-found / as-left error, tolerance at the time, result, external laboratory and certificate; **out-of-tolerance assessment** for the period of use since the previous calibration (D26), decided with a "verified" signature; equipment returns to service only after the decision and with the last calibration within tolerance. Calibration Log PDF.
- [x] Reports: Controlled Print (with the signatures), Document Change History, Calibration Log.
- [x] Demo: seven documents (two revisions of the manual, a procedure revision waiting for approval, controlled copies with one to retrieve, a draft linked to the demo change request, two external documents), competence matrix with every status, three trainings (evaluated, held, planned), four communication lines, five instruments (one due soon, one out of tolerance with an open assessment, one found out of tolerance at the lab and decided). Demo signatures say "Demo data (no identity check)" (D21). The ISO 9001 demo links them to clauses 7.1.5, 7.2, 7.5, 8.4, 8.5.1, 8.6.
- [x] Tests: documents (numbering, full lifecycle, review rules, author never approves, sequential route with quorum and delegation, parallel route, sent back, change request required, effective date by time zone, read confirmations, external, obsolete signed, controlled copies, HTML/text/PDF redline, access), document settings (route steps, delegations, retention, communication), competence (status, matrix, expiry notices, training, auditor), equipment (results and due dates, external certificate, OOT flow, left out of tolerance, found at the lab, due reminder), demo, access matrix for all 58 models, static rule for empty `t-out` cells, Phase 2 browser tour (review and approve with two typed signatures, competence matrix, new instrument).

**Phase 2 result (2026-10-22):** fresh install on PostgreSQL 16 without demo ✅, with demo ✅ (demo tests ran), and CE + `web_enterprise` ✅: 184 tests each time (150 core, 34 test add-on), 0 failed, zero warnings or errors in the log. Screens and the three new PDFs checked in a browser; fixed from that check: redline direction, empty report cells shifting rows (all reports), "File: false" on versions without a file, truncated column titles.

**Carried forward:** retention disposal (archive, deletion request with two approvals and a tombstone) to Phase 4 with the evidence pack (D23); read quizzes with the survey bridge; structured OOT links to checks, lots and MOs, and NCRs from an OOT assessment, in Phase 3 and the bridges.

### Try it (browser, Phase 2)

1. Start the server (How to run) and log in as `admin` / `admin` on `iso20_test` (demo data).
2. **Support › Documents › QP-PUR-001**: revision 2 waits for your approval (you also have the activity). Press **Approve**: the signature asks for login and password. Its effective date is next week, so it stays "Approved" until then.
3. **Support › Documents › WI-PRD-001**: Controlled Copies shows copy 2 to retrieve; open the effective version and press **Compare** for the redline, **I Have Read It**, **Print**.
4. **Support › My Reading**: what you still have to read.
5. **Support › Competence › Competence Matrix**: met, expiring, below level, expired and missing; **Training Sessions › Visual weld inspection refresher**: evaluate it.
6. **Support › Equipment and Calibration › PG-001**: out of tolerance; the assessment is open, so **Return to Service** refuses. Decide the assessment (signature), then return it. **Calibration Log** prints the history.

## Phase 3 — Operate ✅

Closes the core part of P0-8 (the stock moves and lot impact come with the stock bridge in Phase 5).

- [x] 3.1 **Nonconformities**: raised → contained (containment written, then verified by someone) → investigating → action → verifying → closed (signed "closed"), cancelled; reopen to "action". Source, type, severity, item reference and description, quantity and unit, a reference to any record, links to the complaint, concern or out-of-tolerance assessment it came from. Minor NCRs may skip the root cause analysis with a written reason; major, critical and repeat ones need a concluded analysis (D34). Close needs every action effective, every disposition done and the cost entered or waived. "Raise Nonconformity" on complaints, concerns and out-of-tolerance assessments. **Dispositions** (use as is, rework, repair, regrade, scrap, return, concession): approval signed, concession needs the customer's reference, rework and repair need re-verification; execution recorded after approval (D37).
- [x] 3.2 **Root cause analysis**: 5 Whys, fishbone (6M), 8D (D5–D8) and is/is-not; root causes must be verified; cause category feeds repeat detection; lines lock with the analysis (D36). Widgets `tk_iso_five_whys` and `tk_iso_fishbone` (Owl 3): add answers and causes, mark verified and root cause, edit evidence, remove (D41).
- [x] 3.3 **Corrective actions**: correction, corrective action, improvement, risk action; owner, due date, project tasks in the ISO project; effectiveness criterion, check date (company day), measured value against a target (at most / at least) or a judged result; effective is signed "verified"; not effective keeps the check as an iteration and is planned again with a new check date. Daily reminder when the check date comes. Actions on risks and opportunities.
- [x] 3.4 **Repeat detection**: same item reference, same process and type, same supplier or customer, or the same root cause category in the same process within the window (Settings, 180 days): linked to the latest earlier NCR, severity raised one level once, a trail event "Repeat detected" (D33).
- [x] 3.5 **Complaints**: deadlines from Settings (acknowledge within 24 h, answer within 10 days), acknowledgment and answer emailed to the customer, a late acknowledgment recorded once in the trail with an activity for the managers (never blocked) (D38), justified complaints need an NCR or action and their cost before closing (signed). **Suppliers**: approved supplier list (one per supplier and company; approving, also with conditions, is signed; probation and disqualification need a reason; re-evaluation reminder), certificates with expiry notices at 60/30/7 days (activity and email to the supplier), weighted evaluations with grades A–D (low score suggests probation) (D40), **SCARs** emailed to the supplier, answer recorded, sent back with a reason or accepted (signed "approved"), closed when the effectiveness is verified (signed "verified"), overdue reminder (D39). Supplier status, complaints and NCRs on the contact form.
- [x] 3.6 **Cost of quality**: entries by category (prevention, appraisal, internal and external failure), on a record or on their own; totals on NCRs, complaints, SCARs and actions; Reporting › Cost of Quality (pivot, graph) and Nonconformity Analysis; visible to managers and top management only (D35).
- [x] Reports: Nonconformity Report (with dispositions, root cause, actions, cost, signatures), Corrective Action Report (8D layout when the analysis is an 8D), Root Cause Analysis, Supplier Scorecard.
- [x] Demo: the hold-tag story (cracked welds, 12 frames on hold, 8 reworked and 4 scrapped with signed decisions, fishbone and 5 Whys concluded on "no preheat", the correction verified effective, the preheat action waiting for its check, costs), its repeat flagged automatically, a supplier NCR with an overdue SCAR, a risk action, a complaint answered and closed and one acknowledged late, four suppliers (approved with an expiring certificate, conditional, on probation, being evaluated), an NCR raised from the open out-of-tolerance assessment. The ISO 9001 demo links them to clauses 8.2.1, 8.4, 8.7.1, 9.1.2, 10.2.
- [x] Tests: nonconformity workflow and guards, dispositions, reader raises own NCRs, raising from concerns and out-of-tolerance assessments, repeat detection (keys, window, cause found later, escalation once), root cause analysis per method and locking, actions (planning rules, tasks, check date and target, iterations, corrections, risks and opportunities), complaints (deadlines, emails, closing), suppliers (signed approval, uniqueness, conditions, reminders, certificates, evaluations, access), SCARs, cost of quality, demo, access matrix (70 models), reopen-is-signed rule, Phase 3 browser tour driving both widgets.

**Phase 3 result (2026-10-22):** fresh install on PostgreSQL 16 without demo ✅, with demo ✅ (demo tests and the widget tour ran), and CE + `web_enterprise` ✅: 237 tests each time (202 core, 35 test add-on), 0 failed, zero warnings or errors in the log. Screens and the four new PDFs checked in a browser; fixed from that check: the analysis's "For" field across models (crashed the form), repeat banner layout, disposition columns, fishbone lines, an empty "Measured" before the check, "false" for an empty certificate file, empty signature tables in reports.

**Fixed on the way (earlier phases):** objectives, concerns, opportunities and training sessions showed a Reopen button that could not work (they were not signable); every reopenable model is now signable and a test enforces it (D29). Signed steps check their rules before asking for the password (D30). The trail read audited values as the acting user and failed on restricted fields; it reads them with sudo (D31). Clause links stay editable on locked records (D32). ISO users could not create or close the project tasks of their actions; ISO User now implies Project User (D28).

**Carried forward:** supplier portal answers to SCARs and portal complaints (Phase 4, F5); KPI-linked effectiveness and management-review actions (Phase 4); product, lot, stock moves and execution of dispositions (Phase 5 bridges); quality checks as a supplier score source (Quality bridge); fault tree and sub-causes; Hoot unit tests for the widgets (the tour covers them).

### Try it (browser, Phase 3)

1. Start the server (How to run) and log in as `admin` / `admin` on `iso20_test` (demo data).
2. **Operate › Nonconformities › NCR/…/0001**: contained, dispositions signed, root cause concluded, one action verified effective, the preheat action waiting for its check. **Print** the report.
3. **NCR/…/0002**: flagged as a repeat, severity raised. Contain it, verify, investigate, open the **Root Cause Analysis** and try the 5 Whys and fishbone widgets.
4. **Operate › Corrective Actions › Preheat plates**: the effectiveness plan; **Operate › Suppliers › Corrective Action Requests**: the overdue SCAR, record the answer, accept it (signature).
5. **Operate › Complaints**: the late one is red; acknowledge it and see the email in the chatter.
6. **Operate › Suppliers › Approved Suppliers**: statuses, certificates, **Scorecard**; open the supplier contact to see the ISO buttons.
7. **Reporting › Cost of Quality** and **Nonconformity Analysis**.

## Phase 4 — Check, reports, portal ✅

Proves F5, F6. Ends with the 9001 early-access build.

- [x] 4.1 **Audits**: checklists per edition shipped by the standards add-ons (66 questions for 9001:2026; companies copy and adapt them), audit programmes (risk-based proposals: months between audits by the process's highest open risk, halved after three NCRs in a year; monthly job), audits draft → planned (scope, date, lead auditor; ISO 19011 independence: nobody audits a process they own; first-party auditors need a valid qualification) → in progress (opening meeting, checklist loaded, limited to the criteria clauses) → reporting (every line scored) → closed (each nonconformity finding has its NCR, conclusion and closing meeting written, the lead auditor signs "approved"); the team is fixed once the audit starts; lines and findings freeze with the audit (D51). **Audit runner**: Run Audit opens the open questions as large touch cards (Compliant, Nonconformity, Observation, N/A); a nonconformity or observation opens a finding; Raise NCR files it in the register with its clause, process and evidence (D57).
- [x] 4.2 **Management review**: scheduling (chair, meeting date) takes a KPI snapshot and prepares the 13 inputs of 9.3.2 (2015 and 2026, plus quality culture) from the system's records; inputs can be refreshed until the meeting; held needs every input discussed; closing needs the conclusion, an owner and due date for every decision (improvement, system change, resource need) and the chair's signature. Decisions become an action (with `mr_id`), a change request or a project task, also after signing; the next review starts from the open decisions of the previous one (D52).
- [x] 4.3 **KPI engine (F6)**: KPIs count, sum, average or give the share of records meeting a condition, over a month, quarter or year, on a model of the company's allowlist; only ISO managers define them, any change of the definition clears the approval, approval only through the button (a permit, not the context); evaluated as the viewing user on screen, as the approving manager for snapshots and objectives (D42, D43). Eight starting KPIs per company (to approve). Objectives measured by an approved KPI once per finished period (daily job); actions measure their effectiveness KPI on demand. **Snapshots** append-only (database trigger) with a content hash; one scheduled snapshot per company and month (monthly job), on demand from Snapshot Now (D45). Weekly digest email to the ISO managers.
- [x] 4.4 **Dashboard** (Owl 3, one RPC): nonconformities with a 12-month trend, actions, complaints, audits, my documents, measuring equipment, competence, cost of quality (managers and top management only), KPIs, clickable risk heatmap, readiness and transition progress per standard, month / quarter / year; every figure opens its records; computed as the viewer and cached per database, user, companies and period for five minutes; a snapshot or a setup action clears the cache (D46). Onboarding checklist for ISO managers (standards, scope, owners, processes with a one-click process template, documents, first audit programme) that disappears when complete.
- [x] 4.5 **PDFs**: audit plan, audit report, management review minutes, risk register (with the heatmap as SVG), competence matrix, trail extract (plus the Phase 1–3 reports). **Evidence pack**: wizard → background job (`tk.iso.job`, cron trigger) → zip with the readiness report, a PDF (or JSON) per record linked to each clause, their attachments, the trail of those records, the KPI snapshots of the period and a manifest (SHA-256 of every file, signature status, trail chain head and last anchor); the export is a trail event with the manifest hash (D47). **Disposal** of records past retention: request (frozen once submitted) → two ISO administrators other than the requester sign → archive or delete; deletion keeps the record's last values in the sealed trail; legal hold stops it at any point; integrity records can never fall under a retention rule (D49). **Signed settings changes**: Settings applies a stricter control at once and turns a weaker one (fewer signature meanings, no authenticator code, laxer lockout, lower field history, no anchor email, another reopen group, a wider KPI allowlist) into a change an ISO administrator must sign; a direct write that weakens a control is refused (D44). **Import Documents**: zip with `documents.csv` (file, title, type prefix, process code) → controlled documents with a first draft version.
- [x] 4.6 **Portal (F5)**: cards and counters (`portal.entry`); customers file complaints with files, follow them, accept the answer or ask us to look again and rate the handling; suppliers answer SCARs with files, upload renewed certificates (stored unverified, activity for the buyer) and see their evaluations. Portal users read their own records only; every write goes through a controller writing a fixed list of fields under sudo with the portal actor in the trail; uploads checked (10 MB, PDF, images, text and Office only) (D50). **Evidence shares** for external auditors: secret link shown once and stored as a hash, valid 1–90 days, revocable, read-only pages of the standard's readiness and in-scope records (PDF) plus the pack; every view is a trail event with the visitor's IP (D48).
- [x] 4.7 **Demo** (through `_iso_move` and demo signatures): all KPIs approved and last month's snapshot, a risk-based audit programme (activated by the 9001 demo, which proposes the audits that fall due), a closed process audit of fabrication with a nonconformity raised as an NCR and an observation, a planned audit of sales, a signed management review whose decisions became an action and a task, the next review prepared from it, an evidence share for the certification body; 9001 clause links 9.2.1, 9.2.2, 9.3.x. **Tours**: 8 in total, 3 new (audit runner to NCR, dashboard and management review, customer and supplier portal), all passing.
- [x] Locked records show read-only forms in every model (the lock mixin adds `readonly="is_locked"` to editable fields), instead of refusing the edit only when saved (D53).
- [x] Tests: audits (planning guards, independence, qualification, checklist and runner, findings and NCRs, signed close, frozen lines), programme proposals, management review (inputs, snapshot, guards, signed minutes, follow-ups), KPIs and F6 (manager-only definitions, approval by permit, allowlist, measures, evaluated as the viewer and as the approver), snapshots (permit, database trigger, one scheduled per month, monthly job), objective measurements, dashboard (every role, per-user numbers, cache, onboarding, digest), evidence pack (contents, manifest hashes, trail export, period and clause filters, failed job), evidence shares (hash only, expiry, revoke, scope, logged views; HTTP), disposal (two other administrators, legal hold, tombstones, frozen request), signed settings changes, document import, portal (read-only rows, JSON-RPC refused, own records only, complaint filing and reaction, unsafe files, SCAR answer, certificate upload; HTTP), locked forms read-only, Owl 3 `t-call` static rule, demo, access matrix (every Phase 4 model), 3 new browser tours.

- [x] **Translations** (D54): Arabic, Spanish, French and German `i18n/*.po` for the core add-on, 2425 strings each, plus the `.pot`. Translated with a fixed ISO glossary (`tools/i18n/GLOSSARY.md`), checked by `tools/i18n/build_po.py` (placeholders, markup, edge whitespace: 0 rejected), loaded into a database without a warning. The starting KPIs and document types made by code at install get their names in every installed language, also for a language added later, unless the customer translated them (D58). Dashboard figures are an Owl component so their labels are exported (D59).

**Phase 4 result (2026-10-23):** fresh install on PostgreSQL 16 without demo ✅, with demo ✅ (demo tests and the 8 tours ran), and CE + `web_enterprise` ✅: 315 tests each time (277 core, 38 test add-on), 0 failed, zero warnings or errors in the log. The four languages load without a warning; screens checked in a browser in English, German and Arabic (dashboard, audit, management review, KPI, evidence share, settings, the customer and supplier portal pages and the auditor's share page).

**Fixed on the way:** `sha256_hex` hashed text only (the evidence pack hashes file bytes); the dashboard figures rendered nothing (Owl 3 `t-call` bodies no longer set variables: values are passed as attributes, and a static rule now catches it); ISO managers could not evaluate KPIs or open retention rules' due records (`ir.model.fields` is for administrators: definitions are read with sudo); a customer's "not accepted" on a complaint without an owner failed with an error and was lost; a closed audit's checklist lines and a signed review's inputs and decisions could still be created or edited; disposal approvals could be given on a list that changed afterwards; portal complaints reached nobody; the complaints card only appeared after a first complaint; the dashboard cache was shared between databases served by one process, and between languages; default KPIs were owned by OdooBot; the dashboard figure labels were never exported for translation (a `t-call` attribute, now a component); a Settings field showed the generated label "Tk Iso Pending Change" (a test now checks every field has a label).

**Carried forward:** clause tree widget for `clause_ids` and a heatmap field widget on the risk form (Phase 5); supplier document requests and quality-manual acknowledgement on the portal; translations of the standards add-ons' clause titles and guidance, and a native-speaker review of the four core translations before Release 1.0 (D54; the translators flagged a few shared words, e.g. "Reporting" is both a menu and an audit status); right-to-left layout for Arabic needs `rtlcss` on the server (`npm install -g rtlcss`), not installed on this Mac; Hoot unit tests for the widgets (tours cover them); the pilot of Gate 3.

**Gate 3:** a pilot runs audit → NCR → CAPA → management review in the app and prepares a surveillance audit from it.

### Try it (browser, Phase 4)

1. Start the server (How to run) and log in as `admin` / `admin` on `iso20_test` (demo data).
2. **Overview › Dashboard**: switch Month / Quarter / Year, click any figure or heatmap cell to open the records behind it.
3. **Check › Audits › AUD/…/001** (closed, signed by the lead auditor): checklist, findings, the NCR raised from the nonconformity; **Audit Report** PDF. **AUD/…/002** (planned): add questions, record the opening meeting, **Start**, then **Run Audit** and score the cards.
4. **Check › Management Reviews › MR/…/01**: inputs prepared from the data, the KPI snapshot, decisions with their action and task, **Minutes** PDF. **MR/…/02**: the open decisions of MR/01 in its first input.
5. **Check › KPIs**: approve, change a condition (the approval clears), **Records This Period**; **Snapshot KPIs Now**.
6. **Configuration › Standards › ISO 9001**: **Evidence Pack** (download from the job when done) and **Share with Auditor** (copy the link, open it in a private window).
7. **Settings › ISO Compliance**: untick a signature meaning and save: the change waits for an administrator's signature (**Integrity › Signed Settings Changes**).
8. Portal: log in as `portal` / `portal`, **My Complaints** › New Complaint.

## Phase 5 — Scope add-ons and Community bridges → Release 1.0 ✅ (2026-10-23)

Closes P0-10 and the stock part of P0-8. Every add-on: TechKhedut manifest, `20.0.1.0`, OPL-1, free (D15, D70), own tests and access matrix rows, translated (de, fr, es, ar).

- [x] **Phase 4 leftovers**: CAPA ageing report (`tk.iso.capa.ageing`, SQL view: stage, age bucket, days open, days overdue); Reporting menu with CAPA Ageing, Supplier Scorecards (pivot and graph) and the Training Matrix; "Add evidence or a photo" on the audit runner cards.
- [x] 5.1 **`tk_iso_compliance_ehs`** (shared by EMS and OH&S, D60): compliance obligations (OBL/: law, permit, customer or other requirement, evaluation interval, permit expiry warning 60 days, reminders) with evaluations (CEV/, signed "verified"; a non-compliant result needs an NCR, raised with source "compliance"); emergency plans (EMP/, signed "approved", next drill date, drill reminders) and drills or real events (DRL/; one that did not work needs lessons and a corrective action). **`tk_iso_compliance_ems`**: environmental aspects and impacts (ASP/: activity, life cycle stage, condition normal / abnormal / emergency, severity × frequency against the company threshold (default 12), also significant when tied to a compliance obligation or an interested party's concern, an emergency condition needs a plan), aspects register PDF, Settings › Environment.
- [x] 5.2 **`tk_iso_compliance_ohs`**: hazards (HAZ/: task routine or not, who is exposed, the company risk matrix before and with controls, controls along the hierarchy (elimination → PPE) with owners and dates; a high or critical risk controlled only by the lower levels needs a written justification), incidents (INC/: kind from near miss to fatality, people involved, reported → investigating → actions → closed signed "closed"; a serious incident needs a concluded root cause analysis, a reportable one the date and reference of the report to the authority; an open NCR blocks closing; raise an NCR with source "incident"), consultation and participation (CON/, non-managerial workers required). People are `resource.resource`, no `hr` dependency (D61).
- [x] 5.3 **`tk_iso_compliance_product`**: product on NCR (fills item reference, description and unit), disposition and complaint (copied to the NCR raised from it); product categories as supplier-approval scope; NCR and complaint buttons on products. **`tk_iso_compliance_sale_purchase`**: register a complaint from a confirmed sales order, NCRs and complaints per order; supplier approval status on purchase orders, a warning or a block on confirm per company setting (off / warn / block, default warn, D62), raise an NCR from a purchase order; supplier evaluation takes the delivery score from Odoo's on-time rate. **`tk_iso_compliance_stock_mrp`**: lot on NCR, disposition and complaint; Quarantine moves the affected quantity to the warehouse's quarantine location (created on demand); an approved disposition is carried out in Inventory: scrap through Odoo 20's scrap move, return to the vendor as an outgoing transfer, the others as an internal transfer back to stock (D63); raise an NCR from a transfer, a lot or a manufacturing order, with counters; lot traceability from the NCR; lots affected by an out-of-tolerance finding.
- [x] 5.4 **`tk_iso_compliance_hr`**: job positions on ISO roles ("Add Their Employees"); a competence can follow an Odoo skill, and qualifications follow the employees' skill levels daily (D64); qualifications and competence gaps on the employee form. **`tk_iso_compliance_maintenance`**: measuring equipment linked to maintenance equipment and a team; a preventive request is created before a calibration falls due (lead days in Settings, one open request at a time, D65); "Record Calibration" from the request. **`tk_iso_compliance_survey`**: a satisfaction survey goes to the customer when a complaint is closed, its score shows on the complaint; an anonymous quality culture survey; both scores are KPIs (D66). **`tk_iso_compliance_website`**: public "Report a Problem" form (honeypot, 30 per hour per company, checked uploads, a partner found by email or created, an activity for an ISO manager, D67) and the speak-up pages in the website layout, both in the website menu. **`tk_iso_compliance_spreadsheet`**: "ISO Quality" dashboard in a "Quality" section of Dashboards: nonconformities by month and open ones by severity, CAPAs by status, complaints by month, audit findings by grade, cost of quality by category, one Period filter (this year); managers and top management only (D68). **Widgets** (carried from Phase 4, D56, D72): `tk_iso_risk_matrix` on the risk form (before and after treatment) and the hazard form: click a cell to set likelihood and impact, the score and level in text in every cell; `tk_iso_clause_tree` on every Clauses tab: linked clauses grouped by edition, a picker of the editions the company runs, searchable by number or title, headings not linkable, badges "New in 2026" / "Changed in 2026" from the crosswalk.
- [x] 5.5 **Install isolation** (`tools/dev/isolation.sh`, Gate 4): each add-on with only its Odoo app, without demo, its own tests, then uninstalled with a check that its tables, columns, relation tables and xml ids are gone (`tools/dev/uninstall_check.py`); everything together with demo, all tests, then every add-on and the core uninstalled. **Result (2026-10-23):** every case green. The core alone installs and uninstalls with nothing left (90 tables, 26 columns on Odoo's tables, 50 relation tables). Each add-on with only its Odoo app, its tests, then uninstalled: product 5 tests, sales and purchase 9, inventory and manufacturing 8, HR 5, maintenance 4, surveys 5, website 6, dashboards 7, EHS 13, EMS 20, OH&S 22: zero warnings at install and at uninstall, no table, column, relation table or xml id left. Everything together with demo: 413 tests; it found two problems, both fixed: the auditor's evidence page failed once Website was installed (D74; the website add-on now runs the share tests too), and a KPI test expected only the core's starting KPIs. The add-ons then uninstall from that database with zero warnings; uninstalling the core itself logs Odoo's failed-delete messages for records still referenced by evidence (D75), and ends clean.
- [x] 5.6 **Store page** (D70): 13 designed images (`static/description/img/1.webp`–`13.webp`, 2000 px wide, TechKhedut style, real screens of the demo database) and the banner (`banner.png`, 1760 × 880), rendered from `tools/store/store.html` by `tools/store/build_store_images.py` with the screens of `tools/store/shots.json` (retake them with `tools/dev/shots.py`, `SHOTS_SCALE=2`); `index.html` lists the images; `images` and `price` (USD 499, the core only) in the manifest; the standards add-ons got the app icon.
- [x] **Translations**: every add-on and the standards add-ons' clause titles, guidance and checklist questions in Arabic, Spanish, French and German (D71): 805 new strings (491 app, 302 standards, 14 widgets) through `tools/i18n` with the glossary extended for ISO 14001 / 45001 terms; `build_po.py` builds every add-on's `.po` from one shared index: 0 missing, 0 rejected; the four languages load without a warning.
- [x] Tests: every add-on has its access matrix test and its own tests (EHS 13, EMS 20 with EHS, OH&S 22 with EHS, product 5, sales and purchase 9, inventory and manufacturing 8, HR 5, maintenance 4, surveys 5, website 8 incl. HTTP and the evidence share pages under Website, dashboards 7), plus core tests for the grid and clause tree data, signed values shown as labels, scores averaged, the icon rule, and a browser tour of both widgets.

**Phase 5 result (2026-10-23):** Gate on PostgreSQL 16, three fresh installs: the core without demo (320 tests: 281 core, 39 test add-on), every add-on with demo (`iso20_test`) and every add-on with `web_enterprise` (410 tests each: 281 core, 39 test add-on, 90 in the add-ons, the 9 browser tours included): 0 failed, 0 errors, zero warnings in every log. Gate 4 (isolation, uninstall) green: see 5.5.

**Fixed on the way:** the supplier scorecard pivot added scores up (scores, ratings and rates now average; a test checks every such field, D69); the signature dialog showed selection keys ("at_most") and a dash for a real zero (a zero-defect target); the dashboard section of the spreadsheet add-on survived its uninstall (uninstall hook); icons written as `oi-name` classes showed nothing (static rule); the spreadsheet charts were empty for the current month with Odoo's "last 12 months"; the browser tours failed before their first step on this Mac (Chrome's Keychain read, `tools/dev/chrome_mock_keychain.sh`), and the dashboard tour raced two copies of the dashboard.

**Carried forward:** a native-speaker review of all translations before publishing (D54; shared words noted by the translators: "Control" is both the EMS aspect's "we control / we can influence" and an OH&S control; "Done" is a status and the picker's button; French "Contractors"); right-to-left layout for Arabic needs `rtlcss` on the server; Hoot unit tests for the widgets (tours cover them); supplier document requests and quality-manual acknowledgement on the portal; the pilot of Gate 3; publishing Release 1.0 on the store (needs your account).

**Gate 4:** every bridge installs alone with its target and uninstalls cleanly; Release 1.0 published.

### Try it (browser, Phase 5)

1. Log in as `admin` / `admin` on `iso20_test` (demo data, every add-on installed).
2. **Plan › Risks › RSK/…/0001**, Assessment tab: click a cell of either heatmap; **Clauses** tab: **Link Clauses**, search "6.1", tick a clause.
3. **EHS**: Environmental Aspects (significance, register PDF), Compliance Obligations › Evaluate, Emergency Plans and Drills, Hazards (Risk Matrix tab), Incidents (close one: signature), Consultations.
4. **Inventory**: a receipt › **Raise NCR**; on the NCR: Quarantine, Dispositions › **In Inventory** after approval. **Purchase**: confirm an order for a disqualified supplier (warning, or blocked with the setting).
5. **Dashboards › Quality › ISO Quality**. Website: **Report a Problem** in the menu.
6. Switch your language to Deutsch, Français, Español or العربية: clause titles and the add-ons are translated.

## Phase 6 — Enterprise bridges, AI, offline ✅ (2026-10-26, waiting for OK)

Every add-on: TechKhedut manifest, `20.0.1.0`, OPL-1, free (D70), auto-installs with its Enterprise app (except AI,
opt-in), own tests, translated; checked with `ent_20` in the isolation runs.

- [x] 6.0 Split `tk_iso_compliance_stock_mrp` into `tk_iso_compliance_stock` (product bridge + Inventory: lots,
  quarantine, dispositions, transfer and lot NCRs, traceability, OOT lots) and `tk_iso_compliance_mrp` (stock bridge +
  Manufacturing: NCRs from manufacturing orders) (D76).
- [x] 6.1 `tk_iso_compliance_quality` (stock bridge + `quality_control`): Raise NCR from a failed quality check or a
  quality alert (one each) with product, lots, failed quantity, vendor, failure location and the measure against its
  tolerance; supplier evaluation takes the quality score from Odoo's 12-month vendor quality rate; control points list
  the measuring equipment they need, and a check cannot be passed or failed with equipment out of service or past its
  calibration (D77).
- [x] 6.2 `tk_iso_compliance_helpdesk`: "Escalate to Complaint" on tickets (customer, subject, text and files of the
  ticket; an ISO manager gets an activity); every agent sees the complaint's reference and status on the ticket; the
  ticket is told when the complaint is answered and closed (D78).
- [x] 6.3 `tk_iso_compliance_documents`: an "ISO Documents" folder per company, a folder per document type; an
  effective version is filed there (its file, or its print), read-only, tagged Effective; superseded and obsolete
  versions are re-tagged; the files are company-owned (D79).
- [x] 6.4 `tk_iso_compliance_knowledge`: an "ISO Procedures" article per company; one locked, read-only article per
  internal document of a published type, showing the effective revision with a link back; archived when withdrawn
  (D80).
- [x] 6.5 `tk_iso_compliance_sign`: approve document versions with Odoo Sign (named approvers, route order, one
  signature field each); each completed signature becomes the approver's ISO "approved" signature (method Odoo Sign, or
  qualified with itsme), hashed and in the trail; the signed PDF and certificate of completion stay on the version;
  a company requiring authenticator codes accepts only qualified signatures (D81). Found on the way, fixed in the core:
  a reader named on a route (top management approving the quality manual) could neither read the version in approval
  nor record the approval; approvers now read the versions they approve, and the approval is recorded after the
  step check (`test_a_reader_named_on_the_route_approves`).
- [x] 6.6 `tk_iso_compliance_esg` (`esg`, accounting databases only): carbon emissions by scope as KPIs (t CO2e per
  month from Odoo's carbon emission report) (D82).
- [x] 6.7 `tk_iso_compliance_planning`: audit team members and calibrations planned as draft Planning shifts that a
  planning manager publishes (D83).
- [x] 6.8 `tk_iso_compliance_gantt` (`web_gantt`): Gantt views of audits (by programme and lead auditor) and of
  calibrations due (D83); pills coloured by status (planned, in progress or reporting, closed). Fixed 2026-10-26: a
  copied audit kept the original's Gantt dates (the writable computed dates were copied; now `copy=False`), and an
  audit drawn in the chart got no days (create now maps the drawn dates like write).
- [x] 6.9 `tk_iso_compliance_ai` (opt-in, `ai` + `ai_agentic`): the eight agents of the plan (NCR triage, RCA coach,
  checklist builder, document reviewer, complaint responder, MR drafter, transition analyst, evidence finder), their
  skills and tools; agents only make suggestions a person accepts or rejects (accepting runs as that person through
  the usual guards); tools run as the user with the agent recorded as actor in the trail; read-only MCP tools
  (readiness, open NCRs and CAPAs, documents due, next audits) for ISO readers; requests per agent logged, with a
  monthly budget per agent in Settings (D84, D85).
- [x] 6.10 Offline audit runner (2026-10-26): `tools/dev/offline_check.py` (phone-sized headless Chrome, network cut)
  scores a line and writes its evidence note offline; both reach the server on reconnect (RESULT OK). Found: Odoo 20
  disables the status bar offline too (plain buttons), so the score uses `tk_iso_score_statusbar`, the status bar
  with its buttons tagged available offline (`test_audit_runner_scores_offline`). Photos and files cannot be added
  offline (Odoo needs the server to store a file): add them once back online. Audit lines are now named
  "4.1 · question…" (the breadcrumb showed `tk.iso.audit.line,5`). Run it before each release (D86).
- [x] 6.11 Isolation, translations, Gate (2026-10-26), after 6.12. Isolation: 20 cases (core, 9 Community and 8 Enterprise connections, AI, everything together), all tests pass, every uninstall clean; the full uninstall logs D75's failed deletes only. Translations: parts 9–12, every string of every add-on in de/fr/es/ar except the 10 AI tool descriptions (English on purpose). Gate: see Quick status. Fixed on the way: duplicate Settings labels ("... Connection"), tours typing on macOS with Odoo AI (`typeOver`), test ports moved to 8391/8392, the feature groups left at uninstall. (Store page: the design team's, D87.)

- [x] 6.12 Three products (D88, 2026-10-26): the standards data (ISO 9001, 14001, 45001), EHS, Environment and OH&S
  merged into `tk_iso_compliance` (25 modules to 19); Environment and OH&S are switches in Settings (feature groups
  `group_iso_ems`, `group_iso_ohs` that show the menus; access stays with the ISO roles; the demo switches both on);
  Settings lists every connection (`module_*` fields: ticking one installs the Odoo app and the connection) and names
  the connections whose module is not on the server. Merged core, fresh install with demo: 253 tests, 0 warnings.
  `tools/build_standards_data.py` writes into `tk_iso_compliance/data/standards/`. Backup of the old layout:
  `dev-apps/iso_compliance_backup_2026-10-26`.

**Gate 5:** pack demand confirmed from store data (needs the store listing, so after Release 1.0 is published).

### User manual (2026-10-26, at the user's request before Phase 7)

`docs/manual/`: `ISO_Compliance_User_Manual.md` (source of truth) → `.docx` (31 chapters, 224 figure placeholders, about
151,000 words) and `Screenshot_Checklist.xlsx`, built with the house toolchain (README there). Written from the code by
chapter; Chapter 29 holds all 326 user-facing messages; Chapter 31 Appendix C is a 70-step manual test plan. Screenshots
not taken yet (placeholders). Writing it surfaced 110 possible defects: `docs/manual_review_findings.md` (2 verified,
1 fixed); to be verified and fixed in a batch, then the manual updated.

### Redesign (started 2026-11-23)

Owner: "start redesign phase where required". Screens scanned, 18 before screenshots taken, demo of 12 screens + theme
published (https://claude.ai/artifact/CCeASeZ24iwyy1K9CpssAo). Plan, steps R1–R14 and what stays as it is:
`docs/redesign_plan.md`.

Owner: **"OK integrate these 7, keep Azure also 2,3,5,8"**. Built 2026-11-23 (backup before:
`dev-apps/iso_compliance_backup_2026-11-23_redesign`), fresh install only, no version bump:
- Theme: six house palettes + Custom in Settings ▸ Look (Azure default), readability line, Soft Motion. Colours the
  ISO screens and the portal/public pages only; Odoo's top bar and menus keep theirs; status colours never change.
- Dashboard: Needs attention, Coming up (90 days), My work, NCR trend by severity, readiness ring with the next
  certification audit, KPI history (6 periods).
- Nonconformities: board with filter tiles and cards (next step, actions bar), form header (status road, figures, cost
  for cost roles only, "Next step" box listing exactly what the next button checks).
- Risk register (matrix now/after treatment + table + card), readiness by clause (chapters, Gaps first), audit runner
  (one card per question, score buttons, evidence note; tapping the question opens the line form, so offline scoring
  works as before), document header (revision, next review, read ring, copies to retrieve, approval steps).
- Portal frame for suppliers and customers, SCAR page, Speak Up, auditor evidence page.
- Decision: the risk register and readiness screens replace those models' kanban views (Odoo has one kanban slot per
  action); opportunities, the corrective action form (R4) and management review (R9) stay as they were (owner).
- Odoo's string extractor reads a bare tuple after `_()` as text: the label lists of the dashboard and board are
  `dict(...)` entries.
- Checked 2026-11-23: Gate 269 / 299 / 329 tests and isolation (core, maintenance, website, all, ee_ai; uninstall
  clean apart from D75's known deletes). Failures found and fixed: three risk-register cells used `<td t-out>` (static
  rule), the redesign tour lacked readiness lines without demo data (it now loads the clauses). Re-run: the core and UI
  suites without demo 267/267, the changed tests on Enterprise 14/14. Translations: part 14 (177 strings, de/fr/es/ar,
  0 missing). After screenshots: `docs/screenshots/after_redesign/`. Manual 1.2.0. Dark mode checked on Enterprise
  only (Community has no dark build).
- 2026-11-24, owner: the website "Report a Problem" page was still the old plain form. Redone like Caretaker's
  public pages in the ISO portal style (hero with promises, numbered sections, drop zone, "What happens next" side card
  using the company's acknowledgement hours, thank-you card with a tick); same fields and route. Website tests 12/12,
  translations part 15. Screens `docs/screenshots/after_redesign/14_report_problem*.png`.
- 2026-11-24, owner: "the UI effect and animation is still not there". Soft motion on every ISO portal/public page
  (`iso_portal.js` softMotion + `.o_tkp_anim` in `iso_portal.scss`, like Caretaker's care_motion): parts rise in one
  after another, hover lifts, tick pop. It follows Settings ▸ Look ▸ Soft Motion (sent as `--tki-motion` in the page
  style), the visitor's "reduce motion" and the website editor. Complaint form: a section's number becomes a tick when
  filled in, the drop zone lights up while dragging and lists the files, Send shows a spinner (no double sending). The
  flood test now counts the website forms the database already had this hour.
- 2026-11-24, owner: a premium dashboard demo from the premium-dashboard skill + two reference screenshots (Monny,
  Keitoto): `docs/ui_demo/iso_dashboard_demo.html` (Template B "Branch Rail", 7 sections named after decisions,
  31 KPIs with thresholds, 18 charts each with a computed insight and a baseline, 3 exception queues, USD).
  Palette "Pine & Ember" (pine structure, ember highlights, fixed status colours; all 12 house palettes in the switcher,
  light/dark toggle). Owner: plain business font only, so Inter everywhere. HTML demo first, not integrated.
  Owner follow-ups: no computed sentences (chart findings and "In short" blocks removed); no coloured left edges
  (KPI cards show a tinted status icon top-right instead; the active menu item has no side bar).
- 2026-11-24, owner: integrate the demo as the in-app Dashboard (owner's "integrate HTML dashboard" prompt, v20,
  theme as a setting). Code only: the owner runs the upgrade (no -u by Claude). New: `controllers/dashboard.py`
  (one route `/tk_iso_compliance/dashboard/data`, runs as the viewing user, every query on the selected companies,
  each figure carries the ids it counted; connections detected at run time, never new dependencies) and
  `/tk_iso_compliance/dashboard/onboarding`; `static/src/dashboard/*` replaced (Owl 3, `rpc`, ECharts 5.5.1 from CDN);
  Settings > Look > Dashboard Colours (`tk_iso_dashboard_theme`, config parameter `tk_iso_compliance.dashboard_theme`,
  14 palettes of the design). Kept: model `tk.iso.dashboard` (weekly digest cron, onboarding, cache; its
  dashboard_data stays tested), action `action_tk_iso_dashboard` / tag `tk_iso_dashboard`, menu. Substitutes for data
  the app does not keep: readiness by chapter (no readiness history), "clauses ready" (no closed-gap history),
  standard cards without sparklines. User KPIs ("Show on Dashboard") are no longer on the dashboard (Check > KPIs).
  Tours `tk_iso_redesign_tour` and `tk_iso_phase4_review_tour` point at the new markup; not run yet.
- 2026-11-24, owner: "the menu is not organised". New menu (ids kept, only parents/names/order change; sections
  added): Dashboard (direct) · Planning (Context / Risks and Opportunities / Objectives and Changes) · Quality
  (Problems / Customers / Suppliers / Concerns and Speak Up) · Safety and Environment (Legal Compliance / Environment
  [EMS] / Health and Safety [OH&S] / Emergencies) · Resources (Documents / Competence / Equipment and Calibration /
  Communication) · Audits and Reviews (Audits / Certification / Performance / Management Review) · Reporting
  (Analysis / Evidence for Auditors / Traceability) · Configuration (Settings / Standards / Risks, Audits and
  Competence / Documents / Integrity / Artificial Intelligence). Moved: Readiness and Transitions to Audits and
  Reviews, Disposal Requests to Resources, Raise a Concern and Speak Up to Quality. `menu_tk_iso_dashboard` removed
  (the top Dashboard menu opens it). Gantt and AI add-on menus re-parented. Tours updated; manual 1.3.0 (692 menu
  paths, menu map, role tables). Translations of the new names wait for the upgrade (export needs the module installed).
- **Waiting for the owner's OK.**

### Manual testing round 1 (user's report, fixed 2026-11-23)

Backup before the fixes: `dev-apps/iso_compliance_backup_2026-11-23`.
- Errors: Complaints **Acknowledge** (Acknowledge By shared a compute with the editable Answer By; the form sends
  Answer By, so Odoo skipped both: split into two computes); supplier certificate **New**/**Add a line** (status of an
  empty Expires On); Retention Rules **New** (KeyError on an empty model).
- Empty drop-downs on new records (Calibration ▸ Equipment, Compliance Evaluation ▸ Obligation, Drill ▸ Emergency Plan,
  Supplier Evaluation and Scorecards ▸ Supplier Approval, also document versions, certificates, findings, transitions):
  the company was related to the very field that `check_company` filtered by it; the filter is dropped there.
- Screens: Risks/Opportunities tabs on context issues and changes pick existing records (New in the dialog); NCR
  Actions tab editable; aspect Controls tab lists objectives; Management Review: Schedule no longer prepares inputs
  (**Prepare Inputs** does), inputs can be added by hand; New removed where records come from elsewhere (Transitions,
  Out-of-Tolerance Assessments, Concerns, Past Retention list); search filters for Calibrations, Auditor
  Qualifications, Communication Plan; Supplier Scorecard PDF leaves out empty sections; "Task added to the ISO
  project." after Add Task (actions, review decisions, transition lines); Maintenance request **Calibrations** smart
  button; numbering also when a reference arrives empty (24 models).
- Roles (D89): every ISO form hides its workflow buttons and shows read-only fields when the user may not change the
  record (`iso_can_write` on `tk.iso.audited.mixin`, record rules included, so "own records" rights show as read-only
  forms on other people's records; print and open buttons stay). Incidents: Users edit only those they investigate,
  reported or whose process they own.
- Not reproduced: Cost of Quality for an Auditor-only user (the menu is Top Management and Manager only; the tester's
  user probably had another role); Audit ▸ Findings reference (assigned when the audit is saved).
- Databases created by the scripts now start with `claude_test_` (owner's rule): Gate `claude_test_iso20_nodemo`,
  `claude_test_iso20_demo`, `claude_test_iso20_ee`; isolation `claude_test_iso20_iso_<case>`. The old `iso20_test` and
  `iso20_ee_test` are left as they were.
- Checked 2026-11-23: Gate 256 / 286 / 316 tests and isolation (20 cases, each uninstall clean; the full uninstall
  logs only D75's failed deletes). Two tests still expected the old behaviour (the review tour now presses Prepare
  Inputs; the rights test creates its risks in the test company) and pass after the update. Translations: part 13
  (7 new strings, de/fr/es/ar); the hidden right-to-change field is labelled "Can Be Changed".

### PDF reports redesign (2026-11-24, approved design "ok")

- Demo first (artifact, three rounds: less colour, one accent, no double rule), then all 16 reports rewritten on one
  layout: `report/iso_report_layout.xml` (A4 paper formats; `report_layout` with a document control header on every
  page: logo, report, reference, revision, status, page x of y; footer "CONTROLLED COPY" or "Uncontrolled when
  printed", printed date and user, company and standards; `report_title`; `report_signoff`: electronic signatures or
  Prepared/Reviewed/Approved boxes) and `static/src/report/iso_report.scss` (neutral ink, one accent from
  `res.company._tk_iso_report_colors()`, status as words). Templates in `report/iso_report_standards.xml`,
  `iso_report_operation.xml`, `iso_report_evaluation.xml`; `report/iso_reports.xml` keeps the actions.
- Numbered sections carry their ISO clause. KPI band, key facts, tables with repeated headings, notes kept together.
- Audit Trail Extract: details in plain words (`tk.iso.audit.log._report_details()`: field labels, status names,
  "and N more"), the fingerprint on one line under them (11 pages to 5); records without a name print `#id`.
  Management Review: KPIs from the snapshot as a report table with On/Off target.
- wkhtmltopdf notes: system font stack (Lato embeds badly); QWeb values for the layout are set before the t-call;
  Odoo's reboot gives cells a solid 0px border (printed as hairlines): `border-style: none !important`.
- Renders: `docs/pdf_demo/v2/` (16 PDFs and `00_All_ISO_reports.pdf`), from `claude_iso20_view` on 8095.

### Release package (2026-11-24)

- `release/20/tk_iso_compliance_master/` like the parking bundle (D90): package module (manifest with the price,
  README with install steps and the module tables, LICENSE, icon) and `iso_addons/` with the 18 sold modules.
- `python3 tools/build_release.py` rebuilds `iso_addons/` (no tests, migrations or caches; LICENSE in each module; the
  copies lose their price) and checks data files, assets, images, licence and dependencies. Run it after every fix.
- Not in the bundle: `tk_iso_compliance_ai` (not sold), `test_tk_iso_compliance` (tests only), `tools/`, `docs/`.
- No migrations folder anywhere (fresh install). Store description pages stay with the design team.
- Final checks 2026-11-25: Gate 273 (Community, no demo) / 303 (with demo) / 333 (Enterprise) tests, 0 failed; 0
  warnings except 2 from Odoo Documents counting pages of the tests' dummy PDFs. Isolation 20 cases green, every
  install and add-on uninstall 0 warnings; the full core uninstall logs D75's failed deletes only. Fresh installs from
  the bundle alone: Community 10 modules, Enterprise 18, 0 warnings. `iso_addons/` matches the source.
- 2026-11-25: the "ISO AI Agents" switch removed from ISO Compliance Settings (the AI add-on is sold separately;
  install it from Apps). test_settings checks it stays out. Core + test add-on + AI tests 278, 0 failed (browser
  tours rerun with the Chrome wrapper: 10/10). Manual chapters 24-25 still show the switch: fix in the docs step.
- Waiting for the owner's app icon: replace `static/description/icon.png` (package, and the core's if asked), then
  rerun `tools/build_release.py`. Documentation (manual update) comes after.

### User manual 1.4.0 (2026-11-25, owner: "now start the documentation")

- `docs/manual/ISO_Compliance_User_Manual.md` 1.4.0 (backup of 1.3.0 in `docs/manual_backup_2026-11-25/`): one package
  (1.3, 4.1 install from `tk_iso_compliance_master/iso_addons`); new dashboard 19.1 + Dashboard Colours (4.11) + 15 stale
  dashboard mentions fixed; printed reports checked against the redesigned templates (E1-E21: readiness, transition,
  risk register, controlled print, change history, competence matrix, calibration log, NCR, RCA, CAPA, scorecard,
  aspects register, audit plan/report, minutes, new trail-extract procedure in 22.9, Arabic row in Appendix B); new
  Chapter 25 *Printed reports* (old Chapter 25 AI agents removed with every AI mention, chapters keep their numbers).
  Drafts and merge scripts in `docs/manual/drafts/`.
- Screenshots: database `claude_iso20_manual` (Enterprise, demo, installed from the release folder), server port 8097
  (`--workers=2`); toolkit `docs/tools/shots_lib.py` + `shoot.py`, scripts `shots_a/b/c.py` (chapters 1-9, 10-17,
  18-28), PNGs in `docs/screenshots/manual-1.4.0/`, mapped in `docs/manual/figures/SOURCES.json`.
- Findings from writing it (owner calls, code not changed):
  - KPI field **On the Dashboard** does nothing since the new dashboard (it shows no KPIs); old dashboard code in
    `models/evaluation/iso_dashboard.py` (5-minute cache, `_card_*`) looks unused.
  - Settings help of **Colours** still says it colours "the dashboard" (only Dashboard Colours does).
  - Dashboard: Month chip says "Nov 2026" but counts the last 30 days (Year: last 365 days); Defects per 1,000 shipped
    says "vs last month" but compares with the 6-period average; "No data" chip on figures that have a value but no
    warning line; blue Needs-attention lines counted in neither number.
  - Reports: boxed notes (`.tki-note.tki-good/warn/bad`) all print grey; audit opening/closing and review meeting times
    print raw UTC without "(UTC)"; footer lists withdrawn standards too; `action_print_register` (risk matrix, aspects)
    has no button; trail extract shows the last stored integrity check, not a check of the printed entries; Arabic
    PDFs print left to right (known).
  - Found while taking the screenshots (groups a/b, notes in `docs/tools/shots_a_NOTES.md`, `shots_b_NOTES.md`):
    - FIXED: clause picker crashed when switching edition (`parseInt` in an Owl 3 template, `iso_fields.xml`); new
      test_static rule for JS globals in templates. Release to rebuild.
    - Technical text on user screens (owner rule): signature window "You Sign These Values" shows `Actions: [1, 2]`
      (ids); settings change New Values show raw JSON; signed values of a policy show raw HTML `<p>`; disposal request
      shows Model `tk.iso.document.version` and "1 years"; empty certificate field shows "false".
    - Aspect banner "score 20 of 12"; demo aspect Diesel exhaust score 0 but Significant; empty box after "Score N"
      under the hazard heat maps; supplier scorecard "Certificates valid 0 / 1" while one is valid until Dec 20; demo
      SCAR due date before its sent date; Readiness 8 % (PDF) vs 7.81 (form) vs 56 % (Readiness view).
    - Quick start example process Purchasing makes the new NC a repeat of demo NCR/2026/0003 (manual now uses MGT).
  - Found by group c (`docs/tools/shots_c_NOTES.md`):
    - Evidence pack for a whole standard never finishes on a 2-worker server: the background job passes the cron time
      limit, the cron worker is killed and the job loops at every trigger; jobs cannot be cancelled (set Failed by RPC).
    - Dashboard ignores Odoo's company switcher (the data call does not pass the active companies).
    - Raise NCR on a lot fails for lots without a company ("Missing required field Company"; Odoo's demo lots have none).
    - Audit trail screen shows technical words: Model `tk.iso.complaint`, Details as raw JSON, Signed Fields as field
      names; trail PDF prints *Meaning: closed*, *Method: demo*. Columns marked "(UTC)" on screen show local time.
    - Review accepts Meeting Held before its meeting date; Approve stays visible after a version is sent to Sign;
      programme year shows "2,026"; website thank-you icon missing; survey end page says "passed the test"; Gantt year
      scale draws an empty grid.
- Fix round 2026-11-25 (owner: "fresh app, no migration and extra code"; fresh install, no migrations, no version bump):
  - Removed: KPI field **On the Dashboard** and the old dashboard code in `models/evaluation/iso_dashboard.py` (cache,
    `dashboard_data`, every old card; the model keeps the get-started checklist and the weekly digest) and its tests.
  - Evidence pack: each record printed once (was once per clause); a job the server stopped (time limit) is marked
    Failed with a plain message instead of restarting at every cron run (new test).
  - Dashboard follows the company switcher (routes take the web client's context; new test); Month/Year chip shows
    the dates; no "No data" chip on figures without a warning line.
  - Raise NCR on a record without a company (shared lots) uses the current company (new test).
  - Plain words: Sign window values (names, plain text, settings as label: value), settings change **New Settings**,
    signature **What Was Signed**, audit trail **Kind of Record** and **What Happened** (raw entry in developer mode),
    disposal **Kind of Record** and reason, empty certificate hidden, aspect reason "score N, at or above T", no
    "(UTC)" on screen labels (the screen shows local time). Translations part 17 (11 strings, 4 languages).
  - Gate after the fixes: 270 / 300 / 330 tests, 0 failed (2 known Documents PDF warnings).
  - Then: audit trail entry form crashed (record link without its model field) — fixed, new test checks every ISO
    view for it; trail entry names in words; Sign window dates in the user's format; settings field "Changed Settings".
    Core 239 tests green. 29 screenshots re-taken (`docs/tools/shots_retake.py`), manual rebuilt (623 pages, PDF proof).
- Manual 1.4.0 built: 31 chapters, 226 screenshots, 623 pages (`ISO_Compliance_User_Manual.docx`, proof `.pdf`, checklist
  `.xlsx`). Numbered lists now restart in Pages (Numbering class from the labour-camp toolchain).

### Owner's manual testing round 2 (2026-12-03)

Backup before the edits: `dev-apps/iso_compliance_backup_2026-12-03`. Fixed (fresh install, no migrations):
- Complaint ▸ Investigation: **Add a line** picks existing actions not yet linked to a complaint (one2many shown with the
  many2many widget), **New** still creates one.
- Environmental aspect: objectives in their own **Objectives** tab; any objective can be picked (the kind filter is gone,
  new ones default to Environmental).
- Readiness: clicking a clause crashed (`views` missing from an action returned to `orm.call`) — fixed + test.
- NCR **Repeats** smart button counts and lists the whole chain A <- B <- C (was direct repeats only) + test.
- **Signature Required For**: Reopen and the Approve buttons of document versions and disposal requests opened the Sign
  window regardless; the window now asks only for a reason (**Confirm**) when the meaning is not ticked, no signature is
  made (document approval no longer links an old signature) + test. Removing a meaning stays a signed settings change.
- My Reading: readers added after a version became effective get their read confirmation on save (types with Readers
  Must Acknowledge) + test.
- Roles for Reader / Top Management: the Gaps column/button and the printed Competence Matrix are for ISO Users and
  above (people's competence); the list opened with an access error + test.
- Dashboard (agent): Actions that worked (counted by planned date; now by check done, failed checks kept), Satisfaction
  after closing and the answer-speed scatter (use the complaint rating when there is no survey), Time to acknowledge and
  answer (dots, axis reaches the promise), supplier quadrant (every scored supplier; evaluation delivery score when no
  receipts; -1 "no receipts" no longer averaged), Defects per 1,000 shipped (whole history for All time, compared with
  the period before, supplier nonconformities left out, empty state) + 4 tests. "Actions older than 90 days", "Orders with
  a defect" and "Read and understood" were right: the test data has nothing to count yet.
- Not reproduced: Reader seeing workflow buttons on Approved Suppliers (a Reader-only user sees only Scorecard).
- Gate 276 / 306 / 336, 0 failed; translations part 18; release rebuilt; manual set to 1.0.0 (owner rule for unreleased
  apps) and updated, .docx rebuilt (not opened: owner checks it in Word). 8095 now runs detached (pidfile
  /tmp/iso_view_8095.pid).

## Phase 7 — Industry packs

- [ ] First pack per Q4, then the others; SPC, design and development, integrated multi-standard audits.

---

## Decisions log

| # | Date | Decision | Why |
|---|------|----------|-----|
| D1 | 2026-10-22 | Fresh, clean-room build. The reference app's baseline is built at the target design. | No v2.0 source in the workspace; the reference app is OPL-1. |
| D2 | 2026-10-22 | TechKhedut `tk_` prefix everywhere: add-ons `tk_iso_*` (core `tk_iso_compliance`, data `tk_iso_std_*`, bridges `tk_iso_compliance_*`, packs `tk_iso_pack_*`), models `tk.iso.*`, tables `tk_iso_*`. Version `20.0.1.0`, category `Supply Chain/Quality`, license OPL-1, author/company/maintainer `TechKhedut Inc.` | User's answer to Q1. Models carry the prefix too so nothing can clash with the reference app's (likely `iso.*`) models. |
| D3 | 2026-10-22 | Fresh install only: no `migrations/`, no version bump per change, until customer databases exist. | Same rule as the other new Odoo 20 apps. |
| D4 | 2026-10-22 | Phases re-cut from 5 to 8 (Plan → Support → Operate → Check, then bridges, EE/AI, packs). Calendar dates set after Phase 0. | The original phases assumed an existing v2.0 codebase. |
| D5 | 2026-10-22 | Design fixes F1–F10 adopted (permits, forced initial state, triggers in `init()`, sealer, read-only portal rows, KPI guard, login + password signatures, one company-standard row, no `hr`/`product`/`stock` in core). | See "Revision notes" in the architecture doc. |
| D6 | 2026-10-22 | `uom` is a declared core dependency; units are real `uom.uom` records on NCRs and dispositions. | It already arrives through `project` → `analytic`; declaring it keeps it if Q2 drops `project`. |
| D7 | 2026-10-22 | Groups: "ISO Compliance" privilege holds Reader → User → Manager → Administrator; Process Owner, Document Controller, Auditor and Top Management each have their own privilege. | Odoo 20 shows one dropdown per privilege on the user form, so roles in one privilege could not be combined. |
| D8 | 2026-10-22 | Every add-on follows TechKhedut's module layout: copyright header on every Python file and the manifest; manifest keys as in `tk_maintenance_management` (`author`, `company`, `maintainer`, `website`, `support`, `license`, `installable`, `application`, `auto_install`, `currency`; `images` and `price` added at release); `security/groups.xml` with the app's own `ir.module.category`; root menu `menu_tk_iso_root` with `web_icon`; `static/description/` with `icon.png`, `icon.svg`, `index.html`, `img/`; folders `wizard/`, `report/`, `demo/`; view files `*_view.xml`. | User asked for the module to match TechKhedut modules. |
| D9 | 2026-10-22 | Permits and hashing helpers live in `tools/` (`permits.py`, `integrity.py`), not in `models/`. | They are not ORM models. |
| D10 | 2026-10-22 | One sign wizard also handles reopen (meaning "reopened", reopen group checked); the plan's separate reopen wizard is dropped. | Same credential check, lockout and trail; less code. |
| D11 | 2026-10-22 | The access matrix is `tests/access_matrix.py`, not YAML. | PyYAML is not installed with this Odoo. |
| D12 | 2026-10-22 | Signature meanings are data records (`tk.iso.signature.meaning`); Settings choose which ones need a signature, all by default. | Lets customers add meanings without code. |
| D13 | 2026-10-22 | A failed signature does not raise: the wizard records the attempt and shows itself again with the error. | A raised error rolls back the transaction, so the attempt would never count and the lockout could never trigger. |
| D14 | 2026-10-22 | Workflow records can be deleted only in their first status; later ones are archived. A delete writes a full snapshot to the trail. | Plan: "unlink of any record that appears in the trail is blocked; archive instead". |
| D15 | 2026-10-22 | All open questions follow the recommendations (user, 2026-10-22): Q2 keep `project` in the core, Q3 EMS/OH&S included, Q4 decided at Gate 5, Q5 Arabic, Spanish, French and German in Phase 4, Q6 authenticator code always required with the "regulated" profile (built), Q7 anchors by email, Q8 install PostgreSQL 16. | User: "do as per your recommendation". |
| D16 | 2026-10-22 | Standards content lives in `tools/standards_content.py` and is generated into the data add-ons; every edition ships `content_reviewed = False` until a lead auditor confirms it. The 45001 next edition has no clauses until it is published. | No copyrighted text; one place for the auditor to correct; honest status on screen. |
| D17 | 2026-10-22 | Readiness = evidence linked AND the clause owner's self-assessment "met"; evidence alone gives "partial". | The reference app's verdict counted evidence only (plan critique). |
| D18 | 2026-10-22 | Signature hashes use record ids for links, not display names. | A transition renames the company standard; display names made valid signatures look broken (found by test). |
| D19 | 2026-10-22 | The anonymous speak-up page is in the core (public route, CSRF, hourly limit); captcha and website forms stay in the website bridge. Anonymous reports are created as OdooBot. | Speak-up is a P0 item; a reporter must never be linkable to a report, not even through `create_uid` or the trail. |
| D20 | 2026-10-22 | Policies are never reopened: "New Revision" copies the policy, and approving the revision supersedes the previous one. | The plan forbids reopening straight to draft. |
| D21 | 2026-10-22 | Demo signatures are real signature records with the method "Demo data (no identity check)"; the sign wizard never offers it. | Approvals always need a signature; faking "password" signatures in the trail is not acceptable, and a demo without effective documents shows nothing. |
| D22 | 2026-10-22 | The redline is a server-side wizard (Odoo's HTML diff; PDF and text files through pypdf and difflib), not a custom `DocumentCompare` Owl dialog. The note on a change request uses `<ins>`/`<del>`. | Same result with no client code; the chatter strips Odoo's `<added>`/`<removed>` marks. |
| D23 | 2026-10-22 | Phase 2 retention rules flag records past retention (list, weekly activity, legal hold) and never delete; disposal (archive, deletion request with two approvals and a tombstone in the trail) moves to Phase 4 with the evidence pack. The "Afterwards" choice is left out until then. | A choice promising two approvals that nothing enforces would mislead; deletion has to be designed with the sealed trail. |
| D24 | 2026-10-22 | Document numbers come from a no-gap sequence per document type. | A document register has no holes (and standard PostgreSQL sequences do not roll back). |
| D25 | 2026-10-22 | Approval rules: the reviewer is not the author; the author never approves, even as a member of the approving group; one person counts once per step; sequential routes open one step at a time; a delegate approves in the approver's place for a date range. A version approved on or after its effective date becomes effective at once. | ISO 7.5.2 review and approval by someone other than the author; the effective-date help promised it. |
| D26 | 2026-10-22 | Out-of-tolerance assessment period = previous calibration → this calibration, or the day the equipment left service. Not used since the previous calibration (already out of tolerance or out of service): no new assessment. | Measurements are only at risk while the instrument was in use; a repaired gauge must not be blocked by an empty assessment. |
| D27 | 2026-10-22 | Pending read confirmations of a superseded or obsolete version are dropped (activities too). | Nobody needs to read a version that is no longer in force. |
| D28 | 2026-10-22 | ISO User implies Project User. | Actions are tasks in the ISO project (Q2); their owners must create and close them. Base users can only read tasks. |
| D29 | 2026-10-22 | Every model that can be reopened inherits the signable mixin; a test checks it. | Reopen is a signature; four Phase 1–2 models showed a Reopen button that failed. |
| D30 | 2026-10-22 | A signed step checks the transition and its guard before opening the sign wizard (and again when signing). | Nobody types a password for a step that will be refused. |
| D31 | 2026-10-22 | The trail reads audited values with sudo. | Restricted fields (costs, the concern reporter) are part of the record's history even when the acting user may not read them. |
| D32 | 2026-10-22 | Clause links (`clause_ids`) stay editable on locked records. | Mapping a closed record to the clause it evidences is audit preparation, not a change of the record. |
| D33 | 2026-10-22 | Repeat keys: same item reference (trimmed, case-insensitive), same process and NC type, same commercial partner, or same root cause category in the same process, within the window (default 180 days). A shared clause alone is not a key. A repeat links to the latest earlier NCR, raises the severity one level once, needs a root cause analysis, and writes a "Repeat detected" trail event. Checked on create, when a key changes and when an analysis is concluded. | Clause 8.7 is on every NCR, so clause overlap would flag everything; the cause category is only known after the analysis. |
| D34 | 2026-10-22 | Minor NCRs may skip the root cause analysis with a written reason; major, critical and repeat NCRs need a concluded analysis. | ISO 10.2.1 b asks to evaluate the need for action; an isolated minor case does not always need an analysis. |
| D35 | 2026-10-22 | Costs are separate entries (`tk.iso.cost.entry`) linked by model and id; the cost fields are for managers and top management only; closing an NCR or a justified complaint needs a cost entry or "No Costs to Record". | Costs arrive after closing (warranty); cost visibility per the plan's field groups. |
| D36 | 2026-10-22 | Root cause analysis lines are flat (no sub-causes); 5 Whys and fishbone answers are the same model with a kind. Root causes must be verified before concluding; at least three whys for a 5 Whys. | Keeps the widgets simple; the plan's `parent_id` and fault tree are not needed for the first release. |
| D37 | 2026-10-22 | A disposition's approval is a signature; "approved by" is read from that signature. Execution fields stay editable on an approved disposition. | ISO 8.7.2 d asks who had the authority to decide; the signature is the record. |
| D38 | 2026-10-22 | A late complaint acknowledgment is recorded (trail event "Deadline missed", activity for the managers), never blocked. A justified complaint needs an NCR or action, and its cost, before closing. | Plan: "breach logged, not blocked". |
| D39 | 2026-10-22 | In Phase 3 the quality team records the supplier's SCAR answer; accepting it is signed "approved", closing is signed "verified" after the effectiveness check. Supplier portal answers come in Phase 4. | Portal pages are Phase 4 (F5). |
| D40 | 2026-10-22 | One supplier approval per supplier and company; approving (also with conditions) is signed; evaluation weights are copied from Settings to each evaluation; a low score creates an activity, never an automatic probation. | History keeps the weights used; status changes stay human decisions. |
| D41 | 2026-10-22 | The fishbone and 5 Whys widgets are Owl 3 one2many widgets (`relatedFields`, StaticList `addNewRecord` / `update` / `delete`), tested by a browser tour; Hoot unit tests later. | Same records as the reports and the trail; the tour drives them in a real browser. |
| D42 | 2026-10-22 | KPI definitions (model, date field, conditions, measure, field, owner) are written by ISO managers only; any change clears the approval; approving sets the approver under the `kpi_approve` permit. On screen a KPI is evaluated as the viewer (None when they may not read the records); snapshots and objective measurements use approved KPIs evaluated as the approving manager. Definitions are read with sudo, the records as the user. | F6; `ir.model.fields` is readable by administrators only. |
| D43 | 2026-10-22 | The KPI model allowlist is an integrity control per company: by default every `tk.iso.*` model except the integrity records and jobs; adding a model is a signed settings change. | A KPI on any model would let a manager read aggregates of records outside the ISO system. |
| D44 | 2026-10-22 | Integrity controls in Settings are computed copies of the company values: a stricter value is written at once; a weaker one becomes a `tk.iso.settings.change` applied only when an ISO administrator signs it ("approved"). A direct company write that weakens a control raises unless it runs under the `settings` permit. | Plan: "turning a control off is itself a signed event" (carried forward from Phase 0). |
| D45 | 2026-10-22 | Snapshots are per company and month, append-only (database trigger) with a content hash; one scheduled snapshot per company and month (unique index), on-demand snapshots unlimited; each management review takes its own when scheduled. | F10; the review's numbers never move. |
| D46 | 2026-10-22 | The dashboard is one RPC computed as the viewer and cached per database, user, companies, period and day for five minutes (pruned); a snapshot or a setup action clears it. A card family the viewer may not read is left out. The onboarding checklist is for ISO managers and disappears when complete. | F6; one process may serve several databases with the same user ids. |
| D47 | 2026-10-22 | The evidence pack runs as a background job as its requester; the scope is read with sudo (packs are a manager feature); a record gets its PDF report when one exists, otherwise its audited values as JSON; the manifest carries the trail chain head and last anchor; the export is a trail event. | F10 (no queue in core); the auditor can verify what was handed over. |
| D48 | 2026-10-22 | Evidence shares: random token shown once and stored as SHA-256, 1–90 days, revocable; public routes check token, expiry, revocation and scope (only records linked to the standard's clauses in the period, only models with a report) and log every view (actor "share", IP). | External auditors without accounts; every view provable. |
| D49 | 2026-10-22 | Disposal: a request lists the records past retention; once submitted it is frozen (back to draft clears the approvals); two "approved" signatures from distinct ISO administrators other than the requester approve it; legal hold blocks submitting and executing; deletion keeps the trail's "unlink" snapshot as the tombstone; integrity models can never be under a retention rule. | D23; every approver signs the same list. |
| D50 | 2026-10-22 | Portal writes (complaint, reaction, SCAR answer, certificate) go through controllers with a field whitelist under sudo and the portal actor; uploads are limited to 10 MB of PDF, images, text and Office files. A customer's "not accepted" is always kept; the complaint reopens when it has an owner; the owner or an ISO manager gets an activity. New portal complaints notify an ISO manager. The complaints card always shows. | F5; nothing a customer says may be lost. |
| D51 | 2026-10-22 | A closed audit freezes its lines and findings (only the NCR link may still be set); every nonconformity finding needs its NCR before closing; only the lead auditor signs; lines of a one-process audit carry that process (findings and NCRs get it). | ISO 19011 6.5–6.6; NCRs land under the right process owner. |
| D52 | 2026-10-22 | Management review inputs are prepared from the data when the review is scheduled and can be refreshed until the meeting; held needs every mandatory input discussed; signed minutes freeze inputs and decisions (no new ones), but a decision's action, change or task can be linked after signing. | 9.3.2, 9.3.3; follow-up happens after the meeting. |
| D53 | 2026-10-22 | Locked records show read-only forms: the lock mixin adds `readonly="is_locked"` to every editable top-level field of form views (fields that stay writable are left alone). | Users learned of a lock only when saving. |
| D54 | 2026-10-22 | The core add-on ships Arabic, Spanish, French and German, translated with a fixed ISO glossary (official national ISO 9001 terms) and checked by script (placeholders and markup). A native speaker reviews them before Release 1.0. The standards add-ons' clause titles and guidance stay English until Phase 5. | D15 (Q5); clause wording needs its own review. |
| D55 | 2026-10-22 | Audit checklists are generated per edition into the standards add-ons (shared, no company); copying one makes it the company's. | Same source as the clauses; companies adapt their own. |
| D56 | 2026-10-22 | The clause tree widget and a heatmap field widget on the risk form are carried forward to Phase 5; Phase 4's dashboard heatmap is clickable. | Phase 4 scope went to audits, review, KPIs, evidence and portal. |
| D57 | 2026-10-22 | The audit runner is a kanban view of the checklist lines with large scoring buttons, not a custom form. | Standard view, works offline, no client code. |
| D58 | 2026-10-23 | Translatable names of records made by code at install (starting KPIs, document types) are filled in every installed language from the module's own translations, at company setup and whenever a language's terms are loaded; a translation the customer made is never overwritten. | Records made in Python only hold the install language; a German or Arabic customer would see English KPI names. |
| D59 | 2026-10-23 | Dashboard figures are an Owl component (`DashboardFigure`), not a `t-call` sub-template; static rule: `.translate` attributes only on components in Owl templates. | Odoo exports `.translate` attributes of components only; the labels were never translated. |
| D60 | 2026-10-23 | Compliance obligations and emergency preparedness live in a shared add-on, `tk_iso_compliance_ehs`, which EMS and OH&S both depend on; it is not auto-installed. | ISO 14001 (6.1.3, 8.2) and ISO 45001 (6.1.3, 8.2) both require them; one register serves both. |
| D61 | 2026-10-23 | OH&S people (exposed, involved, consulted) are `resource.resource`, as in the core; the OH&S add-on does not depend on `hr`. | Odoo 20 does not let a plain user read `hr.employee`; a company without the Employees app can still run 45001. |
| D62 | 2026-10-23 | Confirming a purchase order for a disqualified supplier, or one overdue for re-evaluation, warns by default; Settings can block it or turn it off. | Blocking on day one would stop purchasing before the supplier list is clean. |
| D63 | 2026-10-23 | Dispositions are carried out with Odoo's own inventory operations: scrap as an Odoo 20 scrap move (the scrap dialog, prefilled), return to the vendor as an outgoing transfer, the others as an internal transfer back to stock; the quarantine location is created per warehouse on first use. | Stock stays right in Inventory; no parallel stock logic. |
| D64 | 2026-10-23 | A competence can follow an Odoo skill; an employee's skill progress maps to the competence level (below 50 % → 1, below 90 % → 2, else 3), daily; only qualifications created from skills are changed. | Qualifications entered by hand (training, assessment) are never overwritten. |
| D65 | 2026-10-23 | Calibration requests only for measuring equipment linked to maintenance equipment, one open request at a time, a set number of days before the calibration falls due (14 by default). | No duplicate requests; equipment not handled by maintenance stays with the core reminders. |
| D66 | 2026-10-23 | One satisfaction survey per complaint, sent when it is closed; its score shows on the complaint and feeds a KPI; the culture survey is public and anonymous. | 9.1.2 asks for customer perception; anonymity gets honest culture answers. |
| D67 | 2026-10-23 | The public complaint form trusts nothing it is sent: a hidden honeypot field, 30 complaints per hour per company, the portal's upload check, a partner matched by email (anyone can type any address, so the form shows nothing back but the new complaint's number), and an activity for an ISO manager. | Spam and spoofing on a public form. |
| D68 | 2026-10-23 | One "ISO Quality" spreadsheet dashboard in its own "Quality" section, generated by `tools/build_spreadsheet_dashboards.py`; period filter "this year"; shown to managers and top management (it shows the cost of quality); an uninstall hook removes the section unless people put their own dashboards in it. | Odoo's "last 12 months" leaves out the current month; Odoo keeps a section another module created when that module is uninstalled. |
| D69 | 2026-10-23 | Scores, ratings and rates average in pivots and grouped lists (`aggregator="avg"`); band limits do not aggregate; a test checks every such field. | A sum of supplier scores (127.3 of 100) means nothing. |
| D70 | 2026-10-23 | Store: the core costs USD 499; every add-on is free (standards data, EHS, EMS, OH&S and the bridges come with the core, D15). 13 designed images and the banner are rendered from `tools/store/store.html` with real screens of the demo database. | Below the reference app (USD 748.46) with more scope; a buyer gets everything at one price. |
| D71 | 2026-10-23 | Add-ons and standards are translated from one shared index (`tools/i18n/strings.json`), so a string shared by add-ons is translated once; clause titles follow the official national editions, guidance is our own text; a native speaker reviews before publishing. | Consistent terms across add-ons; the standards' wording is what auditors know. |
| D72 | 2026-10-23 | The risk heatmap widget sits on the score field and writes likelihood and impact (or severity); the clause picker asks the server for the editions the company runs and the crosswalk badges, instead of relying on a hidden field. | One widget for risks and hazards; every Clauses tab works the same way. |
| D73 | 2026-10-23 | Gate: the demo run and the Enterprise run install every add-on with its Odoo app (`iso20_test` is the manual-test database with everything); each add-on alone and the uninstalls are `tools/dev/isolation.sh` (Gate 4). | The bridges are tested together and apart. |
| D74 | 2026-10-23 | Public pages of the core use `web.frontend_layout` on routes with `website=False`; the website add-on re-declares them with `website=True` (speak-up, evidence share page) and re-runs their tests. | With Website installed the frontend layout needs a website, which only website routes have; the core must not depend on Website. |
| D75 | 2026-10-23 | Uninstalling the core from a database with records is allowed to log Odoo's failed-delete messages: standards, clauses and signature meanings stay while evidence (readiness lines, append-only signatures) still references them, and go with their tables at the end. No uninstall hook deletes evidence first. | Evidence is never deleted row by row (F3); the end state is clean, which the uninstall check verifies. |
| D76 | 2026-10-23 | The Inventory and Manufacturing bridge is split: `tk_iso_compliance_stock` (product bridge + `stock`) and `tk_iso_compliance_mrp` (+ `mrp`). | An inventory-only company (a distributor) gets lots, quarantine and dispositions; the Quality bridge builds on Inventory without needing Manufacturing. Nothing is published yet, so renaming costs nothing. |
| D77 | 2026-10-23 | Quality: one NCR per failed check or alert, raised by a person (no automatic NCR); the overrides of `do_pass`/`do_fail` return Odoo's result (its failure wizard); a check needing measuring equipment is refused while that equipment is out of service, out of tolerance, overdue or never calibrated. | ISO 9001 7.1.5: results of an uncalibrated instrument are not valid; not every failed check is a nonconformity. |
| D78 | 2026-10-23 | Helpdesk agents escalate without ISO rights: the complaint is made from the ticket's own fields under sudo, an ISO manager gets the activity, and the ticket shows only the complaint's reference and status. | Agents work in Helpdesk; complaint handling stays with the ISO team (D50 pattern). |
| D79 | 2026-10-23 | Documents holds a read-only mirror, owned by OdooBot, readable by employees, no link sharing; the controlled copy stays in ISO Compliance. Document managers can still edit files in Documents (Odoo gives them that), which the screens say. | People look for procedures in Documents; control must stay in one place. |
| D80 | 2026-10-23 | Knowledge articles are published by OdooBot (the only member with write), locked, read for everyone; a type can opt out; external documents are never published. | Odoo's article lock is only in the UI: write rights decide. |
| D81 | 2026-10-23 | Odoo Sign is an approval route per document type: only named approvers, up to five ("ISO Approver 1–5" roles whose identity check is set in Sign); a completed signature is an ISO signature with method "Odoo Sign" (or qualified, with itsme) made through the same hash and trail as the password dialog; with authenticator codes required (D15 Q6, regulated profile) only qualified signatures are accepted. The method value lives in the core: signatures are never rewritten, also not when the add-on is removed. | EU eIDAS levels; signed PDFs are what external auditors ask for. |
| D82 | 2026-10-23 | ESG figures enter the KPI engine like any model: the carbon emission report is allowlisted and four KPIs (scope 1, 2, 3 and total, t CO2e per month) are created to approve; whoever approves them needs ESG read access. Energy is left out (no energy model, integer quantities in mixed units). | F6: KPIs are evaluated as the viewer. |
| D83 | 2026-10-23 | Planning: an audit's team members who are employees get shifts with the role "Auditor" on the audit days (members without an employee are named, not planned); a calibration gets a shift for the equipment's responsible on its due date. Gantt: audits by programme and lead auditor on their planned dates; measuring equipment on a stored one-day window at its next due date. | Auditor and calibration-lab scheduling where planners already work. |
| D84 | 2026-10-23 | AI agents never write business data: their tools create suggestions (a field value, a draft text or a note) that a person accepts or rejects, and accepting writes as that person through guards, locks and signatures. Every tool runs as the invoking user with the actor ("agent", agent) or ("mcp", tool) for the trail; tools check ISO rights themselves, because Odoo does not check tool groups in the agent loop. | "Agents draft and suggest, people decide" holds by construction, not by prompt. |
| D85 | 2026-10-23 | AI cost: Odoo records no credits per agent, so the add-on logs each request round per ISO agent and month and refuses new requests past the agent's monthly budget set in Settings. | The plan's credit budget, with what Odoo 20 exposes. |
| D86 | 2026-10-23 | The offline audit runner is verified in a browser with the network cut (Odoo 20 offline mode on the standard kanban and form views), then by a manual script on a phone before each release. | Photo capture offline was never confirmed (plan); a browser check is repeatable, a phone check is not. |
| D87 | 2026-10-26 | The app's description (`static/description/index.html`, store images, banner) is made by the TechKhedut design team, for every app; we no longer prepare or update it. What exists (13 images from Phase 5, the Enterprise and AI slide 13 and `tools/store/`) stays as a draft for them. | The user's instruction. |
| D88 | 2026-10-26 | Three products: ISO Compliance (core with the standards, EHS, Environment and OH&S, chosen in Settings, plus the free Community connections), ISO Compliance Enterprise connections, and the AI add-on sold on its own. Connections to other Odoo apps stay separate modules: in one module their apps would become dependencies, and every customer would get Inventory, Manufacturing, Website, Helpdesk... installed. | The user's plan (sell fewer apps); Odoo dependencies decide what can be merged. On 2026-10-26 the user weighed merging everything into 3 modules (every connected Odoo app forced on every customer, Settings could no longer install features on demand) and chose this layout ("Do as per B"). |
| D89 | 2026-11-23 | A form follows the user's right to change the record: no workflow buttons and read-only fields when they may not, computed per user and record (`iso_can_write`), added to every ISO form by the audited mixin; buttons named action_print/open/download/compare and the AI buttons stay. | The tester found buttons that end in access errors for every role; one rule keeps the screens in line with ir.access without per-view groups. |
| D90 | 2026-11-24 | One App Store bundle `tk_iso_compliance_master` (package module, price USD 499) holding the core and its 17 connections in `iso_addons/`, as in the parking app; the modules inside carry no price. The AI add-on is not sold and stays out. Replaces the three-product split of D88 for the store (the modules stay separate, as D88 explains). | The owner asked for a bundle like the parking app and said the AI add-on is not sold. |

## Odoo 20 notes found while building

- `ir.actions.act_window.target` has no `inline` any more (`current`, `new`, `fullscreen`, `main`); settings actions leave it out.
- A non-stored compute in a mixin that reads a field the concrete model defines needs `@api.depends(lambda self: [...])`, or its cached value goes stale after the field changes.
- `res.users._check_credentials` checks the password of `env.user`, whatever login the credential carries: the wizard compares the login itself.
- `ir.cron._commit_progress` commits when called outside a cron job: only call it when `cron_id` is in the context (never in tests).
- Odoo's identity check passes the password through the button's `context` with a `store=False` field; the sign wizard does the same, so passwords never reach the database.
- `table_exists` is in `odoo.tools.sql`, not re-exported from `odoo.tools`.
- Bootstrap's table cell rule outranks a plain class on `td`: colour heatmap cells with `.table.<x> > tbody > tr > td.<cell>`.
- `'%.0f %%' % value` inside a QWeb `t-out` breaks rendering ("incomplete format"); use `round(value)` and a literal `%`.
- `default_get` only receives the fields missing from the create values; derive defaults from other values in the action instead.
- SQL view models do not flush other models before a search: flush before reading them in the same transaction.
- Homebrew on this Mac (macOS 26, Intel) has no bottles for some PostgreSQL 16 dependencies and builds them from source (about 75 minutes, mostly gettext).
- On PostgreSQL 16 Odoo 20 logs nothing: the 12 `NULLS NOT DISTINCT` constraint errors were a PostgreSQL 14 limitation.
- QWeb drops the whole tag when its `t-out` value is `None` or `False`: an empty `<td t-out="…"/>` shifts the rest of the row left. Write `<td><t t-out="…"/></td>` (static rule added; all 30 report cells fixed, Phase 1 reports included).
- Binary fields take a base64 `str` or a `{"filename", "content"}` dict; raw `bytes` raise `TypeError`. Values are `BinaryValue` objects with `.content` and `.checksum`.
- `html_editor`'s `generate_comparison(a, b)` shows how to get back to `b` (it is built for restoring history): for a redline, pass `(old, new)`.
- The mail sanitizer strips unknown tags such as `<added>`/`<removed>`; `<ins>`/`<del>` survive.
- A non-stored compute without `@api.depends` is never recomputed within the transaction: a stale `is_active` let a cancelled approval line be signed. Give every non-stored compute its dependencies.
- Standard `ir.sequence` numbers come from PostgreSQL sequences and do not roll back with a test's savepoint; use `no_gap` where numbers must be exact.
- Removing a field from an XML record does not reset it on update (an action's `context` stays): fresh installs only see the change.
- A field with `groups` read as the acting user raises `AccessError`; code that must see it (the trail) reads with sudo.
- `tracking=True` on a field of an abstract mixin without `mail.thread` only logs a warning: audit it instead.
- A mixin's related field cannot point at a field only the concrete model defines (`company_id.currency_id`): use a compute with `@api.depends(lambda self: ...)`.
- A one2many with a `Many2oneReference` inverse sets only the id on create, not the model field (the `message_ids` pattern only works for reading).
- `with_company()` keeps the previously allowed companies in the context; switching that environment to a user without them raises "Access to unauthorized or invalid companies".
- `|` between recordsets of different models raises `TypeError` (found by the Phase 3 tour).
- Owl 3 field widgets: `props = useProps(standardFieldProps)`, `this.state = proxy({...})`, `t-out` (never `t-esc` in our templates); a one2many widget declares `relatedFields` with `readonly: false` and edits through the StaticList.
- Tour steps chain commands with `&&` (`edit X && press Enter`) and use `select <value>` on selects.
- `/odoo/contacts/<id>` needs the Contacts app; `/odoo/action-base.action_partner_form/<id>` always works.
- Owl 3 renders a `t-call` body only as the lazy `0` slot: `t-set` inside it never reaches the called template. Pass values as attributes (`<t t-call="x" value="..." label.translate="open"/>`). Static rule added.
- `ir.model` and `ir.model.fields` are readable by administrators only; values cached by an earlier sudo read hide the error in tests. Read definitions with sudo.
- `ir.attachment.raw` is a `BinaryValue`: use `.content` for bytes (zip files, `make_response`).
- Portal counters of ordinary cards are counted with `limit=1` (only to decide whether to show the card); `portal.entry._filter_visible_portal_cards` shows a card that has no records yet.
- Tour steps that load a page need `expectUnloadPage: true`; `run: "goToUrl /path"` navigates.
- `HttpCase`: `self.csrf_token()` after `authenticate`; a JSON-RPC error comes back as `{"error": {"data": {"name": "odoo.exceptions.AccessError"}}}` (mute `odoo.http`).
- `odoo-bin i18n export` takes server options only from a config file (`-c`), not from the command line.
- A `_get_view` override can add modifiers; fields used in modifiers are added to the view automatically.
- A running server keeps serving the old asset bundle after a template change in production mode: restart it (or run with `--dev=xml`).
- Odoo's term extractor exports `.translate` attributes of components only (capitalised tags, `t-component`, `t-set-slot`) in Owl templates; on a `t-call` they are translated at render time but never exported. Server-side QWeb (`views/`) does export `t-call` `.translate` attributes.
- Right-to-left pages need the `rtlcss` npm tool on the server; without it Odoo logs a warning and serves the left-to-right CSS.
- `update_field_translations` writes through `write()` (locks and the trail still apply); `code_translations.get_python_translations(module, lang)` reads the module's `.po` for code terms; `get_web_translations` returns `{"messages": [...]}`.
- A user's language is `res_partner.lang`; change it through the ORM, or a running server keeps the cached value.
- `stock.scrap` is gone: a scrap is a `stock.move` with `is_scrap`, opened in `stock.view_scrap_move_form`; `stock.move` has `uom_id`; a manufacturing order's lots are `lot_producing_ids`.
- `request.website` is gone: use `request.env.website`; the default website is `base.default_website`.
- The survey invitation wizard sends an empty body unless `template_id` is `survey.mail_template_user_input_invite`; tests answer with `_save_lines` and `_mark_done` (as sudo).
- `hr.employee` is not readable by plain users; `with_company()` in tests leaks the company into later records: use a dedicated user.
- Spreadsheet dashboards: the JSON is version 19.3.10; Odoo's own charts are `carousel` figures holding `chartDefinitions` with an `odoo` data source and `fieldMatching` to the global filters; the term extractor reads `*_dashboard.json` (carousel titles, filter labels); "last_12_months" ends with the previous month.
- `@api.ondelete(at_uninstall=False)` methods are skipped only while their own module is uninstalled: `spreadsheet_dashboard.group` refuses to delete a section another module created, so that module needs an uninstall hook.
- Icons: `<i class="oi" data-icon="close"/>`; an `oi-close` class shows nothing (static rule).
- Numeric fields `sum` in pivots and grouped lists unless they say `aggregator="avg"` (or `None`).
- `0.0 in (False, None)` is true in Python: test for an empty value with `is False` / `is None`.
- Owl 3 `useEffect(fn)` runs again when the reactive values it read change (e.g. `record.data.matrix_id`): widgets reload their server data that way. A many2many StaticList changes with `addAndRemove({add, remove})`; `currentIds` holds the linked ids.
- On macOS a fresh headless Chrome profile reads its cookie key from the Keychain at the first `Network.setCookie`; that read can stall past Odoo's 10 s timeout and fail tours before their first step (in bursts, so it looked like load from other runs). Odoo passes no `--use-mock-keychain`; `ODOO_BROWSER_BIN=tools/dev/chrome_mock_keychain.sh` adds it (gate.sh and isolation.sh set it on macOS).
- A tour that opens an app whose home action is the page it then opens from the menu gets two copies: the second replaces the first once it has loaded. Mark the first (`run() { el.dataset.x = 1 }`) and wait for one without the mark.
- A test class that subclasses another add-on's test class runs none of the inherited test methods unless it sets `allow_inherited_tests_method = True`.
- `HttpCase` requests go to whatever listens on `--http-port`: when another project's server already holds the port, tests silently hit that server (another database, other routes). Check with `lsof -iTCP:<port> -sTCP:LISTEN` first.
- Enterprise `ai` needs the PostgreSQL `vector` extension (see Environment). Its record rules show `ai.session` to administrators only; `sign.request.item` rows only to their signers and the sender; draft `planning.slot` rows only to planners: tests read those with sudo.
- A `fields.Reference` value is a record: compare `f"{ref._name},{ref.id}"`, not the record, with the "model,id" strings used in domains.
- `documents.document` created by code with `owner_id` False is company-owned (no single owner who could edit it).
- `quality.check` refuses a product that is not on its transfer's moves; an ESG emission factor computed "physically" needs `uom_id`, or every emission is 0.
- Offline mode (Odoo 20): buttons not tagged `data-available-offline` are disabled, object buttons included; this includes the status bar's buttons, so a clickable status bar is read-only offline unless its template tags them
  (`tk_iso_score_statusbar`); field edits and Save are queued (`web_save`) and replayed on reconnect; file uploads
  (many2many_binary) are not available offline; kanban cards open offline only when their form was visited online. Logic that must also run for replayed edits belongs in `write`, not in a button method (D86).
- A Settings switch (`group_*` field with `implied_group`) keeps its group alive at uninstall: base's `_unlink_except_settings_group` runs (its module is not the one uninstalled) while the switch field is still loaded. `res.config.settings._get_classified_fields` leaves our switches out while `tk_iso_compliance` is uninstalling (D88).
- Tours on macOS with Odoo AI installed: the tour action `edit` clears a field with Control+A, which on macOS is Odoo's hotkey modifier, and AI's systray button has `data-hotkey="a"` ("Ask AI"): the focus leaves the field and the text is lost. Real typing is unaffected (checked through CDP: inserted text, key presses, immediate save). Our tours type over such fields with a `typeOver` step (empty the input, then `fill`).
- Test ports 8391 (Community runs, isolation) and 8392 (Enterprise Gate) since 2026-10-26: a browser tab of another project kept requesting `/shop/` and `/tk-bulk/...` on 8094 and filled the logs with errors.
- `odoo-bin i18n export` with Enterprise add-ons: `-c tools/i18n/i18n_ee.conf` (its addons path has `ent_20`).

## Open questions

| # | Question | Needed by | Recommendation |
|---|----------|-----------|----------------|
| Q1 | ~~Are you the reference app's author? Pick the technical name.~~ | — | **Answered 2026-10-22:** `tk_` prefix, TechKhedut layout (D2, D8). |
| Q2 | Keep `project` as a core dependency? | — | **Decided 2026-10-22 (D15):** keep. Risk, opportunity, change and transition actions are project tasks in the company's ISO project. |
| Q3 | EMS and OH&S add-ons included in the core price? | — | **Decided 2026-10-22 (D15):** included. |
| Q4 | First industry pack? | Phase 7 | Decide from store data at Gate 5. |
| Q5 | Languages beyond English for the first release? | Phase 4 | **Decided 2026-10-22 (D15):** Arabic, Spanish, French, German. |
| Q6 | TOTP for signers by default? | — | **Decided 2026-10-22 (D15):** off by default; always required with the "regulated" field history (built in Phase 1). |
| Q7 | Anchor destination default? | — | **Defaulted 2026-10-22:** email to the address in Settings; without one, anchors stay in the database and Settings shows a warning. Webhook or object storage later if asked. |
| Q8 | Install PostgreSQL 16 locally? | — | **Done 2026-10-22:** Homebrew `postgresql@16` on port 5433 next to PostgreSQL 14; Gate runs pass on it. |
| Q9 | Pilot customer and ISO lead auditor for Gates 2 and 3? | Gate 2 (now) | Needs you: a lead auditor to review the 2026 content and crosswalks, and one pilot company for the gap assessment. |
