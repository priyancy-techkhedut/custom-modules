# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The demo site plans, drawn as aerial illustrations: soft gradients for the ground and the water, waves, palms
and trees with their shadows, roofs on the buildings, a compass. Drawn twice as large, then scaled down (smooth
edges). Pillow only; the units stand where the demo's layouts put them, so the drawing matches the map's shapes."""
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1600, 1000  # the layouts' pixels
S = 2  # drawn twice as large...
OUT = 1.2  # ...and kept at 1920 × 1200, the largest picture Odoo keeps (base.image_autoresize_max_px): sharp zoomed in


def _font(size, bold=False):
    """Lato (shipped with Odoo's web client), else Pillow's own."""
    try:
        from odoo.tools.misc import file_path
        name = 'Lato-Bol-webfont.ttf' if bold else 'Lato-Reg-webfont.ttf'
        return ImageFont.truetype(file_path(f'web/static/fonts/lato/{name}'), size * S)
    except (ImportError, OSError, FileNotFoundError, ValueError):
        try:
            return ImageFont.load_default(size=size * S)
        except TypeError:
            return ImageFont.load_default()


def _xy(points):
    return [(x * S, y * S) for x, y in points]


def _box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def _rgba(colour, alpha=255):
    colour = colour.lstrip('#')
    return tuple(int(colour[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def _vertical(size, top, bottom):
    """A vertical gradient, top to bottom."""
    mask = Image.linear_gradient('L').resize(size)
    return Image.composite(Image.new('RGBA', size, _rgba(bottom)), Image.new('RGBA', size, _rgba(top)), mask)


def _radial(size, inner, outer):
    """A radial gradient, inner at the centre."""
    mask = Image.radial_gradient('L').resize(size)
    return Image.composite(Image.new('RGBA', size, _rgba(outer)), Image.new('RGBA', size, _rgba(inner)), mask)


def _fill(base, shape, paint):
    """Paint `paint` (an image of the base's size) inside `shape` (a function drawing on a mask)."""
    mask = Image.new('L', base.size, 0)
    shape(ImageDraw.Draw(mask))
    base.paste(paint, (0, 0), mask)


def _smooth(points, steps=12):
    """A Catmull-Rom curve through the points (a creek, a shore, a path)."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for step in range(steps):
            t = step / steps
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t * t * t) for j in (0, 1)))
    out.append(points[-1])
    return out


def _speckles(draw, rnd, box, colours, count, size=(1, 3)):
    x0, y0, x1, y1 = box
    for _ in range(count):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        r = rnd.uniform(*size)
        draw.ellipse(_box(x - r, y - r, x + r, y + r), fill=rnd.choice(colours))


class _Plan:
    """A canvas in layers: the ground, the shadows (blurred once), the things on the ground, the words."""

    def __init__(self, ground, seed):
        # the ground in RGB: a translucent brush blends on it (on RGBA it would replace the pixels)
        self.ground = ground.convert('RGB')
        self.shadow = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        self.things = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        self.words = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        self.rnd = random.Random(seed)
        self.g = ImageDraw.Draw(self.ground, 'RGBA')
        self.s = ImageDraw.Draw(self.shadow, 'RGBA')
        self.t = ImageDraw.Draw(self.things, 'RGBA')
        self.w = ImageDraw.Draw(self.words, 'RGBA')

    # ------------------------------------------------------------------ things

    def building(self, x, y, w, h, roof=('#fbf7f0', '#ece2d2'), edge='#c8b596', radius=8, lift=7):
        """A roof seen from above: two slopes and a ridge, its shadow to the south-east."""
        self.s.rounded_rectangle(_box(x + lift * 0.6, y + lift, x + w + lift * 0.6, y + h + lift), radius=radius * S,
                                 fill=(18, 52, 59, 95))
        self.t.rounded_rectangle(_box(x, y, x + w, y + h), radius=radius * S, fill=roof[0], outline=edge, width=2 * S)
        # the lower slope, a shade darker
        if w >= h:
            self.t.rounded_rectangle(_box(x + 2, y + h / 2, x + w - 2, y + h - 2), radius=max(1, radius - 2) * S,
                                     fill=roof[1])
            self.t.line(_xy([(x + min(w, h) * 0.35, y + h / 2), (x + w - min(w, h) * 0.35, y + h / 2)]),
                        fill=_rgba(edge, 200), width=2 * S)
        else:
            self.t.rounded_rectangle(_box(x + w / 2, y + 2, x + w - 2, y + h - 2), radius=max(1, radius - 2) * S,
                                     fill=roof[1])
            self.t.line(_xy([(x + w / 2, y + w * 0.35), (x + w / 2, y + h - w * 0.35)]),
                        fill=_rgba(edge, 200), width=2 * S)

    def tent(self, x, y, w, h):
        """A canvas tent on its wooden deck: four slopes meeting at the top."""
        self.s.rectangle(_box(x + 5, y + 7, x + w + 5, y + h + 7), fill=(18, 52, 59, 80))
        self.t.rounded_rectangle(_box(x - 6, y - 6, x + w + 6, y + h + 6), radius=4 * S, fill='#c79a6b')
        for i in range(int(y - 4), int(y + h + 6), 7):
            self.t.line(_xy([(x - 6, i), (x + w + 6, i)]), fill=_rgba('#a77c52', 160), width=S)
        cx, cy = x + w / 2, y + h / 2
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        shades = ['#fbf6ea', '#efe5cf', '#e2d4b6', '#f4ecdb']
        for i in range(4):
            self.t.polygon(_xy([corners[i], corners[(i + 1) % 4], (cx, cy)]), fill=shades[i])
        self.t.polygon(_xy(corners), outline='#b8a27a', width=2 * S)

    def palm(self, x, y, r):
        """A palm from above: fronds around a crown, its shadow on the ground."""
        rnd = self.rnd
        turn = rnd.uniform(0, math.pi)
        fronds = 8
        for i in range(fronds):
            a = turn + i * 2 * math.pi / fronds + rnd.uniform(-0.15, 0.15)
            length = r * rnd.uniform(0.85, 1.1)
            self._frond(self.s, x + r * 0.55, y + r * 0.7, a, length, (18, 52, 59, 70))
        for i in range(fronds):
            a = turn + i * 2 * math.pi / fronds + rnd.uniform(-0.15, 0.15)
            length = r * rnd.uniform(0.85, 1.1)
            colour = rnd.choice(['#3f8f52', '#4ea35d', '#5bb267', '#378048'])
            self._frond(self.t, x, y, a, length, colour)
        self.t.ellipse(_box(x - r * 0.16, y - r * 0.16, x + r * 0.16, y + r * 0.16), fill='#7a5a36')

    @staticmethod
    def _frond(draw, x, y, a, length, colour):
        tip = (x + math.cos(a) * length, y + math.sin(a) * length)
        mid = (x + math.cos(a) * length * 0.5, y + math.sin(a) * length * 0.5)
        n = (-math.sin(a) * length * 0.16, math.cos(a) * length * 0.16)
        draw.polygon(_xy([(x, y), (mid[0] + n[0], mid[1] + n[1]), tip, (mid[0] - n[0], mid[1] - n[1])]), fill=colour)

    def tree(self, x, y, r, greens=('#2f6e3f', '#3f8a4e', '#57a463')):
        """A round crown, lit from the north-west, with its shadow."""
        self.s.ellipse(_box(x - r + r * 0.45, y - r + r * 0.6, x + r + r * 0.45, y + r + r * 0.6), fill=(18, 52, 59, 75))
        self.t.ellipse(_box(x - r, y - r, x + r, y + r), fill=greens[0])
        self.t.ellipse(_box(x - r * 0.85, y - r * 0.9, x + r * 0.7, y + r * 0.6), fill=greens[1])
        self.t.ellipse(_box(x - r * 0.6, y - r * 0.7, x + r * 0.2, y + r * 0.05), fill=_rgba(greens[2], 210))

    def flowers(self, x, y, r, count=14):
        for _ in range(count):
            a, d = self.rnd.uniform(0, 2 * math.pi), self.rnd.uniform(0, r)
            fx, fy = x + math.cos(a) * d, y + math.sin(a) * d
            colour = self.rnd.choice(['#ffce5c', '#ff8fa3', '#ffffff', '#f7a8ff', '#ffb35c'])
            self.t.ellipse(_box(fx - 2.4, fy - 2.4, fx + 2.4, fy + 2.4), fill=colour)

    def bush(self, x, y, r):
        for dx, dy in ((-0.6, 0.1), (0.5, 0.2), (0, -0.4)):
            self.tree(x + dx * r, y + dy * r, r * 0.65, greens=('#4f8f4d', '#64a85c', '#86c27a'))

    def lounger(self, x, y, angle=0):
        self.s.rounded_rectangle(_box(x + 2, y + 3, x + 12, y + 31), radius=3 * S, fill=(18, 52, 59, 70))
        self.t.rounded_rectangle(_box(x, y, x + 10, y + 28), radius=3 * S, fill='#ffffff', outline='#d9cdb8', width=S)
        self.t.rounded_rectangle(_box(x + 1, y + 1, x + 9, y + 9), radius=2 * S, fill='#f3ead9')

    def umbrella(self, x, y, r, colour='#ffce5c'):
        self.s.ellipse(_box(x - r + 5, y - r + 7, x + r + 5, y + r + 7), fill=(18, 52, 59, 70))
        self.t.ellipse(_box(x - r, y - r, x + r, y + r), fill=colour)
        for i in range(8):
            a = i * math.pi / 4
            self.t.line(_xy([(x, y), (x + math.cos(a) * r, y + math.sin(a) * r)]), fill=_rgba('#ffffff', 150), width=S)

    def compass(self, x, y, r=34, colour='#ffffff'):
        self.t.ellipse(_box(x - r, y - r, x + r, y + r), outline=_rgba(colour, 170), width=2 * S)
        self.t.polygon(_xy([(x, y - r * 0.9), (x + r * 0.22, y), (x, y + r * 0.15), (x - r * 0.22, y)]),
                       fill=_rgba(colour, 230))
        self.t.polygon(_xy([(x, y + r * 0.9), (x + r * 0.22, y), (x, y - r * 0.15), (x - r * 0.22, y)]),
                       fill=_rgba(colour, 110))
        self.label(x, y - r - 16, "N", 18, colour, bold=True, halo=None)

    # ------------------------------------------------------------------ words

    def label(self, x, y, text, size, colour, bold=True, halo=(255, 255, 255, 170), spacing=0, anchor='mm'):
        font = _font(size, bold)
        if spacing:
            text = (' ' * spacing).join(text)
        self.w.text((x * S, y * S), text, font=font, fill=colour, anchor=anchor,
                    stroke_width=(3 * S if halo else 0), stroke_fill=halo)

    # ------------------------------------------------------------------ the result

    def render(self):
        image = self.ground.convert('RGBA')
        image = Image.alpha_composite(image, self.shadow.filter(ImageFilter.GaussianBlur(5 * S)))
        image = Image.alpha_composite(image, self.things)
        image = Image.alpha_composite(image, self.words)
        return image.resize((int(W * OUT), int(H * OUT)), Image.LANCZOS).convert('RGB')


def beach_plan(places, lobby=(720, 250, 900, 380), pool=(760, 420, 900, 500), spa=(930, 260, 1040, 360)):
    """Azure Lagoon from above: the garden, the beach, the ocean, the lagoon and its jetty."""
    size = (W * S, H * S)
    ground = _vertical(size, '#d5ecc6', '#bfdeab')
    plan = _Plan(ground, seed=7)
    rnd = plan.rnd
    g = plan.g
    # the garden: patches of light, then grass
    for _ in range(14):
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, 480), rnd.uniform(80, 220)
        g.ellipse(_box(x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(255, 255, 255, 18))
    _speckles(g, rnd, (0, 0, W, 520), [(70, 130, 70, 60), (255, 255, 255, 50)], 2600)
    # the lagoon: turquoise, lighter in the middle, a reef around it, ripples
    _fill(plan.ground, lambda d: d.ellipse(_box(1050, -120, 1650, 520), fill=255),
          _place(size, _radial((600 * S, 640 * S), '#c9f2f2', '#5cc1d2'), (1050, -120)))
    g.ellipse(_box(1050, -120, 1650, 520), outline=(255, 255, 255, 120), width=6 * S)
    g.ellipse(_box(1062, -108, 1638, 508), outline=(255, 255, 255, 60), width=3 * S)
    for _ in range(9):  # coral heads under the water
        x, y, r = rnd.uniform(1110, 1580), rnd.uniform(-20, 440), rnd.uniform(10, 24)
        if (x - 1350) ** 2 / 280 ** 2 + (y - 200) ** 2 / 300 ** 2 < 0.9 and not 1200 < x < 1280:
            g.ellipse(_box(x - r, y - r * 0.7, x + r, y + r * 0.7), fill=(46, 150, 168, 70))
    for i in range(16):
        x, y = rnd.uniform(1120, 1600), rnd.uniform(-40, 460)
        g.arc(_box(x - 30, y - 8, x + 30, y + 8), 200, 340, fill=(255, 255, 255, 90), width=2 * S)
    # the sea: lighter by the shore, deeper offshore; waves
    _fill(plan.ground, lambda d: d.polygon(_xy([(0, 640), (W, 610), (W, H), (0, H)]), fill=255),
          _vertical(size, '#a6e1ee', '#4ba6cc'))
    for i in range(70):
        x, y = rnd.uniform(0, W), rnd.uniform(820, H)
        w = rnd.uniform(26, 70)
        g.arc(_box(x - w, y - 7, x + w, y + 7), 200, 340, fill=(255, 255, 255, rnd.randint(50, 110)), width=2 * S)
    # the beach: warm sand, wet sand by the water, foam
    beach = [(0, 500), (W, 470), (W, 760), (0, 790)]
    _fill(plan.ground, lambda d: d.polygon(_xy(beach), fill=255), _vertical(size, '#fbeed0', '#ecd3a0'))
    g.polygon(_xy([(0, 770), (W, 740), (W, 760), (0, 790)]), fill=(196, 160, 100, 70))
    _speckles(g, rnd, (0, 480, W, 780), [(176, 140, 82, 60), (255, 255, 255, 80)], 2200)
    for offset, alpha, width in ((0, 210, 5), (9, 120, 3), (18, 70, 2)):
        points = _smooth([(x, 790 - x * 30 / W + offset + 5 * math.sin(x / 41)) for x in range(-40, W + 80, 40)], 6)
        g.line(_xy(points), fill=(255, 255, 255, alpha), width=width * S, joint='curve')
    # the path: a sandy track with soft edges
    path = [(60, 430), (900, 430), (1000, 600)]
    g.line(_xy(path), fill=_rgba('#d8c49c'), width=26 * S, joint='curve')
    g.line(_xy(path), fill=_rgba('#f1e5c8'), width=18 * S, joint='curve')
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        steps = int(math.hypot(x1 - x0, y1 - y0) / 34)
        for i in range(steps):
            t = (i + 0.5) / steps
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            g.ellipse(_box(x - 4, y - 2.5, x + 4, y + 2.5), fill=(214, 196, 158, 160))
    # the jetty: planks over the lagoon, walkways to the bungalows
    plan.s.rectangle(_box(1238, 66, 1256, 526), fill=(18, 52, 59, 90))
    plan.t.rectangle(_box(1232, 60, 1248, 520), fill='#b98b5e')
    for y in range(62, 520, 7):
        plan.t.line(_xy([(1232, y), (1248, y)]), fill=_rgba('#8f6a45', 200), width=S)
    for place in places.values():
        x, y, w, h = place
        if x > 1100 and y < 500:  # an overwater bungalow: its walkway to the jetty
            left = x + w < 1240
            plan.t.rectangle(_box(x + w if left else 1248, y + h / 2 - 5, 1232 if left else x, y + h / 2 + 5), fill='#c89b6c')
    # the pool and its deck, loungers and umbrellas
    px0, py0, px1, py1 = pool
    plan.s.rounded_rectangle(_box(px0 - 22, py0 - 18, px1 + 30, py1 + 26), radius=18 * S, fill=(18, 52, 59, 60))
    plan.t.rounded_rectangle(_box(px0 - 28, py0 - 24, px1 + 28, py1 + 22), radius=18 * S, fill='#f6efe2',
                             outline='#e1d3b8', width=2 * S)
    water = _place(size, _radial(((px1 - px0) * S, (py1 - py0) * S), '#a9ecf8', '#2fa3d3'), (px0, py0))
    _fill(plan.things, lambda d: d.ellipse(_box(*pool), fill=255), water)
    plan.t.ellipse(_box(*pool), outline='#ffffff', width=3 * S)
    for i in range(7):
        x, y = rnd.uniform(px0 + 20, px1 - 20), rnd.uniform(py0 + 15, py1 - 15)
        plan.t.arc(_box(x - 14, y - 4, x + 14, y + 4), 190, 350, fill=(255, 255, 255, 140), width=S)
    for i in range(3):
        plan.lounger(px0 - 20 + i * 18, py1 - 4, 0)
    plan.umbrella(px1 + 12, py0 - 6, 13)
    # the lobby and the spa
    plan.building(*lobby[:2], lobby[2] - lobby[0], lobby[3] - lobby[1], roof=('#fbf3e4', '#eddcbd'), edge='#c4a77c',
                  radius=12, lift=10)
    plan.building(*spa[:2], spa[2] - spa[0], spa[3] - spa[1], roof=('#f6eef9', '#e5d6ee'), edge='#b79bc7',
                  radius=12, lift=9)
    # the units
    for x, y, w, h in places.values():
        on_water = x > 1100 and y < 500
        plan.building(x, y, w, h, roof=('#fffdf8', '#efe6d6') if not on_water else ('#fbf3e6', '#e8d6bb'),
                      edge='#c4b08e', radius=8, lift=8 if w > 90 else 6)
    # palms along the beach and in the garden; flowers by the lobby
    taken = [(x - 14, y - 14, x + w + 14, y + h + 14) for x, y, w, h in places.values()]
    taken += [(lobby[0] - 20, lobby[1] - 20, lobby[2] + 20, lobby[3] + 20), (spa[0] - 16, spa[1] - 16, spa[2] + 16, spa[3] + 16),
              (px0 - 40, py0 - 34, px1 + 40, py1 + 34), (40, 410, 920, 450), (880, 420, 1020, 610)]

    def free(x, y, r):
        return all(not (a - r < x < c + r and b - r < y < d + r) for a, b, c, d in taken) and \
            not (1040 < x < 1660 and (x - 1350) ** 2 / 300 ** 2 + (y - 200) ** 2 / 320 ** 2 < 1.05)

    for x, y in ((700, 240), (930, 236), (690, 400), (1060, 420)):  # flower beds by the lobby and the spa
        plan.flowers(x, y, 16)
    for _ in range(420):
        x, y = rnd.uniform(20, W - 20), rnd.uniform(30, 760)
        r = rnd.uniform(16, 30)
        if free(x, y, r):
            (plan.palm if y > 440 or rnd.random() < 0.55 else plan.bush)(x, y, r)
            taken.append((x - r, y - r, x + r, y + r))
    for i in range(4):
        plan.umbrella(240 + i * 160, 770, 10, colour=['#ffce5c', '#9fe3e8', '#ffffff', '#ffce5c'][i])
    # the words
    plan.label((lobby[0] + lobby[2]) / 2, lobby[1] - 16, "Lobby", 20, '#6b5434')
    plan.label((px0 + px1) / 2, py1 + 40, "Pool", 18, '#1d6f8f')
    plan.label((spa[0] + spa[2]) / 2, spa[1] - 16, "Spa", 20, '#6d4f7d')
    plan.label(1450, 40, "Lagoon", 30, (255, 255, 255, 235), halo=(43, 111, 138, 110), spacing=1)
    plan.label(70, 930, "INDIAN OCEAN", 30, (255, 255, 255, 220), halo=None, spacing=1, anchor='lm')
    plan.label(880, 700, "Beach", 26, '#9c7a3c')
    plan.label(330, 225, "Garden Wing", 20, '#2f6e3f')
    plan.compass(1520, 900, colour='#ffffff')
    return plan.render()


def forest_plan(places, lodge=(540, 300, 1010, 560)):
    """Cedar Ridge from above: the forest, a clearing for the camp, the lodge, the creek."""
    size = (W * S, H * S)
    plan = _Plan(_vertical(size, '#d4e8bd', '#bad79f'), seed=11)
    rnd = plan.rnd
    g = plan.g
    for _ in range(16):
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(90, 240)
        g.ellipse(_box(x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(255, 255, 255, 16))
    _speckles(g, rnd, (0, 0, W, H), [(70, 120, 60, 55), (255, 255, 255, 45)], 3200)
    # the creek: its banks, the water, the light on it
    creek = _smooth([(-20, 885), (250, 858), (500, 840), (760, 880), (1000, 900), (1300, 872), (W + 20, 860)])
    g.line(_xy(creek), fill=_rgba('#9fbf86'), width=86 * S, joint='curve')
    g.line(_xy(creek), fill=_rgba('#5fa6c6'), width=62 * S, joint='curve')
    g.line(_xy(creek), fill=_rgba('#8fcde4'), width=34 * S, joint='curve')
    for i in range(30):
        x = rnd.uniform(0, W)
        y = 870 + 20 * math.sin(x / 260) + rnd.uniform(-12, 12)
        g.arc(_box(x - 18, y - 4, x + 18, y + 4), 200, 340, fill=(255, 255, 255, 120), width=S)
    # the paths: gravel
    path = [(80, 600), (800, 600), (1500, 520)]
    for track in (path, _smooth([(470, 600), (455, 650), (470, 700)], 8)):  # and down to Creekside
        g.line(_xy(track), fill=_rgba('#cdbd9b'), width=26 * S, joint='curve')
    for track in (path, _smooth([(470, 600), (455, 650), (470, 700)], 8)):
        g.line(_xy(track), fill=_rgba('#ece2cb'), width=18 * S, joint='curve')
    _speckles(g, rnd, (80, 585, 1500, 615), [(190, 174, 140, 120)], 500, size=(1, 2))
    # the camp's clearing
    xs = [x for x, y, w, h in places.values() if x > 1080]
    if xs:
        g.ellipse(_box(1060, 160, 1600, 560), fill=(235, 226, 196, 150))
        plan.t.ellipse(_box(1335, 455, 1365, 485), fill='#9b8b75')
        plan.t.ellipse(_box(1341, 461, 1359, 479), fill='#f2a33a')
    # the lodge: a long roof, a deck, a chimney
    lx0, ly0, lx1, ly1 = lodge
    plan.t.rectangle(_box(lx0 + 40, ly1, lx1 - 40, ly1 + 26), fill='#c79a6b')
    for x in range(lx0 + 42, lx1 - 40, 9):
        plan.t.line(_xy([(x, ly1), (x, ly1 + 26)]), fill=_rgba('#a77c52', 170), width=S)
    plan.building(lx0, ly0, lx1 - lx0, ly1 - ly0, roof=('#e9dcc6', '#d8c6a7'), edge='#9f8763', radius=14, lift=12)
    plan.t.rectangle(_box(lx1 - 70, ly0 + 14, lx1 - 50, ly0 + 36), fill='#8a7458')
    # the units
    for x, y, w, h in places.values():
        if x > 1080:
            plan.tent(x, y, w, h)
        elif lx0 <= x <= lx1 and ly0 <= y <= ly1:
            plan.building(x, y, w, h, roof=('#f8f1e4', '#eadcc4'), edge='#b59c74', radius=6, lift=4)
        else:
            plan.building(x, y, w, h, roof=('#f2e1cc', '#dfc5a5'), edge='#a8865f', radius=8, lift=9)
    # the forest: a dense edge, groves between
    taken = [(x - 18, y - 18, x + w + 18, y + h + 18) for x, y, w, h in places.values()]
    taken += [(lx0 - 24, ly0 - 24, lx1 + 24, ly1 + 40), (60, 570, 1520, 630), (1060, 160, 1600, 560), (430, 600, 500, 720),
              (30, 30, 150, 150)]  # the compass
    for x, y in ((150, 700), (840, 700), (300, 540), (1040, 640)):
        plan.flowers(x, y, 20, count=18)

    def free(x, y, r):
        near_creek = abs(y - (870 + 20 * math.sin(x / 260))) < 46 + r
        return not near_creek and all(not (a - r < x < c + r and b - r < y < d + r) for a, b, c, d in taken)

    for _ in range(900):
        edge = rnd.random() < 0.6
        x = rnd.uniform(0, W)
        y = rnd.choice([rnd.uniform(-10, 200), rnd.uniform(900, 1010)]) if edge else rnd.uniform(0, H)
        r = rnd.uniform(22, 40)
        if free(x, y, r):
            plan.tree(x, y, r, greens=rnd.choice([('#2f6e3f', '#3f8a4e', '#57a463'), ('#2a6236', '#36794a', '#4e9a5d'),
                                                  ('#3b7a3a', '#4d9446', '#6db35f')]))
            taken.append((x - r * 0.7, y - r * 0.7, x + r * 0.7, y + r * 0.7))
    plan.label((lx0 + lx1) / 2, ly0 - 20, "Main Lodge", 24, '#5b4528')
    plan.label(1330, 190, "Forest Camp", 22, '#2f5228')
    plan.label(330, 690, "Creekside", 22, '#2f5228')
    plan.label(1180, 884, "Cedar Creek", 20, (255, 255, 255, 240), halo=(43, 111, 138, 140), spacing=1)
    plan.compass(90, 90, colour='#2f5228')
    return plan.render()


def _place(size, image, at):
    """`image` on a transparent canvas of `size`, its corner at `at` (plan pixels)."""
    canvas = Image.new('RGBA', size, (0, 0, 0, 0))
    canvas.paste(image, (int(at[0] * S), int(at[1] * S)))
    return canvas
