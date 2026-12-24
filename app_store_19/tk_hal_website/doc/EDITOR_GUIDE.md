# HAL website — Editor's guide

How to change the HAL website (texts, pictures, vehicles, accessories, blog, WhatsApp…) from Odoo.
No technical knowledge needed.

---

## 1. The basics

- Everything is edited in the **HAL Website** app (Odoo's main menu). Its menus follow the website:
  **Global** (header, footer, settings), **Home**, **About Us**, **Vehicles**, **Accessories**,
  **Financing**, **After-Sales**, **Request Quotation**, **Contact**, and **Configuration**.
- Each page is split into its sections (Hero, Benefits Bar, FAQ…), in the order they appear on the page.
  Open a section, change it, click **Save**: the website shows it at once.
- **An empty field shows the design's text or picture.** The grey text in an empty field is what the
  website shows. Type to replace it; empty the field to come back to the design.
- **Vehicles and accessories are different: only what you fill in is shown.** An empty text, list or tab
  is hidden on their page, and one without a picture shows the HAL placeholder picture. The LC 7SX vehicle and the
  Bullbar accessory are complete examples to copy from.
- **Reset to default** (on many forms) puts the design's content back in a whole section.
- **View on Website** (top of the forms) opens the page.
- Most sections have a **Show** switch: switch it off to hide the section.
- **Lines** (figures, FAQ questions, steps, logos, slides…) have an **Active** switch: switch it off to hide
  that line on the website. It stays in the list (in grey), so you can switch it on again at any time. If
  every line of a section is off, the section shows none: use the section's **Show** switch to hide it.
  The design's lines come back only when the list is empty (bin icon) or with **Reset to default**.
- **Tanzania and Kenya** are two websites with their own content. The country shown in a form's title
  (e.g. *Site Settings (Tanzania)*) is the one you edit. To edit the other one, change the company in
  Odoo's top bar (company switcher), then open the menu again.

## 2. Pictures

- Upload JPG or PNG. Large pictures (hero, banners) look best at least 1600 px wide; Odoo keeps at most
  1920 × 1920 px. The website sends a lighter WebP version automatically: nothing to do.
- Logos with a transparent background: PNG.
- A brochure must be a PDF.
- Wherever a picture is missing (a vehicle, an accessory, a blog post without cover, a card or a picture of the
  About page), the website shows the HAL placeholder picture (dark, with the HAL logo); add a picture to
  replace it.
- **Videos:** a YouTube or Vimeo link plays in a window over the page. "Watch Our Story" of **About Us ›
  Our Story Band** has its own **Button Link** (a video, or any page such as /contact-us); empty, it plays the
  video of **Our Heritage**.

## 3. Common tasks

### Change a text or picture on a page
HAL Website › *the page* › *the section* → change the field → **Save**.
Example: the Financing page's FAQ is in **Financing › FAQ**; each question is a line you can add, move
(drag the handle) or delete.

### Header, footer, offices, social links
- **Global › Offices**: each office's opening hours also have a **First Day** / **Last Day** (filled in from
  "Monday – Friday" style texts): Google's opening hours and the showroom booking use them.
- **Global › Site Settings**: logo, phone-menu button, contacts block, footer, social links, legal links,
  WhatsApp, effects, and the Odoo pages (see §3.9).
- **Global › Navigation Menu**: the 6 menu items of the header (names and order).
- **Global › Offices**: addresses, phones, e-mails and opening hours shown in the footer and on Contact.
- **Global › Payment Logos**: the logos of the footer's payment bar.

### Vehicles
**Vehicles › All Vehicles** → **New** (or open one):
- *Summary*: name, type, seats, chassis, picture, short text, **Published** (visible on the website),
  **Show on Home**, **Show Price** (off by default; when off the price box is hidden), brochure (PDF).
- *Gallery*, *Overview*, *Specifications*, *Features & Equipment*, *Options & Related*: the tabs of the
  vehicle page. Left empty, that tab or section is hidden (no picture: the HAL placeholder picture).
- *Overview › Key figures*: the website shows the **first 4** of the list (one row of boxes); drag a line
  up or down to choose which. Fewer than 4 share the row.
- *SEO*: title and description for search engines.
- The filters (seating, type, chassis) come from **Vehicles › Options**.

### Accessories (shop products)
**Accessories › All Accessories** → open or create a product:
- Name, price, picture, **Published**, eCommerce categories (*Sales* tab); the **HAL Website** tab holds
  the accessory page's texts, specifications and **Featured on Home**. Only what you fill in is shown:
  an empty block or tab is hidden (no picture: the HAL placeholder picture).
- The **In stock / Out of stock** badge is shown only for products with **Track Inventory** ticked (*Sales*
  / *Inventory* of the product); products not tracked are always available and show no badge. An accessory
  shown **Out of stock** cannot be added to the cart from the website: its **Add** / **Add to Cart** buttons
  are greyed out (Request Quotation stays).
- The heart on a card adds the accessory to the visitor's wishlist (filled red heart); a second tap removes
  it.
- **Compare**: visitors put up to three published accessories side by side on **/accessories/compare**
  (category, availability, rating, compatible vehicles, key figures, specifications and the Fitment &
  Installation lists). It opens from the **Compare Accessories** button of the Accessories page (switch and
  label in **Accessories › Accessories Page › Shop & Filters**) and from **Compare** on the home page cards.
  Banner and SEO: **Accessories › Compare Page**. The table shows what each accessory has filled in: the
  more specification lines share the same names, the better they line up.
- Categories shown on the website: **Accessories › eCommerce Categories**.
- You see the accessories of the country selected in the company switcher (top bar), plus the ones shared by
  both countries (no **Website**), in HAL Website and in Odoo's other apps; tick both companies to see both.
  An accessory's country is its **Website** field.
- Prices per country: **Accessories › Options › Country Price Lists**.
- **Key figures** (HAL Website tab, shown in the Description tab): the website shows the **first 4** of the
  list; drag a line to choose which.
- **Reviews**: signed-in customers rate an accessory (1 to 5 stars) and write a comment in its **Reviews**
  tab, once per accessory; the website shows their first name and initial ("Amina M."). The stars under
  the accessory name (and on its cards) show the average of the reviews shown and open that tab. Visitors
  who are not signed in see a "Sign In to Review" button.
  - All reviews: **Accessories › Reviews** (filters Shown / Hidden, 4–5 stars, 1–2 stars; group by
    accessory). Switch **Shown on Website** off to hide a review: it disappears and no longer counts in the
    stars. You can also correct a review or enter one yourself (**New**).
  - One accessory: **Allow Reviews** on its HAL Website tab (off: no Reviews tab, no stars, no new reviews);
    its **Reviews** button lists its reviews.
  - Tab title, texts, and **Show new reviews at once** (off: a new review waits until you switch it to
    Shown on Website): **Accessories › Detail Page › Reviews**.

### Blog
**Website › Blog › Blog Posts** (Odoo's blog):
- Title, subtitle, cover picture (the post's banner and card picture), tags (= the categories on the
  cards and in the sidebar), **Published**, publishing date.
- The article text: open the post on the website and click **Edit**.
- The Home page shows the latest posts: **Home › Blog Section** (title, number of posts, which blog).

### Home page
**Home › Hero Slides** (the big sliding banners), **Quality You Can Trust** (logos: the card has room for 3,
the first 3 switched on are shown — the same on About Us), **Vehicles Section**
(vehicles with *Show on Home*), **Accessories Section** (tabs = categories marked *Show on Home*, products
marked *Featured on Home*), **Financial Partners**, **Blog Section**, **Happy Clients**, **Countries We
Serve**, **Page & SEO**.

### WhatsApp
**Global › Site Settings › WhatsApp**:
- **Offer WhatsApp** and the **number** of this country (with the country code, e.g. +255 754 888 111).
- The ready-made message (`{name}`, `{item}`… are filled in automatically), the pop-up texts, the
  "Prefer WhatsApp?" boxes and the **floating button** (bottom right of every page).
- Before WhatsApp opens, the visitor gives a name and phone: you receive a lead *Website: WhatsApp*.

### Website forms and leads
Every form (quotation, financing, after-sales, contact, WhatsApp) creates a lead in **CRM › Sales ›
Website Leads**, tagged with the form's name; the answers are in the lead's description and its **HAL
Website** tab. The team and salesperson are set in **Request Quotation › Request Wizard**, **Financing ›
Request Wizard**, **Contact › Message Form**, **After-Sales › Message Form** (or the website's CRM
settings). Spam is filtered automatically.

**Confirmation email to the visitor**: the same four menus have a **Confirmation Email** tab (per country):
switch it on or off, write the subject and the text (`{name}`, `{form}`, `{website}` and `{company}` are
filled in), choose whether the answers are summarised under the text, and where replies go (empty: the
company's email). The email uses the HAL layout (logo, red line, offices) and is kept on the lead. It needs
an email address on the company (**Settings › Companies**); the tab warns when there is none. The visitor's
own message is never repeated in it, and one address gets at most three confirmation emails a day.

### The Odoo pages (sign in, cart, checkout, wishlist, account, blog)
**Global › Site Settings › Odoo Pages**: the banner title, line of text and picture of each of these
pages, and the photo side of the sign-in card.

### Showroom visits
Visitors can book a visit of a showroom on the page **Book a Showroom Visit** (`/book-a-visit`). Booking is off
until you switch it on for an office.

**Turn it on for an office.** **Showroom Visits › Offices & Hours**, open the office, tab **Showroom Booking**,
switch on **Take Showroom Visits**, then set how long a visit lasts, how many visitors you can welcome at the
same time, how many days ahead people can book, the minimum notice in hours, the office's time zone, the staff
who receive the visits and any closed dates (holidays, stock taking).

**Visiting times.** Visitors can only book during the office's opening hours (tab Opening Hours; each line needs
its First and Last Day). Visits start one after the other from opening time; the last one ends at closing time.
A time disappears as soon as it is full, too soon, or on a closed date; two people can never get the same last
place.

**Buttons.** While at least one office takes visits, a red **Book a Showroom Visit** button appears under that
office on the Contact page, and each vehicle page shows **Book a Visit to See It** (it chooses that vehicle in
the form). Switch every office off and the page and its buttons disappear.

**What happens with each visit.** The staff get a meeting in their Odoo Calendar (with an invitation email), a CRM
lead tagged "Website: Showroom Visit" is created, and the visitor gets a confirmation email with the details, a
calendar file and a link to cancel. If they cancel, the time becomes free again, the meeting is archived and the
staff are told. A reminder goes out before the visit (24 hours by default).

**Change the texts.** **Showroom Visits › Booking Page**: banner, steps, thank-you, button labels, cancel page,
confirmation email, reminder, and the sales team and tags of the leads. Each tab has its own "Reset" button.

**Manage the visits.** **Showroom Visits › Visits** (list or calendar). Open a visit to mark it **Visited** or
**Cancel** it. When you cancel a coming visit, the visitor gets the cancellation email (Booking Page ›
**Cancellation Email**: your own subject and text, with a link to book again; switch it off if you prefer to
call them). To change a time, cancel the visit and book a new one on the website.

### Google (structured data)
Every page carries a short, invisible description for Google (the schema.org language): who the company is
(name, logo, social links, head office phone and email); on Home and Contact each office (address, phones,
email, map point, opening hours); the path of the page (Home › Vehicles › LC 7SX); each accessory (name,
pictures, price, in stock or not, the customers' stars) and each vehicle (name, pictures, make, model, seats,
and the price only when the page shows one). Google may use it for richer results (opening hours, a breadcrumb
instead of the address, an accessory's price and stars). Nothing changes on the pages and everything comes from
what the website already shows, so keep these filled: Site Settings › Contacts Block › Company Name, the header
logo, the Social Links, Global › Offices (with the First / Last Day of each opening-hours line) and Vehicles ›
Options › Chassis › **Make** (Land Cruiser chassis get Toyota automatically). In **Global › Site Settings › Google (Structured Data)** you can
switch each part off, choose what kind of business the offices are (automotive business by default), give a price
range (e.g. "$$$"; empty: none) and the brand of the accessories (HAL by default). Once the website is public,
paste a page address into Google's Rich Results Test (search.google.com/test/rich-results) to see what Google
reads; Search Console then reports any problem.

### Website order alerts and escalation
**Online Orders › Alerts & Escalation** (per country): who gets an alert when a customer places a website
order (empty: the order's salesperson and team leader), and what happens when nobody takes care of it:
**level 1** after a number of hours (alert + a to-do for the salesperson), **level 2** later for the managers
you choose (empty: no level 2). Hours can count working hours only (the company's working schedule in
Settings › Companies › Working Hours — check its timezone). Someone stops the alerts by clicking
**Acknowledge** on the order; a delivered or cancelled order stops them too. The subjects and texts are
yours (`{order}`, `{customer}`, `{amount}`, `{website}`, `{hours}` are filled in); each alert is kept on the
order. **Online Orders › Orders Waiting** lists the orders nobody has acknowledged yet (also the filter
"Website Orders Waiting" in Sales and in Website › Orders).

### Privacy Policy and Terms of Service
**Legal Pages › Privacy Policy** and **Legal Pages › Terms of Service** (one of each per country): write the
text in **Content** (headings, lists and links are kept), set **Last Updated**, then switch on **Show on
website**. Until then visitors get "page not found" and nothing links to the page; you can still check it
with **View on Website**. Once shown, the footer gets a small legal row and the forms' consent lines link to
the page. A link entered in **Global › Site Settings › Legal** (e.g. a group policy published elsewhere)
replaces the page everywhere.

### Page not found (404)
**Global › Page Not Found**: the banner, the message, the two buttons, the accessory search (on or off) and
the "popular pages" cards shown for an address that does not exist. Use **View on Website** to see it.

### Loading effects
**Global › Site Settings › Effects**: the grey "skeleton" shown while sections load on scroll (and on the
photo side of the sign-in card as the page opens). On or off per country.

### Search engines (SEO)
Each page has a **Page & SEO** menu: the title and description shown by Google, and the social-sharing
picture.

### Dropdowns
Every dropdown of the website (forms, shop sorting, checkout address…) opens the HAL list: long lists (10
choices or more, e.g. countries) have a search box. Nothing to set up.

## 4. Countries

- **Configuration › Regions** (managers): which website is which country.
- **Configuration › Copy Country Content** (managers): copy the pages of one country to the other (for
  example, prepare Kenya from Tanzania), then adapt them.
- Each country has its own vehicles, accessories, prices (TZS / KES), offices and WhatsApp number.
- Forms start with the website's country: the **Country** lists of the quotation, financing and contact
  forms, and the country of a new address at checkout or in the customer account (HAL Tanzania: Tanzania,
  HAL Kenya: Kenya). The website's country is its region (**Configuration › Regions**), else its company's.

## 5. If something does not look right

| Problem | What to do |
|---------|------------|
| A change does not show | Refresh the page (Ctrl+Shift+R / Cmd+Shift+R). Check you edited the right country (the form's title). |
| A section disappeared | Its **Show** switch is off, or it has no published items. |
| A line is grey in a list | Its **Active** switch is off: it is hidden on the website. Switch it on to show it again. |
| A section shows no lines | Every line of it is switched off (grey). Switch one on, or empty the list to get the design's lines. |
| A tab or block is missing on a vehicle / accessory page | It is empty for that vehicle / accessory: fill it in (e.g. Specifications, Key Figures, Quick Specs). |
| A vehicle / accessory is missing | **Published** is off, or it belongs to the other country's website. |
| I broke a section's texts | **Reset to default** in that section, or empty the fields. |
| Load the design's content again | **Configuration › Load Design Content** fills the empty fields with the design (it never overwrites what you typed). |
| Customers cannot pay | Website › Configuration › Payment Providers: a payment method must be enabled for the country (Cash on Delivery needs a delivery method that allows it). |
