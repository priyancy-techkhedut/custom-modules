# Resort Management Enterprise (tk_resort_enterprise): user guide

For resorts on **Odoo 19 Enterprise** that use *Resort Management* (`tk_resort`). The add-on connects the resort to
Odoo's Enterprise apps: Planning, Appointment, Sign, WhatsApp, Documents, Knowledge, the accounting reports, the
dashboards, the kitchen display, and the Gantt, Map and Cohort views. Version 19.0.1.0.0.
Everything in the main guide (`docs/user_guide.md`) still applies.

## 1. Install

1. Install *Resort Management* first, then *Resort Management Enterprise* (*Apps*, remove the *Apps* filter).
2. Odoo installs what the add-on needs: Planning, Appointment (with its website pages), Sign, WhatsApp, Documents,
   Knowledge, Accounting with its reports, the spreadsheet dashboards, the kitchen display, and the Gantt, Map and
   Cohort views.
3. The add-on creates five planning roles (Housekeeping, Front Desk, F&B, Guide, Therapist) and starting staffing
   rules for each property.

## 2. Staff shifts (Planning)

**Set up (managers).** On the property (*Resort → Configuration → Properties*), tab *Staffing*: one line per kind of
shift.
* *Role*: who works the shift (a planning role).
* *Driven By*:
  * *Units Occupied*: e.g. one F&B shift per 20 occupied units;
  * *Minutes of Cleaning*: 35 per departure, 20 per stayover, as the housekeeping rounds count them; e.g. one
    housekeeping shift per 420 minutes;
  * *Arrivals and Departures*: e.g. one front desk shift per 30 movements;
  * *Fixed Number*: the minimum, every day.
* *One Shift Covers*, *From* and *To* (the property's time), *Minimum Shifts*, *Maximum Shifts* (0: no maximum).

**Every night**, after the forecast, the next 14 days get the open shifts they need. The app uses the higher of the
forecast and the reservations on the books. Click *Plan the Shifts Now* (tab *Staffing*) to do it at once.
* Open shifts have no one yet. Assign them in *Resort → Front Desk → Staff Shifts* (Planning's Gantt): drag a shift
  onto a person.
* A shift given to someone is never changed or removed by the app. Open shifts no longer needed are removed.
* Guides get a shift for each activity session they lead, and therapists one for each spa booking. Cancel the
  session or booking, or take the guide off it, and the shift goes.

## 3. Online booking (Appointment)

### 3.1 Spa treatments

1. On a treatment (*Resort → Spa → Treatments*), click *Book Online*. The treatment gets its own page on the website.
   Its rooms become bookable resources and the spa's opening hours its times, every 30 minutes.
2. The page offers only the times the spa can take: a therapist who gives the treatment and works then is free, and so
   is a room. Bookings made at the desk and in the guest app count.
3. A booking made online is a normal spa booking (*Booked online.* in its notes): the room and a therapist are
   chosen, and it is charged to the guest's folio when they stay at the resort that day.
4. *Update Online Booking* takes the treatment's current rooms, duration and the spa's hours. *Stop Online Booking*
   takes the page off the website. The *Online* button opens the page's settings in Appointment (questions,
   reminders, how far ahead people can book).

### 3.2 Activities

1. On an activity (*Resort → Activities → Activities*), click *Book Online*. Its scheduled sessions to come are the
   times offered; new, moved or cancelled sessions follow by themselves.
2. Visitors say how many people come. The page offers a session only while it has the seats: bookings at the desk,
   in the guest app and online all count.
3. A booking made online is a normal activity booking, everyone at the adult price. If the activity asks for a
   waiver, the guest signs it before the start, as for any booking.

### 3.3 Both ways

Cancel a booking at the desk and its appointment is cancelled (the time is free online again). Cancel the appointment
in Odoo's calendar, or the guest cancels it from their e-mail, and the booking is cancelled. A no-show, or a guest who
came, shows on both. Move a spa booking at the desk and the appointment moves with it.

## 4. E-signature (Sign)

*Send for Signature* e-mails a document to sign online with Odoo Sign:

| Document | Where | Sent to | When it is signed |
|---|---|---|---|
| Registration card | the card | the guest | the card takes the signature and is complete; the guest profile learns the nationality and date of birth |
| Event quotation | the event (a quotation) | the organiser | the event is confirmed |
| Group contract | the group (tentative) | the organiser | the group is confirmed: its blocks hold their units |
| Owner contract | the contract (draft) | the owner | the contract starts running |

* The signature field is placed in the document's signature box.
* The signer needs an e-mail address.
* The signed PDF is attached to the record and posted in its chatter.
* *Signature Request* (for Sign users) opens the request: who has signed, reminders, cancel.

## 5. Gantt, Map and Cohort views

The add-on adds views to screens you already know (the view switcher at the top right):
* **Gantt**: events by venue, activity sessions by activity (weather alerts in orange), spa bookings by room, and
  maintenance blocks by unit.
* **Map**: properties, and activities by their *Meeting Place* (a contact with an address, on the activity form).
* **Cohort**: *Resort → Reservations → Repeat Guests* (managers): guests by the month of their first stay, and how many
  came back in the months after.

## 6. WhatsApp to guests

**Set up (administrator).**
1. Connect your WhatsApp Business account: *WhatsApp → Configuration → WhatsApp Business Accounts* (Odoo's own
   guide explains the Meta side). Meta bills the conversations to your account.
2. *WhatsApp → Templates*: four drafts are ready, *Resort: Booking Confirmation*, *Check In Online*, *Folio* and
   *How Was Your Stay*. On each, choose your account and click *Submit for Approval*. Meta approves them in minutes
   to days.
3. For other languages: duplicate a template, translate it, set its *Language*, keep the same *Resort Message*,
   submit it. Guests get the template in their language when there is one, English otherwise.
4. On the property, tab *Registration Card*: tick *WhatsApp to Guests*.

**What guests get** (when they have a phone number on their contact):
* the booking confirmation, with its PDF, when the booking is confirmed;
* the online check-in link before arrival (guests without e-mail get it this way);
* their bill at check-out (bills to a company or an agent still go by e-mail);
* the request for feedback after check-out, when the property asks guests to rate.

**Replies** arrive in *Discuss* (WhatsApp section) and show in *Guest 360* under *Conversations*. Click one to
answer.

## 7. The resort P&L (USALI)

*Accounting → Reporting → Resort P&L (USALI)*.

* **Departments**: Rooms, Food and Beverage, Spa, Activities, Other. Each shows its revenue, expenses and profit.
  The amounts are the journal items of the accounts carrying the department's tag.
* **Undistributed operating expenses**: administrative and general, sales and marketing, property operation and
  maintenance, utilities. These come off the departmental profit to give the **gross operating profit**.
* **Key figures**: rooms available, rooms sold, occupancy, ADR, RevPAR, GOPPAR. They count the nights closed by the
  night audit (the revenue is posted then); out-of-order units are not available.

**Set up (accountant).** On the chart of accounts (*Accounting → Configuration → Chart of Accounts*), give each
account its USALI tag (*USALI: Rooms Revenue*, *USALI: Utilities*…).
* At install the app tags the income accounts that only one department uses (the accounts of its products).
* An account that several departments share is left to you: split it into one account per department, or it would
  count twice.

Compare periods, filter by journal or analytic account, unfold a line down to its journal items, and export, as in
every Odoo accounting report.

## 8. Documents

*Documents → Resort → your property*: *Registration Cards*, *Contracts*, *Events*.

* What is attached to a registration card, a group, an owner contract or an event is filed there with its tag
  (*Resort > …*) and its contact. This includes the PDFs signed with Sign, and the banquet event order, filed when
  the event is confirmed.
* The **ID photo** of a registration card is filed too, in *Registration Cards*, a folder closed to staff (Documents
  administrators only). It is removed with the photo: after the property's retention period, or when the guest asks
  to be forgotten (then everything filed from their cards goes).
* The *Documents* button on a card, a group, a contract or an event opens what was filed from it.

## 9. Procedures (Knowledge)

*Knowledge → Resort SOPs*: every employee reads them, the administrator writes them (invite your managers to write).

* **Housekeeping**: each checklist has a *Procedure* (*Resort → Configuration → Housekeeping Checklists*). The task shows it
  (*Procedure* button) and the staff app shows *How to do it* on the task. *Departure Clean*, *Stayover Clean* and
  *Arrival Check* are ready to rewrite in your words.
* **Activities**: on the activity, tab *Waiver*, choose the *Safety Briefing*. The guide opens it from the session
  (*Safety Briefing* button). A first version is ready.

## 10. The Resort dashboard

*Dashboards → Resort* (resort managers):
* occupancy, ADR, RevPAR, room revenue and room nights for the period;
* room revenue by month;
* what the folios charged, by kind;
* the reservations by source.

Choose the period and the property at the top. To change it, open it in edit mode (*Dashboards → Configuration*,
the pencil): it is an Odoo spreadsheet. Your changes are kept when the app is updated.

## 11. Room service on the kitchen display

With Odoo's kitchen display (*Kitchen Display* app, or *Point of Sale → Preparation Display*), room service orders from a unit's QR code reach
the screen named after the unit (not "T12"), with *Room service: deliver to …* on the ticket. The guest's name is not
shown in the kitchen. The QR codes and the *Room Service* floor come from Resort Management (*In-Room Dining* on the
outlet).

