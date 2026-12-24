from odoo import fields, models

SPEC_COLUMNS = [('1', 'Column 1'), ('2', 'Column 2'), ('3', 'Column 3')]


class HalSpecLine(models.Model):
    """A row of the specification table (3 columns with their own title)."""
    _name = 'hal.spec.line'
    _description = 'Specification Line'
    _order = 'column, sequence, id'

    vehicle_id = fields.Many2one('hal.vehicle', string='Vehicle', ondelete='cascade', index=True)
    product_tmpl_id = fields.Many2one('product.template', string='Accessory', ondelete='cascade', index=True)
    column = fields.Selection(SPEC_COLUMNS, string='Column', required=True, default='1')
    sequence = fields.Integer(string='Sequence', default=10)
    label = fields.Char(string='Label', required=True, translate=True, help='e.g. Fuel capacity')
    value = fields.Char(string='Value', translate=True, help='e.g. 180 L (rows without value are not shown).')


class HalSpecTemplate(models.Model):
    """Reusable specification table: "Apply" copies it into a vehicle or an accessory."""
    _name = 'hal.spec.template'
    _description = 'Specification Template'
    _order = 'name'

    name = fields.Char(string='Name', required=True, translate=True)
    active = fields.Boolean(string='Active', default=True)
    title_1 = fields.Char(string='Column 1 Title', translate=True)
    title_2 = fields.Char(string='Column 2 Title', translate=True)
    title_3 = fields.Char(string='Column 3 Title', translate=True)
    line_ids = fields.One2many('hal.spec.template.line', 'template_id', string='Lines', copy=True)


class HalSpecTemplateLine(models.Model):
    _name = 'hal.spec.template.line'
    _description = 'Specification Template Line'
    _order = 'column, sequence, id'

    template_id = fields.Many2one('hal.spec.template', string='Template', required=True, ondelete='cascade',
                                  index=True)
    column = fields.Selection(SPEC_COLUMNS, string='Column', required=True, default='1')
    sequence = fields.Integer(string='Sequence', default=10)
    label = fields.Char(string='Label', required=True, translate=True)
    value = fields.Char(string='Value', translate=True, help='Default value (can be changed on each vehicle).')
