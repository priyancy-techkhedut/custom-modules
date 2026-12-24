# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Demo data, built by a function instead of XML records so that every record reaches its status
through ``_iso_move`` and its guards (design fix F2), exactly as a user would get there.

Story: a small metal fabrication company running ISO 9001, mapping its processes and risks while
it prepares the move to ISO 9001:2026. The standards add-ons add the clause links.

Signatures in the demo are real signature records with the method "Demo data (no identity check)":
nobody typed a password, and the signature says so.
"""
from datetime import timedelta

from odoo import api, fields, models
from odoo.fields import Command

from ..tools.permits import iso_permit


class ResCompany(models.Model):
    _inherit = "res.company"

    def _tk_iso_demo_ref(self, name, record, module="tk_iso_compliance"):
        """Give a demo record an xml id so the standards add-ons' demo can link clauses to it."""
        self.env["ir.model.data"].create({
            "module": module, "name": name, "model": record._name, "res_id": record.id, "noupdate": True,
        })
        return record

    @api.model
    def _tk_iso_load_demo(self):
        company = self.env.ref("base.main_company")
        admin = self.env.ref("base.user_admin")
        demo_user = self.env.ref("base.user_demo", raise_if_not_found=False) or admin
        env = self.with_company(company).env
        today = fields.Date.today()
        ref = company._tk_iso_demo_ref

        # Processes (4.4)
        Process = env["tk.iso.process"]
        management = ref("demo_process_management", Process.create({
            "code": "MGT", "name": "Management and planning", "kind": "management", "owner_id": admin.id,
            "purpose": "Set direction, plan the management system and review its performance.",
            "resource_note": "Management meeting, KPI dashboard", "review_on": today + timedelta(days=90),
        }))
        sales = ref("demo_process_sales", Process.create({
            "code": "SAL", "name": "Sales and order handling", "kind": "core", "owner_id": demo_user.id,
            "purpose": "Turn customer enquiries into orders we can deliver on time.",
            "io_ids": [Command.create({"direction": "input", "name": "Customer enquiry", "party": "Customers"}),
                       Command.create({"direction": "output", "name": "Confirmed order"})],
        }))
        production = ref("demo_process_production", Process.create({
            "code": "PRD", "name": "Fabrication and welding", "kind": "core", "owner_id": demo_user.id,
            "purpose": "Cut, weld and finish steel frames to drawing.",
            "resource_note": "Laser cutter, 4 welding cells, paint line",
            "people_note": "Certified welders (ISO 9606), line leaders",
            "io_ids": [Command.create({"direction": "output", "name": "Finished frames", "party": "Customers"})],
        }))
        purchasing = ref("demo_process_purchasing", Process.create({
            "code": "PUR", "name": "Purchasing", "kind": "support", "owner_id": admin.id,
            "purpose": "Buy steel, castings and services from approved suppliers.",
            "io_ids": [Command.create({"direction": "output", "name": "Steel and castings", "other_process_id": production.id})],
        }))
        sales.io_ids = [Command.create({"direction": "output", "name": "Production order", "other_process_id": production.id})]

        # Context and interested parties (4.1, 4.2)
        Issue = env["tk.iso.context.issue"]
        ref("demo_issue_energy", Issue.create({
            "name": "Energy prices stay high", "kind": "external", "pestle": "economic", "swot": "threat",
            "effect": "Paint line and cutting costs rise; margins on small orders shrink.", "process_id": production.id,
            "review_on": today + timedelta(days=5),
        }))
        heat = ref("demo_issue_heat", Issue.create({
            "name": "More extreme heat days in summer", "kind": "external", "pestle": "environmental",
            "climate_relevant": True, "effect": "Welding cells overheat; paint cures out of specification.",
            "process_id": production.id,
        }))
        welders = ref("demo_issue_welders", Issue.create({
            "name": "Experienced welders retire within three years", "kind": "internal", "pestle": "social",
            "swot": "weakness", "process_id": production.id,
        }))
        Party = env["tk.iso.interested.party"]
        customers = ref("demo_party_customers", Party.create({
            "name": "Machine builders (key customers)", "category": "customer", "influence": "high",
            "need_ids": [Command.create({"name": "On-time delivery of conforming frames", "kind": "need", "source": "contract",
                                         "becomes_obligation": True}),
                         Command.create({"name": "Material certificates with every delivery", "kind": "need",
                                         "source": "contract", "becomes_obligation": True})],
        }))
        ref("demo_party_authorities", Party.create({
            "name": "Labour inspectorate", "category": "regulator", "influence": "high",
            "need_ids": [Command.create({"name": "Safe welding fume extraction", "source": "legal", "becomes_obligation": True})],
        }))
        ref("demo_party_employees", Party.create({
            "name": "Employees", "category": "employee",
            "need_ids": [Command.create({"name": "Cool enough workplace in summer", "kind": "expectation",
                                         "source": "voluntary", "climate_related": True})],
        }))

        # Policy (5.2): left in draft, approving it is a signature
        ref("demo_policy_quality", env["tk.iso.policy"].create({
            "name": "Quality Policy", "kind": "quality", "owner_id": admin.id,
            "statement": "<p>We deliver steel frames that meet our customers' drawings, on time, and keep improving "
                         "how we work. We meet every legal and customer requirement and involve our people.</p>",
        }))

        # Risks and opportunities (6.1)
        Risk = env["tk.iso.risk"]
        supplier = ref("demo_risk_supplier", Risk.create({
            "title": "Single supplier of castings fails to deliver", "source": "process", "process_id": purchasing.id,
            "likelihood": 4, "impact": 4, "owner_id": admin.id, "treatment": "reduce",
            "treatment_plan": "Qualify a second casting supplier and keep two weeks of safety stock.",
            "existing_controls": "Monthly supplier review",
        }))
        supplier._iso_move("assessed")
        supplier._iso_move("treating")
        defects = ref("demo_risk_weld_defects", Risk.create({
            "title": "Weld defects reach customers", "source": "process", "process_id": production.id,
            "likelihood": 3, "impact": 5, "owner_id": demo_user.id,
            "existing_controls": "Visual inspection of every weld; dye penetrant test on critical joints",
        }))
        defects._iso_move("assessed")
        heat_risk = ref("demo_risk_heat", Risk.create({
            "title": "Paint cures out of specification on heat days", "source": "context", "context_issue_id": heat.id,
            "process_id": production.id, "likelihood": 3, "impact": 3, "owner_id": demo_user.id, "treatment": "reduce",
            "treatment_plan": "Move painting to early shifts when above 30 °C; log booth temperature.",
            "residual_likelihood": 2, "residual_impact": 2,
        }))
        heat_risk._iso_move("assessed")
        heat_risk._iso_move("monitoring")
        ref("demo_risk_skills", Risk.create({
            "title": "Loss of welding know-how", "source": "context", "context_issue_id": welders.id,
            "process_id": production.id, "owner_id": admin.id,
        }))
        Opportunity = env["tk.iso.opportunity"]
        repair = ref("demo_opportunity_repair", Opportunity.create({
            "title": "Offer frame repair services to existing customers", "process_id": sales.id,
            "benefit": "4", "feasibility": "3", "owner_id": demo_user.id,
        }))
        repair._iso_move("evaluated")
        ref("demo_opportunity_solar", Opportunity.create({
            "title": "Solar panels on the workshop roof", "benefit": "3", "feasibility": "4", "owner_id": admin.id,
            "context_issue_id": heat.id,
        }))

        # Objectives (6.2)
        Objective = env["tk.iso.objective"]
        otd = ref("demo_objective_otd", Objective.create({
            "name": "On-time delivery at 95 %", "kind": "quality", "process_id": sales.id, "owner_id": demo_user.id,
            "unit": "%", "direction": "increase", "baseline": 88, "target": 95,
            "date_start": today - timedelta(days=120), "date_end": today + timedelta(days=245),
            "plan_ids": [Command.create({"name": "Weekly capacity check between sales and production",
                                         "responsible_id": demo_user.id, "due_date": today + timedelta(days=30),
                                         "evaluation": "Monthly OTD report"})],
            "measurement_ids": [Command.create({"date": today - timedelta(days=60), "value": 91}),
                                Command.create({"date": today - timedelta(days=30), "value": 93.5})],
        }))
        otd._iso_move("in_progress")
        ref("demo_objective_complaints", Objective.create({
            "name": "No more than 5 customer complaints per quarter", "kind": "quality", "direction": "decrease",
            "unit": "complaints", "baseline": 9, "target": 5, "owner_id": admin.id, "date_end": today + timedelta(days=90),
        }))

        # Planned change (6.3)
        change = ref("demo_change_inspection", env["tk.iso.change.request"].create({
            "title": "Move final inspection to the new assembly line", "change_type": "process", "owner_id": admin.id,
            "reason": "The new line removes a transport step and a damage risk.",
            "description": "Final inspection station moves from hall A to the end of the new line in hall B.",
            "planned_on": today + timedelta(days=45), "affected_process_ids": [Command.set(production.ids)],
        }))
        change._iso_move("assessing")
        change.impact_ids.filtered(lambda impact: impact.area == "documents").write({
            "assessment": "Inspection instruction WI-PRD-007 and the layout drawing change.",
            "required_action": "Revise WI-PRD-007", "assessed": True})

        # Concerns (speak-up): one named, one anonymous
        Concern = env["tk.iso.concern"]
        Concern._tk_iso_report(company, "safety", "Fume extraction in welding cell 3 has been weak for two weeks.",
                               reporter=demo_user)
        Concern._tk_iso_report(company, "quality", "Inspection stamps are sometimes applied before the dye penetrant "
                                                   "test is read.", channel="speak_up")

        processes = {"MGT": management, "SAL": sales, "PRD": production, "PUR": purchasing}
        company._tk_iso_load_demo_support(processes, change)
        company._tk_iso_load_demo_operation(processes, supplier)
        company._tk_iso_load_demo_check(processes)
        return True

    def _tk_iso_demo_sign(self, record, user, meaning, reason, target_state=False):
        """Sign as ``user`` without asking for a password; the signature's method says it is demo data."""
        record = record.with_user(user)
        wizard = self.env["tk.iso.sign.wizard"].with_user(user).create({
            "res_model": record._name, "res_id": record.id, "meaning_code": meaning,
            "target_state": target_state or False, "reason": reason,
        })
        wizard._check_request(record)
        wizard._create_signature(record, "demo")
        with iso_permit(("signed", meaning), record):
            record._iso_after_sign(meaning, target_state, reason)
        return record

    def _tk_iso_load_demo_support(self, processes, change):
        """Phase 2 demo: documents, competence, communication, measuring equipment (clause 7)."""
        company = self
        admin = self.env.ref("base.user_admin")
        demo_user = self.env.ref("base.user_demo", raise_if_not_found=False)
        if not demo_user:
            return
        demo_user.group_ids = [Command.link(self.env.ref("tk_iso_compliance.group_iso_process_owner").id)]
        env = self.with_company(company).env
        today = fields.Date.today()
        ref = company._tk_iso_demo_ref
        sign = company._tk_iso_demo_sign
        iso_users = self.env.ref("tk_iso_compliance.group_iso_user")

        # Documents (7.5): written by the demo user, reviewed and approved by the administrator
        Document, Version = env["tk.iso.document"], env["tk.iso.document.version"]
        types = {doc_type.prefix: doc_type for doc_type in env["tk.iso.document.type"].search(
            [("company_id", "=", company.id)])}

        def draft(document, body, days, revision=1, summary=False, **vals):
            return Version.create({
                "document_id": document.id, "revision": revision, "body": body, "author_id": demo_user.id,
                "reviewer_id": admin.id, "effective_on": today + timedelta(days=days), "change_summary": summary,
                **vals})

        def review(version):
            version._iso_move("review")
            return sign(version, admin, "reviewed", "Content checked against the process", "approval")

        def publish(*args, **kwargs):
            version = review(draft(*args, **kwargs))
            return sign(version, admin, "approved", "Approved for use")

        manual = ref("demo_document_manual", Document.create({
            "title": "Quality Manual", "type_id": types["QM"].id, "process_id": processes["MGT"].id,
            "owner_id": admin.id, "audience_group_ids": [Command.set(iso_users.ids)]}))
        publish(manual, "<h2>1. Scope</h2><p>Design-to-order fabrication, welding and painting of steel frames.</p>"
                        "<h2>2. Processes</h2><p>See the process map: management, sales, fabrication, purchasing.</p>",
                -420)
        manual_rev2 = publish(
            manual, "<h2>1. Scope</h2><p>Design-to-order fabrication, welding and painting of steel frames.</p>"
                    "<h2>2. Processes</h2><p>See the process map: management, sales, fabrication, purchasing.</p>"
                    "<h2>3. Context</h2><p>Climate change is considered among the external issues.</p>",
            -30, revision=2, summary="Section 3 added: climate change in the context (ISO amendment 2024).")
        manual_rev2.with_user(admin).action_acknowledge()

        purchasing_doc = ref("demo_document_purchasing", Document.create({
            "title": "Purchasing and supplier approval", "type_id": types["QP"].id,
            "process_id": processes["PUR"].id, "owner_id": admin.id,
            "audience_user_ids": [Command.set(demo_user.ids)]}))
        publish(purchasing_doc, "<p>Buy steel and castings from approved suppliers only.</p>", -200)
        review(draft(purchasing_doc, "<p>Buy steel and castings from approved suppliers only. Purchases above "
                                     "5000 EUR need two quotes.</p>", 7, revision=2,
                     summary="Two quotes for purchases above 5000 EUR (supplier risk treatment)."))

        welding = ref("demo_document_welding", Document.create({
            "title": "Welding of frames", "type_id": types["WI"].id, "process_id": processes["PRD"].id,
            "owner_id": demo_user.id, "audience_group_ids": [Command.set(iso_users.ids)]}))
        welding_rev1 = publish(welding, "<p>Weld to WPS-07. Clean joints before welding.</p>", -300)
        Copy = env["tk.iso.document.distribution"]
        copies = Copy.create([
            {"document_id": welding.id, "copy_no": 1, "holder": "Welding cell 1", "location": "Hall A",
             "version_id": welding_rev1.id, "issued_on": today - timedelta(days=300)},
            {"document_id": welding.id, "copy_no": 2, "holder": "Welding cell 3", "location": "Hall A",
             "version_id": welding_rev1.id, "issued_on": today - timedelta(days=300)},
        ])
        welding_rev2 = publish(welding, "<p>Weld to WPS-07. Clean joints before welding. Preheat plates over 25 mm "
                                        "to 100 °C.</p>", -10, revision=2,
                               summary="Preheat for plates over 25 mm after two cracked joints.")
        copies[0].retrieved_on = today - timedelta(days=8)
        Copy.create({"document_id": welding.id, "copy_no": 3, "holder": "Welding cell 1", "location": "Hall A",
                     "version_id": welding_rev2.id, "issued_on": today - timedelta(days=8)})

        inspection = ref("demo_document_inspection", Document.create({
            "title": "Final inspection", "type_id": types["WI"].id, "process_id": processes["PRD"].id,
            "owner_id": demo_user.id}))
        publish(inspection, "<p>Inspect every frame in hall A against the drawing; record on form F-001.</p>", -500)
        draft(inspection, "<p>Inspect every frame at the end of the new line in hall B against the drawing; "
                          "record on form F-001.</p>", 45, revision=2,
              summary="Inspection station moves to the new line in hall B.", change_request_id=change.id)

        publish(ref("demo_document_form", Document.create({
            "title": "Inspection and calibration record", "type_id": types["F"].id, "owner_id": admin.id})),
            "<p>Date, item, measured value, instrument ID, inspector.</p>", -600)

        for name, title, issuer, edition, url in (
                ("demo_document_iso9001", "ISO 9001:2015 Quality management systems: Requirements", "ISO",
                 "2015-09, amended 2024", "https://www.iso.org/standard/62085.html"),
                ("demo_document_customer_spec", "Customer welding specification KS-114",
                 "Machine builders (key customers)", "Rev. F, 2025-11", False)):
            external = ref(name, Document.create({
                "title": title, "type_id": types["EXT"].id, "owner_id": admin.id, "issuer": issuer,
                "edition_ref": edition, "external_url": url}))
            Version.create({"document_id": external.id, "author_id": admin.id,
                            "body": "<p>Controlled copy held by the quality manager.</p>"})._iso_move("effective")

        env["tk.iso.delegation"].create({"user_id": admin.id, "delegate_id": demo_user.id,
                                         "date_from": today + timedelta(days=20), "date_to": today + timedelta(days=34),
                                         "note": "Summer holiday"})
        IrModel, IrField = self.env["ir.model"], self.env["ir.model.fields"]
        env["tk.iso.retention.rule"].create([
            {"name": "Document versions", "model_id": IrModel._get_id("tk.iso.document.version"),
             "date_field_id": IrField._get("tk.iso.document.version", "effective_on").id, "years": 10},
            {"name": "Calibration records", "model_id": IrModel._get_id("tk.iso.calibration"),
             "date_field_id": IrField._get("tk.iso.calibration", "performed_on").id, "years": 10},
        ])

        # Competence (7.2): every status of the matrix appears once
        Competence = env["tk.iso.competence"]
        mag = Competence.create({"name": "MAG welding (ISO 9606-1)", "kind": "certificate", "validity_months": 24})
        forklift = Competence.create({"name": "Forklift licence", "kind": "certificate", "validity_months": 60})
        visual = Competence.create({"name": "Visual weld inspection (ISO 17637)", "kind": "qualification",
                                    "validity_months": 36})
        penetrant = Competence.create({"name": "Dye penetrant testing, level 2 (ISO 9712)", "kind": "certificate",
                                       "validity_months": 60})
        Competence.create({"name": "Internal auditor ISO 9001", "kind": "auditor"})
        Resource = env["resource.resource"]
        people = {name: Resource.create({"name": name, "company_id": company.id})
                  for name in ("Marta Kowalski", "Jon Berg", "Ali Hassan", "Sofia Lind")}
        people["demo"] = Resource.search([("user_id", "=", demo_user.id)], limit=1) or Resource.create(
            {"name": demo_user.name, "user_id": demo_user.id, "company_id": company.id})
        Role = env["tk.iso.role"]
        ref("demo_role_welder", Role.create({
            "name": "Welder", "process_ids": [Command.set(processes["PRD"].ids)],
            "description": "Welds frames to the welding procedure specification.",
            "resource_ids": [Command.set([people[name].id for name in ("Marta Kowalski", "Jon Berg", "Ali Hassan")])],
            "requirement_ids": [Command.create({"competence_id": mag.id, "level": "2"}),
                                Command.create({"competence_id": forklift.id, "level": "1", "mandatory": False})],
        }))
        ref("demo_role_inspector", Role.create({
            "name": "Final inspector", "process_ids": [Command.set(processes["PRD"].ids)],
            "resource_ids": [Command.set([people["Sofia Lind"].id, people["demo"].id])],
            "requirement_ids": [Command.create({"competence_id": visual.id, "level": "2"}),
                                Command.create({"competence_id": penetrant.id, "level": "2"})],
        }))
        Qualification = env["tk.iso.qualification"]
        Qualification.create([
            {"resource_id": people["Marta Kowalski"].id, "competence_id": mag.id, "level": "3",
             "obtained_on": today - timedelta(days=200), "assessed_by_id": admin.id},
            {"resource_id": people["Jon Berg"].id, "competence_id": mag.id, "level": "2",
             "obtained_on": today - timedelta(days=700), "expires_on": today + timedelta(days=30)},
            {"resource_id": people["Ali Hassan"].id, "competence_id": mag.id, "level": "1",
             "obtained_on": today - timedelta(days=100)},
            {"resource_id": people["Sofia Lind"].id, "competence_id": penetrant.id, "level": "2",
             "obtained_on": today - timedelta(days=1900), "expires_on": today - timedelta(days=75)},
        ])
        Training = env["tk.iso.training.session"]
        forklift_training = Training.create({
            "name": "Forklift safety", "competence_id": forklift.id, "level": "1", "trainer": "Forklift Academy",
            "held_on": today - timedelta(days=150), "responsible_id": admin.id,
            "effectiveness_method": "Supervisor observes each driver for a week",
            "attendee_ids": [Command.set([people[name].id for name in ("Marta Kowalski", "Jon Berg", "Ali Hassan")])],
        })
        forklift_training._iso_move("held")
        forklift_training.write({"effective": "yes",
                                 "effectiveness_result": "All three drivers worked safely during the observation week."})
        forklift_training._iso_move("evaluated")
        visual_training = ref("demo_training_visual", Training.create({
            "name": "Visual weld inspection refresher", "competence_id": visual.id, "level": "2",
            "trainer": "Sofia Lind", "held_on": today - timedelta(days=40), "responsible_id": demo_user.id,
            "document_ids": [Command.set((welding | inspection).ids)],
            "effectiveness_method": "Re-inspection of 20 frames by the quality manager",
            "attendee_ids": [Command.set([people["Sofia Lind"].id, people["demo"].id])],
        }))
        visual_training._iso_move("held")
        Training.create({
            "name": "MAG welding, level 2 course", "competence_id": mag.id, "level": "2",
            "trainer": "Regional welding school", "responsible_id": admin.id,
            "attendee_ids": [Command.set(people["Ali Hassan"].ids)],
        })
        standards = env["tk.iso.standard"].search([("code", "=", "9001")])
        env["tk.iso.auditor.qualification"].create([
            {"user_id": admin.id, "lead": True, "standard_ids": [Command.set(standards.ids)],
             "valid_until": today + timedelta(days=400), "note": "Lead auditor course (40 h), 12 audits."},
            {"user_id": demo_user.id, "standard_ids": [Command.set(standards.ids)],
             "valid_until": today + timedelta(days=200), "note": "Internal auditor course (16 h)."},
        ])

        # Communication plan (7.4)
        env["tk.iso.communication"].create([
            {"subject": "Quality KPIs and objectives", "audience": "All staff", "channel": "notice_board",
             "frequency": "monthly", "owner_id": admin.id, "last_done_on": today - timedelta(days=25),
             "review_on": today + timedelta(days=5)},
            {"subject": "Management review results", "audience": "Department heads", "channel": "meeting",
             "frequency": "yearly", "owner_id": admin.id, "last_done_on": today - timedelta(days=200),
             "review_on": today + timedelta(days=165)},
            {"subject": "Status of open complaints", "direction": "external", "audience": "Key customers",
             "channel": "email", "frequency": "quarterly", "owner_id": demo_user.id,
             "last_done_on": today - timedelta(days=80), "review_on": today + timedelta(days=10)},
            {"subject": "Changes to legal requirements", "audience": "Process owners", "channel": "email",
             "frequency": "as_needed", "owner_id": admin.id},
        ])

        # Monitoring and measuring equipment (7.1.5)
        Equipment, Calibration = env["tk.iso.equipment"], env["tk.iso.calibration"]
        lab = env["res.partner"].create({"name": "Nordic Metrology Lab", "is_company": True})

        def calibrate(equipment, days_ago, found, left=None, **vals):
            calibration = Calibration.create({
                "equipment_id": equipment.id, "performed_on": today - timedelta(days=days_ago),
                "performed_by_id": admin.id, "as_found_error": found,
                "as_left_error": found if left is None else left, "traceability": "Gauge blocks set GB-01", **vals})
            calibration._iso_move("done")
            return calibration

        def equipment(xmlid, **vals):
            return ref(xmlid, Equipment.create({"process_id": processes["PRD"].id, "owner_id": demo_user.id, **vals}))

        calibrate(equipment("demo_equipment_caliper", code="CAL-001", name="Digital caliper 0-150 mm",
                            unit="mm", range_text="0-150 mm", tolerance=0.02, location="Final inspection"),
                  300, 0.01)
        calibrate(equipment("demo_equipment_micrometer", code="MIC-001", name="Outside micrometer 25-50 mm",
                            unit="mm", range_text="25-50 mm", tolerance=0.004, location="Final inspection"),
                  355, 0.002)
        calibrate(equipment("demo_equipment_thermometer", code="TH-001", name="Paint booth thermometer",
                            unit="°C", range_text="0-60 °C", tolerance=0.5, location="Paint line"),
                  30, 0.2, external=True, lab_id=lab.id, certificate_no="NML-2026-0415",
                  traceability="National temperature standard")
        pressure = equipment("demo_equipment_pressure", code="PG-001", name="Pressure gauge 0-16 bar", unit="bar",
                             range_text="0-16 bar", tolerance=0.25, interval_days=180, location="Hydraulic test bench")
        calibrate(pressure, 200, 0.1)
        oot = calibrate(pressure, 15, 0.6, 0.1)
        oot.oot_assessment_id.affected_note = "Pressure tests of hydraulic frames, orders 4410 to 4432."
        weld_gauge = equipment("demo_equipment_weld_gauge", code="WG-001", name="Weld gauge set", unit="mm",
                               tolerance=0.1, location="Welding cells")
        calibrate(weld_gauge, 330, 0.05)
        weld_gauge._iso_move("out_of_service", reason="Sent to the laboratory")
        lab_result = calibrate(weld_gauge, 0, 0.3, 0.05, external=True, lab_id=lab.id, certificate_no="NML-2026-0533")
        assessment = lab_result.oot_assessment_id
        assessment.write({
            "affected_note": "Fillet weld checks since the last calibration: 214 frames.",
            "decision": "no_impact",
            "decision_note": "The error (0.3 mm) is well inside the drawing tolerance for fillet welds (±1 mm).",
        })
        sign(assessment, admin, "verified", "Impact assessed with the welding coordinator", "decided")
        weld_gauge._iso_move("in_service", reason="Calibrated and assessed")

    def _tk_iso_load_demo_operation(self, processes, supplier_risk):
        """Phase 3 demo (clause 8.4, 8.7, 9.1.2, 10.2): the hold-tag story of cracked welds, its repeat,
        a supplier problem with an overdue answer, complaints and the approved supplier list."""
        company = self
        admin = self.env.ref("base.user_admin")
        demo_user = self.env.ref("base.user_demo", raise_if_not_found=False)
        if not demo_user:
            return
        env = self.with_company(company).env
        today = fields.Date.today()
        ref = company._tk_iso_demo_ref
        sign = company._tk_iso_demo_sign
        Partner = env["res.partner"]

        # Approved supplier list (8.4)
        castings, coating, steel, fasteners = Partner.create([
            {"name": name, "is_company": True, "email": email} for name, email in (
                ("Nordic Castings AB", "quality@nordic-castings.example.com"),
                ("BlueCoat Finishing", "info@bluecoat.example.com"),
                ("Baltic Steel Trading", "sales@baltic-steel.example.com"),
                ("Fasteners Direct GmbH", "qa@fasteners.example.com"))])
        Approval, Evaluation = env["tk.iso.supplier.approval"], env["tk.iso.supplier.evaluation"]

        def evaluation(approval, quality, delivery, responsiveness, days_ago=10):
            record = Evaluation.create({
                "approval_id": approval.id, "period_from": today - timedelta(days=days_ago + 180),
                "period_to": today - timedelta(days=days_ago), "evaluator_id": admin.id, "quality_score": quality,
                "delivery_score": delivery, "responsiveness_score": responsiveness})
            record._iso_move("done")
            return record

        castings_approval = ref("demo_supplier_castings", Approval.create({
            "partner_id": castings.id, "critical": True, "owner_id": demo_user.id,
            "scope_note": "Grey iron castings to drawing, up to 40 kg",
            "valid_until": today + timedelta(days=200),
            "certificate_ids": [Command.create({"name": "ISO 9001:2015", "number": "Q-88412",
                                                "issuer": "Example Certification Body",
                                                "issued_on": today - timedelta(days=1070),
                                                "expires_on": today + timedelta(days=25)})],
        }))
        sign(castings_approval, admin, "approved", "Process audit passed", "approved")
        evaluation(castings_approval, 88, 76, 80)
        coating_approval = Approval.create({
            "partner_id": coating.id, "owner_id": admin.id, "scope_note": "Powder coating of frames, RAL colours",
            "conditions": "Coating thickness report (5 points per frame) with every lot",
            "valid_until": today + timedelta(days=120)})
        sign(coating_approval, admin, "approved", "First article accepted", "conditional")
        steel_approval = Approval.create({
            "partner_id": steel.id, "owner_id": admin.id, "scope_note": "S355 plates and profiles",
            "valid_until": today + timedelta(days=90)})
        sign(steel_approval, admin, "approved", "Mill certificates checked", "approved")
        evaluation(steel_approval, 40, 45, 55)
        steel_approval.reason = "Score 45 (grade D): three lots without 3.1 certificates, late deliveries."
        steel_approval._iso_move("probation", reason="Low evaluation score")
        Approval.create({"partner_id": fasteners.id, "owner_id": demo_user.id,
                         "scope_note": "Bolts and nuts, property class 8.8"})

        # The hold-tag story: cracked welds on frame type B (8.7, 10.2)
        NC, Capa = env["tk.iso.nonconformity"], env["tk.iso.capa"]
        weld = ref("demo_nc_weld", NC.create({
            "title": "Cracked fillet welds on frame type B", "source": "product", "nc_type": "product",
            "severity": "major", "process_id": processes["PRD"].id, "owner_id": demo_user.id,
            "detected_on": today - timedelta(days=21), "detected_by_id": admin.id,
            "item_ref": "FR-B12", "qty_affected": 12,
            "description": "Final inspection found cracks in the fillet welds of 12 frames (dye penetrant test). "
                           "Drawing FR-B12 requires crack-free welds (ISO 5817 level C).",
            "item_description": "Frames FR-B12, lots 2610-2612",
        }))
        weld.containment = "12 frames on hold with red hold tags in hall A. The 40 frames delivered last month were " \
                           "checked at the customer: no cracks."
        weld._iso_move("contained")
        weld.with_user(admin).action_verify_containment()
        weld._iso_move("investigating")
        Disposition = env["tk.iso.nc.disposition"]
        rework = Disposition.create({"nc_id": weld.id, "item_description": "Frames FR-B12 with one cracked weld",
                                     "qty": 8, "decision": "rework", "reason": "Cracks are local and accessible."})
        scrap = Disposition.create({"nc_id": weld.id, "item_description": "Frames FR-B12 with cracked base metal",
                                    "qty": 4, "decision": "scrap", "reason": "Crack runs into the base metal."})
        for line in rework | scrap:
            sign(line, admin, "approved", "Decided with the welding coordinator", "approved")
        rework.write({"executed_on": today - timedelta(days=15), "reverified": True,
                      "execution_note": "Ground out and rewelded in cell 2; dye penetrant test passed on all 8."})
        rework._iso_move("executed")
        scrap.write({"executed_on": today - timedelta(days=16), "execution_note": "Cut up and sent to the scrap bin."})
        scrap._iso_move("executed")

        rca = ref("demo_rca_weld", env["tk.iso.rca"].create({
            "method": "fishbone", "owner_id": demo_user.id, "team_ids": [Command.set((admin | demo_user).ids)],
            "problem": "Cracked fillet welds on 12 frames FR-B12, lots 2610-2612, all welded on night shift.",
            "why_ids": [
                Command.create({"name": "The weld metal cooled too fast and cracked", "sequence": 1}),
                Command.create({"name": "The 30 mm plates were cold when welded", "sequence": 2}),
                Command.create({"name": "Nobody preheated the plates", "sequence": 3}),
                Command.create({"name": "The work instruction has no preheat step for plates over 25 mm",
                                "sequence": 4, "category": "method", "root_cause": True, "verified": True,
                                "evidence": "WI-PRD-001 Rev. 1 checked; trial: preheated plates do not crack."}),
            ],
            "cause_ids": [
                Command.create({"name": "No preheat step for plates over 25 mm", "category": "method",
                                "root_cause": True, "verified": True,
                                "evidence": "Trial on 6 joints: cracks only without preheat."}),
                Command.create({"name": "Hall at 8 °C at night in winter", "category": "environment", "verified": True,
                                "evidence": "Temperature log of hall A."}),
                Command.create({"name": "New welder on night shift", "category": "people",
                                "evidence": "Ruled out: the experienced welder's frames cracked too."}),
                Command.create({"name": "Worn wire feeder rolls", "category": "machine"}),
                Command.create({"name": "Wire batch with higher hydrogen", "category": "material"}),
            ],
            "conclusion": "The welding instruction had no preheat step for plates over 25 mm; on cold nights the "
                          "thick plates cooled the welds too fast.",
        }))
        weld.rca_id = rca
        rca._iso_move("concluded")
        correction = Capa.create({
            "title": "Rework and scrap the 12 frames", "action_type": "correction", "nc_id": weld.id,
            "owner_id": demo_user.id, "process_id": processes["PRD"].id, "due_date": today - timedelta(days=14),
            "description": "Rework 8 frames, scrap 4 (see dispositions)."})
        correction._iso_move("planned")
        correction._iso_move("in_progress")
        correction._iso_move("implemented")
        correction._iso_move("checking")
        correction.effectiveness_result = "All 8 reworked frames passed the dye penetrant test."
        sign(correction, admin, "verified", "Test reports checked", "effective")
        preheat = ref("demo_capa_preheat", Capa.create({
            "title": "Preheat plates over 25 mm before welding", "action_type": "corrective", "nc_id": weld.id,
            "owner_id": demo_user.id, "process_id": processes["PRD"].id, "due_date": today - timedelta(days=10),
            "description": "Add a preheat step (100 °C) to WI-PRD-001, buy two induction heaters, train the welders.",
            "effectiveness_criterion": "No cracked weld in the next 500 frames with plates over 25 mm",
            "effectiveness_check_on": today + timedelta(days=20), "effectiveness_direction": "at_most",
            "effectiveness_target": 0, "effectiveness_unit": "cracked welds",
        }))
        preheat._iso_move("planned")
        preheat._iso_move("in_progress")
        preheat._iso_move("implemented")
        weld._iso_move("action")
        weld._iso_move("verifying")
        Cost = env["tk.iso.cost.entry"]
        Cost.create([
            {"res_model": weld._name, "res_id": weld.id, "date": today - timedelta(days=15),
             "category": "internal_failure", "description": "Rework labour, 16 h", "amount": 640,
             "process_id": processes["PRD"].id},
            {"res_model": weld._name, "res_id": weld.id, "date": today - timedelta(days=16),
             "category": "internal_failure", "description": "4 scrapped frames", "amount": 1120,
             "process_id": processes["PRD"].id},
            {"res_model": preheat._name, "res_id": preheat.id, "date": today - timedelta(days=12),
             "category": "prevention", "description": "Two induction heaters", "amount": 2400,
             "process_id": processes["PRD"].id},
            {"date": today - timedelta(days=40), "category": "appraisal", "description": "Dye penetrant test kits",
             "amount": 450, "process_id": processes["PRD"].id},
            {"date": today - timedelta(days=70), "category": "prevention", "description": "Welder refresher training",
             "amount": 900, "process_id": processes["PRD"].id},
        ])
        # the same item again: flagged as a repeat, severity raised
        ref("demo_nc_weld_repeat", NC.create({
            "title": "Cracked weld on frame FR-B12, lot 2618", "source": "product", "nc_type": "product",
            "process_id": processes["PRD"].id, "owner_id": demo_user.id, "detected_by_id": demo_user.id,
            "item_ref": "FR-B12", "qty_affected": 1,
            "detected_on": today - timedelta(days=2), "description": "One crack at a gusset weld, plate 30 mm.",
        }))

        # A supplier problem: porous castings, corrective action request overdue
        porous = ref("demo_nc_castings", NC.create({
            "title": "Porous castings at machining", "source": "supplier", "nc_type": "product", "severity": "minor",
            "process_id": processes["PUR"].id, "owner_id": admin.id, "partner_id": castings.id,
            "item_ref": "CB-220", "qty_affected": 15, "detected_on": today - timedelta(days=20),
            "description": "15 of 60 bearing housings CB-220 show porosity after machining.",
            "containment": "Lot quarantined; remaining 45 housings X-rayed: 3 more rejected.",
        }))
        porous._iso_move("contained")
        porous.with_user(admin).action_verify_containment()
        scar = env["tk.iso.scar"].browse(porous.with_user(admin).action_new_scar()["res_id"])
        scar._iso_move("sent")
        scar.requested_response_by = today - timedelta(days=2)
        ref("demo_scar_castings", scar)
        # a risk action from the planning demo
        Capa.create({
            "title": "Qualify a second casting supplier", "action_type": "risk_action", "risk_id": supplier_risk.id,
            "owner_id": admin.id, "process_id": processes["PUR"].id, "due_date": today + timedelta(days=60),
            "description": "Send the CB-220 drawing to two foundries, run first-article inspection.",
            "effectiveness_criterion": "A second approved supplier delivers a conforming lot",
            "effectiveness_check_on": today + timedelta(days=120)})._iso_move("planned")

        # Complaints (9.1.2): one answered and closed, one acknowledged late
        customer = Partner.create({"name": "Nordwerk Maschinenbau GmbH", "is_company": True,
                                   "email": "einkauf@nordwerk.example.com"})
        Complaint = env["tk.iso.complaint"]
        paint = ref("demo_complaint_paint", Complaint.create({
            "subject": "Paint damage on 6 frames", "partner_id": customer.id, "channel": "email",
            "received_at": fields.Datetime.now() - timedelta(hours=2), "owner_id": demo_user.id,
            "process_id": processes["SAL"].id, "order_ref": "PO 4500123", "item_ref": "FR-A20", "severity": "major",
            "description": "6 of 20 frames delivered with scratched paint on the top beam.",
        }))
        paint._iso_move("acknowledged")
        paint._iso_move("investigating")
        transport_nc = env["tk.iso.nonconformity"].browse(paint.action_raise_ncr()["res_id"])
        transport_nc.write({"title": "Frames scratched in transport: no corner protection", "process_id":
                            processes["SAL"].id})
        paint.response = "<p>The frames rubbed against each other during transport. We now separate them with " \
                         "corner protectors and send you 6 replacement frames this week.</p>"
        paint._iso_move("responded")
        paint.write({"customer_reaction": "accepted", "rating": "4"})
        Cost.create({"res_model": paint._name, "res_id": paint.id, "date": today - timedelta(days=5),
                     "category": "external_failure", "description": "6 replacement frames and freight",
                     "amount": 2150, "process_id": processes["SAL"].id})
        sign(paint, admin, "closed", "Customer accepted the replacement", "closed")
        Complaint.create({
            "subject": "Missing material certificates", "partner_id": customer.id, "channel": "phone",
            "received_at": fields.Datetime.now() - timedelta(hours=30), "owner_id": admin.id,
            "description": "Delivery note DN-2026-311 came without the 3.1 material certificates."})
        Complaint._cron_deadlines()

        # the open out-of-tolerance assessment of the pressure gauge becomes an NCR
        pressure = self.env.ref("tk_iso_compliance.demo_equipment_pressure", raise_if_not_found=False)
        if pressure and pressure.oot_ids:
            pressure.oot_ids[:1].action_raise_ncr()

    def _tk_iso_load_demo_check(self, processes):
        """Phase 4 demo (clause 9): approved KPIs and their snapshot, the audit programme with a closed audit of
        fabrication and welding, a planned audit of sales, and a signed management review with its follow-ups."""
        company = self
        admin = self.env.ref("base.user_admin")
        demo_user = self.env.ref("base.user_demo", raise_if_not_found=False)
        if not demo_user:
            return
        env = self.with_company(company).env
        today = fields.Date.today()
        now = fields.Datetime.now()
        ref = company._tk_iso_demo_ref
        sign = company._tk_iso_demo_sign

        # KPIs (9.1.1): the starting set approved by the ISO manager, last month frozen in a snapshot
        Kpi = env["tk.iso.kpi"]
        for kpi in Kpi.search([("company_id", "=", company.id)]):
            kpi.with_user(admin).action_approve()
        complaints_objective = self.env.ref("tk_iso_compliance.demo_objective_complaints", raise_if_not_found=False)
        if complaints_objective:
            complaints_objective.kpi_id = Kpi.search([("company_id", "=", company.id), ("code", "=", "CMP_RECEIVED")])
        env["tk.iso.kpi.snapshot"]._tk_iso_take(company, "scheduled", today.replace(day=1) - timedelta(days=1))

        # Audit programme (9.2.2), led by the administrator qualified in the Phase 2 demo: risk-based; the standards add-ons add the standard and activate it
        programme = ref("demo_audit_programme", env["tk.iso.audit.programme"].create({
            "name": f"Internal audit programme {today.year}", "owner_id": admin.id, "frequency_basis": "risk_based",
            "objectives": "Every process audited at least once a year, high-risk processes twice; "
                          "verify the readiness for ISO 9001:2026 before the transition audit.",
        }))

        # A closed process audit of fabrication: one nonconformity (raised as an NCR), one observation
        Audit, Line = env["tk.iso.audit"], env["tk.iso.audit.line"]
        production = processes["PRD"]
        audit = ref("demo_audit_production", Audit.create({
            "title": "Process audit: fabrication and welding", "programme_id": programme.id, "audit_type": "process",
            "process_ids": [Command.set(production.ids)], "date_start": today - timedelta(days=25),
            "date_end": today - timedelta(days=24),
            "scope": "Cutting, welding and painting of steel frames in hall A, day and night shift.",
            "plan_html": "<p>08:00 opening meeting · 08:30 laser cutting · 10:00 welding cells 1-4 · 13:00 paint "
                         "line · 15:00 records review · 16:00 closing meeting</p>",
            "team_ids": [Command.create({"user_id": admin.id, "role": "lead"})],
        }))
        audit._iso_move("planned")
        questions = [
            ("Are the welders qualified (ISO 9606) for the joints they weld?", "compliant",
             "Qualification matrix checked for 6 welders on cells 1-4: all valid."),
            ("Is preheat applied and recorded for plates over 25 mm?", "nc",
             "Job 4471, 30 mm base plates: no preheat record; the welder said preheat was skipped to save time."),
            ("Are nonconforming frames tagged and kept apart?", "observation",
             "Hold area marked, but two tagged frames stood next to the shipping area."),
            ("Are gauges and calipers calibrated and labelled?", "compliant",
             "Calipers CAL-01 to CAL-04 labelled, certificates on file."),
        ]
        lines = Line.create([{"audit_id": audit.id, "sequence": number, "question": question,
                              "process_id": production.id, "auditee_id": demo_user.id}
                             for number, (question, _score, _evidence) in enumerate(questions, 1)])
        audit.opening_at = now - timedelta(days=25)
        audit._iso_move("in_progress")
        for line, (_question, score, evidence) in zip(lines, questions):
            line.evidence_note = evidence
            line._set_score(score)
        audit._iso_move("reporting")
        audit.finding_ids.filtered(lambda finding: finding.grade == "minor").with_user(admin).action_raise_ncr()
        audit.write({
            "summary": "<p>Fabrication works as planned and welder qualification is under control. Preheat is not "
                       "applied consistently on thick plates (NCR raised); held frames must be kept away from "
                       "shipping.</p>",
            "closing_at": now - timedelta(days=24),
        })
        sign(audit, admin, "approved", "Audit report agreed at the closing meeting", "closed")

        # A planned audit of sales and order handling
        sales_audit = ref("demo_audit_sales", Audit.create({
            "title": "Process audit: sales and order handling", "programme_id": programme.id,
            "process_ids": [Command.set(processes["SAL"].ids)], "date_start": today + timedelta(days=20),
            "scope": "Enquiry review, order confirmation and changes to confirmed orders.",
            "team_ids": [Command.create({"user_id": admin.id, "role": "lead"})],
        }))
        sales_audit._iso_move("planned")

        # Management review (9.3): last half-year signed, its decisions followed up; the next one prepared
        Review = env["tk.iso.management.review"]
        review = ref("demo_mr_h1", Review.create({
            "title": "Management review, first half-year", "period_from": today - timedelta(days=200),
            "period_to": today - timedelta(days=20), "meeting_at": now - timedelta(days=14), "chair_id": admin.id,
            "attendee_ids": [Command.set((admin | demo_user).ids)],
        }))
        review._iso_move("scheduled")
        review.action_prepare_inputs()
        discussions = {
            "nonconformities": "Weld cracks on thick plates: preheat must become a fixed step.",
            "satisfaction": "No complaints in the period; ask the main customers for a rating with the next delivery.",
            "suppliers": "Nordic Castings delivered porous housings and has not answered the SCAR yet.",
            "resources": "A second preheat torch is needed in cell 3.",
        }
        for line in review.input_ids:
            line.discussion = discussions.get(line.code, "Reviewed; no action needed.")
        review._iso_move("held")
        review.write({
            "conclusion": "<p>The quality management system is suitable and adequate. It is effective except for "
                          "weld preheat on thick plates, which gets a corrective action. The system supports the "
                          "growth plan; the ISO 9001:2026 transition continues as planned.</p>",
            "output_ids": [
                Command.create({"kind": "improvement", "decision": "Add a preheat check to the welding traveller",
                                "owner_id": demo_user.id, "due_date": today + timedelta(days=30)}),
                Command.create({"kind": "resources", "decision": "Buy a second preheat torch for cell 3",
                                "owner_id": admin.id, "due_date": today + timedelta(days=45)}),
                Command.create({"kind": "system_change",
                                "decision": "Qualify a second casting supplier for the CB-220 housing",
                                "owner_id": admin.id, "due_date": today + timedelta(days=90)}),
            ],
        })
        sign(review, admin, "approved", "Minutes agreed by the management team", "closed")
        improvement, torch, _supplier = review.output_ids.sorted("id")
        improvement.action_create_capa()
        torch.action_create_task()
        next_review = ref("demo_mr_h2", Review.create({
            "title": "Management review, second half-year", "period_from": today - timedelta(days=19),
            "period_to": today + timedelta(days=160), "meeting_at": now + timedelta(days=165), "chair_id": admin.id,
            "attendee_ids": [Command.set((admin | demo_user).ids)],
        }))
        next_review._iso_move("scheduled")
        next_review.action_prepare_inputs()

    @api.model
    def _tk_iso_demo_company_standard(self, standard_xmlid, edition_xmlid, target_xmlid, clause_links):
        """Demo for a standards add-on: the main company runs ``edition``, certified, and starts the transition.

        clause_links: {record xml id: [clause numbers of the edition in force]}.
        """
        company = self.env.ref("base.main_company")
        env = self.with_company(company).env
        edition = self.env.ref(edition_xmlid)
        certification_body = env["res.partner"].search([("name", "=", "Example Certification Body")], limit=1) or \
            env["res.partner"].create({"name": "Example Certification Body", "is_company": True})
        standard = env["tk.iso.company.standard"].create({
            "company_id": company.id,
            "standard_id": self.env.ref(standard_xmlid).id,
            "edition_id": edition.id,
            "scope_statement": "Design-to-order fabrication, welding and painting of steel frames at the main site.",
            "certification_body_id": certification_body.id,
            "certificate_no": f"DEMO-{edition.standard_id.code}-0042",
            "certificate_expiry": fields.Date.today() + timedelta(days=500),
            "climate_relevant": "yes",
            "climate_determination": "Heat days affect welding and painting; see the context issue and its risk.",
        })
        standard.owner_id = self.env.ref("base.user_admin")
        standard.action_load_clauses()
        standard._iso_move("certified")
        clauses = {clause.number: clause for clause in edition.clause_ids}
        for xmlid, numbers in clause_links.items():
            record = self.env.ref(xmlid, raise_if_not_found=False)
            if record:
                record.clause_ids = [Command.link(clauses[number].id) for number in numbers if number in clauses]
        owner = self.env.ref("base.user_admin")
        lines = standard.applicability_ids
        lines.filtered(lambda line: line.clause_id.number in ("4.1", "4.2", "4.4.1", "6.1.1", "6.1.2"))\
            .write({"owner_id": owner.id, "assessment": "ready"})
        lines.filtered(lambda line: line.clause_id.number == "8.3.1").write({
            "applicable": False, "justification": "We build to customer drawings; we do not design products."})
        if target_xmlid:
            wizard = env["tk.iso.transition.wizard"].create({
                "company_standard_id": standard.id, "target_edition_id": self.env.ref(target_xmlid).id,
                "owner_id": owner.id})
            wizard.action_confirm()
        # the audit programme covers the standard and proposes the audits that fall due
        programme = self.env.ref("tk_iso_compliance.demo_audit_programme", raise_if_not_found=False)
        if programme:
            programme.company_standard_ids = [Command.link(standard.id)]
            if programme.state == "draft":
                programme._iso_move("active")
                programme.action_propose()
        # the certification body reads the evidence through a share link (the link itself is never stored)
        Share = env["tk.iso.evidence.share"]
        if not Share.search_count([("company_id", "=", company.id)]):
            share = Share.create({
                "name": f"{certification_body.name}: surveillance audit", "company_id": company.id,
                "company_standard_id": standard.id, "partner_id": certification_body.id,
                "date_from": fields.Date.today().replace(month=1, day=1), "date_to": fields.Date.today(),
                "expires_at": fields.Datetime.now() + timedelta(days=14),
            })
            share._tk_iso_issue_token()
        return standard
