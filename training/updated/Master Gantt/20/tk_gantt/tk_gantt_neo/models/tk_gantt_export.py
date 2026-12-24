# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Exports (plan 12, Phase 6): an Excel workbook of the plan, and the chart as PDF.

The PDF is the chart the browser draws (SvgTarget, the same display lists as the
screen) printed by Odoo's report engine with the project's KPIs on top. The server
never renders markup it did not check: the SVG is parsed and every element,
attribute and value must be one SvgTarget writes (shapes, text, translate, clip
paths). Anything else, a link, a script, an image, a style, an external reference,
is refused, so a crafted request cannot make the PDF engine fetch or run anything.
Each page goes into the report as an image (a data: URI): wkhtmltopdf's WebKit draws
an inline SVG scaled to the page width as nothing.
"""
import base64
import io
import re
from datetime import timezone

import pytz
from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


SVG_NS = 'http://www.w3.org/2000/svg'
MAX_SVG = 30 * 1024 * 1024
MAX_PAGES = 100

NUMBER = re.compile(r'^-?\d+(\.\d+)?$')
NUMBERS = re.compile(r'^-?\d+(\.\d+)?([ ,]-?\d+(\.\d+)?)*$')
COLOR = re.compile(r'^(#[0-9a-fA-F]{3,8}|rgba?\([\d\s.,%]+\)|[a-z]{3,20}|none)$')
SAFE_ELEMENTS = {
    'svg': {'width', 'height', 'viewBox', 'direction', 'font-family'},
    'title': set(),
    'g': {'transform', 'clip-path'},
    'clipPath': {'id'},
    'rect': {'x', 'y', 'width', 'height', 'rx', 'fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity'},
    'line': {'x1', 'y1', 'x2', 'y2', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity'},
    'polyline': {'points', 'fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity'},
    'polygon': {'points', 'fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity'},
    'text': {'x', 'y', 'font-size', 'font-weight', 'fill', 'text-anchor', 'opacity'},
}
CHECKS = {
    'fill': COLOR.match, 'stroke': COLOR.match,
    'points': NUMBERS.match, 'viewBox': NUMBERS.match, 'stroke-dasharray': NUMBERS.match,
    'transform': re.compile(r'^translate\(-?\d+(\.\d+)?,-?\d+(\.\d+)?\)$').match,
    'clip-path': re.compile(r'^url\(#c\d+\)$').match,
    'id': re.compile(r'^c\d+$').match,
    'text-anchor': re.compile(r'^(start|middle|end)$').match,
    'direction': re.compile(r'^(ltr|rtl)$').match,
    'font-weight': re.compile(r'^\d{3}$').match,
    'font-family': re.compile(r"^[\w\s,'\-]+$").match,
}


def clean_svg(text):
    """The SVG if it only holds what SvgTarget writes, else UserError. Returns the re-serialised SVG."""
    if not text or len(text) > MAX_SVG:
        raise UserError(_("The chart to print is empty or too large."))
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False,
                             remove_comments=True, remove_pis=True)
    try:
        root = etree.fromstring(text.encode(), parser)
    except etree.XMLSyntaxError as error:
        raise UserError(_("The chart to print could not be read: %s", error)) from error
    for element in root.iter():
        if not isinstance(element.tag, str) or not element.tag.startswith('{%s}' % SVG_NS):
            raise UserError(_("The chart to print contains something that is not part of a Gantt chart."))
        name = etree.QName(element).localname
        allowed = SAFE_ELEMENTS.get(name)
        if allowed is None:
            raise UserError(_("The chart to print contains a \"%s\": not part of a Gantt chart.", name))
        for attribute, value in element.attrib.items():
            if attribute not in allowed or '{' in attribute:
                raise UserError(_("The chart to print contains the attribute \"%s\": not part of a Gantt chart.",
                                  attribute))
            check = CHECKS.get(attribute, NUMBER.match)
            if not check(value.strip()):
                raise UserError(_("The chart to print contains a value that is not part of a Gantt chart: %s=%s",
                                  attribute, value[:40]))
        if name != 'text' and name != 'title' and (element.text or '').strip():
            raise UserError(_("The chart to print contains text outside of labels."))
    return etree.tostring(root, encoding='unicode')


class TkGanttExport(models.AbstractModel):
    _name = 'tk.gantt.export'
    _description = 'Gantt Master Exports'

    def _tk_project(self, project_id):
        self.env['tk.gantt.payload']._tk_check_viewer()
        project = self.env['project.project'].search([('id', '=', project_id)])
        if not project:
            raise AccessError(_("You cannot open this project in Gantt Master."))
        return project

    def _tk_filename(self, project, extension):
        stem = re.sub(r'[^\w\- ]+', '', project.display_name).strip().replace(' ', '_') or 'gantt'
        return '%s_%s.%s' % (stem, fields.Date.context_today(self).isoformat(), extension)

    # ------------------------------------------------------------------
    # PDF
    # ------------------------------------------------------------------

    @api.model
    def gantt_neo_export_pdf(self, project_id, svg, options=None):
        """The chart drawn by the browser, as a PDF with the KPIs on top. `svg`: one SVG, or one
        per page. Returns {filename, data (base64)}."""
        options = options or {}
        project = self._tk_project(project_id)
        data = self._tk_report_data(project, svg, options)
        paper = 'a4' if options.get('paper') == 'a4' else 'a3'
        report = self.env.ref('tk_gantt_neo.action_report_gantt_%s' % paper)
        pdf, _report_type = self.env['ir.actions.report'].sudo()._render_qweb_pdf(report, [project.id], data=data)
        return {'filename': self._tk_filename(project, 'pdf'), 'data': base64.b64encode(pdf).decode()}

    @api.model
    def _tk_report_data(self, project, svg, options):
        """The values of the report: the checked pages as images, the KPIs, the title."""
        pages = [svg] if isinstance(svg, str) else list(svg or [])
        if not pages or len(pages) > MAX_PAGES or not all(isinstance(page, str) for page in pages) \
                or sum(len(page) for page in pages) > MAX_SVG:
            raise UserError(_("The chart to print is empty or too large."))
        kpis = self.env['tk.gantt.kpi']._tk_kpis(project)
        return {
            'pages': ['data:image/svg+xml;base64,%s' % base64.b64encode(clean_svg(page).encode()).decode()
                      for page in pages],
            'kpi_lines': self.env['tk.gantt.kpi']._tk_kpi_lines(kpis),
            'title': project.display_name,
            'subtitle': options.get('subtitle') or '',
        }

    # ------------------------------------------------------------------
    # Excel
    # ------------------------------------------------------------------

    @api.model
    def gantt_neo_export_xlsx(self, project_id):
        """The plan as a workbook: Tasks, Links, Resources, Baseline. Returns {filename, data (base64)}."""
        import xlsxwriter  # noqa: PLC0415 (only for exports)

        project = self._tk_project(project_id)
        Payload = self.env['tk.gantt.payload']
        Task = self.env['project.task']
        tasks = Task.search([('project_id', '=', project.id), ('is_template', '=', False), ('state', '!=', '1_canceled')])
        deadline_field = Task._tk_gantt_date_fields()['deadline']
        data = Payload._tk_task_data(tasks, deadline_field)
        ordered = Payload._tk_outline(data, project)
        records = {task.id: task for task in tasks}
        wbs = {row['id']: code for row, code, _parent in ordered}
        zone = pytz.timezone(self.env.user.tz or project._tk_calendar().tz or 'UTC')

        def local(value):
            if not value:
                return None
            return value.replace(tzinfo=timezone.utc).astimezone(zone).replace(tzinfo=None)

        output = io.BytesIO()
        book = xlsxwriter.Workbook(output, {'in_memory': True, 'remove_timezone': True})
        bold = book.add_format({'bold': True, 'bg_color': '#eaf4fc', 'border': 1})
        when = book.add_format({'num_format': 'yyyy-mm-dd hh:mm'})
        number = book.add_format({'num_format': '0.00'})
        percent = book.add_format({'num_format': '0"%"'})
        strong = book.add_format({'bold': True})

        def sheet(name, headers, widths):
            ws = book.add_worksheet(name)
            for column, (header, width) in enumerate(zip(headers, widths)):
                ws.write(0, column, header, bold)
                ws.set_column(column, column, width)
            ws.freeze_panes(1, 0)
            return ws

        constraint_labels = dict(Task._fields['tk_constraint_type']._description_selection(self.env))
        ws = sheet(_("Tasks"), [_("WBS"), _("Task"), _("Start"), _("Finish"), _("Duration"), _("Unit"),
                                _("% Complete"), _("Total Float (d)"), _("Free Float (d)"), _("Critical"),
                                _("Mode"), _("Constraint"), _("Constraint Date"), _("Deadline"), _("Assignees")],
                   [10, 40, 17, 17, 9, 7, 10, 13, 13, 8, 8, 24, 17, 17, 30])
        for row_index, (row, code, is_parent) in enumerate(ordered, start=1):
            task = records[row['id']]
            ws.write(row_index, 0, code)
            ws.write(row_index, 1, row['name'], strong if is_parent else None)
            for column, value in ((2, row['tk_start']), (3, row['tk_end']), (12, row['tk_constraint_date']),
                                  (13, row[deadline_field])):
                if value:
                    ws.write_datetime(row_index, column, local(value), when)
            ws.write_number(row_index, 4, row['tk_duration'] or 0, number)
            ws.write(row_index, 5, row['tk_duration_uom'])
            ws.write_number(row_index, 6, 100 if row['state'] == '1_done' else row['tk_progress'] or 0, percent)
            ws.write_number(row_index, 7, round(task.tk_total_float_days, 2), number)
            ws.write_number(row_index, 8, round(task.tk_free_float_days, 2), number)
            ws.write(row_index, 9, _("Yes") if row['tk_is_critical'] else '')
            ws.write(row_index, 10, row['tk_schedule_mode'])
            ws.write(row_index, 11, constraint_labels.get(row['tk_constraint_type'], ''))
            ws.write(row_index, 14, ', '.join(task.user_ids.mapped('name')))
        ws.autofilter(0, 0, len(ordered), 14)

        links = self.env['tk.gantt.link']._tk_touching(tasks.ids).filtered(
            lambda link: link.predecessor_task_id.id in records and link.successor_task_id.id in records)
        ws = sheet(_("Links"), [_("Predecessor WBS"), _("Predecessor"), _("Successor WBS"), _("Successor"), _("Type"),
                                _("Lag"), _("Lag Unit"), _("Lag Counts"), _("Driving")], [14, 36, 14, 36, 7, 7, 10, 12, 8])
        for row_index, link in enumerate(links.sorted(lambda l: (wbs.get(l.successor_task_id.id, ''), l.id)), start=1):
            ws.write(row_index, 0, wbs.get(link.predecessor_task_id.id, ''))
            ws.write(row_index, 1, link.predecessor_task_id.name)
            ws.write(row_index, 2, wbs.get(link.successor_task_id.id, ''))
            ws.write(row_index, 3, link.successor_task_id.name)
            ws.write(row_index, 4, link.link_type.upper())
            ws.write_number(row_index, 5, link.lag_value or 0, number)
            ws.write(row_index, 6, link.lag_uom)
            ws.write(row_index, 7, link.lag_calendar_mode)
            ws.write(row_index, 8, _("Yes") if link.is_driving else '')
        ws.autofilter(0, 0, len(links), 8)

        assignments = self.env['tk.gantt.assignment'].search([('task_id', 'in', tasks.ids)])
        ws = sheet(_("Resources"), [_("Resource"), _("Type"), _("WBS"), _("Task"), _("Units %"), _("Planned Hours"),
                                    _("Start"), _("Finish")], [28, 10, 10, 40, 9, 13, 17, 17])
        rows = sorted(assignments, key=lambda a: (a.resource_id.sudo().name or '', wbs.get(a.task_id.id, '')))
        for row_index, assignment in enumerate(rows, start=1):
            ws.write(row_index, 0, assignment.resource_id.sudo().name)
            ws.write(row_index, 1, assignment.resource_type)
            ws.write(row_index, 2, wbs.get(assignment.task_id.id, ''))
            ws.write(row_index, 3, assignment.task_id.name)
            ws.write_number(row_index, 4, assignment.units, number)
            ws.write_number(row_index, 5, round(assignment.planned_hours, 2), number)
            for column, value in ((6, assignment.task_id.tk_start), (7, assignment.task_id.tk_end)):
                if value:
                    ws.write_datetime(row_index, column, local(value), when)
        ws.autofilter(0, 0, len(rows), 7)

        baseline = project.tk_current_baseline_id
        ws = sheet(_("Baseline"), [_("WBS"), _("Task"), _("Baseline Start"), _("Baseline Finish"), _("Start"),
                                   _("Finish"), _("Start Variance (d)"), _("Finish Variance (d)")],
                   [10, 40, 17, 17, 17, 17, 16, 16])
        if not baseline:
            ws.write(1, 0, _("No active baseline: capture one from the Gantt or the project."))
        else:
            lines = baseline.line_ids.filtered(lambda line: line.task_id.id in records)
            for row_index, line in enumerate(lines.sorted(lambda l: wbs.get(l.task_id.id, '')), start=1):
                ws.write(row_index, 0, wbs.get(line.task_id.id, ''))
                ws.write(row_index, 1, line.task_id.name)
                for column, value in ((2, line.bl_start), (3, line.bl_end), (4, line.task_start), (5, line.task_end)):
                    if value:
                        ws.write_datetime(row_index, column, local(value), when)
                ws.write_number(row_index, 6, round(line.var_start_days, 2), number)
                ws.write_number(row_index, 7, round(line.var_finish_days, 2), number)
            ws.autofilter(0, 0, len(lines), 7)
        book.close()
        return {'filename': self._tk_filename(project, 'xlsx'), 'data': base64.b64encode(output.getvalue()).decode()}
