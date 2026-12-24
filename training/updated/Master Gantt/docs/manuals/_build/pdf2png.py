import sys, pymupdf
pdf, outprefix = sys.argv[1], sys.argv[2]
pages = sys.argv[3] if len(sys.argv) > 3 else None
doc = pymupdf.open(pdf)
sel = range(len(doc)) if not pages else [int(p) - 1 for p in pages.split(',')]
print('pages', len(doc))
for i in sel:
    doc[i].get_pixmap(dpi=70).save(f'{outprefix}-{i+1:02d}.png')
