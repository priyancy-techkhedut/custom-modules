# Advance Reordering (Odoo 18)

Smarter reordering rules for Odoo Inventory and Purchase. The app reads your stock moves, cleans the history (days with an empty shelf count as real demand, one-off orders are left out), guesses the next months, and sets the order levels of each product in each warehouse. It then builds the week's purchases by vendor inside a budget.

Works on Odoo 18 Community and Enterprise. Needs only **Purchase** with **Inventory** (`purchase_stock`). No Sales, Manufacturing, Accounting or Employees needed. AI is optional, and off until an administrator adds a key.

## Who uses it

| Role | Can do |
|------|--------|
| **User** (store and warehouse staff) | Today, product stories, Demand lists and reports; read only |
| **Planner** (buyer) | Everything of the User, plus the Dashboard, the Purchase Planner, Planned Demand, order now, create requests for quotation, move stock between warehouses, the AI menus |
| **Manager** | Everything of the Planner, plus approve or undo big level changes, AI calls, Configuration |

## Where things are

- **Advance Reordering → Dashboard**: what to order this week against the budget, what runs out before delivery, missed sales, money in too much stock, how good the guesses are, coming demand. Every number opens its list.
- **Today**: the lines to act on, each with its reason in plain words and one main button.
- **Purchase Planner**: this week's buying by vendor, inside the weekly budget, with vendor minimums, order days, real delivery days, price breaks; print the plan, wait for the next order day, or create the request for quotation.
- **Planned Demand**: promotions, big orders, contracts; the levels rise for those days only.
- **Review Changes**: big changes wait here for a manager; every change can be undone.
- **Products**: Demand (every product in every warehouse), Reordering Rules (Odoo's rules with the app's levels next to them), Being Stopped, Vendors (promised against real delivery days).
- **Reports**: Demand by Month, Reordering Report (PDF), Too Much Stock (PDF).
- **AI** (when switched on): Ask the AI, Planned Demand from Text, AI vs the App, AI Calls.

## First setup

1. Give your buyers the **Planner** role and your stock manager the **Manager** role (Settings → Users).
2. **Configuration → Settings → Advance Reordering**: days covered per class, how long an order must last, the weekly buying budget, which changes need approval, the weekly plan by e-mail, colours.
3. On each vendor (a Manager): the days they take orders and their minimum order (Products → Vendors → the vendor, tab **Reordering**).
4. On each reordering rule, choose what it follows: **Odoo's own levels** (nothing changes), **Compare only** (the app shows its levels next to Odoo's), or **The forecast** (the app sets the levels every night).
5. Optional: **Settings → AI**: provider (Claude, ChatGPT or Gemini), the company's own key, the model, a monthly limit. The app works the same without it.

## Scheduled jobs

- Every night: refresh the demand, the guesses and the levels; to-dos for products that run out before delivery. Measured on 5,000 products and 980,000 stock moves: about 50 seconds (the first night after install takes about 2 minutes).
- Every Monday: the purchase plan by e-mail to the buyers (when switched on).
- Every night, only for companies that use AI: the AI's second opinion on the hardest products, into Review Changes.

## Support

TechKhedut Inc. — https://www.techkhedut.com — info@techkhedut.com
