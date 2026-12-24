import math
from types import SimpleNamespace
from urllib.parse import urlencode

from psycopg2 import IntegrityError
from werkzeug.exceptions import NotFound

from odoo import fields, http
from odoo.fields import Domain
from odoo.http import request

from odoo.addons.tk_hal_website.models import hal_defaults as D
from odoo.addons.tk_hal_website.models.hal_product_review import MAX_COMMENT
from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.addons.website_sale.controllers.main import WebsiteSale

SORTS = {
    'featured': 'website_sequence, id',
    'newest': 'create_date desc, id desc',
    'price_low': 'list_price asc, id',
    'price_high': 'list_price desc, id',
    'top_rated': 'hal_rating_avg desc, hal_rating_count desc, website_sequence, id',  # CR30: HAL reviews shown
}
PAGE_SIZES = (12, 24, 48)
REVIEW_NOTICES = ('thanks', 'pending', 'error')
AVAILABILITY = ('in_stock', 'out_of_stock')


def _int_list(key):
    return [int(v) for v in request.httprequest.args.getlist(key) if v.isdigit()]


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _can_preview_unpublished():
    return request.env.user.has_group('tk_hal_website.group_hal_website_editor')


def _product_from_slug(slug):
    """The accessory of a "/accessories/<name>-<id>" URL, or 404 (never 403) when the visitor
    may not see it (native eCommerce visibility + published; editors preview unpublished)."""
    product_id = request.env['ir.http']._unslug(slug)[1]
    website = request.website
    domain = website.sale_product_domain() if _can_preview_unpublished() else website._hal_product_domain()
    product = request.env['product.template'].search(Domain.AND([domain, [('id', '=', product_id or 0)]]), limit=1)
    if not product:
        raise NotFound()
    return product


def _sitemap_accessories(env, rule, qs):
    website = env['website'].get_current_website()
    for product in env['product.template'].search(website._hal_product_domain()):
        if not qs or qs.lower() in product.website_url:
            yield {'loc': product.website_url}


def _hal_country_options(website, fallback):
    """"Country" filter: the country websites when there are regions (CR7), else `fallback`
    (the selectable price lists of the website, P6)."""
    links = website.hal_region_links()
    if links:
        return [SimpleNamespace(name=region.hal_country_id.name, url=url, selected=current)
                for region, url, current in links]
    return fallback


class HALPortal(CustomerPortal):

    def _get_default_country(self, **kwargs):
        """CR29: a new address (customer account) starts with the website's country (Odoo: the user's)."""
        return request.website.hal_country() or super()._get_default_country(**kwargs)


class HALShop(WebsiteSale):

    def _get_default_country(self, order_sudo=False, **kwargs):
        """CR29: a new checkout address starts with the website's country (HAL Tanzania: Tanzania, HAL Kenya:
        Kenya); Odoo's choice (the visitor's location, else the user's country) when the website has none."""
        return request.website.hal_country() or super()._get_default_country(order_sudo=order_sudo, **kwargs)

    # ------------------------------------------------------------------ Odoo's shop -> HAL pages
    @http.route()
    def shop(self, page=0, category=None, search='', min_price=0.0, max_price=0.0, tags='', **post):
        """The HAL accessories page replaces the native product grid (cart, checkout and
        wishlist stay native)."""
        params = []
        category = self._validate_and_get_category(category) if category else None
        if category:
            params.append(('category_id', category.id))
        if search:
            params.append(('q', search))
        if page and int(page) > 1:
            return request.redirect('/accessories/page/%s%s' % (int(page), '?' + urlencode(params) if params else ''),
                                    code=301)
        return request.redirect('/accessories%s' % ('?' + urlencode(params) if params else ''), code=301)

    @http.route()
    def product(self, product, category=None, pricelist=None, **kwargs):
        return request.redirect(product.website_url, code=301)

    # ------------------------------------------------------------------ HAL accessories
    @http.route(['/accessories', '/accessories/page/<int:page>'], type='http', auth='public', website=True,
                sitemap=True, methods=['GET'])
    def hal_accessories(self, page=1, **kw):
        website = request.website
        hal_page = website.hal_page('accessories')
        Product = request.env['product.template']
        visible = website._hal_product_domain()
        values = {'main_object': hal_page, 'hal_q': (kw.get('q') or '').strip()[:100]}
        values['hal_keywords'] = [SimpleNamespace(title=kw_item.title, url='/accessories?%s#hal-shop' % urlencode(
            {'q': kw_item.title})) for kw_item in hal_page.hal_items('keywords')]
        if not Product.search_count(visible, limit=1):
            values.update(self._hal_sample_values(website))
            return request.render('tk_hal_website.page_accessories', values)
        values.update(self._hal_shop_values(website, hal_page, visible, page, kw))
        return request.render('tk_hal_website.page_accessories', values)

    def _hal_sample_values(self, website):
        """Nothing published yet: the design's shop (filters, cards, pager)."""
        cat_names = [c[1] for c in D.ACCESSORY_CATEGORIES]
        price = D.ACCESSORY_SAMPLE_PRICE
        chips = [SimpleNamespace(label=label, url='#hal-shop')
                 for label in ('All Categories', 'All Vehicles', request.env._('In Stock'))]
        return {
            'hal_sample': True,
            'hal_tiles': website.hal_accessory_categories(sample=True),
            'hal_countries': _hal_country_options(website, [SimpleNamespace(name=n, url='', selected=False)
                                                            for n in D.ACCESSORY_SAMPLE_COUNTRIES]),
            'hal_categories': [SimpleNamespace(id=False, name=n) for n in cat_names],
            'hal_vehicles': [SimpleNamespace(id=False, name=n) for n in D.ACCESSORY_SAMPLE_VEHICLES],
            'hal_sel_categories': [], 'hal_sel_vehicles': [], 'hal_sel_availability': ['in_stock'],
            'hal_price': SimpleNamespace(currency=price['currency'], min=price['min'], max=price['max'],
                                         lo=price['min'], hi=price['max'], filtered=False),
            'hal_cards': website.hal_accessory_list_defaults(),
            'hal_range': '1–9', 'hal_total': D.ACCESSORY_SAMPLE_TOTAL,
            'hal_sort': 'featured', 'hal_show': 12,
            'hal_chips': chips, 'hal_clear_url': '#hal-shop',
            'pager': None,
        }

    def _hal_shop_values(self, website, hal_page, visible, page, kw):
        Product = request.env['product.template']
        Category = request.env['product.public.category']
        categories = Category.search(Domain.AND([[('parent_id', '=', False)], website.website_domain()]),
                                     order='sequence, id')
        vehicles = request.env['hal.vehicle'].search(request.env['hal.vehicle']._hal_visible_domain(website))
        sel_categories = [i for i in _int_list('category_id')
                          if Category.search_count(Domain.AND([[('id', '=', i)], website.website_domain()]))]
        sel_vehicles = [i for i in _int_list('vehicle_id') if i in vehicles.ids]
        args_avail = request.httprequest.args.getlist('availability')
        if not args_avail:
            sel_availability = ['in_stock']            # the design opens on in-stock accessories
        else:
            sel_availability = [a for a in AVAILABILITY if a in args_avail]
        q = (kw.get('q') or '').strip()[:100]
        sort = kw.get('sort_by') if kw.get('sort_by') in SORTS else 'featured'
        try:
            show = int(kw.get('show') or hal_page.acc_page_size or 12)
        except ValueError:
            show = 12
        show = show if show in PAGE_SIZES else 12

        # price range in the currency of the visitor's price list (like the native shop filter)
        company_currency = website.company_id.sudo().currency_id
        rate = request.env['res.currency']._get_conversion_rate(
            company_currency, website.currency_id, website.company_id, fields.Date.today()) or 1
        bounds = Product.sudo()._read_group(visible, [], ['list_price:min', 'list_price:max'])[0]
        bound_min = int(math.floor((bounds[0] or 0) * rate))
        bound_max = max(int(math.ceil((bounds[1] or 0) * rate)), bound_min + 1)
        lo, hi = _to_float(kw.get('price_min')), _to_float(kw.get('price_max'))
        lo = bound_min if lo is None else int(max(bound_min, min(lo, bound_max)))
        hi = bound_max if hi is None else int(math.ceil(max(bound_min, min(hi, bound_max))))
        lo, hi = min(lo, hi), max(lo, hi)
        price_filtered = lo > bound_min or hi < bound_max

        domain = list(visible)
        if sel_categories:
            domain = Domain.AND([domain, [('public_categ_ids', 'child_of', sel_categories)]])
        if sel_vehicles:
            domain = Domain.AND([domain, [('hal_vehicle_ids', 'in', sel_vehicles)]])
        if price_filtered:
            domain = Domain.AND([domain, [('list_price', '>=', lo / rate), ('list_price', '<=', hi / rate)]])
        for term in q.split():
            domain = Domain.AND([domain, ['|', '|', '|', '|', ('name', 'ilike', term), ('default_code', 'ilike', term),
                                          ('description_sale', 'ilike', term), ('public_categ_ids.name', 'ilike', term),
                                          ('hal_vehicle_ids.name', 'ilike', term)]])
        if len(sel_availability) == 1:
            # stock levels are not readable by visitors: resolve the ids with sudo() inside
            # the already restricted domain, in the website warehouse
            stock_env = Product.sudo()
            if website.warehouse_id:
                stock_env = stock_env.with_context(warehouse_id=website.warehouse_id.id)
            in_stock = stock_env.search(Domain.AND([domain, Product._hal_in_stock_domain()])).ids
            operator = 'in' if sel_availability[0] == 'in_stock' else 'not in'
            domain = Domain.AND([domain, [('id', operator, in_stock)]])

        total = Product.search_count(domain)
        url_args = {'category_id': sel_categories, 'vehicle_id': sel_vehicles, 'q': q,
                    'availability': self._hal_avail_arg(sel_availability),
                    'price_min': lo if price_filtered else '', 'price_max': hi if price_filtered else '',
                    'sort_by': sort if sort != 'featured' else '', 'show': show if show != 12 else ''}
        url_args = {k: v for k, v in url_args.items() if v not in ('', [], None)}
        pager = website.pager(url='/accessories', url_args=url_args, total=total, page=page, step=show, scope=5)
        products = Product.search(domain, order=SORTS[sort], limit=show, offset=pager['offset'])
        first = pager['offset'] + 1 if total else 0
        last = pager['offset'] + len(products)

        def url(**change):
            params = dict(url_args, **change)
            query = [(k, v) for k, vals in params.items() if vals not in ('', [], None)
                     for v in (vals if isinstance(vals, list) else [vals])]
            return '/accessories%s#hal-shop' % ('?' + urlencode(query) if query else '')

        cat_names = dict((c.id, c.name) for c in Category.browse(sel_categories))
        chips = [SimpleNamespace(label=cat_names[c], url=url(category_id=[x for x in sel_categories if x != c]))
                 for c in sel_categories] or [SimpleNamespace(label=hal_page.hal_v('acc_filter_cat_all'),
                                                              url=url())]
        chips += [SimpleNamespace(label=v.name, url=url(vehicle_id=[x for x in sel_vehicles if x != v.id]))
                  for v in vehicles if v.id in sel_vehicles] or [
            SimpleNamespace(label=hal_page.hal_v('acc_filter_veh_all'), url=url())]
        if len(sel_availability) == 1:
            chips.append(SimpleNamespace(
                label=request.env._('In Stock') if sel_availability[0] == 'in_stock' else request.env._('Out of Stock'),
                url=url(availability='all')))
        currency = website.currency_id.name
        if price_filtered:
            chips.append(SimpleNamespace(label='%s %s – %s' % (currency, '{:,}'.format(lo), '{:,}'.format(hi)),
                                         url=url(price_min='', price_max='')))
        if q:
            chips.append(SimpleNamespace(label='“%s”' % q, url=url(q='')))

        query_without_price = [(k, v) for k, v in request.httprequest.args.items(multi=True)
                               if k not in ('price_min', 'price_max')]
        return {
            'hal_sample': False,
            'hal_tiles': website.hal_accessory_categories(),
            'hal_countries': _hal_country_options(website, [SimpleNamespace(
                name=pl.name, selected=pl == request.pricelist,
                url='/accessories/pricelist/%s%s' % (pl.id, '?' + urlencode(query_without_price)
                                                     if query_without_price else ''))
                for pl in website.hal_country_pricelists()]),
            'hal_categories': categories, 'hal_vehicles': vehicles,
            'hal_sel_categories': sel_categories, 'hal_sel_vehicles': sel_vehicles,
            'hal_sel_availability': sel_availability,
            'hal_price': SimpleNamespace(currency=currency, min=bound_min, max=bound_max, lo=lo, hi=hi,
                                         filtered=price_filtered),
            'hal_cards': website.hal_product_cards(products),
            'hal_range': '%s–%s' % (first, last), 'hal_total': total,
            'hal_sort': sort, 'hal_show': show,
            'hal_chips': chips, 'hal_clear_url': url(category_id=[], vehicle_id=[], availability='all', q='',
                                                     price_min='', price_max=''),
            'pager': pager,
        }

    @staticmethod
    def _hal_avail_arg(selected):
        if selected == ['in_stock']:
            return ''                                  # the default
        return selected if len(selected) == 1 else 'all'

    @http.route(['/accessories/pricelist/<int:pricelist_id>'], type='http', auth='public', website=True,
                sitemap=False, methods=['GET'])
    def hal_accessories_pricelist(self, pricelist_id, **kw):
        """"Country" filter: switch to the price list of that country (selectable price lists
        only) and come back to the same filters (the price range restarts in the new currency)."""
        self._apply_selectable_pricelist(pricelist_id)
        query = [(k, v) for k, v in request.httprequest.args.items(multi=True) if k not in ('price_min', 'price_max')]
        return request.redirect('/accessories%s#hal-shop' % ('?' + urlencode(query) if query else ''))

    @http.route(['/accessories/<string:product_slug>'], type='http', auth='public', website=True,
                sitemap=_sitemap_accessories, methods=['GET'])
    def hal_accessory_details(self, product_slug, **kw):
        product = _product_from_slug(product_slug)
        if product_slug != request.env['ir.http']._slug(product):
            return request.redirect(product.website_url, code=301)
        return request.render('tk_hal_website.page_accessory_details', {
            'product': product,
            'main_object': product,
            'hal_card': request.website.hal_product_cards(product)[0],
            'hal_review_notice': kw.get('review') if kw.get('review') in REVIEW_NOTICES else False,
        })

    @http.route(['/accessories/compare'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def hal_accessories_compare(self, **kw):
        """CR33: up to three published accessories of the website side by side (?p=<id>&p=<id>…; the home
        cards' "Compare" opens it with their accessory)."""
        website = request.website
        Product = request.env['product.template']
        available = Product.search(website._hal_product_domain(), order='name, id')
        chosen = Product.browse(list(dict.fromkeys(i for i in _int_list('p') if i in available.ids))[:3])
        remove_urls = {}
        for product in chosen:
            others = [('p', other.id) for other in chosen if other != product] or [('p', '')]
            remove_urls[product.id] = '/accessories/compare?%s' % urlencode(others)
        return request.render('tk_hal_website.page_accessory_compare', {
            'main_object': website.hal_page('accessory_compare'),
            'hal_available': available,
            'hal_chosen': chosen,
            'hal_cards': dict(zip(chosen.ids, website.hal_product_cards(chosen))),
            'hal_slots': [chosen[i] if i < len(chosen) else Product for i in range(3)],
            'hal_sections': chosen._hal_compare_sections(website) if chosen else [],
            'hal_remove_urls': remove_urls,
        })

    @http.route('/hal/wishlist/remove', type='jsonrpc', auth='public', website=True)
    def hal_wishlist_remove(self, product_id, **kw):
        """CR31: a tap on a filled heart removes the product from the visitor's wishlist (Odoo's own route needs
        the wishlist line, the hearts only know the product). Only the visitor's own lines (Odoo's `current()`:
        the signed-in customer's, or a guest's session lines)."""
        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            return False
        wishes = request.env['product.wishlist'].current().filtered(lambda w: w.product_id.id == product_id)
        if request.website.is_public_user():
            request.session['wishlist_ids'] = [i for i in request.session.get('wishlist_ids') or []
                                               if i not in wishes.ids]
            wishes.sudo().unlink()
        else:
            wishes.unlink()
        return True

    @http.route(['/accessories/<string:product_slug>/review'], type='http', auth='user', website=True,
                methods=['POST'], sitemap=False)
    def hal_accessory_review(self, product_slug, rating=None, comment='', **kw):
        """CR30: the review of a signed-in customer (one per accessory), shown at once or after a check
        (Accessories › Detail Page › Reviews); back to the accessory's Reviews tab with a notice."""
        website = request.website
        product_id = request.env['ir.http']._unslug(product_slug)[1] or 0
        product = request.env['product.template'].search(
            Domain.AND([website._hal_product_domain(), [('id', '=', product_id)]]), limit=1)
        page = website.hal_page('accessory_detail')
        if not product or not product.hal_review_enabled or (page and not page.show_ad_reviews):
            raise NotFound()
        partner = request.env.user.partner_id
        if product.hal_review_of(partner):
            return request.redirect('%s#reviews' % product.website_url)
        try:
            stars = int(rating)
        except (TypeError, ValueError):
            stars = 0
        text = (comment or '').strip()
        if not 1 <= stars <= 5 or not text or len(text) > MAX_COMMENT:
            return request.redirect('%s?review=error#reviews' % product.website_url)
        publish = not page or page.ad_reviews_auto_publish
        Review = request.env['hal.product.review'].sudo()
        try:
            with request.env.cr.savepoint():
                Review.create({'product_tmpl_id': product.id, 'partner_id': partner.id,
                               'author_name': Review._hal_short_name(partner.name), 'rating': stars,
                               'comment': text, 'is_published': publish})
        except IntegrityError:  # sent twice at once: the first one is kept
            return request.redirect('%s#reviews' % product.website_url)
        return request.redirect('%s?review=%s#reviews' % (product.website_url, 'thanks' if publish else 'pending'))

    @http.route(['/accessory-details/<string:product_slug>'], type='http', auth='public', website=True,
                sitemap=False, methods=['GET'])
    def hal_accessory_details_legacy(self, product_slug, **kw):
        """Former detail URL (kept for old links and search engines)."""
        return request.redirect(_product_from_slug(product_slug).website_url, code=301)
