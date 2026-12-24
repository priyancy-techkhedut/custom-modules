from odoo import fields, models


class HalVehicleImage(models.Model):
    _name = "hal.vehicle.image"
    _description = "Vehicle Gallery Image"
    _order = "sequence, id"

    vehicle_id = fields.Many2one(
        "hal.vehicle", string="Vehicle", required=True, ondelete="cascade"
    )
    sequence = fields.Integer(string="Sequence", default=10)
    title = fields.Char(string="Title")
    image = fields.Image(string="Image", required=True, max_width=1920, max_height=1920)