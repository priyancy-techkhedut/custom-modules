# tk_resort: Odoo 19 -> Odoo 18

Version 18.0.1.10.0. **Not run on an Odoo 18 database**: converted and checked statically only (every .py and .xml
parses, every file in the manifest exists). Install it on a copy first and run the tests.

## Converted
| Odoo 19 | Odoo 18 | Where |
|---|---|---|
| `models.Constraint(...)` | `_sql_constraints` | 40 models |
| `models.Index / UniqueIndex(...)` | `init()` with `CREATE [UNIQUE] INDEX IF NOT EXISTS` (partial and COALESCE indexes kept). A violated unique index no longer shows the friendly message, it raises the database error | same models |
| `res.groups.privilege` + `privilege_id` | `ir.module.category` + `category_id` | security/tk_resort_security.xml |
| `res.users.group_ids`, `all_group_ids` | `groups_id` (Odoo 18 stores implied groups on the user) | res_users, control room, health, demo, tests, actions |
| `res.groups.all_user_ids` | `users` | hk_rounds |
| `ir.actions.*.group_ids` | `groups_id` | control room, housekeeping action |
| `user.has_groups('a,b,!c')` | defined on `res.users` (models/base/res_users.py), so no call site changed | |
| `odoo.fields.Domain` | `expression.AND` | guest_request |
| `_web_read_group_format` | `web_read_group` override (folded Done/Cancelled columns) | guest_request |
| kanban `t-name="card"` | `kanban-box` with `oe_kanban_global_click` | 15 kanban views |
| `@web/public/interaction` | `static/src/shared/interaction_compat.js` runs the same classes as a public widget | booking site, guest app |

`website.menu.group_ids` is the same in 18 and was left alone.

## Point of sale (ported against the Odoo 18 `point_of_sale` source)
`static/src/pos/room_charge.js` and `.xml`, `static/tests/tours/tk_resort_pos_tour.js`, the `point_of_sale._assets_pos`
bundle in the manifest, and the two POS tests are back. Odoo 19 -> 18: `@point_of_sale/app/services/pos_store` ->
`app/store/pos_store`; popups -> `app/utils/input_popups/*`; `makeAwaitable` -> `app/store/make_awaitable_dialog`;
`getOrder/getOrderlines/setDiscount` -> `get_order/get_orderlines/set_discount`; `OrderPaymentValidation.askBeforeValidation`
-> `PaymentScreen._isOrderValid`; test utils -> `tests/tours/utils/*`. Not run: start a till and run
`tk_resort_pos_room_charge_tour` to confirm.

## Check on first install (cannot be verified without Odoo 18)
1. `views/pos/tk_resort_pos_views.xml`: its xpaths were checked against the 18 POS form (payment button, `partner_id`).
2. Inherited core views: `maintenance.hr_equipment_request_*`, `hr.view_employee_form`, `account.view_move_form`, `base.view_users_form`, `base.view_partner_form`, `base.view_res_partner_filter`, `portal.portal_my_home` (x2).
3. `group_expand=True` on selection fields (hk_task state, guest_request state): if 18 rejects it, remove it or use a method.
4. Kanban looks: `o_kanban_aside_full` (3 views) is an Odoo 19 class.
5. `ir.ui.menu._load_menus_blacklist`, `pos.order._process_saved_order`, `_load_pos_data_fields(config)`.
6. Python tests under `tests/` were written for 19; only the group renames were adjusted.
