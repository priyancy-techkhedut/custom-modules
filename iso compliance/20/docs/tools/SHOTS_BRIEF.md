# Brief: manual screenshots (ISO Compliance manual 1.4.0)

You take the screenshots for a range of chapters of `docs/manual/ISO_Compliance_User_Manual.md`
(folder `/Users/apple/Workspace/odoo-20.0/dev-apps/iso_compliance/`). Each figure is one line in the manual:

    ![FIG-07-02] caption: … | shoot: … | nav: … | capture: … | data: …

`nav` is the menu path and record, `capture` says what must be visible, `data` which demo records. The text around the
figure line tells you the state the screen should show.

## The server (already running — never stop or restart it)

- http://127.0.0.1:8097, database `claude_iso20_manual` (Odoo 20 Enterprise, ISO Compliance with every connection,
  demo data). Logins `admin`/`admin` (Mitchell Admin, ISO Administrator) and `demo`/`demo` (Marc Demo, Process Owner).
- Never touch other servers or databases, never run `odoo-bin`, never create databases, never edit the app's code or
  the manual. You may only write your own script, the PNGs, and your notes file.

## The toolkit

`docs/tools/shots_lib.py` (read it first). Write your script `docs/tools/shots_<your group>.py`:

```python
import os; os.environ.setdefault('CDP_PORT', '<your port>')
import shots_lib as L
from shots_lib import FORM, LIST, ANY
NC = L.action(L.menu('ISO Compliance ▸ Quality ▸ Nonconformities'))
SHOTS = {
    'FIG-11-01': ('admin', NC, LIST),
    'FIG-11-02': ('admin', L.action(L.menu('ISO Compliance ▸ Quality ▸ Nonconformities'),
                  L.record('tk.iso.nonconformity', 'Cracked fillet')), FORM + "; await tab('Containment')"),
}
PDFS = {'FIG-11-09': ('tk_iso_compliance.report_tk_iso_nonconformity', [1], 'admin', 0, (0, 0.6))}
BLOCKS = {'FIG-04-02': 'Management Systems'}   # Settings blocks by their h2 title
L.run(SHOTS, PDFS, BLOCKS)
```

Run it with `cd docs/tools && python3 shots_<group>.py [FIG-…]` (arguments re-take single figures). Output goes to
`docs/screenshots/manual-1.4.0/FIG-xx-yy.png`. The JS body runs in the page after load: helpers `w`, `until`, `byText`,
`click(selector, text)`, `tab(text)`, `scrollTo(selector)`. Size defaults to 1440x1000; pass a 4th tuple item like
`'1440x1300'` for tall forms, or crop afterwards with PIL if only a part is wanted. Report templates (for PDFs) are in
`tk_iso_compliance/report/iso_reports.xml` (`report_name`).

## Rules

- **Look at every PNG you produce** (Read the image) and re-take it until it shows what `capture` asks: the right
  record, tab, dialog or state, nothing cut off that matters, no error dialog, no empty list unless the figure is about
  an empty state. Console errors printed by the tool must be explained or fixed.
- Use the demo records the figure names. If a record does not exist, use the closest demo record and note it.
- Dialogs/wizards: open them, never confirm them unless the figure needs the result. Prefer showing a state that the
  demo data already has.
- Data changes only when a figure cannot be shot otherwise, only in `claude_iso20_manual`, through the normal UI or
  RPC as admin (no SQL), never deleting demo records. Write each change (what, why, which figure) into your notes
  file. Do not change the company Look/colours or the Dashboard Colours setting.
- Figures of other groups are not yours: do not take or change them.
- Do not use your own judgement to rewrite captions; if the screen differs from the manual text (a label, a button, a
  column), note it for the lead with the figure id and what the screen shows.

## Output

Your script, the PNGs, and `docs/tools/shots_<group>_NOTES.md` with: figures taken; figures not taken and why; data
changes made; differences between screen and manual text. Your final reply: the same in short.
