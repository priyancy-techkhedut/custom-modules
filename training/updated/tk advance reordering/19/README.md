# Advance Reordering (Odoo 19)

Order the right quantity at the right time. The app reads what really left each warehouse. It leaves out days when
the shelf was empty and one-off orders. It sets the minimum and maximum of Odoo's reordering rules from that demand
and from the vendor's real delivery days. It also plans the week's buying by vendor within a budget. Also included:
planned demand, PDF reports, a weekly e-mail, a dashboard and an optional AI second opinion.

`tk_advance_reordering_master` is a package, not a working app. Its `advance_reordering_addons/` folder holds the
app, `tk_advance_reordering`. Installing the `tk_advance_reordering_master` module on its own adds no features.

## Install

### Before you begin

- Odoo **19.0**, Community or Enterprise. Use the PostgreSQL version supported by your Odoo 19 deployment.
- No extra Python packages: the original Odoo 19 documentation states that the app requires no extra Python packages. Verify this against the Odoo 19 source during migration.
- wkhtmltopdf, as for every Odoo PDF: the three reports are printed with it.
- For the weekly purchase plan by e-mail: an outgoing mail server in Odoo.
- For the optional AI second opinion: your own key for Claude, ChatGPT or Gemini, and a server that can reach that
  provider over HTTPS. Without a key the app works in full; only the AI screens stay empty.

### Steps

1. Unzip `tk_advance_reordering_master`.
2. Copy the folder `tk_advance_reordering_master/advance_reordering_addons/tk_advance_reordering/` into your custom
   addons folder (a folder already in your `addons_path`):

   ```text
   custom_addons/
   └── tk_advance_reordering/
   ```

   Odoo does not look inside sub-folders, so leaving it in `tk_advance_reordering_master/advance_reordering_addons/`
   hides it. Instead of copying, you can add the full path of `advance_reordering_addons` to `addons_path`. Do one or
   the other, not both.
3. Restart the Odoo server.
4. Activate developer mode: **Settings ▸ Developer Tools ▸ Activate the developer mode**.
5. Go to **Apps ▸ Update Apps List** and click **Update**.
6. In **Apps**, search for **Advance Reordering** (`tk_advance_reordering`) and click **Activate**.

You do not need to install the `tk_advance_reordering_master` package module itself.

From the command line, the same install is:

```bash
./odoo-bin -c /etc/odoo/odoo.conf -d <database> -i tk_advance_reordering --stop-after-init
```

**Odoo.sh:** put the `tk_advance_reordering` folder at the root of your repository, push, then install **Advance
Reordering** from **Apps**.

### After the install

- Give each buyer a role in **Settings ▸ Users**: **Advance Reordering ▸ User**, **Planner** or **Manager**.
- Open **Advance Reordering ▸ Configuration ▸ Settings** and check the days covered per class, the weekly buying
  budget and which changes need a manager.
- The demand is worked out every night. To see it straight away, click **Recompute now** on the **Demand** screen.
  On a database with a lot of history the first run can take a few minutes.
- Every reordering rule keeps Odoo's own levels until you set it to **Compare only** or **The forecast**.

## Modules

| Module | Adds | Installs by itself with |
|--------|------|-------------------------|
| `tk_advance_reordering` | The whole app. Odoo installs its Purchase and Inventory apps with it. On Enterprise with Odoo's AI MCP app, an administrator can offer the app's tools to AI assistants (**Advance Reordering ▸ Configuration ▸ Settings ▸ AI (optional) ▸ Offer the tools**). | — (you install it) |

## Third-party files inside the app

| File | Licence |
|------|---------|
| `static/lib/echarts/echarts.min.js` (Apache ECharts, the charts) | Apache License 2.0 |
| `static/fonts/inter-*.woff2` (Inter typeface) | SIL Open Font License 1.1 |

## Support

TechKhedut Inc. · info@techkhedut.com · https://www.techkhedut.com


## Odoo 19 migration package status

This archive contains the supplied module manifest, license and README only. The Python,
XML, JavaScript, CSS, report, security, data and static asset files for
`tk_advance_reordering` were not included in the upload, so application code has not
been migrated or validated for Odoo 19.

Before installing, add the complete module source and verify its dependencies, views,
models, security rules, assets and reports against Odoo 19. The manifest's `data` list
and `depends` list have been left unchanged because the source files needed to validate
them were not provided.
