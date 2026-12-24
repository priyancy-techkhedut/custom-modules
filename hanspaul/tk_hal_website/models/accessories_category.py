from odoo import fields, models


class ProductCategory(models.Model):
    _inherit = "product.category"

    website_published = fields.Boolean(string="Publish on Web?", default=False)