from odoo import fields, models


class HalAccessoryFitment(models.Model):
    _name = "hal.accessory.fitment"
    _description = "Accessory Confirmed Fitment"
    _order = "sequence, id"

    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Accessory",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(string="Sequence")
    text = fields.Char(
        string="Fitment",required=True,
        help="e.g. Toyota Land Cruiser 79 Series",
    )


class HalAccessoryIncluded(models.Model):
    _name = "hal.accessory.included"
    _description = "Accessory What's Included"
    _order = "sequence, id"

    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Accessory",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(string="Sequence")
    text = fields.Char(
        string="Included Item",required=True,
        help="e.g. Bullbar assembly, powder coated",
    )


class HalAccessoryFitting(models.Model):
    _name = "hal.accessory.fitting"
    _description = "Accessory Fitting Information"
    _order = "sequence, id"

    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Accessory",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(string="Sequence")
    text = fields.Char(
        string="Fitting Information",required=True,
        help="e.g. Bolt-on installation with no cutting or welding",
    )