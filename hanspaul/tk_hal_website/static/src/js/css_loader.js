/** @odoo-module **/

import {AssetsLoadingError, loadCSS, loadJS} from '@web/core/assets';

const CSS_FILES = [

    '/tk_hal_website/static/src/css/font_awesome_all.css',
    '/tk_hal_website/static/src/css/flaticon.css',
    '/tk_hal_website/static/src/css/icomoon.css',
    '/tk_hal_website/static/src/css/bootstrap.css',
    '/tk_hal_website/static/src/css/owl.css',
    '/tk_hal_website/static/src/css/jquery.fancybox.min.css',
    '/tk_hal_website/static/src/css/animate.css',
    '/tk_hal_website/static/src/css/jquery_ui.css',
    '/tk_hal_website/static/src/css/global.css',
    '/tk_hal_website/static/src/css/elpath.css',
    '/tk_hal_website/static/src/css/nice_select.css',

    // Element CSS
    '/tk_hal_website/static/src/css/element_css/add.css',
    '/tk_hal_website/static/src/css/element_css/banner.css',
    '/tk_hal_website/static/src/css/element_css/blog.css',
    '/tk_hal_website/static/src/css/element_css/blog_details.css',
    '/tk_hal_website/static/src/css/element_css/blog_sidebar.css',
    '/tk_hal_website/static/src/css/element_css/brand.css',
    '/tk_hal_website/static/src/css/element_css/cart_section.css',
    '/tk_hal_website/static/src/css/element_css/categories.css',
    '/tk_hal_website/static/src/css/element_css/check_box.css',
    '/tk_hal_website/static/src/css/element_css/check_out.css',
    '/tk_hal_website/static/src/css/element_css/clients_one.css',
    '/tk_hal_website/static/src/css/element_css/contact.css',
    '/tk_hal_website/static/src/css/element_css/cta_section.css',
    '/tk_hal_website/static/src/css/element_css/feature_block_one.css',
    '/tk_hal_website/static/src/css/element_css/feature_block_two.css',
    '/tk_hal_website/static/src/css/element_css/footer_bottom_one.css',
    '/tk_hal_website/static/src/css/element_css/header_lower.css',
    '/tk_hal_website/static/src/css/element_css/header_top.css',
    '/tk_hal_website/static/src/css/element_css/header_upper.css',
    '/tk_hal_website/static/src/css/element_css/instagram.css',
    '/tk_hal_website/static/src/css/element_css/main_footer_one.css',
    '/tk_hal_website/static/src/css/element_css/main_header.css',
    '/tk_hal_website/static/src/css/element_css/menu.css',
    '/tk_hal_website/static/src/css/element_css/mobile_menu.css',
    '/tk_hal_website/static/src/css/element_css/news_block_one.css',
    '/tk_hal_website/static/src/css/element_css/newsletter_one.css',
    '/tk_hal_website/static/src/css/element_css/owl_nav_one.css',
    '/tk_hal_website/static/src/css/element_css/page_title.css',
    '/tk_hal_website/static/src/css/element_css/pagination.css',
    '/tk_hal_website/static/src/css/element_css/product_block_one.css',
    '/tk_hal_website/static/src/css/element_css/scroll_to_top.css',
    '/tk_hal_website/static/src/css/element_css/search_popup.css',
    '/tk_hal_website/static/src/css/element_css/shop_section.css',
    '/tk_hal_website/static/src/css/element_css/dot_style_one.css',
    '/tk_hal_website/static/src/css/element_css/bootsrap_tuchpin.css',
    '/tk_hal_website/static/src/css/element_css/menu_sidebar.css',
    '/tk_hal_website/static/src/css/element_css/shop_block_one.css',
    '/tk_hal_website/static/src/css/element_css/shop_details.css',
    '/tk_hal_website/static/src/css/element_css/tab_btn_style_one.css',
    '/tk_hal_website/static/src/css/element_css/time-travel.css',
    '/tk_hal_website/static/src/css/element_css/week_sale.css',
    '/tk_hal_website/static/src/css/element_css/xs_sidebar.css',


    // Main CSS
    '/tk_hal_website/static/src/css/hover.css',
    '/tk_hal_website/static/src/css/progresscircle.css',
    '/tk_hal_website/static/src/css/custom_animate.css',
    '/tk_hal_website/static/src/css/style.css',
    '/tk_hal_website/static/src/css/responsive.css',

    '/tk_hal_website/static/src/css/hal.css',
    '/tk_hal_website/static/src/css/custom.css',
];


async function loadThemeCSS() {
    try {

        await Promise.all(CSS_FILES.map((cssFile) => loadCSS(cssFile)));

        console.log('HAL theme CSS loaded successfully.');
    } catch (error) {
        if (error instanceof AssetsLoadingError) {
            console.error('HAL CSS asset loading failed:', error);
        } else {
            console.error('Unexpected HAL CSS error:', error);
        }
    }
}


export const themeCSSReady = loadThemeCSS();
