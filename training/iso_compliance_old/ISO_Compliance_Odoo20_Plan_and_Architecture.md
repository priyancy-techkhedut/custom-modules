# ISO Compliance for Odoo 20 — Product Plan & Architecture

Oct 22, 2026 · revised Oct 22, 2026 (design holes fixed, Odoo 20 claims checked against the 20.0 source, phases re-cut for a fresh build; see [Revision notes](#revision-notes)). Development tracker: `PROGRESS.md` next to this file.

## Executive summary

The reference app (Odoo DevHouse `iso_compliance` v2.0) is the broadest ISO management-system module on the Odoo store today, but it is built for a set of standards and an Odoo framework that both changed in 2026. ISO 14001:2026 was published on 15 April 2026, ISO 9001:2026 was published on 16 September 2026 (reported by certification bodies; confirm against the ISO catalogue), and ISO 45001 is under revision with publication expected around 2027. The listing still sells ISO 9001:2015 with one clause library per standard.

Odoo 20 also removed `ir.model.access` and `ir.rule` (replaced by `ir.access`) and moved stored tracking values (`mail.tracking.value`) out of `mail` into the optional `mail_tracking` module, which is not auto-installed. `tracking=True` still feeds the chatter, but a compliance product that needs a tamper-evident field history must own it.

Three moves make it the best app in its category:

1. **Become edition-aware.** Treat standards as versioned data with clause crosswalks and a transition-assessment engine. Every certified customer must move to 9001:2026 and 14001:2026 within roughly three years, and 45001:2027 after that.
2. **Close the operational gaps an auditor will find.** Change management, risks separated from opportunities, quality culture evidence, competence, nonconforming-output disposition, calibration out-of-tolerance impact, and real 14001/45001 registers (aspects, legal obligations, hazards, incidents).
3. **Go Odoo 20-native and modular.** `ir.access` security, an owned field-level audit trail, Material Symbols, offline-friendly audit execution, optional AI agents, and industry packs (IATF 16949, AS9100, ISO 13485, ISO 27001, ISO 22000) as separate paid add-ons.

The reference product is a strong base: workflows, guardrails, e-signatures, a hash-chained trail and 100+ tests. Our build matches all of it and goes beyond it.

> **Build decision (D1):** this is a **fresh, clean-room build**. No v2.0 source is in this workspace, and the reference app is OPL-1: we may study its listing, but we never copy its code, model names or structure. Consequences: fresh install only (no migration scripts until real customer databases exist); the reference app's features are built directly at the target design rather than upgraded; phases are re-cut accordingly (see Roadmap). **Naming (D2):** everything carries TechKhedut's `tk_` prefix: add-ons `tk_iso_*`, models `tk.iso.*`, tables `tk_iso_*`. The store keys apps by technical name and the reference app most likely uses `iso.*` models, so nothing of ours can collide with it. The module follows TechKhedut's module conventions (manifest, headers, `security/groups.xml`, store page in `static/description`).

## Revision notes

Fixes applied on 2026-10-22, before any code. Each fix has a regression test in Phase 0 (see Testing and QA).

| # | Design hole | Fix | Section |
| --- | --- | --- | --- |
| F1 | Guards bypassed by client-supplied context keys (`iso_transition`, reopen token, signature token, `iso_agent_id`) | Server-only **permits** held in a Python `ContextVar`, scoped to exact records; JSON-RPC cannot set them | Workflows › Permits |
| F2 | `create()` and `copy()` skipped guards | Mixin forces the initial state on `create`, `state` is `copy=False`, demo data moves records through `_iso_move` | Workflows › Transition engine |
| F3 | DB trigger only in `post_init_hook`; trigger blocked Odoo's own UPDATEs | Trigger installed in the model's `init()` (every install and upgrade), plus a TRUNCATE trigger, FKs `ondelete='restrict'`, and a logged maintenance switch | Record integrity › Trail |
| F4 | Chain-head `FOR UPDATE` serialised every audited write | Business writes only **insert** hashed entries; a single sealer cron chains them into seals every minute | Record integrity › Trail |
| F5 | Portal rows granted `c`/`u` | Portal rows are read-only; controllers write whitelisted fields after `_document_check_access` | Security, Portal |
| F6 | KPI evaluated as a user-chosen owner; dashboard cache shared by group set | KPI definition fields are manager-only with a model allowlist (widening it is a signed settings change); dashboard cache is per database and user | Data model › Planning, Performance |
| F7 | Signature re-auth was password-only | Login **and** password (plus TOTP when enabled) on every signature; never `@check_identity` | Record integrity › Signatures |
| F8 | Company standard unique per family blocked two editions during transition | One row per (company, standard) with `edition_id` + `target_edition_id` | Data model › Standards engine |
| F9 | Core models referenced `hr` and `product`/`stock` without depending on them | People are `resource.resource` in core; product and lot fields live in bridges (new `tk_iso_compliance_product`); `uom` is a declared core dependency | Data model, Module architecture |
| F10 | Smaller: cron time zones, snapshot uniqueness, job queue, statusbar drift, TRUNCATE wording | See each section | Automation, UI, Record integrity |

Odoo 20 corrections (verified in this workspace's 20.0 CE + `ent_20` source): portal home cards are `portal.entry` records with `_prepare_portal_counter_values` (the old `_prepare_home_portal_values` is gone); Owl 3; typed system parameters (`get_str`/`set_str`…); `ir.attachment.raw` replaces `datas`; `request.env.website`; server-side grouping uses `_read_group` (`formatted_read_group` is the web client's wrapper); `ai_mcp` is a real MCP server; PostgreSQL 16+ is required.

## Reference product: what v2.0 does today

This is the baseline our build must match before it can be sold (D1). Version 2.0 for Odoo 20 is a top-level app by Odoo DevHouse, priced at $748.46 on the [Apps Store listing](https://apps.odoo.com/apps/modules/20.0/iso_compliance), OPL-1, about 5,958 lines of code, depending only on Discuss (`mail`) and Project (`project`). It ships a Community-safe core plus three auto-installing bridges (Sales/Purchase, Inventory/Manufacturing, Enterprise Quality).

| Area | What exists | What an auditor or power user will miss |
| --- | --- | --- |
| Standards | Clause libraries for ISO 9001:2015, 14001, 45001; one checklist template each; clauses linked from audits, NCRs, documents | One edition per standard; no 9001:2026 or 14001:2026; no crosswalk; 14001/45001 are starter depth only |
| Readiness | Clause matrix with Ready / Partial / Gap verdict, exclusions with justification, printable report | Verdict counts evidence, not its quality; no transition (old→new edition) view |
| Audits | Annual programme, reusable checklists, Draft→Scheduled→In Progress→Done, compliance rate, close blocked until every line scored, one-click NCR | No audit plan, team roles, auditor competence or independence check; no separate finding object (OFI, positive); no 2nd/3rd-party audits; no risk-based frequency |
| NCR | Severity, containment, 5 Whys, source reference to SO/PO/transfer/MO, evidence, cost of quality | 5 Whys only; no product disposition (rework, scrap, concession, return) or quarantine; no recurrence detection |
| CAPA | Linked project tasks, effectiveness check N days after implementation, NCR cannot close until CAPA verified | Effectiveness is a yes/no, with no criterion or measured result; uses the "preventive action" term that 9001:2015 replaced with risk-based thinking |
| Document control | Draft→Review→Pending Approval→Approved→Obsolete, distinct reviewer and approver, versions marked Draft/Effective/Superseded, review reminders, read acknowledgment, training audiences | One reviewer and one approver only; no numbering scheme, external documents, controlled copies, retention rules, future effective date, or redline compare |
| Risk | Likelihood × impact (1–5), Low–Critical band, treatment tasks | Risks and opportunities share one register; no residual risk, configurable matrix or review cadence |
| Objectives | Target, actual, direction, Draft→In Progress→Achieved/Missed | Actual typed by hand; no measurement history or link to live Odoo data |
| Suppliers | Weighted quality/delivery/responsiveness score, smart buttons on vendor | No approved-supplier status, SCAR, supplier audit or certificate expiry |
| Complaints | Response SLA, breach reminder, escalation to NCR, customer portal | No response letter, returns link, Helpdesk bridge or satisfaction survey |
| Management review | Live KPI snapshot, attendees, follow-up tasks | Inputs and outputs of 9.3.2 / 9.3.3 are not structured |
| Calibration | Register, history, next due date, overdue reminder | No tolerance, as-found/as-left, or impact assessment of results measured with an out-of-tolerance device |
| Integrity | Password + reason e-signatures with lockout, hash-chained audit trail with Verify Integrity, record locking with logged reopen | Signatures are password-only; trail covers decisions, not field-level edits; chain is not anchored outside the database |
| Training | Who-must-read matrix, My Training, completion % | Covers reading documents only, not competence (skills, qualifications, effectiveness) |
| Dashboard and reports | OWL dashboard with Chart.js, period filter, cost of quality; 4 PDFs plus readiness report; 5 reminders incl. weekly KPI digest | No audit plan, MR minutes, risk heatmap, supplier scorecard or auditor evidence pack |
| Security | User, Auditor, Quality Manager groups; portal scoped to own commercial partner; multi-company | No document controller, top-management or external-auditor role |

What is absent entirely: context of the organisation and interested parties (4.1, 4.2), process map (4.4), change management (6.3), competence (7.2), communication (7.4), design and development (8.3), a speak-up or concern channel, and every 14001/45001 operational register (aspects, compliance obligations, hazards, incidents, emergency preparedness, worker consultation).

## Strengths to match

These are the parts other store apps lack. Our build has each of them from the phase that introduces the area, at the target design.

- **Guardrails enforced in the model layer**, not just hidden buttons: NCR cannot close with open CAPA, audit cannot close with unscored lines, review needs a named reviewer, revisions only from approved documents, one failed check gives one NCR.
- **Revision model that keeps the approved version in force** while the next one is drafted, with the old file carried forward and superseded, never lost.
- **Integrity layer**: signature meaning + reason, failed-attempt lockout, append-only hash-chained trail, locks with logged reopen.
- **Lean Community core plus auto-installing bridges**, verified so the core installs without Sales, Inventory, Manufacturing or Quality.
- **Readiness matrix** that ties each clause to documents, audits, NCRs and risks, with justified exclusions.
- **Training matrix per document version** with "My Training" for readers.
- **One KPI aggregation** shared by the dashboard, weekly digest and management review snapshot, so the numbers always agree.
- **100+ automated tests** including access boundaries and the integrity controls.
- **Customer portal** with genuine record scoping, not menu hiding.

## Critical missing features (P0)

Eleven gaps are critical: each one is either a likely certification-audit finding, a blocker for the 2026 transitions, or an Odoo 20 platform change. All eleven ship in Release 1.0 (end of Phase 5); a 9001-only early-access build goes to pilots at the end of Phase 4. The Roadmap places each one in a phase.

| # | Gap | Why it is critical | What to build |
| --- | --- | --- | --- |
| P0-1 | **Edition-aware standards engine** | 14001:2026 is published and 9001:2026 is scheduled; certificates must transition in about three years. Customers need both editions live at once during transition | `tk.iso.standard` → `tk.iso.standard.edition` → `tk.iso.clause`; clause crosswalk (2015↔2026, and Harmonized Structure across standards); per-company "standards we run" with edition, certificate and transition deadline; transition gap assessment that turns new/changed clauses into tasks |
| P0-2 | **Odoo 20 platform conformance** | `ir.model.access` and `ir.rule` no longer exist; stored tracking moved to the optional `mail_tracking` module; Font Awesome is gone (Material Symbols subset via `class="oi" data-icon="…"`); Owl 3; Python `read_group` returns tuples; typed system parameters; PostgreSQL 16+ | `security/ir.access.csv` with permission and restriction rows (and the new `access` domain operator for child models); owned field history; only shipped icon names; Owl 3 components; activities assigned to roles (`res.role`) where it helps |
| P0-3 | **Change management (6.3)** | Strengthened in 9001:2026 and new in 14001:2026: planned changes need communication, monitoring and review | `tk.iso.change.request` with impact assessment (risks, documents, training, customers, suppliers, legal), approval, implementation tasks, post-change verification; document revisions can require a change request |
| P0-4 | **Context and interested parties (4.1, 4.2) incl. climate** | Climate change became an explicit determination in the 2024 amendment and carries into the 2026 editions; auditors ask to see it | Context-issue register (internal/external, PESTLE/SWOT, climate-relevant flag with a recorded determination), interested-party register with needs and expectations, links to risks, opportunities and obligations |
| P0-5 | **Risks separated from opportunities** | 9001:2026 draws a sharper line between the two; a combined register leaves opportunities unactioned | `tk.iso.risk` (inherent + residual, configurable matrix) and `tk.iso.opportunity` (benefit, feasibility, pursue decision, realised outcome); migration splits existing records |
| P0-6 | **Quality culture and ethics evidence** | Named by certification bodies as the main new area in 9001:2026; culture is evidenced by concerns raised and acted on | Speak-up register: named or anonymous (tokenised follow-up), triage, owner, outcome, feedback to reporter, trend KPIs; culture survey hook |
| P0-7 | **Competence (7.2)** | Reading a document is not competence; clause 7.2 needs required competence, evidence and evaluation of training effectiveness | Competence requirements per job/role, qualifications with expiry and evidence, training sessions with effectiveness evaluation, auditor qualification; `hr_skills` bridge |
| P0-8 | **Nonconforming output control (8.7)** | Most NCRs in manufacturing concern product; without disposition there is no record of what happened to it | Disposition lines (use-as-is, rework, repair, regrade, scrap, return to vendor, concession) with quantity, approver, customer concession reference; quarantine and scrap moves through the stock bridge |
| P0-9 | **Calibration out-of-tolerance impact (7.1.5.2)** | When a device fails calibration the standard requires assessing past results; a top recurring audit finding | Tolerance, as-found / as-left, uncertainty, external lab and certificate; automatic OOT assessment record listing measurements, lots and checks since the last good calibration |
| P0-10 | **Real 14001 and 45001 registers** | The app claims both standards but offers only clause lists; an EMS or OH&S audit starts from these registers | EMS add-on: aspects and impacts with significance, compliance obligations with periodic evaluation, emergency preparedness and drills. OH&S add-on: hazards with hierarchy of controls, incidents and near misses, worker consultation and participation |
| P0-11 | **Field-level audit trail for regulated users** | The listing references FDA 21 CFR Part 11 style controls; Part 11 expects a trail of record changes, not only decisions; Odoo 20 core no longer stores tracking values unless `mail_tracking` is installed, and those are editable rows anyway | Declared audited fields per model, old/new values written as hashed, insert-only entries and sealed into a chain every minute, external anchoring of daily seal heads, DB triggers blocking update, delete and truncate on the trail |

## Major and differentiating features (P1 / P2)

P1 items make the app clearly better than any QMS on the store; P2 items make it a platform others can't match inside Odoo.

| Feature | Priority | What it gives the customer |
| --- | --- | --- |
| Process map and turtle view (4.4) | P1 | Processes with owner, inputs, outputs, resources, KPIs, risks and procedures; every record can be filtered by process |
| Approval routes for documents | P1 | Per document type: sequential or parallel steps, by user or group, quorum ("2 of 3"), delegation while on leave |
| Document numbering, future effective date, external documents, controlled copies, retention | P1 | Auto numbers like `QP-PUR-004`; approved now, effective on the 1st; standards and customer specs tracked by edition; who holds which copy; retention and legal hold |
| Redline compare between versions | P1 | Text diff of HTML-bodied documents and of extracted PDF text, attached to the change request |
| Root-cause toolkit | P1 | Fishbone (6M), 8D, Is/Is-not, fault tree alongside 5 Whys; causes verified before CAPA |
| Recurrence detection | P1 | Same product, process, clause or cause category within a window flags a repeat NCR and escalates severity |
| Measurable CAPA effectiveness | P1 | Criterion, metric, target and measured result; ineffective loops back with a new iteration |
| Supplier lifecycle | P1 | Approved-supplier status and scope, certificate expiry, supplier audits, SCAR with portal response, evaluations fed by Odoo 20's quality-check-based vendor quality rate |
| Audit execution upgrade | P1 | Audit plan, team roles, independence check, opening/closing meetings, findings as their own records (major, minor, observation, OFI, positive), 2nd- and 3rd-party audits, risk-based programme frequency |
| Offline mobile auditing | P1 | Score checklists and write evidence notes on the shop floor with no signal, using Odoo 20 offline mode on standard views; photos are added once back online (verified in Phase 6) |
| Structured management review | P1 | Inputs generated per 9.3.2 item, outputs per 9.3.3 decision type, actions tracked to closure, minutes signed |
| KPI engine for objectives | P1 | Objectives measured from live Odoo data (domain + aggregate), with history and trend |
| Customer satisfaction (9.1.2) | P1 | Survey bridge: periodic and post-complaint surveys feeding a satisfaction KPI |
| Auditor evidence pack | P1 | One click: zip of every record, PDF and attachment for a clause or period, with a hash manifest |
| AI agents | P2 | Drafting help for RCA, checklists, review minutes, complaint replies, duplicate detection, via the Odoo 20 AI app; humans always confirm |
| Industry packs | P2 | IATF 16949 (8D, PFMEA, control plan, PPAP), AS9100 (FAI, key characteristics, counterfeit parts), ISO 13485 (DHF, complaint reportability), ISO 27001:2022 (SoA, assets, incidents), ISO 22000/HACCP |
| Integrated multi-standard audits | P2 | One audit covering 9001+14001+45001 through Harmonized Structure clause mapping |
| SPC and inspection data | P2 | Control charts on quality-check measurements, with out-of-control signals raising NCRs |
| Design and development (8.3) | P2 | Stage-gated design projects with inputs, outputs, reviews, verification and validation |
| ESG / environmental performance | P2 | 14001 performance indicators from Odoo ESG emissions data |

## Roadmap

This is a fresh build (D1), so the reference app's baseline is built here at the target design instead of being upgraded. The original five phases (v2.1 hardening → packs) become eight, ordered Plan → Support → Operate → Check so each phase builds only on finished ones. Every phase ends with a gate and a stop for the product owner's OK. Calendar dates are set after Phase 0, when real velocity is known; the original dates assumed an existing v2.0 codebase. Team assumption unchanged: two to three Odoo developers plus one ISO lead auditor reviewing content.

```mermaid
flowchart TD
    P0["<b>Phase 0 — Foundation</b><br/>Skeleton, groups, ir.access + access matrix · permits<br/>Workflow, lock, audited, signable mixins · trail entries, sealer, anchors, triggers<br/>Signatures and reopen · settings"]
    G1{{"Gate 1: installs clean on 20.0 CE and EE (PG 16);<br/>access matrix and F1–F4, F7, F9 regression tests green"}}
    P1["<b>Phase 1 — Standards and Plan</b><br/>Editions, clauses, crosswalk · 9001/14001/45001 data add-ons<br/>Readiness, transition assessment · context, interested parties, processes<br/>Risks, opportunities, objectives · change requests · concerns"]
    G2{{"Gate 2: crosswalk reviewed by a lead auditor;<br/>a pilot completes a 9001:2026 gap assessment"}}
    P2["<b>Phase 2 — Support</b><br/>Documents, numbering, approval routes, redline · competence<br/>Communication plan · equipment, calibration, OOT"]
    P3["<b>Phase 3 — Operate</b><br/>NCR, disposition, RCA toolkit, CAPA iterations · recurrence<br/>Complaints · supplier approval, certificates, SCAR · cost of quality"]
    P4["<b>Phase 4 — Check, reports, portal</b><br/>Audit programme, plan, findings · management review<br/>KPI engine, snapshots, dashboard · PDFs, evidence pack · portal"]
    G3{{"Gate 3: a pilot runs audit → NCR → CAPA → MR in the app<br/>and prepares a surveillance audit from it (9001 early access)"}}
    P5["<b>Phase 5 — Scope add-ons and CE bridges</b> → Release 1.0<br/>EMS · OH&S · product, sale/purchase, stock/MRP<br/>hr skills · maintenance · survey · website · spreadsheet"]
    G4{{"Gate 4: every bridge installs alone with its target<br/>and uninstalls cleanly; Release 1.0 on the store"}}
    P6["<b>Phase 6 — Enterprise bridges, AI, offline</b><br/>Quality · Helpdesk · Documents · Knowledge · Sign QES · ESG · Planning<br/>AI agents and MCP tools · offline audit runner"]
    G5{{"Gate 5: pack demand confirmed from store data"}}
    P7["<b>Phase 7 — Industry packs</b><br/>IATF 16949 · AS9100 · ISO 13485 · ISO 27001 · ISO 22000<br/>SPC · design and development · integrated multi-standard audits"]
    P0 --> G1 --> P1 --> G2 --> P2 --> P3 --> P4 --> G3 --> P5 --> G4 --> P6 --> G5 --> P7
    style P1 stroke-width:3px
```

| Phase | Critical gaps closed | Features from the P1/P2 table | Was (original plan) |
| --- | --- | --- | --- |
| 0 Foundation | P0-2, P0-11 | — | Phase 0 |
| 1 Standards and Plan | P0-1, P0-3, P0-4, P0-5, P0-6 | Process map and turtle view | Phase 1 |
| 2 Support | P0-7, P0-9 | Approval routes, numbering/effective date/external/copies/retention, redline | baseline + Phase 2 |
| 3 Operate | P0-8 (core part) | RCA toolkit, recurrence, measurable CAPA, supplier lifecycle | baseline + Phase 2 |
| 4 Check, reports, portal | — | Audit execution, structured MR, KPI engine, evidence pack | baseline + Phase 3 |
| 5 Scope add-ons, CE bridges | P0-8 (stock moves, lot impact), P0-10 | Customer satisfaction (survey) | Phases 2–3 |
| 6 EE bridges, AI, offline | — | Offline mobile auditing, AI agents, ESG | Phase 3 |
| 7 Industry packs | — | Packs, integrated audits, SPC, design and development | Phase 4 |

Phase 1 stays the commercial priority: the transition engine is what every certified customer needs during the transition window, and no Odoo competitor offers it yet. The new 45001 edition is a data add-on update that ships whenever it is published, independent of the phases; until then it is a draft edition behind a banner. Work packages, acceptance checks and status per phase live in `PROGRESS.md`.

## Module architecture

The core is `tk_iso_compliance`. Since D88 (2026-10-26) it also holds the standards data (ISO 9001, 14001, 45001) and EHS, Environment and OH&S, switched on in Settings; every dependency on another Odoo app still sits behind an auto-installing bridge (F9: no core model may reference `hr.*`, `product.*` or `stock.*`), because in the core that app would become a dependency for every customer. Commercially there are three products: ISO Compliance (core and Community connections), the Enterprise connections, and the AI add-on.

```mermaid
flowchart TB
    subgraph CORE["tk_iso_compliance — core (Community; mail, project, portal, resource, uom)"]
        STD["Standards data<br/>ISO 9001 and 14001: 2015 + 2026, crosswalk · ISO 45001: 2018 + Amd 1"]
        EHS["EHS, switched on in Settings<br/>Environment (ISO 14001) · OH&S (ISO 45001) · obligations, emergencies"]
        ENG["Standards engine<br/>editions, clauses, crosswalk, readiness, transition"]
        PLAN["Plan<br/>context, processes, risks, opportunities, objectives, changes"]
        SUP["Support<br/>documents, approval routes, competence, calibration"]
        OPR["Operate<br/>NCR, disposition, RCA, CAPA, complaints, suppliers, concerns"]
        CHK["Check<br/>audits, findings, KPIs, management review, dashboard"]
        INT["Integrity<br/>signatures, hash-chained trail, locks, anchors, ir.access"]
    end
    SCOPE["Industry packs (Phase 7, paid)<br/>IATF 16949, AS9100, ISO 13485, ISO 27001, ISO 22000"]
    CEB["Community connections<br/>product · sale_purchase · stock · mrp · hr (hr_skills) · maintenance<br/>survey · website · spreadsheet dashboards"]
    EEB["Enterprise connections<br/>quality · helpdesk · documents · knowledge<br/>sign · esg · planning · gantt"]
    AI["tk_iso_compliance_ai<br/>opt-in, sold on its own"]
    SCOPE --> CORE
    AI --> CORE
    CEB --> CORE
    EEB --> CORE
```

Arrows point to what each add-on depends on. Everything depends on the core and nothing in the core depends on another app beyond Discuss, Project, Portal, Resource and Units of Measure, so a Community install stays light. Bridges install only when their target app is present.

Why each core dependency: `mail` (chatter, activities, `res.role`), `project` (CAPA and treatment tasks; open decision Q2), `portal` (customer, supplier and auditor pages, `portal.entry` cards), `resource` (people without a user account as `resource.resource`, `res.company.tz` for crons that act at local midnight, working calendars for SLA clocks), `uom` (quantities on NCRs and dispositions; it already arrives through `project` → `analytic`, and it is declared so the core keeps it if Q2 removes `project`).

| Add-on | Kind | Depends on | Auto-install | Edition |
| --- | --- | --- | --- | --- |
| `tk_iso_compliance` | Core: standards engine, context, processes, risks, opportunities, objectives, KPIs, changes, documents, competence, audits, NCR, CAPA, complaints, suppliers, calibration, MR, concerns, integrity, dashboard, portal | `mail`, `project`, `portal`, `resource`, `uom` | — | CE |
| `tk_iso_compliance` (merged, D88) | Also: standards data 9001/14001 (2015, 2026, crosswalk), 45001 (2018 + Amd 1); EHS (compliance obligations, emergency plans and drills), Environment (aspects, register PDF) and OH&S (hazards, incidents, consultation; people are `resource.resource`, D61), switched on in Settings | — | — | CE |
| `tk_iso_compliance_product` | `product_id` on NCR, disposition and complaint (with the unit defaulted from the product); product categories as supplier-approval scope | `product` | yes | CE |
| `tk_iso_compliance_sale_purchase` | NCR smart buttons on SO/PO; supplier approval check on PO confirm | `tk_iso_compliance_product`, `sale`, `purchase` | yes | CE |
| `tk_iso_compliance_stock` | `lot_id` on NCR, disposition and complaint; NCR on transfers and lots; quarantine location; disposition to scrap/return/rework; lot impact for OOT (split from the Phase 5 `tk_iso_compliance_stock_mrp`, D76) | `tk_iso_compliance_product`, `stock` | yes | CE |
| `tk_iso_compliance_mrp` | NCR on manufacturing orders | `tk_iso_compliance_stock`, `mrp` | yes | CE |
| `tk_iso_compliance_quality` | Failed check or alert → NCR; vendor quality rate → supplier evaluation; control points require fit measuring equipment | `tk_iso_compliance_stock`, `quality_control` | yes | EE |
| `tk_iso_compliance_hr` | Employee and job on top of the core's `resource.resource` people and `tk.iso.role`; competence from `hr_skills`; qualification expiry on employee | `hr_skills` | yes | CE |
| `tk_iso_compliance_maintenance` | Calibration as maintenance requests on `maintenance.equipment` | `maintenance` | yes | CE |
| `tk_iso_compliance_survey` | Customer satisfaction and culture surveys | `survey` | yes | CE |
| `tk_iso_compliance_website` | Public speak-up and complaint forms | `website` | yes | CE |
| `tk_iso_compliance_helpdesk` | Ticket → complaint | `helpdesk` | yes | EE |
| `tk_iso_compliance_documents` | Controlled files stored in Documents folders per type | `documents` | yes | EE |
| `tk_iso_compliance_knowledge` | Effective procedures published as read-only articles | `knowledge` | yes | EE |
| `tk_iso_compliance_sign` | Qualified electronic signature option for approvals | `sign` | yes | EE |
| `tk_iso_compliance_esg` | Environmental KPIs from ESG emissions | `esg` | yes | EE |
| `tk_iso_compliance_ai` | Eight agents, their skills and tools; suggestions people accept; read-only MCP tools; requests budget (D84, D85) | `ai_agentic`, `ai_mcp` (PostgreSQL `vector` extension) | no (opt-in: costs credits) | EE |
| `tk_iso_compliance_planning` | Audit teams and calibrations as Planning shifts (D83) | `planning` | yes | EE |
| `tk_iso_compliance_gantt` | Audit and calibration schedules as Gantt charts (D83) | `web_gantt` | yes | EE |
| `tk_iso_compliance_spreadsheet` | Ready-made "ISO Quality" spreadsheet dashboard in its own "Quality" section (D68) | `spreadsheet_dashboard` | yes | CE |
| `tk_iso_pack_iatf16949`, `tk_iso_pack_as9100`, `tk_iso_pack_iso13485`, `tk_iso_pack_iso27001`, `tk_iso_pack_iso22000` | Paid industry packs | `tk_iso_compliance` (+ bridges) | — | CE/EE |

The standards add-ons are generated from one table, `tools/standards_content.py`, by `tools/build_standards_data.py`: a lead auditor corrects the table and the XML is regenerated, never edited by hand. Every edition ships with `content_reviewed = False` until that review (Gate 2), and the screens say so.

Bridge `depends` list both `tk_iso_compliance` (or the bridge they build on) and the target app; `auto_install: True` installs it only when every dependency is present. Enterprise technical names (`esg`, `ai`, `ai_mcp`, `quality_control`, `helpdesk`, `documents`, `knowledge`, `sign`, `planning`, `web_gantt`) are verified in `ent_20`. Note `esg` itself depends on `account_reports` and `accountant_knowledge`, so the ESG bridge only appears on accounting-enabled databases.

### Core add-on layout

```
tk_iso_compliance/
├── __init__.py  __manifest__.py
├── security/  groups.xml (app category, privileges, groups)  ir.access.csv
├── data/      sequences.xml  activity_types.xml  mail_templates.xml  ir_cron.xml
│              risk_matrix_default.xml  portal_entry_data.xml
├── models/
│   ├── mixins/  iso_clause_mixin.py  iso_lock_mixin.py  iso_signable_mixin.py
│   │            iso_audited_mixin.py  iso_workflow_mixin.py  iso_cost_mixin.py
│   ├── standards/  iso_standard.py  iso_standard_edition.py  iso_clause.py
│   │               iso_clause_map.py  iso_company_standard.py  iso_clause_applicability.py
│   │               iso_transition_assessment.py
│   ├── context/    iso_context_issue.py  iso_interested_party.py  iso_process.py  iso_policy.py
│   ├── planning/   iso_risk.py  iso_opportunity.py  iso_risk_matrix.py  iso_objective.py
│   │               iso_kpi.py  iso_change_request.py  iso_concern.py
│   ├── support/    iso_document*.py  iso_approval_route.py  iso_role.py  iso_competence*.py
│   │               iso_communication.py  iso_equipment.py  iso_calibration.py  iso_oot_assessment.py
│   ├── operation/  iso_nonconformity.py  iso_nc_disposition.py  iso_rca.py  iso_capa.py
│   │               iso_complaint.py  iso_supplier_*.py  iso_scar.py
│   ├── evaluation/ iso_audit*.py  iso_audit_finding.py  iso_management_review.py
│   │               iso_kpi_snapshot.py  iso_readiness.py (SQL view)
│   ├── integrity/  iso_signature.py  iso_audit_log.py  iso_audit_seal.py  iso_anchor.py
│   │               iso_evidence_share.py
│   ├── res_partner.py  res_users.py  res_company.py  res_config_settings.py  project_task.py
├── tools/     permits.py (F1: ContextVar permits and the actor of a write)  integrity.py (hashing, trail values, DB guard)
├── wizard/    iso_sign_wizard (also reopens)  iso_generate_ncr  iso_transition_wizard
│              iso_evidence_pack_wizard  iso_disposition_wizard
├── report/    *.xml (QWeb)
├── controllers/  portal.py  public_concern.py  evidence_pack.py
├── views/     one file per model + menus.xml + res_config_settings_views.xml
├── static/src/  dashboard/  widgets/ (risk_matrix, clause_tree, fishbone, readiness_bar,
│                signature_badge)  portal/  scss/
├── static/tests/  Hoot unit tests (bundle web.assets_unit_tests)
├── tests/     common.py  test_*.py  test_access_matrix.py + access_matrix.py  test_static.py
├── i18n/      tk_iso_compliance.pot  *.po
├── demo/      iso_demo.xml (hold-tag NCR story, a <function> that moves records through _iso_move — F2)
└── static/description/  icon.png  icon.svg  index.html  img/ (store page images)
```

No `migrations/` folder while the app is fresh-install only (D1). Each phase adds only its own folders and files.

### Manifest (core)

```python
# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance | ISO 9001 | ISO 14001 | ISO 45001 | Integrated Management System",
    'summary': """ISO management system with edition transitions, audits, NCR, CAPA and a sealed audit trail""",
    'description': """
     - ISO 9001, 14001 and 45001, 2015 and 2026 editions, clause crosswalks and transition assessments.
     - ...
    """,
    'category': 'Supply Chain/Quality',
    'version': '20.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['mail', 'project', 'portal', 'resource', 'uom'],
    'data': [
        # Security
        'security/groups.xml',
        'security/ir.access.csv',
        # Data
        'data/sequence.xml',
        'data/activity_types.xml',
        'data/ir_cron.xml',
        # Wizard, Views, Reports
        # Menu
        'views/menus.xml',
        # Mail Template
        'data/mail_templates.xml',
    ],
    'demo': [
        'demo/iso_demo.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_iso_compliance/static/src/**/*',
            ('remove', 'tk_iso_compliance/static/src/portal/**/*'),
        ],
        'web.assets_frontend': [
            'tk_iso_compliance/static/src/portal/**/*',
        ],
        'web.assets_unit_tests': [
            'tk_iso_compliance/static/tests/**/*',
        ],
    },
    'images': ['static/description/banner.gif'],
    'license': 'OPL-1',
    'installable': True,
    'application': True,
    'auto_install': False,
    'currency': 'USD',
}
```

No `post_init_hook`: hooks run on fresh installs only, so the PostgreSQL triggers that protect the trail are created in the trail models' `init()`, which runs on every install and upgrade (F3, see Record integrity). The app has its own category ("ISO Compliance") for its groups, created in `security/groups.xml`, as other TechKhedut apps do. `'price'` is added at Release 1.0 (priced against the reference app); until then the manifest carries only `'currency'`.

## Data model

About 70 models in the core counting line and child models (needs, bands, measurements, plan lines, impacts, route steps, causes, MR inputs and outputs, cost entries), grouped by the Harmonized Structure clauses they serve. Names use our own `tk.iso.` namespace (D1, D2). SQL constraints use Odoo 20's `models.Constraint` / `models.UniqueIndex` class attributes, not `_sql_constraints`.

### Shared mixins

| Mixin | Fields | Behaviour |
| --- | --- | --- |
| `tk.iso.clause.mixin` | `clause_ids` (M2M `tk.iso.clause`), `iso_edition_ids` (computed: editions the company runs, used as the clause domain) | Feeds readiness through the `tk_iso_clause_evidence` SQL view, rebuilt by every model's `init()` that uses the mixin, so later modules extend it |
| `tk.iso.workflow.mixin` | `state` (readonly, `copy=False`), `state_date`, `_iso_transitions`, `_iso_initial_state` (class attributes) | Single `_iso_move(to_state)` entry point: allowed-transition check, `_iso_guard_<state>()`, optional signature, trail event. `create` forces `_iso_initial_state`, `write` refuses any `state` change without a transition permit (F1, F2) |
| `tk.iso.lock.mixin` | `is_locked` (computed from `_iso_locked_states`) | `write`/`unlink` raise `UserError` on locked records unless a **reopen permit** for those exact records is active (F1); whitelisted fields (`message_*`, `activity_*`, evidence attachments) stay writable |
| `tk.iso.signable.mixin` | `signature_ids` (O2M via `res_model`/`res_id`), `signature_status` (not stored) | `action_iso_sign(meaning)` opens the sign wizard; status shows Valid / Broken if signed fields changed |
| `tk.iso.audited.mixin` | `_iso_audited_fields` (class tuple) | `create`/`write`/`unlink` insert one hashed trail entry per record with old→new values; no lock, no chain update at write time (F4) |
| `tk.iso.cost.mixin` | `cost_total`, `cost_count`, `cost_waived` (computed from `tk.iso.cost.entry` by `res_model`/`res_id`) | Cost of quality per record; entries stay addable after the record is closed |

Every business model also inherits `mail.thread`, `mail.activity.mixin`, has `company_id` (required, `check_company=True` on relations, `_check_company_auto = True`), `active`, an `owner_id`, a `name` from an `ir.sequence` per company, and optional `process_id`.

### Standards engine (clauses 4–10, all standards)

| Model | Key fields | Constraints and notes |
| --- | --- | --- |
| `tk.iso.standard` | `code` ("9001"), `name`, `family` (quality, environment, ohs, infosec, food, medical, automotive, aerospace) | `code` unique |
| `tk.iso.standard.edition` | `standard_id`, `year`, `status` (draft, current, superseded, withdrawn), `published_on`, `transition_ends_on`, `supersedes_id` | One `current` per standard; draft editions shown with a banner |
| `tk.iso.clause` | `edition_id`, `number` ("6.3"), `title` (translate), `parent_id` + `parent_path`, `hs_ref` (Harmonized Structure key), `guidance` (HTML, own words), `licensed_text` (HTML, customer-pasted, never shipped), `documented_info` (none, maintain, retain), `sequence` | `unique(edition_id, number)`; natural sort on number via a padded `sort_key` |
| `tk.iso.clause.map` | `from_clause_id`, `to_clause_id`, `relation` (same, reworded, strengthened, new, moved, split, merged, removed), `note` | Drives transition assessment and cross-standard audits |
| `tk.iso.company.standard` | `company_id`, `standard_id`, `edition_id` (edition in force), `target_edition_id` (set only while transitioning), `transition_ends_on`, `scope_statement`, `certification_body_id` (partner), `certificate_no`, `certificate_expiry`, `next_surveillance_on`, `state` (implementing, certified, transitioning, suspended, withdrawn) | "Standards we run". `UniqueIndex("(company_id, standard_id) WHERE active")`: one live row per standard, holding both editions during a transition (F8). `target_edition_id` must belong to the same standard and differ from `edition_id` |
| `tk.iso.clause.applicability` | `company_standard_id`, `clause_id` (from `edition_id` or `target_edition_id`), `applicable`, `justification`, `owner_id`, `readiness` and `evidence_count` (not stored, read from the `tk.iso.readiness` SQL view) | `unique(company_standard_id, clause_id)`; justification required when not applicable |
| `tk.iso.transition.assessment` | `company_standard_id`, `from_edition_id`, `to_edition_id` (copied from the company standard at start), `line_ids` (clause, relation, finding, action task, status), `progress`, `state` | Generated from `tk.iso.clause.map`; on `transitioned` it moves `target_edition_id` into `edition_id` and clears the target |

### Context, leadership, planning (4, 5, 6)

| Model | Key fields | Notes |
| --- | --- | --- |
| `tk.iso.context.issue` | `kind` (internal, external), `pestle`, `swot`, `climate_relevant`, `description`, `effect`, `owner_id`, `process_id`, `review_on` | The climate determination itself (`climate_relevant` yes/no + reasoning) lives on the company standard and is a guard for "certified" |
| `tk.iso.interested.party` | `name`, `partner_id`, `category`, `influence`, `relevant`, `need_ids` (`tk.iso.interested.party.need`: need, kind, source, becomes_obligation, climate_related), `review_on` | A legal need is always an obligation; obligations feed EMS/OH&S legal registers |
| `tk.iso.process` | `code`, `kind`, `parent_id`, `owner_id`, `purpose`, `io_ids` (`tk.iso.process.io`: direction, what, other process or external party), `resource_note`, `people_note`, `method_note`, `risk_ids`, `opportunity_ids`, `objective_ids` | Turtle form; `process_id` on context issues, risks, opportunities, objectives and concerns. `document_ids` (Phase 2) and `kpi_ids` (Phase 4) join later |
| `tk.iso.policy` | `kind` (quality, environment, ohs, integrated), `statement`, `communicated_on`, `audience_note`, `previous_id` | Approved by signature; never reopened: a change is a new revision, and approving it supersedes the previous one. Phase 2 adds the link to its controlled document |
| `tk.iso.risk.matrix` | `size` (3–5), `band_ids` (min, max, level, colour token), `company_id` | One active per company |
| `tk.iso.risk` | `source_ref` (issue, party, process, change, hazard, aspect), `likelihood`, `impact`, `inherent_score`, `control_ids`, `residual_likelihood`, `residual_impact`, `residual_score`, `level`, `treatment` (avoid, reduce, transfer, accept), `acceptance_signed`, `review_on` | Accept requires a signature from Quality Manager |
| `tk.iso.opportunity` | `benefit`, `feasibility`, `priority_score`, `decision` (pursue, defer, reject), `action_ids`, `realised_outcome` | Separate menu and KPI |
| `tk.iso.kpi` | `code`, `model_id`, `date_field_id`, `domain`, `measure` (count, sum, avg, ratio with `numerator_domain`), `field_id`, `period`, `direction`, `target`, `unit`, `owner_id`, `approved_by`, `approved_on` | Computed server-side with `_read_group`. **F6:** `model_id`, `domain`, `field_id` and `owner_id` are writable by `group_iso_manager` only, `model_id` must be in the admin-maintained allowlist (default: `tk.iso.*` plus operational models of installed bridges; never `hr.*`, `res.users`, `account.*` unless an admin adds them), and any change clears the approval. On screen the KPI is evaluated as the viewing user; scheduled measurements run as the approving manager and store only the aggregate |
| `tk.iso.objective` | `kpi_id` or manual, `target`, `direction`, `measurement_ids` (date, value, note), `plan_ids` (what, resources, who, when, how evaluated: 6.2.2) | Progress from last measurement |
| `tk.iso.change.request` | `change_type`, `reason`, `impact_ids` (area, assessment, required action), `document_ids`, `affected_process_ids`, `planned_on`, `implemented_on`, `verification_result`, `state` | Opening a revision can require an approved change |
| `tk.iso.concern` | `category` (quality, ethics, safety, environment, other), `anonymous`, `reporter_id`, `follow_up_token`, `description`, `triage_level`, `assignee_id`, `outcome`, `reporter_feedback_on` | Reporter identity field-protected; see Security |

### Support (7)

| Model | Key fields | Notes |
| --- | --- | --- |
| `tk.iso.document.type` | `prefix`, `sequence_id` (no-gap, per type), `approval_route_id`, `review_months`, `retention_years`, `requires_change_request`, `training_required`, `external` | Numbering like `QP-PUR-004`; every company gets Manual, Procedure, Work Instruction, Form, Policy and External Document plus a "Standard approval" route |
| `tk.iso.document` | `type_id`, `code`, `title`, `process_id`, `owner_id`, `current_version_id`, `effective_version_id`, `external` (with `issuer`, `edition_ref`, `external_url`), `review_on`, `audience_user_ids`, `audience_group_ids`, `distribution_ids`, `change_request_ids` | Baseline (reference parity), extended; status follows the versions |
| `tk.iso.document.version` | `revision`, `body` (HTML) or `file` (Binary), `checksum`, `change_summary`, `change_request_id`, `author_id`, `reviewer_id`, `state` (draft, review, approval, approved, effective, superseded, obsolete), `effective_on` | Locked from approved; checksum signed. External versions go draft → effective |
| `tk.iso.approval.route` / `.step` | `mode` (sequential, parallel); step: `sequence`, `user_id` or `group_id`, `quorum` | Each step copied to a `tk.iso.document.approval` line per version; every approval is an "approved" signature. Delegation via `tk.iso.delegation` (user, delegate, from, to) |
| `tk.iso.document.ack` | `version_id`, `user_id`, `state`, `acked_on` | Baseline; unique(version, user); pending ones are dropped when the version is replaced. Quiz score comes with the survey bridge |
| `tk.iso.document.distribution` | `copy_no`, `holder`, `location`, `version_id`, `issued_on`, `retrieved_on`, `outdated` | Controlled hard copies; an activity asks the owner to retrieve outdated ones |
| `tk.iso.retention.rule` | `model_id`, `date_field_id`, `years`, `legal_hold` | Flags records past retention (weekly activity, list); never deletes. Disposal (archive, purge request) comes in Phase 4, below |
| `tk.iso.role` | `name`, `process_ids`, `resource_ids`, `requirement_ids` | Job or role inside the management system; the hr bridge links it to `hr.job` (F9) |
| `tk.iso.competence` / `.requirement` | catalogue: `name`, `kind`, `validity_months`; requirement: `role_id`, `competence_id`, `level` (basic, competent, expert), `mandatory` | Bridge maps to `hr.skill` and `hr.skill.level` |
| `tk.iso.qualification` | `resource_id` (`resource.resource`, so people without a user count), `competence_id`, `level`, `obtained_on`, `expires_on` (from the validity), `evidence_ids`, `assessed_by_id` | Expiry notices at 60, 30 and 7 days, once each; the hr bridge adds `employee_id` through `hr.employee.resource_id` (F9) |
| `tk.iso.competence.matrix` | SQL view: role × person × required competence → met, expiring, below level, expired, missing | Role form shows the gap count |
| `tk.iso.training.session` | `name`, `competence_id`, `level`, `document_ids`, `attendee_ids` (`resource.resource`), `held_on`, `effectiveness_due_on`, `effectiveness_result`, `effective` | planned → held (qualifications created) → evaluated; closes the 7.2 loop |
| `tk.iso.auditor.qualification` | `user_id`, `standard_ids`, `lead`, `valid_until`, `evidence_ids` | Used by audit planning in Phase 4 |
| `tk.iso.communication` | `subject`, `direction`, `audience`, `channel`, `frequency`, `owner_id`, `last_done_on`, `review_on` | 7.4 plan; "Done Today" sets the next due date from the frequency |
| `tk.iso.equipment` | `code`, `kind`, `location`, `range_text`, `unit`, `tolerance`, `uncertainty`, `interval_days`, `next_due_on`, `calibration_status` (ok, due, overdue, never), `state` (in service, out of tolerance, out of service), `left_service_on` | Baseline (reference parity), extended |
| `tk.iso.calibration` | `equipment_id`, `performed_on`, `external`, `lab_id`, `certificate_no`, `certificate_file`, `traceability`, `as_found_error`, `as_left_error`, `tolerance_used`, `result` (pass, adjusted, oot), `left_in_tolerance` | Out of tolerance as found creates a `tk.iso.oot.assessment` |
| `tk.iso.oot.assessment` | `calibration_id`, `window_from` (previous calibration), `window_to` (this one, or the day it left service), `affected_note`, `decision`, `decision_note` | Decided with a "verified" signature; required before equipment returns to service. Structured links to checks, lots and MOs (`affected_ref_ids`) and `ncr_id` come with Phase 3 and the bridges |

### Operation (8)

| Model | Key fields | Notes |
| --- | --- | --- |
| `tk.iso.nonconformity` | `source` (audit, complaint, supplier, process, product, incident, concern, calibration, other), `nc_type` (product, process, system), `severity`, `clause_ids`, `reference` (Reference field; selectable models grow as bridges install), `item_ref` + `item_description` + `qty_affected` + `uom_id`, `containment`, `containment_verified` (by, on), `rca_id` or `no_rca_reason` (minor only), `recurrence_of_id`, `capa_ids`, `disposition_ids`, `scar_ids`, `complaint_id` / `concern_id` / `oot_assessment_id`, cost mixin | Core has no product fields; `tk_iso_compliance_product` adds `product_id`, `tk_iso_compliance_stock_mrp` adds `lot_id` (F9). Repeats (same item reference, same process and type, same partner, or same cause category in the same process within the window) link to the latest earlier NCR and raise the severity one level, once |
| `tk.iso.nc.disposition` | `nc_id`, `item_description`, `qty`, `uom_id`, `decision` (use_as_is, rework, repair, regrade, scrap, return, concession), `concession_ref`, `reason`, `approved_by_id` (from the signature), `executed_on`, `execution_note`, `reverified`, `execution_ref` (Reference) | Approval is a signature ("approved"); rework and repair need conformity verified again. Product bridge adds `product_id`; stock bridge adds `lot_id`, `stock_move_id` and executes the move |
| `tk.iso.rca` / `tk.iso.rca.cause` | `method` (five_whys, fishbone, eight_d, is_is_not), `problem`, `team_ids`, `why_ids` / `cause_ids` (lines: `kind`, 6M `category`, `verified`, `root_cause`, `evidence`), is/is-not fields, 8D D5–D8, `conclusion`, `root_cause_category` | One per NCR, complaint or SCAR. Concluded only with verified root causes; lines lock with the analysis. Fault tree and sub-causes (`parent_id`) are not built |
| `tk.iso.capa` / `tk.iso.capa.iteration` | `action_type` (correction, corrective, improvement, risk_action), `nc_id` / `complaint_id` / `scar_id` / `risk_id` / `opportunity_id` (`mr_id` in Phase 4), `task_ids`, `due_date`, `implemented_on`, `effectiveness_criterion`, `effectiveness_check_on`, `effectiveness_direction` + `target` + `unit`, `effectiveness_value`, `effectiveness_result`, `iteration`; iterations keep each failed check | "preventive" is called "Risk action". The KPI link (`effectiveness_metric_kpi_id`) comes with the KPI engine in Phase 4 |
| `tk.iso.complaint` | `partner_id`, `channel`, `received_at`, `ack_due_at`, `acknowledged_at`, `response_due_on`, `order_ref`, `item_ref`, `severity`, `justified`, `response` (HTML), `responded_at`, `customer_reaction`, `rating`, `deadline_missed`, `nc_id`, `rca_id`, `capa_ids`, cost mixin | Deadlines from Settings; acknowledgment and answer emailed from templates. Product and stock bridges add `product_id`, `lot_id` (F9) |
| `tk.iso.supplier.approval` | `partner_id`, `scope_note`, `conditions`, `critical`, `valid_until`, `reason`, state (evaluating, approved, conditional, probation, disqualified), `certificate_ids`, `evaluation_ids` | One per supplier and company; approving is signed. Product bridge adds `product_category_ids` as structured scope; PO warning or block per setting (sale/purchase bridge) |
| `tk.iso.supplier.certificate` | `approval_id`, `name`, `standard_id`, `number`, `issuer`, `issued_on`, `expires_on`, `file` | Expiry notices at 60/30/7 days (activity and email to the supplier) |
| `tk.iso.supplier.evaluation` | quality, delivery and responsiveness scores (0–100) with weights copied from Settings, `total_score`, `grade` (A–D) | Below the minimum score: an activity suggests probation. Quality checks as a source come with the Quality bridge |
| `tk.iso.scar` | `partner_id`, `contact_id`, `nc_id`, `problem`, `requested_response_by`, `sent_on`, `supplier_containment`, `supplier_root_cause`, `supplier_actions`, `rca_id`, `review_note`, `verification_note`, `capa_ids`, cost mixin | Request emailed; accepting the answer is signed "approved", closing is signed "verified". Supplier portal answers in Phase 4 |
| `tk.iso.cost.entry` | `res_model` + `res_id` (optional), `date`, `category` (prevention, appraisal, internal_failure, external_failure), `description`, `amount`, `process_id`, `source` | The cost mixin (NCR, complaint, SCAR, CAPA) rolls entries up; visible to managers and top management only |

### Performance evaluation and improvement (9, 10)

| Model | Key fields | Notes |
| --- | --- | --- |
| `tk.iso.audit.programme` | `year`, `company_standard_ids`, `audit_ids`, `frequency_basis` (fixed, risk_based) | Risk-based proposes frequency per process |
| `tk.iso.audit` | `party` (first, second, third), `audit_type` (system, process, product, supplier, transition), `scope`, `criteria_clause_ids`, `team_ids` (user, role lead/auditor/observer/expert, `independence_ok`), `plan_html`, `opening_at`, `closing_at`, `line_ids`, `finding_ids`, `compliance_rate` | Baseline (reference parity), extended |
| `tk.iso.audit.line` | `clause_id`, `question`, `score` (compliant, nc, observation, na, not_scored), `evidence_note`, `attachment_ids` | Baseline |
| `tk.iso.audit.finding` | `audit_id`, `line_id`, `grade` (major, minor, observation, ofi, positive), `clause_id`, `statement`, `evidence`, `nc_id` | New; NC grades must produce an NCR |
| `tk.iso.auditor.qualification` | `user_id`, `standard_ids`, `lead`, `valid_until`, `evidence` | Independence: auditor ≠ owner of audited process |
| `tk.iso.management.review` | `period_from`, `period_to`, `attendee_ids`, `input_ids` (item code per 9.3.2, content, snapshot_json), `output_ids` (kind per 9.3.3, decision, capa/change/task link), `minutes_signed` | Inputs pre-generated from a template |
| `tk.iso.kpi.snapshot` | `company_id` (the scope), `kind` (scheduled, on_demand), `period`, `date_from`, `date_to`, `values_json`, `hash`, `taken_by`, `taken_at` | Immutable; MR and digest reference a specific snapshot. Unique `(scope, period)` only for `kind = scheduled`, so on-demand snapshots never collide (F10) |

### Integrity

| Model | Key fields | Notes |
| --- | --- | --- |
| `tk.iso.signature.meaning` | `name`, `code`, `sequence` | Data records (authored, reviewed, approved, verified, closed, accepted, reopened); Settings pick which ones need a signature |
| `tk.iso.signature` | `res_model`, `res_id`, `res_name`, `user_id` (`ondelete='restrict'`), `meaning_id`, `reason`, `method` (password, password_totp, sign_qes), `signed_at` (UTC), `payload_hash` | Insert-only (DB trigger); `create` requires a sign permit that only the wizard opens (F1) |
| `tk.iso.signature.attempt` | `user_id`, `at`, `success`, `ip` | Lockout source |
| `tk.iso.audit.log` | `company_id`, `at`, `user_id`, `actor_kind` (user, cron, agent, mcp, portal, public), `actor_ref`, `res_model`, `res_id`, `event`, `payload_json`, `entry_hash`, `seal_id` | `_log_access = False`; insert-only except the single `seal_id` NULL → value update the sealer makes (F3, F4); FKs `ondelete='restrict'`; indexes `(res_model, res_id)` and partial `(company_id, id) WHERE seal_id IS NULL` |
| `tk.iso.audit.seal` | `company_id`, `seq`, `sealed_at`, `first_log_id`, `last_log_id`, `entry_count`, `entries_hash`, `prev_hash`, `hash` | Insert-only; `unique(company_id, seq)`; written only by the sealer cron (F4) |
| `tk.iso.anchor` | `company_id`, `date`, `seal_seq`, `seal_hash`, `exported_to`, `exported_at` | Daily external anchor of the latest seal |
| `tk.iso.evidence.share` | `partner_id`, `scope_json` (model → domain), `expires_at`, `token_hash`, `view_count` | External auditor access; every view logged to the trail |

### EMS and OH&S add-ons

| Model | Add-on | Key fields |
| --- | --- | --- |
| `tk.iso.env.aspect` | EMS | `activity`, `aspect`, `impact`, `condition` (normal, abnormal, emergency), `lifecycle_stage`, `significance_score`, `significant`, `control_ids`, `obligation_ids` |
| `tk.iso.compliance.obligation` | EMS (shared by OH&S) | `source` (law, permit, customer, voluntary), `reference`, `requirement`, `applies_to`, `evaluation_ids` (date, result, evidence, evaluator), `next_evaluation_on` |
| `tk.iso.emergency.plan` / `tk.iso.emergency.drill` | EMS, OH&S | Scenario, response, resources; drill date, result, lessons → CAPA |
| `tk.iso.ohs.hazard` | OH&S | `activity`, `hazard`, `exposed_group`, `psychosocial` flag, risk scores, `control_level` (elimination, substitution, engineering, administrative, PPE) |
| `tk.iso.ohs.incident` | OH&S | `kind` (near miss, first aid, medical, lost time, illness, dangerous occurrence), `occurred_at`, `employee_ids`, `lost_days`, `reportable`, `investigation_rca_id`, `nc_id` |
| `tk.iso.ohs.consultation` | OH&S | `topic`, `held_on`, `worker_rep_ids`, `non_managerial`, `outcome` |

## Workflows and state machines

Every stateful model moves through one method, `_iso_move()`, so guards, signatures, locks and the audit log apply the same way from a button, an import, an automation rule, an AI agent or the external API.

```mermaid
flowchart LR
    R["Raise NCR<br/>audit, complaint, check,<br/>incident, concern, OOT"] --> C["Contain<br/>containment verified,<br/>product dispositioned"]
    C --> F["Find root cause<br/>5 Whys, fishbone, 8D;<br/>causes verified"]
    F --> P["Plan CAPA<br/>tasks, effectiveness<br/>criterion, check date"]
    P --> I["Implement<br/>project tasks done;<br/>check date reached"]
    I --> E{"Effective?<br/>result vs target"}
    E -- yes --> X["Close NCR<br/>signature, then lock;<br/>evidence still added"]
    E -- "no: re-plan, iteration + 1" --> P
    G["Guard<br/>blocked while any CAPA<br/>or disposition is open"] -.- X
```

The loop is the heart of the product: an ineffective CAPA sends the team back to planning with a new iteration instead of closing on hope.

| Model | States | Guards (enforced in `_iso_guard_<state>`) | Signature | Locked in |
| --- | --- | --- | --- | --- |
| NCR | draft → contained → investigating → action → verifying → closed; cancelled | contained: containment text; investigating → action: RCA conclusion; closed: every CAPA effective, every disposition executed, costs entered or waived | close, reopen | closed |
| CAPA | draft → planned → in_progress → implemented → checking → effective; not_effective → planned (iteration +1) | planned: criterion + check date; implemented: all tasks done; effective: measured result recorded | verify, reopen | effective |
| Document version | draft → review → approval → approved → effective → superseded / obsolete | review: reviewer set; approval: every route step complete; approved needs change request if type requires it; effective on `effective_on` (cron) | each route step, obsolete | approved onward |
| Audit | draft → planned → in_progress → reporting → closed | planned: team, scope, independence ok; in_progress: opening meeting time; reporting: no line not_scored; closed: every NC finding linked to an NCR | report sign-off | closed (evidence and NCR creation still allowed) |
| Change request | draft → assessing → approval → implementing → verifying → closed; rejected | approval: every impact line assessed; closed: verification result | approve, close | closed |
| Complaint | new → acknowledged → investigating → responded → closed; reopened | acknowledged within SLA (breach logged, not blocked); responded: response text | close | closed |
| Risk | identified → assessed → treating → monitoring → closed | assessed: scores; monitoring: treatment actions done; accept treatment needs signature | accept, close | closed |
| Calibration / equipment | ok → due → overdue; any → oot → out_of_service → ok | back to ok from oot: OOT assessment decided | OOT decision | calibration records always |
| Management review | draft → scheduled → held → closed | held: every mandatory input present; closed: outputs have owners | minutes | closed |
| Concern | received → triage → investigating → resolved → closed | closed: outcome + feedback sent (anonymous via token page) | — | closed |
| Transition assessment | draft → in_progress → ready → transitioned | transitioned: no open lines, edition switched on company standard | approve | transitioned |

### Permits (F1)

The client controls `env.context` completely: any JSON-RPC call can send `context={"iso_transition": True}`. So no guard, lock, signature or trail decision may ever depend on a context key. Elevated steps use **permits** instead: a Python `ContextVar` that only server code can set, scoped to exact records and to one `with` block.

```python
# tools/permits.py
from contextlib import contextmanager
from contextvars import ContextVar

_PERMITS = ContextVar("iso_permits", default=())
_ACTOR = ContextVar("iso_actor", default=None)     # ("agent", id) / ("mcp", tool) / ("cron", id); never from context


@contextmanager
def iso_permit(kind, records):
    """Allow `kind` on exactly `records` until the block ends.

    kind: "transition", "reopen", ("signed", meaning), "sign", "seal".
    """
    token = _PERMITS.set(_PERMITS.get() + ((kind, records._name, frozenset(records.ids)),))
    try:
        yield
    finally:
        _PERMITS.reset(token)


def has_permit(kind, records):
    return any(
        k == kind and model == records._name and set(records.ids) <= ids
        for k, model, ids in _PERMITS.get()
    )
```

- JSON-RPC and XML-RPC can only deliver JSON/XML values, and permits are not in `env.context`, so a client cannot create or imitate one. They are never copied into returned actions and they expire when the block exits, even on an exception.
- Each Odoo request and cron job runs in its own thread, and each thread starts with an empty `ContextVar` context, so permits never leak between users.
- The actor of a write (agent, MCP tool, cron, portal, public form) is set the same way by the code that starts the work (the AI bridge's `_ai_tool_run` override, the cron entry points, the portal controllers) and is copied into every trail entry. `iso_agent_id` in the context is ignored.

### Transition engine

```python
class IsoWorkflowMixin(models.AbstractModel):
    _name = "tk.iso.workflow.mixin"
    _description = "ISO workflow"
    _iso_transitions = {}          # {"draft": ("contained", "cancelled"), ...}
    _iso_initial_state = "draft"
    _iso_sign_on = {}              # {"closed": "close"}  state -> signature meaning

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["state"] = self._iso_initial_state         # F2: imports, RPC and portal never create a closed record
        return super().create(vals_list)

    def write(self, vals):
        if "state" in vals and not has_permit("transition", self):
            if len(vals) > 1:
                raise UserError(_("Change the status on its own, then edit the other fields."))
            for rec in self:                                # kanban drags, offline replays, imports, API
                rec._iso_move(vals["state"])
            return True
        return super().write(vals)

    def _iso_move(self, to_state, reason=None):
        for rec in self:
            if to_state not in rec._iso_transitions.get(rec.state, ()):
                raise UserError(_("%(model)s %(name)s cannot go from %(a)s to %(b)s.", ...))
            guard = getattr(rec, f"_iso_guard_{to_state}", None)
            if guard:
                guard()                                     # raises ValidationError with the reason
            meaning = rec._iso_sign_on.get(to_state)
            if meaning and rec._iso_signature_required(meaning) and not has_permit(("signed", meaning), rec):
                raise UserError(_("This step needs a signature."))   # only the sign wizard opens that permit
            old = rec.state
            with iso_permit("transition", rec):
                rec.write({"state": to_state, "state_date": fields.Datetime.now()})
            rec.env["tk.iso.audit.log"]._append(rec, "transition", {"from": old, "to": to_state, "reason": reason})
```

- `create` forces the initial state, `state` is `readonly=True, copy=False`, and `write` routes any state change made without a transition permit through `_iso_move`, so imports, API calls, kanban drags, offline replays and AI agents meet the same guards (F1, F2).
- Buttons call `action_<state>()` methods that wrap `_iso_move`; when a signature is needed they return the sign wizard. The wizard checks credentials, creates the signature inside a `"sign"` permit, then calls `_iso_move` inside `iso_permit(("signed", meaning), rec)`. Nothing else can reach a signed state.
- Automatic transitions (document effective date, calibration due) run in crons through the same method with `reason="scheduled"` and actor `("cron", id)`.
- Demo data is created in the initial state and moved by a `<function>` that calls `_iso_move`, so the demo exercises every guard instead of writing `state` directly.
- `statusbar_visible` stays plain XML; a test compares it with each model's `_iso_transitions` so the UI and the rules never drift (F10).

## Security model

All access lives in one `security/ir.access.csv`: rows with a group grant access (OR-ed), rows without a group restrict everyone (AND-ed). `ir.model.access` and `ir.rule` no longer exist in Odoo 20, so there is nothing else to write. Code checks rights with `has_access(op)` / `check_access(op)`; `check_access_rights` and `check_access_rule` are gone.

### Groups

| Group (XML id) | Implies | Can do |
| --- | --- | --- |
| `group_iso_reader` | `base.group_user` | Read effective documents, acknowledge, raise concerns, NCRs and suggestions, see own training |
| `group_iso_user` | reader | Create/edit NCRs, CAPA tasks, complaints, risks in own processes |
| `group_iso_process_owner` | user | Own processes, objectives, risks; approve CAPA plans for their process |
| `group_iso_doc_controller` | user | Document types, numbering, distribution, publishing; cannot approve content they authored |
| `group_iso_auditor` | user | Programmes, audits, findings, supplier evaluations |
| `group_iso_top_management` | reader | Read everything incl. cost; sign policy, MR minutes, risk acceptance |
| `group_iso_manager` | auditor, process owner, doc controller | Everything except configuration of integrity settings |
| `group_iso_admin` | manager | Settings, standards data, signature policy, reopen rights, anchors |
| `base.group_portal` (scoped) | — | Read only. Customers: own complaints; suppliers: own SCARs, evaluations, certificates. Every portal write goes through a controller (F5). External auditors use evidence-share tokens, not portal accounts |

On the user form Odoo 20 shows one dropdown per `res.groups.privilege`, so a user can hold only one group of each privilege. The linear levels (Reader → User → Manager → Administrator) therefore share the privilege "ISO Compliance", and each role a user may combine (Process Owner, Document Controller, Auditor, Top Management) has its own privilege with a single group.

Segregation of duties is enforced in guards, not only groups: an author cannot be the approver of the same version, an auditor cannot audit a process they own, a signer cannot sign twice with two meanings on one step.

### `ir.access.csv` pattern

```csv
id,name,model_id,group_id/id,operation,domain
access_iso_ncr_reader,NCR reader,tk.iso.nonconformity,tk_iso_compliance.group_iso_reader,rc,"[('create_uid', '=', user.id)]"
access_iso_ncr_user,NCR user,tk.iso.nonconformity,tk_iso_compliance.group_iso_user,cru,
access_iso_ncr_manager,NCR manager,tk.iso.nonconformity,tk_iso_compliance.group_iso_manager,crud,
restrict_iso_ncr_company,NCR company,tk.iso.nonconformity,,crud,"[('company_id', 'in', company_ids)]"
access_iso_doc_reader,Effective docs,tk.iso.document.version,tk_iso_compliance.group_iso_reader,r,"[('state', 'in', ('effective',))]"
access_iso_doc_user,Docs user,tk.iso.document.version,tk_iso_compliance.group_iso_user,r,
access_iso_doc_ctrl,Docs controller,tk.iso.document.version,tk_iso_compliance.group_iso_doc_controller,cru,
access_iso_complaint_portal,Own complaints,tk.iso.complaint,base.group_portal,r,"[('partner_id', 'child_of', user.commercial_partner_id.id)]"
access_iso_scar_portal,Own SCARs,tk.iso.scar,base.group_portal,r,"[('partner_id', 'child_of', user.commercial_partner_id.id)]"
access_iso_audit_line_user,Audit lines follow audit,tk.iso.audit.line,tk_iso_compliance.group_iso_user,cru,"[('audit_id', 'access', 'write')]"
access_iso_audit_line_read,Audit lines readable with audit,tk.iso.audit.line,tk_iso_compliance.group_iso_reader,r,"[('audit_id', 'access', 'read')]"
access_iso_log_manager,Audit log read,tk.iso.audit.log,tk_iso_compliance.group_iso_manager,r,
access_iso_log_auditor,Audit log read,tk.iso.audit.log,tk_iso_compliance.group_iso_auditor,r,
access_iso_sig_reader,Signatures read,tk.iso.signature,tk_iso_compliance.group_iso_reader,r,
```

Rules for writing it:

- One row per group (there is a single `group_id`, not a many2many). Write rows by hand from the access matrix (`tests/access_matrix.py`); the `19.4-00-ir-access.py` rewrite script is only for porting old 19.0 files.
- Every model gets a company restriction row; shared library models (`tk.iso.standard`, `tk.iso.clause`) use `[('company_id', 'in', company_ids + [False])]`.
- Child models (audit lines, dispositions, RCA causes, MR inputs and outputs, approval steps, need lines) use Odoo 20's `access` domain operator so they follow their parent's rights instead of repeating its domain.
- No group ever gets `c`, `u` or `d` on `tk.iso.audit.log`, `tk.iso.audit.seal`, `tk.iso.signature`, `tk.iso.signature.attempt`, `tk.iso.kpi.snapshot`, `tk.iso.anchor`. Each is written by one server method under `sudo()` and that method also requires its permit (F1), so a `sudo()` elsewhere cannot add rows.
- **Portal rows are `r` only** (F5). Portal users can reach any model they have rights on through `/web/dataset/call_kw`, so a `u` row would let a supplier write `accepted=True` on a SCAR and a `c` row would let a customer create a complaint with any field values. Controllers check `_document_check_access`, then write an explicit field whitelist under `sudo()`, forcing `partner_id`, `company_id` and the initial state, and set the actor to `("portal", partner_id)`.

### Beyond `ir.access`

- **Field groups**: cost fields (`cost_total`, cost entries) `groups="tk_iso_compliance.group_iso_top_management,tk_iso_compliance.group_iso_manager"`; concern `reporter_id` readable only by `group_iso_admin` and the assigned investigator (computed field with access check, not a stored readable field).
- **Superuser gap**: `sudo()` and `env.su` bypass `ir.access`, so immutability of the trail relies on permits, the DB triggers and the sealed chain, not on access rights.
- **Context is untrusted**: no security decision reads `env.context`; elevated steps use permits (F1).
- **External auditor access**: `tk.iso.evidence.share` (partner, scope domain per model, expires_at, token) served by a read-only controller; every view is logged to the trail.
- **Group changes**: Odoo 20 logs user group changes in the user's chatter and server log; mirror those events into the trail for the ISO groups.
- **Activities to roles**: where Odoo 20 role-based activity assignment fits ("any Document Controller"), use it for routing approvals and reviews instead of picking one user.

## Record integrity

Integrity has three layers: signatures bound to content, an append-only trail sealed into a hash chain and anchored outside the database, and locks that only a signed reopen can lift. Against Odoo users, administrators included, and against code running under `sudo()`, these layers **prevent** changes. Against someone with direct database-owner access they cannot prevent anything (an owner can drop triggers), so there they make changes **detectable** through seals and external anchors (F10).

### Electronic signatures

1. The sign wizard shows the record name, the exact fields being signed, the meaning (authored, reviewed, approved, verified, closed, reopened, accepted risk) and a mandatory reason.
2. Re-authentication asks for **login and password on every signature** (F7). 21 CFR 11.200(a)(1) requires every signature component for the first signing in a session; asking for both every time is simpler and stricter. The wizard rejects a login that is not the current user's, then calls the core check `env.user._check_credentials({"login": login, "password": password, "type": "password"}, {"interactive": True})`, never a hand-rolled hash compare. If the user has TOTP enabled (`auth_totp`), the wizard also checks `{"type": "totp", "token": code}` through the same method, which brings `auth_totp`'s replay protection and rate limit; a setting can make TOTP mandatory for signers. Never use `@check_identity` / `res.users.identitycheck` here: it trusts a check made in the last 10 minutes, so one password would cover many signatures.
3. Failed attempts are written to `tk.iso.signature.attempt`; N failures in M minutes (defaults 3 in 15) block signing for that user and post an activity to admins.
4. On success, `payload_hash = sha256(canonical_json(signed fields))` is stored. `signature_status` recomputes the hash on read; any later change shows "Signature broken" in the form and on PDFs.
5. Manifestation on screen and on every PDF: printed name, date and time with time zone, meaning. This mirrors what Part 11 §11.50 asks for.
6. Optional QES route (Sign bridge): for policy, MR minutes or regulatory submissions, the wizard sends an Odoo Sign request instead; Odoo 20 Sign offers Qualified Electronic Signatures under eIDAS in over 30 European countries.
7. Signatures are never created by automation, imports or AI agents: `tk.iso.signature.create` requires the `"sign"` permit, which only the wizard opens after a successful credential check (F1).

### Hash-chained audit trail (F3, F4)

A chain with one head row per company would make every audited write wait for that row. Odoo runs transactions at REPEATABLE READ, so the waiting writer then fails with a serialization error and Odoo replays the whole request, up to 5 times (`MAX_TRIES_ON_CONCURRENCY_FAILURE`). The trail therefore works in two steps.

**1. Write time: insert only, no lock.** Each entry hashes its own content and is inserted. Concurrent users and batched crons never wait on each other.

```python
def _append(self, record, event, payload):
    actor = _ACTOR.get() or ("user", self.env.uid)
    entry = {
        "company_id": record.company_id.id, "at": fields.Datetime.now().isoformat(),
        "user_id": self.env.uid, "actor_kind": actor[0], "actor_ref": str(actor[1]),
        "res_model": record._name, "res_id": record.id, "event": event, "payload": payload,
    }
    entry["entry_hash"] = sha256(canonical_json(entry).encode()).hexdigest()
    with iso_permit("trail", self.browse()):
        self.sudo().create(self._from_entry(entry))
```

**2. Seal time: one writer per company.** The sealer cron runs every minute. It takes `pg_try_advisory_xact_lock` for the company (a manual "Seal now" can never race it), reads up to 10,000 unsealed entries in `id` order, and writes one seal:

```python
entries_hash = sha256("\n".join(f"{e.id}:{e.entry_hash}" for e in entries).encode()).hexdigest()
seq = previous.seq + 1
seal_hash = sha256(f"{previous.hash}|{company.id}|{seq}|{entries_hash}".encode()).hexdigest()
with iso_permit("seal", entries):
    seal = Seal.sudo().create({..., "seq": seq, "entries_hash": entries_hash,
                               "prev_hash": previous.hash, "hash": seal_hash})
    entries.sudo().write({"seal_id": seal.id})        # the one UPDATE the trigger allows
```

- Membership is recorded by `seal_id`, not by id ranges. An entry with a lower id that commits after the sealer passed it is sealed in the next batch, so there are no gaps. Unsealed entries are protected by the trigger in the meantime; an entry still unsealed after one hour is reported as a sealer failure.
- One chain per company keeps multi-company databases independent.
- `canonical_json` = sorted keys, no whitespace, UTC ISO timestamps, Decimal-safe numbers, so verification is reproducible on any machine.
- Events: create, field change (old → new for `_iso_audited_fields`), transition, signature, failed signature, reopen, export, evidence-share view, group change, maintenance, integrity verification.
- Field history replaces the stored tracking values Odoo 20 moved to the optional `mail_tracking` module (those rows are editable anyway). Chatter stays for collaboration; the trail is the record.
- **Triggers (F3).** Each trail model's `init()` creates the triggers, so they exist after every install and every upgrade (`post_init_hook` would only run on fresh installs). `init()` is idempotent (`CREATE OR REPLACE FUNCTION`, `DROP TRIGGER IF EXISTS`, `CREATE TRIGGER`):

```sql
CREATE OR REPLACE FUNCTION tk_iso_trail_guard() RETURNS trigger AS $$
BEGIN
    IF current_setting('tk_iso.trail_maintenance', true) = 'on' THEN
        RETURN COALESCE(NEW, OLD);
    END IF;
    IF TG_OP = 'UPDATE' AND TG_TABLE_NAME = 'tk_iso_audit_log' THEN
        IF OLD.seal_id IS NULL AND NEW.seal_id IS NOT NULL
           AND (to_jsonb(NEW) - 'seal_id') = (to_jsonb(OLD) - 'seal_id') THEN
            RETURN NEW;                                -- the sealer's single allowed update
        END IF;
    END IF;
    RAISE EXCEPTION 'ISO trail table % is append-only (%)', TG_TABLE_NAME, TG_OP;
END $$ LANGUAGE plpgsql;
-- for each of tk_iso_audit_log, tk_iso_audit_seal, tk_iso_signature:
--   BEFORE UPDATE OR DELETE ... FOR EACH ROW EXECUTE FUNCTION tk_iso_trail_guard()
--   BEFORE TRUNCATE ... FOR EACH STATEMENT EXECUTE FUNCTION tk_iso_trail_guard()
```

- The trigger would also block Odoo's own row updates on those tables, so: trail foreign keys are `ondelete='restrict'` (deleting a user or company with trail rows fails and Odoo offers archive, instead of a `SET NULL` update the trigger would reject); new columns on trail tables are nullable without a default (adding a column with a default makes Odoo back-fill it with an UPDATE). A backfill that is truly needed runs in a migration script under `SET LOCAL tk_iso.trail_maintenance = 'on'`, after writing a `maintenance` event with the reason; Verify Integrity lists every maintenance window.
- **Anchoring**: seals alone do not stop someone with database access from rewriting every seal. A nightly cron writes the latest seal hash to `tk.iso.anchor` and sends it outside the database (email to a configured address; webhook or object storage later). Verify Integrity compares the chain against the anchors.
- **Verify Integrity** runs nightly and on demand. Per company, in seal order, it recomputes each entry's `entry_hash` from its content, each seal's `entries_hash` from its entries, and each seal hash from the previous one; it then checks the anchors and reports stale unsealed entries. It streams in batches of 10,000 and logs its own result as an event.

### Locks and reopen

- `tk.iso.lock.mixin` locks records in `_iso_locked_states`. Allowed while locked: chatter, activities, new evidence attachments, creating NCRs from a closed audit.
- Reopen needs `group_iso_admin` (or the configured group), a signature with meaning "reopened" and a reason, and moves the record to a defined reopen state, never straight to draft. The reopen wizard opens a `"reopen"` permit for that one record; the lock mixin accepts nothing else (F1).
- Unlink of any record that appears in the trail is blocked; Odoo 20 offers archive instead when delete fails, which fits.
- Retention never deletes: disposal creates a purge request that needs two approvals and leaves a tombstone event in the chain. Phase 2 ships the rules (flag, list, legal hold); disposal comes with the evidence pack in Phase 4.

### Settings (`res.config.settings`, per company)

Signature required per meaning, TOTP for signers, lockout thresholds, reopen group, audited-field profile (minimal / standard / regulated), anchor destination, verification schedule, KPI model allowlist. Per-company values are fields on `res.company` shown through `res.config.settings` (`related=`); database-wide values use `config_parameter=` on the settings field and, in code, the typed accessors `get_str`/`get_int`/`get_bool` (Odoo 20 removed `get_param`/`set_param`). Turning any control off is itself a signed, logged event.

## UI and UX

Menus follow the Plan-Do-Check-Act order people learn for ISO, so a new user finds things where the standard puts them, and every list opens on "mine and open" rather than everything.

### Menu tree

- **Overview**: Dashboard · My Work (activities, acknowledgments, signatures waiting) · Readiness · Transition
- **Plan**: Context issues · Interested parties · Processes · Policies · Risks · Opportunities · Objectives · Changes
- **Support**: Documents · Document requests · Competence (requirements, qualifications, sessions) · Communication plan · Equipment & calibration
- **Operate**: Non-conformities · CAPA · Complaints · Suppliers (approval, certificates, evaluations, SCAR) · Concerns
- **Check**: Audit programmes · Audits · Findings · Management reviews · KPIs · Satisfaction
- **Reporting**: Cost of quality · NCR analysis · CAPA ageing · Supplier scorecards · Training matrix · Audit trail · Evidence pack
- **Configuration**: Standards & editions · Clauses & crosswalk · Standards we run · Risk matrix · Document types & approval routes · Checklist templates · Activity types · Settings
- EMS and OH&S add-ons insert their own entries under Plan, Operate and Check.

### Views per model

- List, form, kanban (by state), search with saved filters (My open, Overdue, This period, By clause, By process, By severity), pivot and graph on all operational models; calendar on audits, MRs, calibration due, document reviews; activity view everywhere.
- Gantt for audit programmes and calibration only through the Enterprise `web_gantt` bridge; Odoo 20 Gantt adds row selection and buffers, useful for auditor scheduling.
- Forms use a header statusbar (kept in step with `_iso_transitions` by a test), a signature badge, a lock ribbon, smart buttons (NCRs, CAPA, risks, documents, audit findings, trail entries) and a "Clauses" tab with the clause tree widget.
- Odoo 20 multi-record drag and drop between kanban stages must still go through `_iso_move`: the mixin's `write` routes the dropped state through it, and illegal drops snap back with the guard's message.

### OWL components (`static/src`)

| Component | Type | Notes |
| --- | --- | --- |
| `IsoDashboard` | Client action (`registry.category("actions")`) | KPI cards, NCR trend, severity mix, CoQ, readiness bars, training completion, transition progress; period and company filters; one RPC `tk.iso.dashboard/dashboard_data` returning everything, computed as the viewing user and cached per database, user, companies, period and day for five minutes (F6). Built in Phase 4: every figure opens its records, card families the user may not read are left out, the onboarding checklist shows to ISO managers until it is complete |
| `RiskMatrixField` | Field widget | Clickable heatmap. Phase 1 ships a server-rendered heatmap on the matrix form (score and risk count in every cell, so colour is never the only signal); Phase 4's dashboard heatmap is clickable (a cell opens its open risks) and the risk register PDF prints it as SVG; Phase 5: `tk_iso_risk_matrix` on the risk form (inherent and residual) and the OH&S hazard form, set on the score field and writing likelihood and impact (or severity) |
| `ClauseTreeField` | Field widget for `clause_ids` | Filter by edition, search by number or title, shows crosswalk badge (new / changed in 2026). Phase 1 uses `many2many_tags` limited to the editions the company runs; Phase 5: `tk_iso_clause_tree` on every Clauses tab (linked clauses grouped by edition, a picker of the editions the company runs, headings not linkable) |
| `FishboneField` / `FiveWhyField` | Field widgets on `tk.iso.rca` | Built in Phase 3 as `tk_iso_fishbone` and `tk_iso_five_whys` (Owl 3, one2many widgets editing the lines through the record's StaticList); reports print the causes as tables |
| `ReadinessBar` | Field widget | Ready / partial / gap segments with counts |
| `SignatureBadge` | Field widget | Valid / broken / missing, opens signature history |
| `DocumentCompare` | Dialog | Redline of two versions. Built in Phase 2 as a server-rendered wizard (HTML through Odoo's `html_editor` diff, PDF and text files line by line), no custom component needed |
| `AuditRunner` | Standard view arch, not a client action | Built in Phase 4 as a kanban view of the checklist lines ("Run Audit"): one card per open question with large Compliant / Nonconformity / Observation / N/A buttons; a nonconformity or observation opens a finding. Evidence notes and photos go on the line form. Works with Odoo 20 offline mode because it is a standard view; offline, the card buttons (object buttons) are disabled and the line form's score status bar is used instead |

Technical rules for 20:
- **Owl 3**: `proxy({...})` instead of `useState`/`reactive`; `this.x = signal.ref()` with `t-ref="this.x"`; every component member referenced as `this.` in templates; no `static defaultProps` (it throws); `t-model` → `t-custom-model`, `t-slot` → `t-call-slot`; `t-out`, never `t-esc`. `useService("orm")`, `useService("action")`, `notification` and `dialog` are still services in 20.0.
- **Icons**: `<i class="oi" data-icon="check"/>` and `<button icon="check">`; only names shipped in `web/tooling/icons/icons_wishlist.txt` and `odoo_ui_icons_config.json` render, so every icon name is checked by a static test. No `fa-` anywhere.
- **Data**: the web client groups through `formatted_read_group` / `web_read_group`; Python code uses `_read_group` (tuples, dates as `datetime.date`). Binary values are `BinaryValue` objects; attachment bytes come from `ir.attachment.raw`.
- Chart.js through the same lazy-loaded bundle Odoo's own dashboards use; no jQuery; SCSS uses Odoo's CSS variables so dark mode works; unit tests with Hoot in `static/tests/`.

### Mobile and offline

- Auditing, NCR capture with photos, acknowledgment, CAPA task updates and concerns are designed phone-first, since Odoo 20 improved touch forms and added a bottom-sheet date picker.
- Odoo 20 offline mode (`web/static/src/core/offline/offline_plugin.js`) caches views a user has marked available offline and queues ORM calls (`orm-to-sync`) that it replays when the connection returns; keep those flows in standard views and avoid onchange logic that needs the server to be valid. Guards run on sync because replays are ordinary `write` calls (F1, F2); conflicts surface as activities. Verified in Phase 6 (`tools/dev/offline_check.py`): offline mode disables every button not tagged `data-available-offline`, object buttons and the status bar included, so the line's score is a field edit through `tk_iso_score_statusbar` (the status bar with tagged buttons) and a finding is opened in `write` when the replayed score is a nonconformity or an observation. File uploads need the server: photos are added once back online.
- Files shared from a phone can now be turned into records in Odoo 20; add NCR and complaint as targets where the share-intent API allows it.

### Onboarding

A setup checklist on the dashboard: choose standards and editions, set scope, invite owners, load processes from a template, import documents in bulk (zip + CSV map), schedule the first audit programme. A guided tour (`web_tour`) walks the audit → NCR → CAPA loop on demo data.

## Automation

Reminders become activities on the record (so they show in My Work, mobile and the calendar) and emails are reserved for people outside Odoo; every cron is idempotent, batched and safe to run twice.

### Scheduled actions

| Cron | Interval | What it does | Idempotency key |
| --- | --- | --- | --- |
| CAPA effectiveness due | daily | Activity to owner when check date passes | one open activity per CAPA + type |
| Document review due | daily | Activity to owner N days before `next_review_on` | per version |
| Document effective date | hourly | For each company whose local date (`res.company.tz`) has reached `effective_on`: approved → effective, supersede previous, read tasks for audiences. One cron cannot fire at local midnight in several time zones, so it runs hourly and compares local dates (F10) | transition is a no-op if already effective |
| Complaint SLA | hourly | Logs breach event, escalates to manager | breach event once per complaint |
| Calibration due / overdue | daily | Status ok → due → overdue; activity to equipment owner | status already set |
| Qualification and certificate expiry | daily | 60/30/7-day activities; supplier certificates also email the supplier | per record + threshold |
| Compliance obligation evaluation | daily | Activity when evaluation is due (EMS/OH&S) | per obligation + period |
| Objective measurement | daily | Pulls KPI values into `measurement_ids` at period end | unique(objective, period) |
| Audit programme proposal | monthly | Suggests next audits from risk-based frequency | draft audits flagged "proposed" |
| Concern triage SLA | hourly | Escalates untriaged concerns after 48 h | per concern |
| Transition deadline | weekly | Reminds owners of open transition lines vs `transition_ends_on` | per line + week |
| KPI snapshot | monthly (on-demand snapshots come from a button) | Stores `tk.iso.kpi.snapshot` with `kind = scheduled` | unique(scope, period) for scheduled snapshots only |
| Weekly digest | weekly | Email to managers built from the latest snapshot | per week |
| Trail sealing | every minute | Seals unsealed trail entries per company (F4) | advisory lock per company; `seal_id` set once |
| Audit-trail anchor | daily 01:00 UTC | Writes and exports the latest seal hash | unique(company, date) |
| Integrity verification | daily 02:00 UTC | Verifies entries and seals against anchors, reports stale unsealed entries; alerts admins on failure | logs result event |
| Background jobs | triggered | Evidence packs and other long exports: the wizard stores an `tk.iso.job` row (queued, running, done, failed) and calls `ir.cron._trigger()`; Odoo has no `queue_job` in core (F10) | one run per job row |

Crons process records in batches (e.g. 500) and call `self.env["ir.cron"]._commit_progress(processed, remaining=...)` between batches, so the scheduler re-runs them if time runs out. Each cron runs per company with `with_company()` so multi-company databases stay separate, and sets the actor to `("cron", cron_id)`.

### Activities, templates, automation hooks

- Activity types shipped as data: Review document, Approve document, Acknowledge document, Verify CAPA, Score audit, Answer SCAR, Calibrate, Evaluate obligation, Triage concern. Each has a default delay and a responsible group or role.
- Mail templates (QWeb, translatable): complaint acknowledgment and response, SCAR request, supplier certificate expiry, external auditor share, concern feedback, weekly digest, integrity alert.
- Server actions exposed for Odoo automation rules: Generate NCR, Open CAPA, Request signature, Snapshot KPIs, Start transition assessment. In Odoo 20 automation rules can also trigger activity plans, Sign requests and AI agents, so customers can build their own flows without code.
- Activity plans (Odoo native) shipped for: new supplier onboarding, new employee QMS induction, transition to 9001:2026, certification audit preparation.

## Reports and exports

Every PDF is a controlled record: a header with document number, revision, effective date and page x of y; a footer stating whether the copy is controlled; and the signature and approval history at the end.

| Report | Content | New? |
| --- | --- | --- |
| Non-conformance report | Finding, containment, disposition table, RCA (5 Whys or fishbone SVG), CAPA list, costs, signatures | extended |
| CAPA / 8D report | D1–D8 layout when RCA method is 8D, effectiveness criterion and result | extended |
| Audit plan | Scope, criteria clauses, team and roles, timetable, processes and auditees | new |
| Audit report | Summary, compliance rate, findings by grade and clause, NCRs raised, sign-off | extended |
| Document (controlled print) | Body or attached PDF stamped with status, revision, "uncontrolled when printed" watermark for anything not effective | new |
| Document change history | Versions, change summaries, approvals, acknowledgments | existing |
| Certification readiness | Clause by clause with evidence and exclusions | existing |
| Transition gap report | New/changed clauses between editions, status, owner, due date | new |
| Management review minutes | Inputs per 9.3.2 with snapshot values, decisions per 9.3.3, actions, attendees, signatures | new |
| Risk and opportunity registers | Heatmap SVG (inherent and residual), registers with treatment | new |
| Supplier scorecard | Approval status, scores over time, NCRs, SCARs, certificates | new |
| Calibration log and OOT assessment | Per device history, as-found/as-left, impact decisions | new |
| Competence and training matrix | People × requirements with status and expiry | new |
| Legal register evaluation (EMS/OH&S) | Obligations with last evaluation and result | new |
| Incident report (OH&S) | Event, people, lost days, investigation, actions | new |
| Audit trail extract | Filtered events with hash values and verification result | new |

### Auditor evidence pack

A wizard takes a company standard, clause range or process, and a period, and produces a zip:

```
evidence_ISO9001-2026_2026-01-01_2026-12-31.zip
├── manifest.json        # every file, SHA-256, source model/id, signature status; trail chain head and last anchor
├── readiness.pdf
├── clauses/8.7.1/nonconformity_NCR_2026_0042_Weld_crack.pdf   # PDF where a report exists, else the record's values as JSON
├── attachments/nonconformity_42/...
├── kpi_snapshots/2026-09_scheduled_7.json
└── audit_trail.csv      # events of the included records, with their seal
```

The export itself is logged in the trail with the manifest hash, so the auditor can prove what was handed over. Generation runs as a background job (`tk.iso.job` + `ir.cron._trigger()`, run as the requester) and posts the download link on the job, notifying the requester. The scope is read with sudo: packs are for ISO managers only. File bytes come from `ir.attachment.raw` (Odoo 20 removed `datas`); evidence checksums reuse `ir.attachment.checksum`.

Technical: QWeb reports with `web.external_layout`, `t-out` only (server-side QWeb silently renders nothing for a leftover `t-esc`), parameters passed as `t-call` attributes, report paper format set per document type, translations through `t-lang` on the partner or user, SVG diagrams rendered server-side so the PDF engine (`base_report_wkhtmltox`) prints them without JavaScript; images embedded with `image_data_uri()` or `.to_base64()`, never `data:...;base64,{{ field }}`. XLSX export of every list through standard export; CSV/JSON for the evidence manifest.

## Portal and external parties

Four outside audiences get their own scoped pages; none of them ever sees a record that `ir.access` does not grant, and every page works on a phone.

| Audience | Pages | Can do | Access mechanism |
| --- | --- | --- | --- |
| Customers | My Complaints (list, detail, new) | Submit with attachments, follow status, read the response, accept or ask us to look again, rate the handling (1–5) | Portal user with a read-only row (`partner_id child_of commercial partner`); submit and react go through controllers with a field whitelist (F5) |
| Suppliers | My SCARs, My Evaluations, My Certificates | Answer a SCAR (containment, root cause, actions, files), upload renewed certificates, see finished evaluations | Same: read-only rows, controller writes. Document requests and acknowledging a supplier quality manual are carried forward |
| External auditors | Evidence share | Read-only browse of a defined scope until expiry; download the pack | `tk.iso.evidence.share` token, expiry, IP log; every view logged |
| Employees without a user, the public | Speak-up form, concern follow-up | Submit anonymously; check status and reply with the follow-up code | Core public route `/iso/speak-up` (`auth="public"`, CSRF, database-wide hourly limit); captcha and website forms come with the website bridge. Follow-up code is 32 random bytes, stored only as a SHA-256 hash. Anonymous reports are created as OdooBot so no user, IP or browser is linked to them; named reports from the backend keep the reporter in an admin-only field |

Details that matter:

- Portal cards ("Complaints", "Corrective actions", "Certificates") are `portal.entry` data records (`data/portal_entry_data.xml`, stable xml ids so users can reorder them). Counts come from overriding `CustomerPortal._prepare_portal_counter_values(counter)`, which returns `(model_name, domain, access)`; ordinary cards are only counted to decide whether to show them. Odoo 20 removed `_prepare_home_portal_values`.
- Supplier SCAR answers, complaint submissions and certificate uploads are controller actions: `_document_check_access`, then an explicit field whitelist written under `sudo()` with the actor set to the portal partner (F5).
- Portal chatter uses `portal.mixin` so customers and suppliers converse on the record; internal notes stay internal.
- File uploads are checked in the controller (10 MB each, PDF, images, text and Office types only; executables, HTML and SVG refused) and attached under sudo to the record they belong to.
- A supplier's SCAR answer is written into the SCAR's answer fields and moves it to "responded"; the quality team accepts it (signed "approved") or sends it back with a reason. A certificate uploaded on the portal is stored unverified, with an activity for the approval's owner.
- A customer who does not accept an answer is always recorded; the complaint reopens to investigating when it has an owner, and its owner (or an ISO manager) gets an activity. A new portal complaint gives an ISO manager an activity. The complaints card always shows, so a customer can file a first complaint.
- Anonymous concerns never store IP, user agent or email; the follow-up code is the only link. The page states this plainly.
- The website bridge adds public complaint and concern forms using Odoo 20's form options (file-type limits, character limits, allowed email domains). Controllers read the website from `request.env.website` (`request.website` is gone in 20).

## AI agents and MCP

AI is an opt-in bridge (`tk_iso_compliance_ai`) because every Odoo 20 AI feature consumes IAP credits; agents draft and suggest, people decide, and nothing an agent does bypasses guards, signatures or the trail.

Odoo 20 agents can create and update records, run from automated and scheduled actions, read uploaded files, ask the user for confirmation with buttons, and connect to outside tools through MCP. The bridge ships these agents, each with its skills (Odoo 20's new name for topics) and sources:

| Agent | Trigger | Output (always a draft) |
| --- | --- | --- |
| NCR triage | NCR created | Suggested severity, clauses, process; possible duplicates and recurrence links |
| RCA coach | Button on RCA | Fishbone categories and 5-Why questions from the description and similar closed NCRs; never fills the conclusion |
| Checklist builder | Button on audit | Questions per clause, tailored from the process's procedures and last findings |
| Document reviewer | Version enters review | Gaps against the document-type template, unclear wording, conflicts with other effective documents, summary of changes vs previous version |
| Complaint responder | Complaint ready to respond | Draft reply in the customer's language from the investigation |
| MR drafter | MR held | Minutes draft from the KPI snapshot, inputs and decisions |
| Transition analyst | Transition assessment created | Per new/changed clause, which existing records already cover it and what is missing |
| Evidence finder | Readiness matrix | For a gap clause, records that could be linked as evidence |

Guardrails, enforced in code, not in prompts:

- Agent writes run as the invoking user, so `ir.access` limits them: Odoo 20's `_ai_tool_run` hands tool code a de-sudoed `env`, `record` and `model` (`ent_20/ai/models/ir_actions_server.py`). ISO tool code uses only those. The bridge overrides `_ai_tool_run` to set the actor `("agent", agent_id)` (or `("mcp", tool)`) for the duration of the call, so the trail records the agent beside the user; nothing reads an agent id from the context (F1).
- Agents cannot reach signed states (no `("signed", …)` permit outside the sign wizard), cannot create `tk.iso.signature`, cannot reopen (no `"reopen"` permit), and cannot read `tk.iso.concern.reporter_id`. These hold because the models enforce them; Odoo's `AI_MODELS_BLOCKLIST` is a fixed set in `ai/utils/ai_utils.py` that we cannot extend.
- Fields filled by an agent get an `ai_drafted` flag shown as a badge until a person edits or confirms it.
- A per-agent toggle and monthly credit budget sit in Settings; the dashboard shows credits used per agent.
- Sources are limited to effective documents and the company's own records; no customer data leaves Odoo beyond what the chosen AI provider processes.

MCP: Odoo 20 can connect to external tools through MCP, so agents can reach, for example, a standards body's update feed or a customer's document store. In the other direction, Odoo 20 Enterprise ships an MCP **server**: `ai_mcp` serves `/mcp`, authenticated by a user API key with the MCP scope, and exposes every server action marked `use_in_mcp` as a tool (with `is_readonly` telling clients whether it writes). The `tk_iso_compliance_ai` bridge ships a small read-only set as server actions with `use_in_mcp = True, is_readonly = True`: readiness by standard, open NCRs and CAPA by process, documents due for review, next audits. They run as the API key's user, so `ir.access` applies. No write tools until a customer asks; any write tool would still pass through `_iso_move` and the permits.

## Integration bridges

Each bridge is small, auto-installs only when its target app is present, and adds behaviour to the target app's own screens so users meet quality data where they already work.

| Bridge | Target app | Adds |
| --- | --- | --- |
| Sales/Purchase | `sale`, `purchase` | NCR and complaint smart buttons on SO/PO; supplier approval status shown on vendor and PO; PO confirmation warns or blocks for disqualified or expired suppliers (setting); supplier evaluation pulls on-time delivery from PO receipts, which Odoo 20 keeps accurate by preserving the vendor's original date |
| Product | `product` | `product_id` on NCR, disposition and complaint; product categories as supplier-approval scope. The base for the next two bridges (F9) |
| Inventory/Manufacturing | `stock`, `mrp` | `lot_id` on NCR, disposition and complaint; NCR on transfers, lots and MOs; quarantine location per warehouse; disposition wizard creates scrap, return, internal (rework) moves or repair orders; lot traceability (upstream and downstream, now shown together in Odoo 20) lists products affected by an OOT device or a supplier NCR. Odoo 20 renamed `product_uom` / `product_uom_id` to `uom_id` on `stock.move`, `stock.move.line`, `stock.lot`, `mrp.production` (but not on sale or invoice lines) |
| Quality | `quality_control` (EE) | "Create NCR" on failed checks (one check, one NCR); Odoo 20 failure location copied to the NCR; vendor quality rate from checks feeds supplier evaluation; control points can require calibrated equipment |
| HR skills | `hr_skills` | `tk.iso.role` linked to `hr.job`, `employee_id` beside the core's `resource_id`; competence requirements mapped to skills and levels; qualifications on the employee form; gaps per job |
| Maintenance | `maintenance` | Equipment linked to `maintenance.equipment`; calibration scheduled as preventive requests on the maintenance team; Odoo 20 per-team stages respected; technicians are `maintenance.request.user_ids` (many2many, was `user_id`) |
| Survey | `survey` | Customer satisfaction and quality-culture surveys with scores into KPIs; post-complaint survey |
| Website | `website` | Public complaint and speak-up forms |
| Helpdesk | `helpdesk` (EE) | "Escalate to complaint" on tickets; complaint status visible on the ticket |
| Documents | `documents` (EE) | Controlled files stored in a folder per document type with Odoo 20 group-based folder access; effective versions mirrored read-only |
| Knowledge | `knowledge` (EE) | Effective procedures published as read-only articles; article links back to the controlled version |
| Sign | `sign` (EE) | QES or advanced signature route for chosen meanings; signed PDF stored on the version |
| ESG | `esg` (EE) | Emissions and energy figures as KPIs for 14001 objectives |
| Planning | `planning` (EE) | Auditor and calibration-lab scheduling as shifts |
| Spreadsheet dashboards | `spreadsheet_dashboard` | Prebuilt QMS dashboards customers can edit, using Odoo 20 dashboard sharing and saved filters |
| AI | `ai` (EE) | See AI agents |

A bridge never changes core behaviour when it is absent: the core keeps a plain `Reference` field for source records and a free-text disposition note, so Community users without Inventory still have a complete NCR.

## Performance, multi-company, languages, accessibility

Design targets: dashboard under 1 s and at most 15 queries with 50,000 NCRs and 1 million trail entries; readiness matrix under 2 s for three standards; any form under 300 ms server time.

### Performance

- Indexes: `company_id`, `state`, every date used by crons (`next_review_on`, `next_due_on`, `sla_due_at`, `expires_on`), `res_model + res_id` on trail and signatures; `index="btree_not_null"` on optional many2ones such as `recurrence_of_id`, `change_request_id`.
- Readiness is a SQL view model (`_auto = False`) that counts evidence per clause and company in one query, refreshed on read, instead of computed fields over thousands of records. A clause is a gap without evidence, partial with evidence, and ready only when its owner also assessed it as met (evidence alone is not quality). The view counts all evidence, including records the viewer cannot open; the counts are shown, the records are not.
- Dashboard: one RPC, one `_read_group` per KPI family, evaluated as the viewing user and cached per (user, companies, period) for 5 minutes; cache invalidated when a snapshot is taken. A cache keyed by group set would show one user's numbers to another whose record rules differ (`user.id` domains, process owners) (F6).
- Stored computes only where they are filtered or grouped (`level`, `residual_score`); `is_overdue` is not stored, it is a search method on the date.
- Trail: insert-only writes without locks (F4); indexes `(res_model, res_id)` and a partial index on unsealed entries; seals `unique(company_id, seq)`; verification streams seal by seal. Plan yearly table partitioning only if a customer exceeds about 20 million rows. Budget: 200 concurrent audited writes per second on one company without a serialization retry.
- Attachments: evidence checksums reuse `ir.attachment.checksum` instead of re-reading files.
- No `search([])` in crons; always domain + `limit` + order by id.

### Multi-company and multi-site

- Every business model has a required `company_id`; library models (standards, clauses, crosswalk, checklist templates) are shared with `company_id = False` and per-company applicability.
- Sites are Odoo branches (child companies), so a group can run one certificate across sites with site-level audits and roll-ups on the parent company.
- Sequences, risk matrices, document types, approval routes, settings and trail chains are per company.
- Cross-company references (a supplier NCR from site A against a group supplier) are allowed only on `res.partner` with `check_company` relaxed on that field alone.

### Languages

- All user-facing strings wrapped in `_()` / `_lt()`; clause titles, guidance, checklist questions and template names `translate=True`.
- Ship English plus Arabic, Spanish, French and German (D15; the core since Phase 4, with a fixed ISO glossary in `tools/i18n/`; a native-speaker review before Release 1.0); the standards add-ons' clause titles and guidance follow in Phase 5. Records the code creates at install (starting KPIs, document types) take their names from the module's translations in every installed language (D58). Odoo 20's Weblate-based translation mode and Excel/CSV multi-language import help customers translate their own documents and checklists.
- Dates, numbers and time zones always formatted by the viewer's locale; trail stores UTC.
- Right-to-left layouts tested for Arabic portals and PDFs (the server needs `rtlcss` for right-to-left CSS).

### Accessibility

- Status is never colour alone: badges carry text, heatmap cells carry the score, charts have data tables behind them.
- Portal pages target WCAG 2.2 AA: labels on every input, keyboard-only flows, focus visible, contrast checked in light and dark themes.
- Diagrams in reports carry alt text and a textual version (5-Why chain as a numbered list).

## Testing and QA

Build to more than the reference app's 100+ tests: every guard, every access row and every design fix has a test, with CI on Community and Enterprise for every bridge combination, on PostgreSQL 16 (Odoo 20's minimum; on 14, core's `NULLS NOT DISTINCT` indexes fail to build).

Mixins are tested on a dummy stateful record in the never-published add-on `test_tk_iso_compliance`, so they are proven before any business model uses them; its browser tours also cover the sign wizard.

| Layer | Tool | What it covers | Target |
| --- | --- | --- | --- |
| Model rules | `TransactionCase`, tagged `post_install`, `-at_install` | Each `_iso_guard_*`, each transition table entry (allowed and refused), lock and reopen, segregation of duties, cost roll-ups, KPI computation | every guard has a pass and a fail test |
| Design-fix regressions | `TransactionCase` + `HttpCase` (real JSON-RPC) | F1: `call_kw` write of `state` with `context={"iso_transition": True}` still runs guards; forged reopen/sign/agent context keys are ignored. F2: `create` and `copy` with a closed state produce the initial state. F3: UPDATE, DELETE and TRUNCATE on trail tables raise after `-u`, not only after install; deleting a user with trail rows is refused cleanly. F4: two cursors appending at once both commit without retry; a late-committing lower id is sealed in the next batch. F5: portal `call_kw` write/create on complaint and SCAR is refused. F6: KPI definition fields refused to non-managers; two users with the same groups get different dashboard numbers when their record rules differ. F7: wrong login with right password fails; `@check_identity` grace does not apply. F8: two editions live on one company standard; second live row refused. F9: core installs with no `hr`, `product`, `stock` | every fix |
| Access matrix | Generated test (`test_access_matrix.py`) | Reads an expected matrix (group × model × crud × sample domain) from `tests/access_matrix.py` and asserts it against `ir.access` with real users; portal isolation between two customers | 100% of models |
| Integrity | `TransactionCase` + raw SQL | Tamper an entry via SQL under the maintenance switch → Verify fails at that entry; delete an entry → its seal fails; rewrite a seal → chain or anchor mismatch; signature broken after field change; lockout after N failures | all events |
| Workflows end to end | `HttpCase` tours | Audit → finding → NCR → RCA → CAPA → effectiveness → close; document revision with route and acknowledgment; transition assessment; portal complaint; SCAR reply; anonymous concern | 8 tours |
| Front end | Hoot (`web.assets_unit_tests`) | Dashboard, risk matrix, clause tree, fishbone, signature badge | each component |
| Performance | `assertQueryCount`, fixture of 50k NCRs and 1M trail rows | Dashboard RPC, readiness view, list views, Verify Integrity throughput | budgets above |
| Install isolation | CI jobs | Core alone; core + each bridge with only its target; all together; uninstall bridges cleanly; each with and without demo data (`--with-demo`) | all combinations |
| Offline | `tools/dev/offline_check.py` per release | Score a line and write its note offline, reconnect, check the server has both | each release |
| Static | `pylint-odoo`, `ruff`, `eslint`, `prettier`, XML lint, `.pot` freshness | Style, translations, manifest keys, no `fa-` icons and only shipped icon names, no `t-esc`, no `get_param`/`set_param`, no `env.context` read in a security decision | blocking in CI |

Coverage goal: 85% lines on the core. Each release also ships a validation kit for regulated buyers: a requirements traceability matrix (feature → test id), an installation and operational qualification checklist, and the CI test report, so a customer's computerised-system validation starts from evidence instead of zero.

## Upgrade and packaging

Fresh install only (D1). There are no existing databases, so there are no migration scripts and the manifest version is not bumped for every change; versions start at `20.0.1.0.0` and change at releases. Optional controls stay off until switched on, except the field-level trail, which records from install. Every change is verified with a fresh install, with and without demo data.

Once Release 1.0 has customer databases, every release that changes stored data gets a `migrations/<version>/` folder, and any backfill on trail tables uses the logged maintenance switch (Record integrity). Importing data from the reference app is out of scope; if a customer asks, it becomes a separate import tool (CSV/XLSX templates), never code derived from the OPL-1 module.

### Versioning and editions on the store

| Package | Content | Pricing idea |
| --- | --- | --- |
| ISO Compliance (core + standards data + CE bridges) | Everything in this document except packs and EE bridges | Priced against the reference app ($748.46) once Release 1.0 scope is final |
| Enterprise bridges | Quality, Helpdesk, Documents, Knowledge, Sign, ESG, Planning, AI | Free, auto-install |
| EMS add-on, OH&S add-on | 14001 and 45001 registers | Included in core price or a low add-on fee |
| Industry packs | IATF 16949, AS9100, ISO 13485, ISO 27001, ISO 22000 | Paid separately |

Listing changes: say "ISO 9001:2015 and 2026, ISO 14001:2015 and 2026, ISO 45001:2018 (2027 ready)" in the title area; show the transition engine first; publish the security matrix and validation kit; add a changelog section; keep the screenshot story (hold-tag NCR) and extend it through a change request and a transition assessment.

### Release hygiene

- Semantic module versions (`20.0.MAJOR.MINOR.PATCH`); a migration folder for every release that touches data, starting after Release 1.0.
- Demo data in `demo/` only; no demo records in `data/`; demo records reach their states through `_iso_move` (F2).
- Standards data add-ons release independently, so a corrected clause title or crosswalk does not need a core release.
- Odoo 20 only. Backports are out of scope: the security model (`ir.access`), Owl 3 and the icon set do not exist in 19.0 or earlier.

## Risks and open decisions

The biggest risk is legal, not technical: ISO requirement text is copyrighted, so the product must ship clause numbers, short titles and its own guidance, never the standard's wording.

| Risk | Effect | Mitigation |
| --- | --- | --- |
| ISO copyright on clause text | Takedown or licence claim | Ship numbers, titles and own-words guidance only; `licensed_text` field for customers who paste text from their purchased copy |
| 45001:2027 changes after DIS | Rework of the draft edition | Ship as `draft` edition behind a banner; swap data add-on on publication; themes (psychosocial risk, climate, supply chain, worker diversity) modelled as flags, not hard structures |
| Transition rules for 9001:2026 not yet final (IAF, or Global ACI if it has taken over IAF's role; unconfirmed) | Wrong deadline shown | `transition_ends_on` is editable per company standard, defaulted from the certification body's letter |
| Over-claiming Part 11 or eIDAS | Customer audit failure, liability | Say "supports" compliance; publish validation kit; QES only through Odoo Sign |
| Odoo 20 framework details differ from community write-ups | Install or behaviour failures | Checked on 2026-10-22 against this workspace's 20.0 source (see Revision notes); re-check each area against the source at the start of its phase |
| Scope creep into a full GRC suite | Late, heavy core | Packs and bridges as separate add-ons; core stays CE-only |
| AI credit cost surprises | Unhappy buyers | Opt-in bridge, per-agent budget, usage on dashboard |
| Trail volume | Slow verification | Batched streaming, indexes, partition only past ~20M rows |
| Trail write contention | Failed saves under load | Lock-free inserts plus a sealer cron (F4); concurrency test in Phase 0 |
| Local PostgreSQL is 14 | Core indexes fail locally; results differ from CI | Install PostgreSQL 16 for development (Q8) |
| OPL-1 of the reference module | Legal exposure | Clean-room build (D1): no code, model names or structure taken from it; store technical name settled before publishing (Q1) |

### Open decisions

Tracked as Q1–Q9 in `PROGRESS.md` with recommendations; the ones needed before or during Phase 0 are marked there.

- [x] Q1 Technical name: settled 2026-10-22, TechKhedut `tk_` prefix (`tk_iso_*` add-ons, `tk.iso.*` models)
- [ ] Q2 Keep `project` as a core dependency (CAPA tasks) or make it a bridge for leaner installs
- [ ] Q3 EMS/OH&S add-ons included in the core price or sold separately
- [ ] Q4 Which industry pack first (IATF 16949 vs ISO 13485 vs ISO 27001), based on store demand
- [x] Q5 Languages for the first release beyond English (Arabic, Spanish, French, German; D15)
- [ ] Q6 Mandatory TOTP for signers by default for new installs
- [ ] Q7 Anchor destination defaults (email only, or object storage)

### Sources

- [ISO Compliance app listing, Odoo Apps Store (v20.0)](https://apps.odoo.com/apps/modules/20.0/iso_compliance)
- [New Features in Odoo 20 — Cybrosys](https://www.cybrosys.com/odoo/odoo-20-features/)
- [How to Migrate ir.model.access.csv and Record Rules to ir.access.csv in Odoo 20 — Cybrosys](https://www.cybrosys.com/blog/how-to-migrate-irmodelaccesscsv-and-record-rules-to-iraccesscsv-in-odoo-20)
- [ISO 9001 revision update: publication date confirmed — LRQA](https://www.lrqa.com/en/latest-news/iso-9001-publication-date-confirmed/)
- [ISO 9001:2026 confirmed changes and publication date — Effivity](https://www.effivity.com/blog/iso-9001-2026-changes)
- [New edition of ISO 14001 published — DNV](https://www.dnv.com/news/2026/new-edition-of-iso-14001-published/)
- [ISO 45001 revision update: DIS ballot — LRQA](https://www.lrqa.com/en/latest-news/iso-45001-revision-update-dis-ballot-opening-soon/)
