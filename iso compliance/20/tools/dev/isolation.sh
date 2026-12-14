#!/bin/bash
# Gate 4: every add-on installs with only its target (no demo), passes its tests and uninstalls cleanly; then
# everything together with demo, all tests, and a full uninstall.  Usage: S=/tmp/iso_isolation_logs bash isolation.sh [case...]
S=${S:-/tmp/iso_isolation_logs}; mkdir -p $S
cd /Users/apple/Workspace/odoo-20.0
# macOS: tours start Chrome without the Keychain, or a fresh profile's first cookie can stall (chrome_mock_keychain.sh)
[ "$(uname)" = Darwin ] && export ODOO_BROWSER_BIN=${ODOO_BROWSER_BIN:-$PWD/dev-apps/iso_compliance/tools/dev/chrome_mock_keychain.sh}
PY=~/.pyenv/versions/3.12.2/bin/python3
A=(--addons-path=odoo/addons,addons,dev-apps/iso_compliance --db_port=5433 --http-port=8391)
A_EE=(--addons-path=odoo/addons,addons,ent_20,dev-apps/iso_compliance --db_port=5433 --http-port=8391)
CHECK=dev-apps/iso_compliance/tools/dev/uninstall_check.py
BRIDGES=tk_iso_compliance_website,tk_iso_compliance_survey,tk_iso_compliance_spreadsheet,tk_iso_compliance_maintenance,tk_iso_compliance_hr,tk_iso_compliance_mrp,tk_iso_compliance_stock,tk_iso_compliance_sale_purchase,tk_iso_compliance_product
ALL_TESTS=/tk_iso_compliance,/test_tk_iso_compliance,/${BRIDGES//,/,/}

# name | modules to install | add-ons whose tests run and which are uninstalled (empty: no tests, uninstall the core)
CASES=(
  "core|tk_iso_compliance|"
  "product|tk_iso_compliance,product|tk_iso_compliance_product"
  "sale_purchase|tk_iso_compliance,sale,purchase|tk_iso_compliance_sale_purchase,tk_iso_compliance_product"
  "stock|tk_iso_compliance,stock|tk_iso_compliance_stock,tk_iso_compliance_product"
  "mrp|tk_iso_compliance,mrp|tk_iso_compliance_mrp,tk_iso_compliance_stock,tk_iso_compliance_product"
  "hr|tk_iso_compliance,hr_skills|tk_iso_compliance_hr"
  "maintenance|tk_iso_compliance,maintenance|tk_iso_compliance_maintenance"
  "survey|tk_iso_compliance,survey|tk_iso_compliance_survey"
  "website|tk_iso_compliance,website|tk_iso_compliance_website"
  "spreadsheet|tk_iso_compliance,spreadsheet_dashboard|tk_iso_compliance_spreadsheet"
  "all|tk_iso_compliance,test_tk_iso_compliance,sale,purchase,stock,mrp,hr_skills,maintenance,survey,website,spreadsheet_dashboard|$BRIDGES"
  # Enterprise (ent_20 on the addons path; Odoo installs web_gantt, hence the Gantt add-on, with any of them)
  "ee_quality|tk_iso_compliance,quality_control|tk_iso_compliance_quality"
  "ee_helpdesk|tk_iso_compliance,helpdesk|tk_iso_compliance_helpdesk"
  "ee_documents|tk_iso_compliance,documents|tk_iso_compliance_documents"
  "ee_knowledge|tk_iso_compliance,knowledge|tk_iso_compliance_knowledge"
  "ee_sign|tk_iso_compliance,sign|tk_iso_compliance_sign"
  "ee_esg|tk_iso_compliance,esg|tk_iso_compliance_esg"
  "ee_planning|tk_iso_compliance,planning|tk_iso_compliance_planning"
  "ee_gantt|tk_iso_compliance,web_gantt|tk_iso_compliance_gantt"
  "ee_ai|tk_iso_compliance_ai|tk_iso_compliance_ai"
)

for case in "${CASES[@]}"; do
  IFS="|" read -r name install bridges <<< "$case"
  if [ $# -gt 0 ] && [[ " $* " != *" $name "* ]]; then continue; fi
  db=claude_test_iso20_iso_$name; dropdb -p 5433 --if-exists $db; : > $S/${name}_uninstall.log
  extra=(); [ -n "$bridges" ] && extra=(--test-tags "/${bridges//,/,/}")
  paths=("${A[@]}"); [[ $name == ee_* ]] && paths=("${A_EE[@]}")
  [ $name = all ] && extra=(--with-demo --test-tags "$ALL_TESTS")
  $PY ./odoo-bin -d $db "${paths[@]}" -i $install "${extra[@]}" --stop-after-init > $S/$name.log 2>&1
  # all: the bridges first, then the core (standards, EHS included) and the test add-on
  for modules in ${bridges:-tk_iso_compliance} $([ $name = all ] && echo tk_iso_compliance); do
    ISO_MODULES=$modules $PY ./odoo-bin shell -d $db "${paths[@]}" --no-http < $CHECK >> $S/${name}_uninstall.log 2>&1
  done
  echo "== $name"
  grep -E "tests when loading" $S/$name.log
  grep -E "^installed:|^owned:|^UNINSTALL" $S/${name}_uninstall.log
  echo "warnings/errors: install $(grep -cE ' (WARNING|ERROR|CRITICAL) ' $S/$name.log), uninstall $(grep -cE ' (WARNING|ERROR|CRITICAL) |Traceback' $S/${name}_uninstall.log)"
done
