# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Upgrade offers, ranked: no service, no key.

For a stay to come or in the house: the unit types free for the rest of the stay, fit for the party, that cost
more. The offer is the difference per night, with a discount when the better type will stay empty (its forecast),
never for a type about to sell out. The chance the guest says yes is learnt from the offers made before (the same
upgrade), moved by what is known of the guest: a returning guest, a VIP, a celebration, a family that needs room,
an upgrade taken before, how big the step is. The offers are ranked by what they are worth: chance x price x nights.

The guest sees the best ones in the guest app and asks; the front desk accepts: the stay moves to a free unit of
the better type for the rest of the stay at the offer price."""
from odoo import api, fields, models
from odoo.exceptions import UserError

PRIOR_YES, PRIOR_SHOWN = 1.5, 10.0     # before any offer was made: about 15% say yes
SELL_OUT = 95.0                        # forecast occupancy (%) from which a type is kept for full-price guests
MAX_DISCOUNT = 0.4                     # of the difference, when the better type will be empty
SHOWN = 2                              # offers a guest sees at once


class TkResortGuestTag(models.Model):
    _inherit = 'tk.resort.guest.tag'

    tk_celebration = fields.Boolean(
        string='Celebration', help="Guests with this tag (honeymoon, anniversary, birthday…) are offered upgrades "
                                   "first: they take them more often.")


class TkResortUpsellOffer(models.Model):
    _name = 'tk.resort.upsell.offer'
    _description = 'Upgrade Offer'
    _order = 'score desc, id'

    reservation_id = fields.Many2one('tk.resort.reservation', required=True, index=True, ondelete='cascade')
    line_id = fields.Many2one('tk.resort.reservation.line', required=True, ondelete='cascade')
    property_id = fields.Many2one(related='reservation_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='reservation_id.company_id', store=True)
    currency_id = fields.Many2one(related='reservation_id.currency_id')
    partner_id = fields.Many2one(related='reservation_id.partner_id', string='Guest', store=True)
    from_type_id = fields.Many2one('tk.resort.unit.type', string='From', required=True, ondelete='cascade')
    to_type_id = fields.Many2one('tk.resort.unit.type', string='Upgrade To', required=True, ondelete='cascade')
    date_from = fields.Date(string='From Night', required=True)
    date_to = fields.Date(string='Until', required=True)
    nights = fields.Integer()
    difference = fields.Monetary(string='Price Difference', help="Per night, at today's prices.")
    price = fields.Monetary(string='Offer per Night')
    discount = fields.Float(string='Discount (%)', digits=(16, 0))
    chance = fields.Float(string='Chance (%)', digits=(16, 0), help="How likely the guest says yes.")
    score = fields.Monetary(string='Worth', help="Chance x offer x nights: what the offer is worth.")
    reason = fields.Char(string='Why')
    state = fields.Selection([('offered', 'Offered'), ('requested', 'Asked by the Guest'), ('accepted', 'Accepted'),
                              ('declined', 'Declined'), ('expired', 'Expired')],
                             default='offered', required=True, index=True)
    request_id = fields.Many2one('tk.resort.guest.request', readonly=True)

    def _compute_display_name(self):
        for offer in self:
            offer.display_name = self.env._("%(type)s for %(price)s per night", type=offer.to_type_id.name,
                                            price=offer.currency_id.format(offer.price))

    # ------------------------------------------------------------------ ranking

    @api.model
    def _tk_acceptance(self, prop):
        """{(from type id, to type id): (yes, shown)} and the same for the whole property under key None."""
        rows = self.sudo()._read_group(
            [('property_id', '=', prop.id), ('state', 'in', ('accepted', 'declined', 'expired'))],
            ['from_type_id', 'to_type_id', 'state'], ['__count'])
        result = {}
        for from_type, to_type, state, count in rows:
            for key in ((from_type.id, to_type.id), None):
                yes, shown = result.get(key, (0, 0))
                result[key] = (yes + (count if state == 'accepted' else 0), shown + count)
        return result

    @api.model
    def _tk_guest_signals(self, reservation):
        """[(factor, reason)] from what is known of the guest."""
        partner = reservation.partner_id
        signals = []
        past = self.env['tk.resort.reservation'].sudo().search_count(
            [('partner_id', '=', partner.id), ('state', '=', 'checked_out'), ('id', '!=', reservation.id)])
        if past:
            signals.append((1.15, self.env._("returning guest")))
        if partner.tk_vip_level_id:
            signals.append((1.2, partner.tk_vip_level_id.name))
        celebration = partner.tk_guest_tag_ids.filtered('tk_celebration')[:1]
        if celebration:
            signals.append((1.4, celebration.name))
        if self.sudo().search_count([('partner_id', '=', partner.id), ('state', '=', 'accepted'),
                                     ('reservation_id', '!=', reservation.id)]):
            signals.append((1.5, self.env._("took an upgrade before")))
        return signals

    @api.model
    def _tk_rank(self, reservation):
        """[{line, to_type, date_from, date_to, nights, difference, price, discount, chance, score, reason}], best
        first, for the open lines of the stay."""
        prop = reservation.property_id
        today = prop.business_date or fields.Date.context_today(self)
        Pricing = self.env['tk.resort.pricing']
        Availability = self.env['tk.resort.availability']
        target = prop.tk_advice_target or 85.0
        learnt = self._tk_acceptance(prop)
        signals = self._tk_guest_signals(reservation)
        lines = reservation.line_ids.filtered(lambda l: l.state in ('confirmed', 'checked_in'))
        result = []
        for line in lines:
            start = max(line.date_from, today)
            if start >= line.date_to:
                continue
            nights = line.night_ids.filtered(lambda n: n.date >= start)
            if not nights:
                continue
            current = sum(night._tk_room_share() for night in nights) / len(nights)
            candidates = prop.unit_type_ids.filtered(
                lambda t: t != line.unit_type_id and t.booking_mode == line.unit_type_id.booking_mode
                and not Pricing._tk_capacity_reasons(t, line.adults, line.children))
            free = Availability._tk_free(candidates, start, line.date_to)
            days = nights.mapped('date')
            forecast = {(row.unit_type_id.id, row.date): row.occupancy for row in self.env['tk.resort.forecast'].sudo().search(
                [('property_id', '=', prop.id), ('unit_type_id', 'in', candidates.ids), ('date', 'in', days)])}
            for unit_type in candidates:
                if not free.get(unit_type.id) or min(free[unit_type.id]) < 1:
                    continue
                quote = Pricing._tk_quote(line.rate_plan_id, unit_type, start, line.date_to, line.adults, line.children)
                if quote['hard_reasons'] or not quote['nights']:
                    continue
                price_new = sum(n['amount'] - n.get('services_amount', 0.0) for n in quote['nights']) / len(quote['nights'])
                difference = prop.currency_id.round(price_new - current)
                if difference <= max(current * 0.02, 1.0):
                    continue
                occupancy = [forecast[(unit_type.id, day)] for day in days if (unit_type.id, day) in forecast]
                occupancy = sum(occupancy) / len(occupancy) if occupancy else None
                if occupancy is not None and occupancy >= SELL_OUT:
                    continue
                discount = min(max((target - occupancy) / target, 0.0), 1.0) * MAX_DISCOUNT if occupancy is not None else 0.0
                price = prop.currency_id.round(difference * (1 - discount))
                yes, shown = learnt.get((line.unit_type_id.id, unit_type.id)) or learnt.get(None) or (0, 0)
                chance = (yes + PRIOR_YES) / (shown + PRIOR_SHOWN)
                reasons = []
                for factor, label in signals:
                    chance *= factor
                    reasons.append(label)
                step = price / current if current else 1.0
                chance *= max(0.3, 1.2 - step)  # a small step is an easy yes
                if line.children and unit_type.max_occupancy > line.unit_type_id.max_occupancy:
                    chance *= 1.2
                    reasons.append(self.env._("more room for the family"))
                if discount:
                    reasons.append(self.env._("%(percent)s%% off: %(type)s has room",
                                              percent=round(discount * 100), type=unit_type.name))
                chance = min(chance, 0.9)
                result.append({
                    'line': line, 'to_type': unit_type, 'date_from': start, 'date_to': line.date_to,
                    'nights': len(days), 'difference': difference, 'price': price, 'discount': round(discount * 100),
                    'chance': round(chance * 100), 'score': prop.currency_id.round(chance * price * len(days)),
                    'reason': ' · '.join(reasons),
                })
        return sorted(result, key=lambda offer: -offer['score'])

    @api.model
    def _tk_refresh_offers(self, reservation, limit=3):
        """Keep the stay's open offers in line with the ranking: same upgrade updated, the others expire."""
        Offer = self.sudo()
        if reservation.state not in ('confirmed', 'checked_in'):
            return Offer.browse()
        ranked = self._tk_rank(reservation)[:limit]
        existing = Offer.search([('reservation_id', '=', reservation.id), ('state', '=', 'offered')])
        kept = Offer.browse()
        for offer in ranked:
            values = {
                'line_id': offer['line'].id, 'from_type_id': offer['line'].unit_type_id.id,
                'to_type_id': offer['to_type'].id, 'date_from': offer['date_from'], 'date_to': offer['date_to'],
                'nights': offer['nights'], 'difference': offer['difference'], 'price': offer['price'],
                'discount': offer['discount'], 'chance': offer['chance'], 'score': offer['score'],
                'reason': offer['reason'],
            }
            same = existing.filtered(lambda o: o.line_id == offer['line'] and o.to_type_id == offer['to_type'])[:1]
            if same:
                same.write(values)
                kept |= same
            else:
                kept |= Offer.create(dict(values, reservation_id=reservation.id))
        (existing - kept).write({'state': 'expired'})
        return kept.sorted(lambda o: -o.score)

    @api.model
    def _tk_cron_expire(self):
        """Offers of stays that are over (or that moved on) are no longer open."""
        self.sudo().search([('state', 'in', ('offered', 'requested')), '|',
                            ('reservation_id.state', 'not in', ('confirmed', 'checked_in')),
                            ('date_to', '<=', fields.Date.context_today(self))]).write({'state': 'expired'})
        return True

    # ------------------------------------------------------------------ decisions

    def _tk_take(self):
        """The guest asks for the offer: a request for the front desk."""
        self.ensure_one()
        request_type = self.env.ref('tk_resort.request_type_upgrade')
        request = self.env['tk.resort.guest.request'].sudo().create({
            'reservation_id': self.reservation_id.id, 'type_id': request_type.id, 'source': 'guest_app',
            'unit_id': self.line_id.unit_id.id,
            'description': self.env._("Upgrade to %(type)s for %(price)s per night (%(nights)s nights), from %(date)s.",
                                      type=self.to_type_id.name, price=self.currency_id.format(self.price),
                                      nights=self.nights, date=self.date_from),
            'res_model': self._name, 'res_id': self.id,
        })
        self.sudo().write({'state': 'requested', 'request_id': request.id})
        (self.reservation_id.tk_upsell_offer_ids.filtered(lambda o: o.state == 'offered')).sudo().write(
            {'state': 'expired'})
        return request

    def action_accept(self):
        """Move the stay to a free unit of the better type for the rest of the stay, at the offer price."""
        Availability = self.env['tk.resort.availability']
        for offer in self:
            if offer.state not in ('offered', 'requested'):
                raise UserError(self.env._("This offer is closed already."))
            line = offer.line_id
            start = max(offer.date_from, line.property_id.business_date or offer.date_from)
            if line.state not in ('confirmed', 'checked_in') or start >= line.date_to:
                raise UserError(self.env._("The stay is over: the upgrade cannot be given."))
            unit = Availability._tk_free_units(offer.to_type_id, start, line.date_to, exclude_lines=line)[:1]
            if not unit:
                raise UserError(self.env._("No %(type)s is free any more for these nights.", type=offer.to_type_id.name))
            moved = line._tk_move(unit, start, keep_price=True)
            for night in moved.night_ids.filtered(lambda n: n.date >= start):
                night.write({'amount': night.amount + offer.price, 'base_amount': night.base_amount + offer.price})
            moved._tk_recompute_tourist_tax()
            offer.sudo().write({'state': 'accepted', 'line_id': moved.id})
            offer.reservation_id.message_post(body=self.env._(
                "Upgraded to %(type)s (%(unit)s) from %(date)s for %(price)s per night.", type=offer.to_type_id.name,
                unit=unit.name, date=start, price=offer.currency_id.format(offer.price)))
            offer._tk_close_request('done', self.env._(
                "Your upgrade is confirmed: %(type)s, %(unit)s.", type=offer.to_type_id.name, unit=unit.name))
        return True

    def action_decline(self):
        for offer in self.filtered(lambda o: o.state in ('offered', 'requested')):
            offer.sudo().state = 'declined'
            offer._tk_close_request('cancelled', self.env._(
                "Sorry, we cannot give the upgrade to %(type)s this time.", type=offer.to_type_id.name))
        return True

    def _tk_close_request(self, state, message):
        """Close the guest's request with one message to their phone."""
        request = self.request_id.sudo()
        if request and request.state in ('new', 'in_progress'):
            request.write({'state': state, 'done_at': fields.Datetime.now(),
                           'user_id': request.user_id.id or self.env.user.id})
            request._tk_notify_guest(message)


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_upsell_offer_ids = fields.One2many('tk.resort.upsell.offer', 'reservation_id', string='Upgrade Offers')
    tk_upsell_open_ids = fields.One2many('tk.resort.upsell.offer', 'reservation_id', string='Upgrades',
                                         domain=[('state', 'in', ('offered', 'requested', 'accepted'))])

    def action_tk_find_upgrades(self):
        for stay in self:
            self.env['tk.resort.upsell.offer']._tk_refresh_offers(stay)
        return True

    def _tk_open_offers(self):
        """The stay's open offers, best first, ranked again when they are from an earlier day."""
        self.ensure_one()
        offers = self.sudo().tk_upsell_offer_ids.filtered(lambda o: o.state == 'offered')
        today = self.property_id.business_date or fields.Date.context_today(self)
        if not offers or any(o.write_date.date() < fields.Date.context_today(self) or o.date_from < today
                             for o in offers):
            offers = self.env['tk.resort.upsell.offer']._tk_refresh_offers(self)
        return offers.sorted(lambda o: -o.score)

    def _tk_guest_offers(self):
        """The best upgrades for the guest app; none while the guest waits for one."""
        self.ensure_one()
        if self.sudo().tk_upsell_offer_ids.filtered(lambda o: o.state == 'requested'):
            return []
        offers = self._tk_open_offers()
        return [{
            'id': offer.id, 'title': offer.to_type_id.name,
            'text': offer.to_type_id.short_description or '',
            'price': offer.currency_id.format(offer.price), 'nights': offer.nights,
            'image': self._tk_guest_media_path(offer.to_type_id) if offer.to_type_id.image_512 else False,
        } for offer in offers[:SHOWN]]

    def _tk_guest_take_offer(self, offer_id):
        self.ensure_one()
        offer = self.tk_upsell_offer_ids.filtered(lambda o: o.id == offer_id and o.state == 'offered')
        return offer._tk_take() if offer else False


class TkResortGuestRequest(models.Model):
    _inherit = 'tk.resort.guest.request'

    tk_offer_id = fields.Many2one('tk.resort.upsell.offer', compute='_compute_tk_offer_id', string='Upgrade Offer')

    def _compute_tk_offer_id(self):
        for request in self:
            request.tk_offer_id = request.res_id if request.res_model == 'tk.resort.upsell.offer' else False

    def action_tk_accept_upgrade(self):
        self.tk_offer_id.action_accept()
        return True

    def action_tk_decline_upgrade(self):
        self.tk_offer_id.action_decline()
        return True
