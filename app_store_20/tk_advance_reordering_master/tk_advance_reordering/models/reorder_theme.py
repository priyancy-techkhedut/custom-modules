# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Advance Reordering colours (Settings > Advance Reordering > Theme): one palette per company, Evergreen by
Reordering Violet (the app icon's colours) by default. Same house palettes, contrast
checks and light / dark values as the other TechKhedut apps (ported from Sport Center). Status colours never change."""
import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError

DARK_BASE = {"bg": "#0A0C10", "surf": "#12151C", "surf2": "#171A22", "surf3": "#1F232D",
             "tx": "#E5E7EB", "tx2": "#9099A9", "tx3": "#262B35"}
PALETTES = {
    # the app icon: its deep corner and its light corner in light mode, its light corner and its small star in dark mode
    "reorder": ("Reordering Violet", {"c1": "#5B45D9", "c2": "#8B6CF0", "bg": "#F8F7FD", "surf": "#FFFFFF",
                                      "surf2": "#F9F8FE", "surf3": "#F2F0FB", "tx": "#14112B", "tx2": "#6B6785",
                                      "tx3": "#E5E2F3"},
                {"c1": "#8B74F5", "c2": "#C4B5FD", **DARK_BASE}),
    "azure": ("Azure", {"c1": "#2563EB", "c2": "#06B6D4", "bg": "#F8FAFC", "surf": "#FFFFFF", "surf2": "#F9FAFB",
                        "surf3": "#F3F4F6", "tx": "#111827", "tx2": "#6B7280", "tx3": "#E5E7EB"},
              {"c1": "#3B82F6", "c2": "#22D3EE", **DARK_BASE}),
    "iris": ("Iris", {"c1": "#4F46E5", "c2": "#7C3AED", "bg": "#F8FAFC", "surf": "#FFFFFF", "surf2": "#F9FAFB",
                      "surf3": "#F3F4F6", "tx": "#111827", "tx2": "#6B7280", "tx3": "#E5E7EB"},
             {"c1": "#6366F1", "c2": "#A78BFA", **DARK_BASE}),
    "evergreen": ("Evergreen", {"c1": "#059669", "c2": "#0D9488", "bg": "#F6FBF9", "surf": "#FFFFFF",
                                "surf2": "#F7FAF9", "surf3": "#EFF5F2", "tx": "#0B1A14", "tx2": "#5B7268",
                                "tx3": "#DCE7E2"},
                  {"c1": "#10B981", "c2": "#2DD4BF", **DARK_BASE}),
    "orchid": ("Orchid", {"c1": "#7C3AED", "c2": "#DB2777", "bg": "#FAF8FC", "surf": "#FFFFFF", "surf2": "#FBF9FD",
                          "surf3": "#F4EFF8", "tx": "#160B1F", "tx2": "#6B5B78", "tx3": "#E7DCEF"},
               {"c1": "#A78BFA", "c2": "#F472B6", **DARK_BASE}),
    "graphite": ("Graphite", {"c1": "#475569", "c2": "#4F46E5", "bg": "#F8FAFC", "surf": "#FFFFFF",
                              "surf2": "#F8FAFC", "surf3": "#F1F5F9", "tx": "#0F172A", "tx2": "#64748B",
                              "tx3": "#E2E8F0"},
                 {"c1": "#818CF8", "c2": "#38BDF8", **DARK_BASE}),
    "ember": ("Ember", {"c1": "#EA580C", "c2": "#E11D48", "bg": "#FDF9F6", "surf": "#FFFFFF", "surf2": "#FDFAF8",
                        "surf3": "#F8F0EB", "tx": "#1C1008", "tx2": "#7A6157", "tx3": "#EEE0D8"},
              {"c1": "#FB923C", "c2": "#FB7185", **DARK_BASE}),
}
DEFAULT_PRESET = "reorder"
DEFAULT_COLOR = PALETTES[DEFAULT_PRESET][1]["c1"].lower()
DEFAULT_COLOR2 = PALETTES[DEFAULT_PRESET][1]["c2"].lower()
CUSTOM_BASE = PALETTES["graphite"]          # a Custom palette keeps the Graphite surfaces and texts
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
MIN_CONTRAST = 3.0                          # white button text when it reads as large bold text, else near-black


def _luminance(color):
    """WCAG relative luminance of a #rrggbb colour."""
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
    red, green, blue = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(red) + 0.7152 * channel(green) + 0.0722 * channel(blue)


def contrast_ratio(first, second):
    light, dark = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def text_color_on(color, dark="#0b1a14"):
    return "#ffffff" if contrast_ratio(color, "#ffffff") >= MIN_CONTRAST else dark


def deepen(color, background="#ffffff", ratio=4.5):
    """The colour darkened (light background) or lightened (dark one) until small text on ``background`` reads."""
    target = "#000000" if _luminance(background) > 0.5 else "#ffffff"
    for _step in range(30):
        if contrast_ratio(color, background) >= ratio:
            break
        first, second = ([int(value[i:i + 2], 16) for i in (1, 3, 5)] for value in (color, target))
        color = "#%02x%02x%02x" % tuple(round(a * 0.88 + b * 0.12) for a, b in zip(first, second))
    return color


def _mix_hex(first, second, weight):
    """Blend two #rrggbb colours (`weight` of `first`, `1 - weight` of `second`)."""
    c1 = [int(first[i:i + 2], 16) for i in (1, 3, 5)]
    c2 = [int(second[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(a * weight + b * (1 - weight)) for a, b in zip(c1, c2))


def _tokens(palette, primary=None, secondary=None):
    """The values the pages read, from a palette (its main colours replaced for Custom)."""
    c1 = (primary or palette["c1"]).lower()
    return {
        "primary": c1, "primary2": (secondary or palette["c2"]).lower(), "on_primary": text_color_on(c1),
        "primary_text": deepen(c1, palette["surf"]),
        "bg": palette["bg"].lower(), "surf": palette["surf"].lower(), "surf2": palette["surf2"].lower(),
        "surf3": palette["surf3"].lower(), "ink": palette["tx"].lower(), "muted": palette["tx2"].lower(),
        "line": palette["tx3"].lower(),
    }


class ResCompany(models.Model):
    _inherit = "res.company"

    tk_reorder_theme_preset = fields.Selection(
        [(key, label) for key, (label, _light, _dark) in PALETTES.items()] + [("custom", "Custom")],
        string="Reordering Colours", default=DEFAULT_PRESET, required=True)
    tk_reorder_theme_color = fields.Char(string="Main Colour", default=DEFAULT_COLOR, required=True,
                                         help="Buttons, tiles and highlights of the Advance Reordering screens.")
    tk_reorder_theme_color2 = fields.Char(string="Second Colour", default=DEFAULT_COLOR2, required=True,
                                          help="Second highlights: the guess line and second chart series.")
    tk_reorder_motion = fields.Boolean(string="Soft Motion", default=True,
                                       help="Screens fade in and bars grow. Always off for people who ask their "
                                            "device for less motion.")

    @api.constrains("tk_reorder_theme_color", "tk_reorder_theme_color2")
    def _check_tk_reorder_theme_color(self):
        for company in self:
            for color in (company.tk_reorder_theme_color or "", company.tk_reorder_theme_color2 or ""):
                if not HEX_COLOR.match(color):
                    raise ValidationError(self.env._("A colour is a colour code like %(example)s.",
                                                     example=DEFAULT_COLOR))

    def _tk_reorder_theme(self):
        """The light and dark values of the company's palette, and whether motion is on."""
        self.ensure_one()
        if self.tk_reorder_theme_preset in PALETTES:
            _label, light, dark = PALETTES[self.tk_reorder_theme_preset]
            light, dark = _tokens(light), _tokens(dark)
        else:
            primary = self.tk_reorder_theme_color if HEX_COLOR.match(self.tk_reorder_theme_color or "") else DEFAULT_COLOR
            secondary = self.tk_reorder_theme_color2 if HEX_COLOR.match(self.tk_reorder_theme_color2 or "") \
                else DEFAULT_COLOR2
            _label, light, dark = CUSTOM_BASE
            light, dark = _tokens(light, primary, secondary), _tokens(dark, primary, secondary)
        return {"light": light, "dark": dark, "motion": bool(self.tk_reorder_motion)}


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tk_reorder_theme_preset = fields.Selection(related="company_id.tk_reorder_theme_preset", readonly=False)
    tk_reorder_theme_color = fields.Char(related="company_id.tk_reorder_theme_color", readonly=False)
    tk_reorder_theme_color2 = fields.Char(related="company_id.tk_reorder_theme_color2", readonly=False)
    tk_reorder_motion = fields.Boolean(related="company_id.tk_reorder_motion", readonly=False)

    @api.onchange("tk_reorder_theme_preset")
    def _onchange_tk_reorder_theme_preset(self):
        if self.tk_reorder_theme_preset in PALETTES:
            light = PALETTES[self.tk_reorder_theme_preset][1]
            self.tk_reorder_theme_color, self.tk_reorder_theme_color2 = light["c1"].lower(), light["c2"].lower()


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        info = super().session_info()
        if self.env.user._is_internal():
            info["tk_reorder_theme"] = self.env.company._tk_reorder_theme()
        return info


class ResCompanyReport(models.Model):
    _inherit = "res.company"

    def _tk_reorder_report_colors(self):
        """The PDFs' one accent: the theme's main colour deepened until small text on white reads well, and a light
        tint of it for label cells."""
        self.ensure_one()
        deep = deepen(self._tk_reorder_theme()["light"]["primary"], "#ffffff", 7)
        return {"deep": deep, "tint": _mix_hex(deep, "#ffffff", 0.08)}
