# -*- coding: utf-8 -*-
from types import SimpleNamespace
from urllib.parse import urlencode, urlsplit

from werkzeug.exceptions import NotFound

from odoo import http
from odoo.fields import Domain
from odoo.http import request

from odoo.addons.tk_hal_website.models import hal_defaults as D
from odoo.addons.tk_hal_website.models.website import REGION_PATHS
from odoo.addons.website.controllers.main import Website


def _published_vehicle_domain():
    """Vehicles of the current website (CR7: each country site has its own)."""
    return request.env['hal.vehicle']._hal_visible_domain(request.website)


def _int_list(key, args=None):
    """All integer values of a repeated query-string key (?key=1&key=2)."""
    args = request.httprequest.args if args is None else args
    return [int(v) for v in args.getlist(key) if v.isdigit()]


def _can_preview_unpublished():
    return request.env.user.has_group('tk_hal_website.group_hal_website_editor')


def _vehicle_from_slug(slug):
    """The vehicle of a "/vehicles/<name>-<id>" URL, or 404 (never 403, and without revealing
    the name) for a vehicle the visitor may not see. Resolved here rather than by the model
    converter, which reads the record (403) before the controller can decide."""
    vehicle_id = request.env['ir.http']._unslug(slug)[1]
    vehicle_sudo = request.env['hal.vehicle'].sudo().browse(vehicle_id or 0).exists()
    if not vehicle_sudo or not vehicle_sudo.active:
        raise NotFound()
    if not vehicle_sudo.is_published and not _can_preview_unpublished():
        raise NotFound()
    if vehicle_sudo.website_id and vehicle_sudo.website_id != request.website:
        raise NotFound()                    # a vehicle of another country's website
    return request.env['hal.vehicle'].browse(vehicle_sudo.id)


def _sitemap_vehicles(env, rule, qs):
    Vehicle = env['hal.vehicle']
    for vehicle in Vehicle.search(Vehicle._hal_visible_domain(env['website'].get_current_website())):
        if not qs or qs.lower() in vehicle.website_url:
            yield {'loc': vehicle.website_url}


def _sitemap_legal(key):
    """D1: a legal page is in the sitemap only while it is shown on the website."""
    def sitemap(env, rule, qs):
        url = D.PAGES[key]['url']
        if env['website'].get_current_website().hal_page(key).show_legal_page and (not qs or qs.lower() in url):
            yield {'loc': url}
    return sitemap


def _pdf_download(record_sudo, field, name):
    """A brochure (PDF checked on upload) as a download."""
    filename = name if name.lower().endswith('.pdf') else '%s.pdf' % name
    stream = request.env['ir.binary']._get_stream_from(record_sudo, field, filename=filename,
                                                        mimetype='application/pdf')
    # shared caches only for what anyone may download (not an editor's preview of an unpublished vehicle)
    stream.public = record_sudo._name != 'hal.vehicle' or record_sudo.is_published
    return stream.get_response(as_attachment=True)


class HALWebsite(Website):

    @http.route(['/'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def index(self, **kw):
        # every home section reads its content from HAL Website > Home (see views/pages/home.xml)
        return request.render('tk_hal_website.page_home', {
            'main_object': request.website.hal_page('home'),
        })

    @http.route(['/about-us'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def hal_about(self, **kw):
        return request.render('tk_hal_website.page_about', {
            'main_object': request.website.hal_page('about'),
        })

    # ------------------------------------------------------------------ vehicles
    @http.route(['/vehicles', '/vehicles/page/<int:page>'], type='http', auth='public',
                website=True, sitemap=True, methods=['GET'])
    def hal_vehicles(self, page=1, **kw):
        website = request.website
        hal_page = website.hal_page('vehicles')
        Vehicle = request.env['hal.vehicle']
        selected = {key: _int_list(key) for key in ('seat_id', 'type_id', 'chassis_id')}
        domain = _published_vehicle_domain()
        if selected['seat_id']:
            domain.append(('seat_id', 'in', selected['seat_id']))
        if selected['type_id']:
            domain.append(('vehicle_type_id', 'in', selected['type_id']))
        if selected['chassis_id']:
            domain.append(('chassis_ids', 'in', selected['chassis_id']))

        per_page = hal_page.veh_page_size or 9
        pager = website.pager(url='/vehicles', url_args={k: v for k, v in selected.items() if v},
                              total=Vehicle.search_count(domain), page=page, step=per_page, scope=5)
        vehicles = Vehicle.search(domain, limit=per_page, offset=pager['offset'])
        if Vehicle.search_count(_published_vehicle_domain(), limit=1):
            cards = [SimpleNamespace(name=v.name, url=v.website_url, image=v.hal_card_image(),
                                     text=v.home_description or '') for v in vehicles]
        else:
            # nothing published yet: the cards of the design
            cards = website.hal_vehicle_list_defaults()
            pager = None
        options = website.hal_vehicle_filters()
        return request.render('tk_hal_website.page_vehicles', {
            'main_object': hal_page,
            'hal_cards': cards,
            'pager': pager,
            'hal_filter_groups': [
                {'key': 'seat_id', 'title': 'veh_filter_seat_title', 'options': options['seats'],
                 'selected': selected['seat_id']},
                {'key': 'type_id', 'title': 'veh_filter_type_title', 'options': options['types'],
                 'selected': selected['type_id']},
                {'key': 'chassis_id', 'title': 'veh_filter_chassis_title', 'options': options['chassis'],
                 'selected': selected['chassis_id']},
            ],
        })

    @http.route(['/vehicles/<string:vehicle_slug>'], type='http', auth='public', website=True,
                sitemap=_sitemap_vehicles, methods=['GET'])
    def hal_vehicle_details(self, vehicle_slug, **kw):
        vehicle = _vehicle_from_slug(vehicle_slug)
        if vehicle_slug != request.env['ir.http']._slug(vehicle):
            return request.redirect(vehicle.website_url, code=301)   # renamed vehicle / bare id
        return request.render('tk_hal_website.page_vehicle_details', {
            'vehicle': vehicle,
            'main_object': vehicle,
        })

    @http.route(['/vehicle-details/<string:vehicle_slug>'], type='http', auth='public',
                website=True, sitemap=False, methods=['GET'])
    def hal_vehicle_details_legacy(self, vehicle_slug, **kw):
        """Former detail URL (kept for old links and search engines)."""
        return request.redirect(_vehicle_from_slug(vehicle_slug).website_url, code=301)

    @http.route(['/vehicles/<string:vehicle_slug>/brochure'], type='http', auth='public',
                website=True, sitemap=False, methods=['GET'])
    def hal_vehicle_brochure(self, vehicle_slug, **kw):
        vehicle_sudo = _vehicle_from_slug(vehicle_slug).sudo()
        if not vehicle_sudo.with_context(bin_size=True).brochure:
            return request.redirect('/vehicles/brochure')
        return _pdf_download(vehicle_sudo, 'brochure', vehicle_sudo.brochure_filename or vehicle_sudo.name)

    @http.route(['/vehicles/brochure'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def hal_vehicles_brochure(self, **kw):
        page = request.website.hal_page('vehicles').sudo()
        if not page or not page.with_context(bin_size=True).veh_brochure:
            raise NotFound()
        return _pdf_download(page, 'veh_brochure', page.veh_brochure_filename or 'HAL Vehicles')

    @http.route(['/vehicles/compare'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def hal_vehicles_compare(self, **kw):
        Vehicle = request.env['hal.vehicle']
        available = Vehicle.search(_published_vehicle_domain())
        if 'v' in request.httprequest.args:
            ids = list(dict.fromkeys(i for i in _int_list('v') if i in available.ids))[:3]
        else:
            ids = available[:3].ids           # first visit: the first vehicles of the range
        chosen = Vehicle.browse(ids)
        remove_urls = {}
        for vehicle in chosen:
            others = [('v', other.id) for other in chosen if other != vehicle] or [('v', '')]
            remove_urls[vehicle.id] = '/vehicles/compare?%s' % urlencode(others)
        return request.render('tk_hal_website.page_vehicle_compare', {
            'main_object': request.website.hal_page('vehicle_compare'),
            'hal_available': available,
            'hal_chosen': chosen,
            'hal_slots': [chosen[i] if i < len(chosen) else Vehicle for i in range(3)],
            'hal_sections': chosen._hal_compare_sections() if chosen else [],
            'hal_remove_urls': remove_urls,
        })

    @http.route(['/financing'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def hal_financing(self, **kw):
        return request.render('tk_hal_website.page_financing', {
            'main_object': request.website.hal_page('financing'),
        })

    @http.route(['/after-sales-support'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def hal_after_sales_support(self, **kw):
        return request.render('tk_hal_website.page_after_sales_support', {
            'main_object': request.website.hal_page('after_sales'),
        })

    @http.route('/hal/region/<int:website_id>', type='http', auth='public', website=True, methods=['GET'],
                sitemap=False)
    def hal_region(self, website_id, path='/', **kw):
        """Country switcher (CR7): the same page on the other country's website - on its own address
        when it has one, else on this address for this visitor (session)."""
        target = request.env['website'].sudo().browse(website_id).exists()
        if not target or target not in request.website.hal_regions():
            raise NotFound()
        path = path if path in REGION_PATHS else '/'
        if target.domain:
            base = target.get_base_url()
            if urlsplit(base).netloc != request.httprequest.host:
                request.session.pop('force_website_id', None)
                return request.redirect(base + path, local=False)
        request.website._force_website(target.id)
        return request.redirect(path)

    @http.route(['/privacy-policy'], type='http', auth='public', website=True, sitemap=_sitemap_legal('privacy'),
                methods=['GET'])
    def hal_privacy_policy(self, **kw):
        return self._hal_legal_page('privacy')

    @http.route(['/terms-of-service'], type='http', auth='public', website=True, sitemap=_sitemap_legal('terms'),
                methods=['GET'])
    def hal_terms_of_service(self, **kw):
        return self._hal_legal_page('terms')

    @staticmethod
    def _hal_legal_page(key):
        """D1: privacy policy / terms of service of the website. Hidden page: "page not found" for visitors, a
        preview for the website editors (to check the text before switching it on)."""
        page = request.website.hal_page(key)
        if not page.show_legal_page and not _can_preview_unpublished():
            raise NotFound()
        return request.render('tk_hal_website.page_legal', {
            'main_object': page,
            'hal_legal_key': key,
        })

    @http.route(['/request-quotation'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def hal_request_quotation(self, **kw):
        return request.render('tk_hal_website.page_request_quotation', {
            'main_object': request.website.hal_page('quotation'),
            'hal_prefill': self._hal_quotation_prefill(),
        })

    @staticmethod
    def _hal_quotation_prefill(args=None):
        """Answers already known when the visitor comes from a vehicle (?vehicle=ID&option=...)
        or an accessory (?product=ID): only published records.
        `args`: the query of a quote link (WhatsApp enquiry, CR9), default: the current request's."""
        env, website = request.env, request.website
        args = request.httprequest.args if args is None else args
        vehicle_ids, product_ids = _int_list('vehicle', args)[:1], _int_list('product', args)[:5]
        options = args.getlist('option')[:20]
        vehicle = env['hal.vehicle'].search(Domain.AND([[('id', 'in', vehicle_ids)], _published_vehicle_domain()]),
                                            limit=1)
        option_ids = [int(v) for v in options if v.isdigit()]
        products = env['product.template'].search(Domain.AND([
            website._hal_product_domain(), [('id', 'in', option_ids + product_ids)]])) if option_ids or product_ids \
            else env['product.template']
        prefill = {'interests': set(), 'products': products}
        lines = []
        if vehicle:
            prefill.update({'vehicle': vehicle, 'vehicle-model': vehicle.name})
            prefill['interests'].add('conversion')
            lines.append(env._('Vehicle: %s', vehicle.name))
        names = products.mapped('name')
        if names:
            prefill['interests'].add('accessories')
            label = env._('Extra options: %s') if vehicle else env._('Accessories: %s')
            lines.append(label % ', '.join(names))
        if lines:
            prefill['details'] = '\n'.join(lines)
        # short name of what is asked for (WhatsApp message): "LC 7SX + Dometic CFX3 46L"
        prefill['item'] = ' + '.join(filter(None, [vehicle.name if vehicle else '', ', '.join(names)]))
        return prefill

    @http.route(['/contact-us'], type='http', auth='public', website=True, sitemap=True, methods=['GET'])
    def hal_contact(self, **kw):
        return request.render('tk_hal_website.page_contact', {
            'main_object': request.website.hal_page('contact'),
        })
