import sys, pymupdf
from PIL import Image
pdf, out, pages = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(',')]
d = pymupdf.open(pdf)
ims = []
for p in pages:
    pix = d[p - 1].get_pixmap(dpi=60)
    ims.append(Image.frombytes('RGB', (pix.width, pix.height), pix.samples))
w, h = ims[0].size
cols = 4
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w + (cols - 1) * 8, rows * h + (rows - 1) * 8), (120, 120, 120))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * (w + 8), (i // cols) * (h + 8)))
sheet.save(out)
print(out, sheet.size)
