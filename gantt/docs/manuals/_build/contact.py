import sys, glob, os
from PIL import Image, ImageDraw
files = sorted(glob.glob(sys.argv[1] + '/*.png')); out = sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 3
tw = 640
thumbs = []
for f in files:
    im = Image.open(f).convert('RGB'); im.thumbnail((tw, 2000)); thumbs.append((os.path.basename(f), im))
for k in range(0, len(thumbs), cols * 2):
    page = thumbs[k:k + cols * 2]
    rows = [page[i:i + cols] for i in range(0, len(page), cols)]
    H = sum(max(im.height for _, im in r) + 24 for r in rows)
    sheet = Image.new('RGB', (cols * (tw + 10), H), 'white'); d = ImageDraw.Draw(sheet); y = 0
    for r in rows:
        x = 0
        for n, im in r:
            d.text((x + 4, y + 4), n, fill='red'); sheet.paste(im, (x, y + 20)); x += tw + 10
        y += max(im.height for _, im in r) + 24
    sheet.save(f'{out}-{k // (cols * 2)}.png')
    print(f'{out}-{k // (cols * 2)}.png')
