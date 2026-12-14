# Translations of the ISO Compliance add-ons

Arabic, Spanish, French and German (decisions D15, D54, D71) for the core, every add-on (Community and Enterprise
bridges, AI) and the standards add-ons (clause titles, guidance, checklist questions). Not part of any add-on: these
are the working files that produce `<add-on>/i18n/*.po`.

- `strings.json`: index → English source of every string translated so far, shared by all add-ons (a string used by
  several add-ons is translated once).
- `GLOSSARY.md`: the ISO terms each language must use (official national ISO 9001 / 14001 / 45001 / 19011 wording).
- `work/<lang>_partN.json`: index → translation. Parts 1–5: the core (Phases 0–4); 6: the Phase 5 add-ons and new
  core strings; 7: the standards add-ons; 8: the Phase 5 widgets; 9: the Phase 6 Enterprise add-ons and AI (the AI
  tools' descriptions, written for the model, stay English); 10: Phase 6 fixes (offline score, independence message); 11: the Settings page of the merged core (D88); 12: the connection labels ("... Connection"). 13: manual testing round 1 fixes; 14: the redesign (theme, dashboard, boards, runner, readiness, portal pages); 15: the website "Report a problem" page; 16: the dashboard, the reorganised menus and the redesigned PDF reports (2026-11-24). 17: plain words on the trail, signature, settings change and disposal screens, the stopped-job message (2026-11-25). 18: dashboard figure fixes and the reason-only Confirm window (2026-12-03). `work/source_partN.json` holds the English handed
  to the translators.
- `build_po.py`: builds `<lang>.po` from an add-on's template and the parts; drops a translation whose placeholders
  (`%(name)s`, `%s`, `%.1f`, `{{ }}`) or HTML tags differ from the source, so Odoo shows English instead.
- `i18n.conf`, `i18n_ee.conf`: addons path (Community, or with `ent_20`) and database port for `odoo-bin i18n export -c`.

After strings change, from `/Users/apple/Workspace/odoo-20.0`, on the databases a Gate run leaves (`claude_test_iso20_demo`
with every Community add-on, `claude_test_iso20_ee` with the Enterprise ones):

```bash
CE="tk_iso_compliance tk_iso_compliance_product tk_iso_compliance_sale_purchase tk_iso_compliance_stock
    tk_iso_compliance_mrp tk_iso_compliance_hr tk_iso_compliance_maintenance tk_iso_compliance_survey
    tk_iso_compliance_website tk_iso_compliance_spreadsheet"   # the core includes the standards and EHS (D88)
EE="tk_iso_compliance_quality tk_iso_compliance_helpdesk tk_iso_compliance_documents tk_iso_compliance_knowledge
    tk_iso_compliance_sign tk_iso_compliance_esg tk_iso_compliance_planning tk_iso_compliance_gantt tk_iso_compliance_ai"
export_po() {  # $1 config, $2 database, $3 add-on
  ./odoo-bin i18n export -c dev-apps/iso_compliance/tools/i18n/$1 -d $2 -o dev-apps/iso_compliance/$3/i18n/$3.pot $3
  (cd dev-apps/iso_compliance && python3 tools/i18n/build_po.py $3/i18n/$3.pot $3/i18n de fr es ar)
}
for m in $CE; do export_po i18n.conf claude_test_iso20_demo $m; done
for m in $EE; do export_po i18n_ee.conf claude_test_iso20_ee $m; done   # the Enterprise Gate database
```


Then load the languages and check the log has no warning (a broken `.po` line is logged, not raised):

```bash
./odoo-bin i18n loadlang -c dev-apps/iso_compliance/tools/i18n/i18n_ee.conf -d claude_test_iso20_ee -l de_DE fr_FR es_ES ar_001
```

The one expected warning, "Ignoring not found languages: de_DE, …", is an Odoo 20 CLI quirk: it finds the languages by
`code` but warns by comparing with `iso_code`; they load.

`build_po.py` reports the strings that have no translation yet ("missing"). Add them to `strings.json` with new
indexes, translate them in a new `work/<lang>_partN.json` per language (follow the glossary), and run it again.
