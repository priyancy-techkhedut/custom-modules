# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Guest reviews: the ratings guests give their stay after check-out, and the resort's answer by e-mail."""
from odoo import api, fields, models
from odoo.exceptions import UserError

RESERVATION = 'tk.resort.reservation'
# the star widget needs a selection (Odoo 19): the score (a float, 1 to 5) is shown as 0 to 5 stars
STARS = [('0', 'No Rating'), ('1', 'Poor'), ('2', 'Fair'), ('3', 'Good'), ('4', 'Very Good'), ('5', 'Excellent')]
SOURCES = [('guest', 'From the Guest'), ('card', 'Comment Card'), ('site', 'Review Site'),
           ('phone', 'Phone or In Person')]


class RatingRating(models.Model):
    _inherit = 'rating.rating'

    # Odoo 19 stamps a rating with the time it is given; Odoo 18 has no such field, so it is kept here
    rated_on = fields.Datetime(string='Rated On', copy=False, index=True,
                               help="When the guest gave the rating (or the date of a review entered by staff).")
    tk_reservation_id = fields.Many2one(RESERVATION, string='Stay', compute='_compute_tk_reservation_id', store=True,
                                        index='btree_not_null')
    tk_property_id = fields.Many2one(related='tk_reservation_id.property_id', string='Property', store=True)
    tk_stars = fields.Selection(STARS, string='Stars', compute='_compute_tk_stars', inverse='_inverse_tk_stars')
    tk_review_source = fields.Selection(SOURCES, string='Source', default='guest',
                                        help="Where the review comes from: the guest's own rating, or entered by staff "
                                             "(a comment card, a review site, what the guest said).")
    tk_reply = fields.Text(string='Our Reply', help="Sent to the guest by e-mail, on the stay's chatter.")
    tk_replied_on = fields.Datetime(string='Replied On', readonly=True, copy=False)
    tk_replied_by = fields.Many2one('res.users', string='Replied By', readonly=True, copy=False)

    @api.depends('rating')
    def _compute_tk_stars(self):
        for rating in self:
            rating.tk_stars = str(min(5, max(0, round(rating.rating or 0))))

    def _inverse_tk_stars(self):
        for rating in self:
            rating.rating = int(rating.tk_stars or 0)

    @api.model_create_multi
    def create(self, vals_list):
        """A review entered by staff names its stay: it is then the stay's rating, given by its guest."""
        model = self.env['ir.model']._get(RESERVATION)
        for vals in vals_list:
            if vals.get('tk_reservation_id') and not vals.get('res_id'):
                stay = self.env[RESERVATION].browse(vals['tk_reservation_id'])
                vals.update(res_model_id=model.id, res_id=stay.id, consumed=True,
                            rated_on=vals.get('rated_on') or fields.Datetime.now())
                if not vals.get('partner_id'):
                    vals['partner_id'] = stay.partner_id.id
        for vals in vals_list:
            if vals.get('consumed') and not vals.get('rated_on'):
                vals['rated_on'] = fields.Datetime.now()
        return super().create(vals_list)

    def write(self, vals):
        """A rating is stamped when it is given: consumed through the rating link or entered by staff."""
        result = super().write(vals)
        if 'rated_on' not in vals:
            unstamped = self.filtered(lambda rating: rating.consumed and not rating.rated_on)
            if unstamped:
                unstamped.write({'rated_on': fields.Datetime.now()})
        return result

    @api.depends('res_model', 'res_id')
    def _compute_tk_reservation_id(self):
        for rating in self:
            rating.tk_reservation_id = rating.res_id if rating.res_model == RESERVATION else False

    @api.model
    def _tk_demo_reviews(self):
        """Demo: reviews of the last stays, in the guests' languages."""
        samples = [
            (5, "Wonderful week: the staff remembered our names and the overwater bungalow was spotless."),
            (2, "Chambre bruyante la nuit à cause du bar, et le petit-déjeuner était froid deux matins."),
            (4, "Sehr schöne Anlage und tolles Spa. Das WLAN am Strand war leider schwach."),
            (5, "La excursión de buceo fue increíble, gracias al equipo de actividades."),
            (3, "Nice room but check-in took forty minutes and nobody explained the all-inclusive wristband."),
            (1, "The air conditioning broke on the second night and we had to wait until noon for a repair."),
        ]
        model = self.env['ir.model']._get(RESERVATION)
        stays = self.env[RESERVATION].search([('state', '=', 'checked_out')], order='date_to desc', limit=len(samples))
        for stay, (stars, text) in zip(stays, samples):
            if not self.search_count([('res_model', '=', RESERVATION), ('res_id', '=', stay.id)]):
                self.create({'res_model_id': model.id, 'res_id': stay.id, 'partner_id': stay.partner_id.id,
                             'rating': stars, 'feedback': text, 'consumed': True,
                             'rated_on': fields.Datetime.to_datetime(stay.date_to)})
        return True

    def action_tk_send_reply(self):
        for rating in self:
            if not rating.tk_reservation_id:
                continue
            if not (rating.tk_reply or '').strip():
                raise UserError(self.env._("Write the reply first."))
            stay = rating.tk_reservation_id
            stay.message_post(body=rating.tk_reply, partner_ids=stay.partner_id.ids, message_type='comment',
                              subtype_xmlid='mail.mt_comment',
                              subject=self.env._("About your stay at %(property)s", property=stay.property_id.name))
            rating.write({'tk_replied_on': fields.Datetime.now(), 'tk_replied_by': self.env.uid})
        return True
