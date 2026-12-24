"""Copy the HAL content of one country website to another (change request CR7).

A new country website (e.g. Kenya) starts as a copy of an existing one (e.g. Tanzania), then is edited:
pages (texts, pictures, item lists) and header menu; offices, logos, hero slides, special projects;
the catalogue. The catalogue is separate per country (user decision): the source's shared vehicles and
published accessories become the source's own, and the target gets its own copies (its company, its
currency, its price list).
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError

PARTS = ('hal.office', 'hal.logo', 'hal.hero.slide', 'hal.special.project')
OFFICE_CHILDREN = ('phone_ids', 'hours_ids')
VEHICLE_CHILDREN = ('gallery_image_ids', 'highlight_ids', 'spec_line_ids', 'feature_ids')
PRODUCT_CHILDREN = ('hal_chip_ids', 'hal_highlight_ids', 'hal_spec_line_ids', 'hal_fitment_ids', 'hal_included_ids',
                    'hal_fitting_ids')          # (product media are copied by Odoo itself)
# sales teams belong to one company; each country keeps its own WhatsApp number
PAGE_SKIP = {'key', 'website_id', 'company_id', 'form_team_id', 'site_wa_number'}


class HalRegionCopy(models.TransientModel):
    _name = 'hal.region.copy'
    _description = 'Copy HAL content between country websites'

    source_website_id = fields.Many2one('website', string='Copy From', required=True,
                                        default=lambda self: self.env['website'].sudo().search(
                                            [('hal_country_id', '!=', False)], order='sequence, id', limit=1))
    target_website_id = fields.Many2one('website', string='Copy To', required=True)
    copy_pages = fields.Boolean(string='Pages & menu', default=True,
                                help="Every page section (texts, pictures, lists) and the header menu. Replaces the "
                                     "target's.")
    copy_parts = fields.Boolean(string='Offices, logos & slides', default=True,
                                help="Offices, logos, hero slides and special projects. Replaces the target's.")
    copy_catalogue = fields.Boolean(string='Vehicles & accessories', default=True,
                                    help="Each country has its own catalogue: the source's shared vehicles and "
                                         "published accessories become the source's, and the target gets copies "
                                         "(skipped when it already has one of the same name).")

    @api.constrains('source_website_id', 'target_website_id')
    def _check_websites(self):
        for wizard in self:
            if wizard.source_website_id == wizard.target_website_id:
                raise UserError(_('Choose two different websites.'))

    def action_copy(self):
        self.ensure_one()
        env = self.sudo().env
        src, dst = self.source_website_id.sudo(), self.target_website_id.sudo()
        env['hal.page']._hal_ensure_pages(src | dst)
        vehicle_map = product_map = {}
        if self.copy_catalogue:
            vehicle_map, product_map = self._hal_copy_catalogue(src, dst)
        if self.copy_pages:
            self._hal_copy_pages(src, dst)
            self._hal_copy_menu(src, dst)
        if self.copy_parts:
            self._hal_copy_parts(src, dst, vehicle_map)
        self._hal_ensure_pricelist(dst)
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {'title': _('Content copied'), 'type': 'success', 'sticky': False,
                       'message': _('%(target)s now has the content of %(source)s: edit it with the company '
                                    '%(company)s selected.', target=dst.name, source=src.name,
                                    company=dst.company_id.name),
                       'next': {'type': 'ir.actions.act_window_close'}},
        }

    # ------------------------------------------------------------------ pages and menu
    def _hal_copy_pages(self, src, dst):
        Page = self.env['hal.page'].sudo().with_context(active_test=False)
        for page in Page.search([('website_id', '=', src.id)]):
            target = Page.search([('website_id', '=', dst.id), ('key', '=', page.key)], limit=1)
            vals = {k: v for k, v in page.copy_data()[0].items() if k not in PAGE_SKIP}
            if page.key == 'global' and not target.site_wa_number:
                vals['site_wa_number'] = Page._hal_default_whatsapp_number(dst)
            target.write(vals)
            target.item_ids.unlink()
            for item in page.item_ids:
                item.copy({'page_id': target.id})

    def _hal_copy_menu(self, src, dst):
        Menu = self.env['website.menu'].sudo()
        if not (src.menu_id and dst.menu_id):
            return
        dst.menu_id.child_id.unlink()
        for menu in src.menu_id.child_id.sorted('sequence'):
            Menu.create({'name': menu.name, 'url': menu.url, 'sequence': menu.sequence, 'new_window': menu.new_window,
                         'parent_id': dst.menu_id.id, 'website_id': dst.id})

    # ------------------------------------------------------------------ offices, logos, slides, projects
    def _hal_copy_parts(self, src, dst, vehicle_map):
        for model in PARTS:
            Model = self.env[model].sudo().with_context(active_test=False)
            Model.search([('website_id', '=', dst.id)]).unlink()
            for record in Model.search([('website_id', '=', src.id)]):
                vals = {'website_id': dst.id}
                if model == 'hal.special.project' and record.vehicle_id:
                    vals['vehicle_id'] = vehicle_map.get(record.vehicle_id.id, record.vehicle_id).id
                copy = record.copy(vals)
                if model == 'hal.office':
                    for fname in OFFICE_CHILDREN:
                        for child in record[fname]:
                            child.copy({'office_id': copy.id})

    # ------------------------------------------------------------------ catalogue
    def _hal_copy_catalogue(self, src, dst):
        Vehicle = self.env['hal.vehicle'].sudo().with_context(active_test=False)
        Product = self.env['product.template'].sudo().with_context(active_test=False)
        # separate catalogues: what was shared becomes the source country's own
        Vehicle.search([('website_id', '=', False)]).write({'website_id': src.id})
        Product.search([('website_id', '=', False), ('sale_ok', '=', True), ('is_published', '=', True)]).write(
            {'website_id': src.id})

        vehicle_map, product_map = {}, {}
        existing = {v.name: v for v in Vehicle.search([('website_id', '=', dst.id)])}
        for vehicle in Vehicle.search([('website_id', '=', src.id)]):
            if vehicle.name in existing:
                vehicle_map[vehicle.id] = existing[vehicle.name]
                continue
            copy = vehicle.copy({'website_id': dst.id, 'name': vehicle.name, 'is_published': vehicle.is_published,
                                 'currency_id': dst.company_id.currency_id.id})
            for fname in VEHICLE_CHILDREN:
                for child in vehicle[fname]:
                    child.copy({'vehicle_id': copy.id})
            vehicle_map[vehicle.id] = copy

        existing = {p.name: p for p in Product.search([('website_id', '=', dst.id)])}
        company = dst.company_id
        for product in Product.search([('website_id', '=', src.id), ('sale_ok', '=', True)]):
            if product.name in existing:
                product_map[product.id] = existing[product.name]
                continue
            vals = {'website_id': dst.id, 'name': product.name, 'is_published': product.is_published,
                    'website_sequence': product.website_sequence}
            if product.company_id:
                # a company product moves to the target company, with that company's default taxes
                vals.update({'company_id': company.id, 'taxes_id': [(6, 0, company.account_sale_tax_id.ids)],
                             'supplier_taxes_id': [(6, 0, company.account_purchase_tax_id.ids)]})
            copy = product.copy(vals)
            for fname in PRODUCT_CHILDREN:
                for child in product[fname]:
                    child.copy({'product_tmpl_id': copy.id})
            product_map[product.id] = copy

        def mapped(records, mapping):
            return [(6, 0, [mapping[r.id].id for r in records if r.id in mapping])]

        for source_id, copy in product_map.items():
            source = Product.browse(source_id)
            copy.write({'alternative_product_ids': mapped(source.alternative_product_ids, product_map),
                        'hal_vehicle_ids': mapped(source.hal_vehicle_ids, vehicle_map)})
        for source_id, copy in vehicle_map.items():
            source = Vehicle.browse(source_id)
            copy.write({'option_product_ids': mapped(source.option_product_ids, product_map),
                        'similar_vehicle_ids': mapped(source.similar_vehicle_ids, vehicle_map)})
        return vehicle_map, product_map

    # ------------------------------------------------------------------ currency
    def _hal_ensure_pricelist(self, website):
        """A price list of the website in its company currency (CR7: local currency per country)."""
        Pricelist = self.env['product.pricelist'].sudo()
        if not Pricelist.search([('website_id', '=', website.id)], limit=1):
            Pricelist.create({'name': website.hal_country_id.name or website.name, 'website_id': website.id,
                              'company_id': website.company_id.id,
                              'currency_id': website.company_id.currency_id.id})
