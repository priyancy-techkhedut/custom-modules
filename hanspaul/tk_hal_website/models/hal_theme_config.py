from odoo import models, fields, api


class HalConfigSettings(models.Model):
    _name = 'hal.theme.config'
    _description = 'HAL Theme Configuration'
    _rec_name = 'name'


    name = fields.Char(string='Name', default='HAL Website Configuration')
    client_review_ids = fields.One2many(
        'client.review', 'theme_config_id', string='Client Reviews'
    )
    company_id = fields.Many2one('res.company', string='Company', required=True, index=True,
                                 default=lambda self: self.env.company)

    @api.model
    def action_open_config(self):
        config = self.search([], limit=1)
        if not config:
            config = self.create({})
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hal.theme.config',
            'view_mode': 'form',
            'res_id': config.id,
            'target': 'current',
        }

