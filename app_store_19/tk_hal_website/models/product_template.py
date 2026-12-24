from types import SimpleNamespace
from urllib.parse import urlencode

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Domain
from odoo.tools import is_html_empty


class ProductTemplate(models.Model):
    """HAL accessories are eCommerce products (price, stock, cart, wishlist, rating,
    categories: native). The accessory page shows the product's own data only: a block or
    tab left empty is hidden, a product without picture shows the HAL grey frame (CR14)."""
    _inherit = 'product.template'

    hal_vehicle_ids = fields.Many2many(
        'hal.vehicle', 'hal_vehicle_product_rel', 'product_id', 'vehicle_id', string='Compatible Vehicles',
        help='The "Vehicle Compatibility" filter of the accessories page.')
    hal_home_featured = fields.Boolean(string='Featured on Home',
                                       help='Show this product in the home page Accessories tabs.')
    hal_card_photo = fields.Boolean(string='Picture Fills the Card',
                                    help='For a photo (not a cut-out product picture): the picture fills the '
                                         'product cards.')
    hal_badge_text = fields.Char(string='Picture Badge', translate=True, help='e.g. Genuine HAL Part')
    hal_price_note = fields.Char(string='Price Note', translate=True)
    # CR30: HAL customer reviews (own model, not Odoo's chatter)
    hal_review_enabled = fields.Boolean(string='Allow Reviews', default=True,
                                        help='Show the Reviews tab and the stars of this accessory, and let '
                                             'signed-in customers review it.')
    hal_review_ids = fields.One2many('hal.product.review', 'product_tmpl_id', string='Reviews', copy=False)
    hal_rating_avg = fields.Float(string='Average Stars', compute='_compute_hal_rating', store=True,
                                  digits=(3, 2), help='Average of the reviews shown on the website.')
    hal_rating_count = fields.Integer(string='Reviews Shown', compute='_compute_hal_rating', store=True)
    hal_review_count = fields.Integer(string='Reviews', compute='_compute_hal_review_count')
    hal_chip_ids = fields.One2many('hal.product.chip', 'product_tmpl_id', string='Quick Specs')
    hal_highlight_ids = fields.One2many('hal.product.highlight', 'product_tmpl_id', string='Key Figures')
    hal_spec_template_id = fields.Many2one('hal.spec.template', string='Specification Template')
    hal_spec_title_1 = fields.Char(string='Specs Column 1 Title', translate=True)
    hal_spec_title_2 = fields.Char(string='Specs Column 2 Title', translate=True)
    hal_spec_title_3 = fields.Char(string='Specs Column 3 Title', translate=True)
    hal_spec_line_ids = fields.One2many('hal.spec.line', 'product_tmpl_id', string='Specifications')
    hal_fitment_ids = fields.One2many('hal.accessory.fitment', 'product_tmpl_id', string='Confirmed Fitment')
    hal_included_ids = fields.One2many('hal.accessory.included', 'product_tmpl_id', string="What's Included")
    hal_fitting_ids = fields.One2many('hal.accessory.fitting', 'product_tmpl_id', string='Fitting')

    @api.depends_context('lang')

    @api.model
    def default_get(self, fields_list):
        """HAL Website › Accessories (CR7): a new accessory belongs to the country website of the selected
        company once there are regions (each country has its own catalogue)."""
        res = super().default_get(fields_list)
        if self.env.context.get('hal_accessory') and 'website_id' in fields_list and not res.get('website_id'):
            Website = self.env['website']
            if Website.hal_regions():
                res['website_id'] = Website._hal_backend_website().id
        return res
    def _compute_website_url(self):
        super()._compute_website_url()
        for product in self:
            if product.id:
                product.website_url = '/accessories/%s' % self.env['ir.http']._slug(product)

    def action_hal_apply_spec_template(self):
        """Replace the specification table with the one of the selected template."""
        for product in self:
            template = product.hal_spec_template_id
            if not template:
                raise UserError(_('Select a specification template first.'))
            product.write({
                'hal_spec_title_1': template.title_1, 'hal_spec_title_2': template.title_2,
                'hal_spec_title_3': template.title_3,
                'hal_spec_line_ids': [(5, 0, 0)] + [
                    (0, 0, {'column': line.column, 'sequence': line.sequence, 'label': line.label,
                            'value': line.value}) for line in template.line_ids],
            })
        return True

    # ------------------------------------------------------------------ stock (visitors cannot read warehouses)
    def _hal_is_in_stock(self, website=None):
        """In stock in the website warehouse (or anywhere without one). Products not tracked
        in inventory are always in stock. Only a boolean leaves the sudo() scope."""
        self.ensure_one()
        product = self.sudo()
        if not product.is_storable:
            return True
        if website and website.warehouse_id:
            product = product.with_context(warehouse_id=website.warehouse_id.id)
        return product.qty_available > 0

    @api.model
    def _hal_in_stock_domain(self):
        return ['|', ('is_storable', '=', False), ('qty_available', '>', 0)]

    # ------------------------------------------------------------------ rendering helpers (QWeb)
    def _hal_website(self):
        return self.env['website'].get_current_website()

    def hal_text(self, fname):
        """Value of a text field of the product, '' when it is empty (an HTML field with only empty tags too)."""
        value = self[fname] if self else False
        if self._fields[fname].type == 'html' and is_html_empty(value):
            return ''
        return value or ''

    def hal_category(self):
        """Name of the first eCommerce category of the product (shown above its name)."""
        categories = self.public_categ_ids.sorted(lambda c: (c.sequence, c.id))
        return categories[:1].name or ''

    def hal_gallery(self):
        """Pictures of the detail page: the product image and its extra media ([]: the page shows the grey frame)."""
        website = self._hal_website()
        pictures = []
        if self.image_1920:
            pictures.append(SimpleNamespace(url=website.hal_img(self, 'image_1920'), title=self.name, alt=self.name))
        for image in self.product_template_image_ids.filtered('image_1920'):
            pictures.append(SimpleNamespace(url=website.hal_img(image, 'image_1920'), title=image.name or self.name,
                                            alt=image.name or self.name))
        return pictures

    def hal_chips(self):
        return [SimpleNamespace(icon=c.icon, value=c.value, label=c.label or '') for c in self.hal_chip_ids[:4]]

    def hal_highlights(self):
        # CR27: the Description tab shows the first 4 key figures of the list (one row of the design's 4 boxes)
        return [SimpleNamespace(value=h.value, label=h.label) for h in self.hal_highlight_ids[:4]]

    def hal_spec_columns(self):
        """[(title, [(label, value)])] of the specification table (columns without rows are left out)."""
        rows = [(line.column, line.label, line.value) for line in self.hal_spec_line_ids if line.value]
        columns = []
        for col in ('1', '2', '3'):
            col_rows = [SimpleNamespace(label=label, value=value) for c, label, value in rows if c == col]
            if col_rows:
                columns.append(SimpleNamespace(title=self['hal_spec_title_%s' % col] or '', rows=col_rows))
        return columns

    def hal_fit_columns(self, titles):
        """The lists of the Fitment & Installation tab that have items."""
        lists = [self.hal_fitment_ids.mapped('text'), self.hal_included_ids.mapped('text'),
                 self.hal_fitting_ids.mapped('text')]
        return [SimpleNamespace(title=title, items=items) for title, items in zip(titles, lists) if items]

    def hal_related(self, limit=4):
        """"You May Also Like": the alternative products, else the accessories, else products
        of the same category (visible ones only); [] hides the section."""
        website = self._hal_website()
        Product = self.env['product.template']
        visible = website._hal_product_domain()
        candidates = self.alternative_product_ids | self.accessory_product_ids.product_tmpl_id
        related = Product.search(Domain.AND([visible, [('id', 'in', (candidates - self).ids)]]), limit=limit)
        if not related and self.public_categ_ids:
            related = Product.search(Domain.AND([visible, [('id', '!=', self.id),
                                                           ('public_categ_ids', 'in', self.public_categ_ids.ids)]]),
                                     limit=limit, order='website_sequence, id')
        return website.hal_product_cards(related)

    def hal_quote_url(self):
        return '/request-quotation?product=%s' % self.id

    def _hal_compare_sections(self, website):
        """CR33: rows of the accessory comparison table (these accessories, in this order): overview, key figures,
        the specification columns and the Fitment & Installation lists (union of all; "—" where one has none)."""
        def cell(value, note=''):
            return SimpleNamespace(value=value, note=note) if value else None

        def row(label, cells, check=False):
            return SimpleNamespace(label=label, cells=cells, check=check)

        cards = website.hal_product_cards(self)
        visible_vehicles = self.env['hal.vehicle']._hal_visible_domain(website)
        overview = [
            row(_('Category'), [cell(p.hal_category()) for p in self]),
            row(_('Availability'), [cell(_('Out of stock') if c.out_of_stock else _('In stock') if c.track_stock
                                         else _('Available')) for c in cards]),
            row(_('Customer rating'), [cell('%.1f / 5' % c.rating_avg,
                                            _('1 review') if c.rating_count == 1 else _('%s reviews', c.rating_count))
                                       if c.show_rating and c.rating_count else None for c in cards]),
            row(_('Compatible vehicles'), [cell(', '.join(p.sudo().hal_vehicle_ids.filtered_domain(visible_vehicles)
                                                          .mapped('name'))) for p in self]),
        ]
        sections = [SimpleNamespace(title=_('Overview'), rows=[r for r in overview if any(r.cells)])]

        figures = [{h.label: h.value for h in p.hal_highlights()} for p in self]
        labels = list(dict.fromkeys(label for f in figures for label in f))
        sections.append(SimpleNamespace(title=_('Key figures'), rows=[
            row(label, [cell(f.get(label)) for f in figures]) for label in labels]))

        specs = [{col.title or _('Specifications'): {r.label: r.value for r in col.rows}
                  for col in p.hal_spec_columns()} for p in self]
        for title in dict.fromkeys(title for spec in specs for title in spec):
            labels = list(dict.fromkeys(label for spec in specs for label in spec.get(title, {})))
            sections.append(SimpleNamespace(title=title, rows=[
                row(label, [cell(spec.get(title, {}).get(label)) for spec in specs]) for label in labels]))

        page = website.hal_page('accessory_detail')
        titles = [page.hal_v('ad_fit_title_%s' % i) for i in (1, 2, 3)]
        fits = [{c.title: set(c.items) for c in p.hal_fit_columns(titles)} for p in self]
        for title in titles:
            items = list(dict.fromkeys(item for p in self for c in p.hal_fit_columns(titles) if c.title == title
                                       for item in c.items))
            sections.append(SimpleNamespace(title=title, rows=[
                row(item, [item in f.get(title, ()) for f in fits], check=True) for item in items]))
        return [s for s in sections if s.rows]

    # ------------------------------------------------------------------ customer reviews (CR26 / CR30)
    @api.depends('hal_review_ids.rating', 'hal_review_ids.is_published')
    def _compute_hal_rating(self):
        for product in self:
            shown = product.hal_review_ids.filtered('is_published')
            product.hal_rating_count = len(shown)
            product.hal_rating_avg = sum(shown.mapped('rating')) / len(shown) if shown else 0.0

    def _compute_hal_review_count(self):
        counts = dict(self.env['hal.product.review']._read_group(
            [('product_tmpl_id', 'in', self.ids)], ['product_tmpl_id'], ['__count']))
        for product in self:
            product.hal_review_count = counts.get(product, 0)

    def action_hal_reviews(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_hal_website.action_hal_product_review')
        action.update(domain=[('product_tmpl_id', '=', self.id)],
                      context={'default_product_tmpl_id': self.id, 'search_default_product_tmpl_id': self.id})
        return action

    def hal_reviews_shown(self):
        """The reviews visitors see, newest first."""
        self.ensure_one()
        return self.env['hal.product.review'].sudo().search(
            [('product_tmpl_id', '=', self.id), ('is_published', '=', True)], limit=200)

    def hal_review_bars(self):
        """[(stars, number of reviews, percent)] from 5 to 1 star, of the reviews shown."""
        self.ensure_one()
        reviews = self.hal_reviews_shown()
        total = len(reviews) or 1
        return [(stars, n, round(100.0 * n / total))
                for stars in range(5, 0, -1)
                for n in [len(reviews.filtered(lambda r, s=stars: r.rating == s))]]

    def hal_review_of(self, partner):
        """The review this customer wrote (shown or not), if any."""
        self.ensure_one()
        if not partner:
            return self.env['hal.product.review']
        return self.env['hal.product.review'].sudo().search(
            [('product_tmpl_id', '=', self.id), ('partner_id', '=', partner.id)], limit=1)

    def hal_review_login_url(self):
        """Sign in (or sign up), then back to this accessory with its Reviews tab open."""
        self.ensure_one()
        return '/web/login?%s' % urlencode({'redirect': '%s#reviews' % self.website_url})
