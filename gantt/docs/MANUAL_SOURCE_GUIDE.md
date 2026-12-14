  # Gantt Master manuals: Markdown source guide

Gantt Master was called Gantt Neo until 28 October 2026; the technical names (`tk_gantt_neo*`) did not change.

The four user manuals are written in Markdown and built into Word. Edit the `.md` file, then run
`_build/build.sh` to rebuild the `.docx`, the PDF proof and the `Screenshot_Checklist.xlsx`.

| Manual | Folder | Source |
|---|---|---|
| Gantt Master (core) | `gantt_master/` | `GanttMaster_User_Manual.md` |
| Gantt Master – AI Planner | `ai_planner/` | `GanttMaster_AI_Planner_User_Manual.md` |
| Gantt Master – MS Project & Primavera | `ms_project_primavera/` | `GanttMaster_MSProject_Primavera_User_Manual.md` |
| Gantt Master – Enterprise Bridge | `enterprise_bridge/` | `GanttMaster_Enterprise_Bridge_User_Manual.md` |

## 1. File layout

```
---                      front matter: the cover page
title: User Manual
product: Gantt Master
product_full: Gantt Master | TechKhedut (tk_gantt_neo)
subtitle: One line under the title
version: 19.0.1.2.1
platform: Odoo 19 Community and Enterprise
publisher: TechKhedut Inc.
website: www.techkhedut.com
support: www.techkhedut.com
date: 28 October 2026
doc_id: TK-GM-UM-19
copyright: © 2020–2026 TechKhedut Inc. All rights reserved.
legal: Odoo is a trademark of Odoo S.A. TechKhedut is not affiliated with Odoo S.A.
icon: ../_build/icons/gantt_master.png
header: Gantt Master — User Manual
---

# Document Control          (unnumbered, before the contents)
<!-- toc -->                 the Word table of contents (levels 1–3)
<!-- part: I | Getting Started -->
# 1 Introduction            chapters: "# <number> <title>", each starts a new page
## 1.1 ...                   sections
### Open the Gantt chart     procedures and topics (level 3), level 4 for sub-topics
...
<!-- part: VI | Reference -->
# 14 Troubleshooting
# Appendix A Menu Map       appendices: "# Appendix <letter> <title>"
```

Parts, in this order: I Getting Started · II Setup · III Planning · IV Execution · V Commercial and Analysis ·
VI Reference.

## 2. Procedures (task topics)

Every procedure has the same shape (ISO/IEC 82079-1, minimalism):

```
### Capture a baseline

**Purpose.** One sentence: why and when.

**Navigation.** Gantt Master ▸ Gantt ▸ Export ▸ Capture baseline…

**Before you begin.** Prerequisites (role, data, settings).

1. One action per step, imperative mood. Click **Capture**.
2. ...

**Result.** What the user sees afterwards.
```

The run-in labels **Purpose.**, **Navigation.**, **Before you begin.**, **Result.**, **Example.** are styled
automatically. A numbered list restarts at 1 after any other paragraph.

## 3. Notation

| Thing | Write | Example |
|---|---|---|
| Menu path | `App ▸ Menu ▸ Submenu` (U+25B8) | Gantt Master ▸ Schedule ▸ Baselines |
| Button, field, tab, status, menu item | **bold**, exact on-screen label | Click **Capture**. Open the **Schedule** tab. |
| Value to type or choose | *italic* | Type *Contract Baseline*. |
| Technical name, key, file name | `code` | `tk_gantt_neo.auto_reschedule` |
| Keyboard key | **bold** | Press **L**, then **Enter**. |

Labels must match the code (the `string=` of the field or button, the `_t()` text of the screen).

## 4. Callouts

```
> **Note:** Background or a tip that helps.
> **Tip:** A faster way.
> **Important:** Something that changes the result.
> **Warning:** Data loss, cost, or a known defect.
```

## 5. Tables

GitHub tables. Optional column widths (percent) on the line before the table:

```
<!-- widths: 25,75 -->
| Field | Meaning |
|---|---|
```

Header rows repeat on each page; rows alternate shading.

## 6. Figures

```
![Figure 7-2: The Capture Baseline dialog](figures/FIG-07-02.png)
<!-- fig: shot=core/gn_capture_baseline | nav=Gantt Master ▸ Gantt ▸ Export ▸ Capture baseline… | capture=The dialog only | data=Riverside Office Tower -->
```

- Put the image on its own line, the `fig` comment on the next line.
- `shot=` names a screenshot in `_build/shots/` (without `.png`). The build copies it to `figures/`.
  Without a screenshot the Word file shows a labelled placeholder box instead.
- Do not type figure numbers by hand: `prep_figures.py` renumbers every figure per chapter
  (FIG-<chapter>-<sequence>) each time you build. Refer to figures by what they show, not by number.
- `nav`, `capture` and `data` fill the Screenshot_Checklist.xlsx.

## 7. Other blocks

- Code, menu trees, diagrams: fenced code blocks (monospace, shaded box).
- `<!-- pagebreak -->` forces a page break.
- Keep prose short and concrete; use tables for reference data.

## 8. Build

```
cd docs/manuals/_build
./build.sh            # all four manuals
./build.sh gantt_master  # one manual
```

`build.sh` needs Node.js (with the `docx` and `marked` packages in `_build/node_modules`), Python 3 with
Pillow, openpyxl and PyMuPDF (in `_build/venv`), and Microsoft Word for macOS (to refresh the table of
contents and print the PDF proof). Without Word the `.docx` is still built; Word then offers to update the
table of contents when the file is opened.
