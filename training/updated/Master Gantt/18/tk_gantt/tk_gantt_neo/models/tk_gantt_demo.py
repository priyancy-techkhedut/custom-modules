# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Deterministic demo data: 3 projects, 117 tasks, 4 outline levels, 92 links.

Dates are relative to the install day so the demo always looks current. The
real scheduler lays the plan out; the generator then records what is done by
today, captures a baseline, and delays the crane so the slip shows.
"""
from datetime import datetime, time, timedelta

import pytz

from odoo import Command, api, models

TZ = 'Asia/Kolkata'

SITE_CREW = ('kabir', 'rohan')   # their resources work the site calendar (Mon–Sat)
USERS = [
    # key, name, login, group
    ('aarav', 'Aarav Shah', 'gantt.manager', 'tk_gantt_neo.group_gantt_manager'),
    ('diya', 'Diya Patel', 'gantt.planner', 'tk_gantt_neo.group_gantt_planner'),
    ('kabir', 'Kabir Mehta', 'gantt.kabir', 'tk_gantt_neo.group_gantt_planner'),
    ('rohan', 'Rohan Desai', 'gantt.rohan', 'tk_gantt_neo.group_gantt_planner'),
    ('meera', 'Meera Joshi', 'gantt.viewer', 'tk_gantt_neo.group_gantt_viewer'),
]

# code, name, duration in days, options
#   users: [(user key, units %)], crane: equipment, ms: schedule milestone, office: office calendar
#   (paperwork on the site project),
#   constraint: (type, 'start'|'end') pinned on the planned date, deadline: on the planned finish
TOWER_TASKS = [
    ('1', 'Pre-Construction', 0, {}),
    ('1.1', 'Permits & Approvals', 0, {}),
    ('1.1.1', 'Building permit submission', 3, {'users': [('aarav', 100)], 'office': True}),
    ('1.1.2', 'Environmental clearance', 5, {'users': [('diya', 100)], 'constraint': ('snet', 'start'),
                                             'office': True}),
    ('1.1.3', 'Permits approved', 0, {'ms': True}),
    ('1.2', 'Site Mobilisation', 0, {}),
    ('1.2.1', 'Site survey', 2, {'users': [('kabir', 100)]}),
    ('1.2.2', 'Temporary facilities', 4, {'users': [('rohan', 100)]}),
    ('1.2.3', 'Site fencing & access', 2, {'users': [('rohan', 50)]}),
    ('2', 'Substructure', 0, {}),
    ('2.1', 'Excavation', 0, {}),
    ('2.1.1', 'Bulk excavation', 8, {'users': [('kabir', 100)]}),
    ('2.1.2', 'Dewatering', 6, {'users': [('rohan', 50)]}),
    ('2.2', 'Foundations', 0, {}),
    ('2.2.1', 'Pile driving', 10, {'users': [('kabir', 100)], 'crane': True}),
    ('2.2.2', 'Pile caps', 6, {'users': [('rohan', 100)]}),
    ('2.2.3', 'Ground beams', 5, {'users': [('rohan', 100), ('kabir', 50)]}),
    ('2.2.4', 'Foundation inspection', 0, {'ms': True, 'constraint': ('fnlt', 'end')}),
    ('2.2.5', 'Waterproofing', 4, {'users': [('rohan', 50)]}),
    ('3', 'Superstructure', 0, {}),
    ('3.1', 'Frame', 0, {}),
    ('3.1.1', 'Level 1 slab', 0, {}),
    ('3.1.1.1', 'Formwork L1', 4, {'users': [('kabir', 100)], 'crane': True}),
    ('3.1.1.2', 'Rebar L1', 3, {'users': [('rohan', 100)]}),
    ('3.1.1.3', 'Concrete pour L1', 1, {'users': [('kabir', 100)], 'crane': True}),
    ('3.1.2', 'Level 2 slab', 0, {}),
    ('3.1.2.1', 'Formwork L2', 4, {'users': [('kabir', 100)], 'crane': True}),
    ('3.1.2.2', 'Rebar L2', 3, {'users': [('rohan', 100)]}),
    ('3.1.2.3', 'Concrete pour L2', 1, {'users': [('kabir', 100)], 'crane': True}),
    ('3.1.3', 'Level 3 slab', 0, {}),
    ('3.1.3.1', 'Formwork L3', 4, {'users': [('kabir', 100)], 'crane': True}),
    ('3.1.3.2', 'Rebar L3', 3, {'users': [('rohan', 100)]}),
    ('3.1.3.3', 'Concrete pour L3', 1, {'users': [('kabir', 100)], 'crane': True}),
    ('3.2', 'Roof structure', 6, {'users': [('kabir', 100)], 'crane': True}),
    ('3.3', 'Frame topped out', 0, {'ms': True}),
    ('4', 'Envelope', 0, {}),
    ('4.1', 'Curtain wall', 15, {'users': [('rohan', 100)]}),
    ('4.2', 'Roofing', 6, {'users': [('kabir', 100)]}),
    ('4.3', 'Weather-tight', 0, {'ms': True}),
    ('4.4', 'External works', 8, {'users': [('rohan', 50)]}),
    ('5', 'Fit-out & Handover', 0, {}),
    ('5.1', 'MEP rough-in', 12, {'users': [('kabir', 100)]}),
    ('5.2', 'Drywall & ceilings', 10, {'users': [('rohan', 100)]}),
    ('5.3', 'Finishes', 10, {'users': [('rohan', 100)]}),
    ('5.4', 'Commissioning', 5, {'users': [('kabir', 100), ('diya', 50)]}),
    ('5.5', 'Practical completion', 0, {'ms': True, 'deadline': True}),
]
# predecessor, successor, type, lag days, lag counts in elapsed time
TOWER_LINKS = [
    ('1.1.1', '1.1.2', 'fs', 0), ('1.1.2', '1.1.3', 'fs', 0), ('1.2.1', '1.2.2', 'fs', 0),
    ('1.2.1', '1.2.3', 'ss', 1), ('1.1.3', '2.1.1', 'fs', 0), ('1.2.2', '2.1.1', 'fs', 0),
    ('2.1.1', '2.1.2', 'ss', 2), ('2.1.1', '2.2.1', 'fs', 0), ('2.1.2', '2.2.1', 'ff', 0),
    ('2.2.1', '2.2.2', 'fs', -2), ('2.2.2', '2.2.3', 'ss', 3), ('2.2.3', '2.2.4', 'fs', 0),
    ('2.2.3', '2.2.5', 'ss', 2), ('2.2.4', '3.1.1.1', 'fs', 0), ('3.1.1.1', '3.1.1.2', 'ss', 1),
    ('3.1.1.2', '3.1.1.3', 'fs', 0), ('3.1.1.3', '3.1.2.1', 'fs', 7, True), ('3.1.2.1', '3.1.2.2', 'ss', 1),
    ('3.1.2.2', '3.1.2.3', 'fs', 0), ('3.1.2.3', '3.1.3.1', 'fs', 7, True), ('3.1.3.1', '3.1.3.2', 'ss', 1),
    ('3.1.3.2', '3.1.3.3', 'fs', 0), ('3.1.3.3', '3.2', 'fs', 3), ('3.2', '3.3', 'fs', 0),
    ('3.3', '4.1', 'fs', 0), ('3.2', '4.2', 'fs', 0), ('4.1', '4.3', 'fs', 0), ('4.2', '4.3', 'fs', 0),
    ('4.3', '4.4', 'fs', 0), ('4.3', '5.1', 'fs', 0), ('5.1', '5.2', 'ss', 4), ('5.2', '5.3', 'fs', 0),
    ('5.1', '5.4', 'fs', 0), ('5.3', '5.4', 'ff', 1), ('5.4', '5.5', 'fs', 0),
]

ERP_TASKS = [
    ('1', 'Discovery', 0, {}),
    ('1.1', 'Kick-off workshop', 1, {'users': [('aarav', 100), ('diya', 100)]}),
    ('1.2', 'Process mapping', 6, {'users': [('diya', 100)]}),
    ('1.3', 'Gap analysis', 4, {'users': [('diya', 100), ('meera', 50)]}),
    ('1.4', 'Scope sign-off', 0, {'ms': True}),
    ('2', 'Build', 0, {}),
    ('2.1', 'Configuration', 0, {}),
    ('2.1.1', 'Finance configuration', 8, {'users': [('kabir', 100)]}),
    ('2.1.2', 'Inventory configuration', 6, {'users': [('rohan', 100)]}),
    ('2.1.3', 'Manufacturing configuration', 7, {'users': [('rohan', 100)]}),
    ('2.2', 'Customisation', 0, {}),
    ('2.2.1', 'Custom reports', 5, {'users': [('kabir', 100)]}),
    ('2.2.2', 'Approval workflow', 4, {'users': [('kabir', 50)]}),
    ('2.2.3', 'Label printing', 3, {'users': [('rohan', 100)]}),
    ('2.3', 'Integrations', 0, {}),
    ('2.3.1', 'Bank feed', 3, {'users': [('kabir', 100)]}),
    ('2.3.2', 'E-commerce connector', 6, {'users': [('rohan', 100)]}),
    ('2.3.3', 'Integration review', 0, {'ms': True}),
    ('3', 'Data Migration', 0, {}),
    ('3.1', 'Data extraction', 4, {'users': [('diya', 100)]}),
    ('3.2', 'Data cleansing', 5, {'users': [('diya', 100)]}),
    ('3.3', 'Trial load', 2, {'users': [('kabir', 100)]}),
    ('3.4', 'Final load', 1, {'users': [('kabir', 100)], 'constraint': ('mso', 'start')}),
    ('4', 'Testing', 0, {}),
    ('4.1', 'Test scripts', 4, {'users': [('meera', 100)]}),
    ('4.2', 'System testing', 6, {'users': [('meera', 100), ('kabir', 50)]}),
    ('4.3', 'User acceptance testing', 5, {'users': [('meera', 100), ('diya', 100)]}),
    ('4.4', 'UAT sign-off', 0, {'ms': True}),
    ('5', 'Training', 0, {}),
    ('5.1', 'Train-the-trainer', 2, {'users': [('diya', 100)]}),
    ('5.2', 'End-user training', 5, {'users': [('diya', 100)]}),
    ('6', 'Cutover', 0, {}),
    ('6.1', 'Cutover rehearsal', 1, {'users': [('kabir', 100), ('rohan', 100)]}),
    ('6.2', 'Go-live', 0, {'ms': True, 'constraint': ('snet', 'start')}),
    ('6.3', 'Legacy system shutdown', 1, {'users': [('rohan', 100)]}),
    ('6.4', 'Hypercare', 10, {'users': [('kabir', 100), ('rohan', 50)]}),
]
ERP_LINKS = [
    ('1.1', '1.2', 'fs', 0), ('1.2', '1.3', 'ss', 2), ('1.3', '1.4', 'fs', 0), ('1.4', '2.1.1', 'fs', 0),
    ('1.4', '2.1.2', 'fs', 0), ('2.1.2', '2.1.3', 'ss', 2), ('2.1.1', '2.2.1', 'fs', 0),
    ('2.1.1', '2.2.2', 'fs', 1), ('2.1.2', '2.2.3', 'fs', 0), ('2.1.1', '2.3.1', 'ss', 3),
    ('2.1.2', '2.3.2', 'fs', 0), ('2.3.1', '2.3.3', 'fs', 0), ('2.3.2', '2.3.3', 'fs', 0),
    ('1.4', '3.1', 'fs', 0), ('3.1', '3.2', 'ss', 2), ('3.2', '3.3', 'fs', 0), ('2.1.3', '4.1', 'ss', 3),
    ('4.1', '4.2', 'fs', 0), ('2.3.3', '4.2', 'fs', 0), ('2.2.1', '4.2', 'ff', 1), ('4.2', '4.3', 'fs', 0),
    ('3.3', '4.3', 'fs', 0), ('4.3', '4.4', 'fs', 0), ('4.1', '5.1', 'fs', 0), ('5.1', '5.2', 'fs', 0),
    ('4.4', '6.1', 'fs', 0), ('5.2', '6.1', 'fs', 0), ('6.1', '3.4', 'fs', 0), ('3.4', '6.2', 'fs', 0),
    ('6.2', '6.3', 'sf', 1), ('6.2', '6.4', 'fs', 0),
]

LAUNCH_TASKS = [
    ('1', 'Market Research', 0, {}),
    ('1.1', 'Customer interviews', 5, {'users': [('meera', 100)]}),
    ('1.2', 'Competitor review', 3, {'users': [('meera', 50)]}),
    ('1.3', 'Pricing study', 4, {'users': [('aarav', 100)]}),
    ('1.4', 'Research complete', 0, {'ms': True}),
    ('2', 'Product', 0, {}),
    ('2.1', 'Final specification', 3, {'users': [('diya', 100)]}),
    ('2.2', 'Packaging Design', 0, {}),
    ('2.2.1', 'Concepts', 4, {'users': [('meera', 100)]}),
    ('2.2.2', 'Artwork', 5, {'users': [('meera', 100)]}),
    ('2.2.3', 'Print proofs', 2, {'users': [('rohan', 100)]}),
    ('2.3', 'First production batch', 8, {'users': [('rohan', 100)]}),
    ('2.4', 'Quality check', 2, {'users': [('kabir', 100)]}),
    ('3', 'Marketing', 0, {}),
    ('3.1', 'Campaign plan', 3, {'users': [('aarav', 100)]}),
    ('3.2', 'Content', 0, {}),
    ('3.2.1', 'Website pages', 5, {'users': [('kabir', 100)]}),
    ('3.2.2', 'Product video', 6, {'users': [('meera', 100)]}),
    ('3.2.3', 'Social media kit', 3, {'users': [('meera', 50)]}),
    ('3.2.4', 'Press release', 2, {'users': [('aarav', 50)]}),
    ('3.3', 'Paid ads setup', 2, {'users': [('kabir', 100)]}),
    ('3.4', 'Influencer outreach', 6, {'users': [('diya', 50)]}),
    ('4', 'Sales Enablement', 0, {}),
    ('4.1', 'Sales deck', 3, {'users': [('aarav', 100)]}),
    ('4.2', 'Price list', 1, {'users': [('aarav', 100)]}),
    ('4.3', 'Sales training', 2, {'users': [('diya', 100)]}),
    ('4.4', 'Distributor briefing', 1, {'users': [('aarav', 100)]}),
    ('5', 'Launch', 0, {}),
    ('5.1', 'Launch event preparation', 4, {'users': [('diya', 100), ('rohan', 50)]}),
    ('5.2', 'Launch day', 0, {'ms': True, 'constraint': ('mso', 'start')}),
    ('5.3', 'Post-launch review', 2, {'users': [('aarav', 100), ('diya', 100)]}),
    ('6', 'Operations', 0, {}),
    ('6.1', 'Warehouse stock-up', 3, {'users': [('rohan', 100)]}),
    ('6.2', 'Customer support FAQ', 2, {'users': [('meera', 100)]}),
    ('6.3', 'Returns process', 2, {'users': [('diya', 50)]}),
]
LAUNCH_LINKS = [
    ('1.1', '1.4', 'fs', 0), ('1.2', '1.4', 'fs', 0), ('1.3', '1.4', 'fs', 0), ('1.4', '2.1', 'fs', 0),
    ('2.1', '2.2.1', 'ss', 1), ('2.2.1', '2.2.2', 'fs', 0), ('2.2.2', '2.2.3', 'fs', 0), ('2.2.3', '2.3', 'fs', 0),
    ('2.1', '2.3', 'fs', 2), ('2.3', '2.4', 'ff', 2), ('1.4', '3.1', 'fs', 0), ('3.1', '3.2.1', 'fs', 0),
    ('3.1', '3.2.2', 'fs', 0), ('3.2.2', '3.2.3', 'ss', 2), ('3.2.1', '3.3', 'fs', 0), ('3.1', '3.4', 'ss', 1),
    ('2.4', '5.1', 'fs', 0), ('3.3', '5.1', 'fs', 0), ('4.1', '4.3', 'fs', 0), ('4.2', '4.4', 'fs', 0),
    ('1.3', '4.2', 'fs', 0), ('5.1', '5.2', 'fs', 0), ('5.2', '5.3', 'fs', 5), ('2.4', '6.1', 'fs', 0),
    ('6.1', '5.2', 'fs', 0), ('6.2', '6.3', 'ss', 1),
]


class TkGanttDemo(models.AbstractModel):
    _name = 'tk.gantt.demo'
    _description = 'Gantt Master Demo Data'

    @api.model
    def _load_demo(self):
        if self.env.ref('tk_gantt_neo.demo_project_tower', raise_if_not_found=False):
            return
        self = self.with_context(tk_gantt_source='system', tk_gantt_skip_log=True,
                                 mail_create_nolog=True, mail_notrack=True, tracking_disable=True)
        xmlids = []
        company = self.env.company
        today = datetime.combine(datetime.now(pytz.timezone(TZ)).date(), time(0, 0))

        users = self._demo_users(xmlids)
        site_calendar = self._demo_calendar('Construction Site (Mon–Sat)', 6, xmlids, 'demo_calendar_site')
        office_calendar = self._demo_calendar('Office (Mon–Fri)', 5, xmlids, 'demo_calendar_office')
        crane = self.env['resource.resource'].create({
            'name': 'Tower Crane TC-1',
            'resource_type': 'material',
            'calendar_id': site_calendar.id,
            'company_id': company.id,
            'tz': TZ,
        })
        xmlids.append(('demo_resource_crane', crane))
        # people work on their own calendars: the site crew six days, the office five (the workload
        # compares each person's working time with the work planned for them)
        for key, user in users.items():
            resource = self.env['tk.gantt.assignment']._tk_resource_for_user(user, company)
            resource.write({'calendar_id': (site_calendar if key in SITE_CREW else office_calendar).id, 'tz': TZ})

        # A public holiday on both calendars and three days of time off for Kabir
        tower_start = self._monday(today - timedelta(weeks=5))
        holiday = self._utc(tower_start + timedelta(days=17))
        for calendar in site_calendar | office_calendar:
            self.env['resource.calendar.leaves'].create({
                'name': 'Public Holiday', 'calendar_id': calendar.id, 'company_id': company.id,
                'date_from': holiday, 'date_to': holiday + timedelta(hours=23, minutes=59),
            })
        kabir_resource = self.env['tk.gantt.assignment']._tk_resource_for_user(users['kabir'], company)
        kabir_off = self._utc(tower_start + timedelta(days=24))
        self.env['resource.calendar.leaves'].create({
            'name': 'Kabir – Time Off', 'calendar_id': kabir_resource.calendar_id.id, 'company_id': company.id,
            'resource_id': kabir_resource.id, 'date_from': kabir_off,
            'date_to': kabir_off + timedelta(days=2, hours=23, minutes=59),
        })

        stages = self._demo_stages(xmlids)
        self.env.ref('base.group_user').sudo().write(
            {'implied_ids': [Command.link(self.env.ref('project.group_project_task_dependencies').id)]})

        status_date = self._utc(today)
        specs = {'tower': TOWER_TASKS, 'erp': ERP_TASKS, 'launch': LAUNCH_TASKS}
        tower = self._demo_project('tower', 'Riverside Office Tower', site_calendar, tower_start,
                                   TOWER_TASKS, TOWER_LINKS, users, crane, stages, xmlids, office=office_calendar)
        erp = self._demo_project('erp', 'ERP Rollout – Phase 2', office_calendar,
                                 self._monday(today - timedelta(weeks=2)), ERP_TASKS, ERP_LINKS,
                                 users, crane, stages, xmlids)
        launch = self._demo_project('launch', 'Product Launch Q1', office_calendar,
                                    self._monday(today + timedelta(weeks=1)), LAUNCH_TASKS, LAUNCH_LINKS,
                                    users, crane, stages, xmlids)
        projects = tower | erp | launch
        records = dict(xmlids)
        Scheduler = self.env['tk.gantt.scheduler']

        # 1. the plan, then constraints and the deadline pinned on it
        Scheduler._tk_schedule_projects(projects)
        deadline_field = self.env['project.task']._tk_gantt_date_fields()['deadline']
        for key, spec in specs.items():
            for code, _name, _days, options in spec:
                task = records['demo_task_%s_%s' % (key, code.replace('.', '_'))]
                if options.get('constraint'):
                    constraint_type, anchor = options['constraint']
                    task.write({'tk_constraint_type': constraint_type,
                                'tk_constraint_date': task.tk_start if anchor == 'start' else task.tk_end})
                if options.get('deadline'):
                    task.write({deadline_field: task.tk_end})
        Scheduler._tk_schedule_projects(projects)

        # 2. what is done by today, then the status date
        for project in projects:
            self._demo_progress(project, status_date, stages)
        projects.write({'tk_status_date': status_date})
        Scheduler._tk_schedule_projects(projects)

        # 3. the signed-off plan, then the crane arrives two working days late
        baseline = self.env['tk.gantt.baseline']._tk_capture(tower, name='Contract Baseline')
        xmlids.append(('demo_baseline_tower', baseline))
        formwork = records['demo_task_tower_3_1_1_1']
        formwork.write({
            'tk_constraint_type': 'snet',
            'tk_constraint_date': site_calendar.plan_hours(16, formwork.tk_start, compute_leaves=True),
        })
        Scheduler._tk_schedule_projects(tower)

        self.env['ir.model.data']._update_xmlids([
            {'xml_id': 'tk_gantt_neo.%s' % key, 'record': record, 'noupdate': True} for key, record in xmlids
        ])

    # ------------------------------------------------------------------

    @api.model
    def _demo_users(self, xmlids):
        users = {}
        project_user = self.env.ref('project.group_project_user')
        for key, name, login, group in USERS:
            user = self.env['res.users'].with_context(no_reset_password=True).create({
                'name': name,
                'login': login,
                'password': login,
                'email': '%s@example.com' % login,
                'tz': TZ,
                'groups_id': [Command.set([project_user.id, self.env.ref(group).id])],
            })
            users[key] = user
            xmlids.append(('demo_user_%s' % key, user))
        return users

    @api.model
    def _demo_calendar(self, name, days_per_week, xmlids, xmlid):
        attendances = []
        for day in range(days_per_week):
            attendances += [
                Command.create({'name': 'Morning', 'dayofweek': str(day), 'hour_from': 8, 'hour_to': 12,
                                'day_period': 'morning'}),
                Command.create({'name': 'Afternoon', 'dayofweek': str(day), 'hour_from': 13, 'hour_to': 17,
                                'day_period': 'afternoon'}),
            ]
        calendar = self.env['resource.calendar'].create({
            'name': name, 'tz': TZ, 'company_id': self.env.company.id, 'attendance_ids': attendances,
        })
        xmlids.append((xmlid, calendar))
        return calendar

    @api.model
    def _demo_stages(self, xmlids):
        stages = {}
        for sequence, (key, name, fold) in enumerate([
                ('todo', 'To Do', False), ('progress', 'In Progress', False), ('done', 'Done', True)]):
            stage = self.env['project.task.type'].create({'name': name, 'sequence': sequence, 'fold': fold})
            stages[key] = stage
            xmlids.append(('demo_stage_%s' % key, stage))
        return stages

    @api.model
    def _demo_project(self, key, name, calendar, start, spec, links, users, crane, stages, xmlids, office=None):
        project = self.env['project.project'].create({
            'name': name,
            'tk_calendar_id': calendar.id,
            'date_start': start.date(),
            'date': (start + timedelta(weeks=26)).date(),
            'allow_task_dependencies': True,
            'privacy_visibility': 'employees',
            'type_ids': [Command.set([stage.id for stage in stages.values()])],
            'user_id': users['aarav'].id,
        })
        xmlids.append(('demo_project_%s' % key, project))
        codes = {code for code, *_rest in spec}
        summaries = {code.rpartition('.')[0] for code in codes if '.' in code}

        # tasks, parents first (the spec is in outline order); no dates: the scheduler places them
        tasks = {}
        for sequence, (code, task_name, days, options) in enumerate(spec):
            parent_code = code.rpartition('.')[0]
            tasks[code] = self.env['project.task'].create({
                'name': task_name,
                'project_id': project.id,
                'parent_id': tasks[parent_code].id if parent_code else False,
                'sequence': sequence,
                'tk_duration': days,
                'tk_duration_uom': 'day',
                'tk_is_milestone': bool(options.get('ms')),
                'tk_calendar_id': office.id if office and options.get('office') else False,
                'tk_progress_mode': 'subtask' if code in summaries else 'manual',
                'user_ids': [Command.set([users[user_key].id for user_key, _units in options.get('users', [])])],
                'stage_id': stages['todo'].id,
            })
            xmlids.append(('demo_task_%s_%s' % (key, code.replace('.', '_')), tasks[code]))

        # links (created from Gantt Master: they sync into "Blocked By")
        link_vals = []
        for predecessor, successor, link_type, lag, *elapsed in links:
            link_vals.append({
                'predecessor_task_id': tasks[predecessor].id,
                'successor_task_id': tasks[successor].id,
                'link_type': link_type,
                'lag_value': lag,
                'lag_uom': 'day',
                'lag_calendar_mode': 'elapsed' if elapsed and elapsed[0] else 'working',
            })
        self.env['tk.gantt.link'].create(link_vals)

        # assignment units and the crane
        for code, _task_name, _days, options in spec:
            task = tasks[code]
            for user_key, units in options.get('users', []):
                if units != 100:
                    task.tk_assignment_ids.filtered(lambda a: a.user_id == users[user_key]).units = units
            if options.get('crane'):
                self.env['tk.gantt.assignment'].create({'task_id': task.id, 'resource_id': crane.id})
        return project

    @api.model
    def _demo_progress(self, project, status_date, stages):
        """Tasks planned before today are done; tasks under way get their share of work done."""
        calendar = project.tk_calendar_id
        leaves = self.env['project.task'].search([('project_id', '=', project.id), ('child_ids', '=', False)])
        for task in leaves:
            if not (task.tk_start and task.tk_end) or task.tk_start >= status_date:
                continue
            if task.tk_end <= status_date:
                task.write({'tk_actual_start': task.tk_start, 'tk_actual_finish': task.tk_end, 'tk_progress': 100.0,
                            'stage_id': stages['done'].id, 'state': '1_done'})
            else:
                done = calendar.get_work_hours_count(task.tk_start, status_date, compute_leaves=True)
                task.write({'tk_actual_start': task.tk_start,
                            'tk_progress': 100.0 * done / (task.tk_duration_hours or 1.0),
                            'stage_id': stages['progress'].id})

    # --- date helpers: naive UTC in, naive UTC out -----------------------

    @api.model
    def _monday(self, day):
        return day - timedelta(days=day.weekday())

    @api.model
    def _utc(self, local_naive):
        """Naive local (TZ) datetime -> naive UTC datetime."""
        return pytz.timezone(TZ).localize(local_naive).astimezone(pytz.utc).replace(tzinfo=None)
