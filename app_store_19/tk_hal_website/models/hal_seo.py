"""D4: structured data for Google (schema.org JSON-LD in the <head> of the pages).

website.hal_jsonld(main_object) returns the JSON-LD blocks of the page being rendered (views/hal_seo_templates.xml
prints each one in a <script type="application/ld+json">):
  * Organization        every page
  * LocalBusiness       home and contact pages, one per office of the website
  * BreadcrumbList      inner pages: the trail of the page banner (Home › …)
  * Product             accessory pages
  * Car                 vehicle pages
Each kind has a switch in HAL Website › Global › Site Settings › Google (Structured Data). Only what a visitor of
this website can see is described (published records, this website's offices, prices as the page shows them).
"""
import re

from odoo import _, models
from odoo.fields import Domain
from odoo.http import request
from odoo.tools import escape_psql, float_repr
from odoo.tools.json import scriptsafe

from odoo.addons.website.tools import text_from_html

from . import hal_defaults as D
from .hal_office import _hour_label

SCHEMA = 'https://schema.org'
DAY_NAMES = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
SOCIAL_FIELDS = ('social_facebook', 'social_instagram', 'social_twitter', 'social_youtube')   # the footer's links
LOCAL_BUSINESS_PAGES = ('home', 'contact')
MAX_REVIEWS = 5
MAX_TEXT = 1000


def _plain(text, limit=MAX_TEXT):
    """One line of plain text, cut at a word under `limit` characters."""
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) > limit:
        text = text[:limit].rsplit(' ', 1)[0].rstrip(' ,.;:-') + '…'
    return text


def _compact(data):
    """The object without its empty values (None, False, '', [], {}; a number 0 is kept)."""
    return {key: value for key, value in data.items()
            if value is not None and value is not False and value not in ('', [], {})}


class Website(models.Model):
    _inherit = 'website'

    def hal_jsonld(self, main_object=None):
        """The JSON-LD blocks of the page being rendered (script-safe JSON: "<" ">" "&" are escaped, so a text can
        never close the <script> element)."""
        self.ensure_one()
        if not request:
            return []
        site = self.hal_page('global')

        def on(fname):
            return not site or site[fname]

        base = self.get_base_url()
        key, record = self._hal_ld_page(main_object)
        blocks = []
        if on('ld_organization'):
            blocks.append(self._hal_ld_organization(site, base))
        if on('ld_local_business') and key in LOCAL_BUSINESS_PAGES:
            blocks += self._hal_ld_offices(site, base, organization=on('ld_organization'))
        if on('ld_breadcrumbs'):
            blocks.append(self._hal_ld_breadcrumbs(key, record, base))
        if on('ld_products') and key == 'accessory_detail':
            blocks.append(self._hal_ld_product(record, site, base))
        if on('ld_vehicles') and key == 'vehicle_detail':
            blocks.append(self._hal_ld_vehicle(record, base))
        return [scriptsafe.dumps(block, ensure_ascii=False, separators=(',', ':')) for block in blocks if block]

    # ------------------------------------------------------------------ helpers
    def _hal_ld_page(self, main_object):
        """(page key, record) of the page: the HAL page key ('home', 'contact'…), or 'vehicle_detail' /
        'accessory_detail' with the vehicle / accessory when a visitor of this website may see it; else (None, None)."""
        model = getattr(main_object, '_name', None)
        if model == 'hal.page':
            return main_object._hal_key(), main_object
        if model == 'hal.vehicle' and len(main_object) == 1:
            Vehicle = self.env['hal.vehicle']
            visible = Vehicle.search_count(Domain.AND([Vehicle._hal_visible_domain(self),
                                                       [('id', '=', main_object.id)]]))
            return ('vehicle_detail', main_object) if visible else (None, None)
        if model == 'product.template' and len(main_object) == 1:
            visible = self.env['product.template'].search_count(
                Domain.AND([self._hal_product_domain(), [('id', '=', main_object.id)]]))
            return ('accessory_detail', main_object) if visible else (None, None)
        return None, None

    def _hal_ld_url(self, base, path):
        """Absolute address of a page of this website (in the visitor's language)."""
        return base + self.env['ir.http']._url_for(path or '/')

    def _hal_ld_image(self, base, record, field):
        """Absolute address of an image field, served as uploaded (JPEG / PNG) by Odoo's image route."""
        if not record or not record.with_context(bin_size=True)[field]:
            return ''
        return base + self.image_url(record, field)

    def _hal_ld_logo(self, site, base):
        """The header logo (Site Settings › Header), else the HAL logo of the design."""
        return self._hal_ld_image(base, site, 'site_logo') or '%s/tk_hal_website/static/src/images/%s' % (
            base, D.field_default('global', 'site_logo'))

    def _hal_ld_org_name(self, site):
        return site.hal_v('site_company_name') or self.company_id.sudo().name or self.name

    # ------------------------------------------------------------------ Organization
    def _hal_ld_organization(self, site, base):
        head = self.hal_head_office()
        contact = _compact({
            '@type': 'ContactPoint',
            'contactType': 'customer service',
            'telephone': head.phone_ids[:1].number or '' if head else '',
            'email': head.email or '' if head else '',
        })
        name = self._hal_ld_org_name(site)
        short = site.hal_v('site_brand_short')
        return _compact({
            '@context': SCHEMA,
            '@type': 'Organization',
            '@id': base + '/#organization',
            'name': name,
            'alternateName': short if short and short != name else '',
            'url': base + '/',
            'logo': self._hal_ld_logo(site, base),
            'sameAs': [url for url in (self[fname] for fname in SOCIAL_FIELDS)
                       if url and re.match(r'^https?://', url.strip())],
            'contactPoint': [contact] if contact.get('telephone') or contact.get('email') else [],
        })

    # ------------------------------------------------------------------ LocalBusiness (offices)
    def _hal_ld_offices(self, site, base, organization=True):
        business_type = site.hal_v('ld_business_type') or D.field_default('global', 'ld_business_type')
        price_range = (site.ld_price_range or '').strip() if site else ''
        name = self._hal_ld_org_name(site)
        logo = self._hal_ld_logo(site, base)
        blocks = []
        for index, office in enumerate(self.hal_offices(), start=1):
            phones = office.phone_ids.mapped('number')
            point = office.latitude or office.longitude
            title = office.hal_title()
            blocks.append(_compact({
                '@context': SCHEMA,
                '@type': business_type,
                '@id': '%s/#office-%s' % (base, office.id if isinstance(office.id, int) else index),
                'name': '%s — %s' % (name, title) if title else name,
                'url': self._hal_ld_url(base, '/contact-us'),
                'image': logo,
                'telephone': phones[0] if len(phones) == 1 else phones,
                'email': office.email or '',
                'address': self._hal_ld_address(office),
                'geo': {'@type': 'GeoCoordinates', 'latitude': office.latitude,
                        'longitude': office.longitude} if point else {},
                'hasMap': office.directions_url or '',
                'openingHoursSpecification': self._hal_ld_hours(office),
                'priceRange': price_range,
                'parentOrganization': {'@id': base + '/#organization'} if organization else {},
            }))
        return blocks

    def _hal_ld_country(self, text):
        """The country named by a text ("Tanzania", "Kenya"), else an empty record."""
        text = (text or '').strip()
        Country = self.env['res.country'].sudo()
        return Country.search([('name', '=ilike', escape_psql(text))], limit=1) if text else Country

    def _hal_ld_address(self, office):
        """PostalAddress from the office's address lines: the last line "City, Country" gives the town and the
        country, the other lines the street. The country: the one named in the address or by the office (its
        name, e.g. "Kenya"), else the website's country."""
        lines = [line.strip().rstrip(',').strip() for line in office.hal_address_lines()]
        lines = [line for line in lines if line]
        street, locality, country = lines, '', self.env['res.country']
        if lines:
            parts = [part.strip() for part in lines[-1].split(',')]
            country = self._hal_ld_country(parts[-1])
            if country:
                street, locality = lines[:-1], ', '.join(parts[:-1])
        country = country or self._hal_ld_country(office.name) or self.hal_country()
        if not lines and not country:
            return {}
        return _compact({
            '@type': 'PostalAddress',
            'streetAddress': ', '.join(street),
            'addressLocality': locality,
            'addressCountry': country.code or '',
        })

    def _hal_ld_hours(self, office):
        """OpeningHoursSpecification of each opening-hours line whose days are known."""
        specs = []
        for line in office.hours_ids:
            days = line.hal_weekdays()
            if not days:
                continue
            closes = _hour_label(line.hour_to, False)
            specs.append({
                '@type': 'OpeningHoursSpecification',
                'dayOfWeek': [DAY_NAMES[day] for day in days],
                'opens': _hour_label(line.hour_from, False),
                'closes': '23:59' if closes == '24:00' else closes,
            })
        return specs

    # ------------------------------------------------------------------ BreadcrumbList
    def _hal_ld_trail(self, key, record):
        """[(name, path)] after "Home": the trail shown in the banner of the page (views/pages/*.xml)."""
        about, vehicles, accessories = (_('About Us'), '/about-us'), (_('Vehicles'), '/vehicles'), \
            (_('Accessories'), '/accessories')
        if key in ('privacy', 'terms'):
            # D1: legal pages are visible only once switched on
            return [(record.hal_v('legal_title'), D.PAGES[key]['url'])] if record.show_legal_page else []
        if key in ('vehicle_detail', 'accessory_detail'):
            return [vehicles if key == 'vehicle_detail' else accessories, (record.name, record.website_url)]
        return {
            'about': [about],
            'vehicles': [vehicles],
            'vehicle_compare': [vehicles, (_('Compare'), '/vehicles/compare')],
            'accessories': [accessories],
            'accessory_compare': [accessories, (_('Compare'), '/accessories/compare')],
            'financing': [(_('Financing'), '/financing')],
            'after_sales': [about, (_('After-Sales Support'), '/after-sales-support')],
            'quotation': [(_('Request Quotation'), '/request-quotation')],
            'contact': [(_('Contact'), '/contact-us')],
        }.get(key, [])

    def _hal_ld_breadcrumbs(self, key, record, base):
        trail = self._hal_ld_trail(key, record)
        if not trail:
            return {}
        crumbs = [(_('Home'), '/')] + trail
        return {
            '@context': SCHEMA,
            '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': position, 'name': name,
                                 'item': self._hal_ld_url(base, path)}
                                for position, (name, path) in enumerate(crumbs, start=1)],
        }

    # ------------------------------------------------------------------ Product (accessories)
    def _hal_ld_product(self, product, site, base):
        product_sudo = product.sudo()
        images = [self._hal_ld_image(base, product, 'image_1920')] + [
            self._hal_ld_image(base, image, 'image_1920') for image in product.product_template_image_ids]
        description = product.description_sale or text_from_html(product.description_ecommerce or '')
        data = {
            '@context': SCHEMA,
            '@type': 'Product',
            'name': product.name,
            'url': self._hal_ld_url(base, product.website_url),
            'image': [image for image in images if image],
            'description': _plain(description),
            'sku': product_sudo.default_code or '',
            'brand': {'@type': 'Brand', 'name': site.hal_v('ld_brand') or D.field_default('global', 'ld_brand')},
            'offers': self._hal_ld_offer(product, base),
        }
        # the stars shown under the name (and the reviews of the Reviews tab) - published reviews only
        if product_sudo.hal_review_enabled and product_sudo.hal_rating_count:
            data['aggregateRating'] = {
                '@type': 'AggregateRating',
                'ratingValue': round(product_sudo.hal_rating_avg, 1),
                'reviewCount': product_sudo.hal_rating_count,
                'bestRating': 5,
                'worstRating': 1,
            }
            page = self.hal_page('accessory_detail')
            if not page or page.show_ad_reviews:
                data['review'] = [{
                    '@type': 'Review',
                    'author': {'@type': 'Person', 'name': review.author_name},
                    'datePublished': review.date.date().isoformat(),
                    'reviewBody': _plain(review.comment),
                    'reviewRating': {'@type': 'Rating', 'ratingValue': review.rating, 'bestRating': 5,
                                     'worstRating': 1},
                } for review in product.hal_reviews_shown()[:MAX_REVIEWS]]
        return _compact(data)

    def _hal_ld_offer(self, product, base):
        """The price as the page shows it (price list and taxes of the visitor; Google reads the page as a visitor
        without account), the availability in the website's warehouse; none when the page shows no price."""
        price = product._get_sales_prices(self).get(product.id, {}).get('price_reduce', 0.0)
        if not price and self.prevent_zero_price_sale:
            return {}
        currency = self.currency_id
        in_stock = product._hal_is_in_stock(self)
        return {
            '@type': 'Offer',
            'url': self._hal_ld_url(base, product.website_url),
            'price': float_repr(currency.round(price), currency.decimal_places),
            'priceCurrency': currency.name,
            'availability': '%s/%s' % (SCHEMA, 'InStock' if in_stock else 'OutOfStock'),
        }

    # ------------------------------------------------------------------ Car (vehicles)
    def _hal_ld_vehicle(self, vehicle, base):
        images = [self._hal_ld_image(base, image, 'image') for image in vehicle.gallery_image_ids] \
            or [self._hal_ld_image(base, vehicle, 'image_1920')]
        chassis = vehicle.chassis_ids
        make = next((c.make.strip() for c in chassis if c.make and c.make.strip()), '')
        models_ = list(dict.fromkeys(c.hal_model_name() for c in chassis if c.hal_model_name()))
        seats = vehicle.seats
        if not seats and vehicle.seat_id:
            number = re.match(r'\s*(\d+)', vehicle.seat_id.name or '')
            seats = int(number.group(1)) if number else 0
        url = self._hal_ld_url(base, vehicle.website_url)
        offer = {}
        if vehicle.show_price and vehicle.price:   # the page shows the price (else "On request")
            currency = vehicle.currency_id
            offer = {'@type': 'Offer', 'url': url, 'priceCurrency': currency.name,
                     'price': float_repr(currency.round(vehicle.price), currency.decimal_places)}
        return _compact({
            '@context': SCHEMA,
            '@type': 'Car',
            'name': vehicle.name,
            'url': url,
            'image': [image for image in images if image],
            'description': _plain(vehicle.description or vehicle.home_description),
            'brand': {'@type': 'Brand', 'name': make} if make else {},
            'model': ' / '.join(models_),
            'bodyType': vehicle.vehicle_type_id.name or '',
            'seatingCapacity': seats or None,
            'offers': offer,
        })

