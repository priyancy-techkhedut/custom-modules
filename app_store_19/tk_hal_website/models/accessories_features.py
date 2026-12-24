from odoo import fields, models

from .hal_icons import HAL_ICONS


class HalAccessoryFitment(models.Model):
    """Fitment & Installation tab, column 1 (e.g. "Toyota Land Cruiser 79 series")."""
    _name = 'hal.accessory.fitment'
    _description = 'Accessory Confirmed Fitment'
    _order = 'sequence, id'

    product_tmpl_id = fields.Many2one('product.template', string='Accessory', required=True, ondelete='cascade',
                                      index=True)
    sequence = fields.Integer(string='Sequence', default=10)
    text = fields.Char(string='Fitment', required=True, translate=True, help='e.g. Toyota Land Cruiser 79 series')


class HalAccessoryIncluded(models.Model):
    """Fitment & Installation tab, column 2 (e.g. "Chassis mounting brackets")."""
    _name = 'hal.accessory.included'
    _description = "Accessory What's Included"
    _order = 'sequence, id'

    product_tmpl_id = fields.Many2one('product.template', string='Accessory', required=True, ondelete='cascade',
                                      index=True)
    sequence = fields.Integer(string='Sequence', default=10)
    text = fields.Char(string='Included Item', required=True, translate=True,
                       help='e.g. Bullbar assembly, powder coated')


class HalAccessoryFitting(models.Model):
    """Fitment & Installation tab, column 3 (e.g. "Bolt-on — no cutting or welding")."""
    _name = 'hal.accessory.fitting'
    _description = 'Accessory Fitting Information'
    _order = 'sequence, id'

    product_tmpl_id = fields.Many2one('product.template', string='Accessory', required=True, ondelete='cascade',
                                      index=True)
    sequence = fields.Integer(string='Sequence', default=10)
    text = fields.Char(string='Fitting Information', required=True, translate=True,
                       help='e.g. Bolt-on installation with no cutting or welding')


class HalProductChip(models.Model):
    """One of the 4 quick-spec boxes under the accessory summary (e.g. "Steel" / "Powder coated")."""
    _name = 'hal.product.chip'
    _description = 'Accessory Quick Spec'
    _order = 'sequence, id'

    product_tmpl_id = fields.Many2one('product.template', string='Accessory', required=True, ondelete='cascade',
                                      index=True)
    sequence = fields.Integer(string='Sequence', default=10)
    icon = fields.Selection(HAL_ICONS, string='Icon', required=True, default='check')
    value = fields.Char(string='Value', required=True, translate=True, help='e.g. Steel')
    label = fields.Char(string='Caption', translate=True, help='e.g. Powder coated')


class HalProductHighlight(models.Model):
    """Key figure of the Description tab (e.g. "2" / "Rated recovery points")."""
    _name = 'hal.product.highlight'
    _description = 'Accessory Key Figure'
    _order = 'sequence, id'

    product_tmpl_id = fields.Many2one('product.template', string='Accessory', required=True, ondelete='cascade',
                                      index=True)
    sequence = fields.Integer(string='Sequence', default=10)
    value = fields.Char(string='Figure', required=True, translate=True, help='e.g. 2, 100%, 12')
    label = fields.Char(string='Label', required=True, translate=True, help='e.g. Rated recovery points')
