"""
Export-Modul: PDF und XLSX-Ausgabe der Rationsauswertung
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# XLSX Export
# ---------------------------------------------------------------------------

def export_xlsx(pferd: dict, bedarf, ist, differenz,
                positionen: list, ziel_pfad: str):
    """Exportiert die Rationsauswertung als Excel-Datei."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise RuntimeError("openpyxl ist nicht installiert.")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rationsauswertung"

    # Farben
    header_fill = PatternFill("solid", fgColor="2E4057")
    sub_fill    = PatternFill("solid", fgColor="4A90D9")
    warn_fill   = PatternFill("solid", fgColor="FF6B6B")
    ok_fill     = PatternFill("solid", fgColor="6BCB77")
    neutral_fill= PatternFill("solid", fgColor="F0F0F0")

    header_font = Font(bold=True, color="FFFFFF", size=11)
    title_font  = Font(bold=True, size=14, color="2E4057")

    def schreibe_zeile(row, werte, fill=None, font=None, bold=False):
        for col, wert in enumerate(werte, 1):
            cell = ws.cell(row=row, column=col, value=wert)
            if fill:
                cell.fill = fill
            if font:
                cell.font = font
            elif bold:
                cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center" if col > 1 else "left")
        return row + 1

    row = 1

    # Titel
    ws.merge_cells(f"A{row}:F{row}")
    ws.cell(row=row, column=1, value="Pferde-Rationsauswertung").font = title_font
    row += 1

    ws.cell(row=row, column=1,
            value=f"Erstellt am: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    row += 2

    # Pferdeinfo
    row = schreibe_zeile(row,
        ["Pferd", pferd.get("name",""), "Gewicht", f"{pferd.get('gewicht_kg',0):.0f} kg",
         "Nutzung", pferd.get("nutzung","")],
        fill=sub_fill, font=header_font)
    row += 1

    # Rations-Positionen
    row = schreibe_zeile(row,
        ["Futtermittel", "Menge FM (kg)", "TS (kg)", "Energie (MJ)", "Rohprotein (g)", ""],
        fill=header_fill, font=header_font)

    for pos in positionen:
        tm = pos.menge_kg * (1 - pos.wassergehalt_pct / 100)
        row = schreibe_zeile(row, [
            pos.name,
            f"{pos.menge_kg:.2f}",
            f"{tm:.2f}",
            f"{tm * pos.energie_mj_me:.1f}",
            f"{tm * pos.rohprotein_pct * 10:.0f}",
            ""
        ])
    row += 1

    # Vergleichstabelle
    headers = ["Parameter", "Einheit", "Bedarf", "Ist", "Differenz", "Diff %", "Status"]
    row = schreibe_zeile(row, headers, fill=header_fill, font=header_font)

    def diff_fill(diff_val, positiv_gut=True):
        if abs(diff_val) < 0.01:
            return neutral_fill
        if positiv_gut:
            return ok_fill if diff_val >= 0 else warn_fill
        else:
            return warn_fill if diff_val > 0 else ok_fill

    def status(diff_val, positiv_gut=True):
        if abs(diff_val) < 0.5:
            return "✓ gedeckt"
        if positiv_gut:
            return "✓ über Bedarf" if diff_val > 0 else "⚠ Unterversorgung"
        return "⚠ über Limit" if diff_val > 0 else "✓ unter Limit"

    kennzahlen = [
        ("Trockenmasse",   "kg/Tag",  bedarf.trockenmasse_kg,    ist.trockenmasse_kg,  True),
        ("Energie",        "MJ/Tag",  bedarf.energie_mj,         ist.energie_mj,       True),
        ("Rohprotein",     "g/Tag",   bedarf.rp_g,               ist.rohprotein_g,     True),
        ("Lysin",          "g/Tag",   bedarf.lysin_g,            ist.lysin_g,          True),
        ("Calcium",        "g/Tag",   bedarf.calcium_g,          ist.calcium_g,        True),
        ("Phosphor",       "g/Tag",   bedarf.phosphor_g,         ist.phosphor_g,       True),
        ("Magnesium",      "g/Tag",   bedarf.magnesium_g,        ist.magnesium_g,      True),
        ("Natrium",        "g/Tag",   bedarf.natrium_g,          ist.natrium_g,        True),
        ("Kupfer",         "mg/Tag",  bedarf.kupfer_mg,          ist.kupfer_mg,        True),
        ("Zink",           "mg/Tag",  bedarf.zink_mg,            ist.zink_mg,          True),
        ("Mangan",         "mg/Tag",  bedarf.mangan_mg,          ist.mangan_mg,        True),
        ("Eisen",          "mg/Tag",  bedarf.eisen_mg,           ist.eisen_mg,         True),
        ("Selen",          "mg/Tag",  bedarf.selen_mg,           ist.selen_mg,         True),
        ("Vitamin E",      "mg/Tag",  bedarf.vit_e_mg,           ist.vit_e_mg,         True),
        ("NSC (Stärke+Zucker)", "% TS",  bedarf.nsc_max_pct,        ist.nsc_pct_von_ts,   False),
    ]

    for name, einheit, bed_val, ist_val, pos_gut in kennzahlen:
        if bed_val is None:
            row = schreibe_zeile(row, [
                name, einheit, "–", f"{ist_val:.1f}", "–", "–", "informativ"
            ], fill=neutral_fill)
            continue
        diff_val = ist_val - bed_val
        diff_pct = (diff_val / bed_val * 100) if bed_val else 0.0
        fill = diff_fill(diff_val, pos_gut)
        row = schreibe_zeile(row, [
            name, einheit,
            f"{bed_val:.2f}", f"{ist_val:.2f}",
            f"{diff_val:+.2f}", f"{diff_pct:+.0f} %",
            status(diff_val, pos_gut)
        ], fill=fill)

    # Spaltenbreiten
    for col, breite in enumerate([30, 12, 10, 10, 10, 10, 18], 1):
        ws.column_dimensions[get_column_letter(col)].width = breite

    wb.save(ziel_pfad)


# ---------------------------------------------------------------------------
# PDF Export
# ---------------------------------------------------------------------------

def export_pdf(pferd: dict, bedarf, ist, differenz,
               positionen: list, ziel_pfad: str):
    """Exportiert die Rationsauswertung als PDF."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                        Table, TableStyle)
    except ImportError:
        raise RuntimeError("reportlab ist nicht installiert.")

    doc = SimpleDocTemplate(ziel_pfad, pagesize=A4,
                            leftMargin=1.5*cm, rightMargin=1.5*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()
    story = []

    # Farben
    DUNKELBLAU  = colors.HexColor("#2E4057")
    HELLBLAU    = colors.HexColor("#4A90D9")
    HELLBLAU_BG = colors.HexColor("#EAF3FB")   # dezentes Blau für Bedarf-Spalte
    HELLGRUEN_BG= colors.HexColor("#EAF7EE")   # dezentes Grün für Ist-Spalte
    ROT         = colors.HexColor("#FF6B6B")
    GRUEN       = colors.HexColor("#6BCB77")
    GRAU        = colors.HexColor("#F0F0F0")
    MITTELGRAU  = colors.HexColor("#CCCCCC")

    style_title  = ParagraphStyle("title", parent=styles["Title"],
                                  textColor=DUNKELBLAU, fontSize=13, spaceAfter=2)
    style_h2     = ParagraphStyle("h2", parent=styles["Heading2"],
                                  textColor=DUNKELBLAU, fontSize=10,
                                  spaceBefore=4, spaceAfter=2)
    style_normal = styles["Normal"]
    style_klein  = ParagraphStyle("klein", parent=styles["Normal"],
                                  fontSize=7.5, textColor=colors.grey)

    # ── Kopfzeile ──────────────────────────────────────────────────────────
    story.append(Paragraph("Pferde-Rationsauswertung", style_title))
    story.append(Paragraph(
        f"Erstellt am {datetime.now().strftime('%d.%m.%Y %H:%M')} &nbsp;|&nbsp; "
        f"Pferd: <b>{pferd.get('name','')}</b>",
        style_normal))
    story.append(Spacer(1, 0.2*cm))

    # ── Pferdedaten-Kasten ─────────────────────────────────────────────────
    story.append(Paragraph("Pferdeinfo", style_h2))
    kgw         = pferd.get("gewicht_kg") or 0
    stockmass   = pferd.get("stockmass_cm") or 0
    nutzung     = pferd.get("nutzung") or "–"
    rasse       = pferd.get("rasse_typ") or "–"
    besitzer    = pferd.get("kunden_name") or pferd.get("besitzer") or "–"
    diag_raw    = pferd.get("diagnosen") or ""
    diag_liste  = [d.strip() for d in diag_raw.split(",") if d.strip()]
    diag_txt    = ", ".join(diag_liste) if diag_liste else "keine"

    # Körperindex
    if stockmass and stockmass >= 50:
        ki = kgw / (stockmass / 100.0) ** 2
        ki_txt = f"{ki:.0f} kg/m²"
    else:
        ki_txt = "–"

    pinfo_data = [
        ["Besitzer / Betrieb", besitzer,  "Rasse / Typ",    rasse],
        ["Gewicht",            f"{kgw:.0f} kg",
         "Stockmaß",           f"{stockmass:.0f} cm" if stockmass else "–"],
        ["Körperindex (KI)",   ki_txt,    "Nutzung",        nutzung],
        ["Diagnosen",          diag_txt,  "",               ""],
    ]
    pinfo_table = Table(pinfo_data, colWidths=[3.5*cm, 5.5*cm, 3*cm, 5.5*cm])
    pinfo_table.setStyle(TableStyle([
        ("FONTNAME",      (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",      (2,0), (2,-1), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("ROWBACKGROUNDS",(0,0), (-1,-1), [colors.white, GRAU]),
        ("GRID",          (0,0), (-1,-1), 0.3, MITTELGRAU),
        ("TOPPADDING",    (0,0), (-1,-1), 2),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
        ("LEFTPADDING",   (0,0), (-1,-1), 5),
    ]))
    story.append(pinfo_table)
    story.append(Spacer(1, 0.25*cm))

    # ── Futterration ───────────────────────────────────────────────────────
    story.append(Paragraph("Futterration (pro Tag)", style_h2))
    pos_header = ["Futtermittel",
                  "Verabreicht (kg)",
                  "Aufgenommen (kg)",
                  "TS (kg)",
                  "Energie (MJ)",
                  "RP (g)"]
    pos_data = [pos_header]
    for pos in positionen:
        tm = pos.menge_kg * (1 - pos.wassergehalt_pct / 100)
        verabreicht = getattr(pos, "menge_verabreicht_kg", None) or pos.menge_kg
        verlust     = getattr(pos, "verlust_pct", 0) or 0
        aufgenommen = pos.menge_kg
        if verlust > 0:
            fm_cell = f"{aufgenommen:.2f}\n(−{verlust:.0f}% Verlust)"
        else:
            fm_cell = f"{aufgenommen:.2f}"
        pos_data.append([
            pos.name,
            f"{verabreicht:.2f}",
            fm_cell,
            f"{tm:.2f}",
            f"{tm * pos.energie_mj_me:.1f}",
            f"{tm * pos.rohprotein_pct * 10:.0f}",
        ])

    col_w = [6.5*cm, 2.2*cm, 2.5*cm, 2*cm, 2.3*cm, 2*cm]
    pos_table = Table(pos_data, colWidths=col_w)
    pos_table.setStyle(TableStyle([
        ("BACKGROUND",     (0,0), (-1,0), HELLBLAU),
        ("TEXTCOLOR",      (0,0), (-1,0), colors.white),
        ("FONTNAME",       (0,0), (-1,0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, GRAU]),
        ("GRID",           (0,0), (-1,-1), 0.5, colors.lightgrey),
        ("FONTSIZE",       (0,0), (-1,-1), 8),
        ("ALIGN",          (1,0), (-1,-1), "CENTER"),
        ("VALIGN",         (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",     (0,0), (-1,-1), 1.5),
        ("BOTTOMPADDING",  (0,0), (-1,-1), 1.5),
    ]))
    story.append(pos_table)

    # Legende
    story.append(Spacer(1, 0.1*cm))
    story.append(Paragraph(
        "FM = Frischmasse (wie vorgelegt)  ·  TS = Trockenmasse (Wassergehalt abgezogen)  ·  "
        "RP = Rohprotein  ·  MJ ME = Megajoule umsetzbare Energie",
        style_klein))
    story.append(Spacer(1, 0.2*cm))

    # ── Nährstoffvergleich ─────────────────────────────────────────────────
    story.append(Paragraph("Nährstoffvergleich: Bedarf vs. Ist", style_h2))

    vergl_data = [["Parameter", "Einheit", "Bedarf", "Ist", "Diff %", "Status"]]
    kennzahlen = [
        ("Trockenmasse",        "kg/Tag",  bedarf.trockenmasse_kg, ist.trockenmasse_kg),
        ("Energie",             "MJ/Tag",  bedarf.energie_mj,      ist.energie_mj),
        ("Rohprotein",          "g/Tag",   bedarf.rp_g,            ist.rohprotein_g),
        ("Lysin",               "g/Tag",   bedarf.lysin_g,         ist.lysin_g),
        ("Methionin",           "g/Tag",   bedarf.methionin_g,     ist.methionin_g),
        ("Calcium",             "g/Tag",   bedarf.calcium_g,       ist.calcium_g),
        ("Phosphor",            "g/Tag",   bedarf.phosphor_g,      ist.phosphor_g),
        ("Magnesium",           "g/Tag",   bedarf.magnesium_g,     ist.magnesium_g),
        ("Natrium",             "g/Tag",   bedarf.natrium_g,       ist.natrium_g),
        ("Kupfer",              "mg/Tag",  bedarf.kupfer_mg,       ist.kupfer_mg),
        ("Zink",                "mg/Tag",  bedarf.zink_mg,         ist.zink_mg),
        ("Mangan",              "mg/Tag",  bedarf.mangan_mg,       ist.mangan_mg),
        ("Eisen",               "mg/Tag",  bedarf.eisen_mg,        ist.eisen_mg),
        ("Selen",               "mg/Tag",  bedarf.selen_mg,        ist.selen_mg),
        ("Vitamin A",           "IE/Tag",  bedarf.vit_a_ie,        ist.vit_a_ie),
        ("Vitamin E",           "mg/Tag",  bedarf.vit_e_mg,        ist.vit_e_mg),
        ("Vitamin B1 (Thiamin)","mg/Tag",  bedarf.vit_b1_mg,       ist.vit_b1_mg),
        ("Biotin",              "µg/Tag",  bedarf.biotin_mcg,      ist.biotin_mcg),
        ("NSC (Stärke+Zucker)", "% TS",    bedarf.nsc_max_pct,     ist.nsc_pct_von_ts),
    ]

    row_colors_bed = []
    row_colors_ist = []
    row_colors_status = []
    mangel_vorhanden = False
    for name, einheit, bed_val, ist_val in kennzahlen:
        if bed_val is None:
            vergl_data.append([name, einheit, "–", f"{ist_val:.1f}", "–", "informativ"])
            row_colors_bed.append(None)
            row_colors_ist.append(HELLGRUEN_BG)
            row_colors_status.append(GRAU)
            continue
        diff = ist_val - bed_val
        diff_pct = (diff / bed_val * 100) if bed_val else 0.0
        pct_str = f"{diff_pct:+.0f} %"
        is_limit = name.startswith("NSC")
        if is_limit:
            ok = diff <= 0
            status_str = "✓ OK" if ok else "⚠ über Limit"
            name_display = name
        else:
            ok = diff >= 0
            if ok:
                status_str = "✓ gedeckt"
                name_display = name
            else:
                status_str = "⚠ Mangel *"
                name_display = name + " *"
                mangel_vorhanden = True
        row_colors_bed.append(HELLBLAU_BG)
        row_colors_ist.append(HELLGRUEN_BG)
        row_colors_status.append(GRUEN if ok else ROT)
        vergl_data.append([
            name_display, einheit,
            f"{bed_val:.2f}", f"{ist_val:.2f}",
            pct_str, status_str
        ])

    vergl_table = Table(vergl_data, colWidths=[4.8*cm, 2*cm, 2.3*cm, 2.3*cm, 2.2*cm, 3.9*cm])
    ts = TableStyle([
        ("BACKGROUND",  (0,0), (-1,0), DUNKELBLAU),
        ("TEXTCOLOR",   (0,0), (-1,0), colors.white),
        ("FONTNAME",    (0,0), (-1,0), "Helvetica-Bold"),
        ("GRID",        (0,0), (-1,-1), 0.4, colors.lightgrey),
        ("FONTSIZE",    (0,0), (-1,-1), 8),
        ("ALIGN",       (1,0), (-1,-1), "CENTER"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, GRAU]),
        ("TOPPADDING",  (0,0), (-1,-1), 1.5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 1.5),
    ])
    for i, (bc, ic, sc) in enumerate(
            zip(row_colors_bed, row_colors_ist, row_colors_status), 1):
        if bc:
            ts.add("BACKGROUND", (2, i), (2, i), bc)
        if ic:
            ts.add("BACKGROUND", (3, i), (3, i), ic)
        if sc:
            ts.add("BACKGROUND", (5, i), (5, i), sc)

    vergl_table.setStyle(ts)
    story.append(vergl_table)

    # Fußnote Mängel
    if mangel_vorhanden:
        story.append(Spacer(1, 0.1*cm))
        story.append(Paragraph(
            "* Mängel können in der Regel durch gezielte Nahrungsergänzung (Supplementierung) "
            "behoben werden – Auswahl und Dosierung bitte mit Tierarzt oder "
            "Fütterungsberater abstimmen.",
            style_klein))

    # ── Fußzeile ───────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        "Berechnung nach GfE-Empfehlungen. Alle Angaben ohne Gewähr. "
        "Bitte mit Tierarzt oder Fütterungsberater absprechen.",
        ParagraphStyle("footer", parent=styles["Normal"],
                       fontSize=7, textColor=colors.grey)))

    doc.build(story)


# ---------------------------------------------------------------------------
# Erhebungsblatt  –  druckbares Leerformular (A4)
# ---------------------------------------------------------------------------

def export_erhebungsblatt_pdf(ziel_pfad: str):
    """
    Erstellt ein druckbares A4-Leerformular zur Ist-Status-Erhebung im Stall.
    Kein Pferd-Objekt nötig – alle Felder sind zum Handausfüllen vorgesehen.
    Optimiert für 2-seitigen Druck (doppelseitig = 1 Blatt Papier).
    Seite 1: Abschnitte 1–4 (Pferd, Gesundheit, Haltung, Weide)
    Seite 2: Abschnitte 5–9 (Grundfutter, Kraftfutter, Beobachtungen, Notizen, Unterschrift)
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm, mm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            HRFlowable, KeepTogether, Flowable, PageBreak
        )
        from reportlab.pdfbase import pdfmetrics
    except ImportError:
        raise RuntimeError("reportlab ist nicht installiert.")

    DUNKELBLAU  = colors.HexColor("#2E4057")
    MITTELBLAU  = colors.HexColor("#4A90D9")
    HELLBLAU    = colors.HexColor("#D0E8FF")
    HELLGRAU    = colors.HexColor("#F5F5F0")
    RAHMEN      = colors.HexColor("#B0B8C1")
    WEISS       = colors.white
    SOMMER_BLAU = colors.HexColor("#2E7D32")
    WINTER_BLAU = colors.HexColor("#1565C0")

    styles = getSampleStyleSheet()

    def S(name, **kw):
        base = styles.get(name) or styles["Normal"]
        return ParagraphStyle(f"_EB_{name}_{id(kw)}", parent=base, **kw)

    s_titel  = S("Title",  fontSize=13, textColor=DUNKELBLAU, spaceAfter=0.5*mm)
    s_sub    = S("Normal", fontSize=7,  textColor=colors.grey, spaceAfter=1*mm)
    s_sekt   = S("Normal", fontSize=8.5, textColor=WEISS,
                 fontName="Helvetica-Bold", spaceAfter=0, spaceBefore=0)
    s_body   = S("Normal", fontSize=7.5, leading=10)
    s_klein  = S("Normal", fontSize=7,  textColor=colors.grey, leading=9)
    s_footer = S("Normal", fontSize=6.5, textColor=colors.grey)

    doc = SimpleDocTemplate(
        ziel_pfad, pagesize=A4,
        leftMargin=1.3*cm, rightMargin=1.3*cm,
        topMargin=1.3*cm, bottomMargin=1.3*cm
    )

    # -----------------------------------------------------------------------
    # Helfer
    # -----------------------------------------------------------------------
    PAGE_W = A4[0] - 2.6*cm   # Nutzbarer Seitenbereich (~18.4 cm)

    def sektion(text: str):
        """Farbiger Abschnittsheader."""
        t = Table([[Paragraph(f"  {text}", s_sekt)]],
                  colWidths=[PAGE_W], rowHeights=[5*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), DUNKELBLAU),
            ("TOPPADDING",    (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        return t

    def linie(breite=PAGE_W, farbe=RAHMEN, dicke=0.4):
        return HRFlowable(width=breite, thickness=dicke,
                          color=farbe, spaceAfter=0.5*mm, spaceBefore=0)

    class _CheckboxRow(Flowable):
        """Zeichnet eine Zeile mit Kästchen (nur Rahmen, kein Fill) + Labels."""
        def __init__(self, optionen, vorsatz="", font_size=7.5, line_height=10,
                     box_size=5.5, gap_label=2.5, gap_item=7):
            super().__init__()
            self._optionen = optionen
            self._vorsatz  = vorsatz
            self._fs       = font_size
            self._lh       = line_height
            self._box      = box_size
            self._gap_l    = gap_label
            self._gap_i    = gap_item
            self.height    = line_height
            self.width     = PAGE_W

        def _calc_width(self, canvas_obj, text, fs):
            from reportlab.pdfbase.pdfmetrics import stringWidth
            return stringWidth(text, "Helvetica", fs)

        def draw(self):
            c = self.canv
            c.saveState()
            c.setFont("Helvetica", self._fs)
            x = 0
            y_text = (self._lh - self._fs) / 2
            y_box  = (self._lh - self._box) / 2
            if self._vorsatz:
                c.drawString(x, y_text, self._vorsatz)
                x += self._calc_width(c, self._vorsatz, self._fs) + self._gap_i
            for label in self._optionen:
                # Kästchen: nur Rahmen, kein Fill
                c.setLineWidth(0.5)
                c.rect(x, y_box, self._box, self._box, fill=0, stroke=1)
                x += self._box + self._gap_l
                c.drawString(x, y_text, label)
                x += self._calc_width(c, label, self._fs) + self._gap_i
            c.restoreState()

    def checkbox_zeile(*optionen, vorsatz=""):
        """Gibt eine Zeile mit gezeichneten Kästchen (nur Rahmen) zurück."""
        return _CheckboxRow(list(optionen), vorsatz=vorsatz)

    def eingabe_zeile(label: str, breite_linie=8*cm, einheit=""):
        """Beschriftung + Strich + optionale Einheit als Tabellen-Zeile."""
        linie_zelle = Table([[""]],
                            colWidths=[breite_linie], rowHeights=[4*mm])
        linie_zelle.setStyle(TableStyle([
            ("LINEBELOW",     (0, 0), (0, 0), 0.5, RAHMEN),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        row = [[Paragraph(label, s_body), linie_zelle]]
        if einheit:
            row[0].append(Paragraph(einheit, s_klein))
        return row

    def feingitter_tabelle(spalten: list, zeilen_anzahl: int,
                           col_breiten: list = None):
        """Leere Tabelle mit beschrifteten Spaltenköpfen."""
        header = [Paragraph(s, S("Normal", fontSize=7, fontName="Helvetica-Bold"))
                  for s in spalten]
        data = [header] + [[""] * len(spalten) for _ in range(zeilen_anzahl)]
        cw = col_breiten or [PAGE_W / len(spalten)] * len(spalten)
        t = Table(data, colWidths=cw, rowHeights=[5*mm] + [6*mm] * zeilen_anzahl)
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), HELLBLAU),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 7),
            ("GRID",          (0, 0), (-1, -1), 0.4, RAHMEN),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WEISS, HELLGRAU]),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return t

    # -----------------------------------------------------------------------
    # Story aufbauen
    # -----------------------------------------------------------------------
    story = []

    # === KOPF ===
    kopf_links = [
        [Paragraph("🐴  Pferde-Fütterungs-Erhebungsblatt", s_titel)],
        [Paragraph(
            "Zur Aufnahme des Ist-Zustands im Stall  |  "
            f"Formular-Version: {datetime.now().strftime('%d.%m.%Y')}",
            s_sub)],
    ]
    kopf_rechts = [
        [Paragraph("Datum der Erhebung:", s_body)],
        [Table([[""]], colWidths=[4*cm], rowHeights=[4*mm],
               style=[("LINEBELOW", (0,0), (0,0), 0.5, RAHMEN),
                      ("BOTTOMPADDING", (0,0), (-1,-1), 0)])],
        [Paragraph("Erhoben von:", s_body)],
        [Table([[""]], colWidths=[4*cm], rowHeights=[4*mm],
               style=[("LINEBELOW", (0,0), (0,0), 0.5, RAHMEN),
                      ("BOTTOMPADDING", (0,0), (-1,-1), 0)])],
    ]
    kopf = Table(
        [[Table(kopf_links, colWidths=[PAGE_W - 5*cm]),
          Table(kopf_rechts, colWidths=[5*cm])]],
        colWidths=[PAGE_W - 5*cm, 5*cm]
    )
    kopf.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(kopf)
    story.append(linie(dicke=1.5, farbe=DUNKELBLAU))

    # =========================================================
    # 1) PFERD & BESITZER
    # =========================================================
    story.append(sektion("1  |  Pferd & Betrieb"))
    story.append(Spacer(1, 1*mm))

    block1 = Table([
        eingabe_zeile("Name des Pferdes:", (PAGE_W / 2) - 3.5*cm) +
        eingabe_zeile("Besitzer / Betrieb:", (PAGE_W / 2) - 4*cm),
        eingabe_zeile("Rasse / Typ:", (PAGE_W / 2) - 3.5*cm) +
        eingabe_zeile("Stallbezeichnung / Standort:", (PAGE_W / 2) - 4*cm),
    ], colWidths=[3.5*cm, (PAGE_W / 2) - 3.5*cm, 4*cm, (PAGE_W / 2) - 4*cm])
    block1.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "BOTTOM"),
        ("TOPPADDING",    (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(block1)

    KG_LABEL  = 2.8*cm
    KG_LINE   = 3.5*cm
    CB_W      = 3.5*cm   # gewogen/geschätzt
    ALT_LABEL = 1.8*cm
    ALT_UNIT  = 1.2*cm
    ALT_LINE  = PAGE_W - KG_LABEL - KG_LINE - 0.5*cm - CB_W - ALT_LABEL - ALT_UNIT

    block2 = Table([
        eingabe_zeile("Körpergewicht:", KG_LINE, "kg") +
        [Paragraph("(", s_body), _CheckboxRow(["gewogen", "geschätzt"], font_size=7.5, line_height=10, box_size=5.5)] +
        eingabe_zeile("Alter:", ALT_LINE, "Jahre"),
    ], colWidths=[KG_LABEL, KG_LINE, 0.5*cm, CB_W,
                  ALT_LABEL, ALT_LINE, ALT_UNIT])
    block2.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "BOTTOM"),
        ("TOPPADDING",    (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(block2)

    # Stockmaß-Zeile
    SM_LABEL = 4.0*cm
    SM_LINE  = 2.5*cm
    SM_UNIT  = 0.9*cm
    stockmass_row = Table([
        [Paragraph("Stockmaß (optional):", s_body),
         Table([[""]], colWidths=[SM_LINE], rowHeights=[4*mm],
               style=[("LINEBELOW",(0,0),(0,0),0.5,RAHMEN),
                      ("BOTTOMPADDING",(0,0),(-1,-1),0)]),
         Paragraph("cm", s_klein),
         Paragraph(
             "<font color='#888888' size='6.5'>"
             "(Körperindex = Gewicht / Stockmaß²)</font>",
             s_klein)],
    ], colWidths=[SM_LABEL, SM_LINE, SM_UNIT, PAGE_W - SM_LABEL - SM_LINE - SM_UNIT])
    stockmass_row.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "BOTTOM"),
        ("TOPPADDING",    (0,0), (-1,-1), 1),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ]))
    story.append(stockmass_row)
    story.append(Spacer(1, 0.5*mm))
    story.append(checkbox_zeile("Stute", "Hengst", "Wallach",
                                vorsatz="Geschlecht:"))
    story.append(Spacer(1, 0.8*mm))
    story.append(checkbox_zeile(
        "Haltung / Rente", "Freizeitreiten", "Leichte Arbeit (<1 h/Tag)",
        "Mittlere Arbeit (1–2 h/Tag)", "Schwere Arbeit (>2 h/Tag)",
        vorsatz="Nutzung:"))
    story.append(Spacer(1, 0.8*mm))

    tr_lak = Table([
        [Paragraph("Trächtigkeit:", s_body),
         checkbox_zeile("nein", "ja, Monat:"),
         Table([[""]], colWidths=[1.3*cm], rowHeights=[4*mm],
               style=[("LINEBELOW",(0,0),(0,0),0.5,RAHMEN),
                      ("BOTTOMPADDING",(0,0),(-1,-1),0)]),
         Paragraph("", s_body),
         Paragraph("Laktation:", s_body),
         checkbox_zeile("nein", "ja, Monat:"),
         Table([[""]], colWidths=[1.3*cm], rowHeights=[4*mm],
               style=[("LINEBELOW",(0,0),(0,0),0.5,RAHMEN),
                      ("BOTTOMPADDING",(0,0),(-1,-1),0)]),
         ],
    ], colWidths=[2.5*cm, 4.2*cm, 1.3*cm, 0.5*cm, 2.5*cm, 4.0*cm, 1.3*cm])
    tr_lak.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(tr_lak)
    story.append(Spacer(1, 1*mm))

    # =========================================================
    # 2) GESUNDHEIT / DIAGNOSEN
    # =========================================================
    story.append(sektion("2  |  Gesundheit & besondere Diagnosen"))
    story.append(Spacer(1, 1*mm))
    story.append(checkbox_zeile(
        "Insulinresistenz / EMS", "Cushing-Syndrom", "PSSM1", "PSSM2 / MIM",
        "Hufrehe (akut)", "Hufrehe (chron.)", "Magengeschwüre"))
    story.append(Spacer(1, 0.8*mm))
    story.append(checkbox_zeile(
        "Arthrose / Lahmheit", "Zahnprobleme / Schluckbeschwerden",
        "Atemwegserkrankung (COPD/RAO)", "Herzprobleme", "Ekzemer"))
    story.append(Spacer(1, 0.8*mm))

    zaehne_row = Table([
        eingabe_zeile("Zähne zuletzt gemacht:", PAGE_W - 5.5*cm)
    ], colWidths=[5.5*cm, PAGE_W - 5.5*cm])
    zaehne_row.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(zaehne_row)
    story.append(Spacer(1, 0.8*mm))

    diag_sonst = Table([
        eingabe_zeile("Sonstige Diagnosen / Medikamente:", PAGE_W - 4.5*cm)
    ], colWidths=[4.5*cm, PAGE_W - 4.5*cm])
    diag_sonst.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(diag_sonst)
    story.append(Spacer(1, 1*mm))

    # =========================================================
    # 3) HALTUNG & BEWEGUNG
    # =========================================================
    story.append(sektion("3  |  Haltung & Bewegung"))
    story.append(Spacer(1, 1*mm))
    story.append(checkbox_zeile(
        "Boxenhaltung", "Offenstall", "Paddockbox",
        "Aktivstall / Laufstall",
        vorsatz="Haltungsform:"))
    story.append(Spacer(1, 0.8*mm))
    story.append(checkbox_zeile(
        "Selbsttränke (unbegrenzt)", "Eimer (Menge/Tag: ____ L)",
        "Bach / Teich / Naturquelle",
        vorsatz="Wasser:"))
    story.append(Spacer(1, 0.8*mm))

    bew = Table([
        [Paragraph("Bewegung/Arbeit pro Tag:", s_body),
         checkbox_zeile("keine", "< 30 min", "30–60 min", "1–2 h", "> 2 h"),
         Paragraph("Weidegang täglich:", s_body),
         Table([[""]], colWidths=[1.3*cm], rowHeights=[4*mm],
               style=[("LINEBELOW",(0,0),(0,0),0.5,RAHMEN),
                      ("BOTTOMPADDING",(0,0),(-1,-1),0)]),
         Paragraph("h", s_body)],
    ], colWidths=[4.3*cm, 6.2*cm, 3.8*cm, 1.3*cm, 0.5*cm])
    bew.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(bew)
    story.append(Spacer(1, 1*mm))

    # =========================================================
    # 4) WEIDE
    # =========================================================
    story.append(sektion("4  |  Weide & Grünfutter"))
    story.append(Spacer(1, 1*mm))

    # Sommer-Spalte / Winter-Spalte nebeneinander
    def sub_header(text, farbe=MITTELBLAU):
        t = Table([[Paragraph(f"  {text}", S("Normal", fontSize=8,
                   fontName="Helvetica-Bold", textColor=WEISS))]],
                  colWidths=[(PAGE_W / 2) - 3*mm], rowHeights=[4.5*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), farbe),
            ("TOPPADDING",    (0,0), (-1,-1), 0),
            ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ]))
        return t

    _CRW = dict(font_size=7.5, line_height=10, box_size=5.5)
    weide_sommer = [
        sub_header("\u2600\ufe0f  Sommer", SOMMER_BLAU),                          # [0]
        _CheckboxRow(["kein Weidegang", "Koppel (kein Bewuchs)"], **_CRW),        # [1]
        _CheckboxRow(["Weide (begrenzt)", "Weide (\u00fcppig)"], **_CRW),         # [2]
        _CheckboxRow(["morgens (<6 h)", "mittags (<6 h)"],
                     vorsatz="Zeiten:", **_CRW),                                  # [3]
        _CheckboxRow(["abends (<6 h)", "ganztags"], **_CRW),                      # [4]
        _CheckboxRow(["ganzj\u00e4hrig", "Saisonal:"], vorsatz="Periode:", **_CRW),  # [5]
    ]
    weide_winter = [
        sub_header("\u2744\ufe0f  Winter", WINTER_BLAU),                          # [0]
        _CheckboxRow(["kein Weidegang", "Koppel (kein Bewuchs)"], **_CRW),        # [1]
        _CheckboxRow(["Weide wenn m\u00f6gl.", "Paddock mit Raufutter"], **_CRW), # [2]
        _CheckboxRow(["morgens (<6 h)", "mittags (<6 h)"],
                     vorsatz="Zeiten:", **_CRW),                                  # [3]
        _CheckboxRow(["abends (<6 h)", "gar nicht"], **_CRW),                     # [4]
        Spacer(1, 2*mm),                                                           # [5]
    ]
    weide_split = Table(
        [[weide_sommer[0], weide_winter[0]],
         [weide_sommer[1], weide_winter[1]],
         [weide_sommer[2], weide_winter[2]],
         [weide_sommer[3], weide_winter[3]],
         [weide_sommer[4], weide_winter[4]],
         [weide_sommer[5], weide_winter[5]]],
        colWidths=[(PAGE_W / 2) - 1*mm, (PAGE_W / 2) - 1*mm])
    weide_split.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING",    (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("LEFTPADDING",   (1, 0), (1, -1), 4),
    ]))
    story.append(weide_split)

    # ── Seitenumbruch: Seite 1 endet hier (doppelseitiger Druck = 1 Blatt) ──
    story.append(PageBreak())

    # =========================================================
    # 5) GRUNDFUTTER (Heu / Raufutter)
    # =========================================================
    story.append(sektion("5  |  Grundfutter / Heu / Raufutter"))
    story.append(Spacer(1, 1*mm))
    story.append(Paragraph(
        "Heu, Heulage, Stroh, Heucobs, gedämpftes Heu usw. – getrennt nach Saison eintragen.",
        s_klein))
    story.append(Spacer(1, 0.8*mm))

    def heu_sub_tabelle(saison_label, farbe, zeilen=2):
        hdr = Table([[Paragraph(f"  {saison_label}", S("Normal", fontSize=8,
                     fontName="Helvetica-Bold", textColor=WEISS))]],
                    colWidths=[PAGE_W], rowHeights=[4.5*mm])
        hdr.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), farbe),
            ("TOPPADDING",    (0,0), (-1,-1), 0),
            ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ]))
        tbl = feingitter_tabelle(
            spalten=[
                "Produkt / Beschreibung",
                "Qualität (sehr gut / gut / mittel / gering)",
                "Menge kg/Tag",
                "Anmerkung",
            ],
            zeilen_anzahl=zeilen,
            col_breiten=[6.5*cm, 5.5*cm, 2.5*cm, PAGE_W - 14.5*cm],
        )
        return [hdr, tbl]

    for elem in heu_sub_tabelle("\u2600\ufe0f  Sommer-Fütterung (Heu / Raufutter)", SOMMER_BLAU, zeilen=2):
        story.append(elem)
    story.append(Spacer(1, 1*mm))
    for elem in heu_sub_tabelle("\u2744\ufe0f  Winter-Fütterung (Heu / Raufutter + Mash)", WINTER_BLAU, zeilen=3):
        story.append(elem)

    # Mash-Hinweis Winter
    story.append(Spacer(1, 0.8*mm))
    mash_row = Table([
        [_CheckboxRow(["ja", "nein"], vorsatz="Mash im Winter zugefüttert:", font_size=7.5,
                      line_height=10, box_size=5.5),
         Paragraph("Produkt/Menge:", s_body),
         Table([[""]], colWidths=[PAGE_W - 10*cm], rowHeights=[4*mm],
               style=[("LINEBELOW",(0,0),(0,0),0.5,RAHMEN),
                      ("BOTTOMPADDING",(0,0),(-1,-1),0)])],
    ], colWidths=[6*cm, 2.5*cm, PAGE_W - 8.5*cm])
    mash_row.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "BOTTOM"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ]))
    story.append(mash_row)
    story.append(Spacer(1, 1*mm))

    # =========================================================
    # 6) KRAFTFUTTER & ERGÄNZUNGEN
    # =========================================================
    story.append(sektion("6  |  Kraftfutter, Ergänzungsfutter & Mineralien"))
    story.append(Spacer(1, 1*mm))
    story.append(Paragraph(
        "Alle weiteren Futtermittel: Müsli, Pellets, Mineralfutter, Öle, "
        "Ergänzungen, Kräuter, Leckerlis usw.",
        s_klein))
    story.append(Spacer(1, 0.8*mm))
    story.append(feingitter_tabelle(
        spalten=[
            "Produkt / Handelsname",
            "Hersteller",
            "Menge g od. kg/Tag",
            "Verabreichung (morgens / abends)",
            "Anmerkung",
        ],
        zeilen_anzahl=7,
        col_breiten=[5.5*cm, 3.5*cm, 2.8*cm, 4*cm, 3.2*cm],
    ))
    story.append(Spacer(1, 1*mm))

    # =========================================================
    # 7) BEOBACHTUNGEN & ZUSTAND
    # =========================================================
    story.append(sektion("7  |  Beobachtungen & Allgemeinzustand"))
    story.append(Spacer(1, 1*mm))

    beob_data = [
        [Paragraph("Fressverhalten:", s_body),
         checkbox_zeile("normal", "wählerisch", "hastig / gierig",
                        "träge / wenig Appetit"),
         ],
        [Paragraph("Kotbeschaffenheit:", s_body),
         checkbox_zeile("normal", "zu fest / trocken",
                        "zu weich / breiig", "Pfützenbildung", "unregelmäßig", "Kotwasser"),
         ],
        [Paragraph("Fellbild:", s_body),
         checkbox_zeile("glänzend / gepflegt", "matt / stumpf",
                        "Sommerfellwechsel verspätet", "auffällig"),
         ],
        [Paragraph("Körperkondition:", s_body),
         checkbox_zeile("sehr gut", "gut", "mittel",
                        "zu dünn", "zu fett"),
         ],
        [Paragraph("Allgemeinzustand:", s_body),
         checkbox_zeile("sehr gut", "gut", "mittel",
                        "schlecht / krank"),
         ],
    ]
    beob_table = Table(beob_data,
                       colWidths=[3.8*cm, PAGE_W - 3.8*cm])
    beob_table.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [WEISS, HELLGRAU]),
        ("LINEBELOW",     (0, 0), (-1, -1), 0.3, RAHMEN),
    ]))
    story.append(beob_table)
    story.append(Spacer(1, 1*mm))

    # =========================================================
    # 8) NOTIZEN / FREITEXT
    # =========================================================
    story.append(sektion("8  |  Notizen & besondere Beobachtungen"))
    story.append(Spacer(1, 0.8*mm))

    # Schreib-Zeilen
    notiz_zeilen = 4
    notiz_data = [[""] for _ in range(notiz_zeilen)]
    notiz_table = Table(notiz_data,
                        colWidths=[PAGE_W],
                        rowHeights=[7*mm] * notiz_zeilen)
    notiz_table.setStyle(TableStyle([
        ("LINEBELOW",     (0, 0), (-1, -1), 0.5, RAHMEN),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
    ]))
    story.append(notiz_table)
    story.append(Spacer(1, 1.5*mm))

    # =========================================================
    # 9) UNTERSCHRIFT
    # =========================================================
    story.append(linie(dicke=0.8, farbe=DUNKELBLAU))
    unt_data = [[
        Table([
            [Paragraph("Ort, Datum:", s_body)],
            [Table([[""]], colWidths=[5.5*cm], rowHeights=[4*mm],
                   style=[("LINEBELOW",(0,0),(0,0),0.5,RAHMEN),
                          ("BOTTOMPADDING",(0,0),(-1,-1),0)])],
        ], colWidths=[7*cm]),
        Table([
            [Paragraph("Unterschrift / Kürzel der erhebenden Person:", s_body)],
            [Table([[""]], colWidths=[8*cm], rowHeights=[4*mm],
                   style=[("LINEBELOW",(0,0),(0,0),0.5,RAHMEN),
                          ("BOTTOMPADDING",(0,0),(-1,-1),0)])],
        ], colWidths=[PAGE_W - 7*cm]),
    ]]
    unt_table = Table(unt_data, colWidths=[7*cm, PAGE_W - 7*cm])
    unt_table.setStyle(TableStyle([
        ("VALIGN",     (0, 0), (-1, -1), "BOTTOM"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(unt_table)
    story.append(Spacer(1, 1.5*mm))

    doc.build(story)


# ---------------------------------------------------------------------------
# Varianten-Vergleich XLSX Export
# ---------------------------------------------------------------------------

def exportiere_vergleich_xlsx(ziel_pfad: str, pferd: dict, bedarf,
                              varianten: list):
    """
    Exportiert einen Varianten-Vergleich als Excel-Datei.
    varianten: list of (name: str, erg: RationsErgebnis)
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        raise RuntimeError("openpyxl ist nicht installiert.")
    from optimierung import NAEHRSTOFFE

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Varianten-Vergleich"

    header_fill  = PatternFill("solid", fgColor="2E4057")
    ok_fill      = PatternFill("solid", fgColor="D4EDDA")
    warn_fill    = PatternFill("solid", fgColor="FFF3CD")
    crit_fill    = PatternFill("solid", fgColor="F8D7DA")
    header_font  = Font(bold=True, color="FFFFFF")

    # Titel
    ws.cell(1, 1, f"Varianten-Vergleich: {pferd.get('name', '')}").font = Font(bold=True, size=13)
    ws.cell(2, 1, f"Erstellt: {datetime.now().strftime('%d.%m.%Y %H:%M')}")

    # Header-Zeile
    headers = ["Nährstoff", "Einheit", "Bedarf"] + [n for n, _ in varianten]
    for col, h in enumerate(headers, 1):
        c = ws.cell(4, col, h)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center")

    row = 5
    for ist_feld, bed_feld, anzeige, einheit, _, _ in NAEHRSTOFFE:
        bed_val = getattr(bedarf, bed_feld, 0.0) or 0.0
        if bed_val <= 0:
            continue
        ws.cell(row, 1, anzeige)
        ws.cell(row, 2, einheit)
        ws.cell(row, 3, round(bed_val, 4)).alignment = Alignment(horizontal="right")

        for col_idx, (_, erg) in enumerate(varianten):
            v_val = getattr(erg, ist_feld, 0.0) or 0.0
            pct   = (v_val - bed_val) / bed_val * 100 if bed_val else 0
            txt   = f"{pct:+.0f}%"
            c = ws.cell(row, 4 + col_idx, txt)
            c.alignment = Alignment(horizontal="center")
            if pct < -5:
                c.fill = crit_fill
            elif pct > 50:
                c.fill = warn_fill
            else:
                c.fill = ok_fill
        row += 1

    # Spaltenbreiten
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 8
    ws.column_dimensions["C"].width = 12
    for i in range(len(varianten)):
        col_letter = openpyxl.utils.get_column_letter(4 + i)
        ws.column_dimensions[col_letter].width = 20

    wb.save(ziel_pfad)


# ---------------------------------------------------------------------------
# Stallzettel PDF  –  einfacher Handzettel für den Stall
# ---------------------------------------------------------------------------

def export_stallzettel_pdf(
    pferd: dict,
    positionen: list,
    heu_menge: float,
    heu_qualitaet: dict | None,
    heu_verlust_pct: float,
    heu_mahlzeiten: int,
    bedarf,
    ist,
    pfad: str,
):
    """
    Erstellt einen kompakten A4-Stallzettel mit Fütterungsplan.

    Enthält:
    - Pferdename + Datum + Gewicht
    - Heu-Mahlzeiten (Brutto-Menge pro Gabe)
    - Kraftfutter und Ergänzungsmittel mit Menge pro Mahlzeit
    - Kurze Nährstoffübersicht (Energie, Rohprotein, Ca, P)
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm, mm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            HRFlowable,
        )
    except ImportError:
        raise RuntimeError("reportlab ist nicht installiert.")

    import datetime

    DUNKELBLAU = colors.HexColor("#2E4057")
    HELLBLAU   = colors.HexColor("#D0E8FF")
    HELLGRAU   = colors.HexColor("#F5F5F5")
    WEISS      = colors.white

    styles = getSampleStyleSheet()

    def S(base_name, **kw):
        base = styles.get(base_name) or styles["Normal"]
        return ParagraphStyle(f"_SZ_{base_name}_{id(kw)}", parent=base, **kw)

    s_titel  = S("Normal", fontSize=14, textColor=DUNKELBLAU,
                 fontName="Helvetica-Bold", spaceAfter=1*mm)
    s_sub    = S("Normal", fontSize=8,  textColor=colors.grey, spaceAfter=3*mm)
    s_head   = S("Normal", fontSize=9,  textColor=WEISS,
                 fontName="Helvetica-Bold")
    s_body   = S("Normal", fontSize=9,  leading=13)
    s_klein  = S("Normal", fontSize=7.5, textColor=colors.grey, leading=11)

    doc = SimpleDocTemplate(
        pfad,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
    )
    story = []

    # ── Kopfzeile ──────────────────────────────────────────────────────────
    name    = pferd.get("name", "–")
    gewicht = pferd.get("gewicht_kg") or "–"
    datum   = datetime.date.today().strftime("%d.%m.%Y")

    story.append(Paragraph(f"Stallzettel – {name}", s_titel))
    story.append(Paragraph(
        f"Datum: {datum}  |  Gewicht: {gewicht} kg  |  "
        f"Rationsrechner Gurktaler Reit- und Fahrsport",
        s_sub))
    story.append(HRFlowable(width="100%", thickness=1,
                            color=DUNKELBLAU, spaceAfter=4*mm))

    # ── Heu ────────────────────────────────────────────────────────────────
    story.append(Paragraph("Grundfutter (Heu)", s_head.__class__(
        "_heu_head", parent=s_head, textColor=DUNKELBLAU, fontSize=10,
        fontName="Helvetica-Bold", spaceAfter=1*mm)))

    heu_netto  = heu_menge
    heu_brutto = heu_netto * (1 + heu_verlust_pct / 100)
    pro_gabe   = heu_brutto / max(heu_mahlzeiten, 1)
    heu_name   = (heu_qualitaet.get("name", "Heu") if heu_qualitaet else "Heu")

    heu_daten = [
        ["Futtermittel", "Tägl. Menge (netto)", "Verlust", "Gaben/Tag", "Menge/Gabe (brutto)"],
        [heu_name,
         f"{heu_netto:.1f} kg",
         f"{heu_verlust_pct:.0f} %",
         str(heu_mahlzeiten),
         f"{pro_gabe:.2f} kg"],
    ]
    heu_ts = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DUNKELBLAU),
        ("TEXTCOLOR",  (0, 0), (-1, 0), WEISS),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 8.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WEISS, HELLGRAU]),
        ("GRID",       (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
        ("ALIGN",      (1, 0), (-1, -1), "CENTER"),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ])
    story.append(Table(
        heu_daten,
        colWidths=[4.5*cm, 3.5*cm, 2*cm, 2*cm, 4*cm],
        style=heu_ts))
    story.append(Spacer(1, 4*mm))

    # ── Kraft-/Ergänzungsfutter ────────────────────────────────────────────
    if positionen:
        story.append(Paragraph("Kraft- und Ergänzungsfutter", s_head.__class__(
            "_kf_head", parent=s_head, textColor=DUNKELBLAU, fontSize=10,
            fontName="Helvetica-Bold", spaceAfter=1*mm)))

        kf_daten = [["Futtermittel", "Menge/Tag", "Mahlzeiten", "Menge/Gabe"]]
        for fm, menge in positionen:
            fname   = fm.get("name", "–")
            mal     = fm.get("mahlzeiten", 2) or 2
            p_gabe  = menge / max(mal, 1)
            kf_daten.append([
                fname,
                f"{menge * 1000:.0f} g",
                str(mal),
                f"{p_gabe * 1000:.0f} g",
            ])
        kf_ts = TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#4A7C9E")),
            ("TEXTCOLOR",     (0, 0), (-1, 0), WEISS),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 8.5),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WEISS, HELLBLAU]),
            ("GRID",          (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
            ("ALIGN",         (1, 0), (-1, -1), "CENTER"),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ])
        story.append(Table(
            kf_daten,
            colWidths=[6*cm, 3*cm, 3*cm, 4*cm],
            style=kf_ts))
        story.append(Spacer(1, 4*mm))

    # ── Nährstoffübersicht ─────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5,
                            color=colors.HexColor("#AAAAAA"), spaceAfter=3*mm))
    story.append(Paragraph("Nährstoffübersicht (berechnete Ist-Versorgung vs. Bedarf)",
                            s_head.__class__("_naehr_head", parent=s_head,
                                             textColor=DUNKELBLAU, fontSize=10,
                                             fontName="Helvetica-Bold", spaceAfter=1*mm)))

    def _fmt(val):
        if val is None:
            return "–"
        try:
            return f"{float(val):.1f}"
        except (TypeError, ValueError):
            return "–"

    naehr_daten = [
        ["Nährstoff", "Einheit", "Bedarf", "Ist", "Differenz"],
    ]
    felder = [
        ("Energie",     "MJ DE/Tag", bedarf.energie_mj if bedarf else None,
                                     ist.energie_mj    if ist    else None),
        ("Rohprotein",  "g/Tag",     bedarf.rp_g if bedarf else None,
                                     ist.rohprotein_g    if ist    else None),
        ("Calcium",     "g/Tag",     bedarf.calcium_g if bedarf else None,
                                     ist.calcium_g    if ist    else None),
        ("Phosphor",    "g/Tag",     bedarf.phosphor_g if bedarf else None,
                                     ist.phosphor_g    if ist    else None),
        ("Magnesium",   "g/Tag",     bedarf.magnesium_g if bedarf else None,
                                     ist.magnesium_g    if ist    else None),
    ]
    for label, einheit, b_val, i_val in felder:
        if b_val is not None and i_val is not None:
            diff = i_val - b_val
            diff_str = f"{diff:+.1f}"
        else:
            diff_str = "–"
        naehr_daten.append([
            label, einheit, _fmt(b_val), _fmt(i_val), diff_str,
        ])

    naehr_ts = TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), DUNKELBLAU),
        ("TEXTCOLOR",     (0, 0), (-1, 0), WEISS),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 8.5),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WEISS, HELLGRAU]),
        ("GRID",          (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
        ("ALIGN",         (1, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ])
    story.append(Table(
        naehr_daten,
        colWidths=[3.5*cm, 2.5*cm, 3*cm, 3*cm, 4*cm],
        style=naehr_ts))

    # ── Notizfeld ──────────────────────────────────────────────────────────
    story.append(Spacer(1, 5*mm))
    story.append(HRFlowable(width="100%", thickness=0.5,
                            color=colors.HexColor("#AAAAAA"), spaceAfter=3*mm))
    story.append(Paragraph("Notizen / Besonderheiten:", s_body))
    story.append(Spacer(1, 2*cm))
    story.append(HRFlowable(width="100%", thickness=0.3,
                            color=colors.HexColor("#CCCCCC")))
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="100%", thickness=0.3,
                            color=colors.HexColor("#CCCCCC")))
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph(
        "Erstellt mit Gurktaler Rationsrechner  •  Nur für den internen Gebrauch",
        s_klein))

    doc.build(story)
