# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _tk_iso_load_demo_ohs(self):
        """Demo: hazards of the fabrication shop, a near miss, a cut and a lost-time back injury, a committee."""
        company = self.env.ref("base.main_company")
        admin = self.env.ref("base.user_admin")
        env = self.with_company(company).env
        ref = self.env.ref
        sign = company._tk_iso_demo_sign
        now = fields.Datetime.now()
        production = ref("tk_iso_compliance.demo_process_production", raise_if_not_found=False)
        clauses = {clause.number: clause for clause in env["tk.iso.clause"].search(
            [("edition_id.standard_id.code", "=", "45001"), ("edition_id.status", "=", "current")])}
        Resource = env["resource.resource"]
        people = Resource.search([("company_id", "in", (company.id, False)), ("resource_type", "=", "user")], limit=4)
        if len(people) < 2:
            people |= Resource.create([{"name": name, "company_id": company.id, "resource_type": "user"}
                                       for name in ("Jonas Weber", "Ana Costa")])

        def demo_ref(name, record):
            return company._tk_iso_demo_ref(name, record, module="tk_iso_compliance")

        def clause_ids(*numbers):
            return [fields.Command.set([clauses[number].id for number in numbers if number in clauses])]

        Hazard = env["tk.iso.ohs.hazard"]
        base = {"owner_id": admin.id, "process_id": production.id if production else False}
        crushing = demo_ref("demo_hazard_crushing", Hazard.create({
            **base, "title": "Crushing of hands at the press brake", "activity": "Bending frames on press brakes 1-3",
            "hazard_type": "mechanical", "exposed_group": "Press operators, setters", "location": "Hall B",
            "harm": "Crushed or amputated fingers.", "likelihood": 3, "severity": 5,
            "residual_likelihood": 1, "residual_severity": 5, "clause_ids": clause_ids("6.1.2.1", "8.1.2"),
            "obligation_ids": [fields.Command.set(
                ref("tk_iso_compliance.demo_obligation_machine_guards").ids)],
            "control_ids": [
                fields.Command.create({"level": "engineering", "description": "Light curtains with interlock"}),
                fields.Command.create({"level": "administrative", "description": "Shift check of the light curtains"}),
            ],
        }))
        handling = demo_ref("demo_hazard_handling", Hazard.create({
            **base, "title": "Manual handling of frames", "activity": "Moving frames between stations",
            "hazard_type": "ergonomic", "exposed_group": "Welders, painters", "harm": "Back injuries.",
            "likelihood": 4, "severity": 3, "residual_likelihood": 3, "residual_severity": 3,
            "control_ids": [
                fields.Command.create({"level": "engineering", "description": "Vacuum lifter at the welding cells",
                                       "status": "planned", "due_date": fields.Date.today() + timedelta(days=60)}),
                fields.Command.create({"level": "administrative", "description": "Two-person lift above 25 kg"}),
            ],
        }))
        fumes = demo_ref("demo_hazard_fumes", Hazard.create({
            **base, "title": "Welding fumes", "activity": "MAG welding", "hazard_type": "chemical",
            "exposed_group": "Welders", "harm": "Respiratory illness.", "likelihood": 4, "severity": 4,
            "residual_likelihood": 2, "residual_severity": 4,
            "control_ids": [
                fields.Command.create({"level": "engineering", "description": "Fume extraction at each cell"}),
                fields.Command.create({"level": "ppe", "description": "Powered respirator helmets"}),
            ],
        }))
        workload = demo_ref("demo_hazard_workload", Hazard.create({
            **base, "title": "Work pressure in the order peak", "activity": "Production planning",
            "hazard_type": "psychosocial", "exposed_group": "All production staff", "likelihood": 3, "severity": 3,
            "control_ids": [fields.Command.create({"level": "administrative",
                                                   "description": "Overtime limit and weekly workload review"})],
        }))
        (crushing | handling | fumes | workload)._iso_move("assessed")

        Incident = env["tk.iso.ohs.incident"]
        near_miss = demo_ref("demo_incident_forklift", Incident.create({
            "title": "Forklift nearly hit a pedestrian at the hall B gate", "kind": "near_miss",
            "occurred_at": now - timedelta(days=12), "location": "Hall B gate", "owner_id": admin.id,
            "description": "A forklift reversed out of the gate while a welder walked past; no contact.",
            "immediate_actions": "Gate area marked; drivers briefed.",
        }))
        near_miss._iso_move("investigating")
        cut = Incident.create({
            "title": "Cut on a sharp frame edge", "kind": "first_aid", "occurred_at": now - timedelta(days=30),
            "location": "Welding cell 2", "owner_id": admin.id, "person_ids": [fields.Command.set(people[:1].ids)],
            "description": "A welder cut his forearm on an unground frame edge.",
            "immediate_actions": "First aid; frames deburred before welding.",
        })
        cut._iso_move("investigating")
        cut._iso_move("actions")
        sign(cut, admin, "closed", "Deburring step added; no further action", "closed")
        back = demo_ref("demo_incident_back", Incident.create({
            "title": "Back strain lifting a frame", "kind": "lost_time", "occurred_at": now - timedelta(days=20),
            "location": "Welding cell 3", "owner_id": admin.id, "lost_days": 4,
            "person_ids": [fields.Command.set(people[1:2].ids)], "hazard_id": handling.id,
            "description": "A welder lifted a 32 kg frame alone and strained his back.",
            "immediate_actions": "Sent to the doctor; frames above 25 kg lifted by two people until the lifter arrives.",
            "clause_ids": clause_ids("10.2"),
        }))
        back._iso_move("investigating")
        back.action_open_rca()

        consultation = demo_ref("demo_consultation_committee", env["tk.iso.ohs.consultation"].create({
            "topic": "Safety committee: light curtains and the vacuum lifter", "kind": "committee",
            "subject": "controls", "held_on": fields.Date.today() - timedelta(days=7), "non_managerial": True,
            "worker_ids": [fields.Command.set(people.ids)],
            "outcome": "Workers asked for the lifter at cell 3 first; agreed. Light curtain checks to stay per shift.",
            "clause_ids": clause_ids("5.4"),
        }))
        consultation._iso_move("held")
        return True
