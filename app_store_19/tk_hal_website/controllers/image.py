import hashlib
import os

from werkzeug.exceptions import NotFound

from odoo import fields, http
from odoo.exceptions import AccessError, MissingError, UserError
from odoo.http import Stream, request
from odoo.tools import file_path

from odoo.addons.tk_hal_website.models.website import STATIC_IMAGE_RE

# Models whose image fields the WebP engine may serve (always with the normal
# access rights / record rules of the visitor, see ir.binary._find_record).
IMAGE_MODELS = {
    'hal.page', 'hal.section.item', 'hal.logo', 'hal.hero.slide', 'hal.special.project', 'hal.vehicle',
    'hal.vehicle.image',
    'product.template', 'product.product', 'product.image', 'product.public.category',
    'website',
}
STATIC_ROOT = 'tk_hal_website/static/src/images/'
LONG_CACHE = 'max-age=31536000, immutable'
# a requested width is rounded up to one of these (at most ~10 cached sizes per picture, whatever is asked)
WIDTH_STEPS = (160, 320, 480, 640, 800, 1024, 1280, 1600, 1920, 2560, 3840)


def _snap_width(width, max_width):
    """0 (the stored size) or the smallest step at least `width`, never above `max_width`."""
    if width <= 0:
        return 0
    return min(next((step for step in WIDTH_STEPS if step >= width), max_width), max_width)


def _wants_webp():
    return 'image/webp' in (request.httprequest.headers.get('Accept') or '')


def _webp_response(webp, public, immutable):
    headers = [
        ('Content-Type', 'image/webp'),
        ('Content-Length', str(len(webp))),
        ('Cache-Control', '%s, %s' % ('public' if public else 'private', LONG_CACHE if immutable else 'max-age=86400')),
        ('Vary', 'Accept'),
        ('X-Content-Type-Options', 'nosniff'),
    ]
    return request.make_response(webp if request.httprequest.method != 'HEAD' else b'', headers=headers)


class HalImageController(http.Controller):

    @http.route('/hal/img/<string:model>/<int:record_id>/<string:field>/<int:width>/<string:unique>',
                type='http', auth='public', methods=['GET', 'HEAD'], save_session=False)
    def hal_image(self, model, record_id, field, width=0, unique=None, **kw):
        if model not in IMAGE_MODELS or model not in request.env:
            raise NotFound()
        if not isinstance(request.env[model]._fields.get(field), fields.Image):
            raise NotFound()
        try:
            record = request.env['ir.binary']._find_record(res_model=model, res_id=record_id, field=field)
        except (MissingError, AccessError, UserError):
            raise NotFound()
        if not record[field]:
            raise NotFound()
        cache = request.env['hal.webp.cache']
        width = _snap_width(int(width), cache._hal_settings()['max_width'])
        # the content may be cached by shared proxies only when anyone may see it
        public = request.env.user._is_public()

        if _wants_webp():
            attachment = request.env['ir.attachment'].sudo().search([
                ('res_model', '=', model), ('res_id', '=', record.id), ('res_field', '=', field)], limit=1)
            checksum = attachment.checksum or hashlib.sha1(record.sudo()[field]).hexdigest()
            webp = cache._hal_webp('%s,%s,%s' % (model, record.id, field), width, checksum,
                                   lambda: attachment.raw if attachment else b'')
            if webp:
                return _webp_response(webp, public, bool(unique))

        # width 0 = the stored image as is, only capped like the WebP path (Odoo would
        # otherwise guess 1024 px for every field named "image")
        stream = request.env['ir.binary']._get_image_stream_from(
            record, field, width=width or cache._hal_settings()['max_width'])
        stream.public = public
        response = stream.get_response(immutable=bool(unique))
        response.headers['Vary'] = 'Accept'
        return response

    @http.route('/hal/img/static/<path:path>', type='http', auth='public', methods=['GET', 'HEAD'],
                save_session=False)
    def hal_static_image(self, path, w=0, v=None, **kw):
        """Default images of the module (the static template's pictures)."""
        if not STATIC_IMAGE_RE.match(path) or '..' in path:
            raise NotFound()
        try:
            full = file_path(STATIC_ROOT + path, filter_ext=('.jpg', '.jpeg', '.png'))
        except (FileNotFoundError, ValueError):
            raise NotFound()
        try:
            width = int(w or 0)
        except ValueError:
            width = 0
        cache = request.env['hal.webp.cache']
        width = _snap_width(width, cache._hal_settings()['max_width'])
        if _wants_webp():
            stat = os.stat(full)
            checksum = '%s-%s' % (int(stat.st_mtime), stat.st_size)

            def load():
                with open(full, 'rb') as fh:
                    return fh.read()
            webp = cache._hal_webp('static:%s' % path, width, checksum, load)
            if webp:
                return _webp_response(webp, True, bool(v))
        response = Stream.from_path(STATIC_ROOT + path, filter_ext=('.jpg', '.jpeg', '.png'), public=True) \
            .get_response(immutable=bool(v))
        response.headers['Vary'] = 'Accept'
        return response
