#!/bin/zsh
# Build the Gantt Master user manuals: figures, .docx, Screenshot_Checklist.xlsx and a PDF proof.
#   ./build.sh                 all manuals
#   ./build.sh gantt_master ...   only these folders
set -e
setopt pipefail
HERE=${0:A:h}
MANUALS=${HERE:h}
PY=$HERE/venv/bin/python
if [[ ! -x $PY ]]; then
    python3 -m venv $HERE/venv
    $HERE/venv/bin/pip install -q pillow openpyxl pymupdf
fi
[[ -d $HERE/node_modules/docx ]] || (cd $HERE && npm install --silent docx@9 marked@12)

typeset -A NAMES PRODUCTS
NAMES=(gantt_master GanttMaster_User_Manual ai_planner GanttMaster_AI_Planner_User_Manual
       ms_project_primavera GanttMaster_MSProject_Primavera_User_Manual enterprise_bridge GanttMaster_Enterprise_Bridge_User_Manual)
PRODUCTS=(gantt_master "Gantt Master" ai_planner "Gantt Master – AI Planner"
          ms_project_primavera "Gantt Master – MS Project & Primavera" enterprise_bridge "Gantt Master – Enterprise Bridge")
WORD_DIR=~/Library/Containers/com.microsoft.Word/Data/manual_render

folders=($@)
(( ${#folders} )) || folders=(gantt_master ai_planner ms_project_primavera enterprise_bridge)
for f in $folders; do
    name=${NAMES[$f]}
    dir=$MANUALS/$f
    echo "== $f"
    $PY $HERE/prep_figures.py $dir/$name.md $HERE/shots
    node $HERE/build_docx.js $dir/$name.md $dir/$name.docx
    $PY $HERE/build_checklist.py $dir/$name.md $dir/Screenshot_Checklist.xlsx "${PRODUCTS[$f]}"
    if [[ -d "/Applications/Microsoft Word.app" ]]; then
        # Word fills the table of contents and page numbers, saves the .docx and prints the PDF proof
        mkdir -p $WORD_DIR
        cp $dir/$name.docx $WORD_DIR/in.docx
        rm -f $WORD_DIR/out.pdf
        osascript $HERE/word_pdf.applescript $WORD_DIR/in.docx $WORD_DIR/out.pdf
        cp $WORD_DIR/in.docx $dir/$name.docx
        cp $WORD_DIR/out.pdf $dir/${name}_proof.pdf
        echo "Word: table of contents updated, proof $dir/${name}_proof.pdf"
    fi
done
