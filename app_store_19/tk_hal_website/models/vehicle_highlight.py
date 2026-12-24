from odoo import fields, models


class HalVehicleHighlight(models.Model):
    """Key figure of the Overview tab, e.g. "7" / "Forward-facing seats"."""
    _name = 'hal.vehicle.highlight'
    _description = 'Vehicle Highlight'
    _order = 'sequence, id'

    vehicle_id = fields.Many2one('hal.vehicle', string='Vehicle', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(string='Sequence', default=10)
    value = fields.Char(string='Figure', required=True, translate=True, help='e.g. 7, 100%, 40+')
    label = fields.Char(string='Label', required=True, translate=True, help='e.g. Forward-facing seats')
