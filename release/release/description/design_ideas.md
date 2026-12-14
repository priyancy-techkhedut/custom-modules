# Five ways to make the page stand out

Most store pages are a stack of the same kind of picture: a dark hero, then one picture per menu with a title and
screenshots. Ours stays a stack of webp images too (the store page shows images best and the text in them cannot be
copied), but each idea below gives the stack **a story or a place**, so a buyer scrolls through a resort, not a
list of menus. The words for every section are in the *Store Content* PDFs; the screenshots are named by id.

## Rules for every idea

- **Size:** every image 2000 px wide, saved as webp at about 80% quality, under 600 KB; 12 to 18 images on the page.
- **Readable on a phone:** the store page shrinks the images on phones, so no text smaller than 28 px at 2000 px
  wide, and no more than about 40 words of text on one image.
- **Our colours:** the app's own light theme, never dark teal or navy for big areas (the owner's rule).
- **Our fonts:** *Outfit* for titles, *Plus Jakarta Sans* for text (the fonts the app uses).
- **Nothing to copy:** show screens and benefits only. Never developer mode, technical names, settings that reveal
  how something is calculated, or code.
- **Always on the first image:** the app icon, *Resort Management*, Odoo 19, the ticks *Community · Enterprise ·
  Odoo.sh*, info@techkhedut.com and techkhedut.com, as on the other TechKhedut pages.
- **The Enterprise add-on** gets its own shorter page in the same idea (5 to 8 images), with the waves icon.

| Colour | Hex | Use |
|---|---|---|
| Sun | `#FFCE5C` | Highlights, numbers, buttons, the sun |
| Sun soft | `#FFF3D3` | Glows, soft panels |
| Soft aqua | `#9FE3E8` | Sky, water, backgrounds |
| Aqua | `#4FB8C0` | Deeper water, section bands |
| Mist | `#EEF7F7` | Light page background |
| Line | `#D5E6E8` | Frames, dividers |
| Ink | `#12343B` | Text and thin lines only |
| Muted | `#4F6F75` | Secondary text |
| White | `#FFFFFF` | Cards, waves, the palm |

---

## Idea 1 (recommended): One day at the resort

**The idea:** the page *is* one day. The sky at the top of each image moves from sunrise to night as the buyer
scrolls: pale pink and sun soft at 6:00, bright aqua at noon, warm orange at 19:00, deep blue at 23:00 (the only
dark image, with the Control Room in its dark theme). Each image is an hour of the resort, with a big clock time and
the people of that hour.

**Why it stands out:** nobody else tells the product as time passing; it shows how the parts work together, and
the light-to-dark sky matches the app's own light and dark themes.

**The images, top to bottom:**

1. **Hero, 6:00, sunrise.** The palm icon, the name, the ticks, one line: *Your whole resort, from sunrise to night
   audit.* Screenshot: `cr_overview` on a laptop.
2. **6:30, plan the rounds.** Housekeeping rounds planned in one click, the staff app on a phone. Screenshots:
   `hk_rounds`, `staff_app`.
3. **8:00, breakfast and all inclusive.** Meal plans, wristbands, charge to room. Screenshots: `packages`,
   `wristband`, `redemptions`.
4. **10:00, guests arrive.** The kiosk on a tablet in the lobby, online check-in on a phone. Screenshots: `kiosk`,
   `online_checkin`, `arrivals`.
5. **11:00, the front desk.** The tape chart and a new booking. Screenshots: `tape_chart`, `booking_wizard`.
6. **12:00, the booking site sells.** Booking site, trip builder, deposit paid online. Screenshots: `website_home`,
   `website_property`, `website_book`.
7. **14:00, activities and spa.** Screenshots: `activity_sessions`, `spa_bookings`.
8. **15:00, the guest app.** Requests, room service, the bill on the guest's phone. Screenshots: `guest_app_home`,
   `guest_app_services`, `guest_app_bill`.
9. **16:00, revenue.** Rates & Availability, forecast, rate advice. Screenshots: `rate_grid`, `forecast`,
   `rate_advice`.
10. **19:00, events and outlets.** A banquet event order, the bars and restaurants. Screenshots: `events`,
    `event_beo`, `outlets`.
11. **21:00, the owners.** Statements and the owners' portal. Screenshots: `owner_statements`, `owner_portal`.
12. **23:00, the night audit.** The day closed, the Control Room in dark theme. Screenshots: `night_audit`,
    `cr_dark`.
13. **Next morning: the key features grid**, sky back to sunrise, and the contact line.

---

## Idea 2: The resort map

**The idea:** the hero is an illustrated top view of a small island resort (beach, villas, tents, spa, restaurant,
lobby, back office, owners' villas) with numbered sun-yellow pins. Every following image opens with a small copy of
the map, its pin lit, so the buyer always knows *where* in the resort the feature lives.

**Why it stands out:** it looks like the map guests get at check-in, and it echoes the app's own *Resort Map*
screen.

**Pins and images:** 1 Lobby (`kiosk`, `arrivals`, `tape_chart`), 2 Villas and tents (`unit_types`, `resort_map`),
3 Housekeeping (`hk_board`, `staff_app`), 4 Restaurant and bars (`outlets`, `packages`), 5 Spa (`spa_bookings`,
`spa_treatments`), 6 Beach club and activities (`activity_sessions`), 7 Event lawn (`events`, `event_beo`),
8 Back office (`cr_overview`, `rate_grid`, `forecast`, `folio_form`), 9 Owners' villas (`owner_portal`,
`owner_statements`), 10 The guest's phone, floating above the map (`guest_app_home`, `website_property`).

---

## Idea 3: Two sides of every moment

**The idea:** each image is split down the middle. On the left the **guest** (soft aqua, a phone, a photo of a
beach or a room), on the right the **resort team** (mist, a laptop or tablet). The same moment on both sides:
the guest books online / the stay appears on the tape chart; the guest checks in on the phone / the arrivals board
turns green; the guest orders room service / the order reaches the kitchen and the folio.

**Why it stands out:** it shows at a glance that guests and staff work in one system, which is the product's
strongest point.

**Pairs:** `website_book` | `tape_chart`; `online_checkin` | `arrivals`; `guest_app_services` | `folio_form`;
`guest_app_bill` | `city_ledger`; `my_stays` | `guest360`; `owner_portal` | `owner_statements`;
for Enterprise: `ee_spa_online` | `ee_staffing`, `ee_sign` | `registration_card`.

---

## Idea 4: The travel brochure

**The idea:** the page looks like a printed resort brochure on a light linen background: screenshots in white
photo frames (slightly tilted), features as luggage tags, the booking engine shown as a **boarding pass** (the stay
dates, guests and deposit on a ticket stub), modules as **passport stamps** in sun and aqua, and handwritten-style
arrows to the important parts of a screen.

**Why it stands out:** warm and holiday-like where other pages are dark and technical; it speaks to resort owners,
not only to Odoo partners.

**Good pictures for it:** the boarding pass with `website_book`; photo frames with `website_property`,
`unit_types`, `resort_map`; stamps for the key features; tags for *Kiosk*, *Guest app*, *Owners' portal*.

---

## Idea 5: Every screen, every device

**The idea:** real places with real devices. A tablet on the lobby desk (`kiosk`), a phone in a guest's hand at the
pool (`guest_app_home`), a phone on a housekeeping trolley (`staff_app`), a laptop on the manager's desk
(`cr_overview`), a tablet at the restaurant (`outlets`), a phone in an owner's hand (`owner_portal`). Each image is
one place, with one short line and two feature ticks.

**Why it stands out:** buyers see at once that the app runs on phones and tablets for guests, staff and owners,
not only on the office computer.

---

## Small touches for any idea

- **A "What's inside" strip** after the hero: 8 round icons (Front desk, Booking site, Housekeeping, Outlets,
  Activities & spa, Revenue, Owners, Control Room), the same icons repeated on top of each section.
- **Phone screenshots in a phone frame**, desktop ones in a light laptop frame; never plain screenshots on a
  dark background.
- **One number per section** in sun yellow where the text gives one (for example *250 countries' holidays*,
  *5 languages*, *1,000 units on the tape chart in under a second*).
- **Light and dark:** use the Control Room's dark theme once, as a highlight (night audit or the hero), never for
  the whole page.
- **Arabic:** one small screenshot with the app in Arabic (right to left), next to *5 languages*.
- **The add-on page** repeats the chosen idea with the waves icon and a band: *Needs Resort Management and Odoo
  Enterprise.*
