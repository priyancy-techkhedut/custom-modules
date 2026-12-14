#!/bin/zsh
# Retake every manual screenshot. Needs the Odoo server on port 8099 serving the database
# 19_gantt_neo_ee_manual: a fresh copy of the Enterprise demo database (the scripts change it a little:
# an MS Project import, two moved tasks, a template Delay Narrative).
set -e
HERE=${0:A:h}
cd $HERE
S=$HERE/shots
python3 capture_core.py $S/core
python3 capture_exchange.py $S/exchange
python3 capture_forms.py $S
python3 capture_retake.py $S
venv/bin/python pdf_shots.py $S
rm -rf $S/core/_dl $S/ai/_ai_report.pdf
echo "screenshots retaken: run ./build.sh"
