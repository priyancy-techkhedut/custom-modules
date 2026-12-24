# ISO Compliance (Odoo 18)

All-in-one ISO management system for Odoo 18: ISO 9001, ISO 14001 and ISO 45001 in their 2015 and 2026 editions,
edition transitions, controlled documents, risks and opportunities, nonconformities, root cause analysis and
corrective actions, complaints, supplier quality, audits, management review, environment and health and safety,
electronic signatures, a sealed audit trail, a dashboard and 16 print-ready ISO reports.

`tk_iso_master` is a package, not a working app. Its `iso_addons/` folder holds the 18 ISO Compliance
modules. Installing the `tk_iso_master` module on its own adds no features.

## Install

### Before you begin

- Odoo **18.0**, Community or Enterprise.
- No extra Python packages: everything the modules use comes with Odoo 18.

### Steps

1. Unzip `tk_iso_master`.
2. Copy **every folder inside `tk_iso_master/iso_addons/`** into your custom addons folder (a folder
   already in your `addons_path`). The ISO modules must sit directly in that folder, next to your other modules:

   ```text
   custom_addons/
   ├── tk_iso_compliance/
   ├── tk_iso_compliance_documents/
   ├── tk_iso_compliance_esg/
   ├── ...
   └── tk_iso_compliance_website/
   ```

   Odoo does not look inside sub-folders, so leaving them in `tk_iso_master/iso_addons/` hides them.
   Instead of copying, you can add the full path of `iso_addons` to `addons_path` in your Odoo configuration file.
   Do one or the other, not both, so that each module exists only once on the addons path.
3. Restart the Odoo server.
4. Activate developer mode: **Settings ▸ Developer Tools ▸ Activate the developer mode**.
5. Go to **Apps ▸ Update Apps List** and click **Update**.
6. In **Apps**, search for **ISO Compliance** (`tk_iso_compliance`) and click **Activate**.

The connections install by themselves when the Odoo app they connect to is installed, before or after ISO
Compliance (see the tables below). You can also tick them in **ISO Compliance ▸ Configuration ▸ Settings**, which
installs the Odoo app and the connection together. Environment (ISO 14001) and Health and Safety (ISO 45001) are
switches in the same Settings page. You do not need to install the `tk_iso_master` package module itself.

From the command line, the same install is:

```bash
./odoo-bin -c /etc/odoo/odoo.conf -d <database> -i tk_iso_compliance --stop-after-init
```

**Odoo.sh:** put the 18 module folders at the root of your repository (Odoo.sh adds the repository root to the addons
path), push, then install **ISO Compliance** from **Apps**.

## Modules

### The app

| Module | Adds |
|--------|------|
| `tk_iso_compliance` | The ISO Compliance app: standards and editions, transitions, readiness, context and processes, risks and opportunities, objectives and KPIs, controlled documents, competence and calibration, nonconformities, root cause analysis, corrective actions, complaints, suppliers, audits, management review, environment, health and safety, signatures, the sealed audit trail, the dashboard and the reports |

### Connections to Odoo Community apps

| Module | Adds | Installs by itself with |
|--------|------|-------------------------|
| `tk_iso_compliance_product` | Products on nonconformities, dispositions and complaints; product categories as supplier scope | Products |
| `tk_iso_compliance_sale_purchase` | Complaints and nonconformities on orders; purchase orders checked against the approved supplier list | Sales and Purchase |
| `tk_iso_compliance_stock` | Lots on nonconformities, quarantine, dispositions carried out as scrap, returns and rework transfers | Inventory |
| `tk_iso_compliance_mrp` | Raise a nonconformity from a manufacturing order; its nonconformities on the order | Manufacturing |
| `tk_iso_compliance_hr` | Roles linked to job positions, qualifications from employee skills, competence on the employee | Employees (Skills) |
| `tk_iso_compliance_maintenance` | Calibrations scheduled as preventive maintenance requests | Maintenance |
| `tk_iso_compliance_survey` | Satisfaction survey after a complaint, a quality culture survey, their scores as KPIs | Surveys |
| `tk_iso_compliance_website` | Public complaint form and the speak-up page on your website | Website |
| `tk_iso_compliance_spreadsheet` | A ready-made quality dashboard in Odoo Dashboards | Dashboards |

### Connections to Odoo Enterprise apps

| Module | Adds | Installs by itself with |
|--------|------|-------------------------|
| `tk_iso_compliance_quality` | Nonconformities from failed quality checks and alerts, the vendor quality rate in supplier evaluations, calibrated equipment on control points | Quality |
| `tk_iso_compliance_helpdesk` | Escalate a ticket to a customer complaint; its status on the ticket | Helpdesk |
| `tk_iso_compliance_documents` | Effective controlled documents in the Documents app, read-only, a folder per document type | Documents |
| `tk_iso_compliance_knowledge` | Effective procedures and work instructions as read-only Knowledge articles | Knowledge |
| `tk_iso_compliance_sign` | Approve controlled documents with Odoo Sign; the signed PDF is kept on the version | Sign |
| `tk_iso_compliance_planning` | Audit teams and calibrations planned as shifts | Planning |
| `tk_iso_compliance_gantt` | Audit schedule and calibration schedule as Gantt charts | Gantt view (Enterprise) |
| `tk_iso_compliance_esg` | Carbon emissions (scope 1, 2 and 3) recorded in ISO Compliance as KPIs for ISO 14001 objectives; Odoo 18 has no ESG app, so none is needed | Not automatic: install it from **Apps** |

Every module depends on `tk_iso_compliance`. On Odoo Community the Enterprise connections stay uninstalled; they do
no harm in the addons folder.

## Languages

English, Arabic, Spanish, French and German.

## Support

- Support: info@techkhedut.com · https://www.techkhedut.com
