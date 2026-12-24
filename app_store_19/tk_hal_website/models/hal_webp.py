import io
import logging

from PIL import Image, WebPImagePlugin  # noqa: F401  (registers the WebP encoder)
from psycopg2 import IntegrityError

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.image import image_fix_orientation

_logger = logging.getLogger(__name__)

# Odoo initialises only a few Pillow plugins and never decodes WebP server side
# (odoo.tools.image). Keep it that way: the WebP plugin is used to *encode* only,
# its decoder is removed again so uploaded WebP files are never opened.
Image.OPEN.pop('WEBP', None)
if 'WEBP' in Image.ID:
    Image.ID.remove('WEBP')

PARAM_PREFIX = 'tk_hal_website.webp_'
DEFAULTS = {'enabled': True, 'quality': 80, 'max_width': 1920}


def to_webp(data, width=0, quality=80, max_width=1920):
    """WebP version of a JPEG / PNG image, or None when it must stay as it is.

    * SVG, GIF (animation), animated PNG, WebP and other formats are left alone;
    * JPEG -> lossy WebP (quality), PNG -> lossless WebP (logos, transparency);
    * never upscaled; resized to `width` (and never above `max_width`);
    * at full size, kept only when smaller than the original.
    """
    if not data or data[:1] == b'<' or (data[:4] == b'RIFF' and data[8:12] == b'WEBP'):
        return None
    try:
        image = Image.open(io.BytesIO(data))
        fmt = (image.format or '').upper()
        if fmt not in ('JPEG', 'PNG') or getattr(image, 'is_animated', False):
            return None
        image = image_fix_orientation(image)
        target = min(w for w in (width, max_width, image.width) if w)
        resized = target < image.width
        if resized:
            image = image.resize((target, max(1, round(image.height * target / image.width))), Image.LANCZOS)
        out = io.BytesIO()
        if fmt == 'PNG':
            if image.mode not in ('RGB', 'RGBA', 'L', 'LA'):
                image = image.convert('RGBA')
            image.save(out, 'WEBP', lossless=True, method=6)
        else:
            if image.mode != 'RGB':
                image = image.convert('RGB')
            image.save(out, 'WEBP', quality=int(quality), method=4)
        webp = out.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        _logger.warning('HAL WebP: conversion skipped (%s)', error)
        return None
    if not resized and len(webp) >= len(data):
        return None
    return webp


class HalWebpCache(models.Model):
    """Generated WebP versions of the images shown by the HAL website."""
    _name = 'hal.webp.cache'
    _description = 'HAL WebP Image Cache'
    _order = 'write_date desc, id desc'

    source = fields.Char(required=True, readonly=True, index=True,
                         help='model,id,field of the image, or static:<path> for a default image.')
    width = fields.Integer(readonly=True, help='0 = full size')
    checksum = fields.Char(readonly=True, help='Checksum of the source image the WebP was made from.')
    params = fields.Char(readonly=True, help='Engine settings the WebP was made with.')
    skipped = fields.Boolean(readonly=True, help='WebP not worth it (larger, or unsupported format): the original is served.')
    source_size = fields.Integer(readonly=True)
    webp_size = fields.Integer(readonly=True)
    # the attachment is linked with res_model/res_id: Odoo deletes it with the cache entry
    attachment_id = fields.Many2one('ir.attachment', readonly=True, ondelete='set null')

    _source_width_uniq = models.Constraint('unique (source, width)', 'One WebP per image and width.')

    @api.model
    def _hal_settings(self):
        get = self.env['ir.config_parameter'].sudo().get_param
        enabled = get(PARAM_PREFIX + 'enabled', '1') not in ('0', 'False', 'false', '')
        quality = int(get(PARAM_PREFIX + 'quality', DEFAULTS['quality']) or DEFAULTS['quality'])
        max_width = int(get(PARAM_PREFIX + 'max_width', DEFAULTS['max_width']) or DEFAULTS['max_width'])
        return {
            'enabled': enabled,
            'quality': min(100, max(30, quality)),
            'max_width': min(3840, max(320, max_width)),
        }

    @api.model
    def _hal_webp(self, source, width, checksum, loader):
        """WebP bytes for `source` at `width` (generated once, then cached), or None.

        `loader()` returns the original bytes; it is only called when the cache
        is missing or stale (image changed, settings changed).
        """
        settings = self._hal_settings()
        if not settings['enabled']:
            return None
        params = 'q%(quality)s-w%(max_width)s' % settings
        Cache = self.sudo()
        entry = Cache.search([('source', '=', source), ('width', '=', width)], limit=1)
        if entry and entry.checksum == checksum and entry.params == params:
            return None if entry.skipped or not entry.attachment_id else entry.attachment_id.raw

        data = loader()
        webp = to_webp(data, width, settings['quality'], settings['max_width'])
        vals = {
            'source': source, 'width': width, 'checksum': checksum, 'params': params,
            'skipped': not webp, 'source_size': len(data or b''), 'webp_size': len(webp or b''),
        }
        try:
            with self.env.cr.savepoint():
                old_attachment = entry.attachment_id
                if entry:
                    entry.write(vals)
                else:
                    entry = Cache.create(vals)
                if webp:
                    entry.attachment_id = self.env['ir.attachment'].sudo().create({
                        'name': '%s-%s.webp' % (source.replace(',', '-').replace('/', '-'), width),
                        'raw': webp,
                        'mimetype': 'image/webp',
                        'res_model': self._name,
                        'res_id': entry.id,
                    })
                else:
                    entry.attachment_id = False
                old_attachment.unlink()
        except IntegrityError:
            # generated at the same moment by another request: its entry wins
            _logger.info('HAL WebP: concurrent generation of %s', source)
        return webp

    @api.model
    def _hal_gc(self):
        """Cron: drop cached WebP of images that no longer exist or changed."""
        Attachment = self.env['ir.attachment'].sudo()
        stale = self.browse()
        for entry in self.sudo().search([('source', 'not like', 'static:%')]):
            model, _sep, rest = entry.source.partition(',')
            res_id, _sep, field = rest.partition(',')
            if model not in self.env or not res_id.isdigit():
                stale |= entry
                continue
            current = Attachment.search([('res_model', '=', model), ('res_id', '=', int(res_id)),
                                         ('res_field', '=', field)], limit=1)
            if not current or current.checksum != entry.checksum:
                stale |= entry
        stale.unlink()
        return True


class HalWebpConfig(models.TransientModel):
    """HAL Website > Configuration > WebP Image Engine."""
    _name = 'hal.webp.config'
    _description = 'HAL WebP Image Engine Settings'

    enabled = fields.Boolean(string='Serve WebP images', default=lambda self: self.env['hal.webp.cache']._hal_settings()['enabled'])
    quality = fields.Integer(string='Photo quality', default=lambda self: self.env['hal.webp.cache']._hal_settings()['quality'],
                             help='Lossy WebP quality for photos (30-100). Logos and PNG images are always lossless.')
    max_width = fields.Integer(string='Maximum width (px)', default=lambda self: self.env['hal.webp.cache']._hal_settings()['max_width'],
                               help='Images are never served wider than this (320-3840).')
    cache_count = fields.Integer(string='Cached images', compute='_compute_stats')
    source_total = fields.Float(string='Original size (MB)', compute='_compute_stats', digits=(12, 2))
    webp_total = fields.Float(string='WebP size (MB)', compute='_compute_stats', digits=(12, 2))
    saved_percent = fields.Float(string='Saved (%)', compute='_compute_stats', digits=(5, 1))

    def _compute_display_name(self):
        for config in self:
            config.display_name = _('WebP Image Engine')

    @api.depends('enabled')
    def _compute_stats(self):
        entries = self.env['hal.webp.cache'].sudo().search([('skipped', '=', False)])
        source = sum(entries.mapped('source_size'))
        webp = sum(entries.mapped('webp_size'))
        for config in self:
            config.cache_count = len(entries)
            config.source_total = source / 1048576
            config.webp_total = webp / 1048576
            config.saved_percent = (100.0 * (source - webp) / source) if source else 0.0

    @api.constrains('quality', 'max_width')
    def _check_values(self):
        for config in self:
            if not 30 <= config.quality <= 100:
                raise ValidationError(_('The photo quality must be between 30 and 100.'))
            if not 320 <= config.max_width <= 3840:
                raise ValidationError(_('The maximum width must be between 320 and 3840 pixels.'))

    def action_save(self):
        self.ensure_one()
        set_param = self.env['ir.config_parameter'].sudo().set_param
        set_param(PARAM_PREFIX + 'enabled', '1' if self.enabled else '0')
        set_param(PARAM_PREFIX + 'quality', str(self.quality))
        set_param(PARAM_PREFIX + 'max_width', str(self.max_width))
        return self._reopen()

    def action_clear_cache(self):
        self.env['hal.webp.cache'].sudo().search([]).unlink()
        return self._reopen()

    def _reopen(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'view_mode': 'form',
            'target': 'current',
            'name': _('WebP Image Engine'),
        }
