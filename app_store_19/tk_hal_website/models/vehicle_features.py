from odoo import fields, models


class HalVehicleFeatureGroup(models.Model):
    """Heading of a column of the "Features & Equipment" tab, e.g. "Comfort"."""
    _name = 'hal.vehicle.feature.group'
    _description = 'Vehicle Feature Group'
    _order = 'sequence, id'

    name = fields.Char(string='Name', required=True, translate=True)
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True)


class HalVehicleFeature(models.Model):
    _name = 'hal.vehicle.feature'
    _description = 'Vehicle Feature'
    _order = 'group_sequence, sequence, id'

    vehicle_id = fields.Many2one('hal.vehicle', string='Vehicle', required=True, ondelete='cascade', index=True)
    group_id = fields.Many2one('hal.vehicle.feature.group', string='Group', required=True, ondelete='restrict')
    group_sequence = fields.Integer(related='group_id.sequence', store=True, string='Group Sequence')
    sequence = fields.Integer(string='Sequence', default=10)
    name = fields.Char(string='Feature', required=True, translate=True,
                       help='e.g. Staggered raised seating for clear sightlines')
