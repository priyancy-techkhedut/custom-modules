# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance | ISO 9001 | ISO 14001 | ISO 45001 | Integrated Management System",
    'summary': """ISO management system with edition transitions, audits, NCR, CAPA and a sealed audit trail""",
    'description': """
     - ISO 9001, ISO 14001 and ISO 45001 in their 2015 and 2026 editions, with clause crosswalks and transition assessments.
     - Context, interested parties, processes, risks, opportunities, objectives and planned changes.
     - Controlled documents with approval routes, competence and training, calibration with out-of-tolerance impact.
     - Non-conformities, root cause, CAPA with measured effectiveness, complaints and supplier corrective actions.
     - Audit programmes, findings, management review, KPIs and an auditor evidence pack.
     - Electronic signatures, record locks and a sealed, tamper-evident audit trail.
     - Environment (ISO 14001) and occupational health and safety (ISO 45001), switched on in Settings: environmental
       aspects, hazards, incidents, worker consultation, compliance obligations and emergency plans.
     - Connections with Odoo apps (Sales, Purchase, Inventory, Manufacturing, Employees, Maintenance, Surveys,
       Website, Dashboards) that install by themselves or from Settings.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['mail', 'project', 'portal', 'resource', 'uom'],
    'data': [
        # Security
        'security/groups.xml',
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        # Data
        'data/sequence.xml',
        'data/activity_types.xml',
        'data/signature_meaning_data.xml',
        'data/company_data.xml',
        'data/ir_cron.xml',
        'data/mail_templates.xml',
        'data/portal_entry_data.xml',
        'data/ehs_sequence.xml',
        'data/ems_sequence.xml',
        'data/ohs_sequence.xml',
        'data/ehs_ir_cron.xml',
        'data/ehs_company_data.xml',
        'data/ems_company_data.xml',
        'data/ohs_company_data.xml',
        # Standards: clauses of each edition, checklists, crosswalks
        'data/standards/iso_9001/standard_data.xml',
        'data/standards/iso_9001/clauses_2015.xml',
        'data/standards/iso_9001/clauses_2026.xml',
        'data/standards/iso_9001/checklist_2015.xml',
        'data/standards/iso_9001/checklist_2026.xml',
        'data/standards/iso_9001/crosswalk_2015_2026.xml',
        'data/standards/iso_14001/standard_data.xml',
        'data/standards/iso_14001/clauses_2015.xml',
        'data/standards/iso_14001/clauses_2026.xml',
        'data/standards/iso_14001/checklist_2015.xml',
        'data/standards/iso_14001/checklist_2026.xml',
        'data/standards/iso_14001/crosswalk_2015_2026.xml',
        'data/standards/iso_45001/standard_data.xml',
        'data/standards/iso_45001/clauses_2018.xml',
        'data/standards/iso_45001/checklist_2018.xml',
        # Wizard
        'wizard/iso_sign_wizard_view.xml',
        'wizard/iso_transition_wizard_view.xml',
        'wizard/iso_concern_wizard_view.xml',
        'wizard/iso_document_compare_wizard_view.xml',
        # Views
        'views/iso_audit_log_view.xml',
        'views/iso_audit_seal_view.xml',
        'views/iso_anchor_view.xml',
        'views/iso_signature_view.xml',
        'views/iso_standard_view.xml',
        'views/iso_company_standard_view.xml',
        'views/iso_readiness_view.xml',
        'views/iso_transition_view.xml',
        'views/iso_context_view.xml',
        'views/iso_risk_view.xml',
        'views/iso_planning_view.xml',
        'views/iso_document_view.xml',
        'views/iso_competence_view.xml',
        'views/iso_equipment_view.xml',
        'views/iso_nonconformity_view.xml',
        'views/iso_rca_view.xml',
        'views/iso_capa_view.xml',
        'views/iso_complaint_view.xml',
        'views/iso_supplier_view.xml',
        'views/res_partner_view.xml',
        'views/iso_audit_view.xml',
        'views/iso_management_review_view.xml',
        'views/iso_kpi_view.xml',
        'views/iso_evidence_view.xml',
        'views/iso_reporting_view.xml',
        'views/portal_templates.xml',
        'views/speak_up_templates.xml',
        'views/res_config_settings_view.xml',
        'views/iso_obligation_view.xml',
        'views/iso_emergency_view.xml',
        'views/iso_env_aspect_view.xml',
        'views/iso_ohs_view.xml',
        # Report
        'report/iso_report_layout.xml',
        'report/iso_reports.xml',
        'report/iso_ems_reports.xml',
        'report/iso_report_standards.xml',
        'report/iso_report_operation.xml',
        'report/iso_report_evaluation.xml',
        # Menu
        'views/menus.xml',
        'views/ehs_menus.xml',
    ],
    'demo': [
        'demo/iso_demo.xml',
        'demo/iso_9001_demo.xml',
        'demo/ehs_demo.xml',
        'demo/ems_demo.xml',
        'demo/ohs_demo.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'tk_iso_compliance/static/src/portal/iso_portal.scss',
            'tk_iso_compliance/static/src/portal/iso_portal.js',
        ],
        'web.report_assets_common': [
            'tk_iso_compliance/static/src/report/iso_report.scss',
        ],
        'web.assets_backend': [
            'tk_iso_compliance/static/src/backend/iso_theme.js',
            'tk_iso_compliance/static/src/scss/iso_ui.scss',
            'tk_iso_compliance/static/src/scss/iso_backend.scss',
            'tk_iso_compliance/static/src/fields/*',
            'tk_iso_compliance/static/src/dashboard/*',
            'tk_iso_compliance/static/src/views/*',
        ],
    },
    'images': ['static/description/banner.png'],
    'license': 'OPL-1',
    'installable': True,
    'application': True,
    'auto_install': False,
    'price': 499.00,
    'currency': 'USD',
}
