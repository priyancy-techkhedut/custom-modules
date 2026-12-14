# ISO Compliance — User Manual sources

Everything needed to rebuild the manual after the code changes. Same toolchain as the other
TechKhedut app manuals (`app-store/tk_label_bundle/docs/manual`), re-themed for this app.

## Files

| File | What it is |
|---|---|
| `ISO_Compliance_User_Manual.md` | **The source of truth.** Edit this, not the `.docx`. |
| `build_manual.py` | Turns the Markdown into `ISO_Compliance_User_Manual.docx`. |
| `build_checklist.py` | Turns `figures.json` into `Screenshot_Checklist.xlsx`. |
| `import_figures.py` | Rebuilds `figures/` from `../screenshots` using `figures/SOURCES.json`. |
| `figures/SOURCES.json` | Which screenshot in `../screenshots` each figure uses. |
| `figures.json` | Written by `build_manual.py`; the figure list the checklist reads. |
| `ISO_Compliance_User_Manual.docx` | The manual. Generated — do not hand-edit. |
| `Screenshot_Checklist.xlsx` | The screenshot plan. Generated — but the **Status**, **Captured by** and **Notes** columns are meant to be filled in by hand, so keep your copy if you rebuild. |

## Taking the screenshots

Taken on `claude_iso20_manual` (Odoo Enterprise, demo data, installed from `release/20/tk_iso_compliance_master/iso_addons`)
served on port 8097 with `--workers=2`. Scripts in `../tools/`: `shots_lib.py` (shared helpers), `shots_a.py` (chapters
1–9), `shots_b.py` (10–17), `shots_c.py` (18–28); notes on data changes per group in `shots_*_NOTES.md`. Re-take one
figure with `cd ../tools && python3 shots_b.py FIG-11-02`. The PNGs land in `../screenshots/manual-1.4.0/` and
`figures/SOURCES.json` maps every figure to its PNG.

## Rebuild

```bash
cd dev-apps/iso_compliance/docs/manual
python3 import_figures.py     # figures/ from ../screenshots, per figures/SOURCES.json
python3 build_manual.py       # writes the .docx and figures.json
python3 build_checklist.py    # writes the .xlsx from figures.json
```

Needs `python-docx`, `openpyxl` and `Pillow`, all present in this environment.

> Rebuilding overwrites `Screenshot_Checklist.xlsx`. If capture progress has been recorded in it,
> copy the file aside first and paste the Status column back.

## Opening the .docx

Word offers to build the table of contents on open (`updateFields` is set). If it does not, click the
table of contents and press **F9**, or use **References ▸ Update Table**. Choose *Update entire table*.

## The Markdown dialect

| Markup | Produces |
|---|---|
| `# 11 Nonconformities` | Heading 1, starts a new page. The leading number sets the chapter for figure numbering. |
| `## 7.1 …`, `### …`, `#### …` | Headings 2–4. The TOC covers levels 1–3. |
| `\| a \| b \|` with a `\|---\|` row | A table: navy header row, alternating tint, repeating header. |
| `> [!NOTE] text` (continued with `>`) | A Note callout. Also `[!IMPORTANT]` and `[!WARNING]`. |
| ` ```…``` ` | A monospace shaded box, for diagrams and menu trees. |
| `1. step` | A numbered list that restarts at 1. |
| `- item` | A bullet. |
| `**bold**`, `*italic*`, `` `code` `` | Inline styles. |
| `{{TOC}}` | The Word table-of-contents field. |
| `{{PART\|I\|Getting Started\|blurb}}` | A full-page part divider. |

### Figures

One line, all five parts, in this order:

```
![FIG-07-02] caption: … | shoot: … | nav: … | capture: … | data: …
```

Optional `| w: 70` scales the image to 70 % of the text width (for small dialogs).
`build_manual.py` embeds `figures/<Figure ID>.png` when it exists and draws a dashed placeholder box
when it does not, so a partly illustrated manual always builds.

## Screenshots

The figures are to be taken from the Gate databases: `iso20_test` (Community, every Community connection, demo data) for
Chapters 1–23 and 26–31, and `iso20_ee_test` (Enterprise) for Chapters 24–25. Put each PNG in `../screenshots`, point its
figure at it in `figures/SOURCES.json` (`{"FIG-11-01": "nc_list"}`), and run the three commands above. Until a figure has
an image, the manual shows a dashed box with its description, so the manual always builds.

## Theme

Set at the top of `build_manual.py` and `build_checklist.py`, taken from the app icon:

| Role | Colour |
|---|---|
| Primary — headings, table headers, cover band | `#042760` deep navy |
| Secondary — sub-headings, figure borders | `#2E5AAC` blue |
| Table stripe | `#E8EEFB` |
| Rules and borders | `#B8C8EE` |

## Source of truth

The manual was written from the module source (`tk_iso_compliance`, every `tk_iso_compliance_*` connection and
`tk_iso_compliance_ai`), not from the plan document or `PROGRESS.md`. Where those disagree with the code, the code won and
the difference is recorded in the manual's *Reconciliation with earlier documentation* table. Every message in Chapter 29
is copied from the code (all 326 raise statements of the release). The list blocks and callouts may be wrapped in the
source: `build_manual.py` joins an indented continuation line to its list item, and consecutive `>` lines to one
paragraph (an empty `>` line starts a new one).
