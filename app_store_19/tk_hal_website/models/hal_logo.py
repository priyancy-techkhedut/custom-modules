from types import SimpleNamespace

from odoo import api, fields, models

from . import hal_defaults as D
from .hal_page import _load_image
from .hal_section_item import check_safe_url


class HalLogo(models.Model):
    """Logos shown by the HAL website (payment methods, partners, customers...)."""
    _name = 'hal.logo'
    _description = 'HAL Logo'
    _order = 'placement, sequence, id'

    name = fields.Char(string='Name', required=True, translate=True, help='Also used as the image alt text.')
    placement = fields.Selection(D.LOGO_PLACEMENTS, required=True, index=True)
    image = fields.Image(string='Logo', required=True, max_width=1024, max_height=1024)
    url = fields.Char(string='Link')
    website_id = fields.Many2one('website', string='Website', ondelete='cascade', index=True,
                                 help='Leave empty to show the logo on every website.')
    company_id = fields.Many2one(related='website_id.company_id', store=True, index=True, string='Company')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    @api.constrains('url')
    def _check_url(self):
        for logo in self:
            check_safe_url(self.env, logo.url, self._fields['url'].string)

    @api.model
    def _hal_ensure_logos(self, website):
        Logo = self.sudo().with_context(active_test=False)
        for placement, logos in D.LOGO_DEFAULTS.items():
            domain = [('placement', '=', placement), '|', ('website_id', '=', website.id), ('website_id', '=', False)]
            if Logo.search_count(domain):
                continue
            Logo.create([{'name': logo['name'], 'placement': placement, 'image': _load_image(logo['image']),
                          'website_id': website.id, 'sequence': (i + 1) * 10, 'url': logo.get('url')}
                         for i, logo in enumerate(logos)])

    @api.model
    def hal_logos(self, placement, website=None):
        """Logos of a placement for the website, or the default logos while none exists (switched off ones count)."""
        website = website or self.env['website'].get_current_website()
        domain = [('placement', '=', placement), '|', ('website_id', '=', website.id), ('website_id', '=', False)]
        if self.with_context(active_test=False).search_count(domain, limit=1):
            return self.search(domain)   # CR15: all switched off = none shown (not the design's logos)
        return [SimpleNamespace(id=False, hal_is_default=True, name=logo['name'], image=logo['image'],
                                url=logo.get('url')) for logo in D.LOGO_DEFAULTS.get(placement, [])]
