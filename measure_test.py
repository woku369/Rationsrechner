"""Misst Hoehe aller Story-Elemente in export_erhebungsblatt_pdf."""
from reportlab.lib.units import mm, cm
from reportlab.lib.pagesizes import A4
from reportlab.platypus import PageBreak, Spacer, Table, Paragraph, HRFlowable
import inspect, sys

# --- Patch showPage counter ---
from reportlab.pdfgen import canvas as _c
pages = []
orig_sp = _c.Canvas.showPage
def _sp(self): pages.append(1); orig_sp(self)
_c.Canvas.showPage = _sp

# Import the function to get the story
import export_module as em

# We'll intercept doc.build to grab the story
orig_build = None
captured_story = []

import reportlab.platypus as _plat
_orig_build = _plat.SimpleDocTemplate.build
def _fake_build(self, flowables, *a, **kw):
    captured_story.extend(flowables)
    return _orig_build(self, flowables, *a, **kw)
_plat.SimpleDocTemplate.build = _fake_build

em.export_erhebungsblatt_pdf(r'C:\Users\wolfg\Desktop\Erhebungsblatt_Measure.pdf')

_plat.SimpleDocTemplate.build = _orig_build
print(f"Seiten: {len(pages)}")

PAGE_W = A4[0] - 1.7*cm - 1.7*cm   # v3: LM=RM=1.7cm
AVAIL_H = A4[1] - 1.5*cm - 1.8*cm  # v3: TM=1.5cm, BM=1.8cm

print(f"\nNutzbare Hoehe pro Seite: {AVAIL_H/mm:.1f}mm")
print(f"Seitenbreite: {PAGE_W/mm:.1f}mm")
print()

seite = 1
seite_h = 0
total = 0
print(f"=== SEITE {seite} ===")
for i, elem in enumerate(captured_story):
    if isinstance(elem, PageBreak):
        print(f"  --- PAGEBREAK (Seite {seite} total: {seite_h/mm:.1f}mm / {AVAIL_H/mm:.1f}mm, Rest: {(AVAIL_H-seite_h)/mm:.1f}mm) ---")
        seite += 1
        seite_h = 0
        print(f"=== SEITE {seite} ===")
        continue
    w, h = elem.wrap(PAGE_W, AVAIL_H)
    # Berücksichtige spaceAfter/spaceBefore wie ReportLab
    sa = getattr(elem, 'spaceAfter', 0) or 0
    sb = getattr(elem, 'spaceBefore', 0) or 0
    h_total = h + sa + sb
    label = ""
    if isinstance(elem, Paragraph):
        txt = elem.text[:60].replace('\n', ' ').encode('ascii','replace').decode('ascii')
        label = f"Para: {txt!r}"
    elif isinstance(elem, Spacer):
        label = f"Spacer({elem.height/mm:.1f}mm)"
    elif isinstance(elem, Table):
        label = f"Table(rows={getattr(elem, '_nrows', '?')})"  # intern
    elif isinstance(elem, HRFlowable):
        label = "HRFlowable"
    else:
        label = type(elem).__name__
    print(f"  [{i:3d}] {h_total/mm:6.1f}mm ({h/mm:.1f}+{sa/mm:.1f})  {label}")
    seite_h += h_total
    total += h_total

print(f"\nSeite {seite} total: {seite_h/mm:.1f}mm / {AVAIL_H/mm:.1f}mm, Rest: {(AVAIL_H-seite_h)/mm:.1f}mm")
print(f"Gesamt: {total/mm:.1f}mm")
