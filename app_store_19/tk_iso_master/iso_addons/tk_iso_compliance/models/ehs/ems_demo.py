# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _tk_iso_load_demo_ems(self):
        """Demo: the aspects register of the fabrication company, linked to its obligations and emergency plans."""
        company = self.env.ref("base.main_company")
        admin = self.env.ref("base.user_admin")
        env = self.with_company(company).env
        ref = self.env.ref
        production = ref("tk_iso_compliance.demo_process_production", raise_if_not_found=False)
        clauses = {clause.number: clause for clause in env["tk.iso.clause"].search(
            [("edition_id.standard_id.code", "=", "14001"), ("edition_id.status", "=", "current")])}
        Aspect = env["tk.iso.env.aspect"]
        common = {"owner_id": admin.id, "process_id": production.id if production else False,
                  "clause_ids": [fields.Command.set([clauses[number].id for number in ("6.1.2", "8.1")
                                                     if number in clauses])]}

        def aspect(xmlid, **vals):
            record = Aspect.create({**common, **vals})
            company._tk_iso_demo_ref(xmlid, record, module="tk_iso_compliance")
            return record

        voc = aspect("demo_aspect_voc", title="VOC emissions from spray painting", activity="Spray painting of frames",
                     impact_category="air", impact="Solvent vapour contributes to summer smog.", severity="4",
                     frequency="5", obligation_ids=[fields.Command.set(
                         ref("tk_iso_compliance.demo_obligation_air_permit").ids)],
                     controls="Activated-carbon filter on the paint booth; yearly stack measurement; "
                              "low-solvent paint for frames since 2025.")
        waste = aspect("demo_aspect_waste", title="Hazardous waste: paint sludge and waste oil",
                       activity="Painting and machine maintenance", impact_category="waste",
                       impact="Soil and groundwater contamination if stored or disposed of wrongly.", severity="4",
                       frequency="3", obligation_ids=[fields.Command.set(
                           ref("tk_iso_compliance.demo_obligation_waste").ids)],
                       controls="Sealed waste store, labelled drums, licensed carrier.")
        energy = aspect("demo_aspect_energy", title="Electricity for laser cutting and welding",
                        activity="Cutting and welding", impact_category="energy",
                        impact="Greenhouse gas emissions from the power used.", severity="3", frequency="5",
                        controls="Machines switched off at the end of the shift; energy meter per hall.")
        noise = aspect("demo_aspect_noise", title="Noise from the press brakes", activity="Bending",
                       impact_category="noise", impact="Noise for the neighbours at night.", severity="2",
                       frequency="3")
        spill = aspect("demo_aspect_oil_spill", title="Hydraulic oil spill", activity="Press brakes",
                       impact_category="soil", condition="emergency",
                       impact="Oil reaching the floor drain and the soil.", severity="5", frequency="1",
                       emergency_plan_id=ref("tk_iso_compliance.demo_emergency_spill").id,
                       controls="Spill kit at every press brake; drain covers.")
        aspect("demo_aspect_transport", title="Diesel exhaust from deliveries", activity="Delivery of frames",
               impact_category="climate", lifecycle_stage="transport", influence="influence",
               impact="CO₂ and particulates from the carrier's trucks.", stakeholder_concern=True)
        (voc | waste | energy | noise | spill)._iso_move("evaluated")
        return True
