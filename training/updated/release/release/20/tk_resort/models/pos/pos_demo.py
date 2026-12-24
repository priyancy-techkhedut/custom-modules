# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import uuid

from odoo import Command, api, fields, models
from odoo.tools.misc import file_open

# the menu's pictures (static/img/demo; where each comes from is in CREDITS.md there)
MENU_PHOTOS = {"Fresh Coconut": 'menu_coconut', "Local Beer": 'menu_beer', "Mango Juice": 'menu_mango',
               "Lagoon Mojito": 'menu_mojito', "Piña Colada": 'menu_pina_colada', "Glass of Champagne": 'menu_champagne',
               "Club Sandwich": 'menu_club_sandwich', "Tuna Poke Bowl": 'menu_poke'}


def _photo(name):
    with file_open(f'tk_resort/static/img/demo/{name}.jpg', 'rb') as image:
        return base64.b64encode(image.read()).decode()


class PosConfigDemo(models.Model):
    _inherit = 'pos.config'

    @api.model
    def _tk_demo_outlets(self):
        """Demo data for Azure Lagoon: the Pool Bar (cash, card, Charge to Room) with drinks and snacks, In-Room
        Dining with a QR card per unit (its menu with photos, open, in the resort's colours), and today's first orders
        at the bar from guests in house."""
        prop = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not prop:
            return
        company = prop.company_id
        Category = self.env['product.category']
        drinks = Category.search([('name', '=', self.env._("Bar Drinks"))], limit=1) or Category.create(
            {'name': self.env._("Bar Drinks")})
        cocktails = Category.search([('name', '=', self.env._("Cocktails")), ('parent_id', '=', drinks.id)],
                                    limit=1) or Category.create({'name': self.env._("Cocktails"), 'parent_id': drinks.id})
        snacks = Category.search([('name', '=', self.env._("Pool Snacks"))], limit=1) or Category.create(
            {'name': self.env._("Pool Snacks")})
        premium = Category.create({'name': self.env._("Premium Drinks")})
        PosCategory = self.env['pos.category']
        pos_drinks, pos_cocktails, pos_food = PosCategory.create([
            {'name': self.env._("Drinks")}, {'name': self.env._("Cocktails")}, {'name': self.env._("Food")}])
        Product = self.env['product.product']
        menu = [
            (self.env._("Fresh Coconut"), drinks, pos_drinks, 6), (self.env._("Local Beer"), drinks, pos_drinks, 8),
            (self.env._("Mango Juice"), drinks, pos_drinks, 6), (self.env._("Lagoon Mojito"), cocktails, pos_cocktails, 14),
            (self.env._("Piña Colada"), cocktails, pos_cocktails, 15),
            (self.env._("Glass of Champagne"), premium, pos_drinks, 28),
            (self.env._("Club Sandwich"), snacks, pos_food, 18), (self.env._("Tuna Poke Bowl"), snacks, pos_food, 22),
        ]
        photos = {self.env._(name): photo for name, photo in MENU_PHOTOS.items()}
        products = {}
        for name, categ, pos_categ, price in menu:
            products[name] = Product.create({
                'name': name, 'type': 'consu', 'categ_id': categ.id, 'pos_categ_ids': [(6, 0, pos_categ.ids)],
                'list_price': price, 'available_in_pos': True, 'sale_ok': True,
                'image_1920': _photo(photos[name]) if name in photos else False})
        # a cash method serves one point of sale only: the bar has its own
        Journal = self.env['account.journal'].with_company(company)
        code = next(c for c in ('PBCSH', 'PBCS2', 'PBCS3') if not Journal.search_count(
            [('code', '=', c), ('company_id', '=', company.id)]))
        cash_journal = Journal.create({'name': self.env._("Pool Bar Cash"), 'type': 'cash', 'code': code})
        cash = self.env['pos.payment.method'].with_company(company).create(
            {'name': self.env._("Cash"), 'journal_id': cash_journal.id, 'type': 'cash'})
        bar = self.create({'name': self.env._("Pool Bar"), 'tk_property_id': prop.id, 'company_id': company.id,
                           'payment_method_ids': [(6, 0, cash.ids)], 'iface_available_categ_ids': [
                               (6, 0, (pos_drinks | pos_cocktails | pos_food).ids)], 'limit_categories': True})
        bar.action_tk_setup_room_charge()
        dining = self.create({'name': self.env._("In-Room Dining"), 'tk_property_id': prop.id,
                              'company_id': company.id, 'payment_method_ids': [(6, 0, [])], 'iface_available_categ_ids': [
                                  (6, 0, (pos_drinks | pos_cocktails | pos_food).ids)], 'limit_categories': True})
        dining.action_tk_setup_room_charge()
        dining.action_tk_room_service()
        # its welcome screen: breakfast in the room (the resort's photo otherwise)
        resort_photo = dining.self_ordering_image_home_ids
        dining.write({'self_ordering_image_home_ids': [Command.set([]), Command.create(
            {'name': self.env._("In-Room Dining"), 'raw': base64.b64decode(_photo('azl_room_service')), 'res_model': 'pos.config'})]})
        resort_photo.unlink()
        # the company's colours (its e-mails' buttons, the guests' menu): the resort's sun and ink
        company.write({'email_secondary_color': '#ffce5c', 'email_primary_color': '#12343b'})
        self._tk_demo_bar_orders(bar, products)
        # guests can order from their room: the kitchen's session is open
        dining.with_user(self.env.ref('base.user_admin')).open_ui()
        dining.current_session_id.set_opening_control(0, None)

    @api.model
    def _tk_demo_bar_orders(self, bar, products):
        """The bar's session open, a few orders of guests in house: what their package covers, the rest on the
        room."""
        bar.with_user(self.env.ref('base.user_admin')).open_ui()     # a point of sale user opens the till
        session = bar.current_session_id
        session.set_opening_control(0, None)
        room = bar.payment_method_ids.filtered('tk_charge_to_room')
        stays = self.env['tk.resort.reservation'].search([('state', '=', 'checked_in'),
                                                          ('property_id', '=', bar.tk_property_id.id)])
        all_inclusive = stays.filtered(lambda stay: 'AI' in (stay.tk_meal_plan_codes or '').split(', '))
        half_board = stays.filtered(lambda stay: 'HB' in (stay.tk_meal_plan_codes or '').split(', '))
        orders = [
            # cocktails within the allowance, the champagne paid
            (all_inclusive[:1], [(products[self.env._("Lagoon Mojito")], 2),
                                 (products[self.env._("Glass of Champagne")], 1)]),
            (all_inclusive[1:2], [(products[self.env._("Local Beer")], 3), (products[self.env._("Club Sandwich")], 2),
                                  (products[self.env._("Tuna Poke Bowl")], 3)]),
            (half_board[:1], [(products[self.env._("Piña Colada")], 2)]),
        ]
        for stay, lines in orders:
            if stay:
                self._tk_demo_sync(session, stay, lines, room)

    @api.model
    def _tk_demo_sync(self, session, stay, lines, room):
        items = [{'product': product, 'quantity': quantity, 'price_unit': product.lst_price}
                 for product, quantity in lines]
        covered = stay._tk_cover(items, outlet=session.config_id)
        currency = session.currency_id
        ui_lines = []
        for (product, quantity), cover in zip(lines, covered):
            discount = cover / quantity * 100 if cover else 0.0
            taxes = product.taxes_id._filter_taxes_by_company(session.company_id)
            values = taxes.compute_all(product.lst_price * (1 - discount / 100), currency, quantity)
            ui_lines.append((0, 0, {
                'product_id': product.id, 'qty': quantity, 'price_unit': product.lst_price, 'discount': discount,
                'tk_covered': cover, 'tax_ids': [(6, 0, taxes.ids)], 'full_product_name': product.name,
                'price_subtotal': values['total_excluded'], 'price_subtotal_incl': values['total_included']}))
        total = currency.round(sum(line[2]['price_subtotal_incl'] for line in ui_lines))
        uid = str(uuid.uuid4())
        self.env['pos.order'].sync_from_ui([{
            'uuid': uid, 'name': f"Order {uid[:8]}", 'session_id': session.id, 'user_id': self.env.uid,
            'pricelist_id': session.config_id.pricelist_id.id, 'lines': ui_lines,
            'payment_ids': [(0, 0, {'amount': total, 'payment_method_id': room.id, 'name': fields.Datetime.now()})]
            if total else [],
            'amount_tax': total - sum(line[2]['price_subtotal'] for line in ui_lines), 'amount_total': total,
            'amount_paid': total, 'amount_return': 0, 'to_invoice': False,
            'date_order': fields.Datetime.to_string(fields.Datetime.now()),
            'tk_stay_ref': stay.id, 'tk_stay_label': stay._tk_summary(),
        }])
