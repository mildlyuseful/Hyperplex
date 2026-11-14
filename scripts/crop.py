"""Render part of a plotted sheet to PNG.  .build/venv/Scripts/python crop.py <svg> <out.png> x0 y0 x1 y1 [zoom]  (mm)"""
import sys
import fitz
svg, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = (float(v) for v in sys.argv[3:7])
zoom = float(sys.argv[7]) if len(sys.argv) > 7 else 4
doc = fitz.open(svg)
page = doc[0]
k = page.rect.width / {'A2': 594.0, 'A3': 420.0, 'A4': 297.0}[sys.argv[8] if len(sys.argv) > 8 else ('A2' if page.rect.width / page.rect.height < 1.45 and page.rect.width > 1500 else 'A3')]
clip = fitz.Rect(x0 * k, y0 * k, x1 * k, y1 * k)
pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, alpha=False)
pix.save(out)
print(out, pix.width, pix.height, 'page', page.rect.width, page.rect.height)
