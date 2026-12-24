# HAL — Hanspaul Automechs Website (`tk_hal_website`)

Odoo 19 module that runs the HAL website (safari vehicle conversions and 4×4 accessories) on Odoo's
Website, eCommerce, Blog and CRM apps. Every page is the HAL design, pixel for pixel, and every text,
picture and list on it is edited in the backend (**HAL Website** app). An empty field of a page shows the
design's content, so a new database already shows the complete site. A vehicle or accessory shows only its
own data (CR14).

For the people who edit the website day to day, see the **[Editor's guide](doc/EDITOR_GUIDE.md)**.

---

## 1. Install

- Odoo 19 (Community or Enterprise). Dependencies (installed automatically): `website`, `website_sale`,
  `website_sale_wishlist`, `website_sale_stock`, `website_blog`, `website_crm`.
- Python: Pillow with WebP support (standard in Odoo's requirements).
- Install **HAL - Hanspaul Automechs Website Theme** from Apps (or `-i tk_hal_website`). On install the
  module creates the HAL pages of every website, the header menu (the design's 6 items), the CRM tags of
  the forms, and loads the design's content: the vehicles (LC 7SX in full), 12 accessories, 4 blog posts,
  offices, logos and slides, all published. Install and upgrade are tested on fresh databases with and
  without Odoo's demo data.

## 2. Configuration checklist (go-live)

| What | Where | Why |
|------|-------|-----|
| One website per country (Tanzania, Kenya), each with its own company | Website › Configuration › Websites; **HAL Website › Configuration › Regions** (country of each website) | The header's country switcher and per-country catalogue, prices and content. **Copy Country Content** copies the pages of one country to another. |
| WhatsApp number of each country | HAL Website › Global › Site Settings › WhatsApp | The defaults are the design's phones (TZ +255 754 888 111, KE +254 713 419 835): enter your WhatsApp Business numbers. |
| CRM team and salesperson of the website leads | Website › Configuration › Settings (CRM), or per form in HAL Website › Request Quotation / Contact / Financing › … Wizard / Form | Who receives the leads (CRM › Sales › Website Leads). |
| Payment methods and delivery | Website › Configuration › Payment Providers / Shipping Methods | Odoo offers *Cash on Delivery* only with a delivery method that allows it. With no available method, a priced order cannot be paid. |
| Country price lists | HAL Website › Accessories › Options › Country Price Lists | The "Country" filter of the accessories page (TZS / KES). |
| Compression | The reverse proxy (nginx…): gzip / brotli for `text/css`, `application/javascript`, `text/html`, fonts | Odoo's own server sends scripts and styles uncompressed (about 2.5 MB of JS and 1.3 MB of CSS on a first visit, ~4× less compressed); later visits use the browser cache (about 50–100 KB per page). |
| Reverse proxy | Odoo configuration: `proxy_mode = True` | The per-visitor form limit uses the visitor's IP address. Without proxy_mode every visitor has the proxy's address: the module then only applies the per-session limit (it never counts local / private addresses). |
| Languages | Settings › Languages; translation of contents: the 🌐 button of each text field | Interface texts are in `i18n/tk_hal_website.pot`; page contents are translated per field. |
| WebP image engine | HAL Website › Configuration › WebP Image Engine | On by default (quality 80, max width 1920). |
| Loading effects | HAL Website › Global › Site Settings › Effects | Skeleton loading on scroll (and the sign-in card's photo side as the page opens), per country (on by default). |

## 3. How it is built

### Content engine
- **`hal.page`** — one record per page and website (`key`: global, home, about, vehicles, …). Its fields are
  the page's texts, pictures, switches and SEO. **`hal.section.item`** holds repeated items (feature bars,
  steps, FAQ, testimonials…). `models/hal_defaults.py` is the single source of the design's content:
  `hal_v()` / `hal_img()` / `hal_items()` return the stored value or the default. *Reset to default*
  buttons and **Load Design Content** (Configuration) use the same defaults.
- Own models: vehicles (`hal.vehicle` + images, highlights, features, specifications, options, types,
  seats, chassis), offices, logos, hero slides, special projects. Accessories are eCommerce products
  (`product.template` with HAL fields); the blog is Odoo's blog.
- Regions (CR7): content, vehicles and accessories belong to a website; the switcher keeps the visitor on
  the same page (`/hal/region/<website>`). Products: record rule `rule_hal_product_template_website` (CR23,
  staff): the products of the websites of the companies selected in the switcher, and the products without
  website (shared); Odoo's own `product.template.company_id` is not used. Visitors keep Odoo's website rules.

### Pages
- `views/website_templates.xml` — header, phone menu, footer, contacts block, WhatsApp pop-up and button,
  effects marker (inherits `website.layout`).
- `views/pages/*.xml` — the HAL pages (home, about, vehicles, vehicle detail, compare, accessories,
  accessory detail, financing, after-sales, request quotation, contact), rendered by `controllers/main.py`
  and `controllers/shop.py`.
- `views/native/hal_native.xml` — Odoo's own pages in HAL style (P10): sign in / sign up / reset password,
  blog list and post, cart and checkout, wishlist, customer account. Odoo's templates are inherited (never
  copied), so their features and scripts keep working; texts in Site Settings › Odoo Pages.

### Assets (`web.assets_frontend`)
| File | Scope |
|------|-------|
| `css/hal_fonts.css`, `hal_base.css`, `hal.css`, `hal_extra.css` | HAL blocks only (`.hal-scope`, `hal-` classes): no rule touches Odoo's markup. |
| `css/hal_native.css` | Odoo's own pages in HAL style, on purpose (page width, forms, checkout, portal, blog…). |
| `css/hal_effects.css` + `interactions/effects.js` | Loading effects (skeleton on scroll; the sign-in card's photo side as the page opens, `data-hal-fx`). |
| `scss/primary_variables.scss` | HAL colours as the website palette (Odoo's pages, buttons). |
| `interactions/*.js` | Odoo 19 Interactions (no jQuery): header, carousels, tabs, filters, lightbox, shop, forms, effects, dropdowns. Messages use `_t()`. |
| `interactions/select.js` | CR24: the HAL dropdown list of every single-choice `<select>` of the website (HAL and Odoo pages): the select stays the field (value, validation, posting, other scripts' `change` listeners untouched), its browser list is replaced by a HAL panel (mouse, touch, keyboard, type-ahead, search box from 10 choices). `.hal-native-select` opts a select out. |

### Images: WebP engine
`/hal/img/<model>/<id>/<field>/<width>/<unique>` and `/hal/img/static/<path>` serve the pictures as WebP
to browsers that accept it (converted once, cached in `hal.webp.cache`, original kept), with Odoo's access
rules; requested widths are rounded to a few sizes. The weekly cron *HAL Website: clean the WebP image
cache* drops entries of changed pictures.

### Forms → CRM
The quotation, financing, after-sales, contact and WhatsApp forms post to `/hal/form/submit` (JSON-RPC,
`controllers/forms.py`). The server checks every answer again and creates a `crm.lead` (tagged per form,
team / salesperson from the page or the website, lead or opportunity per the CRM setting) as the system:
visitors have no CRM access. Spam protection: a hidden trap field, the signed time the page was opened
(`hal_t`, forms sent within 3 s are refused, robots posting directly are dropped), at most 5 forms per
10 minutes per session and per visitor (hashed IP, 20 a day) — `models/hal_form_guard.py`; the minimum
time is the system parameter `tk_hal_website.form_min_seconds`.

### Security
- Groups (HAL Website app): **Editor** (edit contents) and **Manager** (also configuration, regions,
  copy); website designers are editors too. Visitors read published records only (record rules), the
  CRM is never readable by visitors, files (brochures: PDF only, checked on upload) and pictures are served
  with Odoo's access rules, links are validated (no `javascript:`), rich texts are sanitized.

## 4. Quality checks
- **Module tests**: `--test-tags /tk_hal_website` — 153 tests: content engine and defaults, every page,
  security and record rules, forms and spam protection, WebP engine, regions, Odoo pages, and 5 browser
  tours (`static/tests/tours/hal_tours.js`: shop → cart → wishlist, vehicle filters → detail, quotation
  wizard, financing estimator, phone filter sheet).
- **Design fidelity and behaviour tools** in the repository's `qa/` folder (see `qa/README.md`): pixel
  comparison with the static design at 4 widths, structure comparison, leak check (HAL styles never
  reach Odoo's markup unintentionally), browser smoke checks, page speed (`qa/pixel/perf.mjs`).

## 5. Translations
`i18n/tk_hal_website.pot` holds every interface text (templates, scripts, messages). Contents (titles,
texts of the pages, vehicles, accessories) are translated in the backend with each field's 🌐 button;
an empty field shows the design's English text in every language.

## 6. Good to know
- The website editor can still add blocks on the pages, but the HAL sections are edited in the backend.
  On the blog, a post's title and cover are edited in the backend (Website › Blog Posts); the article text
  in the editor. The editor's blog layout options (cards / list / sidebar) do not apply to the HAL layout.
- A vehicle or accessory page shows only its own data (CR14): an empty text, list or tab is hidden, and a
  missing picture shows the HAL placeholder picture (`static/src/images/hal/hal-card-placeholder.jpg`,
  `website.hal_placeholder_img()`): vehicles, accessories, blog posts without cover, About cards and picture
  strip (CR19 / CR21 / CR22), on the pages and the cards. The stock badge is shown only for products tracked in
  inventory (CR21). The LC 7SX and the Bullbar created by **Load Design Content** are complete examples. A vehicle
  shows its price only when **Show Price** is ticked (off by default).
- Lines with an **Active** switch (section items, logos, hero slides, special projects, vehicle options) are
  archived records: the backend lists keep showing them in grey (`active_test: False` on the item lists and the
  actions, CR15) so they can be switched on again; the website shows active lines only. The design's lines
  are shown only while a list has no line at all: all lines off = none shown.
- Pixel captures and screenshots switch the loading effects off with `html.hal-fx-off`.

License: LGPL-3.
