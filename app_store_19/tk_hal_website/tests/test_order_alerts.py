from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, freeze_time, new_test_user, tagged

from odoo.addons.tk_hal_website.models import hal_defaults as D

FRIDAY = "2026-10-09 10:00:00"        # a Friday


@tagged("post_install", "-at_install")
class TestHalOrderAlerts(TransactionCase):
    """D3: alerts and escalation of the website orders, with the settings of each website."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.env["hal.page"]._hal_ensure_pages(cls.website)
        cls.site = cls.website.hal_page("global")
        cls.salesman = new_test_user(cls.env, "hal_ord_sales", groups="sales_team.group_sale_salesman",
                                     email="sales@hal.example")
        cls.manager = new_test_user(cls.env, "hal_ord_manager", groups="sales_team.group_sale_manager",
                                    email="boss@hal.example")
        cls.team = cls.env["crm.team"].create({"name": "HAL Web Shop", "user_id": False})
        cls.customer = cls.env["res.partner"].create({"name": "Asha Mushi", "email": "asha@example.com"})
        cls.product = cls.env["product.product"].create({"name": "HAL Alert Winch", "list_price": 100,
                                                         "type": "consu"})
        cls.site.write({"ord_alert_on": True, "ord_alert_user_ids": [(5,)], "ord_esc_on": True,
                        "ord_esc_working_hours": False, "ord_esc_delivery_done": True, "ord_esc1_hours": 4,
                        "ord_esc1_user_ids": [(5,)], "ord_esc1_activity": True, "ord_esc2_hours": 24,
                        "ord_esc2_user_ids": [(6, 0, cls.manager.ids)]})

    def _order(self, **vals):
        return self.env["sale.order"].create({
            "partner_id": self.customer.id, "website_id": self.website.id, "user_id": self.salesman.id,
            "team_id": self.team.id, "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 2})],
            **vals})

    def _placed(self, when=FRIDAY, **vals):
        with freeze_time(when):
            order = self._order(**vals)
            order.action_quotation_sent()            # placed on the website, waiting for its payment
        return order

    def _run(self, when):
        with freeze_time(when):
            self.env["sale.order"]._cron_hal_order_watch()

    @staticmethod
    def _alerts(order):
        return order.message_ids.filtered(lambda m: m.subject and "website order" in m.subject.lower())

    # ---------------------------------------------------------------- the clock
    def test_placed_date_only_for_placed_website_orders(self):
        cart = self._order()
        self.assertFalse(cart.hal_placed_date, "a cart is not watched")
        backend = self._order(website_id=False)
        backend.action_quotation_sent()
        self.assertFalse(backend.hal_placed_date, "orders made in the backend are not watched")
        with freeze_time(FRIDAY):
            cart.action_quotation_sent()
        self.assertEqual(str(cart.hal_placed_date), FRIDAY)
        self.assertTrue(cart.hal_waiting)
        paid = self._order()
        paid.action_confirm()                         # paid at once: confirmed from the cart
        self.assertTrue(paid.hal_placed_date)
        cart.action_confirm()                         # paid later: the clock keeps its start
        self.assertEqual(str(cart.hal_placed_date), FRIDAY)

    # ---------------------------------------------------------------- new order alert
    def test_new_order_alert_once_to_salesperson(self):
        order = self._placed()
        self._run("2026-10-09 10:05:00")
        alert = self._alerts(order)
        self.assertEqual(len(alert), 1)
        self.assertEqual(alert.subject, "New website order %s — Asha Mushi, %s" % (
            order.name, order._hal_alert_words()["{amount}"]))
        self.assertIn(self.salesman.partner_id, alert.partner_ids, "no one chosen: the salesperson")
        for text in ("HAL Alert Winch × 2", "asha@example.com", "Acknowledge"):
            self.assertIn(text, str(alert.body))
        self.assertTrue(order.hal_alert_date)
        self._run("2026-10-09 10:15:00")
        self.assertEqual(len(self._alerts(order)), 1, "sent once")

    def test_alert_to_the_people_chosen(self):
        self.site.ord_alert_user_ids = self.manager
        order = self._placed()
        self._run("2026-10-09 10:05:00")
        self.assertEqual(self._alerts(order).partner_ids, self.manager.partner_id)

    def test_nobody_to_alert(self):
        order = self._placed(user_id=False)
        self._run("2026-10-09 10:05:00")
        alert = self._alerts(order)
        self.assertFalse(alert.partner_ids)
        self.assertIn("Nobody to alert", str(alert.body))

    # ---------------------------------------------------------------- escalation
    def test_levels_follow_the_hours(self):
        order = self._placed()
        self._run("2026-10-09 13:00:00")
        self.assertEqual(order.hal_esc_level, 0)
        self._run("2026-10-09 14:05:00")
        self.assertEqual(order.hal_esc_level, 1)
        level1 = self._alerts(order).filtered(lambda m: m.subject.startswith("Level 1"))
        self.assertEqual(level1.subject, "Level 1: Waiting for 4 hours: website order %s — Asha Mushi" % order.name)
        self.assertIn(self.salesman.partner_id, level1.partner_ids)
        todo = order.hal_esc_activity_id
        self.assertEqual((todo.user_id, todo.activity_type_id), (self.salesman, self.env.ref("mail.mail_activity_data_todo")))
        self._run("2026-10-09 20:00:00")
        self.assertEqual(len(self._alerts(order)), 2, "the new order alert and level 1, no repeat")
        self._run("2026-10-10 10:05:00")
        self.assertEqual(order.hal_esc_level, 2)
        level2 = self._alerts(order).filtered(lambda m: m.subject.startswith("Level 2"))
        self.assertEqual(level2.partner_ids, self.manager.partner_id)
        self._run("2026-10-12 10:00:00")
        self.assertEqual(len(self._alerts(order)), 3)

    def test_no_level_2_without_managers(self):
        self.site.ord_esc2_user_ids = False
        order = self._placed()
        self._run("2026-10-12 10:00:00")
        self.assertEqual(order.hal_esc_level, 1)

    def test_working_hours_only(self):
        calendar = self.env.ref("resource.resource_calendar_std")
        calendar.tz = "UTC"
        self.website.company_id.resource_calendar_id = calendar      # Monday – Friday, 8–12 and 13–17
        self.site.ord_esc_working_hours = True
        order = self._placed("2026-10-09 16:00:00")                  # Friday, one working hour left
        self._run("2026-10-10 12:00:00")                             # Saturday
        self.assertEqual(order.hal_esc_level, 0, "a weekend is not counted")
        self._run("2026-10-12 10:30:00")                             # Monday: 1 + 2.5 hours
        self.assertEqual(order.hal_esc_level, 0)
        self._run("2026-10-12 11:05:00")                             # 4 working hours
        self.assertEqual(order.hal_esc_level, 1)

    # ---------------------------------------------------------------- handled
    def test_acknowledge_stops_the_alerts(self):
        order = self._placed()
        self._run("2026-10-09 14:05:00")
        todo = order.hal_esc_activity_id
        self.assertTrue(todo)
        with freeze_time("2026-10-09 14:30:00"):
            order.with_user(self.salesman).action_hal_acknowledge()
        self.assertEqual((str(order.hal_ack_date), order.hal_ack_user_id), ("2026-10-09 14:30:00", self.salesman))
        self.assertFalse(order.hal_waiting)
        self.assertNotIn(todo, order.activity_ids, "the to-do is done (kept as done, no longer open)")
        self.assertFalse(todo.active)
        self.assertTrue(order.message_ids.filtered(lambda m: "Acknowledged by" in str(m.body)))
        self._run("2026-10-12 10:00:00")
        self.assertEqual(order.hal_esc_level, 1, "no level 2 after the acknowledgement")

    def test_delivered_orders_need_no_acknowledgement(self):
        order = self._placed()
        order.action_confirm()
        picking = order.picking_ids
        picking.move_ids.write({"quantity": 2, "picked": True})
        picking.button_validate()
        self.assertEqual(order.delivery_status, "full")
        self._run("2026-10-09 10:05:00")
        self.assertTrue(order.hal_ack_date)
        self.assertFalse(order.hal_ack_user_id)
        self.assertFalse(self._alerts(order), "handled before the first check")

    def test_delivered_orders_still_wait_when_switched_off(self):
        self.site.ord_esc_delivery_done = False
        order = self._placed()
        order.action_confirm()
        order.picking_ids.move_ids.write({"quantity": 2, "picked": True})
        order.picking_ids.button_validate()
        self._run("2026-10-09 10:05:00")
        self.assertTrue(order.hal_waiting)

    def test_cancelled_and_switched_off(self):
        cancelled = self._placed()
        cancelled._action_cancel()
        self.assertFalse(cancelled.hal_waiting)
        self.site.write({"ord_alert_on": False, "ord_esc_on": False})
        quiet = self._placed()
        self._run("2026-10-12 10:00:00")
        self.assertFalse(self._alerts(cancelled) | self._alerts(quiet))

    def test_settings_of_each_website(self):
        other = self.env["website"].create({"name": "HAL Kenya (alerts test)"})
        self.env["hal.page"]._hal_ensure_pages(other)
        other.hal_page("global").write({"ord_alert_on": False, "ord_esc_on": False})
        kenya = self._placed(website_id=other.id)
        tanzania = self._placed()
        self._run("2026-10-09 10:05:00")
        self.assertFalse(self._alerts(kenya))
        self.assertTrue(self._alerts(tanzania))

    # ---------------------------------------------------------------- settings
    def test_settings_are_checked(self):
        with self.assertRaises(ValidationError):
            self.site.ord_esc1_hours = 0
        with self.assertRaises(ValidationError):
            self.site.ord_esc2_hours = 3

    def test_own_texts_and_reset(self):
        self.site.write({"ord_alert_subject": "Order {order} on {website}", "ord_alert_body": "<p>Go {customer}!</p>"})
        order = self._placed()
        self._run("2026-10-09 10:05:00")
        alert = order.message_ids.filtered(lambda m: m.subject == "Order %s on %s" % (order.name, self.website.name))
        self.assertEqual(len(alert), 1)
        self.assertIn("Go Asha Mushi!", str(alert.body))
        self.site.with_context(hal_section="global.orders").action_hal_reset_section()
        self.assertEqual(self.site.ord_alert_subject, D.FIELD_DEFAULTS["global"]["ord_alert_subject"])
