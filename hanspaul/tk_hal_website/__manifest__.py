# -*- coding: utf-8 -*-
{
    'name': 'HAL - Hanspaul Automechs Website Theme',
    'summary': 'Custom website theme for Hanspaul Automechs Ltd (HAL) '
               'safari vehicle conversions & 4x4 accessories site.',
    'description': """
        HAL Website Theme
        ==================
        Integrates the HAL static website into Odoo 19's Website module.
        """,
    'version': '19.0.1.0.0',
    'category': 'Website',
    'author': 'HAL Odoo Integration',
    'license': 'LGPL-3',
    'depends': ['base', 'website', 'web','website_sale', 'sale_management', 'product',
                'stock', 'website_blog', 'website_sale_wishlist', 'website_sale_comparison'],
    'data': [
        'security/ir.model.access.csv',
        'security/hal_multi_company_rules.xml',
        'views/backend/hal_vehicles_views.xml',
        'views/backend/vehicle_type_views.xml',
        'views/backend/vehicle_specification_template.xml',
        'views/backend/accessories_specification_template.xml',
        'views/backend/accessories_category_views.xml',
        'views/backend/product_template_views.xml',
        'views/backend/hal_configuration.xml',
        'views/backend/menus.xml',
        'views/website_templates.xml',
        'views/pages/home.xml',
        'views/pages/about.xml',
        'views/pages/vehicles.xml',
        'views/pages/vehicle_details.xml',
        'views/pages/accessories.xml',
        'views/pages/shop.xml',
        'views/pages/accessory_details.xml',
        'views/pages/financing.xml',
        'views/pages/after_sales_support.xml',
        'views/pages/request_quotation.xml',
        'views/pages/contact.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'tk_hal_website/static/src/js/css_loader.js',
            'tk_hal_website/static/src/js/script.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
