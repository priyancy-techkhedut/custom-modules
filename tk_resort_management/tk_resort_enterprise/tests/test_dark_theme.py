# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Accessibility of the resort's back-office screens in Odoo Enterprise's dark theme, and in its light one.

Enterprise follows the computer's light or dark setting by default: the same screen must pass WCAG 2.2 AA in both
(the deep green that reads on white does not on the dark grey). The Community checks (tk_resort) run in whatever
theme the browser asks for; here each theme is set on the user."""
from odoo.tests import tagged

from odoo.addons.tk_resort.tests import control_room_common
from odoo.addons.tk_resort.tests import test_accessibility as community
from odoo.addons.tk_resort.tests import test_day_board_ui as day_board
from odoo.addons.tk_resort.tests import test_folio_form as folio_form
from odoo.addons.tk_resort.tests import test_request_board as request_board


SCREENS = ('tape_chart', 'rate_grid', 'control_room', 'resort_map', 'guest360', 'reservation_form', 'new_booking',
           'housekeeping_board', 'unit_status', 'stays_board', 'check_out_dialog', 'night_audit', 'night_audit_report')


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestThemedAccessibility(community.TestAccessibility):
    """The Community back-office screens, each in the dark theme and in the light one: one test per screen and theme
    (Odoo clears the browser between tests, not between two pages of a test). The booking site, the guest's and
    owner's pages, the kiosk and the staff app have no theme: they are left to the Community checks (the inherited
    tests are not run here)."""

    def _audit_in(self, theme, screen):
        settings = self.env['res.users.settings']._find_or_create_for_user(self.env.ref('base.user_admin'))
        settings.color_scheme = theme
        getattr(community.TestAccessibility, f'test_{screen}')(self)


for _screen in SCREENS:
    for _theme in ('dark', 'light'):
        setattr(TestThemedAccessibility, f'test_{_screen}_{_theme}',
                lambda self, screen=_screen, theme=_theme: self._audit_in(theme, screen))


def _in_theme(test, theme):
    settings = test.env['res.users.settings']._find_or_create_for_user(test.env.ref('base.user_admin'))
    settings.color_scheme = theme


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestThemedDayBoards(day_board.TestDayBoardUi):
    """The spa and activities day boards in both themes (their audits live with their own data)."""


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestThemedRequestBoard(request_board.TestRequestBoardUi):
    """The guest requests board in both themes."""


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestThemedFolioForm(folio_form.TestFolioFormTour):
    """The folio form (summary and postings) in both themes."""


for _class, _audits in ((TestThemedDayBoards, ('spa_day_board', 'sessions_day_board', 'activity_bookings_day_board')),
                        (TestThemedRequestBoard, ('request_board',)), (TestThemedFolioForm, ('folio_form',))):
    for _audit in _audits:
        for _theme in ('dark', 'light'):
            setattr(_class, f'test_{_audit}_{_theme}',
                    lambda self, audit=_audit, theme=_theme, base=_class.__bases__[0]: (
                        _in_theme(self, theme), getattr(base, f'test_{audit}_accessibility')(self)))


# The Control Room: every audit of its screens (tests/test_cr_*.py, classes on ControlRoomUiCase, methods
# test_<x>_accessibility, each in the console's own light or dark theme) runs again in Odoo's dark and light
# themes. Found by name: a branch's audits need nothing here.
def _themed_audit(base, name, theme):
    return lambda self: (_in_theme(self, theme), getattr(base, name)(self))


for _base in control_room_common.ControlRoomUiCase.__subclasses__():
    _themed = tagged('post_install', '-at_install', 'tk_resort_enterprise')(type(
        f'TestThemed{_base.__name__}', (_base,),
        {'__module__': __name__, '__doc__': f"{_base.__name__} in Odoo's dark and light themes."}))
    for _name in [name for name in vars(_base) if name.startswith('test_') and name.endswith('_accessibility')]:
        for _theme in ('dark', 'light'):
            setattr(_themed, f'{_name[:-len("_accessibility")]}_in_odoo_{_theme}', _themed_audit(_base, _name, _theme))
    globals()[_themed.__name__] = _themed

# the loops' names would make the test loader find their last class twice
del _themed, _base, _class
