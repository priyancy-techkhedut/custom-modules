import hashlib
import re
from types import SimpleNamespace
from urllib.parse import quote

from babel.dates import format_date
from markupsafe import Markup, escape

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.modules.module import get_manifest
from odoo.tools import html2plaintext

from . import hal_defaults as D

# CR19 / CR21 / CR22: the picture shown wherever a picture is missing (vehicles, accessories, blog posts without
# a cover, About cards and picture strip)
HAL_PLACEHOLDER = 'hal/hal-card-placeholder.jpg'

STATIC_IMAGE_RE = re.compile(r'^[a-z0-9_-]+(/[a-z0-9_.-]+)*\.(jpe?g|png)$', re.IGNORECASE)


# CR7 regions: pages a visitor keeps when switching country (other paths go to their listing / home)
REGION_PATHS = ('/', '/about-us', '/vehicles', '/vehicles/compare', '/accessories', '/financing',
                '/after-sales-support', '/request-quotation', '/contact-us', '/shop/cart', '/shop/wishlist',
                '/blog', '/my', '/web/login')


class Website(models.Model):
    _inherit = 'website'

    # CR7: one website per country (its own company, address, content, catalogue and currency)
    hal_country_id = fields.Many2one(
        'res.country', string='HAL Region',
        help='The country this website serves. Websites with a region are offered in the header switcher '
             '(when there are at least two); the first one (by sequence) is the default.')

    @api.model_create_multi
    def create(self, vals_list):
        websites = super().create(vals_list)
        self.env['hal.page']._hal_ensure_pages(websites)
        return websites

    # ------------------------------------------------------------------ QWeb helpers
    def hal_page(self, key):
        """The HAL page `key` of this website (an empty record still renders the
        default content, see hal.page.hal_v)."""
        self.ensure_one()
        page = self.env['hal.page'].search([('website_id', '=', self.id), ('key', '=', key)], limit=1)
        return page or self.env['hal.page'].with_context(hal_page_key=key)

    def hal_legal_url(self, key):
        """D1: link to the privacy policy (key 'privacy') or the terms of service ('terms') of this website:
        the link set in Site Settings, else the HAL page while it is shown, else ''."""
        self.ensure_one()
        site = self.hal_page('global')
        custom = site.site_privacy_url if key == 'privacy' else site.site_terms_url
        if custom:
            return custom
        return D.PAGES[key]['url'] if self.hal_page(key).show_legal_page else ''

    def hal_img(self, record, field_name, width=0):
        """URL of an image field served by the WebP engine (/hal/img)."""
        if not record or not record[field_name]:
            return ''
        record.ensure_one()
        unique = hashlib.sha1(str(record.sudo().write_date).encode()).hexdigest()[:8]
        return '/hal/img/%s/%s/%s/%s/%s' % (record._name, record.id, field_name, int(width or 0), unique)

    def hal_static_img(self, path, width=0):
        """URL of a default image of the module (static/src/images/<path>) via the WebP engine."""
        if not path or not STATIC_IMAGE_RE.match(path):
            return ''
        suffix = '?v=%s' % get_manifest('tk_hal_website').get('version', '0')
        if width:
            suffix += '&w=%s' % int(width)
        return '/hal/img/static/%s%s' % (path, suffix)

    def hal_placeholder_img(self, width=0):
        """The HAL placeholder picture (HAL logo on the dark HAL background), shown wherever a picture is
        missing: vehicles, accessories, blog posts without a cover, About cards and picture strip."""
        return self.hal_static_img(HAL_PLACEHOLDER, width)

    def hal_br(self, text):
        """Text with its line breaks rendered as <br/> (escaped)."""
        return Markup('<br/>').join(escape(line) for line in str(text or '').split('\n'))

    def hal_accent(self, text):
        """Text with the words between asterisks in a <span> (shown in red by the HAL styles)."""
        parts = str(text or '').split('*')
        return Markup('').join(Markup('<span>%s</span>') % part if i % 2 else escape(part)
                               for i, part in enumerate(parts))

    def hal_item_img(self, item, width=0, field_name='image'):
        """Image URL of a record (hal.section.item, hal.logo...) or of its default-content stand-in."""
        if getattr(item, 'hal_is_default', False):
            return self.hal_static_img(getattr(item, field_name), width)
        return self.hal_img(item, field_name, width)

    def hal_nav_current(self, menu, active_nav):
        """Header menu highlight: the page's `active_nav` key when given, else the URL."""
        from .hal_defaults import ACTIVE_NAV_URLS
        url = ACTIVE_NAV_URLS.get(active_nav) if active_nav else None
        if url:
            return (menu.url or '').split('?')[0].split('#')[0].rstrip('/') == url.rstrip('/')
        return menu._is_active()

    def hal_offices(self):
        return self.env['hal.office']._hal_for_website(self)

    def hal_booking_offices(self):
        """D5: the offices of this website that take showroom visits (none: no booking page, no button)."""
        return self.hal_offices().filtered(lambda office: office.id and office.booking_on)

    def hal_booking_url(self, office=None, vehicle=None):
        """D5: the booking page, with an office or a vehicle chosen."""
        if office:
            return '/book-a-visit?office=%s' % office.id
        if vehicle:
            return '/book-a-visit?vehicle=%s' % vehicle.id
        return '/book-a-visit'

    def _hal_mail_html(self, title, body, rows=None, rows_title=''):
        """D2: full HTML of an email of this website in the HAL layout (logo, red line, offices in the footer).
        `body`: safe HTML; `rows`: (label, value) pairs shown as a table under the text."""
        self.ensure_one()
        base = self.get_base_url()
        site = self.hal_page('global')
        offices = [{'title': office.hal_title(), 'phone': office.phone_ids[:1].number or '',
                    'email': office.email or ''} for office in self.hal_offices()]
        return self.env['ir.qweb']._render('tk_hal_website.hal_mail_layout', {
            'hal_mail_title': title,
            'hal_mail_body': body,
            'hal_mail_rows': rows or [],
            'hal_mail_rows_title': rows_title,
            'hal_mail_logo': base + site.hal_img('site_logo'),
            'hal_mail_logo_alt': site.hal_v('site_logo_alt') or self.name,
            'hal_mail_url': base,
            'hal_mail_company': self.company_id.name,
            'hal_mail_website': self.name,
            'hal_mail_offices': offices,
        })

    def hal_head_office(self):
        return self.env['hal.office']._hal_head_office(self)

    def hal_logos(self, placement):
        return self.env['hal.logo'].hal_logos(placement, self)

    # ------------------------------------------------------------------ country of the forms (CR29)
    def hal_country(self):
        """The country forms start with: the website's region country (CR7), else its company's country."""
        self.ensure_one()
        website = self.sudo()
        return self.env['res.country'].browse((website.hal_country_id or website.company_id.country_id).id)

    def hal_country_choice(self, options):
        """The option preselected in a HAL form's country list (answer items with a title): the website's
        country (HAL Tanzania: Tanzania, HAL Kenya: Kenya), else the one ticked in the backend."""
        country = self.hal_country()
        names = {(name or '').strip().lower() for name in (country.name, country.with_context(lang='en_US').name)}
        names.discard('')
        return (next((opt for opt in options if str(opt.title or '').strip().lower() in names), None)
                or next((opt for opt in options if opt.flag), None))

    # ------------------------------------------------------------------ regions (CR7)
    def hal_regions(self):
        """The websites of the region switcher (in order), or none while fewer than two exist."""
        regions = self.sudo().search([('hal_country_id', '!=', False)], order='sequence, id')
        return regions if len(regions) > 1 else self.browse()

    def hal_region_links(self):
        """Header switcher: [(website, url, is_current)] for the current page."""
        from odoo.http import request
        self.ensure_one()
        path = request.httprequest.path if request else '/'
        if path not in REGION_PATHS:
            head = '/' + path.strip('/').split('/')[0]
            path = head if head in REGION_PATHS else '/'
        return [(region, '/hal/region/%s?path=%s' % (region.id, path), region == self) for region in self.hal_regions()]

    @api.model
    def _hal_backend_website(self):
        """Backend (HAL Website menus): the website of the company selected in the company switcher,
        else the current website."""
        website = self.sudo().search([('company_id', '=', self.env.company.id)], order='sequence, id', limit=1)
        return website or self.get_current_website()

    def hal_user_photo(self, user):
        """Header account button: the URL of the user's uploaded photo, or None (then the first
        letter of the name is shown; Odoo's generated initials picture counts as no photo)."""
        if not user or user._is_public():
            return None
        partner = user.partner_id.sudo()
        photo = self.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'res.partner'), ('res_id', '=', partner.id), ('res_field', '=', 'image_128')], limit=1)
        if not photo or photo.mimetype == 'image/svg+xml':
            return None
        return self.image_url(partner, 'image_128')

    def hal_cart_quantity(self):
        from odoo.http import request
        if not request:
            return 0
        return request.session.get('website_sale_cart_quantity', request.cart.cart_quantity) or 0

    def hal_wishlist_count(self):
        return len(self.env['product.wishlist'].current())

    # ------------------------------------------------------------------ home page data
    def hal_hero_slides(self):
        return self.env['hal.hero.slide'].hal_slides(self)

    def hal_chunks(self, items, size):
        items = list(items)
        return [items[i:i + size] for i in range(0, len(items), size)]

    def hal_home_vehicles(self, limit=3):
        """Cards of the home vehicles section (vehicles ticked "Show on Home")."""
        Vehicle = self.env['hal.vehicle']
        vehicles = Vehicle.search(Domain.AND([Vehicle._hal_visible_domain(self), [('show_on_home', '=', True)]]),
                                  limit=limit)
        if not vehicles:
            return [SimpleNamespace(hal_is_default=True, name=d['name'], text=d['text'], url='/vehicles',
                                    image=self.hal_static_img(d['image'])) for d in D.HOME_VEHICLE_DEFAULTS[:limit]]
        return [SimpleNamespace(
            hal_is_default=False, record=v, name=v.name, text=v.home_description or '', url=v.website_url,
            image=v.hal_card_image()) for v in vehicles]

    # ------------------------------------------------------------------ vehicles
    def hal_vehicle_filters(self):
        """Options of the vehicles page filters (all active options, in their order)."""
        return {
            'seats': self.env['hal.vehicle.seats'].search([]),
            'types': self.env['hal.vehicle.type'].search([]),
            'chassis': self.env['hal.vehicle.chassis'].search([]),
        }

    def hal_vehicle_list_defaults(self):
        """Cards of the vehicles page while no vehicle is published (the design's cards)."""
        return [SimpleNamespace(name=d['name'], url='/vehicles', image=self.hal_static_img(d['image']), text=d['text'])
                for d in D.VEHICLE_LIST_DEFAULTS]

    def hal_vehicle_model_names(self):
        """Vehicle models offered by the forms: the published vehicles (else the design's list)."""
        Vehicle = self.env['hal.vehicle']
        names = Vehicle.search(Vehicle._hal_visible_domain(self)).mapped('name')
        return list(dict.fromkeys(names)) or D.AFTER_SALES_VEHICLE_DEFAULTS

    def hal_special_projects(self):
        return self.env['hal.special.project'].hal_projects(self)

    def hal_brochure_url(self):
        """The general vehicle brochure (Vehicles page), or "#" while none is uploaded."""
        page = self.hal_page('vehicles')
        return '/vehicles/brochure' if page and page.with_context(bin_size=True).veh_brochure else '#'

    # ------------------------------------------------------------------ eCommerce helpers
    def hal_money(self, amount, currency=None):
        """"USD 1,250" (decimals only when the amount has cents), as in the HAL design."""
        currency = currency or self.currency_id
        amount = currency.round(amount or 0.0)
        text = '{:,.2f}'.format(amount) if not currency.is_zero(amount - round(amount)) else '{:,.0f}'.format(amount)
        return '%s %s' % (currency.name, text)

    def _hal_product_domain(self):
        return Domain.AND([self.sale_product_domain(), [('is_published', '=', True)]])

    def hal_product_url(self, product):
        return product.website_url

    def hal_product_cards(self, products, image_field='image_1024'):
        """Display data of product cards: pricelist price (taxes as configured), HAL
        customer reviews (CR30), wishlist state, cart availability. image_1024: the uploaded picture itself up
        to 1024 px (like the design, which scales its originals), capped for big uploads."""
        if not products:
            return []
        prices = products._get_sales_prices(self)
        wished = self.env['product.wishlist'].current().product_id.product_tmpl_id
        cards = []
        for product in products:
            vals = prices.get(product.id, {})
            price = vals.get('price_reduce', 0.0)
            show_price = bool(price) or not self.prevent_zero_price_sale
            base = vals.get('base_price')
            rating = product.sudo()
            in_stock = product._hal_is_in_stock(self)
            track_stock = rating.is_storable
            image = self.hal_img(product, image_field)
            cards.append(SimpleNamespace(
                hal_is_default=False,
                id=product.id,
                variant_id=product.product_variant_id.id,
                name=product.name,
                url=self.hal_product_url(product),
                image=image or self.hal_placeholder_img(),
                image_full=self.hal_img(product, 'image_1920') or self.hal_placeholder_img(),
                price=self.hal_money(price) if show_price else '',
                base_price=self.hal_money(base) if show_price and base and base > price else '',
                stars=int(round(rating.hal_rating_avg or 0)),
                rating_count=rating.hal_rating_count,
                rating_avg=rating.hal_rating_avg,
                show_rating=rating.hal_review_enabled,
                in_wishlist=product in wished,
                can_cart=show_price and product._website_show_quick_add(),
                ribbon=product.website_ribbon_id.name if product.website_ribbon_id else '',
                category=product.hal_category(),
                in_stock=in_stock,
                track_stock=track_stock,   # CR21: the stock badge only for products tracked in inventory
                out_of_stock=track_stock and not in_stock,   # CR32: its "Add" buttons are disabled
                photo=product.hal_card_photo or not image,   # the grey frame fills the card like a photo
            ))
        return cards

    def _hal_sample_card(self, name, image, category, stars, photo=False):
        """A product card of the design (shown while no accessory is published)."""
        image = self.hal_static_img(image)
        return SimpleNamespace(hal_is_default=True, id=False, variant_id=False, name=name, url='#', image=image,
                               image_full=image, price=D.SAMPLE_PRICE, base_price='', stars=stars,
                               rating_count=D.SAMPLE_RATING_COUNT, show_rating=True, in_wishlist=False, can_cart=False,
                               ribbon='', category=category, in_stock=True, track_stock=True, out_of_stock=False,
                               photo=photo)

    # ------------------------------------------------------------------ accessories page
    def hal_accessory_list_defaults(self):
        return [self._hal_sample_card(D.HOME_ACCESSORY_DEFAULTS[key]['name'], D.HOME_ACCESSORY_DEFAULTS[key]['image'],
                                      category, stars)
                for key, category, stars in D.ACCESSORY_LIST_DEFAULTS]

    def hal_accessory_categories(self, sample=False):
        """Tiles of "Shop by Category": the top eCommerce categories of the website with their
        number of visible products (the design's tiles while no accessory is published)."""
        if sample:
            return [SimpleNamespace(id=False, name=name, label=label, icon=icon, count=count)
                    for _key, name, label, icon, count, _home in D.ACCESSORY_CATEGORIES]
        categories = self.env['product.public.category'].search(
            Domain.AND([[('parent_id', '=', False)], self.website_domain()]), order='sequence, id')
        Product = self.env['product.template']
        visible = self._hal_product_domain()
        return [SimpleNamespace(id=c.id, name=c.name, label=c.hal_tile_label or c.name, icon=c.hal_icon or 'check',
                                count=Product.search_count(Domain.AND([visible, [('public_categ_ids', 'child_of', c.id)]])))
                for c in categories]

    def hal_country_pricelists(self):
        """Price lists the visitor can choose ("Country" filter): shown with two or more."""
        pricelists = self.get_pricelist_available(show_visible=True)
        return pricelists if len(pricelists) > 1 else self.env['product.pricelist']

    def _hal_default_product_card(self, code):
        spec = D.HOME_ACCESSORY_DEFAULTS[code]
        image = self.hal_static_img(spec['image'])
        return SimpleNamespace(hal_is_default=True, id=False, variant_id=False, name=spec['name'], code=code,
                               url='/accessories', image=image, image_full=image, price='USD 0000', base_price='',
                               stars=5, rating_count=20, show_rating=True, in_wishlist=False, can_cart=False, ribbon='',
                               out_of_stock=False)

    def hal_home_accessory_tabs(self, all_label, limit=8):
        """Tabs of the home Accessories section: "All" + the eCommerce categories ticked
        "Show on Home", each with the products ticked "Featured on Home"."""
        Product = self.env['product.template']
        products = Product.search(Domain.AND([self._hal_product_domain(), [('hal_home_featured', '=', True)]]),
                                  order='website_sequence, id')
        if not products:
            return [{'key': tab['key'], 'label': tab['label'] or all_label,
                     'cards': [self._hal_default_product_card(code) for code in tab['products'][:limit]]}
                    for tab in D.HOME_ACCESSORY_TAB_DEFAULTS]
        tabs = [{'key': 'all', 'label': all_label, 'cards': self.hal_product_cards(products[:limit])}]
        categories = self.env['product.public.category'].search(
            Domain.AND([[('hal_show_on_home', '=', True)], self.website_domain()]), order='sequence, id')
        for category in categories:
            in_category = products.filtered(lambda p, c=category: any(
                (pc.parent_path or '').startswith(c.parent_path or '/') for pc in p.public_categ_ids))
            if in_category:
                tabs.append({'key': 'cat-%s' % category.id, 'label': category.name,
                             'cards': self.hal_product_cards(in_category[:limit])})
        return tabs

    # ------------------------------------------------------------------ blog
    def hal_form_token(self):
        """Signed time a form is shown (spam protection, see hal.form.throttle)."""
        return self.env['hal.form.throttle'].sudo()._hal_token()

    def hal_blog_cards(self, limit=4, blog=None):
        Post = self.env['blog.post']
        domain = self._hal_blog_domain()
        if blog:
            domain.append(('blog_id', '=', blog.id))
        posts = Post.search(domain, order='post_date desc, id desc', limit=limit)
        if not posts:
            return [SimpleNamespace(**{**d, 'hal_is_default': True, 'url': '/blog',
                                       'image': self.hal_static_img(d['image'])})
                    for d in D.HOME_BLOG_DEFAULTS[:limit]]
        return [self.hal_blog_card(post) for post in posts]

    def _hal_blog_domain(self):
        """Published posts of this website (already online)."""
        return [('website_published', '=', True), ('post_date', '<=', self.env.cr.now())] + self.website_domain()

    def hal_blog_card(self, post):
        """A post as a HAL blog card (Home page, blog list, related articles)."""
        lang = self.env.lang or 'en_US'
        return SimpleNamespace(
            hal_is_default=False,
            url=post.website_url,
            image=self._hal_blog_cover(post),
            category=post.tag_ids[:1].name or post.blog_id.name,
            title=post.name,
            teaser=post.teaser or html2plaintext(post.content or '')[:160],
            date=format_date(post.post_date, 'MMM d, y', locale=lang) if post.post_date else '',
            read_time=post.hal_read_time or 1,
            author=post.author_name or '',
        )

    def hal_blog_cover(self, post):
        """The cover picture of a post, or '' (the blog hero picture is then used)."""
        cover = self._hal_blog_cover(post)
        return '' if cover == self.hal_placeholder_img() else cover

    def hal_blog_sidebar(self, active_tag_ids=()):
        """Sidebar of the blog pages (P10): categories (the tags, as on the cards) with their number of
        posts, and the latest posts."""
        Post = self.env['blog.post']
        domain = self._hal_blog_domain()
        counts = {}
        for post in Post.search(domain):
            for tag in post.tag_ids:
                counts[tag] = counts.get(tag, 0) + 1
        categories = [SimpleNamespace(name=tag.name, count=count, url=self.hal_blog_tag_url(tag),
                                      active=tag.id in (active_tag_ids or ()))
                      for tag, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].name))]
        recent = [self.hal_blog_card(post) for post in Post.search(domain, order='post_date desc, id desc', limit=3)]
        return SimpleNamespace(categories=categories, recent=recent)

    def hal_blog_tag_url(self, tag):
        """Posts of a category (tag). With a single blog, Odoo only filters on /blog/<blog>/tag/<tag>
        (/blog/tag/<tag> redirects to the blog and drops the tag)."""
        slug = self.env['ir.http']._slug
        blogs = self.env['blog.blog'].search(self.website_domain(), limit=2)
        if len(blogs) == 1:
            return '/blog/%s/tag/%s' % (slug(blogs), slug(tag))
        return '/blog/tag/%s' % slug(tag)

    def hal_blog_related(self, post, limit=3):
        """Articles to read next: same tags first, then the latest ones."""
        Post = self.env['blog.post']
        domain = self._hal_blog_domain() + [('id', '!=', post.id)]
        related = Post.browse()
        if post.tag_ids:
            related = Post.search(domain + [('tag_ids', 'in', post.tag_ids.ids)], order='post_date desc, id desc',
                                  limit=limit)
        if len(related) < limit:
            related |= Post.search(domain + [('id', 'not in', related.ids)], order='post_date desc, id desc',
                                   limit=limit - len(related))
        return [self.hal_blog_card(p) for p in related]

    def hal_share_links(self, url, title=''):
        """Share links of a page (Facebook, X, LinkedIn, WhatsApp) for an absolute url."""
        u, t = quote(url, safe=''), quote(title or '', safe='')
        return [
            SimpleNamespace(key='facebook', label='Facebook', url='https://www.facebook.com/sharer/sharer.php?u=' + u),
            SimpleNamespace(key='x', label='X', url='https://twitter.com/intent/tweet?url=%s&text=%s' % (u, t)),
            SimpleNamespace(key='linkedin', label='LinkedIn', url='https://www.linkedin.com/sharing/share-offsite/?url=' + u),
            SimpleNamespace(key='whatsapp', label='WhatsApp', url='https://wa.me/?text=' + quote(
                ('%s %s' % (title, url)).strip(), safe='')),
        ]

    def _hal_blog_cover(self, post):
        """First image of the blog cover (cover_properties 'background-image': url(...))."""
        import json
        try:
            props = json.loads(post.cover_properties or '{}')
        except ValueError:
            props = {}
        match = re.search(r"url\(['\"]?([^'\")]+)['\"]?\)", props.get('background-image') or '')
        return match.group(1) if match else self.hal_placeholder_img()
