from types import SimpleNamespace

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Domain
from odoo.tools import is_html_empty

from .hal_page import check_pdf


class HalVehicle(models.Model):
    """A HAL vehicle (conversion) shown on /vehicles and on its own detail page.

    The detail page shows the vehicle's own data only: a block or tab left empty is
    hidden (CR14), a vehicle without picture shows the HAL placeholder picture (CR22).
    """
    _name = 'hal.vehicle'
    # website.published.multi.mixin: website_id = the country site of the vehicle (CR7; empty = every site)
    _inherit = ['website.published.multi.mixin', 'website.seo.metadata', 'mail.thread']
    _description = 'Vehicle'
    _order = 'sequence, name'

    name = fields.Char(string='Name', required=True, translate=True, tracking=True, help='e.g. LC 7SX')
    short_name = fields.Char(string='Short Name', translate=True, help='e.g. "7SX", used in "Configure Your 7SX".')
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True)
    show_on_home = fields.Boolean(string='Show on Home', help='Show this vehicle in the home page vehicles section.')
    website_id = fields.Many2one(help='The country website that shows this vehicle; empty: every website.')
    company_id = fields.Many2one(related='website_id.company_id', store=True, index=True, string='Company')

    # ---- listing filters
    vehicle_type_id = fields.Many2one('hal.vehicle.type', string='Vehicle Type', ondelete='restrict')
    seat_id = fields.Many2one('hal.vehicle.seats', string='Seating Capacity', ondelete='restrict')
    chassis_ids = fields.Many2many('hal.vehicle.chassis', string='Chassis')

    # ---- media
    image_1920 = fields.Image(string='Card Image', max_width=1920, max_height=1920,
                              help='Picture of the vehicle cards (vehicles page, home page, similar vehicles).')
    gallery_image_ids = fields.One2many('hal.vehicle.image', 'vehicle_id', string='Detail Gallery',
                                        help='Pictures of the detail page; the first one is the main picture.')

    # ---- summary (detail page, right column)
    eyebrow = fields.Char(string='Eyebrow', translate=True, help='e.g. Safari Vehicle Conversion')
    badge_text = fields.Char(string='Picture Badge', translate=True, help='e.g. Toyota Approved Conversion')
    stock_label = fields.Char(string='Availability', translate=True, help='e.g. Built to order')
    show_rating = fields.Boolean(string='Show the rating', default=True)
    rating = fields.Float(string='Rating', digits=(2, 1), help='From 0 to 5 (0: no rating shown).')
    home_description = fields.Text(string='Card Text', translate=True,
                                   help='Short text of the vehicle cards.')
    description = fields.Text(string='Summary', translate=True, help='Paragraph under the name of the vehicle.')

    # ---- quick specs (4 chips)
    seats = fields.Integer(string='Seats')
    seats_label = fields.Char(string='Seats Caption', translate=True, help='e.g. Safari layout')
    drive_type = fields.Char(string='Drive', help='e.g. 4x4')
    drive_type_label = fields.Char(string='Drive Caption', translate=True, help='e.g. Full-time drive')
    platform_short = fields.Char(string='Base Platform', translate=True, help='e.g. Land Cruiser')
    base_platform_label = fields.Char(string='Platform Caption', translate=True, help='e.g. Base platform')
    warranty_years = fields.Integer(string='Warranty (years)')
    warranty_label = fields.Char(string='Warranty Caption', translate=True, help='e.g. 100,000 km warranty')

    # ---- price (hidden unless "Show Price" is ticked: vehicle page price box, compare page price)
    show_price = fields.Boolean(string='Show Price', default=False,
                                help='Show the price box on the vehicle page and the price on the compare page.')
    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.company.currency_id)
    price = fields.Monetary(string='Starting Price', currency_field='currency_id',
                            help='Leave empty to show "On request".')
    price_label = fields.Char(string='Price Caption', translate=True, help='e.g. Starting from')
    price_note = fields.Char(string='Price Note', translate=True)
    brochure = fields.Binary(string='Brochure (PDF)', attachment=True,
                             help='Without brochure, the general brochure of the Vehicles page is downloaded.')
    brochure_filename = fields.Char(string='Brochure File Name')

    # ---- tabs
    overview = fields.Html(string='Overview', translate=True)
    highlight_ids = fields.One2many('hal.vehicle.highlight', 'vehicle_id', string='Key Figures')
    spec_template_id = fields.Many2one('hal.spec.template', string='Specification Template')
    spec_title_1 = fields.Char(string='Column 1 Title', translate=True)
    spec_title_2 = fields.Char(string='Column 2 Title', translate=True)
    spec_title_3 = fields.Char(string='Column 3 Title', translate=True)
    spec_line_ids = fields.One2many('hal.spec.line', 'vehicle_id', string='Specifications')
    feature_ids = fields.One2many('hal.vehicle.feature', 'vehicle_id', string='Features & Equipment')

    # ---- related records
    option_product_ids = fields.Many2many(
        'product.template', 'hal_vehicle_option_rel', 'vehicle_id', 'product_tmpl_id', string='Extra Options',
        domain=[('sale_ok', '=', True)], help='Accessories offered with this vehicle ("Extra Options").')
    compatible_product_ids = fields.Many2many(
        'product.template', 'hal_vehicle_product_rel', 'vehicle_id', 'product_id', string='Compatible Accessories',
        help='Accessories that fit this vehicle (the "Vehicle" filter of the accessories page).')
    similar_vehicle_ids = fields.Many2many(
        'hal.vehicle', 'hal_vehicle_similar_rel', 'vehicle_id', 'similar_vehicle_id', string='Similar Vehicles',
        help='Leave empty to show other published vehicles.')

    @api.constrains('rating')
    def _check_rating(self):
        for vehicle in self:
            if not 0 <= vehicle.rating <= 5:
                raise ValidationError(_('The rating must be between 0 and 5.'))

    @api.constrains('brochure')
    def _check_brochure_is_pdf(self):
        for vehicle in self:
            check_pdf(vehicle, 'brochure', _('The brochure of %s', vehicle.name))

    @api.depends_context('lang')
    def _compute_website_url(self):
        super()._compute_website_url()
        for vehicle in self:
            if vehicle.id:
                vehicle.website_url = '/vehicles/%s' % self.env['ir.http']._slug(vehicle)

    def action_apply_spec_template(self):
        """Replace the specification table with the one of the selected template."""
        for vehicle in self:
            template = vehicle.spec_template_id
            if not template:
                raise UserError(_('Select a specification template first.'))
            vehicle.write({
                'spec_title_1': template.title_1, 'spec_title_2': template.title_2, 'spec_title_3': template.title_3,
                'spec_line_ids': [(5, 0, 0)] + [
                    (0, 0, {'column': line.column, 'sequence': line.sequence, 'label': line.label,
                            'value': line.value}) for line in template.line_ids],
            })
        return True

    # ------------------------------------------------------------------ rendering helpers (QWeb)
    def _hal_website(self):
        return self.env['website'].get_current_website()

    @api.model
    def default_get(self, fields_list):
        """A new vehicle belongs to the website of the selected company once there are regions (CR7).
        (Not a field default: that one would also run when the column is added on upgrade.)"""
        res = super().default_get(fields_list)
        if 'website_id' in fields_list and not res.get('website_id'):
            website = self._hal_default_website()
            if website:
                res['website_id'] = website.id
        return res

    @api.model
    def _hal_default_website(self):
        """New vehicles belong to the website of the selected company once there are regions (CR7)."""
        Website = self.env['website']
        return Website._hal_backend_website() if Website.hal_regions() else Website

    @api.model
    def _hal_visible_domain(self, website=None):
        """Vehicles a visitor of `website` (default: the current one) may see: published, of that website."""
        website = website or self._hal_website()
        # a plain list (callers extend it with their filters)
        return [('is_published', '=', True), ('website_id', 'in', [False, website.id])]

    def _hal_on_website(self, website=None):
        website = website or self._hal_website()
        return self.filtered(lambda v: not v.website_id or v.website_id == website)

    def hal_text(self, fname):
        """Value of a text field of the vehicle, '' when it is empty (an HTML field with only empty tags too)."""
        value = self[fname] if self else False
        if self._fields[fname].type == 'html' and is_html_empty(value):
            return ''
        return value or ''

    def hal_card_image(self, width=0):
        website = self._hal_website()
        return website.hal_img(self, 'image_1920', width) or website.hal_placeholder_img(width)

    def hal_gallery(self):
        """Pictures of the detail page: the gallery, else the card image ([]: the page shows the grey frame)."""
        website = self._hal_website()
        if self.gallery_image_ids:
            return [SimpleNamespace(url=website.hal_img(img, 'image'), title=img.title or self.name,
                                    alt=('%s %s' % (self.name, (img.title or '').lower())).strip())
                    for img in self.gallery_image_ids]
        if self.image_1920:
            return [SimpleNamespace(url=website.hal_img(self, 'image_1920'), title=self.name, alt=self.name)]
        return []

    def hal_stars(self):
        return int(round(self.rating))

    def _hal_chip_list(self):
        """The 4 quick specs, in their order; value '' when the vehicle has none (the compare table keeps the row)."""
        return [
            SimpleNamespace(icon='seat', value=_('%s Seats', self.seats) if self.seats else '',
                            label=self.seats_label or ''),
            SimpleNamespace(icon='drive4x4', value=self.drive_type or '', label=self.drive_type_label or ''),
            SimpleNamespace(icon='engine', value=self.platform_short or '', label=self.base_platform_label or ''),
            SimpleNamespace(icon='ribbon', value=_('%s Years', self.warranty_years) if self.warranty_years else '',
                            label=self.warranty_label or ''),
        ]

    def hal_chips(self):
        """The quick specs the vehicle has (detail page)."""
        return [chip for chip in self._hal_chip_list() if chip.value]

    def hal_price(self):
        """Formatted starting price, or False (the page shows "On request")."""
        return self._hal_website().hal_money(self.price, self.currency_id) if self.price else False

    def hal_highlights(self):
        # CR27: the Overview tab shows the first 4 key figures of the list (one row of the design's 4 boxes)
        return [SimpleNamespace(value=h.value, label=h.label) for h in self.highlight_ids[:4]]

    def hal_spec_columns(self):
        """[(title, [(label, value)])] of the specification table (columns without rows are left out)."""
        rows = [(line.column, line.label, line.value) for line in self.spec_line_ids if line.value]
        columns = []
        for col in ('1', '2', '3'):
            col_rows = [SimpleNamespace(label=label, value=value) for c, label, value in rows if c == col]
            if col_rows:
                columns.append(SimpleNamespace(title=self['spec_title_%s' % col] or '', rows=col_rows))
        return columns

    def hal_feature_groups(self):
        groups = []
        for feature in self.feature_ids:
            if not groups or groups[-1].name != feature.group_id.name:
                groups.append(SimpleNamespace(name=feature.group_id.name, items=[]))
            groups[-1].items.append(feature.name)
        return groups

    def hal_options(self):
        """Extra options: the visible products chosen for the vehicle ([] hides the section)."""
        if not self.option_product_ids:
            return []
        website = self._hal_website()
        products = self.env['product.template'].search(Domain.AND([
            website._hal_product_domain(), [('id', 'in', self.option_product_ids.ids)]]),
            order='website_sequence, id')
        return [SimpleNamespace(value=str(card.id), name=card.name, image=card.image, price=card.price)
                for card in website.hal_product_cards(products)]

    def hal_similar(self, limit=3):
        """Cards of the similar vehicles: the chosen ones, else other published vehicles ([] hides the section)."""
        vehicles = self.similar_vehicle_ids.filtered(lambda v: v.is_published and v.active and v != self)._hal_on_website()
        if not vehicles:
            vehicles = self.search(Domain.AND([self._hal_visible_domain(), [('id', '!=', self.id)]]), limit=limit)
        return [SimpleNamespace(name=v.name, url=v.website_url, image=v.hal_card_image(), text=v.home_description or '')
                for v in vehicles[:limit]]

    def hal_quote_url(self):
        return '/request-quotation?vehicle=%s' % self.id

    def hal_brochure_url(self):
        """The vehicle brochure, else the general brochure, else nothing ("#")."""
        if self.with_context(bin_size=True).brochure:
            return '%s/brochure' % self.website_url
        return self._hal_website().hal_brochure_url()

    def _hal_compare_sections(self):
        """Rows of the comparison table of these vehicles (in this order): key figures,
        then the specification columns and the feature groups (union of all vehicles)."""
        def cell(value, note=''):
            return SimpleNamespace(value=value, note=note) if value else None

        def row(label, cells, check=False):
            return SimpleNamespace(label=label, cells=cells, check=check)

        chips = [v._hal_chip_list() for v in self]
        key_rows = [
            row(_('Vehicle type'), [cell(v.vehicle_type_id.name) for v in self]),
            row(_('Seating capacity'), [cell(v.seat_id.name) for v in self]),
            row(_('Chassis'), [cell(', '.join(v.chassis_ids.mapped('name'))) for v in self]),
        ] + [row(label, [cell(c[i].value, c[i].label) for c in chips])
             for i, label in enumerate((_('Seats'), _('Drive'), _('Base platform'), _('Warranty')))]
        sections = [SimpleNamespace(title=_('Key figures'), rows=[r for r in key_rows if any(r.cells)])]

        specs = [{col.title: {r.label: r.value for r in col.rows} for col in v.hal_spec_columns()} for v in self]
        titles = list(dict.fromkeys(title for spec in specs for title in spec))
        for title in titles:
            labels = list(dict.fromkeys(label for spec in specs for label in spec.get(title, {})))
            sections.append(SimpleNamespace(title=title, rows=[
                row(label, [cell(spec.get(title, {}).get(label)) for spec in specs]) for label in labels]))

        features = [{g.name: set(g.items) for g in v.hal_feature_groups()} for v in self]
        groups = [g for v in self for g in v.hal_feature_groups()]
        for name in dict.fromkeys(g.name for g in groups):
            items = list(dict.fromkeys(item for g in groups if g.name == name for item in g.items))
            sections.append(SimpleNamespace(title=name, rows=[
                row(item, [item in f.get(name, ()) for f in features], check=True) for item in items]))
        return [s for s in sections if s.rows]
