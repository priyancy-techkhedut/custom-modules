# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The ISO Compliance colours: one palette per company (Azure by default) for the app's own screens (dashboard,
nonconformity board, risk register, audit runner, readiness, document header) and for the supplier, customer,
Speak Up and auditor pages.

A palette is the house set: a main and a second colour, the page background, three surfaces and three text and line
colours, in a light and a dark variant. The back office takes the dark variant when Odoo is in dark mode; the
portal and public pages are light. Status colours (ready, partial, gap, late) keep their own colours with every
palette. Colours go into the pages as CSS values, so each one is checked to be a plain #rrggbb."""
import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError

DARK_BASE = {"bg": "#0A0C10", "surf": "#12151C", "surf2": "#171A22", "surf3": "#1F232D",
             "tx": "#E5E7EB", "tx2": "#9099A9", "tx3": "#262B35"}
PALETTES = {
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
DEFAULT_PRESET = "azure"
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

    tk_iso_theme_preset = fields.Selection(
        [(key, label) for key, (label, _light, _dark) in PALETTES.items()] + [("custom", "Custom")],
        string="ISO Colours", default=DEFAULT_PRESET, required=True)
    tk_iso_theme_color = fields.Char(string="ISO Main Colour", default=DEFAULT_COLOR, required=True,
                                     help="Buttons, links and highlights of the ISO screens and pages.")
    tk_iso_theme_color2 = fields.Char(string="ISO Second Colour", default=DEFAULT_COLOR2, required=True,
                                      help="Second highlights: progress bars and second chart series.")
    tk_iso_motion = fields.Boolean(string="Soft Motion", default=True,
                                   help="Screens and sections fade in. Always off for people who ask their device "
                                        "for less motion.")

    @api.constrains("tk_iso_theme_color", "tk_iso_theme_color2")
    def _check_tk_iso_theme_color(self):
        for company in self:
            for color in (company.tk_iso_theme_color or "", company.tk_iso_theme_color2 or ""):
                if not HEX_COLOR.match(color):
                    raise ValidationError(self.env._("A colour is a colour code like %(example)s.",
                                                     example=DEFAULT_COLOR))

    def _tk_iso_theme(self):
        """The light and dark values of the company's palette, and whether motion is on."""
        self.ensure_one()
        preset = self.tk_iso_theme_preset
        if preset in PALETTES:
            _label, light, dark = PALETTES[preset]
            light_tokens, dark_tokens = _tokens(light), _tokens(dark)
        else:
            primary = self.tk_iso_theme_color if HEX_COLOR.match(self.tk_iso_theme_color or "") else DEFAULT_COLOR
            secondary = (self.tk_iso_theme_color2 if HEX_COLOR.match(self.tk_iso_theme_color2 or "")
                         else DEFAULT_COLOR2)
            _label, light, dark = CUSTOM_BASE
            light_tokens, dark_tokens = _tokens(light, primary, secondary), _tokens(dark, primary, secondary)
        return {"light": light_tokens, "dark": dark_tokens, "motion": bool(self.tk_iso_motion)}

    def _tk_iso_report_colors(self):
        """The PDF reports' accent: the ISO main colour made deep enough for print (one dark hue), and a light tint
        of it for label cells."""
        deep = deepen(self._tk_iso_theme()["light"]["primary"], "#ffffff", 9)
        channels = [int(deep[i:i + 2], 16) for i in (1, 3, 5)]
        return {"deep": deep, "tint": "#%02x%02x%02x" % tuple(round(c * 0.08 + 255 * 0.92) for c in channels)}

    def _tk_iso_theme_style(self):
        """The CSS values put on a portal or public page's root element (checked colour codes only)."""
        return ("--tki-ac: {primary}; --tki-ac2: {primary2}; --tki-on-ac: {on_primary}; --tki-ac-text: {primary_text}; "
                "--tki-bg: {bg}; --tki-surf: {surf}; --tki-surf2: {surf2}; --tki-surf3: {surf3}; --tki-ink: {ink}; "
                "--tki-mut: {muted}; --tki-line: {line}; --tki-motion: {motion};").format(
                    **self._tk_iso_theme()["light"], motion=1 if self.tk_iso_motion else 0)


# the dashboard's colours (the same palettes as its HTML design); light or dark comes with the palette
DASHBOARD_THEMES = [
    ("pine_l", "Pine & Ember"), ("pine_d", "Pine & Ember (dark)"),
    ("iris_l", "Iris"), ("azure_l", "Azure"), ("ever_l", "Evergreen"), ("orch_l", "Orchid"),
    ("grap_l", "Graphite"), ("ember_l", "Ember"),
    ("iris_d", "Iris (dark)"), ("azure_d", "Azure (dark)"), ("ever_d", "Evergreen (dark)"),
    ("orch_d", "Orchid (dark)"), ("grap_d", "Graphite (dark)"), ("ember_d", "Ember (dark)"),
]


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tk_iso_dashboard_theme = fields.Selection(DASHBOARD_THEMES, string="Dashboard Colours", default="pine_l",
                                              config_parameter="tk_iso_compliance.dashboard_theme")

    tk_iso_theme_preset = fields.Selection(related="company_id.tk_iso_theme_preset", readonly=False)
    tk_iso_theme_color = fields.Char(related="company_id.tk_iso_theme_color", readonly=False)
    tk_iso_theme_color2 = fields.Char(related="company_id.tk_iso_theme_color2", readonly=False)
    tk_iso_motion = fields.Boolean(related="company_id.tk_iso_motion", readonly=False)
    tk_iso_theme_check = fields.Char(string="Readability", compute="_compute_tk_iso_theme_check")

    @api.onchange("tk_iso_theme_preset")
    def _onchange_tk_iso_theme_preset(self):
        if self.tk_iso_theme_preset in PALETTES:
            light = PALETTES[self.tk_iso_theme_preset][1]
            self.tk_iso_theme_color, self.tk_iso_theme_color2 = light["c1"].lower(), light["c2"].lower()

    @api.onchange("tk_iso_theme_color", "tk_iso_theme_color2")
    def _onchange_tk_iso_theme_color(self):
        colors = ((self.tk_iso_theme_color or "").lower(), (self.tk_iso_theme_color2 or "").lower())
        if self.tk_iso_theme_preset in PALETTES:
            light = PALETTES[self.tk_iso_theme_preset][1]
            if colors == (light["c1"].lower(), light["c2"].lower()):
                return
        self.tk_iso_theme_preset = next((key for key, (_label, light, _dark) in PALETTES.items()
                                         if colors == (light["c1"].lower(), light["c2"].lower())), "custom")

    @api.depends("tk_iso_theme_color")
    def _compute_tk_iso_theme_check(self):
        for settings in self:
            color = settings.tk_iso_theme_color or ""
            if not HEX_COLOR.match(color):
                settings.tk_iso_theme_check = self.env._("Pick a colour.")
                continue
            text = text_color_on(color)
            ratio = round(contrast_ratio(color, text), 1)
            words = self.env._("White") if text == "#ffffff" else self.env._("Dark")
            if ratio >= 4.5:
                settings.tk_iso_theme_check = self.env._(
                    "%(text)s button text on this colour: %(ratio)s to 1, easy to read.", text=words, ratio=ratio)
            else:
                settings.tk_iso_theme_check = self.env._(
                    "%(text)s button text on this colour: %(ratio)s to 1, fine for bold button text; small text and "
                    "links use a deeper shade of it.", text=words, ratio=ratio)


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        info = super().session_info()
        if self.env.user._is_internal():
            info["tk_iso_theme"] = self.env.company._tk_iso_theme()
        return info
