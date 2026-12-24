# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Knowledge (plan 15.2, item 8): the resort's procedures where the work is done.

A housekeeping checklist has its standard operating procedure (an article): the task shows it, and so does the staff
app on the phone (How to do it). An activity has its safety briefing: the guide opens it from the session. The app
starts a "Resort SOPs" workspace (readable by every employee, written by the administrator) with a first version of
each procedure, which the resort rewrites in its own words."""
from odoo import api, fields, models

ARTICLE_DOMAIN = [('is_template', '=', False), ('is_article_item', '=', False)]


class TkResortHkChecklist(models.Model):
    _inherit = 'tk.resort.hk.checklist'

    tk_sop_article_id = fields.Many2one(
        'knowledge.article', string='Procedure', domain=ARTICLE_DOMAIN,
        help="The standard operating procedure (Knowledge): how this kind of task is done, shown with the task and "
             "on the staff app.")

    @api.model
    def _tk_link_sops(self):
        """The first procedures on the app's checklists, when the resort has not chosen its own."""
        for checklist, article in (('hk_checklist_departure', 'knowledge_sop_departure'),
                                   ('hk_checklist_stayover', 'knowledge_sop_stayover'),
                                   ('hk_checklist_arrival', 'knowledge_sop_arrival')):
            checklist = self.env.ref(f'tk_resort.{checklist}', raise_if_not_found=False)
            article = self.env.ref(f'tk_resort_enterprise.{article}', raise_if_not_found=False)
            if checklist and article and not checklist.tk_sop_article_id:
                checklist.tk_sop_article_id = article
        return True


class TkResortHkTask(models.Model):
    _inherit = 'tk.resort.hk.task'

    tk_sop_article_id = fields.Many2one('knowledge.article', string='Procedure', compute='_compute_tk_sop_article_id')

    @api.depends('kind', 'unit_type_id')
    def _compute_tk_sop_article_id(self):
        Checklist = self.env['tk.resort.hk.checklist']
        for task in self:
            checklist = Checklist._tk_steps_for(task.kind, task.unit_type_id).checklist_id[:1]
            task.tk_sop_article_id = checklist.tk_sop_article_id

    def _tk_guide_url(self):
        article = self.tk_sop_article_id
        return f'/knowledge/article/{article.id}' if article else super()._tk_guide_url()

    def action_tk_open_sop(self):
        self.ensure_one()
        return self.tk_sop_article_id.action_home_page()


class TkResortActivity(models.Model):
    _inherit = 'tk.resort.activity'

    tk_briefing_article_id = fields.Many2one(
        'knowledge.article', string='Safety Briefing', domain=ARTICLE_DOMAIN,
        help="What the guide tells the guests before the start (Knowledge), opened from each session.")


class TkResortActivitySession(models.Model):
    _inherit = 'tk.resort.activity.session'

    tk_briefing_article_id = fields.Many2one(related='activity_id.tk_briefing_article_id')

    def action_tk_open_briefing(self):
        self.ensure_one()
        return self.tk_briefing_article_id.action_home_page()
