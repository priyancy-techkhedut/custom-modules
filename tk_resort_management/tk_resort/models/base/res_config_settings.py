# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    group_tk_resort_multi_property = fields.Boolean(
        string='Multiple Properties', implied_group='tk_resort.group_tk_resort_multi_property',
        help="Show the property on units, zones, unit types and lists. Off: one resort, less to read.")
    group_tk_resort_feature_activities = fields.Boolean(
        string='Activities', implied_group='tk_resort.group_tk_resort_feature_activities',
        help="Excursions, classes, the kids' club: sessions, guides, equipment, waivers, weather alerts.")
    group_tk_resort_feature_spa = fields.Boolean(
        string='Spa', implied_group='tk_resort.group_tk_resort_feature_spa',
        help="Treatments, therapists, spa rooms, guests' preferences.")
    group_tk_resort_feature_events = fields.Boolean(
        string='Events', implied_group='tk_resort.group_tk_resort_feature_events',
        help="Venues, quotations, banquet event orders.")
    group_tk_resort_feature_channels = fields.Boolean(
        string='Channels', implied_group='tk_resort.group_tk_resort_feature_channels',
        help="OTA calendars (iCal) per unit, conflicts, the open channel API for channel managers.")
    tk_resort_default_check_in_time = fields.Float(
        string='Check-in From', config_parameter='tk_resort.default_check_in_time', default=14.0)
    tk_resort_default_check_out_time = fields.Float(
        string='Check-out Until', config_parameter='tk_resort.default_check_out_time', default=11.0)
    tk_resort_default_area_uom = fields.Selection(
        [('m2', 'm²'), ('ft2', 'ft²')], string='Area Unit', config_parameter='tk_resort.default_area_uom',
        default='m2')
