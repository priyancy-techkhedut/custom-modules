# Brief for the writers — ISO Compliance user manual, update 1.4.0 (2026-11-25)

You update part of the existing end-user manual of an Odoo 20 app. The lead merges your draft into the manual.
Read this whole brief first.

## The app and the manual

- Folder: `/Users/apple/Workspace/odoo-20.0/dev-apps/iso_compliance/`, main module `tk_iso_compliance`.
- The manual: `docs/manual/ISO_Compliance_User_Manual.md` (version 1.3.0, 31 chapters, ~15 500 lines). It is the
  style to copy: read its Document Control (lines 1–75), section 4.11 and Chapter 19 before writing.
- The Markdown dialect the build script understands: `docs/manual/README.md` ("The Markdown dialect", "Figures").

## Source of truth: the code, not the plans

Write only what the code does today. Check every label, button, menu, status, message and rule in the module
(`models/`, `views/`, `controllers/`, `report/`, `static/src/`, `data/`, `security/`). Do not use plans,
`PROGRESS.md` or `docs/` as a source of facts. When unsure, read the method; if still unclear, say less.

## Who reads it and how to write

ISO managers, auditors, process owners, top management, the Odoo administrator. Business people.

- Plain words, short sentences, present tense, second person in steps ("Click **Print**").
- Screen labels exactly as the user sees them, in **bold**. Menu paths in backticks:
  `ISO Compliance ▸ Quality ▸ Nonconformities`.
- Keep the manual's existing conventions (procedure form: **Purpose.** **Navigation.** **Before you begin.**
  **Steps** **Result.**; tables; `> [!NOTE]` callouts). No new technical names beyond what the manual already uses.
- Examples use the demo data in `tk_iso_compliance/demo/` (company *YourCompany*, user *Mitchell Admin* = admin).
- Figures: one line each, `![FIG-CC-NN] caption: … | shoot: … | nav: … | capture: … | data: …`. Keep existing
  figure IDs where the figure still fits; give new figures the next free number in the chapter (check the manual).
  `data:` names the database `claude_iso20_manual` (Odoo Enterprise, every connection, demo data).

## Output

- Write only to the one draft file you were given in `docs/manual/drafts/`. Do not change any other file, do not
  create databases, do not run Odoo, do not edit the manual itself.
- At the end, a notes block for the lead:

  ```
  <!-- NOTES FOR THE LEAD
  - anything you could not confirm in the code, with the file
  - anything that looks like a bug
  -->
  ```
