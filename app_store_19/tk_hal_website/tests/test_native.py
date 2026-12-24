import html
import re

from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestHalNativePages(HttpCase):
    """P10: Odoo's own pages (sign in, blog, cart and checkout, wishlist, customer account) in HAL style,
    with their hero texts from HAL Website › Global › Odoo Pages."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.site = cls.website.hal_page("global")
        cls.product = cls.env["product.template"].create({
            "name": "HAL Native Test Part", "list_price": 25.0, "is_published": True, "sale_ok": True,
        })

    def _hero(self, html):
        match = re.search(r'<section class="hal-scope hal-pagehero hal-nphero[^"]*".*?</section>', html, re.S)
        self.assertTrue(match, "the HAL hero opens the page")
        return match.group(0)

    def test_sign_in_sign_up_reset(self):
        self.env["ir.config_parameter"].sudo().set_param("auth_signup.invitation_scope", "b2c")
        self.env["ir.config_parameter"].sudo().set_param("auth_signup.reset_password", "True")
        for path, title, form in (("/web/login", "Sign In", "oe_login_form"),
                                  ("/web/signup", "Create Your Account", "oe_signup_form"),
                                  ("/web/reset_password", "Reset Password", "oe_reset_password_form")):
            html = self.url_open(path).text
            self.assertIn("<h1>%s</h1>" % title, self._hero(html), path)
            self.assertIn('class="hal-npauth__card"', html, path)
            self.assertIn(form, html, "Odoo's own form stays (%s)" % path)
            self.assertIn('name="csrf_token"', html)
        benefits = re.search(r'<ul class="hal-npauth__benefits">.*?</ul>', self.url_open("/web/login").text, re.S).group(0)
        self.assertEqual(benefits.count("<li>"), 3, "the default benefits")

        self.site.write({"np_login_title": "Welcome Back", "np_panel_benefits": "Orders\n\nWishlist"})
        html = self.url_open("/web/login").text
        self.assertIn("<h1>Welcome Back</h1>", self._hero(html))
        benefits = re.search(r'<ul class="hal-npauth__benefits">.*?</ul>', html, re.S).group(0)
        self.assertEqual(benefits.count("<li>"), 2, "one benefit per line, empty lines skipped")

    def test_sign_in_still_works(self):
        new_test_user(self.env, login="hal_np_signin", groups="base.group_portal")
        token = re.search(r'name="csrf_token" value="([^"]+)"', self.url_open("/web/login").text).group(1)
        res = self.url_open("/web/login", data={"login": "hal_np_signin", "password": "hal_np_signin",
                                                "csrf_token": token, "redirect": "/my"})
        self.assertTrue(res.url.endswith("/my"), res.url)
        self.assertIn("<h1>My Account</h1>", self._hero(res.text))

    def test_blog_list_category_and_post(self):
        blog = self.env["blog.blog"].create({"name": "HAL Native Test Blog"})
        tag = self.env["blog.tag"].create({"name": "HAL Workshop"})
        post = self.env["blog.post"].create({
            "name": "Inside the HAL workshop", "subtitle": "How a conversion is built", "blog_id": blog.id,
            "tag_ids": [(6, 0, tag.ids)], "is_published": True, "content": "<p>The text of the post.</p>",
        })
        html = self.url_open("/blog").text
        self.assertIn("<h1>Our Blog</h1>", self._hero(html))
        self.assertIn("hal-npblog__grid", html)
        self.assertIn("Inside the HAL workshop", html)
        self.assertIn("<span>HAL Workshop</span>", html, "the category in the sidebar")
        self.assertIn("/hal/img/static/hal/hal-card-placeholder.jpg", html, "CR22: a post without cover")

        tag_url = self.website.hal_blog_tag_url(tag)
        self.assertTrue(tag_url.startswith("/blog/tag/"), "several blogs: Odoo filters on /blog/tag/<tag>")
        html = self.url_open(tag_url).text
        self.assertIn("Category: <strong>HAL Workshop</strong>", html)
        self.assertIn("Inside the HAL workshop", html)

        html = self.url_open(post.website_url).text
        hero = self._hero(html)
        self.assertIn("<h1>Inside the HAL workshop</h1>", hero)
        self.assertIn("<p>How a conversion is built</p>", hero)
        self.assertIn("min read", hero)
        self.assertNotIn("hal-card-placeholder", hero, "no cover: the post banner keeps the blog picture")
        self.assertIn("The text of the post.", html)
        self.assertIn("https://www.facebook.com/sharer/sharer.php?u=", html)
        self.assertIn('id="o_wblog_post_main"', html, "the website editor's blog options keep their anchor")

        other_blogs = self.env["blog.blog"].search(self.website.website_domain()) - blog
        if len(other_blogs) == 1:
            blog.active = False
            slug = self.env["ir.http"]._slug
            self.assertEqual(self.website.hal_blog_tag_url(tag), "/blog/%s/tag/%s" % (slug(other_blogs), slug(tag)),
                             "one blog: /blog/tag/<tag> would redirect and drop the category")

    def test_new_address_starts_with_the_website_country(self):
        """CR29: the checkout and customer-account address forms start with the website's country."""
        kenya = self.env.ref("base.ke")
        self.website.hal_country_id = kenya
        selected = r'<option value="%s" selected="True" code="KE">' % kenya.id
        variant = self.product.product_variant_id
        self.make_jsonrpc_request("/shop/cart/add", {"product_template_id": self.product.id, "product_id": variant.id,
                                                     "quantity": 1})
        self.assertRegex(self.url_open("/shop/address").text, selected, "a visitor's checkout address")
        user = new_test_user(self.env, "hal_cr29_portal", groups="base.group_portal")
        user.partner_id.country_id = False
        self.authenticate("hal_cr29_portal", "hal_cr29_portal")
        self.assertRegex(self.url_open("/my/address").text, selected, "a customer's address without country")
        user.partner_id.country_id = self.env.ref("base.ug")
        self.assertNotRegex(self.url_open("/my/address").text, selected, "a country already chosen is kept")

    def test_cart_checkout_and_wishlist(self):
        variant = self.product.product_variant_id
        self.make_jsonrpc_request("/shop/cart/add", {"product_template_id": self.product.id, "product_id": variant.id,
                                                     "quantity": 1})
        html = self.url_open("/shop/cart").text
        hero = self._hero(html)
        self.assertIn("<h1>Shopping Cart</h1>", hero)
        self.assertNotIn("hal-nphero--slim", hero)
        self.assertIn('class="hal-npshop__panel"', html)
        self.assertIn("HAL Native Test Part", html)
        res = self.url_open("/shop/checkout")
        hero = self._hero(res.text)
        self.assertIn("hal-nphero--slim", hero, "checkout steps: the slim hero")
        self.assertIn("<h1>Checkout</h1>", hero)
        self.assertIn('href="/shop/cart"', hero)

        self.make_jsonrpc_request("/shop/wishlist/add", {"product_id": variant.id})
        html = self.url_open("/shop/wishlist").text
        self.assertIn("<h1>My Wishlist</h1>", self._hero(html))
        self.assertIn("hal-npwish", html)
        self.assertIn("o_wish_rm", html, "Odoo's wishlist buttons stay")

    def test_customer_account_pages(self):
        user = new_test_user(self.env, login="hal_np_portal", groups="base.group_portal")
        self.authenticate("hal_np_portal", "hal_np_portal")
        hero = self._hero(self.url_open("/my").text)
        self.assertIn("<h1>My Account</h1>", hero)
        self.assertIn("Your orders, invoices, addresses and details in one place.", hero)
        for path, title in (("/my/account", "Account Details"), ("/my/security", "Connection &amp; Security"),
                            ("/my/addresses", "Addresses"), ("/my/orders", "Orders")):
            hero = html.unescape(self._hero(self.url_open(path).text))
            self.assertIn("<h1>%s</h1>" % html.unescape(title), hero, path)
            self.assertIn('href="/my"', hero, "breadcrumb back to the account (%s)" % path)
        order = self.env["sale.order"].sudo().create({
            "partner_id": user.partner_id.id,
            "order_line": [(0, 0, {"product_id": self.product.product_variant_id.id})],
        })
        order.action_confirm()
        hero = self._hero(self.url_open("/my/orders/%s" % order.id).text)
        self.assertIn("<h1>%s</h1>" % order.name, hero)
        self.assertIn('href="/my/orders"', hero)

    def test_odoo_pages_settings_reset(self):
        self.site.write({"np_cart_title": "Your Basket", "np_blog_text": "News"})
        variant = self.product.product_variant_id
        self.make_jsonrpc_request("/shop/cart/add", {"product_template_id": self.product.id, "product_id": variant.id,
                                                     "quantity": 1})
        self.assertIn("<h1>Your Basket</h1>", self._hero(self.url_open("/shop/cart").text))
        self.assertIn("<p>News</p>", self._hero(self.url_open("/blog").text))
        self.site.with_context(hal_section="global.native").action_hal_reset_section()
        self.assertEqual(self.site.np_cart_title, "Shopping Cart")
        self.assertEqual(self.site.np_blog_text,
                         "Safari stories, workshop news and expert tips from the Hanspaul Automechs team.")
        self.assertTrue(self.site.np_blog_image, "the default picture is filled in")
