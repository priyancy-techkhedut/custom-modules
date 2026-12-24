"""Page 1 of the exported PDFs as figures: the Gantt A3 print and the AI report."""
import glob
import sys

import pymupdf

shots = sys.argv[1]
for pattern, dst in (('core/_dl/*.pdf', 'core/gn_pdf_a3.png'), ('ai/_ai_report.pdf', 'ai/ai_report_pdf.png')):
    src = sorted(glob.glob(f'{shots}/{pattern}'))[-1]
    pymupdf.open(src)[0].get_pixmap(dpi=110).save(f'{shots}/{dst}')
    print(dst, 'from', src)
