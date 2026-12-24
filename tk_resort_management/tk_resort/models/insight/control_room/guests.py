# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Guests: how guests leave (their reviews by week against the target, the low scores, how
fast the resort answers), who comes back, the VIPs in house, upgrades taken and the loyalty points earned and used.

Signals: review score over 4 weeks, reviews answered within 48 h, low scores. Rows: reviews still unanswered (a
low score first).

Every figure opens the records it is made of: the tiles, each week of the reviews chart and of the loyalty chart."""
import math
from datetime import timedelta

from odoo import api, models
from odoo.tools import SQL

from odoo.addons.tk_resort.models.insight.tk_resort_control_room import STAYS

NBSP = '\N{NO-BREAK SPACE}'
RESERVATION = 'tk.resort.reservation'
REVIEWS = 'tk_resort.tk_resort_review_action'
OFFERS = 'tk_resort.tk_resort_upsell_offer_action'
WEEKS = 8                 # reviews, replies, upgrades: by week over 8 weeks
RECENT_WEEKS = 4          # the review score: the last 4 weeks
REPLY_HOURS = 48
LOW = 2                   # a low score: 1 or 2 out of 5
NIGHTS = 14               # repeat guests: the last 14 nights
ROW_LIMIT = 30


class TkResortControlRoomGuests(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'guests', 'sequence': 60, 'icon': 'heart', 'label': self.env._("Guests"),
            'sub': self.env._("Reviews, requests, repeat guests, loyalty, upgrades"),
            'groups': 'tk_resort.group_tk_resort_front_desk,tk_resort.group_tk_resort_booking',
        }]

    # ------------------------------------------------------------------ the head's buttons and the book

    @api.model
    def _tk_cr_actions_guests(self):
        _ = self.env._
        return [
            {'label': _("Guests"), 'icon': 'users', 'xmlid': 'tk_resort.tk_resort_guest_action', 'primary': True},
            {'label': _("Guest reviews"), 'icon': 'heart', 'xmlid': 'tk_resort.tk_resort_review_action'},
            {'label': _("Loyalty"), 'icon': 'key', 'xmlid': 'loyalty.loyalty_program_discount_loyalty_action'},
            {'label': _("Upgrade offers"), 'icon': 'trend', 'xmlid': 'tk_resort.tk_resort_upsell_offer_action'},
        ]

    @api.model
    def _tk_cr_book_guests(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        source = _("Guest reviews of the property's stays: their stars and when the guest rated")
        return [
            entry('rating', _("Review score"),
                  _("mean rating of the reviews of the last 4 weeks; by week over 8 weeks against the target; low "
                    "scores: reviews at 1 or 2 out of 5"),
                  source, 'rating',
                  _("The tile: the reviews of the last 4 weeks. A week of the chart: that week's reviews")),
            entry('low_share', _("Low scores"),
                  _("reviews at 1 or 2 out of 5 / reviews, over 8 weeks"), source, 'low_share',
                  _("A week of the reviews chart: that week's reviews, the low scores among them")),
            entry('reply', _("Reviews answered in 48 h"),
                  _("reviews answered within 48 hours of the rating / reviews answered or older than 48 hours, over "
                    "8 weeks"),
                  _("Guest reviews: when the guest rated and when the resort answered"), 'reply',
                  _("The reviews answered within 48 hours")),
            entry('repeat', _("Guests who came back"),
                  _("stays in house whose guest checked out an earlier stay / stays in house; the line: the same "
                    "share each of the last 14 nights; VIP: guests in house with a VIP level"),
                  _("Stays: their guest, status and dates · the guest's earlier stays and VIP level"),
                  None, _("The stays in house of guests who came back")),
            entry('upsell', _("Upgrades accepted"),
                  _("upgrade offers accepted / offers answered (accepted, declined or expired) made this month; the "
                    "value: offer price × nights of the accepted ones; the line: the same rate by week"),
                  _("Upgrade offers: their answer, when they were made, their price per night and nights"), None,
                  _("The upgrade offers accepted this month")),
            entry('loyalty', _("Loyalty"),
                  _("points earned and used by week over 4 weeks against the weekly mean earned; members: stays in "
                    "house whose guest has a card of the property's program"),
                  _("The points each loyalty card earned and used, and when · the cards of the property's loyalty "
                    "program and their holders"),
                  None, _("A week of the chart: that week's points earned and used")),
        ]

    # ------------------------------------------------------------------ reviews

    @api.model
    def _tk_cr_gu_week_start(self, ctx, week):
        """The first business day of week `week` (0: the 7 days ending today, 1: the 7 before…)."""
        return ctx.day - timedelta(days=7 * week + 6)

    @api.model
    def _tk_cr_gu_reviews(self, prop, ctx):
        """The reviews of the last 8 weeks, by week (oldest first), with the 4-week score, the low scores and the
        answers within 48 hours, and the ids of the reviews behind each figure; shared by the payload, the signals
        and the rows."""
        if 'gu.reviews' in ctx.cache:
            return ctx.cache['gu.reviews']
        weeks = [{'start': self._tk_cr_gu_week_start(ctx, week), 'count': 0, 'total': 0.0, 'low': 0, 'due': 0,
                  'answered': 0, 'ids': []} for week in reversed(range(WEEKS))]
        result = {'weeks': weeks, 'count': 0, 'low': 0, 'due': 0, 'answered': 0, 'recent': 0, 'recent_total': 0.0,
                  'recent_ids': [], 'answered_ids': []}
        if ctx.can_read('rating.rating'):
            reviews = self.env['rating.rating'].search_fetch(
                [('res_model', '=', RESERVATION), ('consumed', '=', True), ('rating', '>', 0),
                 ('tk_property_id', '=', prop.id), ('rated_on', '>=', ctx.day_end - timedelta(weeks=WEEKS)),
                 ('rated_on', '<', ctx.day_end)], ['rating', 'rated_on', 'tk_replied_on'])
            limit = timedelta(hours=REPLY_HOURS)
            for review in reviews:
                week = min(int((ctx.day_end - review.rated_on).total_seconds() // (7 * 86400)), WEEKS - 1)
                bucket = weeks[WEEKS - 1 - week]
                low = review.rating <= LOW
                answered = bool(review.tk_replied_on) and review.tk_replied_on - review.rated_on <= limit
                due = bool(review.tk_replied_on) or ctx.now - review.rated_on >= limit
                bucket['count'] += 1
                bucket['total'] += review.rating
                bucket['low'] += low
                bucket['due'] += due
                bucket['answered'] += answered
                bucket['ids'].append(review.id)
                if answered:
                    result['answered_ids'].append(review.id)
                if week < RECENT_WEEKS:
                    result['recent'] += 1
                    result['recent_total'] += review.rating
                    result['recent_ids'].append(review.id)
            for key in ('count', 'low', 'due', 'answered'):
                result[key] = sum(bucket[key] for bucket in weeks)
        result['score'] = result['recent_total'] / result['recent'] if result['recent'] else None
        result['low_share'] = 100.0 * result['low'] / result['count'] if result['count'] else None
        result['reply'] = 100.0 * result['answered'] / result['due'] if result['due'] else None
        ctx.cache['gu.reviews'] = result
        return result

    @api.model
    def _tk_cr_signals_guests(self, prop, ctx):
        _ = self.env._
        reviews = self._tk_cr_gu_reviews(prop, ctx)
        score, reply, low = reviews['score'], reviews['reply'], reviews['low_share']
        return [
            ctx.signal('rating', _("Review score, 4 weeks"), round(score, 2) if score is not None else None,
                       ctx.number(score, 2) if score is not None else '—'),
            ctx.signal('reply', _("Reviews answered in 48\N{NO-BREAK SPACE}h"),
                       round(reply, 1) if reply is not None else None, ctx.pct(reply) if reply is not None else '—'),
            ctx.signal('low_share', _("Low scores"), round(low, 1) if low is not None else None,
                       ctx.pct(low, 1) if low is not None else '—'),
        ]

    @api.model
    def _tk_cr_queue_guests(self, prop, ctx):
        """Reviews of the last 8 weeks not answered: a low score (act now after 48 hours, watch before), the
        others once 48 hours have passed (good to know)."""
        _ = self.env._
        if not ctx.can_read('rating.rating'):
            return []
        limit = timedelta(hours=REPLY_HOURS)
        reviews = self.env['rating.rating'].search(
            [('res_model', '=', RESERVATION), ('consumed', '=', True), ('rating', '>', 0),
             ('tk_property_id', '=', prop.id), ('tk_replied_on', '=', False),
             ('rated_on', '>=', ctx.day_end - timedelta(weeks=WEEKS)), ('rated_on', '<', ctx.day_end),
             '|', ('rating', '<=', LOW), ('rated_on', '<=', ctx.now - limit)],
            order='rating, rated_on', limit=ROW_LIMIT)
        rows = []
        for review in reviews:
            age = (ctx.now - review.rated_on).total_seconds() / 60
            low = review.rating <= LOW
            sev = ('bad' if age >= REPLY_HOURS * 60 else 'warn') if low else 'note'
            stay = review.tk_reservation_id
            feedback = ' '.join((review.feedback or '').split())
            sub = f"“{feedback[:70]}…”" if len(feedback) > 70 else f"“{feedback}”" if feedback else \
                ' · '.join(filter(None, [stay.name, stay.unit_names]))
            stars = _("%(stars)s / 5", stars=ctx.number(review.rating)).replace(' ', NBSP)
            nights = _("1 night") if stay.nights == 1 else _("%(count)s nights", count=stay.nights)
            rows.append(ctx.row(
                sev, 'guests', f"{review.partner_id.name or stay.partner_id.name} · {stars}", sub=sub,
                clock=_("rated %(time)s ago", time=self._tk_cr_fd_span(age)),
                impact=f"{nights.replace(' ', NBSP)} · {ctx.money(stay.amount_total)}" if stay else '',
                why=_("Low score, no answer yet") if low else _("No answer after 48\N{NO-BREAK SPACE}h"),
                open=ctx.action('tk_resort.tk_resort_review_action', domain=[('id', '=', review.id)],
                                name=_("Review of %(guest)s", guest=review.partner_id.name or stay.partner_id.name)),
                sort=-age, ref=stay.name or ''))
        return rows

    # ------------------------------------------------------------------ the figures

    @api.model
    def _tk_cr_guests(self, prop, ctx):
        reviews = self._tk_cr_gu_reviews(prop, ctx)
        repeat = self._tk_cr_gu_repeat(prop, ctx)
        return {
            'tiles': [self._tk_cr_gu_score_tile(prop, ctx, reviews), self._tk_cr_gu_reply_tile(prop, ctx, reviews),
                      self._tk_cr_gu_repeat_tile(prop, ctx, repeat), self._tk_cr_gu_upsell_tile(prop, ctx)],
            'mood': self._tk_cr_gu_mood(prop, ctx, reviews),
            'loyalty': self._tk_cr_gu_loyalty(prop, ctx, repeat),
        }

    @api.model
    def _tk_cr_gu_chip(self, ctx, state):
        words = {'good': self.env._("on track"), 'warn': self.env._("watch"), 'bad': self.env._("act now")}
        return ctx.chip(state, words[state]) if state in words else False

    @api.model
    def _tk_cr_gu_reviews_open(self, ctx, ids, name):
        """What a review figure opens: exactly the reviews it counts (False when none)."""
        return ctx.records(self.env['rating.rating'].browse(ids), name, xmlid=REVIEWS) if ids else False

    @api.model
    def _tk_cr_gu_score_tile(self, prop, ctx, reviews):
        _ = self.env._
        target = ctx.thresholds['rating']['warn']
        tile = {'key': 'rating', 'label': _("Review score · 4 weeks"), 'book': 'rating', 'open': False,
                'series': [round(week['total'] / week['count'], 2) if week['count'] else None
                           for week in reviews['weeks']]}
        chip_text = _("target %(target)s", target=ctx.number(target, 2))
        if reviews['score'] is None:
            return dict(tile, value='—', state='none', chip=ctx.chip('note', chip_text),
                        sub=_("Reviews show here after the first guest rates a stay.") if not reviews['count'] else
                        _("No review in the last 4 weeks; %(count)s over 8 weeks.", count=reviews['count']))
        state = ctx.state('rating', reviews['score'])
        low = ctx.pct(reviews['low_share'], 1)
        sub = _("1 review in 8 weeks · %(low)s at 1–2 stars", low=low) if reviews['count'] == 1 else \
            _("%(count)s reviews in 8 weeks · %(low)s at 1–2 stars", count=reviews['count'], low=low)
        return dict(tile, value=ctx.number(reviews['score'], 2), state=state, chip=ctx.chip(state, chip_text),
                    number=round(reviews['score'], 2), sub=sub,
                    open=self._tk_cr_gu_reviews_open(ctx, reviews['recent_ids'], _("Reviews of the last 4 weeks")))

    @api.model
    def _tk_cr_gu_reply_tile(self, prop, ctx, reviews):
        _ = self.env._
        tile = {'key': 'reply', 'label': _("Reviews answered in 48\N{NO-BREAK SPACE}h"), 'book': 'reply',
                'series': [round(100.0 * week['answered'] / week['due'], 1) if week['due'] else None
                           for week in reviews['weeks']], 'chip': False, 'open': False}
        if reviews['reply'] is None:
            return dict(tile, value='—', state='none',
                        sub=_("Answers show here once a review is 48\N{NO-BREAK SPACE}hours old."))
        state = ctx.state('reply', reviews['reply'])
        return dict(tile, value=ctx.pct(reviews['reply']), state=state, chip=self._tk_cr_gu_chip(ctx, state),
                    sub=_("%(answered)s of %(due)s reviews in 8 weeks", answered=reviews['answered'],
                          due=reviews['due']),
                    open=self._tk_cr_gu_reviews_open(ctx, reviews['answered_ids'],
                                                     _("Reviews answered within 48\N{NO-BREAK SPACE}hours")))

    # ------------------------------------------------------------------ who comes back

    @api.model
    def _tk_cr_gu_repeat(self, prop, ctx):
        """The stays in house: how many, how many by a guest who stayed before, how many VIPs, their guests."""
        if 'gu.repeat' in ctx.cache:
            return ctx.cache['gu.repeat']
        Reservation = self.env[RESERVATION]
        stays = Reservation.search_fetch([('property_id', '=', prop.id), ('state', '=', 'checked_in')],
                                         ['partner_id', 'date_from'])
        partners = stays.partner_id
        before = dict(Reservation._read_group(
            [('partner_id', 'in', partners.ids), ('state', '=', 'checked_out')], ['partner_id'], ['date_to:min'])) \
            if partners else {}
        returning = stays.filtered(lambda stay: before.get(stay.partner_id) and
                                   before[stay.partner_id] <= stay.date_from)
        result = {'stays': stays, 'count': len(stays), 'returning': len(returning), 'returning_stays': returning,
                  'vip': len(stays.filtered(lambda stay: stay.partner_id.tk_vip_level_id))}
        ctx.cache['gu.repeat'] = result
        return result

    @api.model
    def _tk_cr_gu_repeat_series(self, prop, ctx):
        """The share of the stays in house each of the last 14 nights whose guest had checked out a stay before."""
        Reservation = self.env[RESERVATION]
        Reservation.flush_model(['property_id', 'partner_id', 'state', 'date_from', 'date_to'])
        rows = self.env.execute_query(SQL(
            """SELECT night.day::date, count(stay.id),
                      count(stay.id) FILTER (WHERE EXISTS (
                          SELECT 1 FROM tk_resort_reservation earlier
                           WHERE earlier.partner_id = stay.partner_id AND earlier.state = 'checked_out'
                             AND earlier.date_to <= stay.date_from AND earlier.id != stay.id))
                 FROM generate_series(%(start)s::date, %(end)s::date, interval '1 day') AS night(day)
                 JOIN tk_resort_reservation stay
                   ON stay.property_id = %(prop)s AND stay.state IN ('checked_in', 'checked_out')
                  AND stay.date_from <= night.day::date AND stay.date_to > night.day::date
                GROUP BY 1""",
            start=ctx.day - timedelta(days=NIGHTS - 1), end=ctx.day, prop=prop.id))
        found = {day: 100.0 * returning / count for day, count, returning in rows if count}
        nights = ctx.dates(ctx.day - timedelta(days=NIGHTS - 1), NIGHTS)
        return [round(found[day], 1) if day in found else None for day in nights]

    @api.model
    def _tk_cr_gu_repeat_tile(self, prop, ctx, repeat):
        _ = self.env._
        tile = {'key': 'repeat', 'label': _("Guests who came back"), 'book': 'repeat', 'state': 'good',
                'series': self._tk_cr_gu_repeat_series(prop, ctx), 'open': False}
        vip = _("1 VIP in house") if repeat['vip'] == 1 else _("%(count)s VIP in house", count=repeat['vip'])
        if not repeat['count']:
            return dict(tile, value='—', state='none', chip=False, sub=_("Nobody is in house tonight."))
        share = 100.0 * repeat['returning'] / repeat['count']
        returning = repeat['returning_stays']
        return dict(tile, value=ctx.pct(share), number=round(share, 1), chip=ctx.chip('note', vip),
                    sub=_("%(returning)s of %(count)s stays in house by guests who stayed before",
                          returning=repeat['returning'], count=repeat['count']),
                    open=ctx.records(returning, _("Stays in house of guests who came back"), xmlid=STAYS)
                    if returning else False)

    # ------------------------------------------------------------------ upgrades

    @api.model
    def _tk_cr_gu_upsell_tile(self, prop, ctx):
        _ = self.env._
        tile = {'key': 'upsell', 'label': _("Upgrades accepted"), 'book': 'upsell', 'state': 'good', 'series': [],
                'chip': False, 'open': False}
        if not ctx.can_read('tk.resort.upsell.offer'):
            return dict(tile, value='—', state='none', sub=_("Upgrade offers are not shown to your role."))
        Offer = self.env['tk.resort.upsell.offer']
        answered = ('accepted', 'declined', 'expired')
        base = [('property_id', '=', prop.id), ('state', 'in', answered), ('create_date', '<', ctx.day_end)]
        weeks_start = ctx.utc(self._tk_cr_gu_week_start(ctx, WEEKS - 1))
        by_week = {}
        for created, state, count in Offer._read_group(base + [('create_date', '>=', weeks_start)],
                                                       ['create_date:day', 'state'], ['__count']):
            week = min(max((ctx.day - created.date()).days // 7, 0), WEEKS - 1)
            yes, shown = by_week.get(week, (0, 0))
            by_week[week] = (yes + (count if state == 'accepted' else 0), shown + count)
        tile['series'] = [round(100.0 * by_week[week][0] / by_week[week][1], 1) if week in by_week else None
                          for week in reversed(range(WEEKS))]
        month = base + [('create_date', '>=', ctx.utc(ctx.month_start))]
        states = dict(Offer._read_group(month, ['state'], ['__count']))
        shown = sum(states.values())
        if not shown:
            return dict(tile, value='—', state='none',
                        sub=_("Upgrade offers of this month show here once guests answer them."))
        yes = states.get('accepted', 0)
        accepted = Offer.search_fetch(month + [('state', '=', 'accepted')], ['price', 'nights'])
        value = sum(offer.price * offer.nights for offer in accepted)
        return dict(tile, value=ctx.pct(100.0 * yes / shown), number=round(100.0 * yes / shown, 1),
                    chip=ctx.chip('note', ctx.money(value)),
                    sub=_("%(yes)s of %(shown)s offers this month", yes=yes, shown=shown),
                    open=ctx.records(accepted, _("Upgrades accepted this month"), xmlid=OFFERS) if accepted else False)

    # ------------------------------------------------------------------ how guests leave

    @api.model
    def _tk_cr_gu_mood(self, prop, ctx, reviews):
        _ = self.env._
        if not reviews['count']:
            return {'empty': _("Reviews show here after the first guest rates a stay: guests are asked after "
                               "check-out.")}
        weeks = reviews['weeks']
        target = ctx.thresholds['rating']['warn']
        means = [round(week['total'] / week['count'], 2) if week['count'] else None for week in weeks]
        rated = [week for week in weeks if week['count']]
        weakest = min(rated, key=lambda week: (week['total'] / week['count'], -week['low']))
        lowest = min([target] + [mean for mean in means if mean is not None])
        if reviews['score'] is not None:
            text = _("Last 4 weeks **%(score)s / 5** against a %(target)s target.",
                     score=ctx.number(reviews['score'], 2), target=ctx.number(target, 2))
            state = ctx.state('rating', reviews['score'])
        else:
            text = _("No review in the last 4 weeks.")
            state = 'note'
        if not reviews['low']:
            low = _("No low score in 8 weeks.")
        elif weakest['low'] == 1:
            low = _("The weakest week had **1 low score**.")
        else:
            low = _("The weakest week had **%(count)s low scores**.", count=weakest['low'])
        reply = _("%(share)s of reviews were answered within 48\N{NO-BREAK SPACE}h.", share=ctx.pct(reviews['reply'])) \
            if reviews['reply'] is not None else ''
        return {
            'empty': False,
            'labels': [str(week['start']) for week in weeks],
            'opens': [self._tk_cr_gu_reviews_open(ctx, week['ids'], _(
                "Reviews of the week from %(start)s to %(end)s", start=ctx.date_label(week['start'], 'd MMM'),
                end=ctx.date_label(week['start'] + timedelta(days=6), 'd MMM'))) for week in weeks],
            'means': means, 'low': [week['low'] for week in weeks], 'target': target,
            # half points from 5 down to below the lowest week: the 4.50 target on a tick
            'y_min': max(1.0, 5.0 - 0.5 * math.ceil((5.0 - (lowest - 0.2)) / 0.5)),
            'y1_max': max(4, max(week['low'] for week in weeks) * 2),
            'insight': ctx.insight(state, ' '.join(filter(None, [text, low, reply]))),
        }

    # ------------------------------------------------------------------ loyalty

    @api.model
    def _tk_cr_gu_loyalty(self, prop, ctx, repeat):
        _ = self.env._
        program = prop.tk_loyalty_program_id
        if not program:
            return {'empty': _("Loyalty shows here once the property has a loyalty program (Configuration, "
                               "Properties).")}
        partners = repeat['stays'].partner_id
        members = 0
        if partners and ctx.can_read('loyalty.card'):
            cards = {partner for partner, _count in self.env['loyalty.card']._read_group(
                [('program_id', '=', program.id), ('partner_id', 'in', partners.ids)], ['partner_id'], ['__count'])}
            members = len([stay for stay in repeat['stays'] if stay.partner_id in cards])
        result = {'empty': False, 'program': program.name, 'members': members, 'in_house': repeat['count'],
                  'chart': False}
        member_text = _("**%(members)s of %(count)s** stays in house are members of %(program)s",
                        members=members, count=repeat['count'], program=program.name)
        if not ctx.can_read('loyalty.history'):
            result.update(insight=ctx.insight('note', member_text + '.'),
                          note=_("Points earned and used by week show to the resort's managers."))
            return result
        start = ctx.day_end - timedelta(weeks=4)
        earned, used, moves = [0.0] * 4, [0.0] * 4, [[] for _week in range(4)]
        History = self.env['loyalty.history']
        for created, issued, spent, ids in History._read_group(
                [('card_id.program_id', '=', program.id), ('create_date', '>=', start),
                 ('create_date', '<', ctx.day_end)], ['create_date:day'], ['issued:sum', 'used:sum', 'id:array_agg']):
            week = min(max((ctx.day - created.date()).days // 7, 0), 3)
            earned[3 - week] += issued or 0.0
            used[3 - week] += spent or 0.0
            moves[3 - week] += ids
        total_earned, total_used = sum(earned), sum(used)
        if total_earned:
            points = _("members used %(share)s of the points they earned in these 4 weeks.",
                       share=ctx.pct(100.0 * total_used / total_earned))
        else:
            points = _("no points were earned in these 4 weeks.")
        names = [_("Loyalty points earned and used 3 weeks ago"), _("Loyalty points earned and used 2 weeks ago"),
                 _("Loyalty points earned and used last week"), _("Loyalty points earned and used this week")]
        result.update(
            chart=True, earned=[round(value, 2) for value in earned], used=[round(value, 2) for value in used],
            mean=round(total_earned / 4, 2),
            labels=[_("3 weeks ago"), _("2 weeks ago"), _("Last week"), _("This week")],
            # a week's bars open its point moves: the points earned and used on the program's cards that week
            opens=[ctx.records(History.browse(sorted(ids)), name) if ids else False
                   for ids, name in zip(moves, names)],
            insight=ctx.insight('note', f"{member_text}; {points}"))
        return result
