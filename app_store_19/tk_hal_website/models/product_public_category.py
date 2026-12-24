from odoo import fields, models

from .hal_icons import HAL_ICONS


class ProductPublicCategory(models.Model):
    _inherit = 'product.public.category'

    hal_show_on_home = fields.Boolean(string='Show on Home',
                                      help='Show this category as a tab of the home page Accessories section.')
    hal_icon = fields.Selection(HAL_ICONS, string='Tile Icon', help='Icon of the category tile (accessories page).')
    hal_tile_label = fields.Text(string='Tile Label', translate=True,
                                 help='Name on the category tile; a new line is shown as a line break. '
                                      'Empty: the category name.')
