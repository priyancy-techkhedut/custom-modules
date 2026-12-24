from odoo import fields, models


class HalVehicleHighlight(models.Model):
    _name = "hal.vehicle.highlight"
    _description = "Vehicle Highlight"
    _order = "sequence, id"

    vehicle_id = fields.Many2one(
        "hal.vehicle", string="Vehicle", required=True, ondelete="cascade"
    )
    sequence = fields.Integer(string="Sequence", default=10)
    icon = fields.Char(
        string="Icon Class",
        help="e.g. 'bi bi-geo-alt', a Bootstrap Icons / Flaticon class",
    )
    text = fields.Char(string="Text", required=True)