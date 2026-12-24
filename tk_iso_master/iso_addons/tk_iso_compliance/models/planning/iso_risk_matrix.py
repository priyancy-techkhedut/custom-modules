# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

RISK_LEVELS = [
    ("low", "Low"),
    ("medium", "Medium"),
    ("high", "High"),
    ("critical", "Critical"),
]
# Odoo colour indexes (badges, kanban): green, yellow, orange, red
LEVEL_COLORS = {"low": 10, "medium": 3, "high": 2, "critical": 1}
DEFAULT_BANDS = {
    3: [(1, 2, "low"), (3, 4, "medium"), (5, 6, "high"), (7, 9, "critical")],
    4: [(1, 3, "low"), (4, 6, "medium"), (7, 11, "high"), (12, 16, "critical")],
    5: [(1, 4, "low"), (5, 9, "medium"), (10, 16, "high"), (17, 25, "critical")],
}


from ..mixins.iso_sql import create_indexes


class TkIsoRiskMatrix(models.Model):
    """Likelihood × impact grid and the score bands that turn a score into a level. One active per company."""
    _name = "tk.iso.risk.matrix"
    _description = "Risk Matrix"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "company_id, id"

    _iso_audited_fields = ("name", "size", "band_ids")

    name = fields.Char(string="Name", required=True, default=lambda self: _("Risk Matrix"))
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    size = fields.Integer(string="Scale (3 to 5)", required=True, default=5)
    likelihood_labels = fields.Char(string="Likelihood Labels",
                                    default="Rare,Unlikely,Possible,Likely,Almost certain",
                                    help="Comma-separated, from 1 up")
    impact_labels = fields.Char(string="Impact Labels",
                                default="Negligible,Minor,Moderate,Major,Severe", help="Comma-separated, from 1 up")
    band_ids = fields.One2many("tk.iso.risk.matrix.band", "matrix_id", string="Score Bands", copy=True)
    heatmap_html = fields.Html(string="Heatmap", compute="_compute_heatmap_html", sanitize=False)
    active = fields.Boolean(default=True)

    def init(self):
        super().init()
        create_indexes(self.env.cr, self._table, (("one_active", "(company_id) WHERE active", True),))

    @api.constrains("size", "band_ids")
    def _check_bands(self):
        for matrix in self:
            if not 3 <= matrix.size <= 5:
                raise ValidationError(_("The scale goes from 3 to 5."))
            covered = set()
            for band in matrix.band_ids:
                if band.min_score > band.max_score:
                    raise ValidationError(_("Band %(level)s: the lowest score is above the highest.", level=band.level))
                scores = set(range(band.min_score, band.max_score + 1))
                if covered & scores:
                    raise ValidationError(_("Score bands overlap."))
                covered |= scores
            if matrix.band_ids:
                reachable = {l * i for l in range(1, matrix.size + 1) for i in range(1, matrix.size + 1)}
                if not reachable <= covered:
                    raise ValidationError(_("The bands must cover every possible score: %(scores)s.",
                                            scores=", ".join(str(s) for s in sorted(reachable - covered))))
            # if matrix.band_ids and not set(range(1, matrix.size ** 2 + 1)) <= covered:
            #     raise ValidationError(_("The bands must cover every score from 1 to %(max)s.", max=matrix.size ** 2))

    @api.model
    def _default_band_commands(self, size):
        return [fields.Command.create({"min_score": low, "max_score": high, "level": level})
                for low, high, level in DEFAULT_BANDS[size]]

    @api.model
    def _ensure_company_matrix(self, company):
        matrix = self.sudo().search([("company_id", "=", company.id)], limit=1)
        if not matrix:
            matrix = self.sudo().create({"company_id": company.id, "band_ids": self._default_band_commands(5)})
        return matrix

    def level_for(self, score):
        self.ensure_one()
        for band in self.band_ids:
            if band.min_score <= score <= band.max_score:
                return band.level
        return False

    def _labels(self, field_name):
        labels = [label.strip() for label in (self[field_name] or "").split(",")]
        return [labels[i] if i < len(labels) and labels[i] else str(i + 1) for i in range(self.size)]

    def tk_iso_grid(self):
        """What the risk form's heatmap (RiskMatrixField) draws: the axis labels and the level of every score."""
        self.ensure_one()
        level_labels = dict(self.env["tk.iso.risk.matrix.band"]._fields["level"]._description_selection(self.env))
        levels = {}
        for score in range(1, self.size ** 2 + 1):
            level = self.level_for(score)
            levels[score] = {"level": level or "", "label": level_labels.get(level, "")}
        return {"size": self.size, "likelihood": self._labels("likelihood_labels"),
                "impact": self._labels("impact_labels"), "levels": levels}

    @api.depends("size", "band_ids", "likelihood_labels", "impact_labels")
    def _compute_heatmap_html(self):
        Risk = self.env["tk.iso.risk"]
        for matrix in self:
            counts = {}
            if matrix.id:
                rows = Risk._read_group([("matrix_id", "=", matrix.id), ("state", "!=", "closed")],
                                        ["current_likelihood", "current_impact"], ["__count"])
                counts = {(likelihood, impact): count for likelihood, impact, count in rows}
            likelihoods, impacts = matrix._labels("likelihood_labels"), matrix._labels("impact_labels")
            header = Markup("").join(Markup("<th class='text-center small'>%s<br/>%s</th>") % (i + 1, label)
                                     for i, label in enumerate(impacts))
            body = Markup("")
            for likelihood in range(matrix.size, 0, -1):
                cells = Markup("")
                for impact in range(1, matrix.size + 1):
                    score = likelihood * impact
                    level = matrix.level_for(score) or "low"
                    count = counts.get((likelihood, impact), 0)
                    cells += Markup("<td class='text-center o_tk_iso_heat_%s' title='%s'>%s<div class='fw-bold'>%s</div></td>") % (
                        level, escape(dict(RISK_LEVELS)[level]), score, count or "")
                body += Markup("<tr><th class='small'>%s %s</th>%s</tr>") % (likelihood, likelihoods[likelihood - 1], cells)
            matrix.heatmap_html = Markup(
                "<table class='table table-bordered o_tk_iso_heatmap mb-0'><thead><tr><th class='small'>%s ↓ / %s →</th>%s</tr></thead>"
                "<tbody>%s</tbody></table><p class='text-muted small mt-1'>%s</p>") % (
                _("Likelihood"), _("Impact"), header, body,
                _("Each cell shows the score and the number of open risks at their current position."))


    SVG_FILL = {"low": "#b7e1c1", "medium": "#ffe08a", "high": "#ffc08a", "critical": "#f5a3ab"}

    def _tk_iso_heatmap_svg(self, residual=False):
        """The heatmap as inline SVG for PDFs (no JavaScript in the PDF engine): risk counts per cell, inherent or
        residual. Each cell shows its number, so colour is never the only signal."""
        self.ensure_one()
        Risk = self.env["tk.iso.risk"].sudo()
        likelihood_field, impact_field = ("residual_likelihood", "residual_impact") if residual \
            else ("likelihood", "impact")
        counts = {}
        for risk in Risk.search([("matrix_id", "=", self.id), ("state", "!=", "closed")]):
            key = (risk[likelihood_field], risk[impact_field])
            if all(key):
                counts[key] = counts.get(key, 0) + 1
        cell, margin = 44, 30
        size = self.size
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{margin + cell * size}" '
                 f'height="{margin + cell * size}" font-family="sans-serif" font-size="12">']
        for row in range(size):
            likelihood = size - row
            parts.append(f'<text x="{margin - 8}" y="{row * cell + cell / 2 + 4}" text-anchor="end">{likelihood}</text>')
            for column in range(size):
                impact = column + 1
                level = self.level_for(likelihood * impact) or "low"
                x, y = margin + column * cell, row * cell
                count = counts.get((likelihood, impact), 0)
                parts.append(f'<rect x="{x}" y="{y}" width="{cell - 2}" height="{cell - 2}" '
                             f'fill="{self.SVG_FILL.get(level, "#eeeeee")}" stroke="#666" stroke-width="0.5"/>')
                if count:
                    parts.append(f'<text x="{x + cell / 2 - 1}" y="{y + cell / 2 + 4}" text-anchor="middle" '
                                 f'font-weight="bold">{count}</text>')
        for column in range(size):
            parts.append(f'<text x="{margin + column * cell + cell / 2 - 1}" y="{size * cell + 16}" '
                         f'text-anchor="middle">{column + 1}</text>')
        parts.append("</svg>")
        return Markup("".join(parts))

    def action_print_register(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_risk_register").report_action(self)


class TkIsoRiskMatrixBand(models.Model):
    _name = "tk.iso.risk.matrix.band"
    _description = "Risk Score Band"
    _order = "matrix_id, min_score"

    matrix_id = fields.Many2one("tk.iso.risk.matrix", string="Matrix", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="matrix_id.company_id", store=True)
    min_score = fields.Integer(string="From Score", required=True, aggregator=None)
    max_score = fields.Integer(string="To Score", required=True, aggregator=None)
    level = fields.Selection(RISK_LEVELS, string="Level", required=True)
    color = fields.Integer(string="Colour", compute="_compute_color")

    @api.depends("level")
    def _compute_color(self):
        for band in self:
            band.color = LEVEL_COLORS.get(band.level, 0)