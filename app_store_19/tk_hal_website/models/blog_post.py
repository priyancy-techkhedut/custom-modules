import math
import re

from odoo import api, fields, models
from odoo.tools import html2plaintext


class BlogPost(models.Model):
    _inherit = 'blog.post'

    hal_read_time = fields.Integer(
        string='Reading Time (min)', compute='_compute_hal_read_time', store=True, readonly=False,
        help='Shown on the home page cards. Computed from the text (200 words a minute); can be changed.')

    @api.depends('content')
    def _compute_hal_read_time(self):
        for post in self:
            words = len(re.findall(r'\w+', html2plaintext(post.content or '')))
            post.hal_read_time = max(1, math.ceil(words / 200))
