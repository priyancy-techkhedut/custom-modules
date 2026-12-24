# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
from odoo.addons.website.controllers.main import Website
from odoo.addons.website_sale.controllers.main import WebsiteSale
import math
from urllib.parse import urlencode
import json
import re

# the company chosen in the website header is kept in the visitor's session
HAL_COMPANY_KEY = 'hal_company_id'


class HALWebsite(Website):
    def _extract_cover_url(self, post):
        if not post.cover_properties:
            return False
        try:
            props = json.loads(post.cover_properties)
        except (ValueError, TypeError):
            return False
        bg = props.get('background-image', '')
        match = re.search(r"""url\(\s*(['"]?)(.*?)\1\s*\)""", bg)

        return match.group(2) if match else False

    # ids of the products (variants) in the current user's / session's wishlist
    def _hal_wishlist_product_ids(self):
        if 'product.wishlist' not in request.env:
            return []
        return request.env['product.wishlist'].current().mapped('product_id').ids

    # ---------------- multi company (website) ----------------

    # company selected in the header dropdown; default is the website's own company
    def _hal_company(self):
        companies = request.env['res.company'].sudo().search([])
        selected = companies.filtered(lambda c: c.id == request.session.get(HAL_COMPANY_KEY))[:1]
        return selected or request.website.company_id or companies[:1]

    # vehicles, reviews and config belong to ONE company
    def _hal_own_domain(self):
        return [('company_id', '=', self._hal_company().id)]

    # products: records without a company are shared by all companies
    def _hal_product_domain(self):
        return [('company_id', 'in', [False, self._hal_company().id])]

    @http.route('/hal/company/switch/<int:company_id>', type='http', auth='public',
                website=True, sitemap=False)
    def hal_company_switch(self, company_id, redirect='/', **kw):
        if request.env['res.company'].sudo().browse(company_id).exists():
            request.session[HAL_COMPANY_KEY] = company_id
        # only local paths; a detail page of another company goes back to its list
        if not redirect.startswith('/') or redirect.startswith('//'):
            redirect = '/'
        if redirect.startswith('/vehicle-details/'):
            redirect = '/vehicles'
        elif redirect.startswith('/shop/') and not redirect.startswith('/shop/page/'):
            redirect = '/shop'
        return request.redirect(redirect)

    @http.route(['/'], type='http', auth='public', website=True, sitemap=True)
    def index(self, **kw):
        vehicles = request.env['hal.vehicle'].sudo().search(
            [('is_publish', '=', True)] + self._hal_own_domain())

        theme_config = request.env['hal.theme.config'].sudo().search(
            self._hal_own_domain(), limit=1)
        client_reviews = theme_config.client_review_ids if theme_config else request.env[
            'client.review']
        def chunk(records, size):
            return [records[i:i + size] for i in range(0, len(records), size)]
        review_slides = chunk(client_reviews, 4)

        Category = request.env['product.category'].sudo()
        Product = request.env['product.template'].sudo()

        categories = Category.search([('website_published', '=', True)])
        all_products = Product.search([
            ('is_published', '=', True),
            ('categ_id', 'in', categories.ids),
        ] + self._hal_product_domain())

        products_by_category = {
            categ.id: all_products.filtered(lambda p: p.categ_id.id == categ.id)
            for categ in categories
        }

        blog_posts = request.env['blog.post'].sudo().search(
            [('is_published', '=', True)],
            order='post_date desc',
        )
        blog_cover_urls = {post.id: self._extract_cover_url(post) for post in blog_posts}

        return request.render('tk_hal_website.page_home', {
            'vehicles': vehicles,
            'acc_categories': categories,
            'acc_all_products': all_products,
            'acc_products_by_category': products_by_category,
            'blog_posts': blog_posts,
            'blog_cover_urls': blog_cover_urls,
            'review_slides': review_slides,
            'wishlist_product_ids': self._hal_wishlist_product_ids(),
        })

    @http.route(['/about-us'], type='http', auth='public', website=True, sitemap=True)
    def hal_about(self, **kw):
        return request.render('tk_hal_website.page_about', {})

    @http.route(['/vehicles', '/vehicles/page/<int:page>'], type='http', auth='public',
                website=True, sitemap=True)
    def hal_vehicles(self, page=1, seat_id=None, type_id=None, **kw):
        Vehicle = request.env['hal.vehicle'].sudo()

        def as_list(value):
            if not value:
                return []
            return value if isinstance(value, list) else [value]

        selected_seat_ids = [int(s) for s in as_list(seat_id) if s.isdigit()]
        selected_type_ids = [int(t) for t in as_list(type_id) if t.isdigit()]

        base_domain = [('is_publish', '=', True)] + self._hal_own_domain()
        domain = list(base_domain)

        if selected_seat_ids:
            domain.append(('seat_id', 'in', selected_seat_ids))
        if selected_type_ids:
            domain.append(('vehicle_type_id', 'in', selected_type_ids))

        per_page = 9
        total = Vehicle.search_count(domain)

        # page links keep the active filters
        url_args = {}
        if selected_seat_ids:
            url_args['seat_id'] = selected_seat_ids
        if selected_type_ids:
            url_args['type_id'] = selected_type_ids

        pager = request.website.pager(
            url='/vehicles', url_args=url_args,
            total=total, page=page, step=per_page,
        )
        vehicles = Vehicle.search(domain, limit=per_page, offset=pager['offset'])

        # filter options come from ALL published vehicles, not just the current page
        all_vehicles = Vehicle.search(base_domain)
        seats = all_vehicles.mapped('seat_id').filtered(lambda s: s.name)
        vehicle_types = all_vehicles.mapped('vehicle_type_id').filtered(lambda s: s.name)

        return request.render('tk_hal_website.page_vehicles', {
            'vehicles': vehicles,
            'pager': pager,
            'seats': seats,
            'vehicle_types': vehicle_types,
            'selected_seat_ids': selected_seat_ids,
            'selected_type_ids': selected_type_ids,
        })

    @http.route(['/vehicle-details/<model("hal.vehicle"):vehicle>'],type='http', auth='public', website=True, sitemap=True, )
    def hal_vehicle_details(self, vehicle, **kw):
        if not vehicle.exists() or not vehicle.is_publish:
            return request.not_found()

        # a shared link to another company's vehicle: switch the site to that company
        if vehicle.sudo().company_id:
            request.session[HAL_COMPANY_KEY] = vehicle.sudo().company_id.id

        related_vehicles = request.env['hal.vehicle'].sudo().search([
            ('id', '!=', vehicle.id),
            ('is_publish', '=', True),
        ] + self._hal_own_domain(), limit=3)

        extra_option_products = request.env['product.template'].sudo().search(
            [('is_published', '=', True)] + self._hal_product_domain())


        return request.render('tk_hal_website.page_vehicle_details', {
            'vehicle': vehicle,
            'related_vehicles': related_vehicles,
            'extra_option_products': extra_option_products,
        })

    # ids of the products in the wishlist; the page JS uses it to fill the hearts on load
    @http.route('/hal/wishlist/ids', type='json', auth='public', website=True)
    def hal_wishlist_ids(self, **kw):
        return {'ids': self._hal_wishlist_product_ids()}

    # One route for the heart button: adds the product to Odoo's wishlist,
    # or removes it when it is already there.
    @http.route('/hal/wishlist/toggle', type='json', auth='public', website=True)
    def hal_wishlist_toggle(self, product_id, **kw):
        product = request.env['product.product'].sudo().browse(int(product_id)).exists()
        if not product:
            return {'in_wishlist': False, 'count': 0, 'error': 'Product not found'}

        Wishlist = request.env['product.wishlist']
        # current() only returns wishes of the current user / session
        wishes = Wishlist.current().filtered(lambda w: w.product_id.id == product.id)
        if wishes:
            wishes.sudo().unlink()
            in_wishlist = False
        else:
            # reuse Odoo's own add logic (price, pricelist, user or session)
            from odoo.addons.website_sale_wishlist.controllers.main import WebsiteSaleWishlist
            WebsiteSaleWishlist().add_to_wishlist(product.id)
            in_wishlist = True
        return {'in_wishlist': in_wishlist, 'count': len(Wishlist.current())}

    # ids (variants) of the products already in the current cart
    @http.route('/hal/cart/ids', type='json', auth='public', website=True)
    def hal_cart_ids(self, **kw):
        order = request.cart  # Odoo 19: the current cart, empty when there is none
        print(order.sudo().order_line.mapped('product_id').ids if order else [])
        return {'ids': order.sudo().order_line.mapped('product_id').ids if order else []}

    @http.route('/hal/cart/toggle', type='json', auth='public', website=True)
    def hal_cart_toggle(self, product_id, **kw):
        product = request.env['product.product'].sudo().browse(int(product_id)).exists()
        if not product:
            return {'in_cart': False, 'count': 0, 'error': 'Product not found'}

        order = request.cart
        lines = order.sudo().order_line.filtered(lambda l: l.product_id.id == product.id) if order else None
        if lines:
            # already in the cart: remove it
            lines.unlink()
            return {'in_cart': False, 'count': order.sudo().cart_quantity}

        # not in the cart: add it with Odoo's own add-to-cart logic
        try:
            from odoo.addons.website_sale.controllers.cart import Cart as CartController
        except ImportError:
            from odoo.addons.website_sale.controllers.main import WebsiteSale as CartController
        values = CartController().add_to_cart(product.product_tmpl_id.id, product.id, quantity=1) or {}

        count = values.get('cart_quantity') if isinstance(values, dict) else None
        if count is None:
            order_id = request.session.get('sale_order_id')
            count = request.env['sale.order'].sudo().browse(order_id).exists().cart_quantity if order_id else 0
        return {'in_cart': True, 'count': count}

    @http.route('/accessory-details/<int:product_id>', type='http', auth='public',
                website=True, sitemap=False)
    def hal_accessory_details_legacy(self, product_id, **kw):
        if not request.env['product.template'].sudo().browse(product_id).exists():
            return request.not_found()
        return request.redirect('/shop/%s' % product_id, code=301)

    @http.route(['/financing'], type='http', auth='public', website=True, sitemap=True)
    def hal_financing(self, **kw):
        return request.render('tk_hal_website.page_financing', {})

    @http.route(['/after-sales-support'], type='http', auth='public', website=True, sitemap=True)
    def hal_after_sales_support(self, **kw):
        return request.render('tk_hal_website.page_after_sales_support', {})

    @http.route(['/request-quotation'], type='http', auth='public', website=True, sitemap=True)
    def hal_request_quotation(self, **kw):
        return request.render('tk_hal_website.page_request_quotation', {})

    @http.route(['/contact-us'], type='http', auth='public', website=True, sitemap=True)
    def hal_contact(self, **kw):
        return request.render('tk_hal_website.page_contact', {})

    def _hal_wishlist_product_ids(self):
        Wishlist = request.env['product.wishlist']
        wishes = Wishlist.current()
        return wishes.mapped('product_id').ids

    def _hal_render_accessories(self,page=1, /, sort_by='featured',
                            show='12', category_id=None,
                            availability=None, vehicle_id=None,
                            price_min=None,  price_max=None,
                            q=None, **kw ):
        Product = request.env['product.template'].sudo()
        Category = request.env['product.category'].sudo()
        Vehicle = request.env['hal.vehicle'].sudo()

        # Popular accessories
        popular_accessories = Product.search([('is_popular', '=', True)] + self._hal_product_domain())

        # Helpers
        def as_list(value):
            if not value:
                return []

            return value if isinstance(value, list) else [value]

        def to_float(value, default):
            try:
                return float(value)
            except (TypeError, ValueError):
                return default

         
        # Selected filters
        selected_category_ids = [
            int(c)
            for c in as_list(category_id)
            if str(c).isdigit()
        ]

        selected_vehicle_ids = [
            int(v)
            for v in as_list(vehicle_id)
            if str(v).isdigit()
        ]

        selected_availability = as_list(availability)
        q = (q or '').strip()

        # Price bounds
        all_prices = Product.search([
            ('is_published', '=', True)
        ] + self._hal_product_domain()).mapped('list_price')

        price_min_bound = ( int(math.floor(min(all_prices))) if all_prices  else 0 )
        price_max_bound = ( int(math.ceil(max(all_prices))) if all_prices else 0 )

        if price_max_bound <= price_min_bound:
            price_max_bound = price_min_bound + 1

        sel_min = to_float(
            price_min,
            price_min_bound
        )

        sel_max = to_float(
            price_max,
            price_max_bound
        )

        sel_min = max(
            price_min_bound,
            min(sel_min, price_max_bound)
        )

        sel_max = max(
            price_min_bound,
            min(sel_max, price_max_bound)
        )

        if sel_min > sel_max:
            sel_min, sel_max = sel_max, sel_min

        sel_min = int(sel_min)
        sel_max = int(math.ceil(sel_max))

        price_filtered = (sel_min > price_min_bound or sel_max < price_max_bound)
        # Product domain
        domain = [('is_published', '=', True)] + self._hal_product_domain()

        # Category
        if selected_category_ids:
            domain.append(('categ_id', 'in', selected_category_ids))

        # Vehicle
        if selected_vehicle_ids:
            domain.append(('compatible_vehicle_ids', 'in', selected_vehicle_ids))

        # Price
        if price_filtered:
            domain += [
                ('list_price', '>=', sel_min),
                ('list_price', '<=', sel_max),
            ]

        # Availability
        if len(selected_availability) == 1:

            if selected_availability[0] == 'in_stock':
                domain.append(('qty_available', '>', 0 ))

            elif selected_availability[0] == 'out_of_stock':
                domain.append(( 'qty_available', '<=',  0 ))

        # Search
        if q:
            for term in q.split():
                domain += [
                    '|',
                    '|',
                    ('name', 'ilike', term),
                    ('categ_id.name', 'ilike', term),
                    ('compatible_vehicle_ids.name', 'ilike', term),
                ]

         
        # Sorting
        sort_map = {
            'featured': 'sequence, id',
            'newest': 'create_date desc',
            'price_low': 'list_price asc',
            'price_high': 'list_price desc',
            'top_rated': 'rating desc nulls last, id',
        }

        order = sort_map.get(
            sort_by,
            sort_map['featured']
        )

        # Products per page
        try:
            per_page = int(show)
        except (ValueError, TypeError):
            per_page = 12

        if per_page not in (12, 24, 48):
            per_page = 12

        # Total products
        total = Product.search_count(domain)

        # URL arguments
        url_args = {
            'sort_by': sort_by,
            'show': show,
        }

        if selected_category_ids:
            url_args['category_id'] = selected_category_ids

        if selected_vehicle_ids:
            url_args['vehicle_id'] = selected_vehicle_ids

        if selected_availability:
            url_args['availability'] = selected_availability

        if price_filtered:
            url_args['price_min'] = sel_min
            url_args['price_max'] = sel_max

        if q:
            url_args['q'] = q

        # Pager
        pager = request.website.pager(
            url='/shop',
            url_args=url_args,
            total=total,
            page=page,
            step=per_page,
        )

        # Products
        products = Product.search(domain, order=order, limit=per_page, offset=pager['offset'], )

        # Categories
        categories = Category.search([('website_published', '=', True)])

        category_counts = {
            categ.id: Product.search_count([
                ('is_published', '=', True),
                ('categ_id', '=', categ.id),
            ] + self._hal_product_domain())
            for categ in categories
        }

        # Vehicles
        vehicles = Vehicle.search([('is_publish', '=', True)] + self._hal_own_domain())

        # Active filter chip URL
        def chip_url(cats, vehs, avails, with_price, with_q=True):
            params = [('sort_by', sort_by), ('show', show),]
            if with_q and q:
                params.append(('q', q))
            params += [('category_id', c)for c in cats ]
            params += [('vehicle_id', v) for v in vehs]
            params += [('availability', a)for a in avails ]

            if with_price:
                params += [
                    ('price_min', sel_min),
                    ('price_max', sel_max),
                ]

            query_string = urlencode(params, doseq=True )
            return '/shop?' + query_string

        # Active chips
        active_chips = []

        # Category chips
        for categ in categories.filtered(
                lambda c: c.id in selected_category_ids
        ):
            active_chips.append({
                'label': categ.name,
                'url': chip_url(
                    [ c for c in selected_category_ids if c != categ.id ],
                    selected_vehicle_ids,
                    selected_availability,
                    price_filtered,
                ),
            })

        # Vehicle chips
        for veh in vehicles.filtered(
                lambda v: v.id in selected_vehicle_ids
        ):
            active_chips.append({
                'label': veh.name,
                'url': chip_url(
                    selected_category_ids,
                    [ v for v in selected_vehicle_ids if v != veh.id ],
                    selected_availability,
                    price_filtered,
                ),
            })

        # Availability chips
        for avail in selected_availability:
            active_chips.append({
                'label': ('In Stock' if avail == 'in_stock' else 'Out of Stock'),
                'url': chip_url(
                    selected_category_ids,
                    selected_vehicle_ids,
                    [ a for a in selected_availability if a != avail ],
                    price_filtered,
                ),
            })

        # Price chip
        if price_filtered:
            active_chips.append({
                'label': 'USD {:,} – {:,}'.format(sel_min, sel_max),
                'url': chip_url(
                    selected_category_ids,
                    selected_vehicle_ids,
                    selected_availability,
                    False,
                ),
            })

        # Search chip
        if q:
            active_chips.append({
                'label': 'Search: "%s"' % q,
                'url': chip_url(
                    selected_category_ids,
                    selected_vehicle_ids,
                    selected_availability,
                    price_filtered,
                    with_q=False,
                ),
            })

        # Active filter count
        active_count = (
                len(selected_category_ids)
                + len(selected_vehicle_ids)
                + ( 1 if len(selected_availability) == 1 else 0 )
                + ( 1 if price_filtered else 0 )
                + ( 1 if q else 0 )
        )

        wishlist_product_ids = (
            self._hal_wishlist_product_ids()
        )

        return request.render(
            'website_sale.products',
            {
                'base_url': '/shop',
                'category': request.env['product.public.category'],
                'search': q,
                'products': products,
                'pager': pager,
                'sort_by': sort_by,
                'show': show,
                'total': total,
                'page_start': (pager['offset'] + 1 if total else 0),
                'page_end': min( pager['offset'] + per_page, total),
                'categories': categories,
                'category_counts': category_counts,
                'vehicles': vehicles,
                'popular_accessories': (popular_accessories),
                'selected_category_ids': (selected_category_ids),
                'selected_vehicle_ids': (selected_vehicle_ids),
                'selected_availability': (selected_availability),
                'price_min_bound': (price_min_bound),
                'price_max_bound': (price_max_bound),
                'price_min': sel_min,
                'price_max': sel_max,
                'active_chips': active_chips,
                'active_count': active_count,
                'q': q,
                'wishlist_product_ids': (wishlist_product_ids),
            }
        )

# ============================================================
# /shop override
# ============================================================
class WebsiteSaleHal(WebsiteSale):

    @http.route()
    def shop(self,page=0, category=None,search='', **post ):

        response = super().shop(page=page,category=category,search=search,**post)
        hal_post = dict(post)

        #  search parameter
        q = hal_post.pop('q', None) or search

        # Remove Odoo parameters which  custom filter doesn't use
        for key in (
            'min_price',
            'max_price',
            'ppg',
            'order',
            'tags',
            'attribute_values',
        ):
            hal_post.pop(key, None)

        hal_response = HALWebsite()._hal_render_accessories(page or 1, q=q, **hal_post)

        # Add HAL values to Odoo's existing /shop context
        response.qcontext.update(hal_response.qcontext)
        return response

    # Product page: /shop/<product> now shows the HAL
    # accessory details page instead of Odoo's default one.
    @http.route()
    def product(self, product, category='', search='', **kwargs):
        product_sudo = product.sudo()
        if (not product_sudo.exists()
                or not product_sudo.is_published
                or not product_sudo.can_access_from_current_website()):
            return request.not_found()

        return request.render(
            'tk_hal_website.page_accessory_details',
            {
                'product': product_sudo,
            }
        )
