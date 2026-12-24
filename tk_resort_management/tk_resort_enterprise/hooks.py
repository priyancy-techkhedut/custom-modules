# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command


def _tk_appointment_menu_for_guests(env):
    appointment_menu = env['website.menu'].with_context(active_test=False).search(
        [('url', '=', '/appointment')]
    )
    parent_menu = env.ref('appointment.menu_appointment', raise_if_not_found=False)

    if appointment_menu and parent_menu:
        appointment_menu.write({
            'parent_id': parent_menu.id,
        })


def _tk_resort_enterprise_post_init(env):
    _tk_appointment_menu_for_guests(env)

# def _tk_appointment_menu_for_guests(env):
#     """The website's "Appointment" menu (Odoo's Website Appointment) is for visitors and owners, as "Book Your Stay"
#     is: staff do not book here (owner's test, 2026-10-23). Website designers keep it, to edit the site."""

#     groups = [env.ref(xmlid).id for xmlid in ('base.group_public', 'base.group_portal',
#                                               'website.group_website_designer')]
#     env['website.menu'].with_context(active_test=False).search([('url', '=', '/appointment')]).write(
#         {'group_ids': [Command.set(groups)]})
#
#
# def _tk_resort_enterprise_post_init(env):
#     _tk_appointment_menu_for_guests(env)

