#!/usr/bin/env python3
"""Number the figures of a manual and copy their screenshots next to it.

    python3 prep_figures.py manual.md SHOTS_DIR

- Chapters are the level-1 headings that start with a number ("# 7 Baselines") or with
  "Appendix X" ("# Appendix B Menu Map"). Figures are numbered per chapter: FIG-07-01, FIG-07-02...
- Every image line is rewritten to  ![Figure 7-1: <caption>](figures/FIG-07-01.png)
- The figure comment that follows the image may name a screenshot:
      <!-- fig: shot=core/gn_overview | nav=... | capture=... | data=... -->
  SHOTS_DIR/<shot>.png is copied to figures/FIG-07-01.png, with empty space at the bottom trimmed.
"""
import os
import re
import sys

from PIL import Image, ImageChops

md_path, shots = sys.argv[1], sys.argv[2]
base = os.path.dirname(os.path.abspath(md_path))
fig_dir = os.path.join(base, 'figures')
os.makedirs(fig_dir, exist_ok=True)

IMG = re.compile(r'^!\[(?:Figure[^:]*:\s*)*(.*?)\]\(([^)]*)\)\s*$')
FIG = re.compile(r'^<!--\s*fig:(.*)-->\s*$')
H1 = re.compile(r'^# (?:(\d+)|Appendix ([A-Z]))\b')


def trim(src, dst):
    """Copy a screenshot, cutting the empty space below the content (kept: 24 px, at least 300 px high)."""
    im = Image.open(src).convert('RGB')
    w, h = im.size
    bg = Image.new('RGB', (w, h), im.getpixel((w - 2, h - 2)))
    diff = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 12 else 0)
    box = diff.getbbox()
    bottom = h if not box else min(h, max(300, box[3] + 24))
    im.crop((0, 0, w, bottom)).save(dst, optimize=True)


lines = open(md_path, encoding='utf-8').read().split('\n')
chapter, seq, out, copied, missing = None, 0, [], 0, []
i = 0
while i < len(lines):
    line = lines[i]
    m = H1.match(line)
    if m:
        chapter = m.group(1) or m.group(2)
        seq = 0
    m = IMG.match(line)
    if m and chapter is not None:
        seq += 1
        cid = f'{int(chapter):02d}' if chapter.isdigit() else chapter
        label = f'{int(chapter)}-{seq}' if chapter.isdigit() else f'{chapter}-{seq}'
        fid = f'FIG-{cid}-{seq:02d}'
        out.append(f'![Figure {label}: {m.group(1).strip()}](figures/{fid}.png)')
        if i + 1 < len(lines) and FIG.match(lines[i + 1]):
            meta = dict(p.split('=', 1) for p in (s.strip() for s in FIG.match(lines[i + 1]).group(1).split('|')) if '=' in p)
            shot = meta.get('shot', '').strip()
            dst = os.path.join(fig_dir, fid + '.png')
            if shot and os.path.exists(os.path.join(shots, shot + '.png')):
                trim(os.path.join(shots, shot + '.png'), dst)
                copied += 1
            else:
                if os.path.exists(dst):
                    os.remove(dst)
                missing.append(fid)
        i += 1
        continue
    out.append(line)
    i += 1

open(md_path, 'w', encoding='utf-8').write('\n'.join(out))
print(f'{os.path.basename(md_path)}: {copied} screenshots, {len(missing)} placeholders {missing if missing else ""}')
