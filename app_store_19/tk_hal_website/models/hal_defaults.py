"""Default content of the HAL website = the static template's current content.

One source of truth, used to:
  * seed the backend when the module is installed (and for new websites),
  * render a section when its backend data is empty (fallback),
  * "Reset to default" a section from the backend.

Structure
  PAGES          page key -> label, public route, SEO title / description
  FIELD_DEFAULTS page key -> {hal.page field: default value}
  ITEM_DEFAULTS  (page key, item section) -> [ {hal.section.item values}, ... ]
  SECTIONS       section key -> label, page, fields and item sections it owns
Images are module paths relative to static/src/images (e.g. 'hal/hero-about.jpg').
"""

SUFFIX = ' — HAL Hanspaul Automechs Ltd'

PAGES = {
    'global': {
        'name': 'Global / Site', 'sequence': 1, 'url': '/',
    },
    'home': {
        'name': 'Home', 'sequence': 10, 'url': '/',
        'seo_title': 'HAL — Re-Defining Safari Vehicle Conversions & 4X4 Accessories',
        'seo_description': 'Hanspaul Automechs Ltd (HAL) builds Toyota approved safari vehicle conversions and '
                           '4x4 accessories in Arusha, Tanzania. Built for Africa. Trusted Worldwide.',
    },
    'about': {
        'name': 'About Us', 'sequence': 20, 'url': '/about-us',
        'seo_title': 'About Us' + SUFFIX,
        'seo_description': 'East Africa’s leading safari vehicle conversion company. Built in Africa. Built for Africa.',
    },
    'vehicles': {
        'name': 'Vehicles', 'sequence': 30, 'url': '/vehicles',
        'seo_title': 'Our Safari Vehicles' + SUFFIX,
        'seo_description': 'Explore our range of Toyota approved safari vehicle conversions, engineered for '
                           'adventure and built for Africa.',
    },
    'vehicle_detail': {
        'name': 'Vehicle Details', 'sequence': 31, 'url': '/vehicles',
    },
    'vehicle_compare': {
        'name': 'Compare Vehicles', 'sequence': 32, 'url': '/vehicles/compare',
        'seo_title': 'Compare Vehicles' + SUFFIX,
        'seo_description': 'Compare HAL safari vehicles side by side: seating, drivetrain, specifications and '
                           'equipment.',
    },
    'accessories': {
        'name': 'Accessories', 'sequence': 40, 'url': '/accessories',
        'seo_title': 'Premium Accessories Built for Adventure' + SUFFIX,
        'seo_description': 'High-quality 4x4 and safari vehicle accessories built for durability, reliability '
                           'and the toughest terrains.',
    },
    'accessory_detail': {
        'name': 'Accessory Details', 'sequence': 41, 'url': '/accessories',
    },
    'accessory_compare': {   # CR33
        'name': 'Compare Accessories', 'sequence': 42, 'url': '/accessories/compare',
        'seo_title': 'Compare Accessories' + SUFFIX,
        'seo_description': 'Compare HAL 4x4 and safari accessories side by side: price, availability, '
                           'specifications and fitment.',
    },
    # D5: showroom booking (not in the static design; shown while an office of the website takes visits).
    # Kept before the forms: their confirmation email texts stay the backend placeholders of form_ack_*.
    'booking': {
        'name': 'Showroom Booking', 'sequence': 85, 'url': '/book-a-visit',
        'seo_title': 'Book a Showroom Visit' + SUFFIX,
        'seo_description': 'Book a visit to the HAL showroom: choose the office, the day and the time, and see our '
                           'safari vehicles and accessories with a product specialist.',
    },
    'financing': {
        'name': 'Financing', 'sequence': 50, 'url': '/financing',
        'seo_title': 'Finance Your Safari Vehicle' + SUFFIX,
        'seo_description': 'We partner with 20+ leading financial institutions to make owning a premium safari '
                           'vehicle simple and accessible.',
    },
    'after_sales': {
        'name': 'After-Sales Support', 'sequence': 60, 'url': '/after-sales-support',
        'seo_title': 'After-Sales Support' + SUFFIX,
        'seo_description': 'Dedicated after-sales service, spare parts and technical assistance across East Africa.',
    },
    'quotation': {
        'name': 'Request Quotation', 'sequence': 70, 'url': '/request-quotation',
        'seo_title': 'Request a Quotation' + SUFFIX,
        'seo_description': 'Tell us about your needs and our team will get back to you with the best solution '
                           'and pricing.',
    },
    'contact': {
        'name': 'Contact', 'sequence': 80, 'url': '/contact-us',
        'seo_title': 'Contact' + SUFFIX,
        'seo_description': 'Get in touch with Hanspaul Automechs Ltd in Arusha, Tanzania and Nairobi, Kenya.',
    },
    # D1: legal pages (not in the static design), hidden until HAL writes their text
    'privacy': {
        'name': 'Privacy Policy', 'sequence': 90, 'url': '/privacy-policy',
        'seo_title': 'Privacy Policy' + SUFFIX,
        'seo_description': 'How Hanspaul Automechs Ltd (HAL) collects, uses and protects your personal data.',
    },
    'terms': {
        'name': 'Terms of Service', 'sequence': 91, 'url': '/terms-of-service',
        'seo_title': 'Terms of Service' + SUFFIX,
        'seo_description': 'The terms that apply when you use the HAL website and order from Hanspaul Automechs Ltd.',
    },
}

PAGE_SELECTION = [(key, spec['name']) for key, spec in sorted(PAGES.items(), key=lambda kv: kv[1]['sequence'])]

# Repeated-item blocks (hal.section.item.section). Extended page by page.
ITEM_SECTIONS = [
    ('featurebar', 'Feature bar'),
    ('stats', 'Statistics'),
    ('strip', 'Image strip'),
    ('splitcards', 'Split cards'),
    ('values', 'Value row'),
    ('steps', 'Process steps'),
    ('assure', 'Assurance list'),
    ('needlist', 'Checklist'),
    ('highlights', 'Highlights'),
    ('valueprops', 'Value propositions'),
    ('whychoose', 'Why choose us'),
    ('departments', 'Departments'),
    ('nextsteps', 'Next steps'),
    ('infobar', 'Footer info bar'),
    ('countries', 'Countries'),
    ('faq', 'FAQ'),
    ('keywords', 'Popular search keywords'),
    ('testimonials', 'Testimonials'),
    ('tags', 'Tags'),
    ('subjects', 'Form subjects'),
    ('opt_country', 'Form: countries'),
    ('opt_interest', 'Form: interests'),
    ('opt_extras', 'Form: extras'),
    ('opt_budget', 'Form: budgets'),
    ('opt_timeline', 'Form: delivery timelines'),
    ('opt_source', 'Form: how did you hear about us'),
    ('opt_contact', 'Form: contact methods'),
    ('opt_seating', 'Form: seating'),
    ('opt_deposit', 'Form: deposits'),
    ('opt_term', 'Form: repayment terms'),
    ('notfound', 'Page not found: popular pages'),   # D1
]

FIELD_DEFAULTS = {
    key: {'website_meta_title': spec['seo_title'], 'website_meta_description': spec['seo_description']}
    for key, spec in PAGES.items() if spec.get('seo_title')
}

# ---------------------------------------------------------------- global layout (P3)
FIELD_DEFAULTS['global'] = {
    # header + mobile menu
    'site_logo': 'hal/logo-hal.png',
    'site_logo_alt': 'HAL — Hanspaul Automechs Ltd',
    'site_brand_short': 'HAL',
    'site_cta_label': 'Request Quotation',
    'site_cta_url': '/request-quotation',
    'site_mobile_contact_title': 'Contact Info',
    # contacts block (above the footer)
    'site_contacts_kicker': 'Get in touch',
    'site_contacts_title': 'Our',
    'site_contacts_title_accent': 'Contacts',
    'site_contacts_text': 'We are here to help you. Reach out to us for any inquiries, partnerships or support.',
    'site_group_logo': 'hal/logo-hanspaul.png',
    'site_group_logo_alt': 'Hanspaul',
    'site_footer_logo': 'hal/logo-hal-red.png',
    'site_footer_logo_alt': 'HAL',
    'site_company_name': 'Hanspaul Automechs Ltd',
    'site_tagline': 'Re- Defining Safari Vehicle\nConversions & 4X4 Accessories',
    'site_findus_title': 'Find Us',
    'site_map_label': 'hanspaul group',
    'site_directions_label': 'Get directions',
    # footer
    'site_pay_label': 'We Accept',
    'site_pay_label_2': 'Secure Payments',
    'site_pay_note': 'Your payments are 100%\nsecure and protected.',
    'site_scrolltop_label': 'Go To Top',
    'site_section_badge': 'hal/section-badge.png',
    # WhatsApp (CR9): no number by default, so WhatsApp is only offered once a number is entered
    'site_wa_msg_item': 'Hello {company}, my name is {name}. I would like a quotation for {item}.\n{url}',
    'site_wa_msg_general': 'Hello {company}, my name is {name}. I would like a quotation.',
    'site_wa_title': 'How would you like to request your quotation?',
    'site_wa_choice_wa': 'Chat on WhatsApp',
    'site_wa_choice_wa_text': 'Quick answers from our team, right in WhatsApp.',
    'site_wa_choice_form': 'Fill in the online form',
    'site_wa_choice_form_text': 'A detailed request; we reply with a full quotation.',
    'site_wa_form_title': 'Before we open WhatsApp',
    'site_wa_form_text': 'Your name and number, so our team knows who is writing.',
    'site_wa_button': 'Open WhatsApp',
    'site_wa_box_title': 'Prefer WhatsApp?',
    'site_wa_box_text': 'Chat with our team now. We usually reply within minutes during working hours.',
    'site_wa_box_button': 'Chat on WhatsApp',
    'site_wa_float_label': 'Chat with us on WhatsApp',
}

# Odoo's own pages (P10): the hero of each (title, text, picture) and the photo side of the account card
FIELD_DEFAULTS['global'].update({
    'np_blog_title': 'Our Blog',
    'np_blog_text': 'Safari stories, workshop news and expert tips from the Hanspaul Automechs team.',
    'np_blog_image': 'hal/band-fleet-line.jpg',
    'np_cart_title': 'Shopping Cart',
    'np_cart_text': 'Review your accessories before you check out.',
    'np_cart_image': 'hal/hero-accessories.jpg',
    'np_checkout_title': 'Checkout',
    'np_checkout_text': 'A few details and your order is on its way.',
    'np_checkout_image': 'hal/band-custom-conversion.jpg',
    'np_confirm_title': 'Thank You for Your Order',
    'np_confirm_text': 'Your order has been received. Our team will be in touch shortly.',
    'np_wishlist_title': 'My Wishlist',
    'np_wishlist_text': 'The accessories you saved for later.',
    'np_wishlist_image': 'hal/hero-home.jpg',
    'np_account_title': 'My Account',
    'np_account_text': 'Your orders, invoices, addresses and details in one place.',
    'np_account_image': 'hal/about-heritage.jpg',
    'np_login_title': 'Sign In',
    'np_login_text': 'Access your orders, wishlist and quotations.',
    'np_login_image': 'hal/hero-about.jpg',
    'np_signup_title': 'Create Your Account',
    'np_signup_text': 'Join in a minute: faster checkout, order tracking and your own wishlist.',
    'np_reset_title': 'Reset Password',
    'np_reset_text': 'Enter your email and we will send you a link to choose a new password.',
    'np_panel_image': 'hal/hero-quotation.jpg',
    'np_panel_title': 'Your HAL Account',
    'np_panel_text': 'One account for everything you do with Hanspaul Automechs.',
    'np_panel_benefits': 'Track your orders and invoices\nSave accessories to your wishlist\n'
                         'Check out faster with your saved addresses',
})

# WhatsApp numbers by country of the website (CR9 default data): the design's phones - the quotation
# hotline in Tanzania, the Nairobi office in Kenya. A website without a country gets Tanzania's.
WHATSAPP_NUMBERS = {'TZ': '+255 754 888 111', 'KE': '+254 713 419 835'}
WHATSAPP_DEFAULT_COUNTRY = 'TZ'

# Header menu of the design (website.menu, set up once per website)
MENU_DEFAULTS = [
    ('Home', '/'), ('About Us', '/about-us'), ('Vehicles', '/vehicles'),
    ('Accessories', '/accessories'), ('Financing', '/financing'), ('Contact', '/contact-us'),
]
# page `active_nav` key -> menu URL it highlights
ACTIVE_NAV_URLS = {
    'home': '/', 'about': '/about-us', 'vehicles': '/vehicles', 'accessories': '/accessories',
    'financing': '/financing', 'contact': '/contact-us',
}

OFFICE_DEFAULTS = [
    {
        'name': 'Tanzania', 'is_head_office': True, 'city_label': 'Arusha, Tanzania',
        'address': 'HQ, 44 Hanspaul Road,\nNjiro Industrial Area\nArusha, Tanzania',
        'address_inline': 'HQ, 44 Hanspaul Road, Njiro Industrial Area, Arusha, Tanzania',
        'phones': ['+255 756 888 864', '+255 682 247 020'],
        'email': 'auto@hanspaul.co.tz',
        'latitude': -3.4044619, 'longitude': 36.7126719, 'map_zoom': 16,
        'map_title': 'Hanspaul Group — Njiro Road, Arusha, Tanzania',
        'hours': [('Monday – Friday', 'Mon – Fri', 8.0, 17.0), ('Saturday', 'Saturday', 8.0, 13.0)],
    },
    {
        'name': 'Kenya', 'is_head_office': False, 'city_label': 'Nairobi, Kenya',
        'address': 'Xylon Complex, ICD Road\noff Mombasa Road\nNairobi, Kenya',
        'address_inline': 'Xylon Complex, ICD Road, off Mombasa Road, Nairobi, Kenya',
        'phones': ['+254 713 419 835', '+255 756 888 864'],
        'email': 'abdul.m@hanspaul.co.tz',
        'map_query': 'Xylon Complex, ICD Road, off Mombasa Road, Nairobi, Kenya',
        'hours': [('Monday – Friday', 'Mon – Fri', 8.0, 17.0), ('Saturday', 'Saturday', 8.0, 13.0)],
    },
]

# hal.logo placement -> logos (name is also the alt text)
LOGO_PLACEMENTS = [
    ('payment', 'Footer: payment methods'),
    ('trust_home', 'Home: quality you can trust'),
    ('trust_about', 'About: quality you can trust'),
    ('key_customer', 'About: key customers'),
    ('finance_home', 'Home: financial partners'),
    ('finance_page', 'Financing: financial partners'),
]
LOGO_DEFAULTS = {
    'payment': [
        {'name': 'M-Pesa Tanzania', 'image': 'hal/pay-mpesa-tz.png'},
        {'name': 'M-PESA Kenya', 'image': 'hal/pay-mpesa-ke.png'},
        {'name': 'Airtel Money', 'image': 'hal/pay-airtel.png'},
        {'name': 'Visa', 'image': 'hal/pay-visa.png'},
        {'name': 'Mastercard', 'image': 'hal/pay-mastercard.png'},
    ],
}

ITEM_DEFAULTS = {
    ('global', 'infobar'): [
        {'icon': 'headset', 'title': "We're Here For You",
         'text': 'Our team is ready to assist you with the best solutions for your safari vehicle needs.'},
        # flag = show the head office opening hours instead of the text
        {'icon': 'clock', 'title': 'Working Hours', 'flag': True},
        {'icon': 'envelope', 'title': 'Quick Response',
         'text': 'We strive to respond to all inquiries within 24 hours during business days.'},
        {'icon': 'shield-check', 'title': 'Trusted Partner',
         'text': 'Quality, reliability and customer satisfaction are at the heart of everything we do.'},
    ],
}

# section key -> {'page', 'name', 'fields': [...], 'items': [...], 'toggle': field or None}
SECTIONS = {
    key + '.seo': {'page': key, 'name': 'SEO', 'fields': ['website_meta_title', 'website_meta_description'],
                   'items': [], 'toggle': None}
    for key, spec in PAGES.items() if spec.get('seo_title')
}


SECTIONS.update({
    'global.header': {'page': 'global', 'name': 'Header', 'toggle': None, 'items': [],
                      'fields': ['site_logo', 'site_logo_alt', 'site_brand_short', 'site_cta_label', 'site_cta_url',
                                 'site_mobile_contact_title']},
    'global.contacts': {'page': 'global', 'name': 'Contacts block', 'toggle': 'show_global_contacts', 'items': [],
                        'fields': ['site_contacts_kicker', 'site_contacts_title', 'site_contacts_title_accent',
                                   'site_contacts_text', 'site_group_logo', 'site_group_logo_alt', 'site_footer_logo',
                                   'site_footer_logo_alt', 'site_company_name', 'site_tagline', 'site_findus_title',
                                   'site_map_label', 'site_directions_label']},
    # (the number is not part of the section: "Reset to default" keeps it)
    'global.whatsapp': {'page': 'global', 'name': 'WhatsApp', 'toggle': None, 'items': [],
                        'fields': ['site_wa_msg_item', 'site_wa_msg_general', 'site_wa_title', 'site_wa_choice_wa',
                                   'site_wa_choice_wa_text', 'site_wa_choice_form', 'site_wa_choice_form_text',
                                   'site_wa_form_title', 'site_wa_form_text', 'site_wa_button', 'site_wa_box_title',
                                   'site_wa_box_text', 'site_wa_box_button', 'site_wa_float_label']},
    'global.native': {'page': 'global', 'name': 'Odoo pages', 'toggle': None, 'items': [],
                      'fields': [f'np_{page}_{part}' for page in ('blog', 'cart', 'checkout', 'wishlist', 'account', 'login')
                                 for part in ('title', 'text', 'image')]
                      + ['np_confirm_title', 'np_confirm_text', 'np_signup_title', 'np_signup_text', 'np_reset_title',
                         'np_reset_text', 'np_panel_image', 'np_panel_title', 'np_panel_text', 'np_panel_benefits']},
    'global.footer': {'page': 'global', 'name': 'Footer', 'toggle': None, 'items': ['infobar'],
                      'fields': ['site_pay_label', 'site_pay_label_2', 'site_pay_note', 'site_scrolltop_label',
                                 'site_section_badge']},
})

# ---------------------------------------------------------------- home page (P4)
FIELD_DEFAULTS['home'].update({
    'home_trust_eyebrow': 'Toyota Approved Conversions',
    'home_trust_title': 'Quality You Can Trust',
    'home_trust_lead': 'We are proud to be a Toyota approved converter, upholding the global standards in '
                       'craftsmanship and quality.',
    'home_veh_title': 'Explorer Our Vehicles',
    'home_veh_more_label': 'View All Vehicles',
    'home_veh_more_url': '/vehicles',
    'home_veh_btn_label': 'View Details',
    'home_acc_title': 'Accessories',
    'home_acc_all_label': 'All Categories',
    'home_acc_more_label': 'View more Accessories',
    'home_acc_more_url': '/accessories',
    'home_fin_title': 'Financial Partners',
    'home_fin_more_label': 'More about Finance',
    'home_fin_more_url': '/financing',
    'home_blog_title': 'Latest from our Blog',
    'home_blog_more_label': 'View all articles',
    'home_blog_more_url': '/blog',
    'home_testi_title': 'Happy',
    'home_testi_title_accent': 'Clients',
    'home_reach_title': 'We cross beyond borders',
    'home_reach_map': 'hal/world-map.png',
    'home_reach_map_alt': 'Hanspaul Tanzania and the countries HAL serves worldwide',
    'home_reach_more_label': '& ETC...',
})

HERO_SLIDE_DEFAULTS = [
    {'theme': 'light', 'image': 'hal/hero-home.jpg',
     'heading': 'Re-Defining Safari\nVehicle Conversions &\n4X4 Accessories',
     'tagline': 'Build for Africa. Trusted Worldwide',
     'btn1_label': 'Request Quotation', 'btn1_url': '/request-quotation',
     'btn2_label': 'Shop Accessories', 'btn2_url': '/accessories'},
    {'theme': 'dark', 'image': 'hal/hero-quotation.jpg',
     'heading': 'Our Safari\nVehicles',
     'tagline': 'Engineered for adventure. Built for Africa.',
     'btn1_label': 'Explore Vehicles', 'btn1_url': '/vehicles',
     'btn2_label': 'Request Quotation', 'btn2_url': '/request-quotation'},
    {'theme': 'dark', 'image': 'hal/hero-accessories.jpg',
     'heading': 'Premium Accessories\nBuilt for Adventure',
     'tagline': 'Built for durability, reliability and the toughest terrains.',
     'btn1_label': 'Shop Accessories', 'btn1_url': '/accessories',
     'btn2_label': 'Request Quotation', 'btn2_url': '/request-quotation'},
]

LOGO_DEFAULTS.update({
    'trust_home': [
        {'name': 'Toyota', 'image': 'hal/brand-toyota.png'},
        {'name': 'Land Rover', 'image': 'hal/brand-landrover.png'},
        {'name': 'CFAO Mobility', 'image': 'hal/brand-cfao.png'},
    ],
    'finance_home': [
        {'name': name, 'image': 'hal/bank-%s.png' % slug, 'url': '/financing'}
        for slug, name in (
            ('crdb', 'CRDB Bank'), ('nmb', 'NMB Bank'), ('nbc', 'NBC'), ('im-bank', 'I&M Bank'),
            ('equity', 'Equity Bank'), ('exim', 'Exim Bank'), ('pbz', 'PBZ Bank'), ('standard', 'Standard Bank'),
            ('dtb', 'DTB'), ('efta', 'EFTA'), ('ecobank', 'Ecobank'), ('acb', 'Akiba Commercial Bank'),
            ('kcbl', 'KCBL'), ('kcb', 'KCB Bank'), ('tcb', 'Tanzania Commercial Bank'), ('mwanga', 'Mwanga Hakika Bank'),
        )
    ],
})

_LOREM_TESTI = ('Lorem ipsum dolor sit amet, consetetur sadipscing elitr, sed diam nonumy eirmod tempor invidunt '
                'ut labore et dolore magna aliquyam erat, sed diam voluptua.')
ITEM_DEFAULTS.update({
    ('home', 'testimonials'): [{'title': 'John Doe', 'text': _LOREM_TESTI} for _i in range(12)],
    ('home', 'countries'): [{'title': name} for name in (
        'Tanzania', 'Kenya', 'Uganda', 'Burundi', 'Rwanda', 'Namibia', 'Angola', 'Zambia', 'Ghana', 'Congo', 'DRC',
        'Zimbabwe', 'Ethiopia', 'Sudan', 'South Sudan', 'Malawi', 'Mozambique', 'Somalia', 'Botswana',
        'North America (Mexico)', 'Asia (UAE)', 'Europe (Czech Republic)')],
})

# Cards shown while no vehicle / product / post is selected for the home page.
_LOREM_CARD = 'Lorem ipsum dolor sit amet, consectetuer admagaliquam erat volutpat.'
HOME_VEHICLE_DEFAULTS = [
    {'name': 'LC 7SX', 'image': 'hal/vehicle-lc-7sx.jpg', 'text': _LOREM_CARD},
    {'name': 'LC 5 SXL', 'image': 'hal/vehicle-lc-5-sxl.jpg', 'text': _LOREM_CARD},
    {'name': 'LC OPG Phantom 6', 'image': 'hal/vehicle-lc-opg-phantom-6.jpg', 'text': _LOREM_CARD},
]
_ACC = {
    'jack': ('High Lift Jack', 'hal/acc-high-lift-jack.jpg'),
    'shock': ('Front Shockup Absober', 'hal/acc-front-shockup-absober.jpg'),
    'winch': ('Electric Winch', 'hal/acc-electric-winch.jpg'),
    'seat': ('Seat', 'hal/acc-seat.jpg'),
    'fridge': ('Dometic CFX3 46L', 'hal/acc-dometic-cfx3-46l.jpg'),
    'jerry': ('Life Saver Jerrycan', 'hal/acc-life-saver-jerrycan.jpg'),
    'coil': ('Coil Spring', 'hal/acc-coil-spring.jpg'),
    'bull': ('Bullbar', 'hal/acc-bullbar.jpg'),
}
HOME_ACCESSORY_TAB_DEFAULTS = [
    {'key': 'all', 'label': None,  # label = home_acc_all_label
     'products': ['jack', 'shock', 'winch', 'seat', 'fridge', 'jerry', 'coil', 'bull']},
    {'key': 'exterior', 'label': 'Exterior Accessories', 'products': ['bull', 'jack', 'coil', 'shock', 'winch']},
    {'key': 'interior', 'label': 'Interior Accessories', 'products': ['seat', 'fridge']},
    {'key': 'safety', 'label': 'Safety & Security', 'products': ['jerry', 'bull', 'winch']},
]
HOME_ACCESSORY_DEFAULTS = {key: {'code': key, 'name': name, 'image': image} for key, (name, image) in _ACC.items()}
HOME_BLOG_DEFAULTS = [
    {'image': 'hal/blog-1.jpg', 'category': 'Safari Tips', 'title': 'Top 5 Accessories Every Safari Vehicle Needs',
     'teaser': 'Essential accessories to make your safari safer, more comfortable and memorable.',
     'date': 'May 6, 2024', 'read_time': 5},
    {'image': 'hal/blog-2.jpg', 'category': 'Vehicle Care',
     'title': 'How to Maintain Your Safari Vehicle for Long-Lasting Performance',
     'teaser': 'Simple maintenance tips to keep your 4x4 in top shape for any adventure.',
     'date': 'Apr 22, 2024', 'read_time': 6},
    {'image': 'hal/blog-3.jpg', 'category': 'Destinations', 'title': 'Best Safari Destinations in East Africa',
     'teaser': 'Discover breathtaking destinations and unforgettable wildlife experiences.',
     'date': 'Apr 10, 2024', 'read_time': 4},
    {'image': 'hal/blog-4.jpg', 'category': 'Behind the Scenes', 'title': 'Inside Our Workshop: Crafting Adventure',
     'teaser': 'A look at our manufacturing process and the passion behind every build.',
     'date': 'Mar 28, 2024', 'read_time': 3},
]

SECTIONS.update({
    'home.trust': {'page': 'home', 'name': 'Quality You Can Trust', 'toggle': 'show_home_trust', 'items': [],
                   'fields': ['home_trust_eyebrow', 'home_trust_title', 'home_trust_lead']},
    'home.vehicles': {'page': 'home', 'name': 'Vehicles', 'toggle': 'show_home_vehicles', 'items': [],
                      'fields': ['home_veh_title', 'home_veh_more_label', 'home_veh_more_url', 'home_veh_btn_label']},
    'home.accessories': {'page': 'home', 'name': 'Accessories', 'toggle': 'show_home_accessories', 'items': [],
                         'fields': ['home_acc_title', 'home_acc_all_label', 'home_acc_more_label', 'home_acc_more_url']},
    'home.finance': {'page': 'home', 'name': 'Financial Partners', 'toggle': 'show_home_finance', 'items': [],
                     'fields': ['home_fin_title', 'home_fin_more_label', 'home_fin_more_url']},
    'home.blog': {'page': 'home', 'name': 'Blog', 'toggle': 'show_home_blog', 'items': [],
                  'fields': ['home_blog_title', 'home_blog_more_label', 'home_blog_more_url']},
    'home.testimonials': {'page': 'home', 'name': 'Happy Clients', 'toggle': 'show_home_testimonials',
                          'items': ['testimonials'], 'fields': ['home_testi_title', 'home_testi_title_accent']},
    'home.reach': {'page': 'home', 'name': 'Countries We Serve', 'toggle': 'show_home_reach',
                   'items': ['countries'],
                   'fields': ['home_reach_title', 'home_reach_subtitle', 'home_reach_map', 'home_reach_map_alt',
                              'show_home_reach_more', 'home_reach_more_label']},
})

# ---------------------------------------------------------------- vehicles (P5)
FIELD_DEFAULTS['vehicles'].update({
    'veh_hero_image': 'hal/hero-vehicles-wide.jpg',
    'veh_hero_title': 'Our Safari Vehicles',
    'veh_hero_text': "Engineered for adventure. Built for Africa. Explore our range of Toyota approved safari vehicle "
                     "conversions designed to perform in the world's toughest terrains while delivering unmatched "
                     "comfort and reliability.",
    'veh_hero_btn1_label': 'Request a Quotation',
    'veh_hero_btn1_url': '/request-quotation',
    'veh_hero_btn2_label': 'Download Brochure',
    'veh_range_eyebrow': 'Our Vehicle Range',
    'veh_range_title': 'Find the Right Vehicle for Your Safari',
    'veh_compare_label': 'Compare Vehicles',
    'veh_filter_seat_title': 'Seating Capacity',
    'veh_filter_type_title': 'Vehicle Type',
    'veh_filter_chassis_title': 'Chassis',
    'veh_card_btn_label': 'View Details',
    'veh_projects_title_accent': 'Special',
    'veh_projects_title': 'Projects',
})
ITEM_DEFAULTS.update({
    ('vehicles', 'featurebar'): [
        {'icon': 'shield-check', 'title': 'Toyota Approved \nConversions', 'text': 'Quality you can trust'},
        {'icon': 'gear', 'title': 'Built in Africa \nfor Africa', 'text': 'Designed for our terrain'},
        {'icon': 'ribbon', 'title': '3-Year / 100,000 KM \nWarranty', 'text': 'Peace of mind assured'},
        {'icon': 'headset', 'title': 'After-Sales Support \nAcross East Africa', 'text': 'We are here for you'},
    ],
})
# filter options of the design (seeded as records, see data/hal_vehicle_data.xml)
_LOREM_VCARD = ('Lorem ipsum dolor sit amet, consectetuer admagaliquam erat volutpat. Ut wisi enim ad minim veniam, '
                'quis nostrud exerci tation')
# listing cards shown while no vehicle is published
VEHICLE_LIST_DEFAULTS = [
    {'name': name, 'image': image, 'text': _LOREM_VCARD}
    for name, image in (('LC Double Cabin with Canopy', 'hal/vehicle-lc-double-cabin-canopy.jpg'),
                        ('HAL - LC 200 6 Wheeler', 'hal/vehicle-lc-200-6-wheeler.jpg'),
                        ('Landrover 7SX', 'hal/vehicle-landrover-7sx.jpg')) * 2
]
SPECIAL_PROJECT_DEFAULTS = [
    {'name': 'Marketing Rig Truck', 'image': 'hal/special-marketing-rig-truck.jpg'},
    {'name': 'LC 200 6 Wheeler', 'image': 'hal/special-lc-200-6-wheeler.jpg'},
    {'name': 'Branch on Wheel / Mobile ATM', 'image': 'hal/special-branch-on-wheel.jpg'},
    {'name': 'Ambulance', 'image': 'hal/special-ambulance.jpg'},
]

# shared blocks of every vehicle detail page
FIELD_DEFAULTS['vehicle_detail'] = {
    'vd_helper_title': 'Speak to a conversion specialist',
    'vd_helper_text': 'Fleet sizing, seating layouts, lead times and export — our Arusha team will walk you '
                      'through it.',
    'vd_quote_label': 'Request Quotation',
    'vd_brochure_label': 'Download Brochure',
    'vd_price_request': 'On request',
    'vd_tab_overview': 'Overview',
    'vd_tab_specs': 'Specifications',
    'vd_tab_features': 'Features & Equipment',
    'vd_tab_support': 'Warranty & Support',
    'vd_support_text': 'Already running a HAL fleet? Our support team handles servicing schedules, parts orders and '
                       'technical questions.',
    'vd_support_btn_label': 'After-Sales Support',
    'vd_support_btn_url': '/after-sales-support',
    'vd_opt_eyebrow': 'Configure Your',
    'vd_opt_title': 'Extra',
    'vd_opt_title_accent': 'Options',
    'vd_opt_note': "Select the upgrades you want and we'll quote them with the vehicle.",
    'vd_opt_btn_label': 'Quote With Selected Options',
    'vd_sim_eyebrow': 'Keep Exploring',
    'vd_sim_title': 'Similar',
    'vd_sim_title_accent': 'Vehicles',
    'vd_sim_more_label': 'View All Vehicles',
    'vd_sim_more_url': '/vehicles',
    'vd_sim_btn_label': 'View Details',
    'vd_cta_image': 'hal/band-custom-conversion.jpg',
    'vd_cta_eyebrow': 'Custom Solutions',
    'vd_cta_title': 'Need a Custom\nVehicle Conversion?',
    'vd_cta_text': "We build bespoke safari vehicles tailored to your specific requirements. Let's bring your vision "
                   "to life.",
    'vd_cta_btn_label': 'Talk to Our Experts',
    'vd_cta_btn_url': '/request-quotation',
    'vd_cta_phone_caption': 'Arusha workshop',
}
ITEM_DEFAULTS.update({
    ('vehicle_detail', 'assure'): [
        {'icon': 'factory', 'title': 'Built in Arusha, Tanzania — locally manufactured, globally engineered'},
        {'icon': 'headset', 'title': 'After-sales service and spare parts across East Africa'},
        {'icon': 'percent', 'title': 'Financing available through 20+ partner institutions'},
    ],
    ('vehicle_detail', 'featurebar'): [
        {'icon': 'ribbon', 'title': '3-Year / 100,000 KM \nWarranty', 'text': 'Covering the full HAL conversion'},
        {'icon': 'headset', 'title': 'Dedicated \nAfter-Sales', 'text': 'Technical assistance across East Africa'},
        {'icon': 'puzzle', 'title': 'Genuine Spare \nParts', 'text': 'Held in stock in Arusha and Nairobi'},
        {'icon': 'percent', 'title': 'Financing \nPartners', 'text': '20+ leading financial institutions'},
    ],
    ('vehicle_detail', 'tags'): [{'title': t} for t in ('Ambulances', 'Mobile ATMs', '6-Wheelers', 'Marketing Rigs')],
})

# The LC 7SX of the design: the content of the sample vehicle created by Load Design Content (hal_sample.py).
# CR14: the website never shows it in place of another vehicle's empty data (empty blocks are hidden).
VEHICLE_SAMPLE = {
    'eyebrow': 'Safari Vehicle Conversion',
    'badge_text': 'Toyota Approved Conversion',
    'stock_label': 'Built to order',
    'rating': 5.0,
    'home_description': 'Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt '
                        'ut labore.',
    'description': "The HAL 7SX is Hanspaul Automechs' premium 7-seater safari vehicle, expertly engineered to "
                   "deliver exceptional comfort, durability, and performance in Africa's most demanding terrains. "
                   "Built on the trusted Toyota Land Cruiser platform, the HAL 7SX combines world-class engineering "
                   "with locally manufactured craftsmanship to meet the needs of tour operators, lodges, "
                   "conservation organizations, and adventure travelers.",
    'overview': '<p>Every HAL 7SX starts life as a factory Toyota Land Cruiser and is stripped, reinforced and rebuilt '
                'in our Arusha workshop. The conversion is engineered around the realities of the safari circuit: '
                'corrugated gravel, river crossings, long transfer days and guests who need to see, hear and '
                'photograph everything without leaving their seat.</p>\n'
                '<p>Seven forward-facing seats sit on a raised, staggered floor so every row has an unobstructed '
                'sightline. The pop-up roof opens the full length of the cabin, the side windows drop clear of the '
                'aperture, and the interior is trimmed in materials chosen to survive dust, sun and a decade of '
                'daily use.</p>',
    'seats': 7, 'seats_label': 'Safari layout',
    'drive_type': '4x4', 'drive_type_label': 'Full-time drive',
    'platform_short': 'Land Cruiser', 'base_platform_label': 'Base platform',
    'warranty_years': 3, 'warranty_label': '100,000 km warranty',
    'price_label': 'Starting from',
    'price_note': 'Ex-works Arusha. Final price depends on base vehicle and selected options.',
    'spec_title_1': 'Vehicle & Drivetrain',
    'spec_title_2': 'Body & Capacity',
    'spec_title_3': 'Build & Compliance',
}
VEHICLE_SAMPLE_GALLERY = [
    ('hal/vehicle-detail-lc-7sx.jpg', 'Exterior', 'exterior'),
    ('hal/gallery-lc7sx-1.jpg', 'Interior detail', 'interior detail'),
    ('hal/gallery-lc7sx-2.jpg', 'Seating', 'seating'),
    ('hal/gallery-lc7sx-3.jpg', 'Cabin storage', 'cabin storage'),
    ('hal/gallery-lc7sx-4.jpg', 'Cabin view', 'cabin view'),
]
VEHICLE_SAMPLE_HIGHLIGHTS = [('7', 'Forward-facing seats'), ('100%', 'Toyota approved build'),
                             ('40+', 'Years of conversions'), ('2', 'Service centres')]
VEHICLE_SAMPLE_SPECS = [  # (column, label, value)
    ('1', 'Base platform', 'Toyota Land Cruiser'), ('1', 'Drive', '4x4'), ('1', 'Transmission', 'Manual / Automatic'),
    ('1', 'Fuel type', 'Diesel'), ('1', 'Fuel capacity', '0000 L'),
    ('2', 'Seating', '7 forward-facing'), ('2', 'Roof', 'Full-length pop-up'),
    ('2', 'Luggage', 'Rear compartment + roof rack'), ('2', 'Ground clearance', '0000 mm'),
    ('2', 'Kerb weight', '0000 kg'),
    ('3', 'Conversion', 'Toyota approved'), ('3', 'Built at', 'Arusha, Tanzania'), ('3', 'Lead time', 'On request'),
    ('3', 'Warranty', '3 years / 100,000 km'), ('3', 'Export', 'Available worldwide'),
]
VEHICLE_SAMPLE_FEATURES = {
    'Comfort': ['Staggered raised seating for clear sightlines', 'Individual charging points at every seat',
                'Insulated roof and headlining', 'Cool box mount and bottle storage'],
    'Safari Equipment': ['Full-length pop-up viewing roof', 'Drop-down side windows',
                         'Camera bean-bag rests and grab rails', 'Roof rack and spare wheel carrier'],
    'Durability': ['Reinforced chassis and body mounts', 'Heavy-duty suspension for corrugated roads',
                   'Dust-sealed cabin and door apertures', 'UV and abrasion resistant interior trim'],
}
SAMPLE_PRICE = 'USD 0000'

FIELD_DEFAULTS['vehicle_compare'].update({
    'cmp_hero_image': 'hal/hero-vehicles.jpg',
    'cmp_title': 'Compare Vehicles',
    'cmp_text': 'Put up to three HAL vehicles side by side: seating, drivetrain, specifications and equipment.',
})
# CR33: accessory comparison
FIELD_DEFAULTS['accessory_compare'].update({
    'acmp_hero_image': 'hal/hero-accessories.jpg',
    'acmp_title': 'Compare Accessories',
    'acmp_text': 'Put up to three accessories side by side: price, availability, specifications and fitment.',
})

SECTIONS.update({
    'vehicles.hero': {'page': 'vehicles', 'name': 'Hero', 'toggle': None, 'items': [],
                      'fields': ['veh_hero_image', 'veh_hero_title', 'veh_hero_text', 'veh_hero_btn1_label',
                                 'veh_hero_btn1_url', 'veh_hero_btn2_label']},
    'vehicles.featurebar': {'page': 'vehicles', 'name': 'Benefits Bar', 'toggle': 'show_veh_featurebar',
                            'items': ['featurebar'], 'fields': []},
    'vehicles.range': {'page': 'vehicles', 'name': 'Vehicle Range', 'toggle': None, 'items': [],
                       'fields': ['veh_range_eyebrow', 'veh_range_title', 'veh_compare_label', 'veh_filter_seat_title',
                                  'veh_filter_type_title', 'veh_filter_chassis_title', 'veh_card_btn_label']},
    'vehicles.projects': {'page': 'vehicles', 'name': 'Special Projects', 'toggle': 'show_veh_projects', 'items': [],
                          'fields': ['veh_projects_title_accent', 'veh_projects_title']},
    'vehicle_detail.info': {'page': 'vehicle_detail', 'name': 'Vehicle Summary', 'toggle': None, 'items': ['assure'],
                            'fields': ['vd_helper_title', 'vd_helper_text', 'vd_quote_label', 'vd_brochure_label',
                                       'vd_price_request']},
    'vehicle_detail.tabs': {'page': 'vehicle_detail', 'name': 'Tabs', 'toggle': None, 'items': ['featurebar'],
                            'fields': ['vd_tab_overview', 'vd_tab_specs', 'vd_tab_features', 'vd_tab_support',
                                       'vd_support_text', 'vd_support_btn_label', 'vd_support_btn_url']},
    'vehicle_detail.options': {'page': 'vehicle_detail', 'name': 'Extra Options', 'toggle': 'show_vd_options',
                               'items': [], 'fields': ['vd_opt_eyebrow', 'vd_opt_title', 'vd_opt_title_accent',
                                                       'vd_opt_note', 'vd_opt_btn_label']},
    'vehicle_detail.similar': {'page': 'vehicle_detail', 'name': 'Similar Vehicles', 'toggle': 'show_vd_similar',
                               'items': [], 'fields': ['vd_sim_eyebrow', 'vd_sim_title', 'vd_sim_title_accent',
                                                       'vd_sim_more_label', 'vd_sim_more_url', 'vd_sim_btn_label']},
    'vehicle_detail.cta': {'page': 'vehicle_detail', 'name': 'Custom Conversion Band', 'toggle': 'show_vd_cta',
                           'items': ['tags'], 'fields': ['vd_cta_image', 'vd_cta_eyebrow', 'vd_cta_title', 'vd_cta_text',
                                                         'vd_cta_btn_label', 'vd_cta_btn_url', 'vd_cta_phone_caption']},
    'vehicle_compare.hero': {'page': 'vehicle_compare', 'name': 'Compare Page', 'toggle': None, 'items': [],
                             'fields': ['cmp_hero_image', 'cmp_title', 'cmp_text']},
})


# ---------------------------------------------------------------- accessories (P6)
FIELD_DEFAULTS['accessories'].update({
    'acc_compare_label': 'Compare Accessories',   # CR33
    'acc_hero_image': 'hal/hero-accessories.jpg',
    'acc_hero_title': 'Premium Accessories',
    'acc_hero_title_accent': 'Built for Adventure',
    'acc_hero_text': 'Explore our wide range of high-quality 4x4 and safari vehicle accessories. Built for durability, '
                     'reliability and the toughest terrains.',
    'acc_search_placeholder': 'Search accessories, parts, brands...',
    'acc_popular_label': 'Popular:',
    'acc_cat_eyebrow': 'Browse the Range',
    'acc_cat_title': 'Shop by',
    'acc_cat_title_accent': 'Category',
    'acc_cat_more_label': 'View All Accessories',
    'acc_filter_country_title': 'Country',
    'acc_filter_cat_title': 'Category',
    'acc_filter_cat_all': 'All Categories',
    'acc_filter_veh_title': 'Vehicle Compatibility',
    'acc_filter_veh_all': 'All Vehicles',
    'acc_filter_price_title': 'Price Range',
    'acc_filter_avail_title': 'Availability',
    'acc_count_label': 'accessories',
    'acc_cta_title': "Can't find the part you need?",
    'acc_cta_text': 'We stock and source far more than we list. Tell us the vehicle and the part, and our Arusha team '
                    'will come back to you with availability and pricing.',
    'acc_cta_btn_label': 'Request a Part',
    'acc_cta_btn_url': '/request-quotation',
})
ITEM_DEFAULTS.update({
    ('accessories', 'keywords'): [{'title': t} for t in ('Bullbar', 'Winch', 'Roof rack', 'Suspension')],
    ('accessories', 'featurebar'): [
        {'icon': 'shield-check', 'title': 'Durable & Reliable', 'text': 'Built to withstand extreme conditions'},
        {'icon': 'puzzle', 'title': 'Perfect Fit', 'text': 'Designed for our safari vehicles'},
        {'icon': 'ribbon', 'title': 'Premium Quality', 'text': 'Tested and trusted accessories'},
        {'icon': 'truck', 'title': 'Fast Delivery', 'text': 'Delivery across East Africa'},
    ],
})
# eCommerce categories of the design (seeded as product.public.category, see data/hal_accessory_data.xml):
# key -> (name, tile label, icon, product count shown on the design tiles, home tab)
ACCESSORY_CATEGORIES = [
    ('exterior', 'Exterior Accessories', 'Exterior\nAccessories', 'truck', 24, True),
    ('interior', 'Interior Accessories', 'Interior\nAccessories', 'seat', 18, True),
    ('performance', 'Performance & Utility', 'Performance\n& Utility', 'gear', 21, False),
    ('safety', 'Safety & Security', 'Safety\n& Security', 'shield-check', 12, True),
    ('camping', 'Camping & Outdoor', 'Camping\n& Outdoor', 'mountain', 14, False),
    ('electrical', 'Electrical & Electronics', 'Electrical\n& Electronics', 'bolt', 7, False),
]
# shop while no accessory is published: the design's filters, cards and pager
ACCESSORY_SAMPLE_VEHICLES = ['HAL 7SX', 'HAL 5SX', 'Open Game Viewer', 'Photographic Vehicle', 'Custom Build']
ACCESSORY_SAMPLE_COUNTRIES = ['Tanzania', 'Kenya']
ACCESSORY_SAMPLE_PRICE = {'currency': 'TZS', 'min': 0, 'max': 5000000}
ACCESSORY_SAMPLE_TOTAL = 96
ACCESSORY_LIST_DEFAULTS = [  # (product key of _ACC, category, stars)
    ('jack', 'Performance & Utility', 5), ('shock', 'Performance & Utility', 5), ('winch', 'Performance & Utility', 5),
    ('seat', 'Interior Accessories', 5), ('fridge', 'Camping & Outdoor', 5), ('jerry', 'Camping & Outdoor', 4),
    ('winch', 'Performance & Utility', 5), ('coil', 'Performance & Utility', 5), ('bull', 'Exterior Accessories', 4),
]
SAMPLE_RATING_COUNT = 20

# shared blocks of every accessory detail page
FIELD_DEFAULTS['accessory_detail'] = {
    'ad_helper_title': 'Not sure this fits your vehicle?',
    'ad_helper_text': "Send us your chassis and model and we'll confirm fitment before you order.",
    'ad_price_label': 'Price',
    'ad_price_request': 'On request',
    'ad_cart_label': 'Add to Cart',
    'ad_quote_label': 'Request Quotation',
    'ad_tab_desc': 'Description',
    'ad_tab_specs': 'Specifications',
    'ad_tab_fit': 'Fitment & Installation',
    'ad_tab_support': 'Warranty & Support',
    'ad_fit_title_1': 'Confirmed Fitment',
    'ad_fit_title_2': "What's Included",
    'ad_fit_title_3': 'Fitting',
    'ad_support_text': 'Already running a HAL fleet? Our support team handles servicing schedules, parts orders and '
                       'technical questions.',
    'ad_support_btn_label': 'After-Sales Support',
    'ad_support_btn_url': '/after-sales-support',
    'ad_tab_reviews': 'Reviews',
    'ad_reviews_empty': 'No reviews yet. Be the first to review this accessory.',
    'ad_reviews_login_text': 'Bought this accessory? Sign in to rate it and share your experience.',
    'ad_reviews_login_label': 'Sign In to Review',
    'ad_reviews_form_title': 'Write a Review',
    'ad_reviews_submit_label': 'Submit Review',
    'ad_reviews_thanks': 'Thank you! Your review is now on this page.',
    'ad_reviews_pending': 'Thank you! Your review will appear here once it has been checked.',
    'ad_reviews_done': 'You have reviewed this accessory. Thank you!',
    'ad_rel_eyebrow': 'Pairs Well With',
    'ad_rel_title': 'You May Also',
    'ad_rel_title_accent': 'Like',
    'ad_rel_more_label': 'All Accessories',
    'ad_rel_more_url': '/accessories',
}
ITEM_DEFAULTS.update({
    ('accessory_detail', 'assure'): [
        {'icon': 'puzzle', 'title': 'Designed to fit HAL safari conversions without modification'},
        {'icon': 'truck', 'title': 'Delivery across East Africa; export on request'},
        {'icon': 'headset', 'title': 'Fitting available at our Arusha and Nairobi workshops'},
    ],
    ('accessory_detail', 'featurebar'): [
        {'icon': 'ribbon', 'title': '12-Month \nPart Warranty', 'text': 'Against defects in materials and workmanship'},
        {'icon': 'puzzle', 'title': 'Genuine Spare \nParts', 'text': 'Held in stock in Arusha and Nairobi'},
        {'icon': 'truck', 'title': 'Delivery Across \nEast Africa', 'text': 'Export available on request'},
        {'icon': 'headset', 'title': 'Dedicated \nAfter-Sales', 'text': 'Technical assistance across East Africa'},
    ],
})

# The Bullbar of the design: the content of the sample accessory created by Load Design Content (hal_sample.py).
# CR14: the website never shows it in place of another accessory's empty data (empty blocks are hidden).
ACCESSORY_SAMPLE = {
    'hal_badge_text': 'Genuine HAL Part',
    'category': 'Exterior Accessories',
    'description_sale': "Hanspaul Automechs' premium 7-seater safari vehicle, expertly eTngineered to deliver exceptional "
                        "comfort, durability, and performance in Africa's most demanding terrains. s.",
    'description_ecommerce': '<p>The HAL bullbar is built for the front end of a working safari vehicle. It carries the '
                             'winch, mounts the driving lights and takes the first hit from an animal strike or a berm on '
                             'a bush track, without transferring that load into the chassis rails.</p>\n'
                             '<p>Every bar is jig-welded in our Arusha workshop from tube and plate steel, then '
                             'shot-blasted and powder coated so it survives dust, sun and river crossings without rusting '
                             'out at the welds. The wings clear the headlights and indicators completely, and the recovery '
                             'points are rated for a loaded vehicle.</p>',
    'hal_price_note': 'Ex-works Arusha. Fitting and freight quoted separately.',
    'hal_spec_title_1': 'Construction',
    'hal_spec_title_2': 'Features',
    'hal_spec_title_3': 'Supply',
}
ACCESSORY_SAMPLE_GALLERY = [
    ('hal/acc-bullbar.jpg', 'Product shot', 'product shot'),
    ('hal/gallery-bullbar-1.jpg', 'Rear step', 'detail — rear step'),
    ('hal/gallery-bullbar-2.jpg', 'Front corner', 'detail — front corner'),
    ('hal/gallery-bullbar-3.jpg', 'Front grille', 'detail — front grille'),
    ('hal/gallery-bullbar-4.jpg', 'Headlight guard', 'detail — headlight guard'),
]
ACCESSORY_SAMPLE_CHIPS = [('shield', 'Steel', 'Powder coated'), ('drive4x4', 'Land Cruiser', '79 & 76 series'),
                          ('factory', 'Built in Arusha', 'HAL workshop'), ('ribbon', '12 Months', 'Part warranty')]
ACCESSORY_SAMPLE_HIGHLIGHTS = [('2', 'Rated recovery points'), ('100%', 'Jig-welded in Arusha'),
                               ('12', 'Month part warranty'), ('2', 'Fitting workshops')]
ACCESSORY_SAMPLE_SPECS = [
    ('1', 'Material', 'Steel tube & plate'), ('1', 'Finish', 'Powder coated black'), ('1', 'Welding', 'Jig-welded'),
    ('1', 'Weight', '0000 kg'), ('1', 'Built at', 'Arusha, Tanzania'),
    ('2', 'Winch mount', 'Integrated'), ('2', 'Recovery points', '2, rated'), ('2', 'Light mounts', 'Driving & spot'),
    ('2', 'Headlight guards', 'Included'), ('2', 'Aerial mounts', '0000'),
    ('3', 'Fitment', 'Land Cruiser 79 & 76'), ('3', 'Lead time', 'On request'), ('3', 'Warranty', '12 months'),
    ('3', 'Delivery', 'East Africa'), ('3', 'Export', 'On request'),
]
ACCESSORY_SAMPLE_FIT = [
    ['Toyota Land Cruiser 79 series', 'Toyota Land Cruiser 76 series', 'HAL 7SX and 5SX conversions',
     'Open Game Viewer builds'],
    ['Bullbar assembly, powder coated', 'Chassis mounting brackets', 'Fixing kit and hardware', 'Fitting instructions'],
    ['Bolt-on — no cutting or welding', 'Fitted free with a HAL conversion', 'Workshop fitting in Arusha or Nairobi',
     'Airbag and sensor compatible'],
]

SECTIONS.update({
    'accessories.hero': {'page': 'accessories', 'name': 'Hero & Search', 'toggle': None, 'items': ['keywords'],
                         'fields': ['acc_hero_image', 'acc_hero_title', 'acc_hero_title_accent', 'acc_hero_text',
                                    'acc_search_placeholder', 'acc_popular_label']},
    'accessories.featurebar': {'page': 'accessories', 'name': 'Benefits Bar', 'toggle': 'show_acc_featurebar',
                               'items': ['featurebar'], 'fields': []},
    'accessories.categories': {'page': 'accessories', 'name': 'Shop by Category', 'toggle': 'show_acc_categories',
                               'items': [], 'fields': ['acc_cat_eyebrow', 'acc_cat_title', 'acc_cat_title_accent',
                                                       'acc_cat_more_label']},
    'accessories.shop': {'page': 'accessories', 'name': 'Shop & Filters', 'toggle': None, 'items': [],
                         'fields': ['acc_filter_country_title', 'acc_filter_cat_title', 'acc_filter_cat_all',
                                    'acc_filter_veh_title', 'acc_filter_veh_all', 'acc_filter_price_title',
                                    'acc_filter_avail_title', 'acc_count_label', 'acc_compare_label'],
                         'flags': ['show_acc_compare']},
    'accessories.cta': {'page': 'accessories', 'name': 'Part Request Band', 'toggle': 'show_acc_cta', 'items': [],
                        'fields': ['acc_cta_title', 'acc_cta_text', 'acc_cta_btn_label', 'acc_cta_btn_url']},
    'accessory_detail.info': {'page': 'accessory_detail', 'name': 'Accessory Summary', 'toggle': None,
                              'items': ['assure'],
                              'fields': ['ad_helper_title', 'ad_helper_text', 'ad_price_label', 'ad_price_request',
                                         'ad_cart_label', 'ad_quote_label']},
    'accessory_detail.tabs': {'page': 'accessory_detail', 'name': 'Tabs', 'toggle': None, 'items': ['featurebar'],
                              'fields': ['ad_tab_desc', 'ad_tab_specs', 'ad_tab_fit', 'ad_tab_support', 'ad_fit_title_1',
                                         'ad_fit_title_2', 'ad_fit_title_3', 'ad_support_text', 'ad_support_btn_label',
                                         'ad_support_btn_url']},
    'accessory_compare.hero': {'page': 'accessory_compare', 'name': 'Compare Page', 'toggle': None, 'items': [],
                               'fields': ['acmp_hero_image', 'acmp_title', 'acmp_text']},
    'accessory_detail.reviews': {'page': 'accessory_detail', 'name': 'Reviews', 'toggle': 'show_ad_reviews',
                                 'items': [], 'fields': ['ad_tab_reviews', 'ad_reviews_empty', 'ad_reviews_login_text',
                                                         'ad_reviews_login_label', 'ad_reviews_form_title',
                                                         'ad_reviews_submit_label', 'ad_reviews_thanks',
                                                         'ad_reviews_pending', 'ad_reviews_done'],
                                 'flags': ['ad_reviews_auto_publish']},
    'accessory_detail.related': {'page': 'accessory_detail', 'name': 'You May Also Like', 'toggle': 'show_ad_related',
                                 'items': [], 'fields': ['ad_rel_eyebrow', 'ad_rel_title', 'ad_rel_title_accent',
                                                         'ad_rel_more_label', 'ad_rel_more_url']},
})


# ---------------------------------------------------------------- about (P7)
FIELD_DEFAULTS['about'].update({
    'ab_hero_image': 'hal/hero-about.jpg',
    'ab_hero_title': 'About Us',
    'ab_hero_text': "Hanspaul Automechs Ltd is East Africa's leading safari vehicle conversion company committed to "
                    "quality, innovation, and adventure. Built for Africa. Built to last.",
    'ab_her_eyebrow': 'Our Heritage',
    'ab_her_title': 'Built in Africa.\nBuilt for Africa.',
    'ab_her_lead': "From our state-of-the-art facility in Arusha, Tanzania, we design and manufacture world-class "
                   "safari vehicles and 4x4 accessories that perform in the world's most demanding terrains.",
    'ab_her_lead_2': "Every vehicle we build reflects our passion for excellence, local expertise, and a deep "
                     "understanding of Africa's unique needs.",
    'ab_her_btn_label': 'Discover Our Journey',
    'ab_her_image': 'hal/about-heritage.jpg',
    'ab_her_image_alt': 'Hanspaul Automechs facility, Arusha, Tanzania',
    'ab_video_label': 'Watch Our Story',
    'ab_band_image': 'hal/band-fleet-line.jpg',
    'ab_band_image_alt': 'A fleet of HAL safari vehicles on the plains',
    'ab_band_eyebrow': 'Our Story',
    'ab_band_title': 'Made in Africa.\nMade for Africa.',
    'ab_band_text': "From concept to completion, every vehicle is proudly designed and manufactured in Africa to "
                    "conquer Africa's toughest terrains.",
    'ab_band_btn_label': 'Watch Our Story',
    'ab_trust_eyebrow': 'Toyota Approved Conversions',
    'ab_trust_title': 'Quality You Can Trust',
    'ab_trust_lead': 'We are proud to be a Toyota approved converter, upholding the highest global standards in '
                     'craftsmanship and quality.',
    'ab_clients_title': 'Our Key Customers',
})
ITEM_DEFAULTS.update({
    ('about', 'stats'): [
        {'icon': 'factory', 'value': '30+', 'title': 'Years of Excellence'},
        {'icon': 'gear', 'value': '10,000+', 'title': 'Vehicles Built'},
        {'icon': 'users', 'value': '50+', 'title': 'Countries Served'},
    ],
    ('about', 'strip'): [
        {'image': 'hal/about-strip-1.jpg', 'image_alt': 'Vehicle assembly line'},
        {'image': 'hal/about-strip-2.jpg', 'image_alt': 'Completed safari vehicles'},
        {'image': 'hal/about-strip-3.jpg', 'image_alt': 'Fabrication in the HAL workshop'},
    ],
    ('about', 'splitcards'): [
        {'title': 'Warranty\nYou Can Rely On', 'image': 'hal/card-warranty.jpg', 'image_alt': '3 Year Warranty',
         'text': 'Every Hanspaul vehicle comes with a comprehensive warranty for your peace of mind.',
         'btn_label': 'Learn More'},
        {'title': 'After-Sales\nSupport', 'image': 'hal/card-aftersales.jpg',
         'image_alt': 'HAL technician servicing a safari vehicle',
         'text': "Our commitment doesn't end with delivery. We provide dedicated after-sales support and service "
                 "across East Africa.",
         'btn_label': 'Our Support Network', 'url': '/after-sales-support'},
    ],
    ('about', 'values'): [
        {'icon': 'mountain', 'title': 'Built for Adventure'},
        {'icon': 'gear', 'title': 'Engineered for Reliability'},
        {'icon': 'heart-hand', 'title': 'Driven by Passion'},
        {'icon': 'globe', 'title': 'Committed to Africa'},
    ],
})
LOGO_DEFAULTS.update({
    'trust_about': [
        {'name': 'Toyota Approved Converter', 'image': 'hal/brand-toyota-approved.png'},
        {'name': 'CFAO Kenya — Official Partner', 'image': 'hal/brand-cfao-kenya.png'},
        {'name': 'CMC Motors Group — Official Partner', 'image': 'hal/brand-cmc.png'},
    ],
    'key_customer': [
        {'name': 'Serena Hotels', 'image': 'hal/client-serena.png'},
        {'name': '&Beyond', 'image': 'hal/client-beyond.png'},
        {'name': 'Tanzania Tourist Board', 'image': 'hal/client-tanzania-tourist-board.png'},
        {'name': 'Intrepid', 'image': 'hal/client-intrepid.png'},
        {'name': 'Asilia', 'image': 'hal/client-asilia.png'},
        {'name': 'African Wildlife Foundation', 'image': 'hal/client-awf.png'},
    ],
})

# ---------------------------------------------------------------- after-sales support (P7)
FIELD_DEFAULTS['after_sales'].update({
    'as_hero_image': 'hal/hero-aftersales.jpg',
    'as_hero_title': 'After-Sales Support',
    'as_hero_text': "We're here to keep you on the road. Our dedicated team is ready to assist you with any after-sales "
                    "service or support you may need.",
    'as_help_title': 'We Are Here to Help',
    'as_help_text': "Our commitment doesn't end with delivery. We provide reliable after-sales service, spare parts, "
                    "technical assistance, and maintenance support to ensure your vehicle performs at its best for "
                    "years to come.",
    'as_call_label': 'Call Us',
    'as_phone': '+255 754 888 111',
    'as_email_label': 'Email Us',
    'as_email': 'info@hanspaul.co.tz',
    'as_visit_label': 'Visit Us',
    'as_address': 'Arusha, Tanzania',
    'as_assist_title': 'Need Immediate Assistance?',
    'as_assist_text': 'Call our support line for quick help.',
    'as_form_title': 'Leave a Message',
    'as_form_text': 'Fill out the form below and our team will get back to you shortly.',
    'as_form_btn_label': 'Send Message',
})
ITEM_DEFAULTS.update({
    ('after_sales', 'featurebar'): [
        {'icon': 'person', 'title': 'EXPERT SUPPORT',
         'text': 'Skilled technicians and experienced support team ready to assist you.'},
        {'icon': 'gear', 'title': 'GENUINE PARTS', 'text': 'We use and supply only genuine parts for reliability and safety.'},
        {'icon': 'shield-check', 'title': 'SERVICE NETWORK',
         'text': 'Wide service network across East Africa for your convenience.'},
        {'icon': 'clock-24', 'title': 'QUICK RESPONSE',
         'text': 'We respond promptly to minimize downtime and keep you moving.'},
    ],
    ('after_sales', 'subjects'): [{'title': t} for t in (
        'Service Booking', 'Spare Parts', 'Technical Assistance', 'Warranty Claim', 'Other')],
})
# vehicle models of the after-sales form while no vehicle is published
AFTER_SALES_VEHICLE_DEFAULTS = ['LC 7SX', 'LC 5 SXL', 'LC OPG Phantom 6', 'LC Double Cabin with Canopy',
                                'HAL - LC 200 6 Wheeler', 'Landrover 7SX']

SECTIONS.update({
    'about.hero': {'page': 'about', 'name': 'Hero', 'toggle': None, 'items': [],
                   'fields': ['ab_hero_image', 'ab_hero_title', 'ab_hero_text']},
    'about.heritage': {'page': 'about', 'name': 'Our Heritage', 'toggle': 'show_ab_heritage', 'items': ['stats', 'strip'],
                       'fields': ['ab_her_eyebrow', 'ab_her_title', 'ab_her_lead', 'ab_her_lead_2', 'ab_her_btn_label',
                                  'ab_her_btn_url', 'ab_her_image', 'ab_her_image_alt', 'ab_video_label',
                                  'ab_video_url']},
    'about.band': {'page': 'about', 'name': 'Our Story Band', 'toggle': 'show_ab_band', 'items': [],
                   'fields': ['ab_band_image', 'ab_band_image_alt', 'ab_band_eyebrow', 'ab_band_title', 'ab_band_text',
                              'ab_band_btn_label', 'ab_band_btn_url']},
    'about.quality': {'page': 'about', 'name': 'Quality & Customers', 'toggle': None, 'items': [],
                      'fields': ['ab_trust_eyebrow', 'ab_trust_title', 'ab_trust_lead', 'ab_clients_title']},
    'about.cards': {'page': 'about', 'name': 'Cards & Values', 'toggle': None, 'items': ['splitcards', 'values'],
                    'fields': []},
    'after_sales.hero': {'page': 'after_sales', 'name': 'Hero', 'toggle': None, 'items': [],
                         'fields': ['as_hero_image', 'as_hero_title', 'as_hero_text']},
    'after_sales.featurebar': {'page': 'after_sales', 'name': 'Benefits Bar', 'toggle': 'show_as_featurebar',
                               'items': ['featurebar'], 'fields': []},
    'after_sales.help': {'page': 'after_sales', 'name': 'Help & Contacts', 'toggle': None, 'items': [],
                         'fields': ['as_help_title', 'as_help_text', 'as_call_label', 'as_phone', 'as_email_label',
                                    'as_email', 'as_visit_label', 'as_address', 'as_assist_title', 'as_assist_text']},
    'after_sales.form': {'page': 'after_sales', 'name': 'Message Form', 'toggle': None, 'items': ['subjects'],
                         'fields': ['as_form_title', 'as_form_text', 'as_form_btn_label']},
})


# ---------------------------------------------------------------- financing (P8)
FIELD_DEFAULTS['financing'].update({
    'fin_hero_image': 'hal/hero-financing.jpg',
    'fin_hero_eyebrow': 'Financing Solutions',
    'fin_hero_title': 'Finance Your\nSafari Vehicle',
    'fin_hero_tagline': 'Flexible. Reliable. *Hassle-Free*.',
    'fin_hero_text': 'At Hanspaul Automechs, we partner with 20+ leading financial institutions to make owning a premium '
                     'safari vehicle simple and accessible.',
    'fin_hero_btn1_label': 'Apply for Financing',
    'fin_hero_btn2_label': 'Estimate Repayments',
    'fin_steps_kicker': 'The Process',
    'fin_steps_title': 'How Financing',
    'fin_steps_title_accent': 'Works',
    'fin_steps_text': 'Four steps from first enquiry to keys in hand. We handle the paperwork with the bank so you deal '
                      'with one team throughout.',
    'fin_est_eyebrow': 'Plan Your Budget',
    'fin_est_title': 'Repayment',
    'fin_est_title_accent': 'Estimator',
    'fin_est_text': 'Move the sliders to see roughly what a vehicle costs per month. Change the interest rate to whatever '
                    'your bank has quoted you — every lender in our network prices differently.',
    'fin_est_currency': 'USD',
    'fin_est_note': "Indicative only. This is a straight-line amortisation of the figures you entered — it is not a "
                    "quotation, an offer of credit, or a rate HAL sets. Fees, insurance, tracking and registration are "
                    "not included. Your lender's terms decide the real number.",
    'fin_est_btn_label': 'Apply With These Figures',
    'fin_quote_title': 'Request a',
    'fin_quote_title_accent': 'Quotation',
    'fin_quote_text': 'Fill in your details and our team will get back to you with the best solution.',
    'fin_help_title': 'We Are Here to Help',
    'fin_help_text': 'Our experts are ready to provide you with the right solution for your safari vehicle needs.',
    'fin_call_label': 'Call Us',
    'fin_phone': '+255 754 888 111',
    'fin_email_label': 'Email Us',
    'fin_email': 'info@hanspaul.co.tz',
    'fin_visit_label': 'Visit Us',
    'fin_address': 'Arusha, Tanzania',
    'fin_need_title': 'What lenders usually ask for',
    'fin_need_note': "Requirements vary by lender and country — we'll tell you exactly which apply to you.",
    'fin_partners_title': 'Our Financial Partners',
    'fin_partners_more': '+ More Partners',
    'fin_partners_btn_label': 'View All Partners',
    'fin_faq_kicker': 'Questions',
    'fin_faq_title': 'Financing',
    'fin_faq_title_accent': 'FAQ',
})
# estimator sliders of the design: (min, max, step, start)
ESTIMATOR_DEFAULTS = {
    'price': (20000, 400000, 5000, 120000),
    'deposit': (0, 70, 5, 30),
    'term': (12, 60, 6, 48),
    'rate': (4.0, 25.0, 0.5, 12.0),
}
# the sliders are reset with their section too
FIELD_DEFAULTS['financing'].update({
    'fin_est_%s_%s' % (key, part): ESTIMATOR_DEFAULTS[dkey][i]
    for key, dkey in (('price', 'price'), ('dep', 'deposit'), ('term', 'term'), ('rate', 'rate'))
    for i, part in enumerate(('min', 'max', 'step', 'start'))
})
FIELD_DEFAULTS['financing']['show_fin_partners_more'] = True
FIELD_DEFAULTS['home']['show_home_reach_more'] = True
ITEM_DEFAULTS.update({
    ('financing', 'featurebar'): [
        {'icon': 'handshake', 'title': '20+ Financial \nPartners', 'text': 'Wide network of trusted financial institutions.'},
        {'icon': 'percent', 'title': 'Competitive \nRates', 'text': 'Attractive interest rates and flexible terms.'},
        {'icon': 'calendar', 'title': 'Flexible \nTenure', 'text': 'Choose a repayment plan that works for you.'},
        {'icon': 'shield-check', 'title': 'Quick \nApproval', 'text': 'Fast processing so you can get on the road sooner.'},
    ],
    ('financing', 'steps'): [
        {'icon': 'send', 'title': 'Tell Us What You Need',
         'text': 'Send us the vehicle, the conversion spec and any accessories. We come back with a firm quotation you '
                 'can take to a lender.'},
        {'icon': 'handshake', 'title': 'We Match You to a Lender',
         'text': 'We introduce you to the partner institutions best suited to your country, business type and deposit, '
                 'so you are not shopping blind.'},
        {'icon': 'card', 'title': 'Approval & Documentation',
         'text': 'The lender assesses your application and confirms terms. We supply the invoices, specifications and '
                 'valuations they ask for.'},
        {'icon': 'truck', 'title': 'Build & Handover',
         'text': 'Funds are released, we build the vehicle in Arusha, and you collect it — or we arrange delivery and '
                 'export documentation.'},
    ],
    ('financing', 'assure'): [
        {'icon': 'handshake', 'title': '20+ partner institutions across East Africa'},
        {'icon': 'calendar', 'title': 'Terms typically run from 12 to 60 months'},
        {'icon': 'headset', 'title': 'Our team handles the lender paperwork with you'},
    ],
    ('financing', 'needlist'): [{'title': t} for t in (
        'Certificate of incorporation or national ID', 'Six to twelve months of bank statements',
        'Audited accounts or proof of income', 'Our proforma invoice for the vehicle')],
    ('financing', 'faq'): [
        {'title': 'Does HAL lend the money itself?', 'flag': True,
         'text': 'No. HAL builds the vehicle; the credit comes from one of our 20+ partner institutions. What we do is '
                 'introduce you to the lenders best suited to your situation and supply everything they need from our '
                 'side — quotations, specifications and valuations — so the application moves quickly.'},
        {'title': 'Can I finance a vehicle from outside Tanzania?',
         'text': 'Yes. Our partner network covers Tanzania and Kenya directly, and we regularly work with buyers '
                 'elsewhere in East Africa. Tell us which country you are based in on the form and we will point you '
                 'to the right institutions.'},
        {'title': 'Can accessories and the conversion be financed too?',
         'text': 'In most cases the whole build is quoted as one figure — base vehicle, conversion and fitted '
                 'accessories — and financed together. List everything you want on the quotation request so the '
                 'invoice the lender sees is complete.'},
        {'title': 'What deposit will I need?',
         'text': 'That is set by the lender, not by HAL, and depends on your business, the term and the vehicle. Use '
                 'the estimator above to see how different deposits change the monthly figure, then talk to us about '
                 'which partners suit your position.'},
        {'title': 'How long does approval take?',
         'text': 'It depends on the institution and how complete your paperwork is. Having your statements, accounts '
                 'and registration documents ready before you apply is the single biggest thing that speeds it up — '
                 'the checklist beside the form covers what is usually needed.'},
    ],
})
LOGO_DEFAULTS['finance_page'] = [
    {'name': name, 'image': 'hal/bank-%s.png' % slug}
    for slug, name in (
        ('crdb', 'CRDB Bank'), ('nmb', 'NMB'), ('mpesa', 'M-Pesa Tanzania'), ('stanbic', 'Stanbic Bank'),
        ('dtb', 'DTB — Diamond Trust Bank'), ('equity', 'Equity'), ('maendeleo', 'Maendeleo Bank'), ('ncba', 'NCBA'),
        ('pbz', 'PBZ Bank'), ('boa', 'BOA — Bank of Africa'), ('m-money', 'm-money Tanzania'), ('kcb', 'KCB Bank'),
        ('exim', 'Exim Bank'), ('azania', 'Azania Bank'),
    )
]

SECTIONS.update({
    'financing.hero': {'page': 'financing', 'name': 'Hero', 'toggle': None, 'items': [],
                       'fields': ['fin_hero_image', 'fin_hero_eyebrow', 'fin_hero_title', 'fin_hero_tagline',
                                  'fin_hero_text', 'fin_hero_btn1_label', 'fin_hero_btn2_label']},
    'financing.featurebar': {'page': 'financing', 'name': 'Benefits Bar', 'toggle': 'show_fin_featurebar',
                             'items': ['featurebar'], 'fields': []},
    'financing.steps': {'page': 'financing', 'name': 'How Financing Works', 'toggle': 'show_fin_steps',
                        'items': ['steps'],
                        'fields': ['fin_steps_kicker', 'fin_steps_title', 'fin_steps_title_accent', 'fin_steps_text']},
    'financing.estimator': {'page': 'financing', 'name': 'Repayment Estimator', 'toggle': 'show_fin_estimator',
                            'items': ['assure'],
                            'fields': ['fin_est_eyebrow', 'fin_est_title', 'fin_est_title_accent', 'fin_est_text',
                                       'fin_est_currency', 'fin_est_note', 'fin_est_btn_label'] + [
                                'fin_est_%s_%s' % (k, p) for k in ('price', 'dep', 'term', 'rate')
                                for p in ('min', 'max', 'step', 'start')]},
    'financing.quote': {'page': 'financing', 'name': 'Request a Quotation', 'toggle': None, 'items': ['needlist'],
                        'fields': ['fin_quote_title', 'fin_quote_title_accent', 'fin_quote_text', 'fin_help_title',
                                   'fin_help_text', 'fin_call_label', 'fin_phone', 'fin_email_label', 'fin_email',
                                   'fin_visit_label', 'fin_address', 'fin_need_title', 'fin_need_note']},
    'financing.partners': {'page': 'financing', 'name': 'Financial Partners', 'toggle': 'show_fin_partners',
                           'items': [], 'fields': ['fin_partners_title', 'show_fin_partners_more', 'fin_partners_more',
                                                   'fin_partners_btn_label', 'fin_partners_btn_url']},
    'financing.faq': {'page': 'financing', 'name': 'FAQ', 'toggle': 'show_fin_faq', 'items': ['faq'],
                      'fields': ['fin_faq_kicker', 'fin_faq_title', 'fin_faq_title_accent']},
})


# ---------------------------------------------------------------- forms -> CRM, quotation, contact (P9)
_COUNTRIES = ('Tanzania', 'Kenya', 'Uganda', 'Rwanda', 'Burundi', 'Other')
_BUDGETS = ('Under 50,000', '50,000 – 100,000', '100,000 – 150,000', '150,000+')
_TIMELINES = ('As soon as possible', 'Within 3 months', '3 – 6 months', '6 – 12 months', 'Just researching')
_SOURCES = ('Google Search', 'Social Media', 'Referral', 'Trade Show / Event', 'Other')
_EXTRAS = ('Roof Rack', 'Snorkel', 'Bull Bar', 'Winch', 'Spot Lights', 'Rear Ladder', 'Side Steps', '%s',
           'Fridge / Cooler Box', 'Charging System', 'Jack & Recovery Kit')


def _options(labels, selected=None):
    return [{'title': label, 'flag': label == selected} for label in labels]


def _interests(titles):
    """Interest cards: title (a new line = line break), description, icon, answer (subtitle: what the
    review and the lead show) and pre-select key (value: "conversion" is ticked when the visitor comes
    from a vehicle, "accessories" from an accessory)."""
    return [{'title': title, 'text': text, 'icon': icon, 'subtitle': answer, 'value': code}
            for title, (text, icon, answer, code) in zip(titles, (
                ('A full HAL build on a base vehicle', 'truck', 'Safari Vehicle Conversion', 'conversion'),
                ('Supply of the base vehicle itself', 'drive4x4', 'Brand New Vehicle', 'new'),
                ('Parts and add-ons only', 'puzzle', 'Vehicle Accessories', 'accessories'),
                ('Special project or custom build', 'gear', 'Other', 'other')))]


FORM_TEXT_DEFAULTS = {
    'success_title': 'Thank you — your request has been sent.',
    'success_text': 'Our team will get back to you shortly with the best solution and pricing.',
    'message_success_title': 'Thank you — your message has been sent.',
    'message_success_text': 'Our team will get back to you shortly.',
}
FIELD_DEFAULTS['quotation'].update({
    'q_hero_image': 'hal/hero-quotation.jpg',
    'q_hero_title': 'Request\na Quotation',
    'q_hero_text': 'Tell us about your needs and our team will get back to you with the best solution and pricing.',
    'q_why_eyebrow': 'Why Ask Us',
    'q_why_title': "Let's Build Your Perfect Safari Solution",
    'q_why_text': "Whether you need a custom safari vehicle conversion, accessories, or more information about our "
                  "solutions, we're here to help you every step of the way.",
    'q_assist_title': 'Need Immediate Assistance?',
    'q_assist_text': 'Our team is ready to help you.',
    'q_phone': '+255 754 888 111',
    'q_step1_title': 'Your Details',
    'q_step1_text': 'So we know who we are quoting for and how to reach you.',
    'q_step2_title': 'What You Need',
    'q_step2_text': 'Pick everything that applies — you can choose more than one.',
    'q_step3_title': 'Budget & Timeline',
    'q_step3_text': 'Rough figures are fine — they help us quote something realistic.',
    'q_step4_title': 'Review & Submit',
    'q_step4_text': 'Check everything below, then send it to our team.',
    'q_financing_title': 'Interested in Financing',
    'q_financing_text': "We partner with 20+ institutions — tick this and we'll include financing options with your "
                        "quotation.",
    'q_submit_label': 'Submit Request',
    'q_success_title': FORM_TEXT_DEFAULTS['success_title'],
    'q_success_text': FORM_TEXT_DEFAULTS['success_text'],
    'q_whychoose_title': 'Why Choose Hanspaul Automechs?',
})
ITEM_DEFAULTS.update({
    ('quotation', 'valueprops'): [
        {'icon': 'shield-check', 'title': 'Tailored Solutions',
         'text': 'We provide customized vehicle conversions and accessories to suit your needs.'},
        {'icon': 'gear', 'title': 'Expert Support', 'text': 'Our team of experts will guide you and recommend the best options.'},
        {'icon': 'handshake', 'title': 'Trusted Quality',
         'text': 'Backed by Toyota approval, premium materials and world-class craftsmanship.'},
        {'icon': 'headset', 'title': 'After-Sales Care', 'text': 'Reliable after-sales support and service across East Africa.'},
    ],
    ('quotation', 'whychoose'): [
        {'icon': 'trophy', 'title': '20+ Years Experience',
         'text': 'Decades of expertise in safari vehicle conversions and automotive solutions.'},
        {'image': 'hal/brand-toyota.png', 'image_alt': 'Toyota', 'title': 'Toyota Approved',
         'text': 'Officially approved by Toyota for quality, safety and reliability.'},
        {'icon': 'factory', 'title': 'Built in Africa', 'text': 'Proudly designed and manufactured in Arusha, Tanzania.'},
        {'icon': 'shield', 'title': '3-Year Warranty', 'text': 'Enjoy peace of mind with our 3-Year / 100,000 KM warranty.'},
        {'icon': 'users', 'title': 'Nationwide Support', 'text': 'After-sales support and service network across East Africa.'},
    ],
    ('quotation', 'opt_country'): _options(_COUNTRIES),
    ('quotation', 'opt_interest'): _interests(('Safari Vehicle \nConversion', 'Brand New \nVehicle', 'Vehicle \nAccessories',
                                                'Something \nElse')),
    ('quotation', 'opt_extras'): _options([e % 'Custom Storage Drawers' if '%' in e else e for e in _EXTRAS] + ['Other']),
    ('quotation', 'opt_budget'): _options(_BUDGETS),
    ('quotation', 'opt_timeline'): _options(_TIMELINES),
    ('quotation', 'opt_source'): _options(_SOURCES),
})
FIELD_DEFAULTS['financing'].update({
    'fin_step1_title': 'Your Details',
    'fin_step1_text': 'Please provide your personal and company information.',
    'fin_step2_title': 'Vehicle Details',
    'fin_step2_text': 'Tell us what you would like us to build or supply.',
    'fin_step3_title': 'Requirements',
    'fin_step3_text': 'Budget, timing and anything else we should know before we price it.',
    'fin_step4_title': 'Review & Submit',
    'fin_step4_text': 'Check everything below, then send it to our team.',
    'fin_financing_title': 'Interested in Financing',
    'fin_financing_text': 'I would like to explore financing options for this purchase.',
    'fin_submit_label': 'Submit Request',
    'fin_success_title': FORM_TEXT_DEFAULTS['success_title'],
    'fin_success_text': FORM_TEXT_DEFAULTS['success_text'],
})
ITEM_DEFAULTS.update({
    ('financing', 'opt_country'): _options(_COUNTRIES, selected='Tanzania'),
    ('financing', 'opt_contact'): _options(('Phone', 'Email', 'WhatsApp'), selected='Email'),
    ('financing', 'opt_interest'): [dict(item, flag=i == 0) for i, item in enumerate(_interests(
        ('Safari Vehicle Conversion', 'Brand New \nVehicle', 'Vehicle Accessories', 'Something \nElse')))],
    ('financing', 'opt_seating'): _options(('5 Seater', '7 Seater', 'Open Game Viewer', 'Custom'), selected='7 Seater'),
    ('financing', 'opt_extras'): _options([e % 'Storage Drawers' if '%' in e else e for e in _EXTRAS]),
    ('financing', 'opt_budget'): _options(_BUDGETS),
    ('financing', 'opt_deposit'): _options(('Under 10%', '10 – 20%', '20 – 30%', '30 – 50%', 'Over 50%', 'Not sure yet')),
    ('financing', 'opt_term'): _options(('12 months', '24 months', '36 months', '48 months', '60 months')),
    ('financing', 'opt_timeline'): _options(_TIMELINES),
    ('financing', 'opt_source'): _options(_SOURCES),
})
FIELD_DEFAULTS['after_sales'].update({
    'as_success_title': FORM_TEXT_DEFAULTS['message_success_title'],
    'as_success_text': 'Our after-sales team will get back to you shortly.',
})
FIELD_DEFAULTS['contact'].update({
    'ct_hero_image': 'hal/hero-quotation.jpg',
    'ct_hero_title': 'Contact Us',
    'ct_hero_text': 'We are here to help you. Reach out to us for any inquiries, partnerships or support.',
    'ct_off_eyebrow': 'Where to Find Us',
    'ct_off_title': 'Our',
    'ct_off_title_accent': 'Offices',
    'ct_off_note': "Two workshops, one team. Walk in during working hours or call ahead and we'll have someone ready.",
    'ct_flag_head': 'Head Office',
    'ct_flag_branch': 'Branch',
    'ct_directions_label': 'Get Directions',
    'ct_dept_kicker': 'Straight Through',
    'ct_dept_title': 'Who to',
    'ct_dept_title_accent': 'Talk To',
    'ct_dept_text': 'Pick the team you need and skip the switchboard.',
    'ct_form_eyebrow': 'Send a Message',
    'ct_form_title': 'Leave a Message',
    'ct_form_text': 'Fill out the form below and our team will get back to you shortly.',
    'ct_form_btn_label': 'Send Message',
    'ct_success_title': FORM_TEXT_DEFAULTS['message_success_title'],
    'ct_success_text': FORM_TEXT_DEFAULTS['message_success_text'],
    'ct_next_eyebrow': 'After You Send',
    'ct_next_title': 'What Happens Next',
    'ct_assist_title': 'In a hurry?',
    'ct_assist_text': 'Call the workshop directly and skip the form.',
    'ct_map_eyebrow': 'Head Office',
    'ct_map_title': 'Njiro Industrial Area,\nArusha',
    'ct_map_text': '44 Hanspaul Road, Njiro Industrial Area, Arusha, Tanzania. Visitor parking is on site.',
    'ct_map_btn_label': 'Open in Maps',
})
ITEM_DEFAULTS.update({
    ('contact', 'departments'): [
        {'icon': 'truck', 'title': 'Sales & New Builds', 'text': 'Vehicle conversions, special projects and quotations.',
         'url': '/request-quotation', 'btn_label': 'Request a quotation'},
        {'icon': 'headset', 'title': 'After-Sales & Service',
         'text': 'Servicing schedules, warranty questions and technical help.',
         'url': '/after-sales-support', 'btn_label': 'After-sales support'},
        {'icon': 'puzzle', 'title': 'Parts & Accessories', 'text': 'Genuine parts, fitment checks and accessory orders.',
         'url': '/accessories', 'btn_label': 'Browse accessories'},
        {'icon': 'percent', 'title': 'Financing', 'text': 'Partner lenders, repayment terms and applications.',
         'url': '/financing', 'btn_label': 'Financing options'},
    ],
    ('contact', 'opt_country'): _options(_COUNTRIES),
    ('contact', 'subjects'): [{'title': t} for t in (
        'Safari Vehicle Conversion', 'Vehicle Accessories', 'Financing', 'After-Sales Support', 'Partnership', 'Other')],
    ('contact', 'nextsteps'): [
        {'title': 'We read it, a person not a bot', 'text': 'Your message is routed to the team that handles your subject.'},
        {'title': 'We come back with questions', 'text': 'Usually within one working day, by whichever channel you used.'},
        {'title': 'You get something concrete', 'text': 'A quotation, a fitment answer, a service slot or a lender introduction.'},
    ],
})

_WIZARD = lambda p: ['%s_step%d_%s' % (p, n, k) for n in (1, 2, 3, 4) for k in ('title', 'text')]
SECTIONS.update({
    'quotation.hero': {'page': 'quotation', 'name': 'Hero', 'toggle': None, 'items': [],
                       'fields': ['q_hero_image', 'q_hero_title', 'q_hero_text']},
    'quotation.panel': {'page': 'quotation', 'name': 'Why Ask Us', 'toggle': None, 'items': ['valueprops'],
                        'fields': ['q_why_eyebrow', 'q_why_title', 'q_why_text', 'q_assist_title', 'q_assist_text',
                                   'q_phone']},
    'quotation.wizard': {'page': 'quotation', 'name': 'Request Wizard', 'toggle': None,
                         'items': ['opt_country', 'opt_interest', 'opt_extras', 'opt_budget', 'opt_timeline',
                                   'opt_source'],
                         'fields': _WIZARD('q') + ['q_financing_title', 'q_financing_text', 'q_submit_label',
                                                   'q_success_title', 'q_success_text']},
    'quotation.whychoose': {'page': 'quotation', 'name': 'Why Choose Us', 'toggle': 'show_q_whychoose',
                            'items': ['whychoose'], 'fields': ['q_whychoose_title']},
    'financing.wizard': {'page': 'financing', 'name': 'Request Wizard', 'toggle': None,
                         'items': ['opt_country', 'opt_contact', 'opt_interest', 'opt_seating', 'opt_extras',
                                   'opt_budget', 'opt_deposit', 'opt_term', 'opt_timeline', 'opt_source'],
                         'fields': _WIZARD('fin') + ['fin_financing_title', 'fin_financing_text', 'fin_submit_label',
                                                     'fin_success_title', 'fin_success_text']},
    'contact.hero': {'page': 'contact', 'name': 'Hero', 'toggle': None, 'items': [],
                     'fields': ['ct_hero_image', 'ct_hero_title', 'ct_hero_text']},
    'contact.offices': {'page': 'contact', 'name': 'Our Offices', 'toggle': 'show_ct_offices', 'items': [],
                        'fields': ['ct_off_eyebrow', 'ct_off_title', 'ct_off_title_accent', 'ct_off_note',
                                   'ct_flag_head', 'ct_flag_branch', 'ct_directions_label']},
    'contact.departments': {'page': 'contact', 'name': 'Who to Talk To', 'toggle': 'show_ct_departments',
                            'items': ['departments'],
                            'fields': ['ct_dept_kicker', 'ct_dept_title', 'ct_dept_title_accent', 'ct_dept_text']},
    'contact.form': {'page': 'contact', 'name': 'Message Form', 'toggle': None,
                     'items': ['opt_country', 'subjects', 'nextsteps'],
                     'fields': ['ct_form_eyebrow', 'ct_form_title', 'ct_form_text', 'ct_form_btn_label',
                                'ct_success_title', 'ct_success_text', 'ct_next_eyebrow', 'ct_next_title',
                                'ct_assist_title', 'ct_assist_text']},
    'contact.map': {'page': 'contact', 'name': 'Map', 'toggle': 'show_ct_map', 'items': [],
                    'fields': ['ct_map_eyebrow', 'ct_map_title', 'ct_map_text', 'ct_map_btn_label']},
})
SECTIONS['after_sales.form']['fields'] += ['as_success_title', 'as_success_text']

# ---------------------------------------------------------------- D1: legal pages + page not found (404)
_LEGAL_BANNER = ['legal_hero_image', 'legal_title', 'legal_text']
FIELD_DEFAULTS['privacy'].update({
    'legal_hero_image': 'hal/hero-about.jpg',
    'legal_title': 'Privacy Policy',
    'legal_text': 'How we collect, use and protect your personal data.',
    'legal_body': '<p>This page is being prepared. For any question about your personal data, please contact '
                  'us.</p>',
})
FIELD_DEFAULTS['terms'].update({
    'legal_hero_image': 'hal/hero-quotation.jpg',
    'legal_title': 'Terms of Service',
    'legal_text': 'The terms that apply when you use this website and order from HAL.',
    'legal_body': '<p>This page is being prepared. For any question about our terms, please contact us.</p>',
})
FIELD_DEFAULTS['global'].update({
    'nf_hero_image': 'hal/hero-vehicles.jpg',
    'nf_hero_title': 'Page Not Found',
    'nf_hero_text': 'The page you are looking for has moved or no longer exists.',
    'nf_eyebrow': 'Error 404',
    'nf_title': 'We couldn’t find that page',
    'nf_text': 'It may have been moved, renamed or taken offline. Try one of the pages below, search our '
               'accessories, or tell us what you were looking for.',
    'nf_btn1_label': 'Back to Home',
    'nf_btn1_url': '/',
    'nf_btn2_label': 'Contact Us',
    'nf_btn2_url': '/contact-us',
    'nf_search_placeholder': 'Search accessories…',
    'nf_links_kicker': 'Popular Pages',
    'nf_links_title': 'Where would you like',
    'nf_links_title_accent': 'to go?',
})
ITEM_DEFAULTS.update({
    ('global', 'notfound'): [
        {'icon': 'truck', 'title': 'Our Vehicles', 'text': 'Safari conversions built in Arusha for African roads.',
         'url': '/vehicles', 'btn_label': 'View vehicles'},
        {'icon': 'puzzle', 'title': 'Accessories', 'text': '4x4 and safari accessories, ready to order online.',
         'url': '/accessories', 'btn_label': 'Shop accessories'},
        {'icon': 'percent', 'title': 'Financing', 'text': 'Partner lenders and repayment terms for your vehicle.',
         'url': '/financing', 'btn_label': 'Financing options'},
        {'icon': 'headset', 'title': 'After-Sales Support', 'text': 'Servicing, warranty and spare parts help.',
         'url': '/after-sales-support', 'btn_label': 'Get support'},
    ],
})
SECTIONS.update({
    'privacy.banner': {'page': 'privacy', 'name': 'Banner', 'toggle': None, 'items': [], 'fields': _LEGAL_BANNER},
    'terms.banner': {'page': 'terms', 'name': 'Banner', 'toggle': None, 'items': [], 'fields': _LEGAL_BANNER},
    'global.notfound': {'page': 'global', 'name': 'Page Not Found', 'toggle': None, 'items': ['notfound'],
                        'fields': ['nf_hero_image', 'nf_hero_title', 'nf_hero_text', 'nf_eyebrow', 'nf_title',
                                   'nf_text', 'nf_btn1_label', 'nf_btn1_url', 'nf_btn2_label', 'nf_btn2_url',
                                   'nf_search_placeholder', 'nf_links_kicker', 'nf_links_title',
                                   'nf_links_title_accent'],
                        'flags': ['show_nf_search', 'show_nf_links']},
})

# ---------------------------------------------------------------- D2: confirmation emails of the forms
# {name}, {form}, {website}, {company} are replaced when the email is sent (see crm.lead._hal_send_confirmation)
_ACK_SIGN = '<p>Kind regards,<br/>The HAL team</p>'
ACK_DEFAULTS = {
    'quotation': ('We received your quotation request',
                  '<p>Dear {name},</p><p>Thank you for your quotation request. Our sales team is preparing your '
                  'quotation and will contact you within one working day.</p><p>If anything is urgent, call us or '
                  'simply reply to this email.</p>'),
    'financing': ('We received your financing request',
                  '<p>Dear {name},</p><p>Thank you for your financing request. Our team will review it with our '
                  'partner institutions and contact you within two working days.</p><p>If you have a question in '
                  'the meantime, simply reply to this email.</p>'),
    'after_sales': ('We received your message',
                    '<p>Dear {name},</p><p>Thank you for your message. Our after-sales team will get back to you '
                    'shortly.</p><p>For a breakdown or anything urgent, please call us.</p>'),
    'contact': ('Thank you for contacting HAL',
                '<p>Dear {name},</p><p>Thank you for contacting Hanspaul Automechs. We have received your message '
                'and will get back to you shortly.</p>'),
}
for _key, (_subject, _body) in ACK_DEFAULTS.items():
    FIELD_DEFAULTS[_key].update({'form_ack_subject': _subject, 'form_ack_body': _body + _ACK_SIGN})
    SECTIONS[_key + '.ackmail'] = {'page': _key, 'name': 'Confirmation Email', 'toggle': None, 'items': [],
                                   'fields': ['form_ack_subject', 'form_ack_body'],
                                   'flags': ['form_ack_send', 'form_ack_answers']}

# ---------------------------------------------------------------- D3: website order alerts and escalation
# {order}, {customer}, {amount}, {website}, {hours} are replaced when the alert is sent (sale.order._hal_alert_words)
FIELD_DEFAULTS['global'].update({
    'ord_alert_subject': 'New website order {order} — {customer}, {amount}',
    'ord_alert_body': '<p>A new order has been placed on {website}. Please check it and click <b>Acknowledge</b> on '
                      'the order once someone takes care of it.</p>',
    'ord_esc_subject': 'Waiting for {hours} hours: website order {order} — {customer}',
    'ord_esc_body': '<p>Nobody has acknowledged this website order of {website} yet. Please take care of it and click '
                    '<b>Acknowledge</b> on the order.</p>',
})
SECTIONS['global.orders'] = {'page': 'global', 'name': 'Online Orders', 'toggle': None, 'items': [],
                             'fields': ['ord_alert_subject', 'ord_alert_body', 'ord_esc_subject', 'ord_esc_body']}

# ---------------------------------------------------------------- D4: structured data for Google (JSON-LD)
# schema.org type of the offices (LocalBusiness): https://schema.org/AutomotiveBusiness and its kinds
LD_BUSINESS_TYPES = [
    ('AutomotiveBusiness', 'Automotive business (AutomotiveBusiness)'),   # HAL builds, sells and services vehicles
    ('AutoDealer', 'Vehicle dealer (AutoDealer)'),
    ('AutoRepair', 'Vehicle repair workshop (AutoRepair)'),
    ('AutoPartsStore', 'Vehicle parts shop (AutoPartsStore)'),
    ('Store', 'Shop (Store)'),
]
FIELD_DEFAULTS['global'].update({
    'ld_business_type': 'AutomotiveBusiness',
    'ld_brand': 'HAL',
})
SECTIONS['global.google'] = {'page': 'global', 'name': 'Google (Structured Data)', 'toggle': None, 'items': [],
                             'fields': ['ld_business_type', 'ld_price_range', 'ld_brand'],
                             'flags': ['ld_organization', 'ld_local_business', 'ld_breadcrumbs', 'ld_products',
                                       'ld_vehicles']}

# ---------------------------------------------------------------- D5: showroom booking (/book-a-visit)
# Emails: {name}, {office}, {date}, {time}, {website}, {company} are replaced when they are sent (hal.booking)
FIELD_DEFAULTS['booking'].update({
    'bk_hero_image': 'hal/hero-home.jpg',
    'bk_hero_title': 'Book a Showroom Visit',
    'bk_hero_text': 'Come and see our safari vehicles and accessories. Choose the office, the day and the time that '
                    'suit you.',
    'bk_step1_title': 'Choose an Office',
    'bk_step1_text': 'Which showroom would you like to visit?',
    'bk_step2_title': 'Choose a Day',
    'bk_step2_text': 'The days with free visiting times.',
    'bk_step3_title': 'Choose a Time',
    'bk_step3_text': "Times are in the office's local time.",
    'bk_step4_title': 'Your Details',
    'bk_step4_text': 'So we can confirm your visit and prepare for it.',
    'bk_submit_label': 'Book My Visit',
    'bk_success_title': 'Your visit is booked',
    'bk_success_text': 'We have sent the confirmation to your email address, with a calendar file and a link to '
                       'cancel the visit if your plans change. See you soon!',
    'bk_empty_text': 'There is no free visiting time in the coming days. Please call us and we will find a time '
                     'with you.',
    'bk_side_eyebrow': 'Your Visit',
    'bk_side_title': 'Visit Summary',
    'bk_side_text': 'A product specialist welcomes you at the showroom, shows you the vehicles and accessories and '
                    'answers your questions.',
    'bk_contact_btn_label': 'Book a Showroom Visit',
    'bk_vehicle_btn_label': 'Book a Visit to See It',
    'bk_cancel_title': 'Cancel Your Visit',
    'bk_cancel_text': 'Your plans have changed? Cancel the visit below; the time becomes free for other visitors. '
                      'You can book a new visit at any time.',
    'bk_cancel_btn_label': 'Cancel My Visit',
    'bk_cancelled_text': 'Your visit is cancelled. Thank you for letting us know.',
    'form_ack_subject': 'Your showroom visit on {date} at {time}',
    'form_ack_body': '<p>Dear {name},</p><p>Thank you for booking a visit to our {office} showroom on <b>{date} at '
                     '{time}</b>. A member of our team will be ready to welcome you.</p><p>Add the visit to your '
                     'calendar with the attached file. If you have a question, simply reply to this email.</p>'
                     + _ACK_SIGN,
    'bk_reminder_hours': 24,
    'bk_reminder_subject': 'Reminder: your showroom visit on {date} at {time}',
    'bk_reminder_body': '<p>Dear {name},</p><p>This is a reminder of your visit to our {office} showroom on <b>{date} '
                        'at {time}</b>. We look forward to welcoming you.</p>' + _ACK_SIGN,
    # sent when the staff cancel a visit in the backend (the visitor who cancels online sees the cancel page)
    'bk_cancel_mail_subject': 'Your showroom visit on {date} at {time} is cancelled',
    'bk_cancel_mail_body': '<p>Dear {name},</p><p>Your visit to our {office} showroom on <b>{date} at {time}</b> has '
                           'been cancelled. We are sorry for the change of plans.</p><p>Please call us or simply reply '
                           'to this email and we will find a new time with you, or book a new visit on our '
                           'website.</p>' + _ACK_SIGN,
})
SECTIONS.update({
    'booking.hero': {'page': 'booking', 'name': 'Banner', 'toggle': None, 'items': [],
                     'fields': ['bk_hero_image', 'bk_hero_title', 'bk_hero_text']},
    'booking.steps': {'page': 'booking', 'name': 'Steps & Thank-you', 'toggle': None, 'items': [],
                      'fields': ['bk_step%d_%s' % (n, k) for n in (1, 2, 3, 4) for k in ('title', 'text')]
                      + ['bk_submit_label', 'bk_success_title', 'bk_success_text', 'bk_empty_text', 'bk_side_eyebrow',
                         'bk_side_title', 'bk_side_text', 'bk_contact_btn_label', 'bk_vehicle_btn_label']},
    'booking.cancel': {'page': 'booking', 'name': 'Cancel Page', 'toggle': None, 'items': [],
                       'fields': ['bk_cancel_title', 'bk_cancel_text', 'bk_cancel_btn_label', 'bk_cancelled_text']},
    'booking.ackmail': {'page': 'booking', 'name': 'Confirmation Email', 'toggle': None, 'items': [],
                        'fields': ['form_ack_subject', 'form_ack_body'], 'flags': ['form_ack_send']},
    'booking.reminder': {'page': 'booking', 'name': 'Reminder', 'toggle': None, 'items': [],
                         'fields': ['bk_reminder_hours', 'bk_reminder_subject', 'bk_reminder_body'],
                         'flags': ['bk_reminder_on']},
    'booking.cancelmail': {'page': 'booking', 'name': 'Cancellation Email', 'toggle': None, 'items': [],
                           'fields': ['bk_cancel_mail_subject', 'bk_cancel_mail_body'], 'flags': ['bk_cancel_mail_on']},
})


def field_default(page_key, field_name):
    return FIELD_DEFAULTS.get(page_key, {}).get(field_name)


def item_defaults(page_key, section):
    return ITEM_DEFAULTS.get((page_key, section), [])
