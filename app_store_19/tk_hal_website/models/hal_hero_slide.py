from types import SimpleNamespace

from markupsafe import Markup, escape

from odoo import api, fields, models

from . import hal_defaults as D
from .hal_page import _load_image
from .hal_section_item import check_safe_url


class HalHeroSlide(models.Model):
    """A slide of the home page hero carousel."""
    _name = 'hal.hero.slide'
    _description = 'HAL Home Hero Slide'
    _order = 'sequence, id'

    name = fields.Char(compute='_compute_name', store=True)
    website_id = fields.Many2one('website', string='Website', ondelete='cascade', index=True,
                                 help='Leave empty to show the slide on every website.')
    company_id = fields.Many2one(related='website_id.company_id', store=True, index=True, string='Company')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    date_start = fields.Datetime(string='Show from')
    date_end = fields.Datetime(string='Show until')
    theme = fields.Selection([('light', 'Light (dark text)'), ('dark', 'Dark (white text)')],
                             required=True, default='dark',
                             help='Light: dark text on a light picture. Dark: white text on a dark picture.')
    image = fields.Image(string='Background Image', required=True, max_width=1920, max_height=1920)
    heading = fields.Text(string='Heading', required=True, translate=True, help='A new line is shown as a line break.')
    tagline = fields.Char(string='Tagline', translate=True)
    btn1_label = fields.Char(string='Button 1 Label', translate=True)
    btn1_url = fields.Char(string='Button 1 Link')
    btn2_label = fields.Char(string='Button 2 Label', translate=True)
    btn2_url = fields.Char(string='Button 2 Link')

    @api.depends('heading')
    def _compute_name(self):
        for slide in self:
            slide.name = (slide.heading or '').replace('\n', ' ')

    @api.constrains('btn1_url', 'btn2_url')
    def _check_urls(self):
        for slide in self:
            check_safe_url(self.env, slide.btn1_url, self._fields['btn1_url'].string)
            check_safe_url(self.env, slide.btn2_url, self._fields['btn2_url'].string)

    def hal_heading(self):
        return Markup('<br/>').join(escape(line) for line in (self.heading or '').split('\n'))

    @api.model
    def _hal_ensure_slides(self, website):
        Slide = self.sudo().with_context(active_test=False)
        if Slide.search_count(['|', ('website_id', '=', website.id), ('website_id', '=', False)]):
            return
        Slide.create([{**{k: v for k, v in spec.items() if k != 'image'}, 'image': _load_image(spec['image']),
                       'website_id': website.id, 'sequence': (i + 1) * 10}
                      for i, spec in enumerate(D.HERO_SLIDE_DEFAULTS)])

    @api.model
    def hal_slides(self, website):
        now = fields.Datetime.now()
        domain = ['|', ('website_id', '=', website.id), ('website_id', '=', False)]
        if self.with_context(active_test=False).search_count(domain, limit=1):
            # CR15: the website's own slides (none shown when all are switched off or out of their dates)
            return self.search(domain + [
                '|', ('date_start', '=', False), ('date_start', '<=', now),
                '|', ('date_end', '=', False), ('date_end', '>=', now),
            ])
        return [SimpleNamespace(id=False, hal_is_default=True,
                                hal_heading=(lambda h=spec['heading']: Markup('<br/>').join(escape(l) for l in h.split('\n'))),
                                **spec)
                for spec in D.HERO_SLIDE_DEFAULTS]
