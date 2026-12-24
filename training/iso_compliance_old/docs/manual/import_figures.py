#!/usr/bin/env python3
"""Rebuild figures/ from the project screenshots, using figures/SOURCES.json.

Usage:
    python3 import_figures.py

SOURCES.json maps a figure id to the screenshot(s) it comes from:

    "FIG-07-01": "p6_demo_printers"                      one image, copied
    "FIG-17-03": "p6_label_shelf_tag + p6_label_shelf_tag_thermal (montage)"
                                                         several, placed side by side

Transparent label renders are flattened onto white so they sit on paper rather than
on a checkerboard. Add a figure by adding a line to SOURCES.json and re-running this.
"""
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
SCREENSHOTS = HERE.parent / 'screenshots'
FIGURES = HERE / 'figures'
SOURCES = FIGURES / 'SOURCES.json'

MONTAGE_HEIGHT = 340
MONTAGE_GAP = 18
MONTAGE_PAD = 14


def flatten(path):
    """Composite any transparency onto white."""
    image = Image.open(path)
    if image.mode in ('RGBA', 'LA'):
        canvas = Image.new('RGB', image.size, 'white')
        canvas.paste(image, mask=image.split()[-1])
        return canvas
    return image.convert('RGB')


def montage(paths, target, height=MONTAGE_HEIGHT):
    """Place several images in a row, all scaled to the same height."""
    images = []
    for path in paths:
        image = flatten(path)
        width = max(1, int(image.width * height / image.height))
        images.append(image.resize((width, height), Image.LANCZOS))
    total = sum(i.width for i in images) + MONTAGE_GAP * (len(images) - 1) + MONTAGE_PAD * 2
    sheet = Image.new('RGB', (total, height + MONTAGE_PAD * 2), 'white')
    offset = MONTAGE_PAD
    for image in images:
        sheet.paste(image, (offset, MONTAGE_PAD))
        offset += image.width + MONTAGE_GAP
    sheet.save(target)


def sources_of(spec):
    """The screenshot names in a SOURCES.json value."""
    spec = re.sub(r'\(.*?\)', '', spec)
    return [part.strip() for part in spec.split('+') if part.strip()]


def main():
    if not SOURCES.exists():
        sys.exit('No %s — nothing to import.' % SOURCES)
    mapping = json.loads(SOURCES.read_text(encoding='utf-8'))
    FIGURES.mkdir(exist_ok=True)

    written = missing = 0
    for figure_id, spec in sorted(mapping.items()):
        names = sources_of(spec)
        paths = [SCREENSHOTS / (name if name.endswith('.png') else name + '.png')
                 for name in names]
        absent = [p.name for p in paths if not p.exists()]
        if absent:
            print('  missing source for %s: %s' % (figure_id, ', '.join(absent)))
            missing += 1
            continue
        target = FIGURES / (figure_id + '.png')
        if len(paths) == 1:
            shutil.copy2(paths[0], target)
            flatten(target).save(target)
        else:
            montage(paths, target)
        written += 1

    # figures nothing maps to any more would otherwise linger and get embedded
    orphans = [f for f in FIGURES.glob('*.png') if f.stem not in mapping]
    for orphan in orphans:
        orphan.unlink()
        print('  removed orphan %s' % orphan.name)

    print('%d figures written, %d missing sources, %d orphans removed'
          % (written, missing, len(orphans)))


if __name__ == '__main__':
    main()
