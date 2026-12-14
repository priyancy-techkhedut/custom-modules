# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from . import test_master_data
from . import test_security
from . import test_views
from . import test_demo
from . import test_architecture
from . import test_pricing
from . import test_restrictions
from . import test_availability
from . import test_reservation_flow
from . import test_booking_tools
from . import test_concurrency
from . import test_stay
from . import test_folio
from . import test_night_audit
from . import test_frontdesk
from . import test_tape_chart
from . import test_stays_board
from . import test_housekeeping
from . import test_staff_app
from . import test_package
from . import test_entitlement
from . import test_pos
from . import test_activity
from . import test_spa
from . import test_event
from . import test_channel
from . import test_booking_engine
from . import test_channel_api
from . import test_agent
from . import test_loyalty
from . import test_guest_request
from . import test_request_board
from . import test_guest360
from . import test_reservation_summary
from . import test_kiosk
from . import test_guest_app
from . import test_my_stays
from . import test_insight_screens
from . import test_forecast
from . import test_upsell
from . import test_hk_rounds
from . import test_performance
from . import test_owner
from . import test_accessibility
from . import test_i18n
from . import test_privacy
from . import test_reports
from . import test_ui
from . import test_roles
from . import test_day_board
from . import test_day_board_ui
from . import test_folio_form

# the Control Room: one test file per view (test_cr_overview.py, test_cr_front_desk.py…), each loaded here, so a
# branch adds its tests without editing this file
import importlib as _importlib
import pkgutil as _pkgutil

for _module in sorted(_pkgutil.iter_modules(__path__), key=lambda module: module.name):
    if _module.name.startswith('test_cr_'):
        _importlib.import_module(f'{__name__}.{_module.name}')
