# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models, fields, api


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    rating = fields.Float(string="Rating", digits=(2, 1), store=True)

    compatible_vehicle_ids = fields.Many2many(
        "hal.vehicle",
        "hal_vehicle_product_rel",
        "product_id",
        "vehicle_id",
        string="Compatible Vehicles",
    )

    is_popular = fields.Boolean(string="Is Popular ?")

    powder_coated = fields.Char(string="Coating")
    acc_series = fields.Char(string="Vehicle Series")
    warranty_type = fields.Char(string="Warranty Type")
    warranty_month = fields.Integer(string="Warranty Month")

    # features
    accessory_fitment_ids = fields.One2many(
        "hal.accessory.fitment",
        "product_tmpl_id",
        string="Confirmed Fitment",
    )

    accessory_included_ids = fields.One2many(
        "hal.accessory.included",
        "product_tmpl_id",
        string="What's Included",
    )

    accessory_fitting_ids = fields.One2many(
        "hal.accessory.fitting",
        "product_tmpl_id",
        string="Fitting",
    )

    # ---- overview tab ----
    overview = fields.Html(string="Overview")

    # Specifications template
    accessory_spec_template_id = fields.Many2one(
        "hal.accessory.specification.template",
        string="Template",
    )

    # Specifications
    # Construction
    material = fields.Char(string="Material", help="e.g. Steel tube & plate")
    finish = fields.Char(string="Finish", help="e.g. Powder coated black")
    welding = fields.Char(string="Welding", help="e.g. Jig-welded")
    weight = fields.Char(string="Weight", help="e.g. 000 kg")
    built_at = fields.Char(string="Built At", help="e.g. Arusha, Tanzania")

    # Features
    winch_mount = fields.Char(string="Winch Mount", help="e.g. Integrated")
    recovery_points = fields.Char(string="Recovery Points", help="e.g. 2, rated")
    light_mounts = fields.Char(string="Light Mounts", help="e.g. Driving & spot")
    headlight_guards = fields.Char(string="Headlight Guards", help="e.g. Included")
    aerial_mounts = fields.Char(string="Aerial Mounts", help="e.g. 2")

    # Supply
    fitment = fields.Char(string="Fitment", help="e.g. Land Cruiser 79 & 76")
    lead_time = fields.Char(string="Lead Time", help="e.g. On request")
    warranty = fields.Char(string="Warranty", help="e.g. 12 months")
    delivery = fields.Char(string="Delivery", help="e.g. East Africa")
    export = fields.Char(string="Export", help="e.g. On request")


    @api.onchange("accessory_spec_template_id")
    def _onchange_spec_template_id(self):
        if not self.accessory_spec_template_id:
            return

        template = self.accessory_spec_template_id

        self.material = template.material
        self.finish = template.finish
        self.welding = template.welding
        self.weight = template.weight
        self.built_at = template.built_at

        self.winch_mount = template.winch_mount
        self.recovery_points = template.recovery_points
        self.light_mounts = template.light_mounts
        self.headlight_guards = template.headlight_guards
        self.aerial_mounts = template.aerial_mounts

        self.fitment = template.fitment
        self.lead_time = template.lead_time
        self.delivery = template.delivery
        self.warranty = template.warranty
        self.export = template.export


