# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Expected model-level access per ISO group: letters of "crud" each group may do.

``matrix(**grants)`` takes what each group is granted directly (as in ir.access.csv) and adds what it
inherits through implied groups (manager implies auditor, process owner and document controller;
admin implies manager). Every new model gets a line here in the phase that adds it;
``test_access_matrix`` fails for a model that is missing.
"""
ALL_GROUPS = ("reader", "user", "process_owner", "doc_controller", "auditor", "top_management", "manager", "admin")
IMPLIED = {
    "reader": {"reader"},
    "user": {"user", "reader"},
    "process_owner": {"process_owner", "user", "reader"},
    "doc_controller": {"doc_controller", "user", "reader"},
    "auditor": {"auditor", "user", "reader"},
    "top_management": {"top_management", "reader"},
    "manager": {"manager", "auditor", "process_owner", "doc_controller", "user", "reader"},
    "admin": {"admin", "manager", "auditor", "process_owner", "doc_controller", "user", "reader"},
}


def matrix(**grants):
    return {
        group: "".join(letter for letter in "crud"
                       if any(letter in grants.get(implied, "") for implied in IMPLIED[group]))
        for group in ALL_GROUPS
    }


LIBRARY = matrix(reader="r", admin="crud")

ACCESS_MATRIX = {
    # Phase 0: integrity
    "tk.iso.audit.log": matrix(auditor="r"),
    "tk.iso.audit.seal": matrix(auditor="r"),
    "tk.iso.anchor": matrix(admin="r"),
    "tk.iso.signature": matrix(reader="r"),
    "tk.iso.signature.attempt": matrix(admin="r"),
    "tk.iso.signature.meaning": matrix(reader="r", admin="cru"),
    "tk.iso.sign.wizard": matrix(reader="crud"),
    # Phase 1: standards engine
    "tk.iso.standard": LIBRARY,
    "tk.iso.standard.edition": LIBRARY,
    "tk.iso.clause": LIBRARY,
    "tk.iso.clause.map": LIBRARY,
    "tk.iso.company.standard": matrix(reader="r", manager="cru", admin="d"),
    "tk.iso.clause.applicability": matrix(reader="r", user="u", manager="crud"),
    "tk.iso.readiness": matrix(reader="r"),
    "tk.iso.clause.evidence": matrix(reader="r"),
    "tk.iso.transition.assessment": matrix(reader="r", manager="cru", admin="d"),
    "tk.iso.transition.line": matrix(reader="r", user="u", manager="crud"),
    "tk.iso.transition.wizard": matrix(manager="crud"),
    # Phase 1: context and planning
    "tk.iso.context.issue": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.interested.party": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.interested.party.need": matrix(reader="r", process_owner="crud"),
    "tk.iso.process": matrix(reader="r", process_owner="u", manager="crud"),
    "tk.iso.process.io": matrix(reader="r", process_owner="crud"),
    "tk.iso.policy": matrix(reader="r", top_management="ru", manager="cru", admin="d"),
    "tk.iso.risk.matrix": matrix(reader="r", manager="crud"),
    "tk.iso.risk.matrix.band": matrix(reader="r", manager="crud"),
    "tk.iso.risk": matrix(reader="r", user="cu", top_management="u", manager="crud"),
    "tk.iso.opportunity": matrix(reader="r", user="cu", manager="crud"),
    "tk.iso.objective": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.objective.plan": matrix(reader="r", process_owner="crud"),
    "tk.iso.objective.measurement": matrix(reader="r", process_owner="crud"),
    "tk.iso.change.request": matrix(reader="r", user="cu", top_management="u", manager="crud"),
    "tk.iso.change.impact": matrix(reader="r", user="crud"),
    "tk.iso.concern": matrix(user="ru", manager="cru", admin="d"),
    "tk.iso.concern.dialogue": matrix(user="cr"),
    "tk.iso.concern.wizard": matrix(reader="crud"),
    # Phase 2: documents
    "tk.iso.document.type": matrix(reader="r", doc_controller="cru", admin="d"),
    "tk.iso.approval.route": matrix(reader="r", doc_controller="cru", admin="d"),
    "tk.iso.approval.route.step": matrix(reader="r", doc_controller="crud"),
    "tk.iso.delegation": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.document": matrix(reader="r", doc_controller="cru", manager="d"),
    "tk.iso.document.version": matrix(reader="r", user="ru", process_owner="cru", doc_controller="cru", manager="d"),
    "tk.iso.document.approval": matrix(reader="r", manager="crud"),
    "tk.iso.document.ack": matrix(reader="r", manager="crud"),
    "tk.iso.document.distribution": matrix(reader="r", doc_controller="crud"),
    "tk.iso.retention.rule": matrix(manager="r", admin="crud"),
    "tk.iso.document.compare.wizard": matrix(reader="crud"),
    # Phase 2: competence, communication, equipment
    "tk.iso.role": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.competence": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.competence.requirement": matrix(reader="r", process_owner="crud"),
    "tk.iso.qualification": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.competence.matrix": matrix(user="r"),
    "tk.iso.auditor.qualification": matrix(reader="r", manager="crud"),
    "tk.iso.training.session": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.communication": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.equipment": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.calibration": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.oot.assessment": matrix(reader="r", user="cru", manager="crud"),
    # Phase 3: operation
    "tk.iso.cost.entry": matrix(top_management="r", manager="crud"),
    "tk.iso.nonconformity": matrix(reader="cr", user="cru", top_management="r", manager="crud"),
    "tk.iso.nc.disposition": matrix(reader="r", user="crud"),
    "tk.iso.rca": matrix(user="cru", top_management="r", manager="crud"),
    "tk.iso.rca.cause": matrix(user="crud", top_management="r"),
    "tk.iso.capa": matrix(user="cru", top_management="r", manager="crud"),
    "tk.iso.capa.ageing": matrix(user="r", top_management="r"),
    "tk.iso.capa.iteration": matrix(user="r", top_management="r"),
    "tk.iso.complaint": matrix(user="cru", top_management="r", manager="crud"),
    "tk.iso.supplier.approval": matrix(reader="r", auditor="cru", manager="crud"),
    "tk.iso.supplier.certificate": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.supplier.evaluation": matrix(user="r", top_management="r", auditor="cru", manager="crud"),
    "tk.iso.scar": matrix(user="cru", top_management="r", manager="crud"),
    # Phase 4: check
    "tk.iso.audit.checklist": matrix(reader="r", auditor="cru", manager="crud"),
    "tk.iso.audit.checklist.question": matrix(reader="r", auditor="crud"),
    "tk.iso.audit.programme": matrix(reader="r", auditor="cru", manager="crud"),
    "tk.iso.audit": matrix(reader="r", auditor="cru", manager="crud"),
    "tk.iso.audit.team": matrix(reader="r", auditor="crud"),
    "tk.iso.audit.line": matrix(reader="r", auditor="crud"),
    "tk.iso.audit.finding": matrix(reader="r", auditor="cru", manager="crud"),
    "tk.iso.management.review": matrix(user="r", top_management="cru", manager="crud"),
    "tk.iso.mr.input": matrix(user="r", top_management="crud", manager="crud"),
    "tk.iso.mr.output": matrix(user="r", top_management="crud", manager="crud"),
    "tk.iso.kpi": matrix(reader="r", manager="crud"),
    "tk.iso.kpi.snapshot": matrix(user="r", top_management="r"),
    "tk.iso.job": matrix(manager="cru"),
    "tk.iso.evidence.pack.wizard": matrix(manager="crud"),
    "tk.iso.evidence.share": matrix(manager="cru", admin="d"),
    "tk.iso.evidence.share.wizard": matrix(manager="crud"),
    "tk.iso.disposal.request": matrix(manager="cru", admin="d"),
    "tk.iso.settings.change": matrix(admin="cru"),
    "tk.iso.document.import.wizard": matrix(doc_controller="crud"),
    # environment, health and safety (ISO 14001, ISO 45001)
    "tk.iso.compliance.obligation": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.compliance.evaluation": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.emergency.plan": matrix(reader="r", process_owner="cru", manager="crud"),
    "tk.iso.emergency.drill": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.env.aspect": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.ohs.hazard": matrix(reader="r", user="cru", manager="crud"),
    "tk.iso.ohs.control": matrix(reader="r", user="crud"),
    "tk.iso.ohs.incident": matrix(reader="cr", user="cru", manager="crud"),
    "tk.iso.ohs.consultation": matrix(reader="r", user="cru", manager="crud"),
}
