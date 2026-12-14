#!/bin/bash
# Phase gate: three fresh installs on PostgreSQL 16: the core without demo; every add-on with demo (claude_test_iso19_demo, the
# manual-test database); every add-on with the Enterprise web client. Each add-on alone, and uninstalls: isolation.sh.
S=${S:-/tmp/iso_gate_logs}; mkdir -p $S
cd /Users/apple/Workspace/odoo-19.0
# macOS: tours start Chrome without the Keychain, or a fresh profile's first cookie can stall (chrome_mock_keychain.sh)
[ "$(uname)" = Darwin ] && export ODOO_BROWSER_BIN=${ODOO_BROWSER_BIN:-$PWD/dev-apps/iso_compliance/tools/dev/chrome_mock_keychain.sh}
CORE=/tk_iso_compliance,/test_tk_iso_compliance
ADDONS=/tk_iso_compliance_product,/tk_iso_compliance_sale_purchase,/tk_iso_compliance_stock,/tk_iso_compliance_mrp,/tk_iso_compliance_hr,/tk_iso_compliance_maintenance,/tk_iso_compliance_survey,/tk_iso_compliance_website,/tk_iso_compliance_spreadsheet
# the Odoo apps the add-ons connect to (installing them brings in the bridges); Enterprise adds its own (and AI, opt-in)
EE_ADDONS=/tk_iso_compliance_quality,/tk_iso_compliance_helpdesk,/tk_iso_compliance_documents,/tk_iso_compliance_knowledge,/tk_iso_compliance_sign,/tk_iso_compliance_esg,/tk_iso_compliance_planning,/tk_iso_compliance_gantt,/tk_iso_compliance_ai
EE_TARGETS=quality_control,helpdesk,documents,knowledge,sign,esg,planning,tk_iso_compliance_ai
TARGETS=sale,purchase,stock,mrp,hr_skills,maintenance,survey,website,spreadsheet_dashboard
T=(--test-tags $CORE --stop-after-init --db_port=5433)
for db in claude_test_iso19_nodemo claude_test_iso19_demo claude_test_iso19_ee; do dropdb -p 5433 --if-exists $db; done
./odoo-bin -d claude_test_iso19_nodemo --addons-path=odoo/addons,addons,dev-apps/iso_compliance -i tk_iso_compliance,test_tk_iso_compliance "${T[@]}" --http-port=8391 > $S/gate_nodemo.log 2>&1
./odoo-bin -d claude_test_iso19_demo --addons-path=odoo/addons,addons,dev-apps/iso_compliance -i tk_iso_compliance,test_tk_iso_compliance,$TARGETS --with-demo --test-tags $CORE,$ADDONS --stop-after-init --db_port=5433 --http-port=8391 > $S/gate_demo.log 2>&1
./odoo-bin -d claude_test_iso19_ee --addons-path=odoo/addons,addons,ent_19,dev-apps/iso_compliance -i web_enterprise,tk_iso_compliance,test_tk_iso_compliance,$TARGETS,$EE_TARGETS --test-tags $CORE,$ADDONS,$EE_ADDONS --stop-after-init --db_port=5433 --http-port=8392 > $S/gate_ee.log 2>&1
for f in gate_nodemo gate_demo gate_ee; do
  echo "== $f"
  grep -E "tests when loading|odoo.tests.stats: (tk_|test_tk)" $S/$f.log
  echo "warnings/errors: $(grep -cE ' (WARNING|ERROR|CRITICAL) ' $S/$f.log)"
done
