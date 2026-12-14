# The public live demo

For: whoever hosts the Gantt Master demo that the store page links to. About an hour the first time.

A demo people can open without asking: the three demo projects, a visitor login with Planner
rights, rebuilt from scratch every night, so whatever visitors change is gone the next morning.
`tools/demo_instance.sh` does the nightly rebuild; this page is the rest of the setup.

## 1. A server

- A small Linux server (2 vCPU, 4 GB RAM is plenty), a domain name such as
  `demo-gantt.example.com`, and a TLS certificate (Let's Encrypt).
- Odoo 19 Community from source (or the official package), PostgreSQL, and `wkhtmltopdf` 0.12.6
  for the PDF export. For Arabic, also install `rtlcss` (`npm install -g rtlcss`): Odoo uses it to
  mirror its own screens.
- The Gantt Master modules in a custom addons folder.

## 2. An Odoo configuration only for the demo

`/etc/odoo/demo.conf`:

```ini
[options]
addons_path = /opt/odoo/addons,/opt/custom
db_name = gantt_neo_demo
dbfilter = ^gantt_neo_demo$
list_db = False
admin_passwd = <a long random string: protects the database manager>
proxy_mode = True
workers = 2
limit_time_real = 120
```

`list_db = False` and the `dbfilter` keep visitors to the demo database and away from the database
manager. Run Odoo as a service with this file, behind nginx (or another reverse proxy) with TLS.

## 3. The first build

```bash
sudo -u odoo env ODOO_BIN=/opt/odoo/odoo-bin ADDONS=/opt/odoo/addons,/opt/custom \
    ODOO_CONF=/etc/odoo/demo.conf ADMIN_PASSWORD='<admin password>' \
    /opt/custom/tools/demo_instance.sh
```

The script:

1. builds `gantt_neo_demo_next` with the demo data;
2. loads Arabic, German, Spanish, French and Portuguese;
3. neutralizes it (no outgoing e-mail);
4. sets the admin password and the visitor login (`demo` / `demo` by default; Odoo's own demo user
   gets the Planner rights);
5. swaps the new database in for the old one.

Visitors already connected are logged out at the swap. Expect 2–4 minutes.

Check that you can log in as `demo` / `demo` and that **Gantt Master → Gantt** opens the Riverside
Office Tower.

## 4. Every night

Run it at a quiet hour from cron, as the user that runs Odoo:

```cron
# m h dom mon dow   command
30 3 * * *  ODOO_BIN=/opt/odoo/odoo-bin ADDONS=/opt/odoo/addons,/opt/custom ODOO_CONF=/etc/odoo/demo.conf ADMIN_PASSWORD='<admin password>' /opt/custom/tools/demo_instance.sh >> /var/log/odoo/demo-rebuild.log 2>&1
```

The demo's dates follow the build day: the tower is always half built, a few tasks are late, the
crane always arrives two days late.

## 5. On the store page

Put the address in the module manifest, so the store shows a **Live Preview** button:

```python
'live_test_url': 'https://demo-gantt.example.com/web/login',
```

and say on the page which login to use (`demo` / `demo`).

## Settings of the script

| Variable | Meaning | Default |
|---|---|---|
| `ODOO_BIN` | odoo-bin to run | required |
| `ADDONS` | addons path, Gantt Master included | required |
| `ADMIN_PASSWORD` | password of the admin account | required |
| `ODOO_CONF` | Odoo config file (database connection) | none |
| `DB` | demo database name | `gantt_neo_demo` |
| `MODULES` | modules to install | `tk_gantt_neo` |
| `VISITOR_LOGIN` / `VISITOR_PASSWORD` | the public login | `demo` / `demo` |
| `LANGS` | languages to load | `ar_001,de_DE,es_ES,fr_FR,pt_BR` |
| `FILESTORE` | Odoo's filestore folder | `~/.local/share/Odoo/filestore` |

The PostgreSQL commands (`dropdb`, `psql`) run as the same system user, so that user needs to own
the databases (the usual Odoo setup).
