# -*- coding: utf-8 -*-
# Copyright 2024-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.

from odoo import http
from odoo.http import request
from odoo.addons.website.controllers.main import Website


class GPSCameraController(Website):
    """GPS Camera website controller – main pages"""

    @http.route('/', type='http', auth="public", website=True)
    def index(self, **kw):
        return request.render("tk_gps_map_camera_website.gps_home")

    @http.route('/privacy-policy', type='http', auth="public", website=True)
    def privacy_policy(self, **kw):
        return request.render("tk_gps_map_camera_website.gps_privacy_policy")

    @http.route('/terms-conditions', type='http', auth="public", website=True)
    def terms_conditions(self, **kw):
        return request.render("tk_gps_map_camera_website.gps_terms_conditions")

    @http.route('/gdpr-policy', type='http', auth="public", website=True)
    def gdpr_policy(self, **kw):
        return request.render("tk_gps_map_camera_website.gps_gdpr")

    @http.route('/cookie-policy', type='http', auth="public", website=True)
    def cookie_policy(self, **kw):
        return request.render("tk_gps_map_camera_website.gps_cookie_policy")


class AppAdsController(http.Controller):

    @http.route(
        '/app-ads.txt', type='http',
        auth='public', csrf=False, website=True)
    def app_ads_txt(self, **kwargs):
        """Generate App Ads txt file from company field"""
        content = request.env.company.app_ads_description or ''
        return request.make_response(
            content,
            headers=[('Content-Type', 'text/plain; charset=utf-8')]
        )


class RobotsTxtController(http.Controller):

    @http.route(
        '/robots.txt', type='http', auth="public", website=True, sitemap=False
    )
    def robots_txt(self):
        """Robots txt file generated from company field"""
        content = request.env.company.robots_description or ''
        return request.make_response(
            content,
            headers=[('Content-Type', 'text/plain; charset=utf-8')]
        )


class SitemapController(http.Controller):

    @http.route('/sitemap.xml', type='http', auth='public', csrf=False, website=True)
    def sitemap_xml(self, **kwargs):
        base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')

        xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
            <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
                <url>
                    <loc>{base_url}</loc>
                    <changefreq>daily</changefreq>
                    <priority>1.0</priority>
                </url>
                <url>
                    <loc>{base_url}/privacy-policy</loc>
                    <changefreq>monthly</changefreq>
                    <priority>0.5</priority>
                </url>
                <url>
                    <loc>{base_url}/terms-conditions</loc>
                    <changefreq>monthly</changefreq>
                    <priority>0.5</priority>
                </url>
                <url>
                    <loc>{base_url}/gdpr-policy</loc>
                    <changefreq>monthly</changefreq>
                    <priority>0.5</priority>
                </url>
                <url>
                    <loc>{base_url}/cookie-policy</loc>
                    <changefreq>monthly</changefreq>
                    <priority>0.5</priority>
                </url>
            </urlset>"""

        return request.make_response(
            xml_content,
            headers=[('Content-Type', 'application/xml; charset=utf-8')]
        )
