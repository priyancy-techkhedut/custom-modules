# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""AI suggestions and a few weeks of audits for the store screenshots of slide 13 (never module data). From /Users/apple/Workspace/odoo-18.0:

    ./odoo-bin shell -d <demo db> --addons-path=odoo/addons,addons,ent_18,dev-apps/iso_compliance --db_port=5433 \
        < dev-apps/iso_compliance/tools/store/seed_ai_shots.py
"""
S = env["tk.iso.ai.suggestion"]
ref = env.ref
ncs = env["tk.iso.nonconformity"].search([], order="id", limit=4)
clauses = env["tk.iso.clause"].search([("number", "in", ("8.7", "10.2", "8.4.1"))], limit=3)
processes = env["tk.iso.process"].search([], limit=2)
triage = ref("tk_iso_compliance_ai.ai_agent_tk_iso_ncr_triage").id
responder = ref("tk_iso_compliance_ai.ai_agent_tk_iso_complaint_responder").id
drafter = ref("tk_iso_compliance_ai.ai_agent_tk_iso_mr_drafter").id
for i, nc in enumerate(ncs):
    S._tk_iso_propose(nc._name, nc.id, "value", "severity", "major" if i % 2 == 0 else "minor",
                      explanation=["The defect reached the customer and affects the product's function.",
                                   "Isolated, caught at incoming inspection, no customer impact.",
                                   "Recurs on three lots in two months; the corrective action was not effective.",
                                   "A documentation gap with no effect on product conformity."][i], agent_id=triage)
    if clauses:
        S._tk_iso_propose(nc._name, nc.id, "value", "clause_ids", ",".join(str(c) for c in clauses[: 1 + i % 2].ids),
                          explanation="Control of nonconforming outputs; the corrective action follows 10.2.",
                          agent_id=triage)
    if processes and i < 2:
        S._tk_iso_propose(nc._name, nc.id, "value", "process_id", str(processes[i % len(processes)].id),
                          explanation="The defect was found at, and caused by, this process.", agent_id=triage)
complaint = env["tk.iso.complaint"].search([], limit=1)
if complaint:
    S._tk_iso_propose(complaint._name, complaint.id, "text", "response",
                      text="<p>Thank you for telling us. We have replaced the affected parts and changed our final "
                           "inspection so this cannot happen again.</p>",
                      explanation="Polite, states the correction and the corrective action.", agent_id=responder)
review = env["tk.iso.management.review"].search([], limit=1)
if review:
    S._tk_iso_propose(review._name, review.id, "text", "conclusion",
                      text="<p>The quality management system remains suitable, adequate and effective.</p>",
                      explanation="Summarises the inputs reviewed.", agent_id=drafter)
# the audit schedule: a few weeks of multi-day audits, so the Gantt shot is not empty
from datetime import timedelta
from odoo import fields
today = fields.Date.today()
Audit = env["tk.iso.audit"]
drafts = Audit.search([("state", "=", "draft")], order="id")
schedule = [(1, 2, None, None), (3, 4, None, None),
            (8, 9, "Process audit: warehouse and dispatch", "first"),
            (10, 11, "Supplier audit: Castings Ltd", "second"),
            (15, 16, "Process audit: maintenance and calibration", "first"),
            (22, 24, "Certification audit, stage 2", "third")]
for i, (start, end, title, party) in enumerate(schedule):
    vals = {"date_start": today + timedelta(days=start), "date_end": today + timedelta(days=end)}
    if title:
        drafts[:1].copy(dict(vals, title=title, party=party))
    elif i < len(drafts):
        drafts[i].write(vals)
# planned audits show coloured in the Gantt: the demo lead auditor leads them
from odoo.fields import Command
# the lead: a qualified internal user who owns none of the audited processes (independence, ISO 19011)
owners = env["tk.iso.process"].search([]).owner_id
leads = env["res.users"].search([("share", "=", False), ("id", "not in", owners.ids)])
for audit in Audit.search([("state", "=", "draft"), ("date_start", "!=", False)]):
    try:
        with env.cr.savepoint():
            if not audit.team_ids and leads:
                audit.team_ids = [Command.create({"user_id": leads[0].id, "role": "lead"})]
            audit.action_plan()
    except Exception as error:
        print(audit.name, "stays draft:", error)
env.cr.commit()
print("suggestions:", S.search_count([]), "audits:", Audit.search_count([]))
