# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models

EHS_KPI_MODELS = ("tk.iso.compliance.obligation", "tk.iso.compliance.evaluation", "tk.iso.emergency.plan",
                  "tk.iso.emergency.drill")


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _tk_iso_ehs_install(self):
        return self._tk_iso_extend_kpi_models(EHS_KPI_MODELS)

    @api.model
    def _tk_iso_load_demo_ehs(self):
        """Demo: the fabrication company's legal register and emergency plans, moved through their statuses."""
        company = self.env.ref("base.main_company")
        admin = self.env.ref("base.user_admin")
        env = self.with_company(company).env
        sign = company._tk_iso_demo_sign

        def ref(name, record):
            return company._tk_iso_demo_ref(name, record, module="tk_iso_compliance")
        today = fields.Date.today()
        production = self.env.ref("tk_iso_compliance.demo_process_production", raise_if_not_found=False)
        clauses = {clause.number: clause for clause in env["tk.iso.clause"].search(
            [("edition_id.standard_id.code", "=", "14001"), ("edition_id.status", "=", "current")])}

        def link(record, *numbers):
            record.clause_ids = [fields.Command.link(clauses[number].id) for number in numbers if number in clauses]
            return record

        Obligation, Evaluation = env["tk.iso.compliance.obligation"], env["tk.iso.compliance.evaluation"]
        permit = ref("demo_obligation_air_permit", link(Obligation.create({
            "title": "Air emission permit, paint line", "source": "permit", "area": "environment",
            "authority": "District environment office", "reference": "Permit E-2023-117", "owner_id": admin.id,
            "requirement": "VOC emissions below 50 mg/Nm³; a yearly stack measurement by an accredited laboratory; "
                           "the report to the authority by 31 March.",
            "applies_to": "Paint line, hall A", "valid_until": today + relativedelta(days=45),
            "process_ids": [fields.Command.set(production.ids)] if production else False,
        }), "6.1.3", "9.1.2"))
        waste = ref("demo_obligation_waste", link(Obligation.create({
            "title": "Hazardous waste: storage, labelling and transport", "source": "law", "area": "environment",
            "authority": "National waste act", "reference": "Waste act §12, Directive 2008/98/EC",
            "owner_id": admin.id, "evaluation_months": 6,
            "requirement": "Hazardous waste stored on a sealed floor, every container labelled, collected by a "
                           "licensed carrier with a consignment note kept for 3 years.",
        }), "6.1.3", "9.1.2"))
        guards = ref("demo_obligation_machine_guards", Obligation.create({
            "title": "Machinery: guards and interlocks on the press brakes", "source": "law", "area": "health_safety",
            "authority": "Work equipment regulations", "reference": "Directive 2009/104/EC, annex I",
            "owner_id": admin.id,
            "requirement": "Light curtains working on every press brake; a documented check every shift.",
        }))
        minerals = ref("demo_obligation_conflict_minerals", Obligation.create({
            "title": "Customer: conflict-minerals declaration", "source": "customer", "area": "quality",
            "authority": "Nordwerk Maschinenbau GmbH", "reference": "Supplier quality manual §4.7",
            "owner_id": admin.id, "evaluation_months": 12,
            "requirement": "A yearly conflict-minerals reporting template (CMRT) for every steel grade supplied.",
        }))
        (permit | waste | guards | minerals)._iso_move("active")
        for obligation, result, evidence in (
                (permit, "compliant", "Stack measurement report LAB-2026-311: 31 mg/Nm³ (limit 50). Report sent."),
                (guards, "compliant", "Shift checklists for the last 3 months complete; light curtains tested."),
                (waste, "partial", "Store and consignment notes in order, but two waste-oil drums had no label.")):
            evaluation = Evaluation.create({"obligation_id": obligation.id, "date": today - relativedelta(days=20),
                                            "result": result, "evidence": evidence, "evaluator_id": admin.id})
            if result != "compliant":
                evaluation.with_user(admin).action_raise_ncr()
            sign(evaluation, admin, "verified", "Evaluated on site", "done")

        Plan, Drill = env["tk.iso.emergency.plan"], env["tk.iso.emergency.drill"]
        fire = ref("demo_emergency_fire", link(Plan.create({
            "title": "Fire in the paint store", "area": "integrated", "location": "Paint store, hall A",
            "responsible_id": admin.id, "drill_months": 12,
            "scenario": "Solvent vapour ignites while drums are decanted.",
            "consequences": "Burns, smoke inhalation; contaminated firewater reaching the drain.",
            "response": "<p>1. Press the fire alarm. 2. Evacuate to assembly point B. 3. Close the drain valve "
                        "with the spill kit. 4. Call the fire brigade (112). 5. Head count by the shift leader.</p>",
            "resources": "Foam extinguishers (4), drain covers, spill kit SK-02, assembly point B.",
        }), "8.2"))
        spill = ref("demo_emergency_spill", link(Plan.create({
            "title": "Hydraulic oil spill at the press brakes", "area": "environment", "location": "Hall B",
            "responsible_id": admin.id, "drill_months": 6,
            "scenario": "A hose bursts and up to 60 l of hydraulic oil spread on the floor.",
            "consequences": "Oil reaching the floor drain and the soil; slips.",
            "response": "<p>1. Stop the machine. 2. Contain with absorbent socks. 3. Cover the drain. "
                        "4. Collect as hazardous waste.</p>",
            "resources": "Spill kit SK-01 next to press brake 2.",
        }), "8.2"))
        ref("demo_emergency_gas", Plan.create({
            "title": "Gas leak at the welding station", "area": "health_safety", "location": "Welding cells",
            "responsible_id": admin.id,
            "scenario": "An acetylene cylinder valve leaks.",
        }))
        for plan in (fire, spill):
            sign(plan, admin, "approved", "Plan reviewed with the safety committee", "active")
        drill = Drill.create({"plan_id": fire.id, "date": today - relativedelta(months=3), "kind": "full",
                              "participants": 42, "duration_minutes": 4, "result": "effective",
                              "observations": "Hall A evacuated in 3 min 50 s; drain closed in 2 min."})
        drill._iso_move("done")
        partial = Drill.create({"plan_id": spill.id, "date": today - relativedelta(days=10), "kind": "partial",
                                "participants": 6, "duration_minutes": 12, "result": "partly",
                                "observations": "Spill contained, but the spill kit was half empty.",
                                "lessons": "Check the spill kits monthly and refill after use."})
        partial.action_create_capa()
        partial._iso_move("done")
        return True
