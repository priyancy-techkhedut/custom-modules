# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import io
import re
import zipfile
from datetime import date

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from ..models.engine.calendar import epoch
from ..models.tk_gantt_export import clean_svg
from .common import GanttNeoCase

# what SvgTarget writes (static/src/render/svg_target.js)
SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="120" viewBox="0 0 400 120" direction="ltr" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif">
<title>Gantt Test Project</title>
<g transform="translate(0,0)">
<rect x="0" y="0" width="400" height="120" fill="#ffffff"/>
<line x1="10.5" y1="0" x2="10.5" y2="120" stroke="#d9e8f5" stroke-width="1" opacity="0.7"/>
<rect x="20" y="30" width="80" height="18" rx="4" fill="#4da3e3"/>
<polyline points="100,39 108,39 108,71 120,71" fill="none" stroke="#14324a" stroke-width="1.5"/>
<polygon points="120,71 115,67 115,75" fill="#14324a"/>
<text x="106" y="43.3" font-size="12" font-weight="400" fill="#14324a" text-anchor="start">Task A &amp; &lt;co&gt;</text>
<clipPath id="c1"><rect x="0" y="0" width="200" height="60"/></clipPath><g clip-path="url(#c1)"><rect x="1" y="1" width="2" height="2" fill="rgba(0, 0, 0, 0.5)" stroke-dasharray="4 3"/></g>
</g>
</svg>"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestExport(GanttNeoCase):
    """Phase 6: the chart as PDF (checked SVG), the plan as a workbook, baselines, history."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].set_param('tk_gantt_neo.auto_reschedule', 'True')
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31)})
        cls.task_a.write({'tk_duration': 2})
        cls.task_b.write({'tk_duration': 3})
        cls.link(cls.task_a, cls.task_b)
        cls.env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)
        cls.Export = cls.env['tk.gantt.export']

    def test_the_svg_is_checked(self):
        self.assertIn('Task A &amp; &lt;co&gt;', clean_svg(SVG), "labels stay text")
        for bad in (
            SVG.replace('<title>', '<script>alert(1)</script><title>'),
            SVG.replace('<rect x="20"', '<image href="http://169.254.169.254/latest" x="0" y="0"/><rect x="20"'),
            SVG.replace('<rect x="20"', '<foreignObject><div>x</div></foreignObject><rect x="20"'),
            SVG.replace('fill="#4da3e3"', 'fill="url(http://evil.test/x)"'),
            SVG.replace('fill="#4da3e3"', 'fill="#4da3e3" onload="alert(1)"'),
            SVG.replace('transform="translate(0,0)"', 'transform="matrix(1,0,0,1,0,0)"'),
            SVG.replace('<rect x="20"', '<a href="javascript:alert(1)"><rect x="1" y="1" width="1" height="1"/></a><rect x="20"'),
            '<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>' + SVG.replace('Task A', '&x;'),
            SVG.replace('<g transform="translate(0,0)">', '<g transform="translate(0,0)" style="background:url(x)">'),
            '<html xmlns="http://www.w3.org/1999/xhtml"><body/></html>',
            '',
        ):
            with self.subTest(bad=bad[:90]), self.assertRaises(UserError):
                clean_svg(bad)

    def test_pdf(self):
        self.render_pdf_offline()
        result = self.Export.with_context(force_report_rendering=True).gantt_neo_export_pdf(
            self.project.id, [SVG, SVG], {'paper': 'a4'})
        self.assertTrue(result['filename'].endswith('.pdf'))
        pdf = base64.b64decode(result['data'])
        self.assertTrue(pdf.startswith(b'%PDF'), pdf[:40])
        self.assertEqual(len(re.findall(rb'/Type\s*/Page\b(?!s)', pdf)), 2, "one sheet per page")
        with self.assertRaises(UserError):
            self.Export.gantt_neo_export_pdf(self.project.id, SVG.replace('<title>', '<script/><title>'))

    def test_pdf_html_has_kpis_and_pages(self):
        report = self.env.ref('tk_gantt_neo.action_report_gantt_a3')
        data = self.Export._tk_report_data(self.project, [SVG, SVG.replace('Task A', 'Task B')], {})
        html, _type = self.env['ir.actions.report']._render_qweb_html(report, self.project.ids, data=data)
        html = html.decode()
        images = re.findall(r'src="data:image/svg\+xml;base64,([\w+/=]+)"', html)
        self.assertEqual(len(images), 2, "one image per page")
        self.assertIn('Task B', base64.b64decode(images[1]).decode())
        self.assertEqual(base64.b64decode(images[0]).decode(), clean_svg(SVG), "the checked SVG")
        self.assertIn('Progress', html)
        self.assertIn('Gantt Test Project', html)
        for pages in ([], [SVG] * 101, [SVG, 7]):
            with self.assertRaises(UserError):
                self.Export._tk_report_data(self.project, pages, {})

    def test_xlsx(self):
        self.env['tk.gantt.baseline']._tk_capture(self.project, name='Signed')
        self.task_b.tk_duration = 5
        result = self.Export.with_user(self.user_viewer).gantt_neo_export_xlsx(self.project.id)
        self.assertTrue(result['filename'].endswith('.xlsx'))
        book = zipfile.ZipFile(io.BytesIO(base64.b64decode(result['data'])))
        workbook = book.read('xl/workbook.xml').decode()
        for sheet in ('Tasks', 'Links', 'Resources', 'Baseline'):
            self.assertIn('name="%s"' % sheet, workbook)
        strings = book.read('xl/sharedStrings.xml').decode()
        for text in ('Task A', 'Task B', 'FS', 'Finish Variance (d)'):
            self.assertIn(text, strings)
        with self.assertRaises(AccessError):
            self.Export.with_user(self.user_project).gantt_neo_export_xlsx(self.project.id)

    def test_capture_baseline_from_the_project(self):
        action = self.project.with_user(self.user_planner).action_tk_capture_baseline()
        self.assertEqual(action['views'], [[False, 'form']])
        wizard = self.env['tk.gantt.baseline.wizard'].with_user(self.user_planner).browse(action['res_id'])
        wizard.name = 'Kick-off'
        version = self.project.tk_payload_version
        wizard.action_capture()
        self.assertEqual(self.project.tk_current_baseline_id.name, 'Kick-off')
        self.assertGreater(self.project.tk_payload_version, version, "the Gantt reloads its baseline bars")
        variance = self.project.action_tk_baseline_variance()
        self.assertEqual((variance['res_model'], variance['views']), ('tk.gantt.baseline.line', [[False, 'list']]))

    def test_history(self):
        self.env['tk.gantt.payload'].with_user(self.user_planner).gantt_neo_write(
            [self.project.id], [{'op': 'progress', 'task': self.task_a.id, 'value': 30}], {})
        history = self.env['tk.gantt.payload'].with_user(self.user_planner).gantt_neo_history(self.task_a.id)
        progress = [entry for entry in history if entry['field'] == '% Complete']
        self.assertTrue(progress)
        self.assertEqual((progress[0]['source'], progress[0]['user']), ('Gantt', self.user_planner.name))
        self.assertLessEqual(progress[0]['date'], epoch(self.env.cr.now()) + 5)
        with self.assertRaises(AccessError):
            self.env['tk.gantt.payload'].with_user(self.user_viewer).gantt_neo_history(self.task_a.id)
