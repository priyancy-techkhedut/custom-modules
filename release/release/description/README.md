# Store kit: Resort Management and its Enterprise Add-on

Text for the designed images of the two Odoo App Store pages. One folder per app:

- `tk_resort/`: Resort Management ($299; Community, Enterprise, Odoo.sh).
- `tk_resort_enterprise/`: Resort Management Enterprise Add-on ($99; Odoo Enterprise and Odoo.sh, needs Resort
  Management).

## Files in each folder

| File | What it holds |
|---|---|
| `1_main_features.md` | The hero (name, tagline, intro, compatibility, version, contact), the key features grid (icon idea, title, one line) and the "Why choose it" points. |
| `2_sections.md` | One block per section image, in page order: title, 2–3 line intro, feature bullets, and the screenshots to place with their captions. |
| `3_workflow.md` | The workflow strip (icon idea, title, subtitle per step) and short role workflows. |

## Screenshots

The screenshots are in `screenshots/`, named by their id (for example `cr_overview.png`). Each section in
`2_sections.md` lists the ids to use and the caption for each. Ids of the add-on start with `ee_`. Each screenshot is
used once per app. Two add-on sections have only one screenshot: show it large.

## Page order

1. Hero
2. Workflow strip
3. Key features
4. Sections (in the order of `2_sections.md`)
5. Why choose it

## Notes

- The hero has a placeholder line, `[Owner to fill: years of expertise, countries, updates]`: the owner gives those
  numbers. Do not add figures of your own.
- Icon ideas are plain words; choose matching icons in the brand style (light colours: mist, aqua, sun).
- No emojis in the designs.

## What is in release/description

- `Resort_Management_Store_Content.pdf` and `Resort_Management_Enterprise_Add-on_Store_Content.pdf`: every text of
  the three files above, with each screenshot in place (its id and caption under it). Screenshots captured but not
  placed in a section are at the end, under *More screenshots*.
- `Store_Page_Design_Ideas.pdf`: five less usual ways to lay out the page (still only webp images), the brand
  colours and the rules for every idea.
- `screenshots/`: the screenshots in full size (2x pixels: 2880 px wide for desktop screens), named by id.

## Screenshot notes

- Captured on Odoo 19 Enterprise in the light theme, on a fresh demo database (business date 18 November 2026):
  the demo company is *Azure Lagoon Hospitality*, the resorts are invented, the photos are public domain or CC0.
- Phone screens are 390 px wide (iPhone size), the kiosk is a landscape tablet, documents (registration card,
  banquet event order, owner statement, wristbands) are the PDF's page.
- `ee_usali` shows the report's structure and key figures but $0 revenue: the demo's accounts carry no USALI tags.
  Replace it with a capture from a database whose accountant has tagged the accounts, or crop to the key figures.
- `ee_kitchen` shows Odoo's own demo restaurant orders, not a room service ticket: use it small, or replace it with
  a live capture of a room service order.
- `ee_cohort` has one month of data only: use it small.
- `rate_advice`: the *Why* column explains each suggestion. Crop it out if the page should say less about how
  advice is given.
- To capture again (for example after a change of screen): `python3 tools/store_kit.py shots` (all, or
  `--only id,id`), then `python3 tools/store_kit.py pdf`. The list of screens is `store_kit/shots.json`.
