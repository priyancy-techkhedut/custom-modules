# Resort Management (tk_resort): user guide

For the people who use the app every day, and for the administrator who sets it up. Version 19.0.1.3.0, Odoo 19.

**How to read this guide**

* Menu paths look like this: *Resort → Front Desk → Tape Chart*. Buttons and fields are in *italics*, with the
  label you see on the screen.
* Some screens need a role (for example *Front Desk*) or a feature switch in Settings (for example *Spa*). The guide
  says so. If you do not see a menu or a button, ask your administrator.
* Amounts are in the resort's currency.

## Contents

1. [What the app does](#1-what-the-app-does)
2. [Getting started (administrator)](#2-getting-started-administrator)
3. [Front desk](#3-front-desk)
4. [Housekeeping](#4-housekeeping)
5. [Maintenance](#5-maintenance)
6. [Outlets: bars and restaurants](#6-outlets-bars-and-restaurants)
7. [Activities, spa and events](#7-activities-spa-and-events)
8. [Revenue manager](#8-revenue-manager)
9. [Owners](#9-owners)
10. [Manager and accountant](#10-manager-and-accountant)
11. [The guest's side](#11-the-guests-side)
12. [AI features (optional)](#12-ai-features-optional)
13. [Good to know](#13-good-to-know)
14. [Glossary](#14-glossary)

---

## 1. What the app does

The app runs a resort in Odoo: the stay (rooms, villas, tents, day-use cabanas), what the guest does during the stay
(meals, outlets, activities, spa, events) and the money (folios, deposits, invoices, the night audit). It uses
Odoo's own apps for accounting, payments, Point of Sale, the website, maintenance, employees and loyalty. It needs
no paid service. Features you do not use stay hidden.

* **Front desk**: tape chart, bookings, check-in and check-out, room moves, guest requests, folios, night audit,
  Guest 360, resort map, control room.
* **Housekeeping**: automatic tasks, a board, inspection, planned rounds, a phone app that works offline, lost and
  found.
* **Maintenance**: repairs that take units out of order or out of service.
* **Outlets**: charge to room, all-inclusive packages and wristbands, room service by QR code.
* **Activities, spa and events**.
* **Revenue**: rate plans, prices, restrictions, forecast, rate advice, channels, travel agents.
* **Owners**: contracts, rental pools, monthly statements, an owners' portal.
* **Guests**: a booking site, a guest app, online check-in, a check-in kiosk.
* **AI (optional)**, with the resort's own AI provider.

---

## 2. Getting started (administrator)

### 2.1 Install

1. In *Apps*, install *Resort Management | TechKhedut*. Odoo installs the apps it needs with it (Invoicing, Point
   of Sale, Website, Maintenance, Employees, Loyalty and others) and the *TechKhedut AI* module (`tk_ai_core`). The
   app needs that module even if you never use AI.
2. The app creates a first property for your company: *Resort → Configuration → Properties*.

If you run more than one resort, first switch on *Multiple Properties* ([2.8](#28-settings-and-feature-switches)).
Then you can choose the property on unit types, zones and bookings.

### 2.2 The first property

A property is one resort. Open *Resort → Configuration → Properties* and open it.

1. Fill in *Name*, *Code* (a short code for the tape chart and reports) and *General Manager*.
2. In *Operations*, set:
   * *Time Zone*: arrivals, departures, the business date and the night audit follow it.
   * *Check-in From* and *Check-out Until*.
   * *No-show at Night Audit*: arrivals not checked in when the audit closes their day become no-shows, with the
     policy's fee.
   * *Automatic Night Audit* and *Night Audit At* (local time; 03:00 closes the day before).
   * *Area Unit*, *Inspect After Cleaning* (a cleaned unit is ready only once inspected), *Stay-over Service Every*
     (nights; 0: none) and *Keep Lost Items* (days).
3. *Business Date* cannot be typed. It starts on the day the property is created and moves forward only with the
   night audit ([13.1](#131-the-business-date-and-the-night-audit)).
4. In *Address*, enter the address and contacts. *Latitude* and *Longitude* are used for weather alerts and the map
   on the booking site.
5. In *Access*, leave the list empty so everyone with resort access sees the property. If you add people, only they
   and resort managers see it.

Other tabs are explained where they are used: *Registration Card* ([3.5](#35-check-in)), *Guest App*
([3.6](#36-online-check-in-and-the-kiosk)), *Booking Site* ([2.9](#29-the-booking-site-and-payments)), *Revenue*
([8.7](#87-rate-advice-and-autopilot)).

### 2.3 Zones, unit types and units

**Zones** group units for housekeeping rounds and the map. In *Resort → Configuration → Zones*, click *New*. For a
floor inside a building, choose the building in *Inside*.

**Unit types** are what you sell. In *Resort → Units → Unit Types*, click *New*:

1. Fill in *Name*, *Code* and *Category*. Choose *Overnight* (by the night) or *Day Use* (for the day; no night audit
   charge).
2. In *Capacity*: *Guests in Price*, *Max. Guests*, *Max. Adults*, *Max. Children*, *Max. Extra Beds*. Guests above
   *Guests in Price* pay the extra adult or child price.
3. Describe the beds and area, add *Amenities*, texts and a picture. The booking site uses them.

**Units** are the physical rooms, villas, tents and cabanas. In *Resort → Units → Units*, click *New*:

1. Enter the name (its number), *Unit Type*, *Zone* and *Floor*.
2. **Multi-key villa**: create the villa as a unit, then each bedroom as a unit with the villa in *Part Of*. Booking
   the villa blocks its bedrooms; booking a bedroom blocks the villa.
3. **Connecting units**: set *Connects To*. It works both ways.

You cannot archive a unit, or change its type, while it has future nights booked.

### 2.4 Rate plans and prices

1. Open *Resort → Rates → Rate Plans* and click *New*.
2. For your main plan, choose *Own Prices*. In *Default Prices*, add a line per unit type: *Price per Night*, *Extra
   Adult*, *Extra Child*.
3. For a plan that follows another (non-refundable, breakfast included), choose *Derived*, then *Derived From* and an
   *Adjustment* (−10 *Percentage*, or 25 *Amount per Night*).
4. Choose a *Cancellation Policy* (*Resort → Rates → Cancellation Policies*).
5. Add tourist taxes in *Resort → Rates → Tourist Taxes*.

Prices for single dates are set later in the grid ([8.1](#81-the-rates--availability-grid)).

### 2.5 Users and roles

In *Settings → Users & Companies → Users*, open the person and, in the access rights, give a role on the *Resort*
line.

| Role | What the person can do |
|---|---|
| *User* | Read properties, units and guests. Create guest requests. |
| *Housekeeping* | Clean units, report their status, use the staff app. |
| *Housekeeping Supervisor* | Housekeeping, plus assign tasks, inspect, plan the rounds, manage lost and found. |
| *Maintenance* | See every repair; take units out of order or out of service. |
| *F&B* | Work at the outlets' tills and charge to rooms (includes Point of Sale rights). |
| *Activities & Spa* | Run activities and the spa: sessions, bookings, waivers. |
| *Front Desk* | Book, check in and out, create guests, invoice and take payments. |
| *Revenue Manager* | Front Desk, plus rate plans, prices, restrictions, taxes, policies; may book despite restrictions. |
| *Manager* | Everything. Sets up properties, units and configuration; sees every property. |

The Odoo administrator is a *Manager* from the start.

### 2.6 Configuration lists

*Resort → Configuration* (managers) holds lists that come with starting records. Check them once:

* *Unit Categories*, *Amenities*, *VIP Levels*, *Guest Preferences* (a preference marked *Celebration* makes upgrades
  more likely, [3.15](#315-upgrade-offers)).
* *Request Types*: the team, *Answer Within* (minutes) and *In the Guest App*.
* *Housekeeping Checklists*: steps per kind of task, per unit type when they differ.
* *Booking Sources*, *Meal Plans*, *Meals*, *Holidays*, *Resort Maps*, *Check-in Kiosks*.
* *Loyalty Programs*: choose one on the property (*Loyalty Program*) and guests earn points at check-out.

### 2.7 Folios and fees: products

In *Resort → Configuration → Settings*, block *Folios*, choose the product of *Deposits* (give it an advance-payments
account and your taxes on advances) and of *Cancellation and No-show Fees*. See also
[10.3](#103-for-the-accountant).

### 2.8 Settings and feature switches

*Resort → Configuration → Settings* is for Odoo administrators. All feature switches are off after the install.

| Setting | Effect |
|---|---|
| *Multiple Properties* | Shows the property on units, zones, unit types and lists. |
| *Activities* | Shows the *Activities* menu. |
| *Spa* | Shows the *Spa* menu. |
| *Events* | Shows the *Events* menu. |
| *Channels and Agents* | Shows *Reservations → Channels*: OTA calendars, conflicts, channel API, travel agents, commissions. |
| *Owners* | Shows the *Owners* menu. |
| *Check-in and Check-out*, *Area Unit* | Defaults for new properties. |
| *Holds* | Hours a hold keeps its units. |
| *Confirmation E-mail* | E-mails the guest when a reservation is confirmed. |
| *Agent Commissions* | Product of travel agents' commission bills (with *Channels and Agents* on). |

### 2.9 The booking site and payments

The app adds *Book Your Stay* to your Odoo website (your website address followed by `/resort`).

1. On the property, tab *Booking Site*, tick *Sold on the Website*.
2. Set *Deposit Online* (share paid online to confirm; 0: confirmed at once, paid at the resort), *Minutes to Pay*
   (how long units are held while the guest pays) and *Longest Online Stay*. Write the *Booking Conditions*.
3. Tick *Sold on the Website* on each unit type and rate plan you sell online.

A unit type is offered when it is free on every night, the plan sells it and no restriction stops it.

**Payments.** Online payments (website deposits, payment links, kiosk and guest app) use Odoo's payment providers with
**the resort's own merchant account**: *Invoicing → Configuration → Payment Providers*. Without an enabled provider,
website bookings are confirmed at once and paid at the resort.

---

## 3. Front desk

Most of this chapter needs the *Front Desk* role. The day goes: tape chart and arrivals, check-ins, requests and
charges, check-outs, then the night audit.

### 3.1 Tape chart

Open *Resort → Front Desk → Tape Chart*. Units are rows, grouped by type; dates are columns; each stay is a bar.

* *Earlier*, *Today*, *Later* move in time; *2 weeks*, *Month*, *2 months* zoom.
* Counters show *Arrivals*, *Departures*, *In house*, *Dirty* and *Ready*. The legend explains colours: on hold,
  confirmed, in house, checked out, group, balance due, VIP, housekeeping status, out of order.
* Stays without a unit sit in a lane of their type.

What you can do:

* Click a bar to open the reservation. Click a free cell to book that unit and date.
* Drag a bar to other dates or another unit. If the new unit is of another type, the app asks first: the stay is
  priced again at that type's rate.
* Drag the right end of a bar to extend or shorten the stay.
* A stay in house can only change its end, or move to another unit from today.

The server checks every change. A refused change is explained and the chart reloads. The chart updates by itself
when housekeeping changes a unit's status.

### 3.2 New booking

1. Open *Resort → Reservations → New Booking*, or click *New Booking* on the tape chart.
2. Choose the *Guest* (type a new name to create one), the *Stay* (arrival → departure) and the *Guests*.
3. Optional: a *Unit Type* or *Rate Plan* to narrow the list, a *Source*, a *Group*.
4. The list shows each unit type and plan with *Free*, *Per Night*, *Accommodation*, tourist tax and *Total*. Grey
   lines cannot be booked; *Why Not* says why.
5. In *Book*, type how many units you want.
6. Click *Book & Confirm*, *Hold* (units kept for the hours set in Settings) or *Save as Quotation* (holds nothing).

* **All Properties** (with *Multiple Properties*): shows what every property can sell for these dates, each in its own
  currency. A reservation is for one property.
* **Override Restrictions** (revenue managers): also offers what minimum stays, closures and stop-sells forbid.
  Capacity and prices always apply.
* **Groups**: create the group first in *Resort → Reservations → Groups* with *Organizer*, *Group Rate*, *Cut Off
  Date* and blocks (unit type, dates, units). *Confirm* holds the units until the cut-off date; then units not
  picked up go back on sale (or click *Release Unpicked Units*). Choose the *Group* when you book its guests.

### 3.3 Change or cancel a booking

Open the reservation (search by guest, number or *External Reference*).

* *Add Units* adds units. *Confirm* confirms a quotation or hold. *Send Confirmation* e-mails it again.
* Edit the *Units* tab while the reservation is a quotation, on hold or confirmed. The list icon on a line shows each
  night's price.
* *Cancel Reservation* shows the *Cancellation Fee*. A manager can tick *Waive Fee*. Enter a reason and click *Cancel
  Reservation* (or *Keep It*). The fee is posted to the guest's folio.
* *Back to Quotation* reopens a hold, a cancelled booking or a no-show.

### 3.4 Arrivals, departures and in house

* *Resort → Front Desk → Arrivals*: confirmed reservations arriving on the business date or that should have
  arrived. After midnight, until the night audit, "today" is still the business date.
* *Resort → Front Desk → Departures*: stays in house leaving on the business date or that should have left.
* *Resort → Front Desk → In House*: every stay in house.

Before guests arrive, click *Assign Units* on reservations without a unit. The app picks free units: inspected first,
then clean, then dirty. Out-of-service units are never picked. Read *Special Requests* and *Internal Note* (tab
*Notes*) and the guest's Guest 360.

### 3.5 Check-in

1. On the reservation, click *Registration Card*.
2. Fill in nationality, date of birth, *Next Destination*, *Purpose of Stay*, the document (type, number, *Issued By*,
   *Valid Until*, *Document Photo*), the property's own fields and the marketing consent.
3. Let the guest sign. Save. The card is complete with document, nationality and signature.
4. Click *Check In*.

The check-in is refused when the business date is not within the stay, when the card is required and not complete,
when the property checks in to ready units only and a unit is not ready, or when no unit of the type is free (move a
booking on the tape chart).

At check-in the app assigns missing units, gives the stay a **guest pass** code and opens the main folio. Nights
already closed (a late arrival) and day-use units are charged at once.

**Wristbands.** Click *Wristbands* to print one QR wristband per guest. If one is lost, click *Lost? New pass* next to
*Guest Pass*: the old wristbands stop working.

**Set up (managers).** On the property, tab *Registration Card*: *Registration Card Required*, *Check In to Ready
Units Only*, *Ask Guests to Rate Their Stay*, the fields your country or team asks for, and the text above the
signature.

### 3.6 Online check-in and the kiosk

Guests can fill the card themselves. The desk's rules apply.

**Online check-in.** On the property, tab *Guest App*, set *Online Check-in Link*: days before arrival the guest gets
an e-mail with the link (0: never). It is not sent when the card is already signed. On arrival, the card is complete:
check the guest in and hand over the key.

**The kiosk** is a tablet in the lobby. Managers set it up:

1. *Resort → Configuration → Check-in Kiosks*, *New*. Choose the property.
2. *Payment at Check-in*: *Paid at the Desk*, *Offered* or *Required*. With the last two, the guest pays what is left
   on their phone through a QR code.
3. *Back to Start After*: seconds without a touch before the kiosk forgets the guest.
4. Click *Open the Kiosk*, and open the same *Address* once on the tablet, full screen or added to the home screen.
   *New Address* replaces it.

The guest finds the booking with the last name and booking number (or the channel's number), for arrivals of the
business date. After many wrong searches the kiosk pauses. When the kiosk cannot check the guest in (room not ready),
the guest is registered and the desk gets a to-do: finish the check-in at the desk. The guest's steps are in
[11.3](#113-the-kiosk).

**Passport reading.** The camera works only when your Odoo site uses HTTPS. The passport is read in the browser;
nothing is sent to another service. Typing the details and photographing the ID page always works. Before going live,
test your tablet in *Resort → Configuration → Passport Reader Test* (*Test on This Device*): 30 to 50 real documents
in the lobby's light; the goal is 90 % read correctly within 10 seconds.

### 3.7 Room moves

1. On the reservation, tab *Units*, click the exchange icon (*Move to another unit*) on the line.
2. Set *From Night*, *Unit Type* and the new unit in *To* (free units only).
3. *Keep Price* keeps the nights' prices. Untick it to price them again with today's rates.
4. Enter a reason and click *Move*.

You can also drag the bar on the tape chart.

### 3.8 Guest requests

Requests come from the desk, the phone, the guest app and the kiosk. Every resort user can create one.

1. Click *New* in *Resort → Front Desk → Guest Requests*, *Requests* on the reservation, or *Request* in Guest 360.
2. Choose the reservation, *Unit* and *Request* type; write what the guest asks. Save.

The request goes to its team:

* **Housekeeping**: the unit's *Guest Request* task of the day. When the task is done, its requests are done; the
  unit's cleaning status does not change.
* **Maintenance**: a repair request. When the repair is done, the request is done.
* **Front desk** and **concierge**: handled in the list with *Start*, *Done*, *Cancel*.

*Task / Repair* opens the task or repair. A request past its target time is *Late* (red). Check-out cancels requests
still open.

### 3.9 Folios and payments

A folio is a running bill of a stay for one payer. A stay has a main folio and can have more (the company pays the
room, the guest the bar).

* **Open it**: on the reservation, the *Balance · n folios* button, or *Open Folio* when there is none yet. All folios:
  *Resort → Front Desk → Folios*.
* **Post a charge**: *Post a Charge*, choose the product, check *Description*, *Quantity*, *Unit Price*. Keep *Follow
  Routing* to send it to the folio that pays extras. Click *Post*.
* **A second payer**: in the reservation's folios, click *New*, choose the *Payer* and tick *Pays Accommodation*,
  *Pays Tourist Tax* or *Pays Extras and Fees*. The main folio takes everything else.
* **Deposit**: *Deposit*, enter the amount. Tick *Paid Now* and choose *Paid With*, or leave it off: the deposit
  invoice opens for you to send; the guest pays online. The final invoice deducts paid deposits.
* **Correct**: the undo icon on a line adds a correction that cancels it. The original stays. Closed days cannot be
  edited ([13.2](#132-why-closed-days-are-locked)).
* **Move a posting**: the arrows icon on a line, then choose the other folio of the stay in *Move To* and click
  *Move*. It works on closed days too; invoiced lines stay where they are.
* **eWallet**: *Pay from eWallet* when the payer has money on one.
* **PDF**: print *Guest Folio*.

### 3.10 Check-out

1. On the reservation, click *Check Out*. An early departure shows a warning: the stay ends today, later nights are
   not charged.
2. For each folio, choose *Settle*: *Pay Now* (with *Paid With*), *City Ledger* (the payer needs *Direct Billing* on
   its contact), *Leave Open*, or *eWallet*.
3. Click *Check Out*.

Each folio becomes an invoice to its payer; nights not yet posted are posted first. The unit becomes dirty with a
departure clean. Guests earn loyalty points if the property has a program, and get a rating e-mail if the property
asks. Unpaid invoices are in *Resort → Front Desk → City Ledger*.

### 3.11 Night audit

Run it every night after the last departure is checked out.

1. Open *Resort → Front Desk → Run the Night Audit* (or *Night Audit* on the property).
2. Check *Day to Close*, *Units in House*, *Arrivals Not Checked In*, *Holds to Release*, *Arrivals Become No-shows*.
3. If it says *Check out or extend these stays first*, do that and come back.
4. Click *Close the Day* and confirm.

The audit posts tonight's accommodation and tourist tax for every unit in house (once per night), applies no-shows
and their fees, releases holds, creates the next day's housekeeping tasks and moves the business date forward. Past
audits: *Resort → Front Desk → Night Audits*.

### 3.12 Guest 360

Click *Guest 360* on a contact, a reservation, a folio or the resort map. A panel shows the profile with allergies
first, preferences, stays, nights, spend, rating, cancellations and no-shows; the stay now or next with its balance;
*Upgrades worth offering* (*Give*); *Open requests* (*Request* adds one); activities and spa booked; loyalty and
eWallet cards; past stays; what the guest said.

### 3.13 Resort map and control room

**Resort map**: *Resort → Front Desk → Resort Map*. Your site plan with each unit coloured: in house, arriving (ready
or not), leaving today, free and ready, free to clean, out of order or service.

* Filters: *All*, *Arrivals*, *To clean*, *In house*, *Out of order*.
* Click a unit: status, guest, *Guest 360*, *Check in* (opens the reservation), *Mark as cleaned* (Housekeeping, Front
  Desk, Maintenance), and *Something broken?* with *Report* (a repair request).
* To set it up (managers): *Resort → Configuration → Resort Maps*, *New*, choose the property, upload the *Site Plan*
  (PNG, JPEG or WebP). Click *Open the Map*, *Draw the units*: click at least three points around a unit, choose the
  unit, *Add*. Click *Save*.

**Control room**: *Resort → Front Desk → Control Room*, a dark screen for a wall, for the business date. Tiles: *In
house*, *Arrivals* and *Departures* (done / total), *Occupancy*, *Rooms ready for arrivals*, *Housekeeping*, *Guest
requests*, *Activities*, *Outlets today*. Lists: *Still to arrive*, *Still to leave*, *Requests*, *Alerts* (late
requests, VIP arrivals, rooms not ready, departures with a balance, channel conflicts, weather). Click a line to open
it. The screen updates by itself.

### 3.14 Guest reviews

With *Ask Guests to Rate Their Stay* on, guests rate the stay from an e-mail after check-out. Ratings come to
*Resort → Front Desk → Guest Reviews*; unhappy ones are red.

1. Open a review and read *What the guest wrote*.
2. Write *Our Reply* and click *Send the Reply* (an e-mail on the stay's chatter).

Filters: *Unhappy (1–2)*, *Not Answered*.

### 3.15 Upgrade offers

The app finds better unit types that are free for the rest of a stay and fit the party, ranked by the chance of a
yes and what they are worth.

* On the reservation, tab *Upgrades*, click *Find Upgrades*. *Accept* moves the stay to a free unit of the better type
  from today (nights already spent stay where they were) and adds the offer to each night's price. *Decline* closes it.
* In Guest 360, click *Give*. All offers: *Resort → Reservations → Upgrade Offers*.
* Guests see the top two in the guest app. *Upgrade me* sends the desk a request with *Give the Upgrade* and *Decline
  the Upgrade*.

---

## 4. Housekeeping

### 4.1 Where tasks come from

The app makes the tasks:

* a check-out makes the unit dirty and creates a *Departure Clean*;
* the night audit creates *Stay-over Service* tasks (as often as set on the property) and *Arrival Check* tasks for
  arriving units not ready; units of today's arrivals get priority *Guest Arriving*;
* housekeeping requests create one *Guest Request* task per unit and day;
* when out-of-order works end, the unit becomes dirty with a *Deep Clean*.

Tasks copy the steps of the checklist for their kind (a checklist for the unit's type comes first). A supervisor can
make the day's tasks again with *Today's Cleaning* on the property; it never doubles a task.

"Today" is the property's business date. After midnight and before the night audit, you still work the day before.

### 4.2 The board and inspection

Open *Resort → Housekeeping → Board*. Today's tasks are in columns: *To Do*, *In Progress*, *Cleaned*, *Inspected*,
*Skipped*.

1. Open a task and click *Start*.
2. Tick the steps in *Checklist*. Add a note or photo in *Note and Photo*.
3. Click *Done*, or *Do Not Disturb* if the guest wants no service.

Filters: *Today*, *My Tasks*, *Not Assigned*, *Open*, *To Inspect*.

**Inspection (supervisors).** With *Inspect After Cleaning* on, a cleaned unit is ready only after inspection. Filter
*To Inspect*, open the task, click *Inspected* or *Clean Again*.

**Unit status.** *Resort → Housekeeping → Unit Status* shows each unit by zone, its status, today's occupancy and any
block, with *Mark Clean*, *Mark Inspected* (supervisors) and *Mark Dirty*.

### 4.3 Plan the rounds (supervisors)

1. Open *Resort → Housekeeping → Plan the Rounds*. Check the *Date*, choose who is *On Duty Today*, set *Minutes per
   Shift*.
2. Tick *Share Again What Is Given* to share again tasks given but not started. Otherwise only unassigned tasks are
   given out.
3. Read the preview (units, arrivals, time, zones per person; rounds over the shift are red) and click *Plan*.

Times are learnt from tasks done, per kind of task and unit type. Arrivals are shared out first and come first in
each round. Units of a zone stay together.

### 4.4 The staff app on your phone

1. On the phone, open your Odoo address followed by `/tk_resort/hk` and log in (or *Resort → Housekeeping → Open the
   Staff App*). Add it to the home screen.
2. Tabs: *Mine* (your tasks and unassigned ones), *All*, and *To Inspect* for supervisors.
3. Swipe a card right when done, left for do not disturb. Supervisors: right is *Inspected*, left is *Clean Again*.
4. Tap a card for *Start*, *Done*, the checklist, a note and a *Photo*.
5. *Report an Issue* sends a repair request; *Found an Item* records a lost item. Both can take a photo.

**Offline.** Without a connection the app keeps working. Your work is saved on the phone and sent, in order, when the
connection is back; the screen shows how many actions are *to send*. An action sent twice counts once. A refused
action shows *Refused*; the next ones still go through.

### 4.5 Lost and found

1. *Resort → Housekeeping → Lost and Found*, *New* (or *Found an Item* in the app). Describe the item; set *Category*,
   *Found In* (a unit) or *Found At* (a place), and *Kept In*.
2. The app suggests the *Last Stay* in the unit as the owner.
3. Click *Claimed* when the owner asks, *Returned* when it goes back (*Collected* or *Shipped*).
4. After the keeping period you get a to-do; a supervisor can click *Dispose Of*.

### 4.6 Out of order and out of service

* **Out of order**: not for sale on those nights (works, damage).
* **Out of service**: still for sale, never assigned automatically (a small issue).

1. *Resort → Housekeeping → Out of Order*, *New* (Front Desk, Maintenance, Housekeeping Supervisor).
2. Choose the *Unit*, the kind, a *Reason*, *From* and *Back On* (first night back). A booked unit cannot be blocked:
   the message names the reservation.
3. When the unit is back, click *Unit Is Back*.

The tape chart shows out-of-order units hatched and out-of-service units dashed.

---

## 5. Maintenance

Repairs use Odoo's *Maintenance* app. The *Maintenance* role sees every repair.

**Repairs on units** are in *Resort → Housekeeping → Repairs* and behind *Repairs* on each unit. They also arrive by
themselves from *Report an Issue* (staff app), *Report* (resort map), maintenance guest requests and the owners'
portal. Work on them as usual and move them to a done stage when finished.

**Take the unit off sale while repaired.**

1. On the repair, set *Resort Unit* and *While Repaired*: *Stays for Sale*, *Out of Service* or *Out of Order*.
2. Set *Blocked From* and *Expected Back On*. Save.

The repair creates the block, moves it when you change the dates, and finishes it in a done stage. This needs the
Front Desk, Maintenance or Housekeeping Supervisor role. After out-of-order works, the unit becomes dirty and gets a
deep clean before it is sold.

**Charge a repair to the owner** (with *Owners* on): enter *Charge to the Owner*. Once the repair is done, it goes on
the owner's next statement.

---

## 6. Outlets: bars and restaurants

Outlets are Odoo Point of Sale shops. Till staff need the *F&B* role.

### 6.1 Set up an outlet (managers)

1. Create the outlet in Point of Sale as usual.
2. Open it in *Resort → Outlets → Outlets* and choose the *Resort Property* (empty: any property).
3. Click *Set Up Charge to Room*. It adds a *Charge to Room* payment method.
4. For room service, click *Room Service QR Codes*: one table per unit on a *Room Service* floor, QR ordering on, and
   the cards to print. An order from a unit's card arrives linked to the guest staying there.

### 6.2 Charge to room

1. At the till, add the items and click *Room* (next to the customer).
2. Scan the wristband, or type the room or the guest's name. Choose the stay if several match.
3. Items the guest's package covers show as free.
4. Pay with *Charge to Room*. The amount goes to the guest's folio (item by item when the whole order goes to the
   room).

The cross next to the stay removes it from the order.

### 6.3 Packages, all-inclusive and wristbands

Revenue managers set packages in *Resort → Rates → Packages*; a rate plan sells one (*Package* on the plan).

* **Components**: services sold with every night (breakfast, dinner, a transfer). Each has a product (*Posted As*),
  a basis (per guest or unit, per night or stay), an amount and *Included in the Rate* or added on top. Each is posted
  to its own product.
* **Entitlements**: what package guests may have each day at the outlets: products or categories, outlets, hours
  (*From*, *Until*; across midnight works), *Items per Guest per Day*, *Value per Guest per Day*, *Adults Only*.

Each item given is recorded at its menu price. An item beyond the allowance is recorded and flagged, never refused
after the fact. *Resort → Outlets → Redemptions* lists them (filter *Beyond the Allowance*). *Resort → Outlets →
Package Leakage* compares what package guests had included and paid, per outlet, guest, product and day.

---

## 7. Activities, spa and events

Each needs its feature switch. Activities and spa staff need the *Activities & Spa* role.

### 7.1 Activities

**Set up.** *Resort → Activities → Activities*, *New*: *Category*, *Charged As* (product; its price is per
participant), *Child Price*, *Duration*, capacity, *Minimum Age*, outdoor, meeting point, *Guides Needed*. Tab
*Equipment*: equipment per participant. Tab *Waiver*: tick *Waiver Required* and write what the guest signs.

**Sessions.** *Resort → Activities → Sessions*, *New*: activity, *Start*, *End*, *Guides*. A guide is never in two
places; equipment is shared between sessions at the same time.

**Bookings.**

1. In the session, add a booking: stay, guest, adults, children (or use *Resort → Activities → Bookings*).
2. If a waiver is needed, click the pencil icon. The guest reads, types the full name, signs, and taps *Sign*.
3. On the day, mark *Came* or *No-show*.
4. Click *Done* on the session: who came is charged to the room. Unsigned waivers become no-shows.

**Weather alerts.** On the property, tick *Weather Alerts* and set *Wind Above* and *Rain Above* (coordinates needed).
Outdoor sessions of the next two days are checked against the free MET Norway forecast. Sessions over a limit show a
*Weather alert*, also in the control room.

### 7.2 Spa

**Set up.** On the property, set the *Spa* hours. Add *Resort → Spa → Spa Rooms* (with capacity) and *Resort → Spa →
Treatments*: *Charged As* (price per guest), *Minutes*, *Cleaning Minutes*, *Guests* (2 for couples), *Therapists*,
*Rooms*. Therapists are Odoo employees; their working hours and leaves are respected. *Gender for Guest Requests* on
the employee is used only when a guest asks for a female or male therapist.

**Book.** *Resort → Spa → Bookings* (calendar per therapist), *New*: treatment, stay, guest, time, therapist, room,
*Pressure*, *Therapist Requested*. A booking that overlaps the therapist (cleaning time included) or overfills the
room is refused. After the treatment click *Done*: it is charged to the stay's folio. Or *No-show*, *Cancel*.

The guest's spa preferences and *Spa Notes* are on the contact; only the spa team sees the notes.

### 7.3 Events

**Set up.** *Resort → Events → Venues*: area, *Rental Charged As* (price per day), capacity per layout. Layouts:
*Resort → Configuration → Room Layouts*.

1. *Resort → Events → Events*, *New*: event, *Organiser*, *Coordinator*, *Venue*, *Layout*, *Guests*, start, end.
   *Room Block* links the guests' group. *Charged to Stay* bills the event on a stay's folio instead of the organiser.
2. Tab *Banquet Event Order*: *Add the Venue Rental*, then lines by time and department. Tab *Teams*: *Setup*,
   *Kitchen*, *Audio-Visual* notes.
3. *Send Quotation* (e-mail with PDF). *Confirm* holds the venue.
4. Print the *Banquet Event Order* for the teams (no prices).
5. After the event, *Done*: billed to the stay's folio or invoiced to the organiser.

---

## 8. Revenue manager

These screens need the *Revenue Manager* role. Everyone can read the grid.

### 8.1 The Rates & Availability grid

*Resort → Rates → Rates & Availability*. Unit types are blocks of rows, dates are columns.

* *Free* row: free units, coloured *Free*, *Few left*, *Sold out*, *Stop-sell*. Click a number to book.
* *Stop-sell · Min. stay* row: click the icon to switch stop-sell; click the minimum stay to change it. *CTA* and
  *CTD* mark closed to arrival and departure.
* A row per rate plan: click a price of a plan with own prices to change it for that date (a dot marks a dated price).
  Derived plans are in italics and follow their parent.

### 8.2 Update a season

Click *Update a Season* on the grid, or *Resort → Rates → Update Rates & Restrictions*.

1. Set *Nights* (*From*, *Until*, included), *Weekdays* and *Unit Types* (empty: all).
2. Tab *Prices*: choose *Rate Plans*, tick *Price*, *Extra Adult* or *Extra Child*, enter new values.
3. Tab *Restrictions*: *Restrict Plan* (empty: all), *Min. Stay*, *Max. Stay*; for *Closed to Arrival*, *Closed to
   Departure* and *Stop-sell*, choose *Keep*, *Set* or *Clear*.
4. Click *Apply*.

Dated prices are listed in *Resort → Rates → Prices per Night*.

### 8.3 Rate plans, restrictions, taxes and policies

**Rate plans** ([2.4](#24-rate-plans-and-prices)) also have *Round To* (derived prices), *Inherit Restrictions*,
*Package*, *Book At Least* / *Book At Most* (days before arrival), *Stays From* / *Stays Until*, *Unit Types Sold*
(empty: all) and *Sold on the Website*.

**Restrictions** (*Resort → Rates → Restrictions*): one line per date, with an optional unit type and plan (empty:
all). *Min. Stay* and *Max. Stay* are read on the arrival date. Closed to arrival, closed to departure and stop-sell
also apply. When several lines apply, the strictest wins.

**Tourist taxes**: basis (*Per Guest per Night*, *Per Unit per Night*, *% of the Room Price*, *Per Guest per Stay*),
amount or percent, children exempt, *Up To* nights, validity, *Unit Types*. The tax is on the room share only, never on
package services.

**Cancellation policies**: rules of *Cancelled At Least* (days before arrival), *Charge* (*Free*, *Nights*, *% of the
Stay*, *Fixed Amount*) and *Value*, plus a *No-show Charge*. A guest who cancels at least that many days before arrival
pays that rule. Later than every rule: the rule with the fewest days applies.

### 8.4 Holidays

On the property, set *Holidays That Bring Guests*: your country and your guests' countries (empty: the property's
country). Their holidays load by themselves. In *Resort → Configuration → Holidays*, add your own days (a local
festival) or switch off one that brings no guests.

### 8.5 Forecast

*Resort → Rates → Forecast*. Each night the app records what is on the books and forecasts occupancy and room revenue
for the year ahead, per unit type and property, from your history, how nights fill up, and holidays. No service, no
key. The more history, the better it gets.

* Chart, list or pivot. Columns: *Units for Sale*, *On the Books*, *Forecast Units*, *Forecast Occupancy (%)*,
  *Forecast ADR*, *Forecast Room Revenue*, holiday, *Confidence*.
* Filters: *Whole Property*, *By Unit Type*, *Next 30 Days*, *Next 90 Days*, *Holidays*. *Forecast Again* recomputes.

### 8.6 Channels

Needs *Channels and Agents*.

**iCal calendars.** Airbnb, Booking.com, Vrbo and Agoda come as calendar channels. A calendar is per physical unit and
carries dates only: no prices, no guest names. It suits villas and single-unit listings. Hotel-style room types need a
channel manager on the channel API. Channels read calendars on their own schedule, so an overbooking can still happen;
the app then records a conflict.

1. *Resort → Reservations → Channels → Calendars*, *New*. Choose the *Channel* and *Unit*.
2. Copy *Our Calendar (Export)* into the channel's listing. Paste the channel's address in *Channel's Calendar
   (Import)*.
3. Choose *Priced With* (a plan to price imported nights) and *Read Every* (minutes, 15 at least). *Read Now* reads it
   at once.

New events become confirmed bookings; moved events move them; removed events cancel them without a fee. On the unit
type, *Kept From Channels* keeps the last units for direct guests.

**Channel API** (managers, *Resort → Reservations → Channels → Channels*):

1. Create a channel of kind *Channel Manager (API)*. Tab *Channel API*: *New API Key* (shown once; a new key stops the
   old one; *Revoke* stops access).
2. In *What It Sells*, choose *Properties* and *Rate Plans* (empty: all).
3. Give the channel manager the *API Address*, the key, and the description at your Odoo address followed by
   `/tk_resort/api/v1/openapi.json`.
4. Optional: a *Webhook* address, told when availability, rates or restrictions change. *Webhooks* lists them; *Send
   Again* retries a failed one.

API bookings skip restriction checks (the channel already sold them); an overbooking is refused and recorded.

**Conflicts.** *Resort → Reservations → Channels → Conflicts* lists channel bookings on nights already taken; the
channel's *Conflicts To* person gets a to-do. Call the guest or channel, move or cancel one booking, click *Resolved*.

**Travel agents.** Tick *Travel Agent* on a contact (or use *Travel Agents*) and set *Agent Commission %*. Choose the
*Travel Agent* on the reservation. The commission is on the accommodation, *Before Departure* and then *To Bill*. In
*Commissions*, select lines and click *Bill Commissions*: one draft vendor bill per agent. Channel commissions are shown
for net revenue but not billed.

### 8.7 Rate advice and autopilot

The rate advisor reads the forecast and suggests a price per unit type and night.

**Settings.** On the property, tab *Revenue*: *Plan the Advisor Prices* (empty: the first base plan; derived plans
follow), *Target Occupancy (%)* (default 85), *Largest Change (%)*, *Advise Nights Ahead*, *Apply Advice Every Night*.
On each unit type, tab *Rate Advisor*: *Lowest Price* and *Highest Price* (empty: 70 % and 160 % of the default
price).

**Daily use.**

1. *Resort → Rates → Rate Advice* shows advice *To Review*: *Forecast (%)*, *Booked (%)*, *Price Now*, *Suggested
   Price*, *Change (%)*, the reason.
2. Click *Apply* to write the price for that date, or *Dismiss* (remembered). Select lines to do several at once.
3. *Advise Again* recomputes.

The advisor raises prices above the target, never goes against demand, and stays between floor and ceiling. It
suggests lower prices only within 45 days and only when the forecast stands on history. Changes under 2 % are not
suggested.

**Autopilot**: with *Apply Advice Every Night*, the advice is applied each night after the forecast. You can still
change any price by hand.

---

## 9. Owners

Needs the *Owners* switch. Statements and expenses need *Revenue Manager*; rental pools need *Manager*.

### 9.1 Contracts

1. *Resort → Owners → Contracts*, *New*: *Owner*, *Units* (a villa's keys follow it), *Start*, *End*.
2. Choose the scheme:
   * *Revenue Share*: *Owner's Share (%)* of the units' room revenue; *Commissions Come Off First* deducts agent and
     channel commissions first.
   * *Rental Pool*: choose the pool.
   * *Fixed Rent*: *Monthly Rent*, counted by the days the contract ran.
3. Optional: *Guaranteed per Month* tops up a share or pool. *Owner Nights per Year* limits owner stays (0: no limit).
4. Click *Start*. A unit belongs to one running contract at a time.

Room revenue is the room share of each night (services sold with it excluded), for stays checked in or out. A stay
across two months counts in each. Owner stays, cancellations and no-shows earn nothing.

**Rental pools** (*Resort → Owners → Rental Pools*): *Owners' Share (%)* and *Commissions Come Off First*. The pool's
room revenue is one pot. The owners' share is divided by each unit's *Pool Points* (on the unit) times its available
nights (not used by the owner, not out of order).

**Expenses**: in the contract's *Expenses* tab or *Resort → Owners → Expenses*. Repairs with *Charge to the Owner*
come by themselves once done.

### 9.2 Owner stays

Owners stay at no price on an *Owner Stay* plan the app creates. It is internal: never sold by channels, on the
website, on the grid or at the desk ([13.3](#133-internal-rate-plans)).

1. On a running contract, click *Book an Owner Stay*.
2. Choose the unit, stay and guests; *Owner Nights* shows what is left this year. Click *Book*.

Owner stays hold the unit and are cleaned like any stay. All of them: *Resort → Owners → Owner Stays*.

### 9.3 Monthly statements

On the 1st, the app makes a draft statement for every contract that ran last month.

1. Open *Resort → Owners → Statements*. Check the lines: stays by reference and nights (never a guest's name),
   commissions, the resort's share, the pool's calculation, rent, top-up, expenses. *To the Owner* is the payout.
2. *Compute Again* if something changed.
3. *Send to the Owner*: an e-mail with the PDF, also on the portal.
4. *Create the Bill*: a vendor bill to the owner, or an invoice when expenses were more than the owner's part.

*Cancel* and *Back to Draft* work while the bill is not posted.

### 9.4 The owners' portal

On the contract, click *Give Portal Access*. The owner logs in and opens *My Units* (your Odoo address followed by
`/my/owner`):

* each unit's next 60 days: booked, own stays, closed, free; owner nights used this year;
* statements as PDF;
* *Stay in my unit* → *Book my stay* (booked at once when the unit is free and nights are left);
* *Report an issue* → *Send to maintenance* (a repair request).

An owner sees only their own contracts.

---

## 10. Manager and accountant

### 10.1 Daily view

Keep the control room ([3.13](#313-resort-map-and-control-room)) on a screen in the back office. Its alerts show what
needs a person now. Use *Restricted To* on a property ([2.2](#22-the-first-property)) when some staff should see only
one property. Managers own *Resort → Configuration*; Odoo administrators change *Settings*.

### 10.2 Where to find the numbers

| Question | Where |
|---|---|
| Occupancy and revenue posted each night | *Resort → Front Desk → Night Audits* |
| Occupancy and revenue to come | *Resort → Rates → Forecast* |
| Bookings by source, status, arrival, property | *Resort → Reservations → Reservations* (group by) |
| Money owed | *Resort → Front Desk → City Ledger*; *Folios* (filter *To Pay*) |
| Cost of packages | *Resort → Outlets → Package Leakage* |
| What guests said | *Resort → Front Desk → Guest Reviews* |
| Upgrades | *Resort → Reservations → Upgrade Offers* (pivot) |
| Agents and owners | *Resort → Reservations → Channels → Commissions*; *Resort → Owners → Statements* |
| Questions in plain words | *Resort → Rates → AI → Ask Your Data* (with AI) |

### 10.3 For the accountant

* **Products**: each unit type gets an accommodation product when first posted; each tourist tax its own product
  (created without sales tax: point its income account to the tax you owe); each package component its *Posted As*
  product. Set taxes and income accounts as for any product.
* **Settings**: products of *Deposits*, *Cancellation and No-show Fees* and *Agent Commissions*.
* **Deposits** are deposit invoices; the final invoice deducts them. **Invoices** are made at check-out, one per folio
  and payer. Unpaid ones for direct-billing payers are in the *City Ledger*.
* **Charge to room** uses a *Room Charges* journal and a *Room Charges to Folios* account: the outlet's session books
  sales and taxes, the guest's invoice clears the account. Revenue and tax are counted once.
* **eWallet** payments go through the loyalty program's clearing journal. Clearing journals are not offered at the
  desk.
* **Owner statements** become vendor bills (or invoices); **agent commissions** draft vendor bills.
* **Closed days are locked** ([13.2](#132-why-closed-days-are-locked)).

---

## 11. The guest's side

What guests see, so you can help them.

### 11.1 The booking site

At *Book Your Stay* (`/resort`):

1. The guest enters dates, adults and children and clicks *Search*.
2. Offers show the full price, the tourist tax and the cancellation terms ("Free cancellation until …", "Free
   cancellation" or "Cancellation fees apply"). The guest clicks *Choose*.
3. The guest fills *Who is coming?* and can *Make it a trip* with activities and a spa treatment.
4. The guest accepts the conditions and clicks *Book and pay the deposit*, or *Book now* when nothing is paid now.

With a deposit, the stay is held for *Minutes to Pay* and confirmed when paid; an unpaid hold gives back its units.
The guest's booking page has a private link, *Pay now* when a deposit is due, and *Open your stay on your phone*.

### 11.2 The guest app

Every confirmed stay has a private link; no account is needed. Guests get it on the booking page and in the online
check-in e-mail. To see what the guest sees, click *Guest App* on the reservation.

* *Stay*: booking details; *Check in online* before arrival; guest pass QR and Wi-Fi once in house; *Call*,
  *WhatsApp*, *E-mail*; upgrade offers (*Upgrade me*); *Express check-out* on the last day.
* *Requests*: *Order to your room* and the request types marked *In the Guest App*.
* *Book*: activity sessions and spa times during the stay.
* *Bill*: charges, *Still to pay*, *Pay online*.
* *Chat*: messages with the desk, and the AI concierge if set up.

Guests can add the app to the home screen and turn on notifications (bell icon): welcome and room at check-in, a
request done, a message from the desk. On iPhone, notifications need the app on the Home Screen.

For the desk:

* Wi-Fi details and the WhatsApp number are on the property, tab *Guest App*.
* To write to the guest, send a message (not a note) on the reservation's chatter. It shows in *Chat*.
* *Express check-out* creates a request for the desk. You still check the guest out.

### 11.3 The kiosk

The guest sees: *Welcome* → last name and booking number → *Find my booking* → *That's me, continue* → *Scan my
passport* (or type it and take a *Photo of the ID page*) → *A few details* → *Sign your registration card* → *Pay with
your phone* if asked (*I'll pay at departure* when payment is only offered) → the room number and guest pass. *Start
again* restarts. "Almost there" means the desk must finish the check-in. Guests collect the key at the desk.

---

## 12. AI features (optional)

The app works fully without AI. The forecast, rate advice, upgrade offers, housekeeping rounds and guest reviews need
no AI service and no key.

The AI features are **hidden until an AI provider is set up**. The resort uses and pays its own provider: a local
model on your server (free), a free tier, or a paid key.

| Feature | Where |
|---|---|
| Concierge: answers guests in their language, makes requests, hands over to the desk | Guest app, *Chat*. Facts: property tab *AI Concierge*. Conversation: reservation tab *Concierge*. |
| Mood and topics of reviews; *Draft a Reply* | *Resort → Front Desk → Guest Reviews* |
| Translation of guest messages and requests | *Translate* on chatter messages and guest requests |
| *Ask Your Data*: occupancy, revenue, bookings… (totals only) | *Resort → Rates → AI → Ask Your Data* (revenue managers) |

To set up a provider, a budget and the concierge, follow [Resort AI: setting it up](ai_setup.md). Remove the
provider and the AI menus and buttons disappear again.

---

## 13. Good to know

### 13.1 The business date and the night audit

Each property has a business date: the resort's working day. It is not always the calendar date. It moves forward
only when the night audit closes the day. Check-ins, postings, housekeeping's "today", the kiosk and the control room
use it. If nobody runs the audit, the business date stays behind: later arrivals cannot check in and nights are not
posted. Run the audit every night, or switch on *Automatic Night Audit*.

### 13.2 Why closed days are locked

When the audit closes a day, that day's postings are locked, so what was reported and invoiced stays the same. To fix
a mistake, use *Correct* on the posting: the app adds a correction dated on the business date and keeps the original
as a record.

### 13.3 Internal rate plans

An internal plan is for the resort's own use (owners, staff, complimentary stays). It is never sold by channels or on
the website, not shown on the grid, and not offered in *New Booking* unless you choose it in *Rate Plan*. Tick
*Internal* on a rate plan (section *Selling*) to make one. The *Owner Stay* plan is internal.

### 13.4 Privacy

* Owner statements show stays by reference and nights, never a guest's name.
* The passport reader runs in the browser; the document is not sent to any other service.
* Marketing consent is recorded with the date and source of each change.
* Spa notes are seen by the spa team only.
* *Ask Your Data* sends the AI provider totals only, never a list of guests.
* **ID photos** are removed a number of days after departure: set *Keep ID Photos* on the property (30 days by
  default; 0 keeps them). The rest of the registration card stays, as the law of many countries asks.
* **A guest asks for their data, or to be forgotten** (managers): open the guest, tab *Resort*, section *Privacy*.
  * *Export Guest Data* downloads one file with everything the resort keeps about them: profile, stays, requests,
    folios, registration cards, reviews, conversations with the concierge. Send it to them.
  * *Erase Personal Data* clears contact details, birth date, nationality, preferences, registration cards and ID
    photos, what they wrote in the guest app, their review comments, concierge conversations and phone
    notifications. Stays and invoices stay. When a posted invoice names the guest, their name and address stay on
    it, as the accounting requires; otherwise the name is replaced too. This cannot be undone.

---

## 14. Glossary

| Term | Meaning |
|---|---|
| ADR | Average daily rate: room revenue divided by unit-nights sold. |
| Business date | The resort's working day; moved forward by the night audit. |
| City ledger | Folio invoices left open for companies and agents that pay later (*Direct Billing*). |
| CTA / CTD | Closed to arrival / closed to departure on a date. |
| Derived plan | A rate plan whose prices follow another plan, plus or minus a percentage or amount. |
| Folio | A running bill of a stay for one payer. A stay can have several. |
| Guest pass | The code on a guest's wristband; outlets find the stay with it. |
| Hold | A booking that keeps its units for a limited time. |
| Lead time | Days between the business date and a night or arrival (*Days Ahead*, *Book At Least*). |
| Night audit | The nightly closing: posts the night, applies no-shows, moves the business date. |
| On the books (OTB) | What is already booked for a future night. |
| Out of order | A unit not for sale on some nights. |
| Out of service | A unit still for sale but never assigned automatically. |
| Pick-up | Bookings that come in for a night as it gets closer; for a group, the share of blocked units booked. |
| Rental pool | Owners' units whose room revenue is shared by pool points and available nights. |
| Stop-sell | Nothing can be sold for that night. |
