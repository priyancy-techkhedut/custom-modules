from odoo import fields, models


class HalVehicleComfort(models.Model):
    _name = "hal.vehicle.comfort"
    _description = "Vehicle Comfort Feature"
    _order = "sequence, id"

    vehicle_id = fields.Many2one(
        "hal.vehicle", string="Vehicle", required=True, ondelete="cascade"
    )
    sequence = fields.Integer(string="Sequence")
    text = fields.Char(string="Text", required=True,
                       help="e.g. Staggered raised seating for clear sightlines")


class HalVehicleEquipment(models.Model):
    _name = "hal.vehicle.equipment"
    _description = "Vehicle Safari Equipment"
    _order = "sequence, id"

    vehicle_id = fields.Many2one(
        "hal.vehicle", string="Vehicle", required=True, ondelete="cascade"
    )
    sequence = fields.Integer(string="Sequence")
    text = fields.Char(string="Text", required=True,
                       help="e.g. Full-length pop-up viewing roof")



class HalVehicleDurability(models.Model):
    _name = "hal.vehicle.durability"
    _description = "Vehicle Durability Feature"
    _order = "sequence, id"

    vehicle_id = fields.Many2one(
        "hal.vehicle", string="Vehicle", required=True, ondelete="cascade"
    )
    sequence = fields.Integer(string="Sequence")
    text = fields.Char(string="Text", required=True, help="e.g. Reinforced chassis and body mounts")
