# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.addons.base.models.res_partner import _tz_get
from odoo.tools.image import image_data_uri

ADDRESS_FIELDS = ('street', 'street2', 'zip', 'city', 'state_id', 'country_id', 'phone', 'email', 'website')


def _default_param(env, key, default):
    return env['ir.config_parameter'].sudo().get_str(f'tk_resort.{key}', default)


class TkResortProperty(models.Model):
    _name = 'tk.resort.property'
    _description = 'Resort Property'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _order = 'sequence, name, id'
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True, tracking=True, help="Short code shown on the tape chart, reports and unit names.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True, tracking=True)
    color = fields.Integer()
    company_id = fields.Many2one('res.company', string='Company', required=True, index=True,
                                 default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    partner_id = fields.Many2one('res.partner', string='Address', required=True, ondelete='restrict',
                                 help="Address and contact details of the property. Created from the company's address "
                                      "when left empty.")
    street = fields.Char(related='partner_id.street', readonly=False)
    street2 = fields.Char(related='partner_id.street2', readonly=False)
    zip = fields.Char(related='partner_id.zip', readonly=False)
    city = fields.Char(related='partner_id.city', readonly=False)
    state_id = fields.Many2one(related='partner_id.state_id', readonly=False)
    country_id = fields.Many2one(related='partner_id.country_id', readonly=False)
    phone = fields.Char(related='partner_id.phone', readonly=False)
    email = fields.Char(related='partner_id.email', readonly=False)
    website = fields.Char(related='partner_id.website', readonly=False)
    latitude = fields.Float(digits=(10, 7), help="For the weather forecast and the map on the booking site.")
    longitude = fields.Float(digits=(10, 7))

    tz = fields.Selection(_tz_get, string='Time Zone', required=True,
                          default=lambda self: self.env.user.tz or 'UTC',
                          help="Arrivals, departures, the business date and the night audit follow this time zone.")
    check_in_time = fields.Float(
        string='Check-in From', required=True,
        default=lambda self: float(_default_param(self.env, 'default_check_in_time', 14.0)))
    check_out_time = fields.Float(
        string='Check-out Until', required=True,
        default=lambda self: float(_default_param(self.env, 'default_check_out_time', 11.0)))
    check_in_label = fields.Char(compute='_compute_time_labels', string='Check-in Time')
    check_out_label = fields.Char(compute='_compute_time_labels', string='Check-out Time')
    business_date = fields.Date(
        required=True, readonly=True, copy=False, default=fields.Date.context_today,
        help="The resort's working day. It moves forward only through the night audit.")
    area_uom = fields.Selection(
        [('m2', 'm²'), ('ft2', 'ft²')], string='Area Unit', required=True,
        default=lambda self: _default_param(self.env, 'default_area_uom', 'm2'))
    manager_id = fields.Many2one('res.users', string='General Manager', domain=[('share', '=', False)])
    user_ids = fields.Many2many(
        'res.users', 'tk_resort_property_user_rel', 'property_id', 'user_id', string='Restricted To',
        domain=['|', ('share', '=', False), ('tk_hk_portal', '=', True)],
        help="Leave empty: everyone with resort access sees this property. Otherwise only these people "
             "(and resort managers) see it, with its units and bookings.")
    description = fields.Html(translate=True)
    logo = fields.Image(max_width=1024, max_height=1024,
                        help="The hotel's own logo: the staff and guest apps show it. Empty: the company's logo.")
    logo_256 = fields.Image("Small Logo", related='logo', max_width=256, max_height=256, store=True)
    tk_hk_inspection = fields.Boolean(
        string='Inspect After Cleaning',
        help="A cleaned unit is ready only once a supervisor has inspected it. Off: clean means ready.")

    zone_ids = fields.One2many('tk.resort.zone', 'property_id', string='Zones')
    unit_type_ids = fields.One2many('tk.resort.unit.type', 'property_id', string='Unit Types')
    unit_ids = fields.One2many('tk.resort.unit', 'property_id', string='Units')
    zone_count = fields.Integer(compute='_compute_counts')
    unit_type_count = fields.Integer(compute='_compute_counts')
    unit_count = fields.Integer(compute='_compute_counts')

    _unique_code = models.Constraint(
        'UNIQUE(company_id, code)',
        'Another property of this company already uses this code.',
    )

    @api.depends('zone_ids', 'unit_type_ids', 'unit_ids')
    def _compute_counts(self):
        for model, field in (('tk.resort.zone', 'zone_count'), ('tk.resort.unit.type', 'unit_type_count'),
                             ('tk.resort.unit', 'unit_count')):
            counts = dict(self.env[model]._read_group([('property_id', 'in', self._origin.ids)], ['property_id'],
                                                      ['__count']))
            for prop in self:
                prop[field] = counts.get(prop._origin, 0)

    @api.depends('check_in_time', 'check_out_time')
    def _compute_time_labels(self):
        def label(value):
            minutes = round((value or 0.0) * 60)
            return f'{minutes // 60:02d}:{minutes % 60:02d}'
        for prop in self:
            prop.check_in_label = label(prop.check_in_time)
            prop.check_out_label = label(prop.check_out_time)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('partner_id'):
                company = self.env['res.company'].browse(vals.get('company_id')) or self.env.company
                address = {
                    name: (value.id if isinstance(value, models.BaseModel) else value)
                    for name in ADDRESS_FIELDS if (value := company.partner_id[name])
                }
                vals['partner_id'] = self.env['res.partner'].create({
                    **address, 'name': vals.get('name') or company.name, 'is_company': True,
                }).id
        properties = super().create(vals_list)
        self._tk_show_multi_property()
        return properties

    def write(self, vals):
        result = super().write(vals)
        if vals.get('active'):
            self._tk_show_multi_property()
        return result

    @api.model
    def _tk_show_multi_property(self):
        """A second property turns on Settings > Multiple Properties, as a second currency does in Odoo: the property
        fields and filters appear on units, zones, unit types and lists. Never turned off by itself."""
        group = self.env.ref('tk_resort.group_tk_resort_multi_property', raise_if_not_found=False)
        if group and self.sudo().search_count([], limit=2) > 1:
            self.env.ref('base.group_user').sudo()._apply_group(group)

    def _tk_logo(self):
        """The logo of the apps (staff, guests): the hotel's, else the company's (not Odoo's placeholder), else
        none (the app shows the initials)."""
        self.ensure_one()
        prop = self.sudo()
        company = prop.company_id
        if prop.logo_256:
            return prop.logo_256
        return company.logo_web if company.logo and company.logo.content != company._get_logo().content else False

    def _tk_brand(self):
        """The resort as the apps show it at the top: its name, logo (a data URI, '' for none) and initials."""
        self.ensure_one()
        logo = self._tk_logo()
        return {'name': self.name, 'logo': image_data_uri(logo) if logo else '',
                'initials': ''.join(word[0] for word in self.name.split()[:2]).upper()}

    def _tk_open(self, model, name):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': model,
            'view_mode': 'list,form',
            'domain': [('property_id', '=', self.id)],
            'context': {'default_property_id': self.id},
        }

    def action_open_zones(self):
        return self._tk_open('tk.resort.zone', self.env._("Zones"))

    def action_open_unit_types(self):
        action = self._tk_open('tk.resort.unit.type', self.env._("Unit Types"))
        action['view_mode'] = 'kanban,list,form'
        return action

    def action_open_units(self):
        return self._tk_open('tk.resort.unit', self.env._("Units"))

    @api.model
    def _tk_default_property(self):
        """The property new records belong to when none is given: the only one, or the first the user sees."""
        return self.search([('company_id', 'in', self.env.companies.ids)], limit=1)
