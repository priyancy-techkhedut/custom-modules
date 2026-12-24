from odoo import fields, models


class HalVehicleType(models.Model):
    _name = "hal.vehicle.type"
    _description = "Vehicle Type"
    _order = "sequence, name"

    name = fields.Char(string="Name", required=True)
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(string="Active", default=True)




class HalVehicleSeat(models.Model):
    _name = 'hal.vehicle.seats'
    _description = 'Vehicle Seat'


    name = fields.Char(string='Name', required=True)
