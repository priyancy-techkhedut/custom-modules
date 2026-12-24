# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, ValidationError

HK_STATES = [('dirty', 'Dirty'), ('clean', 'Clean'), ('inspected', 'Inspected')]


class TkResortUnit(models.Model):
    _name = 'tk.resort.unit'
    _description = 'Resort Unit'
    _inherit = ['mail.thread']
    _order = 'property_id, sequence, name, id'
    _check_company_auto = True
    _rec_names_search = ('name', 'unit_type_id.name', 'unit_type_id.code')

    name = fields.Char(string='Unit', required=True, tracking=True, help="Room or villa number, tent name…")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True, tracking=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', required=True, index=True,
                                   ondelete='restrict', tracking=True)
    property_id = fields.Many2one(related='unit_type_id.property_id', store=True, index=True, precompute=True)
    company_id = fields.Many2one(related='unit_type_id.company_id', store=True, index=True, precompute=True)
    booking_mode = fields.Selection(related='unit_type_id.booking_mode')
    zone_id = fields.Many2one('tk.resort.zone', string='Zone', index=True, ondelete='restrict', check_company=True,
                              domain="[('property_id', '=', property_id)]")
    floor = fields.Char()

    parent_id = fields.Many2one(
        'tk.resort.unit', string='Part Of', index=True, ondelete='restrict', check_company=True,
        domain="[('property_id', '=', property_id), ('parent_id', '=', False), ('id', '!=', id)]",
        help="Multi-key villa: the bedrooms are units of their own, part of the villa. Booking the villa blocks "
             "its bedrooms; booking a bedroom blocks the villa.")
    child_ids = fields.One2many('tk.resort.unit', 'parent_id', string='Keys')
    is_multi_key = fields.Boolean(compute='_compute_is_multi_key', store=True, string='Multi-key')
    connecting_unit_ids = fields.Many2many(
        'tk.resort.unit', 'tk_resort_unit_connecting_rel', 'unit_id', 'connected_unit_id', string='Connects To',
        check_company=True, domain="[('property_id', '=', property_id), ('id', '!=', id)]",
        help="Units with a door between them, which families can book together. Works both ways.")

    amenity_ids = fields.Many2many('tk.resort.amenity', 'tk_resort_unit_amenity_rel', 'unit_id', 'amenity_id',
                                   string='Extra Amenities', help="Amenities this unit has on top of its type's.")
    all_amenity_ids = fields.Many2many('tk.resort.amenity', compute='_compute_all_amenity_ids', string='All Amenities')
    note = fields.Text(string='Internal Note')
    hk_state = fields.Selection(HK_STATES, string='Housekeeping', required=True, default='inspected', index=True,
                                tracking=True, help="Dirty → cleaned → inspected. Ready for a guest: inspected, or "
                                                     "clean when the property does not inspect.")
    hk_state_changed_on = fields.Datetime(string='Status Since', readonly=True, copy=False)
    hk_ready = fields.Boolean(string='Ready', compute='_compute_hk_ready', search='_search_hk_ready',
                              help="Ready for the next guest.")

    _unique_name = models.Constraint(
        'UNIQUE(property_id, name)',
        'Another unit of this property already has this name.',
    )

    @api.depends('hk_state', 'property_id.tk_hk_inspection')
    def _compute_hk_ready(self):
        for unit in self:
            unit.hk_ready = unit.hk_state == 'inspected' or (
                unit.hk_state == 'clean' and not unit.property_id.tk_hk_inspection)

    def _search_hk_ready(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            return NotImplemented
        ready = ['|', ('hk_state', '=', 'inspected'), '&', ('hk_state', '=', 'clean'),
                 ('property_id.tk_hk_inspection', '=', False)]
        return ready if (operator == '=') == value else ['!'] + ready

    def _tk_set_hk_state(self, state):
        """Change the housekeeping status and tell every open resort screen (the tape chart refreshes).

        Housekeepers only read units: callers check the user may do what changes the status (finish a task,
        check a guest out); the status itself is then written as superuser."""
        self.check_access('read')
        changed = self.filtered(lambda unit: unit.hk_state != state)
        if changed:
            changed.sudo().write({'hk_state': state})
        return changed

    def _tk_check_hk_rights(self):
        if not any(self.env.user.has_group(f'tk_resort.group_tk_resort_{role}')
                   for role in ('housekeeping', 'hk_portal', 'front_desk', 'maintenance')):
            raise AccessError(self.env._("Only housekeeping, maintenance and the front desk change the status of a "
                                         "unit."))

    def _tk_notify_status(self):
        if not self:
            return
        self.env['bus.bus']._sendone(self.env.ref('tk_resort.group_tk_resort_user'), 'tk_resort/unit_status', {
            'units': [{'id': unit.id, 'property_id': unit.property_id.id, 'hk_state': unit.hk_state,
                       'hk_ready': unit.hk_ready} for unit in self],
        })

    def _tk_report_issue(self, description, image=False, reporter=False):
        """Something is broken in this unit. Here: a note on the unit; Maintenance turns it into a request."""
        self.ensure_one()
        self.check_access('read')
        attachments = [(f'{self.name}.jpg', image)] if image else []
        return self.sudo().message_post(body=self.env._("Issue reported: %(description)s", description=description),
                                 attachments=attachments, author_id=(reporter or self.env.user).partner_id.id)

    @api.depends('child_ids')
    def _compute_is_multi_key(self):
        for unit in self:
            unit.is_multi_key = bool(unit.child_ids)

    @api.depends('unit_type_id.amenity_ids', 'amenity_ids')
    def _compute_all_amenity_ids(self):
        for unit in self:
            unit.all_amenity_ids = unit.unit_type_id.amenity_ids | unit.amenity_ids

    @api.constrains('parent_id', 'unit_type_id', 'zone_id')
    def _check_structure(self):
        for unit in self:
            parent = unit.parent_id
            if parent:
                if parent == unit:
                    raise ValidationError(self.env._("Unit %(unit)s cannot be part of itself.", unit=unit.name))
                if parent.property_id != unit.property_id:
                    raise ValidationError(self.env._(
                        "Unit %(unit)s and the villa it is part of (%(parent)s) must belong to the same property.",
                        unit=unit.name, parent=parent.name))
                if parent.parent_id or unit.child_ids:
                    raise ValidationError(self.env._(
                        "A multi-key villa has one level: %(unit)s cannot be part of %(parent)s, which is itself part "
                        "of another unit or has keys of its own.", unit=unit.name, parent=parent.name))
            if unit.zone_id and unit.zone_id.property_id != unit.property_id:
                raise ValidationError(self.env._(
                    "Unit %(unit)s and its zone %(zone)s must belong to the same property.",
                    unit=unit.name, zone=unit.zone_id.complete_name))

    @api.constrains('connecting_unit_ids')
    def _check_connecting(self):
        for unit in self:
            if unit in unit.connecting_unit_ids:
                raise ValidationError(self.env._("Unit %(unit)s cannot connect to itself.", unit=unit.name))
            if unit.connecting_unit_ids.filtered(lambda other: other.property_id != unit.property_id):
                raise ValidationError(self.env._(
                    "Unit %(unit)s can only connect to units of the same property.", unit=unit.name))

    def _open_groups(self, **kwargs):
        """The board by zone opens the units without a zone too (20.0 folds an empty many2one group by default,
        so a resort without zones saw no unit); a column the user folded stays folded."""
        if (kwargs['groupby'][0] == 'zone_id' and kwargs['auto_unfold'] and not kwargs['opening_info']
                and any(not group['zone_id'] for group in kwargs['groups'])):
            opening = [{'value': False, 'folded': False, 'offset': 0, 'limit': kwargs['unfold_read_default_limit']}]
            kwargs.update(opening_info=opening, parent_opening_info=opening)
        return super()._open_groups(**kwargs)

    @api.model_create_multi
    def create(self, vals_list):
        units = super().create(vals_list)
        for unit in units.filtered('connecting_unit_ids'):
            unit._tk_mirror_connecting(added=unit.connecting_unit_ids, removed=self.browse())
        return units

    def write(self, vals):
        if 'hk_state' in vals:
            vals = dict(vals, hk_state_changed_on=fields.Datetime.now())
        if 'connecting_unit_ids' in vals and not self.env.context.get('tk_resort_mirror'):
            before = {unit: unit.connecting_unit_ids for unit in self}
            res = super().write(vals)
            for unit, old in before.items():
                unit._tk_mirror_connecting(added=unit.connecting_unit_ids - old, removed=old - unit.connecting_unit_ids)
        else:
            res = super().write(vals)
        if 'hk_state' in vals:
            self._tk_notify_status()
        return res

    def _tk_mirror_connecting(self, added, removed):
        """Connections work both ways: what this unit connects to also connects back to it."""
        self.ensure_one()
        mirror = self.with_context(tk_resort_mirror=True).browse
        if added:
            mirror(added.ids).write({'connecting_unit_ids': [Command.link(self.id)]})
        if removed:
            mirror(removed.ids).write({'connecting_unit_ids': [Command.unlink(self.id)]})
