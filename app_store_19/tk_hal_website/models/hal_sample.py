"""The HAL design as real, published records, ready to be edited (change request CR6).

- every page section of every website: the design's texts, pictures and item lists;
- the vehicles of the design (the LC 7SX with every detail: gallery, key figures, specifications,
  features, extra options, similar vehicles; the others with their card);
- the accessories of the design (the Bullbar with every detail; the shop, home and option items);
- the four blog posts of the home page.

Runs on install (data/hal_sample_data.xml) and from HAL Website > Configuration > Load Design Content.
It never overwrites: a record that already exists (its xml id, else the same name) only gets its empty
fields and empty lists filled; sample records are published so the site shows them.
"""
import base64
from datetime import datetime

from odoo import api, models
from odoo.tools import file_open, is_html_empty

from . import hal_defaults as D

MODULE = 'tk_hal_website'

# xml id, name, card picture, seats, type, chassis, "Show on Home"
SAMPLE_VEHICLES = [
    ('lc_7sx', 'LC 7SX', 'hal/vehicle-lc-7sx.jpg', 'vehicle_seats_7', 'vehicle_type_popup', ['vehicle_chassis_lc79'], True),
    ('lc_5_sxl', 'LC 5 SXL', 'hal/vehicle-lc-5-sxl.jpg', 'vehicle_seats_5', 'vehicle_type_popup', ['vehicle_chassis_lc76'], True),
    ('lc_opg_phantom_6', 'LC OPG Phantom 6', 'hal/vehicle-lc-opg-phantom-6.jpg', 'vehicle_seats_custom', 'vehicle_type_ogv',
     ['vehicle_chassis_lc79'], True),
    ('lc_double_cabin', 'LC Double Cabin with Canopy', 'hal/vehicle-lc-double-cabin-canopy.jpg', 'vehicle_seats_5',
     'vehicle_type_photo', ['vehicle_chassis_lc79'], False),
    ('lc_200_6_wheeler', 'HAL - LC 200 6 Wheeler', 'hal/vehicle-lc-200-6-wheeler.jpg', 'vehicle_seats_custom',
     'vehicle_type_ogv', [], False),
    ('landrover_7sx', 'Landrover 7SX', 'hal/vehicle-landrover-7sx.jpg', 'vehicle_seats_7', 'vehicle_type_popup', [], False),
]
SAMPLE_SIMILAR = ['lc_5_sxl', 'landrover_7sx', 'lc_double_cabin']       # "Similar Vehicles" of the LC 7SX
SAMPLE_OPTIONS = ['sliding_seat', 'fridge', 'jerry', 'winch']           # "Extra Options" of the LC 7SX

# xml id, name, picture, eCommerce categories, "Featured on Home", picture fills the card
SAMPLE_PRODUCTS = [
    ('jack', 'High Lift Jack', 'hal/acc-high-lift-jack.jpg', ['performance', 'exterior'], True, False),
    ('shock', 'Front Shockup Absober', 'hal/acc-front-shockup-absober.jpg', ['performance', 'exterior'], True, False),
    ('winch', 'Electric Winch', 'hal/acc-electric-winch.jpg', ['performance', 'exterior', 'safety'], True, False),
    ('seat', 'Seat', 'hal/acc-seat.jpg', ['interior'], True, False),
    ('fridge', 'Dometic CFX3 46L', 'hal/acc-dometic-cfx3-46l.jpg', ['camping', 'interior'], True, False),
    ('jerry', 'Life Saver Jerrycan', 'hal/acc-life-saver-jerrycan.jpg', ['camping', 'safety'], True, False),
    ('coil', 'Coil Spring', 'hal/acc-coil-spring.jpg', ['performance', 'exterior'], True, False),
    ('bull', 'Bullbar', 'hal/acc-bullbar.jpg', ['exterior', 'safety'], True, False),
    ('sliding_seat', 'Upgrade to Recycling Sliding Seat', 'hal/acc-seat.jpg', ['interior'], False, False),
    ('popup_roof', 'Pop-up Roof', 'hal/related-roof-1.jpg', ['exterior'], False, True),
    ('roof_rack', 'Roof Rack', 'hal/related-roof-2.jpg', ['exterior'], False, True),
    ('susp_coil', 'Suspension Coil', 'hal/related-suspension.jpg', ['performance'], False, True),
]
SAMPLE_RELATED = ['popup_roof', 'roof_rack', 'susp_coil']              # "You May Also Like" of the Bullbar


def _image(path):
    with file_open('tk_hal_website/static/src/images/' + path, 'rb', filter_ext=('.jpg', '.jpeg', '.png')) as fh:
        return base64.b64encode(fh.read())


def _is_empty(record, fname):
    field = record._fields[fname]
    value = record[fname]
    if field.type == 'html':
        return is_html_empty(value)
    if field.type in ('integer', 'float', 'monetary'):
        return not value
    if field.type == 'boolean':
        return False            # booleans are never "empty": their current choice is kept
    return not value


class HalSampleContent(models.AbstractModel):
    _name = 'hal.sample.content'
    _description = 'HAL design content as records'

    # ------------------------------------------------------------------ entry points
    @api.model
    def _hal_load(self):
        """Install hook and backend button: fill every website's pages, then the catalogue."""
        env = self.sudo().env
        env['hal.page']._hal_ensure_pages()
        env['hal.page'].search([])._hal_fill_empty()
        vehicles = self._hal_load_vehicles()
        products = self._hal_load_products(vehicles)
        self._hal_link_vehicles(vehicles, products)
        self._hal_load_posts()
        return True

    @api.model
    def action_hal_load_design_content(self):
        self._hal_load()
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {'title': self.env._('Design content loaded'), 'type': 'success', 'sticky': False,
                       'message': self.env._('Empty sections, the design vehicles, accessories and blog posts were '
                                             'filled in. Nothing you had entered was changed.'),
                       'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'}},
        }

    # ------------------------------------------------------------------ helpers
    def _hal_record(self, model, xml_name, name, vals, first=None):
        """The sample record `xml_name`, with its empty fields filled. It is created, or an active
        record of the same name is adopted; `first` values (published, home flags) are applied only
        then, so a sample that was unpublished or archived later stays so."""
        env = self.sudo().env
        record = env.ref('%s.%s' % (MODULE, xml_name), raise_if_not_found=False)
        adopted = False
        if not record or not record.exists():
            domain = [('name', '=', name)]
            if model in ('hal.vehicle', 'product.template'):
                # with country websites (CR7) the samples are the default country's: never adopt a copy
                # made for another country
                default = env['website'].hal_regions()[:1] or env['website'].get_current_website()
                domain.append(('website_id', 'in', [False, default.id]))
            record = env[model].search(domain, order='id', limit=1)
            adopted = bool(record)
            if not record:
                record = env[model].create({**vals, **(first or {})})
            env['ir.model.data'].search([('module', '=', MODULE), ('name', '=', xml_name)]).unlink()
            env['ir.model.data'].create({'module': MODULE, 'name': xml_name, 'model': model,
                                         'res_id': record.id, 'noupdate': True})
            if not adopted:
                return record
        todo = {fname: value for fname, value in vals.items() if _is_empty(record, fname)}
        if adopted:
            todo.update(first or {})
        if todo:
            record.write(todo)
        return record

    def _ref(self, xml_name):
        return self.sudo().env.ref('%s.%s' % (MODULE, xml_name))

    # ------------------------------------------------------------------ vehicles
    def _hal_load_vehicles(self):
        vehicles = {}
        for seq, (key, name, image, seat, vtype, chassis, home) in enumerate(SAMPLE_VEHICLES):
            vals = {
                'name': name, 'sequence': (seq + 1) * 10, 'image_1920': _image(image),
                'home_description': D.VEHICLE_SAMPLE['home_description'],
                'seat_id': self._ref(seat).id, 'vehicle_type_id': self._ref(vtype).id,
                'chassis_ids': [(6, 0, [self._ref(c).id for c in chassis])],
            }
            first = {'is_published': True}
            if home:
                first['show_on_home'] = True
            vehicles[key] = self._hal_record('hal.vehicle', 'sample_vehicle_%s' % key, name, vals, first)
        self._hal_detail_lc_7sx(vehicles['lc_7sx'])
        return vehicles

    def _hal_detail_lc_7sx(self, vehicle):
        """Every block of the vehicle page, from the design (the same content the page shows as sample)."""
        groups = {name: self._ref(key) for name, key in (('Comfort', 'vehicle_feature_group_comfort'),
                                                          ('Safari Equipment', 'vehicle_feature_group_equipment'),
                                                          ('Durability', 'vehicle_feature_group_durability'))}
        sample = D.VEHICLE_SAMPLE
        vals = {key: sample[key] for key in (
            'eyebrow', 'badge_text', 'stock_label', 'rating', 'description', 'overview', 'seats', 'seats_label',
            'drive_type', 'drive_type_label', 'platform_short', 'base_platform_label', 'warranty_years',
            'warranty_label', 'price_label', 'price_note', 'spec_title_1', 'spec_title_2', 'spec_title_3')
            if key in vehicle._fields}
        vals.update({
            'short_name': '7SX',
            'spec_template_id': self._ref('spec_template_safari').id,
            'gallery_image_ids': [(0, 0, {'title': title, 'image': _image(path), 'sequence': i})
                                  for i, (path, title, _alt) in enumerate(D.VEHICLE_SAMPLE_GALLERY)],
            'highlight_ids': [(0, 0, {'value': v, 'label': lbl, 'sequence': i})
                              for i, (v, lbl) in enumerate(D.VEHICLE_SAMPLE_HIGHLIGHTS)],
            'spec_line_ids': [(0, 0, {'column': col, 'label': lbl, 'value': v, 'sequence': i})
                              for i, (col, lbl, v) in enumerate(D.VEHICLE_SAMPLE_SPECS)],
            'feature_ids': [(0, 0, {'group_id': groups[g].id, 'name': f, 'sequence': i})
                            for g, items in D.VEHICLE_SAMPLE_FEATURES.items() for i, f in enumerate(items)],
        })
        todo = {fname: value for fname, value in vals.items() if _is_empty(vehicle, fname)}
        if 'show_rating' in vehicle._fields and not vehicle.rating:
            todo['show_rating'] = True
        if todo:
            vehicle.write(todo)

    # ------------------------------------------------------------------ accessories
    def _hal_load_products(self, vehicles):
        categories = {key: self._ref('public_category_%s' % key) for key in
                      ('exterior', 'interior', 'performance', 'safety', 'camping', 'electrical')}
        land_cruisers = [v.id for k, v in vehicles.items() if k != 'landrover_7sx']
        products = {}
        for seq, (key, name, image, categs, home, card_photo) in enumerate(SAMPLE_PRODUCTS):
            vals = {
                'name': name, 'type': 'consu', 'sale_ok': True, 'image_1920': _image(image),
                'website_sequence': 10000 + seq * 10,
                'public_categ_ids': [(6, 0, [categories[c].id for c in categs])],
                'hal_vehicle_ids': [(6, 0, land_cruisers)],
            }
            first = {'is_published': True}
            if home:
                first['hal_home_featured'] = True
            if card_photo:
                first['hal_card_photo'] = True
            products[key] = self._hal_record('product.template', 'sample_product_%s' % key, name, vals, first)
        self._hal_detail_bullbar(products['bull'], products)
        return products

    def _hal_detail_bullbar(self, product, products):
        sample = D.ACCESSORY_SAMPLE
        vals = {key: sample[key] for key in ('hal_badge_text', 'description_sale', 'description_ecommerce',
                                             'hal_price_note', 'hal_spec_title_1', 'hal_spec_title_2',
                                             'hal_spec_title_3') if key in product._fields}
        fitment, included, fitting = D.ACCESSORY_SAMPLE_FIT
        vals.update({
            'hal_spec_template_id': self._ref('spec_template_bullbar').id,
            'product_template_image_ids': [(0, 0, {'name': title, 'image_1920': _image(path), 'sequence': i})
                                           for i, (path, title, _alt) in enumerate(D.ACCESSORY_SAMPLE_GALLERY[1:])],
            'hal_chip_ids': [(0, 0, {'icon': icon, 'value': v, 'label': lbl, 'sequence': i})
                             for i, (icon, v, lbl) in enumerate(D.ACCESSORY_SAMPLE_CHIPS)],
            'hal_highlight_ids': [(0, 0, {'value': v, 'label': lbl, 'sequence': i})
                                  for i, (v, lbl) in enumerate(D.ACCESSORY_SAMPLE_HIGHLIGHTS)],
            'hal_spec_line_ids': [(0, 0, {'column': col, 'label': lbl, 'value': v, 'sequence': i})
                                  for i, (col, lbl, v) in enumerate(D.ACCESSORY_SAMPLE_SPECS)],
            'hal_fitment_ids': [(0, 0, {'text': t, 'sequence': i}) for i, t in enumerate(fitment)],
            'hal_included_ids': [(0, 0, {'text': t, 'sequence': i}) for i, t in enumerate(included)],
            'hal_fitting_ids': [(0, 0, {'text': t, 'sequence': i}) for i, t in enumerate(fitting)],
            'alternative_product_ids': [(6, 0, [products[k].id for k in SAMPLE_RELATED])],
        })
        todo = {fname: value for fname, value in vals.items() if _is_empty(product, fname)}
        if todo:
            product.write(todo)

    def _hal_link_vehicles(self, vehicles, products):
        lc = vehicles['lc_7sx']
        todo = {}
        if not lc.option_product_ids:
            todo['option_product_ids'] = [(6, 0, [products[k].id for k in SAMPLE_OPTIONS])]
        if not lc.similar_vehicle_ids:
            todo['similar_vehicle_ids'] = [(6, 0, [vehicles[k].id for k in SAMPLE_SIMILAR])]
        if todo:
            lc.write(todo)

    # ------------------------------------------------------------------ blog
    def _hal_load_posts(self):
        env = self.sudo().env
        blog = env['blog.blog'].search([], order='id', limit=1) or env['blog.blog'].create({'name': 'HAL Blog'})
        for i, post in enumerate(D.HOME_BLOG_DEFAULTS):
            tag = env['blog.tag'].search([('name', '=', post['category'])], limit=1) \
                or env['blog.tag'].create({'name': post['category']})
            cover = env['ir.attachment'].create({
                'name': 'hal-blog-%s' % post['image'].split('/')[-1], 'datas': _image(post['image']),
                'public': True, 'mimetype': 'image/jpeg', 'res_model': 'blog.post'})
            vals = {
                'name': post['title'], 'blog_id': blog.id, 'tag_ids': [(6, 0, tag.ids)],
                'teaser_manual': post['teaser'], 'content': '<p>%s</p>' % post['teaser'],
                'hal_read_time': post['read_time'],
                'post_date': datetime.strptime(post['date'], '%b %d, %Y').replace(hour=9),
                'cover_properties': '{"background-image": "url(/web/image/%s)", "resize_class": '
                                    '"o_record_has_cover o_half_screen_height", "opacity": "0"}' % cover.id,
            }
            record = self._hal_record('blog.post', 'sample_blog_post_%s' % (i + 1), post['title'], vals,
                                      {'is_published': True})
            if '/web/image/%s)' % cover.id not in (record.cover_properties or ''):
                cover.unlink()                   # the post already had its own cover
            else:
                cover.res_id = record.id
