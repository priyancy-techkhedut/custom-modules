import re
from urllib.parse import quote_plus

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from . import hal_defaults as D

# Machine weekdays of the opening hours (0 = Monday, like Python and resource.calendar): Google's opening hours
# (structured data) and the showroom booking use them; the "Days" text stays what visitors read.
WEEKDAYS = [('0', 'Monday'), ('1', 'Tuesday'), ('2', 'Wednesday'), ('3', 'Thursday'), ('4', 'Friday'),
            ('5', 'Saturday'), ('6', 'Sunday')]
_DAY_WORDS = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}


def _hour_label(value, twelve):
    hours = int(value)
    minutes = int(round((value - hours) * 60))
    if not twelve:
        return '%02d:%02d' % (hours, minutes)
    suffix = 'AM' if hours < 12 else 'PM'
    return '%02d:%02d %s' % ((hours % 12) or 12, minutes, suffix)


class HalOffice(models.Model):
    """An office / workshop of HAL (footer contacts, mobile menu, contact page)."""
    _name = 'hal.office'
    _description = 'HAL Office'
    _order = 'sequence, id'

    name = fields.Char(string='Country / Office', required=True, translate=True, help='e.g. Tanzania')
    website_id = fields.Many2one('website', string='Website', ondelete='cascade', index=True,
                                 help='Leave empty to show the office on every website.')
    company_id = fields.Many2one(related='website_id.company_id', store=True, index=True, string='Company')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    is_head_office = fields.Boolean(string='Head Office',
                                    help='Its hours, phone and map are used in the footer and the mobile menu.')
    city_label = fields.Char(string='Contact Page Title', translate=True,
                             help='Title of the office on the contact page and in the forms, e.g. Arusha, Tanzania.')
    address = fields.Text(string='Address', translate=True, help='One line per line of the address.')
    address_inline = fields.Char(string='Address (one line)', translate=True,
                                 help='Shown in the mobile menu.')
    phone_ids = fields.One2many('hal.office.phone', 'office_id', string='Phone Numbers')
    email = fields.Char(string='Email')
    hours_ids = fields.One2many('hal.office.hours', 'office_id', string='Opening Hours')
    latitude = fields.Float(string='Latitude', digits=(10, 7))
    longitude = fields.Float(string='Longitude', digits=(10, 7))
    map_zoom = fields.Integer(string='Map Zoom', default=16)
    map_title = fields.Char(string='Map Title', translate=True)
    map_query = fields.Char(string='Map Search Text',
                            help='Without coordinates, the map and "Get Directions" use this place (else the one-line '
                                 'address). Coordinates are more precise: in Google Maps, right-click the office, '
                                 'click the numbers shown first (latitude, longitude) and copy them here.')
    map_embed_url = fields.Char(compute='_compute_map_urls')
    directions_url = fields.Char(compute='_compute_map_urls')

    @api.depends('latitude', 'longitude', 'map_zoom', 'map_query', 'address_inline')
    def _compute_map_urls(self):
        for office in self:
            place = office.map_query or office.address_inline
            if office.latitude or office.longitude:
                point = '%s,%s' % (office._coord(office.latitude), office._coord(office.longitude))
                office.map_embed_url = 'https://maps.google.com/maps?q=%s&z=%s&hl=en&output=embed' % (
                    point, office.map_zoom or 16)
                office.directions_url = 'https://www.google.com/maps/dir/?api=1&destination=%s' % point
            elif place:
                # CR35: directions to the place too (it was a map search: no route, unlike the offices with coordinates)
                office.map_embed_url = 'https://maps.google.com/maps?q=%s&z=%s&hl=en&output=embed' % (
                    quote_plus(place), office.map_zoom or 16)
                office.directions_url = 'https://www.google.com/maps/dir/?api=1&destination=%s' % quote_plus(place)
            else:
                office.map_embed_url = office.directions_url = False

    @staticmethod
    def _coord(value):
        return ('%.7f' % value).rstrip('0').rstrip('.')

    @api.constrains('email')
    def _check_email(self):
        for office in self:
            if office.email and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', office.email):
                raise ValidationError(_('"%s" is not a valid email address.', office.email))

    @api.constrains('latitude', 'longitude', 'map_zoom')
    def _check_map(self):
        for office in self:
            if not (-90 <= office.latitude <= 90 and -180 <= office.longitude <= 180):
                raise ValidationError(_('Latitude must be between -90 and 90 and longitude between -180 and 180.'))
            if office.map_zoom and not 1 <= office.map_zoom <= 21:
                raise ValidationError(_('The map zoom must be between 1 and 21.'))

    def hal_title(self):
        """Contact page title of the office (the design's when empty, else the office name)."""
        default = next((spec.get('city_label') for spec in D.OFFICE_DEFAULTS if spec['name'] == self.name), None)
        return self.city_label or default or self.name

    def hal_map_embed(self, zoom=None):
        """Map address of the office at another zoom (the contact page map is wider than the footer's)."""
        url = self.map_embed_url or ''
        return re.sub(r'&z=\d+&', '&z=%d&' % int(zoom), url) if url and zoom else url

    def hal_address_lines(self, strip_commas=False):
        """Address lines; the contact page shows them without a comma at the line end."""
        lines = (self.address or '').split('\n')
        return [line.rstrip().rstrip(',') for line in lines] if strip_commas else lines

    # ------------------------------------------------------------------ defaults
    @api.model
    def _hal_default_vals(self, spec, website):
        vals = {key: spec[key] for key in ('name', 'city_label', 'is_head_office', 'address', 'address_inline', 'email',
                                           'latitude', 'longitude', 'map_zoom', 'map_title', 'map_query')
                if key in spec}
        vals['website_id'] = website.id
        vals['phone_ids'] = [(0, 0, {'number': number, 'sequence': (i + 1) * 10})
                             for i, number in enumerate(spec.get('phones', []))]
        vals['hours_ids'] = [(0, 0, {'days': days, 'days_short': short, 'hour_from': start, 'hour_to': end,
                                     'sequence': (i + 1) * 10})
                             for i, (days, short, start, end) in enumerate(spec.get('hours', []))]
        for _cmd, _id, line in vals['hours_ids']:
            days = self.env['hal.office.hours'].new({'days': line['days']}).hal_weekdays()
            if days:
                line.update(weekday_from=str(days[0]), weekday_to=str(days[-1]))
        return vals

    @api.model
    def _hal_ensure_offices(self, website):
        if not self.sudo().with_context(active_test=False).search_count(['|', ('website_id', '=', website.id),
                                                                          ('website_id', '=', False)]):
            self.sudo().create([self._hal_default_vals(spec, website) for spec in D.OFFICE_DEFAULTS])

    @api.model
    def _hal_for_website(self, website):
        """Offices of a website; the default offices when none is configured."""
        offices = self.search(['|', ('website_id', '=', website.id), ('website_id', '=', False)])
        if offices:
            return offices
        return self.new_default_offices()

    @api.model
    def new_default_offices(self):
        """In-memory offices built from the default content (never saved)."""
        website = self.env['website'].get_current_website()
        records = self.browse()
        for spec in D.OFFICE_DEFAULTS:
            vals = self._hal_default_vals(spec, website)
            records |= self.new(vals)
        return records

    @api.model
    def _hal_head_office(self, website):
        offices = self._hal_for_website(website)
        return offices.filtered('is_head_office')[:1] or offices[:1]


class HalOfficePhone(models.Model):
    _name = 'hal.office.phone'
    _description = 'HAL Office Phone'
    _order = 'sequence, id'

    office_id = fields.Many2one('hal.office', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    number = fields.Char(string='Phone', required=True, help='As displayed, e.g. +255 756 888 864')
    tel = fields.Char(compute='_compute_tel', string='Link')

    @api.depends('number')
    def _compute_tel(self):
        for phone in self:
            phone.tel = 'tel:' + re.sub(r'[^\d+]', '', phone.number or '')


class HalOfficeHours(models.Model):
    _name = 'hal.office.hours'
    _description = 'HAL Office Opening Hours'
    _order = 'sequence, id'

    office_id = fields.Many2one('hal.office', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    days = fields.Char(string='Days', required=True, translate=True, help='e.g. Monday – Friday')
    days_short = fields.Char(string='Days (short)', translate=True, help='e.g. Mon – Fri')
    hour_from = fields.Float(string='From', required=True)
    hour_to = fields.Float(string='To', required=True)
    weekday_from = fields.Selection(WEEKDAYS, string='First Day',
                                    help='The days of this line for Google and the showroom booking. Empty: read '
                                         'from the "Days" text when it names English days (e.g. Monday – Friday).')
    weekday_to = fields.Selection(WEEKDAYS, string='Last Day', help='Empty: the first day only.')

    @api.constrains('hour_from', 'hour_to')
    def _check_hours(self):
        for line in self:
            if not (0 <= line.hour_from < line.hour_to <= 24):
                raise ValidationError(_('Opening hours must be between 00:00 and 24:00, the end after the start.'))

    def hal_weekdays(self):
        """Weekdays of the line (0 = Monday): the First / Last Day fields, else the English day names of the
        "Days" text ("Monday – Friday", "Mon – Fri", "Saturday"); [] when unknown."""
        self.ensure_one()
        if self.weekday_from:
            first = int(self.weekday_from)
            last = int(self.weekday_to) if self.weekday_to else first
        else:
            found = [_DAY_WORDS[word[:3]] for word in re.findall(r'[a-z]+', (self.with_context(lang='en_US').days
                                                                            or '').lower()) if word[:3] in _DAY_WORDS]
            if not found:
                return []
            first, last = found[0], found[-1]
        return [(first + i) % 7 for i in range(((last - first) % 7) + 1)]

    def hal_hours_12(self):
        return '%s – %s' % (_hour_label(self.hour_from, True), _hour_label(self.hour_to, True))

    def hal_hours_24(self):
        return '%s – %s' % (_hour_label(self.hour_from, False), _hour_label(self.hour_to, False))
