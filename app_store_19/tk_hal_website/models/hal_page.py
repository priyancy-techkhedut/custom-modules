import base64
import io
import math
import re
from types import SimpleNamespace
from urllib.parse import quote as url_quote

from markupsafe import Markup, escape
from PIL import Image as PILImage

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import email_normalize, file_open, html2plaintext, is_html_empty, str2bool
from odoo.tools.mimetypes import guess_mimetype

from . import hal_defaults as D

# Field types for which an empty value means "use the default content".
# Booleans and numbers are always taken as stored (False / 0 are real values).
_FALLBACK_TYPES = {'char', 'text', 'html', 'binary', 'many2one', 'selection'}
_IMAGE_ROOT = 'tk_hal_website/static/src/images/'


_YOUTUBE = re.compile(r'^https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?(?:[^#]*&)?v=|embed/|shorts/|live/)|youtu\.be/)'
                      r'([A-Za-z0-9_-]{6,20})')
_VIMEO = re.compile(r'^https?://(?:www\.|player\.)?vimeo\.com/(?:video/)?(\d{5,12})')


TRUST_PLACEMENTS = ('trust_home', 'trust_about')   # CR25: logo cards of 3 cells (the first 3 are shown)


def video_embed_url(url):
    """Embed address of a YouTube / Vimeo link (built from the video id only), else ''."""
    url = (url or '').strip()
    match = _YOUTUBE.match(url)
    if match:
        return 'https://www.youtube-nocookie.com/embed/%s?autoplay=1&rel=0' % match.group(1)
    match = _VIMEO.match(url)
    if match:
        return 'https://player.vimeo.com/video/%s?autoplay=1' % match.group(1)
    return ''


def check_pdf(record, fname, label):
    """Brochures must be PDF files (they are served as downloads to visitors)."""
    raw = record.with_context(bin_size=False)[fname]
    if raw and guess_mimetype(base64.b64decode(raw)) != 'application/pdf':
        raise ValidationError(record.env._('%s must be a PDF file.', label))


def _placeholders():
    """Default texts shown as placeholders in the backend forms (page specific SEO
    defaults excluded: one form serves every page)."""
    values = {}
    for defaults in D.FIELD_DEFAULTS.values():
        for fname, value in defaults.items():
            if isinstance(value, str) and value and not fname.startswith('website_meta_'):
                values[fname] = value
    return values


def _load_image(path):
    with file_open(_IMAGE_ROOT + path, 'rb', filter_ext=('.jpg', '.jpeg', '.png', '.svg', '.webp')) as fh:
        return base64.b64encode(fh.read())


class HalPage(models.Model):
    """Content and settings of one page of the HAL website, for one website.

    Every section of the page reads its content from here (single fields) and
    from hal.section.item (repeated items). Empty values fall back to the
    default content of hal_defaults (= the static template).
    """
    _name = 'hal.page'
    _inherit = ['website.seo.metadata']
    _description = 'HAL Website Page'
    _order = 'sequence, id'
    _rec_name = 'name'

    key = fields.Selection(D.PAGE_SELECTION, string='Page', required=True, readonly=True, index=True)
    name = fields.Char(compute='_compute_page_info', store=True)
    sequence = fields.Integer(compute='_compute_page_info', store=True)
    url = fields.Char(string='Page URL', compute='_compute_url')
    website_id = fields.Many2one('website', string='Website', required=True, readonly=True,
                                 ondelete='cascade', index=True)
    company_id = fields.Many2one(related='website_id.company_id', store=True, index=True, string='Company')
    # CR15: the item lists keep the lines switched off (Active off = hidden on the website only), so they stay in
    # the backend lists and can be switched on again
    item_ids = fields.One2many('hal.section.item', 'page_id', string='Section Items', context={'active_test': False})

    # ------------------------------------------------------------------ global (site settings)
    site_logo = fields.Image(string='Header Logo', max_width=1024, max_height=1024)
    site_logo_alt = fields.Char(string='Logo Alt Text', translate=True)
    site_brand_short = fields.Char(string='Short Brand Name', translate=True)
    # CR8: the desktop header has no button any more; this is the red button of the phone menu
    site_cta_label = fields.Char(string='Phone Menu Button Label', translate=True)
    site_cta_url = fields.Char(string='Phone Menu Button Link')
    site_mobile_contact_title = fields.Char(string='Mobile Menu Contact Title', translate=True)
    show_global_contacts = fields.Boolean(string='Show the contacts block', default=True)
    site_contacts_kicker = fields.Char(string='Contacts Kicker', translate=True)
    site_contacts_title = fields.Char(string='Contacts Title', translate=True)
    site_contacts_title_accent = fields.Char(string='Contacts Title (red part)', translate=True)
    site_contacts_text = fields.Text(string='Contacts Text', translate=True)
    site_group_logo = fields.Image(string='Group Logo', max_width=1024, max_height=1024)
    site_group_logo_alt = fields.Char(string='Group Logo Alt Text', translate=True)
    site_footer_logo = fields.Image(string='Footer Logo', max_width=1024, max_height=1024)
    site_footer_logo_alt = fields.Char(string='Footer Logo Alt Text', translate=True)
    site_company_name = fields.Char(string='Company Name', translate=True)
    site_tagline = fields.Text(string='Tagline', translate=True, help='A new line is shown as a line break.')
    site_findus_title = fields.Char(string='Map Column Title', translate=True)
    site_map_label = fields.Char(string='Map Caption', translate=True)
    site_directions_label = fields.Char(string='Directions Link Label', translate=True)
    site_pay_label = fields.Char(string='Payment Title (red)', translate=True)
    site_pay_label_2 = fields.Char(string='Payment Title', translate=True)
    site_pay_note = fields.Text(string='Payment Note', translate=True, help='A new line is shown as a line break.')
    site_scrolltop_label = fields.Char(string='Go-to-top Label', translate=True)
    site_section_badge = fields.Image(string='Section Title Badge', max_width=256, max_height=256)
    # CR12 loading effects (static/src/interactions/effects.js, css/hal_effects.css)
    show_site_effects = fields.Boolean(
        string='Loading effects', default=True,
        help='Skeleton loading on scroll: each section below the first screen first shows a shimmering grey '
             'skeleton shaped like its content (a bar per line of text, grey boxes for pictures, icons and '
             'buttons) for about a second, then its content fades in; on the sign-in pages the photo side of the '
             'card does the same as the page opens. The header, the first screen and forms always appear at '
             'once, and visitors whose device asks for reduced motion get no effect.')
    # P10 Odoo's own pages (blog, cart, checkout, wishlist, my account, sign in): their HAL hero
    np_blog_title = fields.Char(string='Blog Page · Title', translate=True)
    np_blog_text = fields.Text(string='Blog Page · Text', translate=True)
    np_blog_image = fields.Image(string='Blog Page · Picture', max_width=1920, max_height=1920)
    np_cart_title = fields.Char(string='Cart · Title', translate=True)
    np_cart_text = fields.Text(string='Cart · Text', translate=True)
    np_cart_image = fields.Image(string='Cart · Picture', max_width=1920, max_height=1920)
    np_checkout_title = fields.Char(string='Checkout · Title', translate=True)
    np_checkout_text = fields.Text(string='Checkout · Text', translate=True)
    np_checkout_image = fields.Image(string='Checkout · Picture', max_width=1920, max_height=1920,
                                     help='Also used by the order confirmation.')
    np_confirm_title = fields.Char(string='Order Confirmation · Title', translate=True)
    np_confirm_text = fields.Text(string='Order Confirmation · Text', translate=True)
    np_wishlist_title = fields.Char(string='Wishlist · Title', translate=True)
    np_wishlist_text = fields.Text(string='Wishlist · Text', translate=True)
    np_wishlist_image = fields.Image(string='Wishlist · Picture', max_width=1920, max_height=1920)
    np_account_title = fields.Char(string='My Account · Title', translate=True,
                                   help='On the pages of the account (orders, invoices...), their own name is shown.')
    np_account_text = fields.Text(string='My Account · Text', translate=True)
    np_account_image = fields.Image(string='My Account · Picture', max_width=1920, max_height=1920)
    np_login_title = fields.Char(string='Sign In · Title', translate=True)
    np_login_text = fields.Text(string='Sign In · Text', translate=True)
    np_login_image = fields.Image(string='Sign In · Picture', max_width=1920, max_height=1920,
                                  help='Also used by Sign Up and Reset Password.')
    np_signup_title = fields.Char(string='Sign Up · Title', translate=True)
    np_signup_text = fields.Text(string='Sign Up · Text', translate=True)
    np_reset_title = fields.Char(string='Reset Password · Title', translate=True)
    np_reset_text = fields.Text(string='Reset Password · Text', translate=True)
    # the photo side of the sign in / sign up / reset password card
    np_panel_image = fields.Image(string='Account Card · Picture', max_width=1920, max_height=1920)
    np_panel_title = fields.Char(string='Account Card · Title', translate=True)
    np_panel_text = fields.Text(string='Account Card · Text', translate=True)
    np_panel_benefits = fields.Text(string='Account Card · Benefits', translate=True, help='One per line.')
    # D3: alerts and escalation of the website orders (sale.order._cron_hal_order_watch)
    ord_alert_on = fields.Boolean(string='Alert on every new order', default=True,
                                  help='As soon as a website order is placed (paid, or waiting for its payment).')
    ord_alert_user_ids = fields.Many2many('res.users', 'hal_page_ord_alert_user_rel', 'page_id', 'user_id',
                                          string='People to alert', domain=[('share', '=', False)],
                                          groups='sales_team.group_sale_salesman',
                                          help='Empty: the salesperson of the order and the leader of its sales team.')
    ord_alert_subject = fields.Char(string='New Order Alert · Subject', translate=True)
    ord_alert_body = fields.Html(string='New Order Alert · Text', translate=True,
                                 help='{order}, {customer}, {amount}, {website} are filled in. The order details '
                                      'follow the text.')
    ord_esc_on = fields.Boolean(string='Escalate orders nobody acknowledges', default=True)
    ord_esc1_hours = fields.Float(string='Level 1 after (hours)', default=4.0)
    ord_esc1_user_ids = fields.Many2many('res.users', 'hal_page_ord_esc1_user_rel', 'page_id', 'user_id',
                                         string='Level 1: people to alert', domain=[('share', '=', False)],
                                         groups='sales_team.group_sale_salesman',
                                         help='Empty: the salesperson of the order and the leader of its sales team.')
    ord_esc1_activity = fields.Boolean(string='Level 1: to-do for the salesperson', default=True,
                                       help='A to-do on the order, for its salesperson (else the first person '
                                            'alerted). Marked done when the order is acknowledged.')
    ord_esc2_hours = fields.Float(string='Level 2 after (hours)', default=24.0)
    ord_esc2_user_ids = fields.Many2many('res.users', 'hal_page_ord_esc2_user_rel', 'page_id', 'user_id',
                                         string='Level 2: managers to alert', domain=[('share', '=', False)],
                                         groups='sales_team.group_sale_salesman',
                                         help='Empty: no level 2.')
    ord_esc_working_hours = fields.Boolean(
        string='Count working hours only', default=True,
        help='The hours are counted in the working schedule of the company (Settings › Companies), without '
             'nights, weekends and public holidays. Off: every hour counts.')
    ord_esc_delivery_done = fields.Boolean(string='Delivered orders count as acknowledged', default=True,
                                           help='An order whose delivery is done needs no acknowledgement.')
    ord_esc_subject = fields.Char(string='Escalation · Subject', translate=True)
    ord_esc_body = fields.Html(string='Escalation · Text', translate=True,
                               help='{order}, {customer}, {amount}, {website}, {hours} are filled in. The order '
                                    'details follow the text.')
    # D1: page not found (404), shown for every unknown address of the website
    nf_hero_image = fields.Image(string='Page Not Found · Banner Picture', max_width=1920, max_height=1920)
    nf_hero_title = fields.Char(string='Page Not Found · Banner Title', translate=True)
    nf_hero_text = fields.Text(string='Page Not Found · Banner Text', translate=True)
    nf_eyebrow = fields.Char(string='Page Not Found · Eyebrow', translate=True)
    nf_title = fields.Char(string='Page Not Found · Title', translate=True)
    nf_text = fields.Text(string='Page Not Found · Text', translate=True)
    nf_btn1_label = fields.Char(string='Page Not Found · Main Button Label', translate=True)
    nf_btn1_url = fields.Char(string='Page Not Found · Main Button Link')
    nf_btn2_label = fields.Char(string='Page Not Found · Second Button Label', translate=True)
    nf_btn2_url = fields.Char(string='Page Not Found · Second Button Link')
    show_nf_search = fields.Boolean(string='Show the accessory search', default=True)
    nf_search_placeholder = fields.Char(string='Page Not Found · Search Placeholder', translate=True)
    show_nf_links = fields.Boolean(string='Show the popular pages', default=True)
    nf_links_kicker = fields.Char(string='Popular Pages · Kicker', translate=True)
    nf_links_title = fields.Char(string='Popular Pages · Title', translate=True)
    nf_links_title_accent = fields.Char(string='Popular Pages · Title (red part)', translate=True)
    notfound_item_ids = fields.One2many('hal.section.item', 'page_id', string='Popular Pages',
        domain=[('section', '=', 'notfound')], context={'active_test': False, 'default_section': 'notfound'})
    # CR9 WhatsApp (click-to-chat): offered when switched on and the country website has a number
    show_site_whatsapp = fields.Boolean(string='Offer WhatsApp', default=True,
                                        help='Quote buttons ask "WhatsApp or online form?" and the Request Quotation '
                                             'and Contact pages show the "Prefer WhatsApp?" box.')
    site_wa_number = fields.Char(string='WhatsApp · Number',
                                 help='WhatsApp number of this country website, with the country code, e.g. '
                                      '+255 754 888 111.')
    site_wa_msg_item = fields.Text(string='WhatsApp · Message About an Item', translate=True,
                                   help='Written for the visitor. {name} {company} {country} {item} {url} are replaced.')
    site_wa_msg_general = fields.Text(string='WhatsApp · General Message', translate=True,
                                      help='When no vehicle or accessory is concerned. {name} {company} {country} '
                                           '{url} are replaced.')
    site_wa_title = fields.Char(string='WhatsApp · Pop-up Title', translate=True)
    site_wa_choice_wa = fields.Char(string='WhatsApp · WhatsApp Choice', translate=True)
    site_wa_choice_wa_text = fields.Char(string='WhatsApp · WhatsApp Choice Text', translate=True)
    site_wa_choice_form = fields.Char(string='WhatsApp · Form Choice', translate=True)
    site_wa_choice_form_text = fields.Char(string='WhatsApp · Form Choice Text', translate=True)
    site_wa_form_title = fields.Char(string='WhatsApp · Details Title', translate=True)
    site_wa_form_text = fields.Char(string='WhatsApp · Details Text', translate=True)
    site_wa_button = fields.Char(string='WhatsApp · Open Button', translate=True)
    site_wa_box_title = fields.Char(string='WhatsApp · Box Title', translate=True)
    site_wa_box_text = fields.Char(string='WhatsApp · Box Text', translate=True)
    site_wa_box_button = fields.Char(string='WhatsApp · Box Button', translate=True)
    site_wa_float = fields.Boolean(string='WhatsApp · Floating Button', default=True,
                                   help='A round WhatsApp button at the bottom right of every page (while WhatsApp '
                                        'is offered).')
    site_wa_float_label = fields.Char(string='WhatsApp · Floating Button Label', translate=True,
                                      help='Shown next to the button when the pointer is over it.')
    site_social_facebook = fields.Char(related='website_id.social_facebook', readonly=False, string='Facebook')
    site_social_instagram = fields.Char(related='website_id.social_instagram', readonly=False, string='Instagram')
    site_social_twitter = fields.Char(related='website_id.social_twitter', readonly=False, string='X (Twitter)')
    site_social_youtube = fields.Char(related='website_id.social_youtube', readonly=False, string='YouTube')
    site_privacy_url = fields.Char(string='Privacy Policy Link',
                                   help='Shown in the footer legal row and in the consent line of the forms.')
    site_terms_url = fields.Char(string='Terms of Service Link')
    site_menu_ready = fields.Boolean(readonly=True, help='The header menu of the design was set up.')
    # D4: structured data for Google (JSON-LD in the <head> of the pages, see models/hal_seo.py)
    ld_organization = fields.Boolean(
        string='Google · Company', default=True,
        help='Every page: the company name (Contacts Block › Company Name), website address, header logo, social '
             'links and the phone / email of the head office.')
    ld_local_business = fields.Boolean(
        string='Google · Offices', default=True,
        help='Home and Contact pages: each office of this website (Global › Offices) with its address, phones, '
             'email, map point and opening hours.')
    ld_breadcrumbs = fields.Boolean(
        string='Google · Breadcrumbs', default=True,
        help='Inner pages: the path shown in the page banner (Home › Vehicles › LC 7SX), which Google can show '
             'instead of the page address.')
    ld_products = fields.Boolean(
        string='Google · Accessories', default=True,
        help='Accessory pages: name, pictures, description, internal reference, brand, price, availability and '
             'the customer reviews shown on the page.')
    ld_vehicles = fields.Boolean(
        string='Google · Vehicles', default=True,
        help='Vehicle pages: name, pictures, make and model of the chassis, seats, and the price when the page '
             'shows it.')
    ld_business_type = fields.Selection(
        D.LD_BUSINESS_TYPES, string='Google · Business Type', default='AutomotiveBusiness',
        help='What kind of business the offices are, for Google.')
    ld_price_range = fields.Char(
        string='Google · Price Range',
        help='Shown by Google with the offices, e.g. "$$$" or "USD 500 – 150,000" (under 100 characters). '
             'Empty: not given.')
    ld_brand = fields.Char(string='Google · Accessory Brand', help='The brand of the accessories. Empty: HAL.')
    # ------------------------------------------------------------------ home
    show_home_hero = fields.Boolean(string='Show the hero slider', default=True)
    show_home_trust = fields.Boolean(string='Show "Quality You Can Trust"', default=True)
    home_trust_eyebrow = fields.Char(string='Trust · Eyebrow', translate=True)
    home_trust_title = fields.Char(string='Trust · Title', translate=True)
    home_trust_lead = fields.Text(string='Trust · Text', translate=True)
    show_home_vehicles = fields.Boolean(string='Show the vehicles', default=True)
    home_veh_title = fields.Char(string='Home Vehicles · Title', translate=True)
    home_veh_more_label = fields.Char(string='Home Vehicles · "More" Link Label', translate=True)
    home_veh_more_url = fields.Char(string='Home Vehicles · "More" Link')
    home_veh_btn_label = fields.Char(string='Home Vehicles · Card Button Label', translate=True)
    home_veh_limit = fields.Integer(string='Home Vehicles · Number of vehicles', default=3)
    show_home_accessories = fields.Boolean(string='Show the accessories', default=True)
    home_acc_title = fields.Char(string='Home Accessories · Title', translate=True)
    home_acc_all_label = fields.Char(string='Home Accessories · "All" Tab Label', translate=True)
    home_acc_more_label = fields.Char(string='Home Accessories · "More" Link Label', translate=True)
    home_acc_more_url = fields.Char(string='Home Accessories · "More" Link')
    home_acc_limit = fields.Integer(string='Home Accessories · Products per tab', default=8)
    show_home_finance = fields.Boolean(string='Show the financial partners', default=True)
    home_fin_title = fields.Char(string='Finance Partners · Title', translate=True)
    home_fin_more_label = fields.Char(string='Finance Partners · "More" Link Label', translate=True)
    home_fin_more_url = fields.Char(string='Finance Partners · "More" Link')
    show_home_blog = fields.Boolean(string='Show the blog', default=True)
    home_blog_title = fields.Char(string='Blog · Title', translate=True)
    home_blog_more_label = fields.Char(string='Blog · "More" Link Label', translate=True)
    home_blog_more_url = fields.Char(string='Blog · "More" Link')
    home_blog_limit = fields.Integer(string='Blog · Number of articles', default=4)
    home_blog_id = fields.Many2one('blog.blog', string='Blog · Blog', help='Leave empty to show the latest articles of all blogs.')
    show_home_testimonials = fields.Boolean(string='Show the testimonials', default=True)
    home_testi_title = fields.Char(string='Testimonials · Title', translate=True)
    home_testi_title_accent = fields.Char(string='Testimonials · Title (red part)', translate=True)
    testimonial_item_ids = fields.One2many('hal.section.item', 'page_id', string='Testimonials',
                                           domain=[('section', '=', 'testimonials')],
                                           context={'active_test': False, 'default_section': 'testimonials'})
    show_home_reach = fields.Boolean(string='Show "We cross beyond borders"', default=True)
    home_reach_title = fields.Char(string='Reach · Title', translate=True)
    home_reach_subtitle = fields.Char(string='Reach · Subtitle', translate=True)
    home_reach_map = fields.Image(string='Reach · Map Image', max_width=1920, max_height=1920)
    home_reach_map_alt = fields.Char(string='Reach · Map Alt Text', translate=True)
    show_home_reach_more = fields.Boolean(string='Reach · Show the last item', default=True)
    home_reach_more_label = fields.Char(string='Reach · Last Item Text', translate=True, help='e.g. "& ETC..."')
    country_item_ids = fields.One2many('hal.section.item', 'page_id', string='Countries',
                                       domain=[('section', '=', 'countries')],
                                       context={'active_test': False, 'default_section': 'countries'})

    infobar_item_ids = fields.One2many('hal.section.item', 'page_id', string='Footer Info Bar',
                                       domain=[('section', '=', 'infobar')],
                                       context={'active_test': False, 'default_section': 'infobar'})
    # generic item blocks (the page record tells which page they belong to)
    featurebar_item_ids = fields.One2many('hal.section.item', 'page_id', string='Benefits Bar',
                                          domain=[('section', '=', 'featurebar')],
                                          context={'active_test': False, 'default_section': 'featurebar'})
    assure_item_ids = fields.One2many('hal.section.item', 'page_id', string='Assurance List',
                                      domain=[('section', '=', 'assure')],
                                      context={'active_test': False, 'default_section': 'assure'})
    tag_item_ids = fields.One2many('hal.section.item', 'page_id', string='Tags',
                                   domain=[('section', '=', 'tags')],
                                   context={'active_test': False, 'default_section': 'tags'})

    # ------------------------------------------------------------------ vehicles (listing)
    veh_hero_image = fields.Image(string='Vehicles Hero · Hero Image', max_width=1920, max_height=1920)
    veh_hero_title = fields.Char(string='Vehicles Hero · Title', translate=True)
    veh_hero_text = fields.Text(string='Vehicles Hero · Text', translate=True)
    veh_hero_btn1_label = fields.Char(string='Vehicles Hero · Button Label', translate=True)
    veh_hero_btn1_url = fields.Char(string='Vehicles Hero · Button Link')
    veh_hero_btn2_label = fields.Char(string='Vehicles Hero · Brochure Button Label', translate=True)
    veh_brochure = fields.Binary(string='Vehicles Hero · General Brochure (PDF)', attachment=True,
                                 help='Downloaded from the Vehicles page, and from every vehicle without a brochure '
                                      'of its own.')
    veh_brochure_filename = fields.Char(string='Vehicles Hero · Brochure File Name')
    show_veh_featurebar = fields.Boolean(string='Show the benefits bar', default=True)
    veh_range_eyebrow = fields.Char(string='Vehicle Range · Eyebrow', translate=True)
    veh_range_title = fields.Char(string='Vehicle Range · Title', translate=True)
    show_veh_compare = fields.Boolean(string='Show the "Compare Vehicles" button', default=True)
    veh_compare_label = fields.Char(string='Vehicle Range · Compare Button Label', translate=True)
    veh_filter_seat_title = fields.Char(string='Vehicle Range · Seating Filter Title', translate=True)
    veh_filter_type_title = fields.Char(string='Vehicle Range · Type Filter Title', translate=True)
    veh_filter_chassis_title = fields.Char(string='Vehicle Range · Chassis Filter Title', translate=True)
    veh_card_btn_label = fields.Char(string='Vehicle Range · Card Button Label', translate=True)
    veh_page_size = fields.Integer(string='Vehicle Range · Vehicles per page', default=9)
    show_veh_projects = fields.Boolean(string='Show the special projects', default=True)
    veh_projects_title_accent = fields.Char(string='Special Projects · Title (red part)', translate=True)
    veh_projects_title = fields.Char(string='Special Projects · Title', translate=True)
    # ------------------------------------------------------------------ vehicle detail (shared by every vehicle)
    show_vd_helper = fields.Boolean(string='Show the specialist box', default=True)
    vd_helper_title = fields.Char(string='Vehicle Summary · Specialist Box Title', translate=True)
    vd_helper_text = fields.Text(string='Vehicle Summary · Specialist Box Text', translate=True)
    vd_quote_label = fields.Char(string='Vehicle Summary · Quotation Button Label', translate=True)
    vd_brochure_label = fields.Char(string='Vehicle Summary · Brochure Button Label', translate=True)
    vd_price_request = fields.Char(string='Vehicle Summary · Text Without Price', translate=True,
                                   help='Shown instead of the price of a vehicle without price.')
    vd_tab_overview = fields.Char(string='Vehicle Tabs · Overview Tab', translate=True)
    vd_tab_specs = fields.Char(string='Vehicle Tabs · Specifications Tab', translate=True)
    vd_tab_features = fields.Char(string='Vehicle Tabs · Features Tab', translate=True)
    vd_tab_support = fields.Char(string='Vehicle Tabs · Warranty Tab', translate=True)
    vd_support_text = fields.Text(string='Vehicle Tabs · Support Text', translate=True)
    vd_support_btn_label = fields.Char(string='Vehicle Tabs · Support Button Label', translate=True)
    vd_support_btn_url = fields.Char(string='Vehicle Tabs · Support Button Link')
    show_vd_options = fields.Boolean(string='Show the extra options', default=True)
    vd_opt_eyebrow = fields.Char(string='Extra Options · Eyebrow', translate=True, help='Followed by the short name of the vehicle.')
    vd_opt_title = fields.Char(string='Extra Options · Title', translate=True)
    vd_opt_title_accent = fields.Char(string='Extra Options · Title (red part)', translate=True)
    vd_opt_note = fields.Text(string='Extra Options · Note', translate=True)
    vd_opt_btn_label = fields.Char(string='Extra Options · Button Label', translate=True)
    show_vd_similar = fields.Boolean(string='Show the similar vehicles', default=True)
    vd_sim_eyebrow = fields.Char(string='Similar Vehicles · Eyebrow', translate=True)
    vd_sim_title = fields.Char(string='Similar Vehicles · Title', translate=True)
    vd_sim_title_accent = fields.Char(string='Similar Vehicles · Title (red part)', translate=True)
    vd_sim_more_label = fields.Char(string='Similar Vehicles · "More" Link Label', translate=True)
    vd_sim_more_url = fields.Char(string='Similar Vehicles · "More" Link')
    vd_sim_btn_label = fields.Char(string='Similar Vehicles · Card Button Label', translate=True)
    show_vd_cta = fields.Boolean(string='Show the custom conversion band', default=True)
    vd_cta_image = fields.Image(string='Custom Band · Background Image', max_width=1920, max_height=1920)
    vd_cta_eyebrow = fields.Char(string='Custom Band · Eyebrow', translate=True)
    vd_cta_title = fields.Text(string='Custom Band · Title', translate=True, help='A new line is shown as a line break.')
    vd_cta_text = fields.Text(string='Custom Band · Text', translate=True)
    vd_cta_btn_label = fields.Char(string='Custom Band · Button Label', translate=True)
    vd_cta_btn_url = fields.Char(string='Custom Band · Button Link')
    vd_cta_phone_caption = fields.Char(string='Custom Band · Phone Caption', translate=True,
                                       help='Shown under the first phone number of the head office.')
    # generic item blocks of the about / after-sales pages
    stats_item_ids = fields.One2many('hal.section.item', 'page_id', string='Statistics',
                                     domain=[('section', '=', 'stats')],
                                     context={'active_test': False, 'default_section': 'stats'})
    strip_item_ids = fields.One2many('hal.section.item', 'page_id', string='Image Strip',
                                     domain=[('section', '=', 'strip')],
                                     context={'active_test': False, 'default_section': 'strip'})
    splitcard_item_ids = fields.One2many('hal.section.item', 'page_id', string='Split Cards',
                                         domain=[('section', '=', 'splitcards')],
                                         context={'active_test': False, 'default_section': 'splitcards'})
    value_item_ids = fields.One2many('hal.section.item', 'page_id', string='Value Row',
                                     domain=[('section', '=', 'values')],
                                     context={'active_test': False, 'default_section': 'values'})
    subject_item_ids = fields.One2many('hal.section.item', 'page_id', string='Form Subjects',
                                       domain=[('section', '=', 'subjects')],
                                       context={'active_test': False, 'default_section': 'subjects'})

    # ------------------------------------------------------------------ about
    ab_hero_image = fields.Image(string='About Hero · Hero Image', max_width=1920, max_height=1920)
    ab_hero_title = fields.Char(string='About Hero · Title', translate=True)
    ab_hero_text = fields.Text(string='About Hero · Text', translate=True)
    show_ab_heritage = fields.Boolean(string='Show "Our Heritage"', default=True)
    ab_her_eyebrow = fields.Char(string='Heritage · Eyebrow', translate=True)
    ab_her_title = fields.Text(string='Heritage · Title', translate=True, help='A new line is shown as a line break.')
    ab_her_lead = fields.Text(string='Heritage · First Paragraph', translate=True)
    ab_her_lead_2 = fields.Text(string='Heritage · Second Paragraph', translate=True)
    ab_her_btn_label = fields.Char(string='Heritage · Button Label', translate=True)
    ab_her_btn_url = fields.Char(string='Heritage · Button Link')
    ab_her_image = fields.Image(string='Heritage · Main Picture', max_width=1920, max_height=1920)
    ab_her_image_alt = fields.Char(string='Heritage · Picture Description', translate=True)
    ab_video_label = fields.Char(string='Heritage · Video Button Label', translate=True)
    ab_video_url = fields.Char(string='About · Video Link',
                               help='YouTube or Vimeo link of "Watch Our Story" (plays in a window over the page). '
                                    'Empty: the buttons do nothing, as in the design.')
    show_ab_band = fields.Boolean(string='Show the "Our Story" band', default=True)
    ab_band_image = fields.Image(string='Story Band · Picture', max_width=1920, max_height=1920)
    ab_band_image_alt = fields.Char(string='Story Band · Picture Description', translate=True)
    ab_band_eyebrow = fields.Char(string='Story Band · Eyebrow', translate=True)
    ab_band_title = fields.Text(string='Story Band · Title', translate=True, help='A new line is shown as a line break.')
    ab_band_text = fields.Text(string='Story Band · Text', translate=True)
    ab_band_btn_label = fields.Char(string='Story Band · Button Label', translate=True)
    ab_band_btn_url = fields.Char(string='Story Band · Button Link',
                                  help='A YouTube or Vimeo link plays in a window over the page; any other link (e.g. '
                                       '/contact-us) opens it. Empty: the video link of "Our Heritage".')
    show_ab_trust = fields.Boolean(string='About · Show "Quality You Can Trust"', default=True)
    ab_trust_eyebrow = fields.Char(string='About Quality · Eyebrow', translate=True)
    ab_trust_title = fields.Char(string='About Quality · Title', translate=True)
    ab_trust_lead = fields.Text(string='About Quality · Text', translate=True)
    show_ab_clients = fields.Boolean(string='Show the key customers', default=True)
    ab_clients_title = fields.Char(string='Key Customers · Title', translate=True)
    show_ab_cards = fields.Boolean(string='Show the two cards', default=True)
    show_ab_values = fields.Boolean(string='Show the value row', default=True)
    # ------------------------------------------------------------------ after-sales support
    as_hero_image = fields.Image(string='After-Sales Hero · Hero Image', max_width=1920, max_height=1920)
    as_hero_title = fields.Char(string='After-Sales Hero · Title', translate=True)
    as_hero_text = fields.Text(string='After-Sales Hero · Text', translate=True)
    show_as_featurebar = fields.Boolean(string='After-Sales · Show the benefits bar', default=True)
    as_help_title = fields.Char(string='Help · Title', translate=True)
    as_help_text = fields.Text(string='Help · Text', translate=True)
    as_call_label = fields.Char(string='Help · Phone Caption', translate=True)
    as_phone = fields.Char(string='Help · Support Phone', help='Also the number of the "Need Immediate Assistance?" button.')
    as_email_label = fields.Char(string='Help · E-mail Caption', translate=True)
    as_email = fields.Char(string='Help · Support E-mail')
    as_visit_label = fields.Char(string='Help · Address Caption', translate=True)
    as_address = fields.Char(string='Help · Address', translate=True)
    as_assist_title = fields.Char(string='Help · Assistance Title', translate=True)
    as_assist_text = fields.Char(string='Help · Assistance Text', translate=True)
    as_form_title = fields.Char(string='Message Form · Title', translate=True)
    as_form_text = fields.Text(string='Message Form · Text', translate=True)
    as_form_btn_label = fields.Char(string='Message Form · Button Label', translate=True)

    needlist_item_ids = fields.One2many('hal.section.item', 'page_id', string='Checklist',
                                        domain=[('section', '=', 'needlist')],
                                        context={'active_test': False, 'default_section': 'needlist'})
    step_item_ids = fields.One2many('hal.section.item', 'page_id', string='Process Steps',
                                    domain=[('section', '=', 'steps')],
                                    context={'active_test': False, 'default_section': 'steps'})
    faq_item_ids = fields.One2many('hal.section.item', 'page_id', string='FAQ',
                                   domain=[('section', '=', 'faq')],
                                   context={'active_test': False, 'default_section': 'faq'})

    # ------------------------------------------------------------------ financing
    fin_hero_image = fields.Image(string='Financing Hero · Hero Image', max_width=1920, max_height=1920)
    fin_hero_eyebrow = fields.Char(string='Financing Hero · Eyebrow', translate=True)
    fin_hero_title = fields.Text(string='Financing Hero · Title', translate=True, help='A new line is shown as a line break.')
    fin_hero_tagline = fields.Char(string='Financing Hero · Tagline', translate=True,
                                   help='Words between asterisks are shown in red, e.g. "Flexible. *Hassle-Free*."')
    fin_hero_text = fields.Text(string='Financing Hero · Text', translate=True)
    fin_hero_btn1_label = fields.Char(string='Financing Hero · "Apply" Button', translate=True,
                                      help='Jumps to the request form of the page.')
    fin_hero_btn2_label = fields.Char(string='Financing Hero · "Estimate" Button', translate=True,
                                      help='Jumps to the repayment estimator.')
    show_fin_featurebar = fields.Boolean(string='Financing · Show the benefits bar', default=True)
    show_fin_steps = fields.Boolean(string='Show "How Financing Works"', default=True)
    fin_steps_kicker = fields.Char(string='How It Works · Kicker', translate=True)
    fin_steps_title = fields.Char(string='How It Works · Title', translate=True)
    fin_steps_title_accent = fields.Char(string='How It Works · Title (red part)', translate=True)
    fin_steps_text = fields.Text(string='How It Works · Text', translate=True)
    show_fin_estimator = fields.Boolean(string='Show the repayment estimator', default=True)
    fin_est_eyebrow = fields.Char(string='Estimator · Eyebrow', translate=True)
    fin_est_title = fields.Char(string='Estimator · Title', translate=True)
    fin_est_title_accent = fields.Char(string='Estimator · Title (red part)', translate=True)
    fin_est_text = fields.Text(string='Estimator · Text', translate=True)
    fin_est_currency = fields.Char(string='Estimator · Currency', help='Code shown before the amounts, e.g. USD.')
    fin_est_note = fields.Text(string='Estimator · Disclaimer', translate=True)
    fin_est_btn_label = fields.Char(string='Estimator · Button Label', translate=True)
    fin_est_price_min = fields.Integer(string='Estimator · Vehicle Price Minimum', default=D.ESTIMATOR_DEFAULTS['price'][0])
    fin_est_price_max = fields.Integer(string='Estimator · Vehicle Price Maximum', default=D.ESTIMATOR_DEFAULTS['price'][1])
    fin_est_price_step = fields.Integer(string='Estimator · Vehicle Price Step', default=D.ESTIMATOR_DEFAULTS['price'][2])
    fin_est_price_start = fields.Integer(string='Estimator · Vehicle Price Start Value', default=D.ESTIMATOR_DEFAULTS['price'][3])
    fin_est_dep_min = fields.Integer(string='Estimator · Deposit (%) Minimum', default=D.ESTIMATOR_DEFAULTS['deposit'][0])
    fin_est_dep_max = fields.Integer(string='Estimator · Deposit (%) Maximum', default=D.ESTIMATOR_DEFAULTS['deposit'][1])
    fin_est_dep_step = fields.Integer(string='Estimator · Deposit (%) Step', default=D.ESTIMATOR_DEFAULTS['deposit'][2])
    fin_est_dep_start = fields.Integer(string='Estimator · Deposit (%) Start Value', default=D.ESTIMATOR_DEFAULTS['deposit'][3])
    fin_est_term_min = fields.Integer(string='Estimator · Term (months) Minimum', default=D.ESTIMATOR_DEFAULTS['term'][0])
    fin_est_term_max = fields.Integer(string='Estimator · Term (months) Maximum', default=D.ESTIMATOR_DEFAULTS['term'][1])
    fin_est_term_step = fields.Integer(string='Estimator · Term (months) Step', default=D.ESTIMATOR_DEFAULTS['term'][2])
    fin_est_term_start = fields.Integer(string='Estimator · Term (months) Start Value', default=D.ESTIMATOR_DEFAULTS['term'][3])
    fin_est_rate_min = fields.Float(string='Estimator · Interest Rate (%) Minimum', default=D.ESTIMATOR_DEFAULTS['rate'][0])
    fin_est_rate_max = fields.Float(string='Estimator · Interest Rate (%) Maximum', default=D.ESTIMATOR_DEFAULTS['rate'][1])
    fin_est_rate_step = fields.Float(string='Estimator · Interest Rate (%) Step', default=D.ESTIMATOR_DEFAULTS['rate'][2])
    fin_est_rate_start = fields.Float(string='Estimator · Interest Rate (%) Start Value', default=D.ESTIMATOR_DEFAULTS['rate'][3])
    fin_quote_title = fields.Char(string='Financing Request · Title', translate=True)
    fin_quote_title_accent = fields.Char(string='Financing Request · Title (red part)', translate=True)
    fin_quote_text = fields.Text(string='Financing Request · Text', translate=True)
    fin_help_title = fields.Char(string='Financing Help · Title', translate=True)
    fin_help_text = fields.Text(string='Financing Help · Text', translate=True)
    fin_call_label = fields.Char(string='Financing Help · Phone Caption', translate=True)
    fin_phone = fields.Char(string='Financing Help · Phone')
    fin_email_label = fields.Char(string='Financing Help · E-mail Caption', translate=True)
    fin_email = fields.Char(string='Financing Help · E-mail')
    fin_visit_label = fields.Char(string='Financing Help · Address Caption', translate=True)
    fin_address = fields.Char(string='Financing Help · Address', translate=True)
    fin_need_title = fields.Char(string='Financing Help · Checklist Title', translate=True)
    fin_need_note = fields.Text(string='Financing Help · Checklist Note', translate=True)
    show_fin_partners = fields.Boolean(string='Financing · Show the financial partners', default=True)
    fin_partners_title = fields.Char(string='Financing Partners · Title', translate=True)
    show_fin_partners_more = fields.Boolean(string='Financing Partners · Show the last tile', default=True)
    fin_partners_more = fields.Char(string='Financing Partners · Last Tile Text', translate=True,
                                    help='e.g. "+ More Partners"')
    fin_partners_btn_label = fields.Char(string='Financing Partners · Button Label', translate=True)
    fin_partners_btn_url = fields.Char(string='Financing Partners · Button Link')
    show_fin_faq = fields.Boolean(string='Show the FAQ', default=True)
    fin_faq_kicker = fields.Char(string='Financing FAQ · Kicker', translate=True)
    fin_faq_title = fields.Char(string='Financing FAQ · Title', translate=True)
    fin_faq_title_accent = fields.Char(string='Financing FAQ · Title (red part)', translate=True)

    # option lists of the forms (hal.section.item, one list per form page)
    opt_country_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Countries',
        domain=[('section', '=', 'opt_country')], context={'active_test': False, 'default_section': 'opt_country'})
    opt_interest_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Interests',
        domain=[('section', '=', 'opt_interest')], context={'active_test': False, 'default_section': 'opt_interest'})
    opt_extras_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Extras',
        domain=[('section', '=', 'opt_extras')], context={'active_test': False, 'default_section': 'opt_extras'})
    opt_budget_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Budgets',
        domain=[('section', '=', 'opt_budget')], context={'active_test': False, 'default_section': 'opt_budget'})
    opt_timeline_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Delivery Timelines',
        domain=[('section', '=', 'opt_timeline')], context={'active_test': False, 'default_section': 'opt_timeline'})
    opt_source_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Heard About Us Via',
        domain=[('section', '=', 'opt_source')], context={'active_test': False, 'default_section': 'opt_source'})
    opt_contact_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Contact Methods',
        domain=[('section', '=', 'opt_contact')], context={'active_test': False, 'default_section': 'opt_contact'})
    opt_seating_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Seating',
        domain=[('section', '=', 'opt_seating')], context={'active_test': False, 'default_section': 'opt_seating'})
    opt_deposit_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Deposits',
        domain=[('section', '=', 'opt_deposit')], context={'active_test': False, 'default_section': 'opt_deposit'})
    opt_term_item_ids = fields.One2many('hal.section.item', 'page_id', string='Options · Repayment Terms',
        domain=[('section', '=', 'opt_term')], context={'active_test': False, 'default_section': 'opt_term'})
    valueprop_item_ids = fields.One2many('hal.section.item', 'page_id', string='Value Propositions',
        domain=[('section', '=', 'valueprops')], context={'active_test': False, 'default_section': 'valueprops'})
    whychoose_item_ids = fields.One2many('hal.section.item', 'page_id', string='Why Choose Us',
        domain=[('section', '=', 'whychoose')], context={'active_test': False, 'default_section': 'whychoose'})
    department_item_ids = fields.One2many('hal.section.item', 'page_id', string='Departments',
        domain=[('section', '=', 'departments')], context={'active_test': False, 'default_section': 'departments'})
    nextstep_item_ids = fields.One2many('hal.section.item', 'page_id', string='Next Steps',
        domain=[('section', '=', 'nextsteps')], context={'active_test': False, 'default_section': 'nextsteps'})

    # CRM: every form of the page creates a lead (see controllers/forms.py)
    # (sales users only: visitors never read the CRM settings, the form controller reads them as sudo)
    form_team_id = fields.Many2one('crm.team', string='Sales Team', groups='sales_team.group_sale_salesman',
                                   help='Sales team of the leads created by the form of this page. '
                                        'Empty: the leads are assigned by the CRM rules.')
    form_tag_ids = fields.Many2many('crm.tag', 'hal_page_crm_tag_rel', 'page_id', 'tag_id', string='Extra Lead Tags',
                                    groups='sales_team.group_sale_salesman',
                                    help='Added to the leads of this form (the form tag is always added).')
    # D2: confirmation email to the visitor, per form (quotation, financing, after-sales, contact) and website
    form_ack_send = fields.Boolean(string='Send a confirmation email', default=True,
                                   help='Sent to the email address the visitor typed, right after the request is '
                                        'saved. Kept on the lead (chatter).')
    form_ack_subject = fields.Char(string='Confirmation Email · Subject', translate=True)
    form_ack_body = fields.Html(string='Confirmation Email · Text', translate=True,
                               help='{name}: the visitor\'s name, {form}: the form, {website}: the website, '
                                    '{company}: the company.')
    form_ack_answers = fields.Boolean(string='Include the answers', default=True,
                                      help='A summary of the answers (choices and contact details) under the text. '
                                           'The visitor\'s own message is never repeated.')
    form_ack_reply_to = fields.Char(string='Reply-to',
                                    help='Where the visitor\'s replies go. Empty: the email of the company.')
    form_ack_no_sender = fields.Boolean(compute='_compute_form_ack_no_sender',
                                        help='The company has no email address: no confirmation can be sent.')

    # ------------------------------------------------------------------ request a quotation
    q_hero_image = fields.Image(string='Quotation Hero · Hero Image', max_width=1920, max_height=1920)
    q_hero_title = fields.Text(string='Quotation Hero · Title', translate=True, help='A new line is shown as a line break.')
    q_hero_text = fields.Text(string='Quotation Hero · Text', translate=True)
    q_why_eyebrow = fields.Char(string='Why Ask Us · Eyebrow', translate=True)
    q_why_title = fields.Char(string='Why Ask Us · Title', translate=True)
    q_why_text = fields.Text(string='Why Ask Us · Text', translate=True)
    q_assist_title = fields.Char(string='Why Ask Us · Assistance Title', translate=True)
    q_assist_text = fields.Char(string='Why Ask Us · Assistance Text', translate=True)
    q_phone = fields.Char(string='Why Ask Us · Phone')
    q_step1_title = fields.Char(string='Quotation Wizard · Step 1 Title', translate=True)
    q_step1_text = fields.Char(string='Quotation Wizard · Step 1 Intro', translate=True)
    q_step2_title = fields.Char(string='Quotation Wizard · Step 2 Title', translate=True)
    q_step2_text = fields.Char(string='Quotation Wizard · Step 2 Intro', translate=True)
    q_step3_title = fields.Char(string='Quotation Wizard · Step 3 Title', translate=True)
    q_step3_text = fields.Char(string='Quotation Wizard · Step 3 Intro', translate=True)
    q_step4_title = fields.Char(string='Quotation Wizard · Step 4 Title', translate=True)
    q_step4_text = fields.Char(string='Quotation Wizard · Step 4 Intro', translate=True)
    q_financing_title = fields.Char(string='Quotation Wizard · Financing Box Title', translate=True)
    q_financing_text = fields.Char(string='Quotation Wizard · Financing Box Text', translate=True)
    q_submit_label = fields.Char(string='Quotation Wizard · Submit Button Label', translate=True)
    q_success_title = fields.Char(string='Quotation Wizard · Thank-you Title', translate=True)
    q_success_text = fields.Text(string='Quotation Wizard · Thank-you Text', translate=True)
    show_q_whychoose = fields.Boolean(string='Show "Why Choose Hanspaul Automechs?"', default=True)
    show_q_whatsapp = fields.Boolean(string='Quotation · Show the WhatsApp box', default=True,
                                     help='Under "Need Immediate Assistance?" (when a WhatsApp number is set).')
    q_whychoose_title = fields.Char(string='Why Choose · Title', translate=True)
    # ------------------------------------------------------------------ financing request wizard
    fin_step1_title = fields.Char(string='Financing Wizard · Step 1 Title', translate=True)
    fin_step1_text = fields.Char(string='Financing Wizard · Step 1 Intro', translate=True)
    fin_step2_title = fields.Char(string='Financing Wizard · Step 2 Title', translate=True)
    fin_step2_text = fields.Char(string='Financing Wizard · Step 2 Intro', translate=True)
    fin_step3_title = fields.Char(string='Financing Wizard · Step 3 Title', translate=True)
    fin_step3_text = fields.Char(string='Financing Wizard · Step 3 Intro', translate=True)
    fin_step4_title = fields.Char(string='Financing Wizard · Step 4 Title', translate=True)
    fin_step4_text = fields.Char(string='Financing Wizard · Step 4 Intro', translate=True)
    fin_financing_title = fields.Char(string='Financing Wizard · Financing Box Title', translate=True)
    fin_financing_text = fields.Char(string='Financing Wizard · Financing Box Text', translate=True)
    fin_submit_label = fields.Char(string='Financing Wizard · Submit Button Label', translate=True)
    fin_success_title = fields.Char(string='Financing Wizard · Thank-you Title', translate=True)
    fin_success_text = fields.Text(string='Financing Wizard · Thank-you Text', translate=True)
    # ------------------------------------------------------------------ after-sales form
    as_success_title = fields.Char(string='Message Form · Thank-you Title', translate=True)
    as_success_text = fields.Text(string='Message Form · Thank-you Text', translate=True)
    # ------------------------------------------------------------------ contact
    ct_hero_image = fields.Image(string='Contact Hero · Hero Image', max_width=1920, max_height=1920)
    ct_hero_title = fields.Char(string='Contact Hero · Title', translate=True)
    ct_hero_text = fields.Text(string='Contact Hero · Text', translate=True)
    show_ct_offices = fields.Boolean(string='Show "Our Offices"', default=True)
    ct_off_eyebrow = fields.Char(string='Offices · Eyebrow', translate=True)
    ct_off_title = fields.Char(string='Offices · Title', translate=True)
    ct_off_title_accent = fields.Char(string='Offices · Title (red part)', translate=True)
    ct_off_note = fields.Text(string='Offices · Note', translate=True)
    ct_flag_head = fields.Char(string='Offices · Head Office Badge', translate=True)
    ct_flag_branch = fields.Char(string='Offices · Branch Badge', translate=True)
    ct_directions_label = fields.Char(string='Offices · Directions Button', translate=True)
    show_ct_departments = fields.Boolean(string='Show "Who to Talk To"', default=True)
    ct_dept_kicker = fields.Char(string='Departments · Kicker', translate=True)
    ct_dept_title = fields.Char(string='Departments · Title', translate=True)
    ct_dept_title_accent = fields.Char(string='Departments · Title (red part)', translate=True)
    ct_dept_text = fields.Text(string='Departments · Text', translate=True)
    ct_form_eyebrow = fields.Char(string='Contact Form · Eyebrow', translate=True)
    ct_form_title = fields.Char(string='Contact Form · Title', translate=True)
    ct_form_text = fields.Text(string='Contact Form · Text', translate=True)
    ct_form_btn_label = fields.Char(string='Contact Form · Button Label', translate=True)
    ct_success_title = fields.Char(string='Contact Form · Thank-you Title', translate=True)
    ct_success_text = fields.Text(string='Contact Form · Thank-you Text', translate=True)
    ct_next_eyebrow = fields.Char(string='Next Steps · Eyebrow', translate=True)
    ct_next_title = fields.Char(string='Next Steps · Title', translate=True)
    ct_assist_title = fields.Char(string='Next Steps · Assistance Title', translate=True)
    ct_assist_text = fields.Char(string='Next Steps · Assistance Text', translate=True)
    show_ct_map = fields.Boolean(string='Show the map', default=True)
    show_ct_whatsapp = fields.Boolean(string='Contact · Show the WhatsApp box', default=True,
                                      help='Under "In a hurry?" (when a WhatsApp number is set).')
    ct_map_eyebrow = fields.Char(string='Contact Map · Eyebrow', translate=True)
    ct_map_title = fields.Text(string='Contact Map · Title', translate=True, help='A new line is shown as a line break.')
    ct_map_text = fields.Text(string='Contact Map · Text', translate=True)
    ct_map_btn_label = fields.Char(string='Contact Map · Button Label', translate=True)

    # ------------------------------------------------------------------ accessories (shop)
    keyword_item_ids = fields.One2many('hal.section.item', 'page_id', string='Popular Searches',
                                       domain=[('section', '=', 'keywords')],
                                       context={'active_test': False, 'default_section': 'keywords'})
    acc_hero_image = fields.Image(string='Accessories Hero · Hero Image', max_width=1920, max_height=1920)
    acc_hero_title = fields.Char(string='Accessories Hero · Title', translate=True)
    acc_hero_title_accent = fields.Char(string='Accessories Hero · Title (red line)', translate=True)
    acc_hero_text = fields.Text(string='Accessories Hero · Text', translate=True)
    acc_search_placeholder = fields.Char(string='Accessories Hero · Search Placeholder', translate=True)
    acc_popular_label = fields.Char(string='Accessories Hero · Popular Searches Label', translate=True)
    show_acc_featurebar = fields.Boolean(string='Accessories · Show the benefits bar', default=True)
    show_acc_categories = fields.Boolean(string='Show "Shop by Category"', default=True)
    acc_cat_eyebrow = fields.Char(string='Shop by Category · Eyebrow', translate=True)
    acc_cat_title = fields.Char(string='Shop by Category · Title', translate=True)
    acc_cat_title_accent = fields.Char(string='Shop by Category · Title (red part)', translate=True)
    acc_cat_more_label = fields.Char(string='Shop by Category · "All" Link Label', translate=True)
    acc_filter_country_title = fields.Char(string='Shop · Country Filter Title', translate=True,
                                           help='Shown when the website offers several price lists (one per country).')
    acc_filter_cat_title = fields.Char(string='Shop · Category Filter Title', translate=True)
    acc_filter_cat_all = fields.Char(string='Shop · "All Categories" Label', translate=True)
    acc_filter_veh_title = fields.Char(string='Shop · Vehicle Filter Title', translate=True)
    acc_filter_veh_all = fields.Char(string='Shop · "All Vehicles" Label', translate=True)
    acc_filter_price_title = fields.Char(string='Shop · Price Filter Title', translate=True)
    acc_filter_avail_title = fields.Char(string='Shop · Availability Filter Title', translate=True)
    acc_count_label = fields.Char(string='Shop · Count Label', translate=True, help='"1–12 of 96 accessories"')
    show_acc_compare = fields.Boolean(string='Show the "Compare Accessories" button', default=True)   # CR33
    acc_compare_label = fields.Char(string='Shop · Compare Button Label', translate=True)
    acc_page_size = fields.Integer(string='Shop · Accessories per page', default=12,
                                   help='Default of the "Show" menu (12, 24 or 48).')
    show_acc_cta = fields.Boolean(string='Show the part request band', default=True,
                                  help='Shown on the accessories page and on every accessory page.')
    acc_cta_title = fields.Char(string='Part Request · Title', translate=True)
    acc_cta_text = fields.Text(string='Part Request · Text', translate=True)
    acc_cta_btn_label = fields.Char(string='Part Request · Button Label', translate=True)
    acc_cta_btn_url = fields.Char(string='Part Request · Button Link')
    # ------------------------------------------------------------------ accessory detail (shared by every accessory)
    show_ad_helper = fields.Boolean(string='Show the fitment help box', default=True)
    ad_helper_title = fields.Char(string='Accessory Summary · Help Box Title', translate=True)
    ad_helper_text = fields.Text(string='Accessory Summary · Help Box Text', translate=True)
    ad_price_label = fields.Char(string='Accessory Summary · Price Caption', translate=True)
    ad_price_request = fields.Char(string='Accessory Summary · Text Without Price', translate=True)
    ad_cart_label = fields.Char(string='Accessory Summary · Cart Button Label', translate=True)
    ad_quote_label = fields.Char(string='Accessory Summary · Quotation Button Label', translate=True)
    ad_tab_desc = fields.Char(string='Accessory Tabs · Description Tab', translate=True)
    ad_tab_specs = fields.Char(string='Accessory Tabs · Specifications Tab', translate=True)
    ad_tab_fit = fields.Char(string='Accessory Tabs · Fitment Tab', translate=True)
    ad_tab_support = fields.Char(string='Accessory Tabs · Warranty Tab', translate=True)
    ad_fit_title_1 = fields.Char(string='Accessory Tabs · Fitment Column 1', translate=True)
    ad_fit_title_2 = fields.Char(string='Accessory Tabs · Fitment Column 2', translate=True)
    ad_fit_title_3 = fields.Char(string='Accessory Tabs · Fitment Column 3', translate=True)
    ad_support_text = fields.Text(string='Accessory Tabs · Support Text', translate=True)
    ad_support_btn_label = fields.Char(string='Accessory Tabs · Support Button Label', translate=True)
    ad_support_btn_url = fields.Char(string='Accessory Tabs · Support Button Link')
    # CR26 / CR30: HAL customer reviews (stars + comment by signed-in customers, model hal.product.review)
    show_ad_reviews = fields.Boolean(string='Show the Reviews tab', default=True,
                                     help='Signed-in customers rate the accessory (1 to 5 stars) and write a comment. '
                                          'The stars under the accessory name show the average of these reviews. '
                                          'Reviews can also be switched off per accessory ("Allow Reviews").')
    ad_reviews_auto_publish = fields.Boolean(string='Show new reviews at once', default=True,
                                             help='Off: a new review waits until it is switched to "Shown on '
                                                  'Website" in Accessories › Reviews.')
    ad_tab_reviews = fields.Char(string='Reviews · Tab Title', translate=True)
    ad_reviews_empty = fields.Text(string='Reviews · Text Without Reviews', translate=True)
    ad_reviews_login_text = fields.Text(string='Reviews · Sign-in Text', translate=True,
                                        help='Shown to visitors who are not signed in.')
    ad_reviews_login_label = fields.Char(string='Reviews · Sign-in Button Label', translate=True)
    ad_reviews_form_title = fields.Char(string='Reviews · Form Title', translate=True)
    ad_reviews_submit_label = fields.Char(string='Reviews · Send Button Label', translate=True)
    ad_reviews_thanks = fields.Text(string='Reviews · Thank-you (review shown)', translate=True)
    ad_reviews_pending = fields.Text(string='Reviews · Thank-you (review waiting)', translate=True)
    ad_reviews_done = fields.Text(string='Reviews · Already Reviewed', translate=True,
                                  help='Shown instead of the form to a customer who reviewed the accessory.')
    show_ad_related = fields.Boolean(string='Show "You May Also Like"', default=True)
    ad_rel_eyebrow = fields.Char(string='You May Also Like · Eyebrow', translate=True)
    ad_rel_title = fields.Char(string='You May Also Like · Title', translate=True)
    ad_rel_title_accent = fields.Char(string='You May Also Like · Title (red part)', translate=True)
    ad_rel_more_label = fields.Char(string='You May Also Like · "More" Link Label', translate=True)
    ad_rel_more_url = fields.Char(string='You May Also Like · "More" Link')
    # ------------------------------------------------------------------ vehicle compare
    cmp_hero_image = fields.Image(string='Compare · Hero Image', max_width=1920, max_height=1920)
    cmp_title = fields.Char(string='Compare · Title', translate=True)
    cmp_text = fields.Text(string='Compare · Text', translate=True)
    # ------------------------------------------------------------------ accessory compare (CR33)
    acmp_hero_image = fields.Image(string='Accessory Compare · Hero Image', max_width=1920, max_height=1920)
    acmp_title = fields.Char(string='Accessory Compare · Title', translate=True)
    acmp_text = fields.Text(string='Accessory Compare · Text', translate=True)
    # ------------------------------------------------------------------ legal pages (D1): privacy policy, terms
    # (one set of fields, used by the "privacy" and the "terms" page of each website)
    show_legal_page = fields.Boolean(
        string='Show on website',
        help='Off: visitors get "page not found" and no link points to the page, unless a link is set in Site '
             'Settings. Editors can still open it to check the text.')
    legal_hero_image = fields.Image(string='Legal Page · Banner Picture', max_width=1920, max_height=1920)
    legal_title = fields.Char(string='Legal Page · Title', translate=True)
    legal_text = fields.Text(string='Legal Page · Banner Text', translate=True)
    legal_updated = fields.Date(string='Last Updated', help='Shown above the text. Empty: not shown.')
    legal_body = fields.Html(string='Legal Page · Content', translate=True)
    # ------------------------------------------------------------------ showroom booking (D5): /book-a-visit
    # (the offices, their hours and booking settings: hal.office; the confirmation email: form_ack_*)
    bk_hero_image = fields.Image(string='Booking · Banner Picture', max_width=1920, max_height=1920)
    bk_hero_title = fields.Char(string='Booking · Banner Title', translate=True)
    bk_hero_text = fields.Text(string='Booking · Banner Text', translate=True)
    bk_step1_title = fields.Char(string='Booking · Step 1 Title', translate=True)
    bk_step1_text = fields.Char(string='Booking · Step 1 Text', translate=True)
    bk_step2_title = fields.Char(string='Booking · Step 2 Title', translate=True)
    bk_step2_text = fields.Char(string='Booking · Step 2 Text', translate=True)
    bk_step3_title = fields.Char(string='Booking · Step 3 Title', translate=True)
    bk_step3_text = fields.Char(string='Booking · Step 3 Text', translate=True)
    bk_step4_title = fields.Char(string='Booking · Step 4 Title', translate=True)
    bk_step4_text = fields.Char(string='Booking · Step 4 Text', translate=True)
    bk_submit_label = fields.Char(string='Booking · Button Label', translate=True)
    bk_success_title = fields.Char(string='Booking · Thank-you Title', translate=True)
    bk_success_text = fields.Text(string='Booking · Thank-you Text', translate=True)
    bk_empty_text = fields.Text(string='Booking · No Free Time Text', translate=True,
                                help='Shown when an office has no free visiting time in the bookable days.')
    bk_side_eyebrow = fields.Char(string='Booking · Summary Eyebrow', translate=True)
    bk_side_title = fields.Char(string='Booking · Summary Title', translate=True)
    bk_side_text = fields.Text(string='Booking · Summary Text', translate=True)
    bk_contact_btn_label = fields.Char(string='Booking · Contact Page Button', translate=True,
                                       help='Under each office of the contact page that takes visits.')
    bk_vehicle_btn_label = fields.Char(string='Booking · Vehicle Page Button', translate=True,
                                       help='On the vehicle pages; the vehicle is chosen in the booking form.')
    bk_cancel_title = fields.Char(string='Booking · Cancel Page Title', translate=True)
    bk_cancel_text = fields.Text(string='Booking · Cancel Page Text', translate=True)
    bk_cancel_btn_label = fields.Char(string='Booking · Cancel Button Label', translate=True)
    bk_cancelled_text = fields.Text(string='Booking · Cancelled Text', translate=True)
    bk_reminder_on = fields.Boolean(string='Send a reminder', default=True,
                                    help='An email to the visitor a few hours before the visit (once).')
    bk_reminder_hours = fields.Integer(string='Hours before the visit', default=24)
    bk_reminder_subject = fields.Char(string='Reminder · Subject', translate=True)
    bk_reminder_body = fields.Html(string='Reminder · Text', translate=True,
                                   help='{name}, {office}, {date}, {time}, {website}, {company} are filled in. The '
                                        'visit details and the cancel link follow the text.')
    bk_cancel_mail_on = fields.Boolean(
        string='Tell the visitor when you cancel', default=True,
        help='An email to the visitor when a coming visit is cancelled in the backend (Showroom Visits › Visits). '
             'A visitor who cancels online sees the cancel page instead.')
    bk_cancel_mail_subject = fields.Char(string='Cancellation Email · Subject', translate=True)
    bk_cancel_mail_body = fields.Html(string='Cancellation Email · Text', translate=True,
                                      help='{name}, {office}, {date}, {time}, {website}, {company} are filled in. The '
                                           'visit details and a link to book again follow the text.')

    _key_website_uniq = models.Constraint(
        'unique (key, website_id)',
        'Each HAL page exists only once per website.',
    )

    @api.depends('key')
    def _compute_page_info(self):
        for page in self:
            spec = D.PAGES.get(page.key, {})
            page.name = spec.get('name', page.key)
            page.sequence = spec.get('sequence', 100)

    @api.depends('key')
    def _compute_url(self):
        for page in self:
            page.url = D.PAGES.get(page.key, {}).get('url', '/')

    # ------------------------------------------------------------------ seeding
    def _hal_default_value(self, key, fname):
        value = D.field_default(key, fname)
        if value and isinstance(self._fields[fname], fields.Image):
            data = _load_image(value)
            # Odoo stores images at most 1920 x 1920 (base.image_autoresize_max_px): a larger design picture
            # (the 2171 px vehicles hero) is left empty, so the page keeps showing the original file.
            return data if self._hal_stored_as_is(data) else False
        return value

    # ------------------------------------------------------------------ WhatsApp (CR9)
    @api.constrains('site_wa_number')
    def _check_whatsapp_number(self):
        for page in self:
            if page.site_wa_number:
                number = re.sub(r'[\s().-]', '', page.site_wa_number)
                if not re.fullmatch(r'\+?[1-9]\d{7,14}', number):
                    raise ValidationError(_('Enter the WhatsApp number with its country code, e.g. +255 754 888 111.'))

    def hal_whatsapp_on(self):
        """WhatsApp is offered on this website: switched on and a number is set."""
        return bool(self and self.show_site_whatsapp and self.site_wa_number)

    @api.model
    def _hal_default_whatsapp_number(self, website):
        """Default WhatsApp number of a website: by its region (else its company's) country."""
        code = (website.hal_country_id or website.company_id.country_id).code
        return D.WHATSAPP_NUMBERS.get(code) or D.WHATSAPP_NUMBERS[D.WHATSAPP_DEFAULT_COUNTRY]

    def hal_whatsapp_url(self, name='', item='', url=''):
        """wa.me link to this website's WhatsApp number with the ready-made message, or '' when WhatsApp
        is not offered. Placeholders are replaced as plain text (no formatting language in edited texts)."""
        number = re.sub(r'\D', '', self.site_wa_number or '') if self.hal_whatsapp_on() else ''
        if not number:
            return ''
        website = self.website_id
        values = {'name': name or '', 'item': item or '', 'url': url or '', 'company': website.company_id.name or '',
                  'country': (website.hal_country_id or website.company_id.country_id).name or ''}
        message = self.hal_v('site_wa_msg_item' if item else 'site_wa_msg_general') or ''
        for key, value in values.items():
            message = message.replace('{%s}' % key, value)
        return 'https://wa.me/%s?text=%s' % (number, url_quote(re.sub(r'[ \t]+', ' ', message).strip()))

    def _hal_stored_as_is(self, data):
        limit = self.env['ir.config_parameter'].sudo().get_param('base.image_autoresize_max_px', '1920x1920')
        if not str2bool(limit, True):
            return True
        max_w, max_h = (int(n) for n in limit.split('x'))
        width, height = PILImage.open(io.BytesIO(base64.b64decode(data))).size
        return width <= max_w and height <= max_h

    def _hal_page_vals(self, key):
        vals = {}
        for fname in D.FIELD_DEFAULTS.get(key, {}):
            if fname in self._fields:
                vals[fname] = self._hal_default_value(key, fname)
        return vals

    def _hal_item_vals(self, key, sections=None):
        Item = self.env['hal.section.item']
        commands = []
        for (page_key, section), items in D.ITEM_DEFAULTS.items():
            if page_key != key or (sections is not None and section not in sections):
                continue
            for seq, item in enumerate(items):
                vals = {'section': section, 'sequence': (seq + 1) * 10}
                for fname, value in item.items():
                    if fname == 'image' and value:
                        value = _load_image(value)
                    if fname in Item._fields:
                        vals[fname] = value
                commands.append((0, 0, vals))
        return commands

    _HAL_FILL_TYPES = ('char', 'text', 'html', 'image', 'binary', 'selection')

    def _hal_fill_empty(self):
        """Design content for the empty texts / pictures and the empty item lists of these pages
        (CR6). Never overwrites; numbers and switches are left as they are (0 / off can be a choice)."""
        for page in self.sudo():
            vals = {}
            for fname in D.FIELD_DEFAULTS.get(page.key, {}):
                field = page._fields.get(fname)
                if not field or field.type not in self._HAL_FILL_TYPES:
                    continue
                value = page[fname]
                empty = is_html_empty(value) if field.type == 'html' else not value
                if empty:
                    default = page._hal_default_value(page.key, fname)
                    if default:
                        vals[fname] = default
            if page.key == 'global' and not page.site_wa_number:
                vals['site_wa_number'] = self._hal_default_whatsapp_number(page.website_id)
            stored = set(page.with_context(active_test=False).item_ids.mapped('section'))
            missing = [section for (key, section) in D.ITEM_DEFAULTS if key == page.key and section not in stored]
            if missing:
                vals['item_ids'] = page._hal_item_vals(page.key, missing)
            if vals:
                page.write(vals)
        return True

    @api.model
    def _hal_ensure_pages(self, websites=None):
        """Create the missing pages (with their default content) for each website."""
        websites = websites or self.env['website'].sudo().search([])
        Page = self.sudo()
        for website in websites:
            existing = set(Page.search([('website_id', '=', website.id)]).mapped('key'))
            for key in D.PAGES:
                if key in existing:
                    continue
                vals = {'key': key, 'website_id': website.id, **self._hal_page_vals(key)}
                if key == 'global':
                    vals['site_wa_number'] = self._hal_default_whatsapp_number(website)
                vals['item_ids'] = self._hal_item_vals(key)
                Page.create(vals)
            self.env['hal.office']._hal_ensure_offices(website)
            self.env['hal.logo']._hal_ensure_logos(website)
            self.env['hal.hero.slide']._hal_ensure_slides(website)
            self.env['hal.special.project']._hal_ensure_projects(website)
            global_page = Page.search([('website_id', '=', website.id), ('key', '=', 'global')], limit=1)
            if global_page and not global_page.site_menu_ready:
                global_page._hal_setup_menu()

    def _hal_setup_menu(self):
        """Once per website: the header menu of the design (Odoo's default Home / Shop /
        Blog / Contact us entries are replaced). Later edits of the menu are kept."""
        self.ensure_one()
        website = self.website_id
        top = website.menu_id
        if top:
            Menu = self.env['website.menu'].sudo()
            top.child_id.sudo().unlink()
            for seq, (name, url) in enumerate(D.MENU_DEFAULTS):
                Menu.create({'name': name, 'url': url, 'parent_id': top.id, 'website_id': website.id,
                             'sequence': (seq + 1) * 10})
        self.sudo().site_menu_ready = True

    def action_hal_reset_section(self):
        """Back to the default content for the section given in the context."""
        section = D.SECTIONS.get(self.env.context.get('hal_section'))
        if not section:
            return False
        for page in self:
            vals = {fname: page._hal_default_value(page.key, fname) for fname in section['fields']}
            if section.get('toggle'):
                vals[section['toggle']] = True
            vals.update(dict.fromkeys(section.get('flags', ()), True))
            if section['items']:
                page.item_ids.filtered(lambda i: i.section in section['items']).with_context(active_test=False).unlink()
                vals['item_ids'] = page._hal_item_vals(page.key, section['items'])
            page.write(vals)
        return True

    # ------------------------------------------------------------------ rendering helpers (QWeb)
    def _hal_key(self):
        return self.key if self else self.env.context.get('hal_page_key')

    def hal_v(self, fname):
        """Field value, or the default content when the field is empty."""
        field = self._fields[fname]
        if self:
            value = self[fname]
            if field.type not in _FALLBACK_TYPES:
                return value
            empty = is_html_empty(value) if field.type == 'html' else not value
            if not empty:
                return value
        default = D.field_default(self._hal_key(), fname)
        if field.type == 'html' and default:
            return Markup(default)
        return default

    def hal_br(self, fname):
        """Text with its line breaks rendered as <br/> (safe)."""
        value = self.hal_v(fname) or ''
        return Markup('<br/>').join(escape(line) for line in str(value).split('\n'))

    def hal_items(self, section):
        """Active items of a section; the default items only while the section has no line at all
        (CR15: lines that are all switched off show nothing, not the design)."""
        items = self.item_ids.filtered(lambda i: i.section == section) if self else []   # switched-off lines too
        if items:
            return items.filtered('active').sorted('sequence')
        return [self.env['hal.section.item']._hal_default_item(d)
                for d in D.item_defaults(self._hal_key(), section)]

    _URL_FIELDS = ('site_cta_url', 'site_privacy_url', 'site_terms_url', 'home_veh_more_url', 'home_acc_more_url',
                   'home_fin_more_url', 'home_blog_more_url', 'veh_hero_btn1_url', 'vd_support_btn_url',
                   'vd_sim_more_url', 'vd_cta_btn_url', 'acc_cta_btn_url', 'ad_support_btn_url', 'ad_rel_more_url',
                   'ab_her_btn_url', 'fin_partners_btn_url', 'ab_band_btn_url', 'nf_btn1_url', 'nf_btn2_url')

    @api.constrains(*_URL_FIELDS)
    def _check_site_urls(self):
        from .hal_section_item import check_safe_url
        for page in self:
            for fname in self._URL_FIELDS:
                check_safe_url(self.env, page[fname], self._fields[fname].string)

    @api.constrains('home_veh_limit', 'home_acc_limit', 'home_blog_limit', 'veh_page_size', 'acc_page_size')
    def _check_limits(self):
        for page in self:
            for fname in ('home_veh_limit', 'home_acc_limit', 'home_blog_limit', 'veh_page_size'):
                if not 1 <= page[fname] <= 24:
                    raise ValidationError(_('%s must be between 1 and 24.', self._fields[fname].string))
            if page.acc_page_size not in (12, 24, 48):
                raise ValidationError(_('The accessories per page must be 12, 24 or 48.'))

    @api.depends('website_id')
    def _compute_form_ack_no_sender(self):
        default_from = self.env['ir.mail_server'].sudo()._get_default_from_address()
        for page in self:
            page.form_ack_no_sender = not (page.website_id.company_id.sudo().email_formatted or default_from)

    @api.constrains('ord_esc_on', 'ord_esc1_hours', 'ord_esc2_hours', 'ord_esc2_user_ids')
    def _check_order_escalation(self):
        for page in self.filtered(lambda p: p.key == 'global' and p.ord_esc_on):
            if page.ord_esc1_hours <= 0:
                raise ValidationError(_('The level 1 escalation needs a number of hours above 0.'))
            if page.sudo().ord_esc2_user_ids and page.ord_esc2_hours <= page.ord_esc1_hours:
                raise ValidationError(_('The level 2 escalation must come after level 1 (more hours).'))

    @api.constrains('bk_reminder_hours')
    def _check_booking_reminder(self):
        for page in self.filtered(lambda p: p.key == 'booking'):
            if not 1 <= page.bk_reminder_hours <= 168:
                raise ValidationError(_('The reminder must be sent between 1 and 168 hours (a week) before the visit.'))

    @api.constrains('form_ack_reply_to')
    def _check_ack_reply_to(self):
        for page in self:
            if page.form_ack_reply_to and not email_normalize(page.form_ack_reply_to):
                raise ValidationError(_('The reply-to address of the confirmation email is not a valid email address.'))

    @api.constrains('ld_price_range')
    def _check_ld_price_range(self):
        for page in self:
            if len((page.ld_price_range or '').strip()) > 100:
                raise ValidationError(_('The price range for Google must be under 100 characters.'))

    @api.constrains('ab_video_url')
    def _check_video_url(self):
        for page in self:
            if page.ab_video_url and not video_embed_url(page.ab_video_url):
                raise ValidationError(_('The video link must be a YouTube or Vimeo link.'))

    @api.constrains('as_email', 'fin_email')
    def _check_support_email(self):
        for page in self:
            for fname in ('as_email', 'fin_email'):
                if page[fname] and not re.match(r'^[^@\s<>"]+@[^@\s<>"]+\.[^@\s<>"]+$', page[fname]):
                    raise ValidationError(_('%s is not a valid e-mail.', self._fields[fname].string))

    _ESTIMATOR = ('price', 'dep', 'term', 'rate')

    @api.constrains(*['fin_est_%s_%s' % (k, p) for k in _ESTIMATOR for p in ('min', 'max', 'step', 'start')])
    def _check_estimator(self):
        for page in self.filtered(lambda p: p.key == 'financing'):
            for key in self._ESTIMATOR:
                low, high, step, start = (page['fin_est_%s_%s' % (key, p)] for p in ('min', 'max', 'step', 'start'))
                label = self._fields['fin_est_%s_min' % key].string.split(' · ')[1].rsplit(' ', 1)[0]
                if step <= 0 or low < 0 or low >= high or not low <= start <= high:
                    raise ValidationError(_('Estimator, %s: the minimum must be below the maximum, the start value '
                                            'between them and the step above 0.', label))
            if page.fin_est_dep_max > 100:
                raise ValidationError(_('Estimator: the deposit cannot exceed 100%.'))

    def hal_estimator(self):
        """Sliders of the repayment estimator and their first result (the page script recalculates
        it the same way when a slider moves)."""
        values = {}
        for key, dkey in (('price', 'price'), ('dep', 'deposit'), ('term', 'term'), ('rate', 'rate')):
            if self:
                values[key] = [self['fin_est_%s_%s' % (key, p)] for p in ('min', 'max', 'step', 'start')]
            else:
                values[key] = list(D.ESTIMATOR_DEFAULTS[dkey])
        currency = self.hal_v('fin_est_currency') or 'USD'

        def money(amount):
            return '%s %s' % (currency, '{:,}'.format(int(math.floor(amount + 0.5))))

        price, dep_pct, months, rate = (values[k][3] for k in ('price', 'dep', 'term', 'rate'))
        months = months or 1
        deposit = price * dep_pct / 100
        principal = price - deposit
        i = rate / 100 / 12
        monthly = principal / months if i == 0 else principal * i / (1 - (1 + i) ** -months)
        total = monthly * months

        def num(value):
            return ('%g' % value) if isinstance(value, float) else str(value)
        sliders = SimpleNamespace(**{k: SimpleNamespace(min=num(v[0]), max=num(v[1]), step=num(v[2]), start=num(v[3]))
                                     for k, v in values.items()})
        return SimpleNamespace(currency=currency, sliders=sliders, out={
            'price': money(price), 'deposit': '%s%% · %s' % (num(dep_pct), money(deposit)),
            'term': '%s months' % num(months), 'rate': '%.1f%% a year' % rate,
            'monthly': money(monthly if principal > 0 else 0), 'financed': money(principal),
            'interest': money(max(0, total - principal)), 'total': money(max(0, total))})

    def hal_video(self, fname='ab_video_url'):
        """Embed address of a video field (played in the HAL lightbox), or ''."""
        return video_embed_url(self[fname]) if self else ''

    def hal_tel(self, fname):
        """tel: link of a phone field (or of its default)."""
        return 'tel:%s' % re.sub(r'[^0-9+]', '', self.hal_v(fname) or '')

    @api.constrains('veh_brochure')
    def _check_brochure(self):
        for page in self:
            check_pdf(page, 'veh_brochure', page._fields['veh_brochure'].string)

    def hal_img(self, fname, width=0):
        """URL of an image field (WebP engine), or of its default image."""
        if self and self[fname]:
            return self.env['website'].hal_img(self, fname, width)
        default = D.field_default(self._hal_key(), fname)
        return self.env['website'].hal_static_img(default) if default else ''

    # ------------------------------------------------------------------ backend
    @api.model
    def _hal_open(self, key, view_xmlid=False):
        """Open the page of the website being edited (CR7: the website of the company selected in the
        company switcher) in the given (section) form."""
        website = self.env['website']._hal_backend_website()
        self._hal_ensure_pages(website)
        page = self.search([('key', '=', key), ('website_id', '=', website.id)], limit=1)
        view = self.env.ref(view_xmlid) if view_xmlid else self.env.ref('tk_hal_website.view_hal_page_form')
        # section forms are named view_hal_page_form_<page>_<section> (see hal_defaults.SECTIONS)
        suffix = view_xmlid.rsplit('.', 1)[-1].removeprefix('view_hal_page_form_') if view_xmlid else ''
        section = next((D.SECTIONS[k] for k in (suffix[:i] + '.' + suffix[i + 1:]
                                                for i, c in enumerate(suffix) if c == '_') if k in D.SECTIONS), None)
        if section:
            title = '%s · %s' % (page.name, section['name'])
        elif key == 'global':
            title = _('Site Settings')
        else:
            title = page.name if view_xmlid else _('%s · Page & SEO', page.name)
        if website.hal_country_id and website.hal_regions():
            title = '%s (%s)' % (title, website.hal_country_id.name)   # which country is being edited
        return {
            'type': 'ir.actions.act_window',
            'name': title,
            'res_model': 'hal.page',
            'res_id': page.id,
            'view_mode': 'form',
            'views': [(view.id, 'form')],
            'target': 'current',
            'context': {'hal_page_key': key, 'hal_title': title},
        }

    @api.depends('name')
    @api.depends_context('hal_title', 'hal_page_key')
    def _compute_display_name(self):
        # breadcrumb of the section forms: "Home · Quality You Can Trust"
        title, key = self.env.context.get('hal_title'), self.env.context.get('hal_page_key')
        for page in self:
            page.display_name = title if title and page.key == key else page.name

    @api.model
    def _get_view(self, view_id=None, view_type='form', **options):
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == 'form':
            # an empty field shows the default content of the HAL design as placeholder
            defaults = _placeholders()
            for node in arch.xpath('//field[not(ancestor::field)]'):  # not the sub-views of x2many
                field = self._fields.get(node.get('name'))
                if field and ' · ' in (field.string or '') and not node.get('string'):
                    node.set('string', field.string.split(' · ', 1)[1])
                default = field and defaults.get(field.name)
                if default and field.type in ('char', 'text', 'html') and not node.get('placeholder'):
                    node.set('placeholder', html2plaintext(default) if field.type == 'html' else default)
        return arch, view

    @api.model
    def _hal_open_menu(self):
        """The header menu (website.menu) of the website being edited (CR7: the selected company's)."""
        website = self.env['website']._hal_backend_website()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Navigation Menu'),
            'res_model': 'website.menu',
            'view_mode': 'list',
            'views': [(self.env.ref('tk_hal_website.view_hal_website_menu_list').id, 'list')],
            'domain': [('parent_id', '=', website.menu_id.id)],
            'context': {'default_parent_id': website.menu_id.id, 'default_website_id': website.id},
        }

    def action_hal_open_logos(self):
        """Logos of the placement given in the context (trust, partners...)."""
        placement = self.env.context.get('hal_placement')
        label = dict(D.LOGO_PLACEMENTS).get(placement, _('Logos'))
        if placement in TRUST_PLACEMENTS:
            label = _('%s (the first 3 are shown)', label)   # CR25: the trust card has 3 cells
        return {
            'type': 'ir.actions.act_window',
            'name': label,
            'res_model': 'hal.logo',
            'view_mode': 'list,form',
            'domain': [('placement', '=', placement)],
            'context': {'default_placement': placement, 'default_website_id': self.website_id.id,
                        'active_test': False},   # CR15: switched-off logos stay in the list
        }

    def action_hal_open_home_vehicles(self):
        action = self.env['ir.actions.act_window']._for_xml_id('tk_hal_website.action_hal_vehicle')
        action['context'] = {'search_default_filter_published': 1}
        return action

    def action_hal_open_home_products(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Accessories on the Home Page'),
            'res_model': 'product.template',
            'view_mode': 'list,form',
            'views': [(self.env.ref('tk_hal_website.view_product_template_list_hal_home').id, 'list'), (False, 'form')],
            'domain': [('sale_ok', '=', True)],
            'context': {'search_default_filter_hal_home_featured': 1},
        }

    def action_hal_open_home_categories(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('eCommerce Categories'),
            'res_model': 'product.public.category',
            'view_mode': 'list,form',
            'views': [(self.env.ref('tk_hal_website.view_product_public_category_list_hal').id, 'list'), (False, 'form')],
        }

    def action_hal_view_website(self):
        self.ensure_one()
        return self.env['website'].get_client_action(self.url, website_id=self.website_id.id)

    def action_hal_view_not_found(self):
        """D1: open an address that does not exist, to see the page not found of the website."""
        self.ensure_one()
        return self.env['website'].get_client_action('/hal-page-not-found', website_id=self.website_id.id)


class HalSectionItemDefault(SimpleNamespace):
    """Stand-in for a hal.section.item record built from the default content."""
    id = False
    hal_is_default = True
