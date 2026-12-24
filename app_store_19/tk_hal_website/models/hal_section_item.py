from odoo import api, fields, models
from odoo.exceptions import ValidationError

from . import hal_defaults as D
from .hal_icons import HAL_ICONS

SAFE_URL_PREFIXES = ('/', '#', 'http://', 'https://', 'tel:', 'mailto:')


def check_safe_url(env, value, label):
    """Only site paths, anchors, web, phone and mail links (never javascript:)."""
    if value and not value.strip().lower().startswith(SAFE_URL_PREFIXES):
        raise ValidationError(env._(
            "%(label)s must start with /, #, http://, https://, tel: or mailto: (got %(value)s).",
            label=label, value=value,
        ))


class HalSectionItem(models.Model):
    """A repeated item of a HAL page section (feature bar item, stat, step, FAQ...).

    Which fields are shown depends on the section (see the section forms).
    """
    _name = 'hal.section.item'
    _description = 'HAL Section Item'
    _order = 'sequence, id'

    page_id = fields.Many2one('hal.page', string='Page', required=True, ondelete='cascade', index=True)
    page_key = fields.Selection(related='page_id.key', store=True, string='Page Key')
    website_id = fields.Many2one(related='page_id.website_id', store=True)
    section = fields.Selection(D.ITEM_SECTIONS, required=True, index=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    icon = fields.Selection(HAL_ICONS, string='Icon')
    value = fields.Char(string='Value', translate=True, help='Number or short value, e.g. "30+".')
    title = fields.Text(string='Title', translate=True, help='A new line is shown as a line break.')
    subtitle = fields.Char(string='Subtitle', translate=True)
    text = fields.Text(string='Text', translate=True)
    image = fields.Image(string='Image', max_width=1920, max_height=1920)
    image_alt = fields.Char(string='Image Alt Text', translate=True)
    url = fields.Char(string='Link')
    btn_label = fields.Char(string='Button Label', translate=True)
    flag = fields.Boolean(string='Highlighted', help='Meaning depends on the section, e.g. "open by default" for FAQ.')

    @api.depends('title', 'value', 'subtitle', 'section')
    def _compute_display_name(self):
        for item in self:
            label = (item.title or '').split('\n')[0] or item.value or item.subtitle
            item.display_name = label or dict(D.ITEM_SECTIONS).get(item.section, '')

    @api.constrains('url')
    def _check_url(self):
        for item in self:
            check_safe_url(self.env, item.url, self.env._('Link'))

    @api.model
    def _hal_default_item(self, values):
        """Default-content stand-in with every item attribute (None when not given)."""
        from .hal_page import HalSectionItemDefault
        attrs = {fname: None for fname in self._fields if not fname.startswith('_')}
        attrs.update(values)
        attrs['id'] = False
        attrs['image_default'] = values.get('image')
        return HalSectionItemDefault(**attrs)
