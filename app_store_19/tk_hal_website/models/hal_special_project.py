from types import SimpleNamespace

from odoo import api, fields, models

from . import hal_defaults as D
from .hal_page import _load_image
from .hal_section_item import check_safe_url


class HalSpecialProject(models.Model):
    """A tile of the "Special Projects" grid of the vehicles page."""
    _name = 'hal.special.project'
    _description = 'HAL Special Project'
    _order = 'sequence, id'

    name = fields.Char(string='Name', required=True, translate=True)
    website_id = fields.Many2one('website', string='Website', ondelete='cascade', index=True,
                                 help='Leave empty to show the project on every website.')
    company_id = fields.Many2one(related='website_id.company_id', store=True, index=True, string='Company')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    image = fields.Image(string='Image', required=True, max_width=1920, max_height=1920)
    vehicle_id = fields.Many2one('hal.vehicle', string='Vehicle', ondelete='set null',
                                 help='Opens the page of this vehicle (when published).')
    url = fields.Char(string='Link', help='Used when no published vehicle is selected.')

    @api.constrains('url')
    def _check_url(self):
        for project in self:
            check_safe_url(self.env, project.url, self._fields['url'].string)

    def hal_url(self):
        vehicle = self.vehicle_id.sudo()
        if vehicle.is_published and vehicle.active:
            return vehicle.website_url
        return self.url or '#'

    @api.model
    def _hal_ensure_projects(self, website):
        Project = self.sudo().with_context(active_test=False)
        if Project.search_count(['|', ('website_id', '=', website.id), ('website_id', '=', False)]):
            return
        Project.create([{'name': spec['name'], 'image': _load_image(spec['image']), 'website_id': website.id,
                         'sequence': (i + 1) * 10} for i, spec in enumerate(D.SPECIAL_PROJECT_DEFAULTS)])

    @api.model
    def hal_projects(self, website):
        domain = ['|', ('website_id', '=', website.id), ('website_id', '=', False)]
        if self.with_context(active_test=False).search_count(domain, limit=1):   # CR15: all off = none shown
            projects = self.search(domain)
            return [SimpleNamespace(name=p.name, url=p.hal_url(), image=website.hal_img(p, 'image')) for p in projects]
        return [SimpleNamespace(name=spec['name'], url='#', image=website.hal_static_img(spec['image']))
                for spec in D.SPECIAL_PROJECT_DEFAULTS]
