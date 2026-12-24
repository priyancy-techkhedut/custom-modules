from odoo import fields, models


class HalVehicleImage(models.Model):
    """Picture of the gallery of a vehicle detail page (the first one is the main picture)."""
    _name = 'hal.vehicle.image'
    _description = 'Vehicle Gallery Image'
    _order = 'sequence, id'

    vehicle_id = fields.Many2one('hal.vehicle', string='Vehicle', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(string='Sequence', default=10)
    title = fields.Char(string='Title', translate=True, help='e.g. "Interior detail" (used as image description).')
    image = fields.Image(string='Image', required=True, max_width=1920, max_height=1920)
