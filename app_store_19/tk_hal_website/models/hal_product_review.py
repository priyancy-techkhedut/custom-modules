from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.misc import format_date

MAX_COMMENT = 2000


class HalProductReview(models.Model):
    """CR30: a customer review of an accessory (1 to 5 stars and a comment), written on the accessory page by a
    signed-in customer. Staff hide a review from the website ("Shown on Website") or switch reviews off per
    accessory ("Allow Reviews" on the product); the stars of the accessory count the reviews shown only."""
    _name = 'hal.product.review'
    _description = 'Accessory Review'
    _order = 'date desc, id desc'
    _rec_name = 'author_name'

    product_tmpl_id = fields.Many2one('product.template', string='Accessory', required=True, ondelete='cascade',
                                      index=True)
    website_id = fields.Many2one(related='product_tmpl_id.website_id', store=True, index=True)
    partner_id = fields.Many2one('res.partner', string='Customer', ondelete='set null', index=True,
                                 help='The customer who wrote the review on the website (empty for a review '
                                      'entered by the staff).')
    author_name = fields.Char(string='Name on the Website', required=True,
                              help='Written as first name and initial ("Amina M.") for reviews from the website.')
    rating = fields.Integer(string='Stars', required=True, default=5, help='From 1 to 5.')
    rating_stars = fields.Char(string='Rating', compute='_compute_rating_stars')
    comment = fields.Text(string='Review', required=True)
    date = fields.Datetime(string='Date', required=True, default=fields.Datetime.now, index=True)
    is_published = fields.Boolean(string='Shown on Website', default=True, index=True,
                                  help='Switch off to hide the review from the website (it no longer counts in '
                                       'the stars of the accessory).')

    _rating_range = models.Constraint('CHECK(rating >= 1 AND rating <= 5)', 'A review has 1 to 5 stars.')
    _one_per_customer = models.Constraint('UNIQUE(product_tmpl_id, partner_id)',
                                          'A customer reviews an accessory once.')

    @api.depends('rating')
    def _compute_rating_stars(self):
        for review in self:
            stars = min(max(review.rating or 0, 0), 5)
            review.rating_stars = '★' * stars + '☆' * (5 - stars)

    @api.constrains('comment')
    def _check_comment(self):
        for review in self:
            if len((review.comment or '').strip()) > MAX_COMMENT:
                raise ValidationError(_('A review has at most %s characters.', MAX_COMMENT))

    @api.model
    def _hal_short_name(self, name):
        """"Amina Mushi" -> "Amina M." (first name and initial of the last name), a single name as is."""
        parts = (name or '').split()
        if not parts:
            return _('Customer')
        return '%s %s.' % (parts[0], parts[-1][0].upper()) if len(parts) > 1 else parts[0]

    def hal_date_label(self):
        self.ensure_one()
        return format_date(self.env, self.date, date_format='d MMM yyyy')
