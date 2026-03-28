"""
Export-Modul: PDF und XLSX-Ausgabe der Rationsauswertung
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Status-Block Hilfsfunktion (für alle Export-Formate)
# ---------------------------------------------------------------------------

def _status_block(pferd: dict, ration_meta: dict, page_width, styles) -> list:
    """
    Gibt einen farbigen Status-Block als Liste von Flowables zurück.
    ration_meta: dict mit keys status, kommentar, geaendert_am
    """
    try:
        from reportlab.platypus import Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import cm, mm
    except ImportError:
        return []

    STATUS_FARBEN = {
        "Ist":    (colors.HexColor("#D4EDDA"), colors.HexColor("#1A5C2E")),
        "Plan":   (colors.HexColor("#FFF3CD"), colors.HexColor("#7D5A00")),
        "Archiv": (colors.HexColor("#E9ECEF"), colors.HexColor("#444444")),
    }
    STATUS_LABELS = {
        "Ist":    "\u2713  IST-RATION",
        "Plan":   "\U0001f4cb  EMPFEHLUNG / PLAN",
        "Archiv": "\U0001f4c1  ARCHIVDOKUMENT",
    }
    STATUS_HINWEISE = {
        "Ist":    "Diese Ration entspricht dem aktuell gef\u00fctterten Ist-Zustand.",
        "Plan":   "Diese Ration ist eine Beratungsempfehlung \u2014 noch nicht umgesetzt.",
        "Archiv": "Dieses Dokument zeigt einen fr\u00fcheren F\u00fctterungszustand (Archiv).",
    }

    status    = ration_meta.get("status", "Ist")
    bg, fg    = STATUS_FARBEN.get(status, STATUS_FARBEN["Ist"])
    label     = STATUS_LABELS.get(status, status)
    hinweis   = STATUS_HINWEISE.get(status, "")
    kommentar = ration_meta.get("kommentar", "") or ""
    datum     = (ration_meta.get("geaendert_am", "")[:10]
                 .replace("-", ".") or "\u2014")

    s_status = ParagraphStyle("_sst", fontName="Helvetica-Bold",
                              fontSize=11, textColor=fg)
    s_info   = ParagraphStyle("_si",  fontName="Helvetica",
                              fontSize=8.5, textColor=fg, leading=12)

    zeile2 = f"Datum: {datum}"
    if kommentar:
        zeile2 += f"  |  {kommentar}"

    block = Table([
        [Paragraph(label, s_status),
         Paragraph(f"{hinweis}<br/>{zeile2}", s_info)],
    ], colWidths=[5.5*cm, page_width - 5.5*cm],
       rowHeights=[14*mm])
    block.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",   (0, 0), (0, -1),  8),
        ("RIGHTPADDING",  (-1, 0), (-1, -1), 8),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEABOVE",     (0, 0), (-1, 0),  1.5, fg),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, fg),
    ]))
    return [block, Spacer(1, 3*mm)]


# ---------------------------------------------------------------------------
# XLSX Export
# ---------------------------------------------------------------------------

def export_xlsx(pferd: dict, bedarf, ist, differenz,
                positionen: list, ziel_pfad: str,
                ration_meta: dict = None):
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

    # Status-Kopfzeile (wenn Rations-Metadaten vorhanden)
    start_row = 1
    if ration_meta:
        from openpyxl.styles import PatternFill as _PF, Font as _FNT, Alignment as _AL
        _STATUS_FILLS = {
            "Ist":    ("D4EDDA", "1A5C2E"),
            "Plan":   ("FFF3CD", "7D5A00"),
            "Archiv": ("E9ECEF", "444444"),
        }
        _STATUS_TEXT = {
            "Ist":    "IST-RATION",
            "Plan":   "EMPFEHLUNG / PLAN \u2014 NOCH NICHT UMGESETZT",
            "Archiv": "ARCHIVDOKUMENT",
        }
        _status    = ration_meta.get("status", "Ist")
        _bg, _fg   = _STATUS_FILLS.get(_status, _STATUS_FILLS["Ist"])
        _label     = _STATUS_TEXT.get(_status, _status)
        _kommentar = ration_meta.get("kommentar", "") or ""
        _datum     = ration_meta.get("geaendert_am", "")[:10].replace("-", ".") or "\u2014"
        _num_sp    = 7
        ws["A1"] = _label
        ws["A1"].fill = _PF("solid", fgColor=_bg)
        ws["A1"].font = _FNT(bold=True, color=_fg, size=11)
        ws["A1"].alignment = _AL(vertical="center")
        ws.row_dimensions[1].height = 22
        ws["A2"] = f"Datum: {_datum}" + (f"  |  {_kommentar}" if _kommentar else "")
        ws["A2"].fill = _PF("solid", fgColor=_bg)
        ws["A2"].font = _FNT(color=_fg, size=9)
        ws["A2"].alignment = _AL(vertical="center")
        ws.row_dimensions[2].height = 16
        ws.merge_cells(f"A1:{chr(64 + _num_sp)}1")
        ws.merge_cells(f"A2:{chr(64 + _num_sp)}2")
        start_row = 3

    row = start_row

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
            return "âœ“ gedeckt"
        if positiv_gut:
            return "âœ“ Ã¼ber Bedarf" if diff_val > 0 else "âš  Unterversorgung"
        return "âš  Ã¼ber Limit" if diff_val > 0 else "âœ“ unter Limit"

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
        ("NSC (StÃ¤rke+Zucker)", "% TS",  bedarf.nsc_max_pct,        ist.nsc_pct_von_ts,   False),
    ]

    for name, einheit, bed_val, ist_val, pos_gut in kennzahlen:
        if bed_val is None:
            row = schreibe_zeile(row, [
                name, einheit, "â€“", f"{ist_val:.1f}", "â€“", "â€“", "informativ"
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
# PDF Export — Hilfsfunktion (Rationsseite als Flowable-Liste)
# ---------------------------------------------------------------------------

def _baue_rations_seite(pferd: dict, bedarf, ist, differenz,
                         positionen: list, ration_meta,
                         PAGE_W, styles,
                         vergleich_positionen=None):
    """
    Baut eine vollständige Rationsseite als Liste von Flowables.
    vergleich_positionen: wenn übergeben, werden Futtermittel farblich markiert.
    """
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

    story = []

    # Farben
    DUNKELBLAU  = colors.HexColor("#2E4057")
    HELLBLAU    = colors.HexColor("#4A90D9")
    HELLBLAU_BG = colors.HexColor("#EAF3FB")   # dezentes Blau fÃ¼r Bedarf-Spalte
    HELLGRUEN_BG= colors.HexColor("#EAF7EE")   # dezentes GrÃ¼n fÃ¼r Ist-Spalte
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

    # â”€â”€ Kopfzeile â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(Paragraph("Pferde-Rationsauswertung", style_title))
    story.append(Paragraph(
        f"Erstellt am {datetime.now().strftime('%d.%m.%Y %H:%M')} &nbsp;|&nbsp; "
        f"Pferd: <b>{pferd.get('name','')}</b>",
        style_normal))
    story.append(Spacer(1, 0.2*cm))

    # Status-Block (wenn Rations-Metadaten übergeben wurden)
    if ration_meta:
        story += _status_block(pferd, ration_meta, PAGE_W, styles)

    # â”€â”€ Pferdedaten-Kasten â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(Paragraph("Pferdeinfo", style_h2))
    kgw         = pferd.get("gewicht_kg") or 0
    stockmass   = pferd.get("stockmass_cm") or 0
    nutzung     = pferd.get("nutzung") or "â€“"
    rasse       = pferd.get("rasse_typ") or "â€“"
    besitzer    = pferd.get("kunden_name") or pferd.get("besitzer") or "â€“"
    diag_raw    = pferd.get("diagnosen") or ""
    diag_liste  = [d.strip() for d in diag_raw.split(",") if d.strip()]
    diag_txt    = ", ".join(diag_liste) if diag_liste else "keine"

    # KÃ¶rperindex
    if stockmass and stockmass >= 50:
        ki = kgw / (stockmass / 100.0) ** 2
        ki_txt = f"{ki:.0f} kg/mÂ²"
    else:
        ki_txt = "â€“"

    pinfo_data = [
        ["Besitzer / Betrieb", besitzer,  "Rasse / Typ",    rasse],
        ["Gewicht",            f"{kgw:.0f} kg",
         "StockmaÃŸ",           f"{stockmass:.0f} cm" if stockmass else "â€“"],
        ["KÃ¶rperindex (KI)",   ki_txt,    "Nutzung",        nutzung],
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

    # â”€â”€ Futterration â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(Paragraph("Futterration (pro Tag)", style_h2))
    pos_header = ["Futtermittel",
                  "Verabreicht (kg)",
                  "Aufgenommen (kg)",
                  "TS (kg)",
                  "Energie (MJ)",
                  "RP (g)"]
    # Vergleichs-Dict für Farbmarkierung der Futterliste
    vergleich_dict = {p.name: p.menge_kg for p in (vergleich_positionen or [])}
    ist_seite = ration_meta and ration_meta.get("status") == "Ist"
    pos_data = [pos_header]
    zeil_farben = []
    for pos in positionen:
        tm = pos.menge_kg * (1 - pos.wassergehalt_pct / 100)
        verabreicht = getattr(pos, "menge_verabreicht_kg", None) or pos.menge_kg
        verlust     = getattr(pos, "verlust_pct", 0) or 0
        aufgenommen = pos.menge_kg
        if verlust > 0:
            fm_cell = f"{aufgenommen:.2f}\n(âˆ’{verlust:.0f}% Verlust)"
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
        # Zeilenfarbe für Vorher/Nachher-Vergleich
        if vergleich_positionen is not None:
            if pos.name not in vergleich_dict:
                zeil_farben.append(
                    colors.HexColor("#F8D7DA") if ist_seite
                    else colors.HexColor("#D4EDDA"))
            elif abs(pos.menge_kg - vergleich_dict[pos.name]) > 0.01:
                zeil_farben.append(colors.HexColor("#FFF3CD"))
            else:
                zeil_farben.append(colors.white)
        else:
            zeil_farben.append(None)

    col_w = [6.5*cm, 2.2*cm, 2.5*cm, 2*cm, 2.3*cm, 2*cm]
    pos_table = Table(pos_data, colWidths=col_w)
    ts_pos = [
        ("BACKGROUND",     (0, 0), (-1, 0), HELLBLAU),
        ("TEXTCOLOR",      (0, 0), (-1, 0), colors.white),
        ("FONTNAME",       (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID",           (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("FONTSIZE",       (0, 0), (-1, -1), 8),
        ("ALIGN",          (1, 0), (-1, -1), "CENTER"),
        ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",     (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 1.5),
    ]
    if all(f is None for f in zeil_farben):
        ts_pos.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRAU]))
    else:
        for _i, _f in enumerate(zeil_farben, 1):
            ts_pos.append(("BACKGROUND", (0, _i), (-1, _i),
                           _f if _f is not None else
                           (colors.white if _i % 2 == 1 else GRAU)))
    pos_table.setStyle(TableStyle(ts_pos))
    story.append(pos_table)

    # Legende
    story.append(Spacer(1, 0.1*cm))
    story.append(Paragraph(
        "FM = Frischmasse (wie vorgelegt)  Â·  TS = Trockenmasse (Wassergehalt abgezogen)  Â·  "
        "RP = Rohprotein  Â·  MJ ME = Megajoule umsetzbare Energie",
        style_klein))
    story.append(Spacer(1, 0.2*cm))

    # â”€â”€ NÃ¤hrstoffvergleich â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(Paragraph("NÃ¤hrstoffvergleich: Bedarf vs. Ist", style_h2))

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
        ("Biotin",              "Âµg/Tag",  bedarf.biotin_mcg,      ist.biotin_mcg),
        ("NSC (StÃ¤rke+Zucker)", "% TS",    bedarf.nsc_max_pct,     ist.nsc_pct_von_ts),
    ]

    row_colors_bed = []
    row_colors_ist = []
    row_colors_status = []
    mangel_vorhanden = False
    for name, einheit, bed_val, ist_val in kennzahlen:
        if bed_val is None:
            vergl_data.append([name, einheit, "â€“", f"{ist_val:.1f}", "â€“", "informativ"])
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
            status_str = "âœ“ OK" if ok else "âš  Ã¼ber Limit"
            name_display = name
        else:
            ok = diff >= 0
            if ok:
                status_str = "âœ“ gedeckt"
                name_display = name
            else:
                status_str = "âš  Mangel *"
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

    # FuÃŸnote MÃ¤ngel
    if mangel_vorhanden:
        story.append(Spacer(1, 0.1*cm))
        story.append(Paragraph(
            "* MÃ¤ngel kÃ¶nnen in der Regel durch gezielte NahrungsergÃ¤nzung (Supplementierung) "
            "behoben werden â€“ Auswahl und Dosierung bitte mit Tierarzt oder "
            "FÃ¼tterungsberater abstimmen.",
            style_klein))

    # â”€â”€ FuÃŸzeile â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        "Berechnung nach GfE-Empfehlungen. Alle Angaben ohne GewÃ¤hr. "
        "Bitte mit Tierarzt oder FÃ¼tterungsberater absprechen.",
        ParagraphStyle("footer", parent=styles["Normal"],
                       fontSize=7, textColor=colors.grey)))

    return story


# ---------------------------------------------------------------------------
# Vorher/Nachher PDF — Teil 1: Änderungs-Übersicht
# ---------------------------------------------------------------------------

def _baue_aenderungs_uebersicht(pos_ist, pos_plan,
                                  ist_ist, ist_plan, bedarf,
                                  styles, PAGE_W):
    """
    Erzeugt eine kompakte 'Was ändert sich?'-Box für Seite 2 des
    Vorher/Nachher-Exports. Gibt Liste von Flowables zurück.
    """
    from reportlab.lib import colors
    from reportlab.lib.units import cm, mm
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

    DUNKELBLAU = colors.HexColor("#2E4057")
    GRUEN_BG   = colors.HexColor("#D4EDDA")
    ROT_BG     = colors.HexColor("#F8D7DA")
    GELB_BG    = colors.HexColor("#FFF3CD")
    WEISS      = colors.white

    s_kopf = ParagraphStyle("_ak_h", fontName="Helvetica-Bold",
                             fontSize=10, textColor=WEISS)
    s_lab  = ParagraphStyle("_ak_l", fontName="Helvetica-Bold",
                             fontSize=9, leading=12)
    s_val  = ParagraphStyle("_ak_v", fontSize=9, leading=12)
    s_hint = ParagraphStyle("_ak_i", fontSize=8,
                             textColor=colors.grey, leading=11)

    flowables = []

    # ── Kopf-Balken
    kopf = Table(
        [[Paragraph("  Was ändert sich? — Übersicht der Anpassungen", s_kopf)]],
        colWidths=[PAGE_W], rowHeights=[10*mm]
    )
    kopf.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DUNKELBLAU),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
    ]))
    flowables.append(kopf)
    flowables.append(Spacer(1, 2*mm))

    # ── Futtermittel-Änderungen
    ist_dict  = {p.name: p.menge_kg for p in pos_ist}
    plan_dict = {p.name: p.menge_kg for p in pos_plan}
    aenderungen = []

    for name, menge in ist_dict.items():
        if name not in plan_dict:
            aenderungen.append(("entfernt", name, menge, None))

    for name, menge_plan in plan_dict.items():
        if name in ist_dict:
            menge_ist = ist_dict[name]
            if abs(menge_plan - menge_ist) > 0.01:
                aenderungen.append(("geaendert", name, menge_ist, menge_plan))
        else:
            aenderungen.append(("neu", name, None, menge_plan))

    if aenderungen:
        _wh = {"fontName": "Helvetica-Bold", "fontSize": 9, "textColor": WEISS}
        fm_header = [
            Paragraph("Futtermittel",     ParagraphStyle("_ak_fh1", **_wh)),
            Paragraph("Änderung",         ParagraphStyle("_ak_fh2", **_wh)),
            Paragraph("Vorher (kg/Tag)",  ParagraphStyle("_ak_fh3", **_wh)),
            Paragraph("Nachher (kg/Tag)", ParagraphStyle("_ak_fh4", **_wh)),
        ]
        fm_data = [fm_header]
        fm_styles = [
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
            ("FONTSIZE",      (0, 0), (-1, -1), 9),
            ("GRID",          (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",    (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]
        for i, (art, name, alt, neu) in enumerate(aenderungen, 1):
            if art == "neu":
                farbe   = GRUEN_BG
                art_txt = "✚ NEU"
                alt_txt = "—"
                neu_txt = f"{neu:.2f}"
            elif art == "entfernt":
                farbe   = ROT_BG
                art_txt = "✕ ENTFERNT"
                alt_txt = f"{alt:.2f}"
                neu_txt = "—"
            else:
                farbe   = GELB_BG
                delta   = neu - alt
                pfeil   = "▲" if delta > 0 else "▼"
                art_txt = f"{pfeil} {abs(delta):.2f} kg"
                alt_txt = f"{alt:.2f}"
                neu_txt = f"{neu:.2f}"
            fm_data.append([
                Paragraph(name,    s_val),
                Paragraph(art_txt, s_lab),
                Paragraph(alt_txt, s_val),
                Paragraph(neu_txt, s_val),
            ])
            fm_styles.append(("BACKGROUND", (0, i), (-1, i), farbe))
        fm_table = Table(fm_data, colWidths=[8.0*cm, 3.0*cm, 3.0*cm, 3.6*cm])
        fm_table.setStyle(TableStyle(fm_styles))
        flowables.append(fm_table)
    else:
        flowables.append(Paragraph(
            "  Keine Änderungen an den Futtermitteln.", s_hint))

    flowables.append(Spacer(1, 3*mm))

    # ── Nährstoff-Schlüsselwerte: Vorher vs. Nachher
    naehr_vergleich = [
        ("Energie",    "MJ/Tag",
         ist_ist.energie_mj,   ist_plan.energie_mj,   bedarf.energie_mj),
        ("Rohprotein", "g/Tag",
         ist_ist.rohprotein_g, ist_plan.rohprotein_g,  bedarf.rp_g),
        ("Selen",      "mg/Tag",
         ist_ist.selen_mg,     ist_plan.selen_mg,      bedarf.selen_mg),
        ("Kupfer",     "mg/Tag",
         ist_ist.kupfer_mg,    ist_plan.kupfer_mg,     bedarf.kupfer_mg),
        ("Vit. E",     "mg/Tag",
         ist_ist.vit_e_mg,     ist_plan.vit_e_mg,      bedarf.vit_e_mg),
        ("Ca:P", "Ratio",
         (ist_ist.calcium_g / ist_ist.phosphor_g if ist_ist.phosphor_g > 0 else 0),
         (ist_plan.calcium_g / ist_plan.phosphor_g if ist_plan.phosphor_g > 0 else 0),
         None),
    ]
    if bedarf.nsc_max_pct:
        naehr_vergleich.append(
            ("NSC", "% TS",
             ist_ist.nsc_pct_von_ts, ist_plan.nsc_pct_von_ts,
             bedarf.nsc_max_pct))

    _wh2 = {"fontName": "Helvetica-Bold", "fontSize": 9, "textColor": WEISS}
    n_hdr = [
        Paragraph("Nährstoff", ParagraphStyle("_ak_nh1", **_wh2)),
        Paragraph("Vorher",    ParagraphStyle("_ak_nh2", **_wh2)),
        Paragraph("Nachher",   ParagraphStyle("_ak_nh3", **_wh2)),
        Paragraph("Bedarf",    ParagraphStyle("_ak_nh4", **_wh2)),
        Paragraph("Trend",     ParagraphStyle("_ak_nh5", **_wh2)),
    ]
    n_data   = [n_hdr]
    n_styles = [
        ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#4A90D9")),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("GRID",          (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("ALIGN",         (1, 0), (-1, -1), "CENTER"),
    ]

    for i, (name, einheit, ist_v, plan_v, bed_v) in enumerate(naehr_vergleich, 1):
        if bed_v is not None and bed_v > 0:
            abstand_ist  = abs(ist_v  - bed_v) / bed_v
            abstand_plan = abs(plan_v - bed_v) / bed_v
            if abstand_plan < abstand_ist - 0.03:
                trend    = "▲ besser"
                trend_bg = GRUEN_BG
            elif abstand_plan > abstand_ist + 0.03:
                trend    = "▼ schlechter"
                trend_bg = ROT_BG
            else:
                trend    = "→ gleich"
                trend_bg = colors.white
        else:
            delta    = plan_v - ist_v
            pfeil_t  = "▲" if delta > 0 else "▼"
            trend    = f"{pfeil_t} {abs(delta):.1f}"
            trend_bg = GELB_BG

        if einheit == "Ratio":
            ist_str  = f"{ist_v:.2f}:1"
            plan_str = f"{plan_v:.2f}:1"
            bed_str  = "1.5–2.5:1"
        elif einheit in ("mg/Tag", "mg"):
            ist_str  = f"{ist_v:.1f}"
            plan_str = f"{plan_v:.1f}"
            bed_str  = f"{bed_v:.1f}" if bed_v else "—"
        else:
            ist_str  = f"{ist_v:.1f}"
            plan_str = f"{plan_v:.1f}"
            bed_str  = f"{bed_v:.1f}" if bed_v else "—"

        row_bg = colors.white if i % 2 == 1 else colors.HexColor("#F5F5F0")
        n_data.append([
            Paragraph(f"{name} ({einheit})", s_val),
            Paragraph(ist_str,  s_val),
            Paragraph(plan_str, s_val),
            Paragraph(bed_str,  s_val),
            Paragraph(trend,    s_lab),
        ])
        n_styles.append(("BACKGROUND", (0, i), (3, i), row_bg))
        n_styles.append(("BACKGROUND", (4, i), (4, i), trend_bg))

    n_table = Table(n_data, colWidths=[4.5*cm, 2.8*cm, 2.8*cm, 2.8*cm, 4.7*cm])
    n_table.setStyle(TableStyle(n_styles))
    flowables.append(n_table)
    flowables.append(Spacer(1, 2*mm))

    # Legende
    flowables.append(Paragraph(
        "✚ Grün = neu hinzugefügt  |  ✕ Rot = entfernt"
        "  |  ▲▼ Gelb = Menge geändert"
        "      Trend: ▲ besser = näher am GfE-Bedarf",
        ParagraphStyle("_ak_leg", fontSize=7.5, textColor=colors.grey, leading=11),
    ))

    return flowables


# ---------------------------------------------------------------------------
# Vorher/Nachher PDF — Teil 2: Hauptfunktion
# ---------------------------------------------------------------------------

def export_vorher_nachher_pdf(pferd: dict, bedarf,
                               ist_ist, positionen_ist, ration_meta_ist,
                               ist_plan, positionen_plan, ration_meta_plan,
                               differenz_ist, differenz_plan,
                               ziel_pfad: str):
    """
    2-seitiger Vorher/Nachher-Export:
      Seite 1 = IST-Ration (mit Markierungen was sich ändert)
      Seite 2 = Änderungs-Übersicht + PLAN-Ration
    Ausgelegt für Duplexdruck (beidseitig, lange Seite).
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, PageBreak, Paragraph, Spacer
        from reportlab.lib import colors
    except ImportError:
        raise RuntimeError("reportlab ist nicht installiert.")

    PAGE_W = A4[0] - 1.5*cm - 1.5*cm
    doc = SimpleDocTemplate(ziel_pfad, pagesize=A4,
                            leftMargin=1.5*cm, rightMargin=1.5*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()

    # Seite 1 — IST-Ration mit Markierungen (was verschwindet im Plan)
    story = _baue_rations_seite(
        pferd, bedarf, ist_ist, differenz_ist,
        positionen_ist, ration_meta_ist, PAGE_W, styles,
        vergleich_positionen=positionen_plan,
    )

    story.append(PageBreak())

    # Seite 2 — Änderungs-Übersicht (oben) + PLAN-Ration
    story += _baue_aenderungs_uebersicht(
        positionen_ist, positionen_plan,
        ist_ist, ist_plan, bedarf, styles, PAGE_W,
    )
    story += _baue_rations_seite(
        pferd, bedarf, ist_plan, differenz_plan,
        positionen_plan, ration_meta_plan, PAGE_W, styles,
        vergleich_positionen=positionen_ist,
    )

    # Druckhinweis als Fußzeile
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        "Dieses Dokument bitte beidseitig drucken: "
        "Vorderseite = Ist-Zustand  |  Rückseite = Empfehlung",
        ParagraphStyle("_vn_fuss", parent=styles["Normal"],
                       fontSize=7.5, textColor=colors.grey),
    ))

    doc.build(story)


# ---------------------------------------------------------------------------
# PDF Export — thin wrapper (delegiert an _baue_rations_seite)
# ---------------------------------------------------------------------------

def export_pdf(pferd: dict, bedarf, ist, differenz,
               positionen: list, ziel_pfad: str,
               ration_meta: dict = None):
    """Exportiert die Rationsauswertung als PDF."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate
    except ImportError:
        raise RuntimeError("reportlab ist nicht installiert.")

    PAGE_W = A4[0] - 1.5*cm - 1.5*cm
    doc = SimpleDocTemplate(ziel_pfad, pagesize=A4,
                            leftMargin=1.5*cm, rightMargin=1.5*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()
    story = _baue_rations_seite(pferd, bedarf, ist, differenz, positionen,
                                 ration_meta, PAGE_W, styles)
    doc.build(story)


# ---------------------------------------------------------------------------
# Erhebungsblatt  â€“  druckbares Leerformular (A4)
# ---------------------------------------------------------------------------

def export_erhebungsblatt_pdf(ziel_pfad: str):
    """
    Erstellt ein druckbares A4-Leerformular zur Ist-Status-Erhebung im Stall.
    Kein Pferd-Objekt nÃ¶tig â€“ alle Felder sind zum HandausfÃ¼llen vorgesehen.
    Optimiert fÃ¼r 2-seitigen Druck (doppelseitig = 1 Blatt Papier).
    Seite 1: Abschnitte 1â€“4 (Pferd, Gesundheit, Haltung, Weide)
    Seite 2: Abschnitte 5â€“8 (Grundfutter, Kraftfutter, Beobachtungen, Notizen)
    v2: grÃ¶ÃŸere Schrift (10pt), flache Tabellen mit LINEBELOW (kein nested-Table-Bug).
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm, mm
        from reportlab.lib.enums import TA_CENTER, TA_RIGHT
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            HRFlowable, PageBreak,
        )
        from datetime import datetime
    except ImportError:
        raise RuntimeError("reportlab ist nicht installiert.")

    DUNKELBLAU = colors.HexColor("#2E4057")
    HELLBLAU   = colors.HexColor("#D0E8FF")
    HELLGRAU   = colors.HexColor("#F5F5F0")
    RAHMEN     = colors.HexColor("#9BAAB8")
    AKZENT     = colors.HexColor("#88C7FF")
    WEISS      = colors.white

    PAGE_W = A4[0] - 1.7*cm - 1.7*cm   # = 17.60 cm nutzbar

    styles = getSampleStyleSheet()

    def S(name, **kw):
        base = styles.get(name) or styles["Normal"]
        return ParagraphStyle(f"_EB_{name}_{id(kw)}", parent=base, **kw)

    s_sekt  = S("Normal", fontSize=10, textColor=WEISS,
                fontName="Helvetica-Bold", spaceAfter=0, spaceBefore=0)
    s_label = S("Normal", fontSize=10, leading=14)
    s_klein = S("Normal", fontSize=8,  textColor=colors.grey, leading=11)
    s_hint  = S("Normal", fontSize=8.5, textColor=DUNKELBLAU, leading=12)
    s_tabk  = S("Normal", fontSize=8.5, fontName="Helvetica-Bold", leading=11)
    s_foot  = S("Normal", fontSize=7.5, textColor=colors.grey)

    doc = SimpleDocTemplate(
        ziel_pfad, pagesize=A4,
        leftMargin=1.7*cm, rightMargin=1.7*cm,
        topMargin=1.5*cm, bottomMargin=1.8*cm,
    )

    datum = datetime.now().strftime("%d.%m.%Y")

    # ------------------------------------------------------------------
    # Hilfsfunktionen
    # ------------------------------------------------------------------
    def sektion(text, nummer=""):
        lab = f"  {nummer}  {text}" if nummer else f"  {text}"
        t = Table([[Paragraph(lab, s_sekt)]],
                  colWidths=[PAGE_W], rowHeights=[9*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), DUNKELBLAU),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",    (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        return t

    def linie(breite=None, farbe=RAHMEN, dicke=0.4):
        return HRFlowable(width=breite or PAGE_W, thickness=dicke,
                          color=farbe, spaceAfter=1*mm, spaceBefore=0)

    def cb(label):
        """Checkbox-Zeichen + Label als Inline-Markup."""
        return f'<font size="11">\u25a1</font> {label}'

    def cbz(*optionen, pre=""):
        """Paragraph-Zeile mit Checkboxen."""
        parts = ([f"<b>{pre}</b>"] if pre else []) + [cb(o) for o in optionen]
        return Paragraph("    ".join(parts), s_label)

    def grid(spalten, zeilen, col_breiten, zeilenhoehe=11*mm):
        """AusfÃ¼llbare Tabelle mit beschrifteten KÃ¶pfen."""
        hdr  = [Paragraph(sp, s_tabk) for sp in spalten]
        data = [hdr] + [[""] * len(spalten) for _ in range(zeilen)]
        t = Table(data, colWidths=col_breiten,
                  rowHeights=[7*mm] + [zeilenhoehe] * zeilen)
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1,  0), HELLBLAU),
            ("FONTNAME",      (0, 0), (-1,  0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 9),
            ("GRID",          (0, 0), (-1, -1), 0.5, RAHMEN),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WEISS, HELLGRAU]),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",    (0, 1), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 2),
        ]))
        return t

    # ------------------------------------------------------------------
    story = []

    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    # SEITE 1
    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•

    # â”€â”€ Logo-Balken  (4.5 + 8.6 + 4.5 = 17.6 cm) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    logo = Table([[
        Paragraph("Rationsrechner f\u00fcr Pferde",
                  S("Normal", fontSize=11, textColor=AKZENT,
                    fontName="Helvetica-Bold")),
        Paragraph("Pferde-F\u00fctterungs-Erhebungsblatt",
                  S("Normal", fontSize=16, textColor=WEISS,
                    fontName="Helvetica-Bold", alignment=TA_CENTER)),
        Paragraph(f"Formular {datum}",
                  S("Normal", fontSize=9, textColor=AKZENT,
                    alignment=TA_RIGHT)),
    ]], colWidths=[4.5*cm, 8.6*cm, 4.5*cm], rowHeights=[12*mm])
    logo.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), DUNKELBLAU),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",  (0, 0), (0,  -1), 6),
        ("RIGHTPADDING", (-1,0), (-1, -1), 6),
    ]))
    story.append(logo)
    story.append(Spacer(1, 2*mm))

    # â”€â”€ Meta-Zeile  (3.8 + 4.8 + 0.3 + 2.4 + 5.5 + 0.8 = 17.6 cm) â”€â”€
    meta = Table([[
        Paragraph("Datum der Erhebung:", s_label), "",
        "",
        Paragraph("Erhoben von:", s_label), "",
        Paragraph("Seite __/2", s_klein),
    ]], colWidths=[3.8*cm, 4.8*cm, 0.3*cm, 2.4*cm, 5.5*cm, 0.8*cm],
       rowHeights=[10*mm])
    meta.setStyle(TableStyle([
        ("LINEBELOW",     (1, 0), (1, 0), 0.6, RAHMEN),
        ("LINEBELOW",     (4, 0), (4, 0), 0.6, RAHMEN),
        ("VALIGN",        (0, 0), (-1,-1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1,-1), 2),
    ]))
    story.append(meta)
    story.append(linie(dicke=1.0, farbe=DUNKELBLAU))
    story.append(Spacer(1, 1*mm))

    # â•â• 1  PFERD & BETRIEB â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Pferd & Betrieb", "1"))
    story.append(Spacer(1, 2.5*mm))

    # Zeile 1: Name | Besitzer  (3.5 + 6.4 + 3.5 + 4.2 = 17.6)
    r1 = Table([[
        Paragraph("Name des Pferdes:", s_label), "",
        Paragraph("Besitzer / Betrieb:", s_label), "",
    ]], colWidths=[3.5*cm, 6.4*cm, 3.5*cm, 4.2*cm], rowHeights=[10*mm])
    r1.setStyle(TableStyle([
        ("LINEBELOW",     (1,0),(1,0),0.6,RAHMEN),
        ("LINEBELOW",     (3,0),(3,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(r1); story.append(Spacer(1, 2*mm))

    # Zeile 2: Rasse | Stallort  (3.0 + 6.8 + 3.0 + 4.8 = 17.6)
    r2 = Table([[
        Paragraph("Rasse / Typ:", s_label), "",
        Paragraph("Stall / Standort:", s_label), "",
    ]], colWidths=[3.0*cm, 6.8*cm, 3.0*cm, 4.8*cm], rowHeights=[10*mm])
    r2.setStyle(TableStyle([
        ("LINEBELOW",     (1,0),(1,0),0.6,RAHMEN),
        ("LINEBELOW",     (3,0),(3,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(r2); story.append(Spacer(1, 2*mm))

    # Zeile 3a: Gewicht | Alter  (3.2 + 4.0 + 0.8 + 2.0 + 4.0 + 3.6 = 17.6)
    r3a = Table([[
        Paragraph("K\u00f6rpergewicht:", s_label), "",
        Paragraph("kg", s_klein),
        Paragraph("Alter:", s_label), "",
        Paragraph("Jahre", s_klein),
    ]], colWidths=[3.2*cm, 4.0*cm, 0.8*cm, 2.0*cm, 4.0*cm, 3.6*cm],
       rowHeights=[10*mm])
    r3a.setStyle(TableStyle([
        ("LINEBELOW",     (1,0),(1,0),0.6,RAHMEN),
        ("LINEBELOW",     (4,0),(4,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(r3a); story.append(Spacer(1, 2*mm))

    # Zeile 3b: BCS | StockmaÃŸ  (2.8 + 2.2 + 0.6 + 2.8 + 2.2 + 7.0 = 17.6)
    r3b = Table([[
        Paragraph("BCS (1\u20139):", s_label), "",
        "",
        Paragraph("Stockma\u00df:", s_label), "",
        Paragraph("cm  (optional, f\u00fcr Rassenindex-Berechnung)", s_klein),
    ]], colWidths=[2.8*cm, 2.2*cm, 0.6*cm, 2.8*cm, 2.2*cm, 7.0*cm],
       rowHeights=[10*mm])
    r3b.setStyle(TableStyle([
        ("LINEBELOW",     (1,0),(1,0),0.6,RAHMEN),
        ("LINEBELOW",     (4,0),(4,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(r3b); story.append(Spacer(1, 2.5*mm))

    story.append(cbz("Stute", "Hengst", "Wallach", pre="Geschlecht:"))
    story.append(Spacer(1, 2*mm))
    story.append(cbz("Rente / Haltung", "Freizeitreiten",
                     "Leichte Arbeit (< 1 h/Tag)",
                     "Mittlere Arbeit (1\u20132 h/Tag)",
                     "Schwere Arbeit (> 2 h/Tag)", pre="Nutzung:"))
    story.append(Spacer(1, 2.5*mm))

    # Tr\xe4chtigkeit / Laktation  (2.8+5.0+2.0+0.4+2.8+4.6 = 17.6)
    tl = Table([[
        Paragraph("<b>Tr\u00e4chtigkeit:</b>", s_label),
        Paragraph(f"  {cb('nein')}    {cb('ja \u2013 Monat:')}", s_label), "",
        "",
        Paragraph("<b>Laktation:</b>", s_label),
        Paragraph(f"  {cb('nein')}    {cb('ja \u2013 Monat:')}", s_label),
    ]], colWidths=[2.8*cm, 5.0*cm, 2.0*cm, 0.4*cm, 2.8*cm, 4.6*cm],
       rowHeights=[10*mm])
    tl.setStyle(TableStyle([
        ("LINEBELOW",     (2,0),(2,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(tl); story.append(Spacer(1, 3*mm))

    # â•â• 2  GESUNDHEIT â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Gesundheit & besondere Diagnosen", "2"))
    story.append(Spacer(1, 2.5*mm))
    story.append(cbz("EMS", "Cushing / PPID", "PSSM1",
                     "PSSM2 / Myopathie (Verdacht)",
                     "Hufrehe (akut)", "Hufrehe (chronisch)"))
    story.append(Spacer(1, 2.5*mm))
    story.append(cbz("Magengenschw\u00fcre", "Arthrose / Lahmheit",
                     "Zahnprobleme", "Atemwegsprobleme (COPD/RAO)",
                     "Herzprobleme"))
    story.append(Spacer(1, 2.5*mm))

    # Sonstige Diagnosen  (5.5 + 12.1 = 17.6)
    diag = Table([[
        Paragraph("Sonstige Diagnosen / Medikamente:", s_label), "",
    ]], colWidths=[5.5*cm, PAGE_W - 5.5*cm], rowHeights=[10*mm])
    diag.setStyle(TableStyle([
        ("LINEBELOW",     (1,0),(1,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(diag); story.append(Spacer(1, 3*mm))

    # â•â• 3  HALTUNG & BEWEGUNG â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Haltung & Bewegung", "3"))
    story.append(Spacer(1, 2.5*mm))
    story.append(cbz("Einzelbox", "Gruppenbox", "Offenstall",
                     "Paddockbox", "Aktivstall / Laufstall",
                     pre="Haltungsform:"))
    story.append(Spacer(1, 2*mm))
    story.append(cbz("Selbstt\u00e4nke (unbegrenzt)",
                     "Eimer (t\u00e4gl. Menge: ____ L)",
                     "Bach / Teich / Naturquelle", pre="Wasser:"))
    story.append(Spacer(1, 2.5*mm))

    # Bewegung + Weidegang  (4.2+7.0+0.3+4.0+1.5+0.6 = 17.6)
    bew = Table([[
        Paragraph("<b>Bewegung / Arbeit:</b>", s_label),
        Paragraph("  ".join([cb("keine"), cb("< 30 min"), cb("30\u201360 min"),
                              cb("1\u20132 h"), cb("> 2 h")]), s_label),
        "",
        Paragraph("<b>Weidegang t\u00e4gl.:</b>", s_label),
        "",
        Paragraph("h", s_klein),
    ]], colWidths=[4.2*cm, 7.0*cm, 0.3*cm, 4.0*cm, 1.5*cm, 0.6*cm],
       rowHeights=[10*mm])
    bew.setStyle(TableStyle([
        ("LINEBELOW",     (4,0),(4,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(bew); story.append(Spacer(1, 3*mm))

    # â•â• 4  WEIDE â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Weide & Gr\u00fcnfutter", "4"))
    story.append(Spacer(1, 2.5*mm))
    story.append(cbz("kein Weidegang", "Paddock / Koppel (kein Bewuchs)",
                     "Weide (m\u00e4\u00dfiger Bewuchs)", "Weide (\u00fcppiger Bewuchs)",
                     pre="Weidetyp:"))
    story.append(Spacer(1, 2*mm))

    # Weidesaison  (3.0+2.4+0.4+1.5+2.5+1.2+2.5+4.1 = 17.6)
    wsais = Table([[
        Paragraph("<b>Weidesaison:</b>", s_label),
        Paragraph(cb("ganzj\u00e4hrig"), s_label),
        "",
        Paragraph("von:", s_label), "",
        Paragraph("bis:", s_label), "",
        Paragraph("(Monat/Jahr)", s_klein),
    ]], colWidths=[3.0*cm, 2.4*cm, 0.4*cm, 1.5*cm, 2.5*cm,
                  1.2*cm, 2.5*cm, 4.1*cm],
       rowHeights=[10*mm])
    wsais.setStyle(TableStyle([
        ("LINEBELOW",     (4,0),(4,0),0.6,RAHMEN),
        ("LINEBELOW",     (6,0),(6,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(wsais); story.append(Spacer(1, 2*mm))
    story.append(cbz("morgens (< 6 h)", "mittags (< 6 h)",
                     "abends (< 6 h)", "ganztags", pre="Weide-Zeiten:"))
    story.append(Spacer(1, 2*mm))

    # â”€â”€ Seitenumbruch â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(PageBreak())

    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    # SEITE 2
    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•

    # â”€â”€ Kopf Seite 2  (9.68 + 7.92 = 17.6) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    k2 = Table([[
        Paragraph("Rationsrechner f\u00fcr Pferde \u2014 Erhebungsblatt  (Seite 2/2)",
                  S("Normal", fontSize=10, textColor=WEISS,
                    fontName="Helvetica-Bold")),
        Paragraph(f"Pferd: ___________________________  Datum: {datum}",
                  S("Normal", fontSize=9, textColor=AKZENT,
                    alignment=TA_RIGHT)),
    ]], colWidths=[9.68*cm, 7.92*cm], rowHeights=[9*mm])
    k2.setStyle(TableStyle([
        ("BACKGROUND", (0,0),(-1,-1), DUNKELBLAU),
        ("VALIGN",     (0,0),(-1,-1), "MIDDLE"),
        ("LEFTPADDING",(0,0),(0, -1), 6),
    ]))
    story.append(k2); story.append(Spacer(1, 2*mm))

    # â•â• 5  GRUNDFUTTER â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Grundfutter / Heu / Raufutter", "5"))
    story.append(Spacer(1, 1.5*mm))
    story.append(Paragraph(
        "Heu, Heulage, Stroh, Heucobs, H\u00e4cksel, Silage, Faserpellets u.\u00e4.",
        s_hint))
    story.append(Spacer(1, 1.5*mm))

    # Gitter  (5.8+5.0+2.2+2.0+2.6 = 17.6)
    story.append(grid(
        spalten=["Produkt / Beschreibung",
                 "Qualit\u00e4t  (sehr gut / gut / mittel / gering)",
                 "kg/Tag\n(FM)",
                 "Verlust\n%",
                 "Anmerkung"],
        zeilen=5,
        col_breiten=[5.8*cm, 5.0*cm, 2.2*cm, 2.0*cm, 2.6*cm],
        zeilenhoehe=11*mm,
    ))
    story.append(Spacer(1, 2*mm))

    # Heu-Vorlage / Mahlzeiten / Einweichen  (2.8+4.8+0.4+3.2+1.8+0.5+2.3+1.8 = 17.6)
    heu_x = Table([[
        Paragraph("<b>Heu-Vorlage:</b>", s_label),
        Paragraph("  ".join([cb("Boden"), cb("Raufe"),
                              cb("Heuautomat/Netz")]), s_label),
        "",
        Paragraph("<b>Mahlzeiten/Tag:</b>", s_label), "",
        "",
        Paragraph("<b>Einweichen:</b>", s_label),
        Paragraph(f"  {cb('nein')}  {cb('ja (___min)')}", s_label),
    ]], colWidths=[2.8*cm, 4.8*cm, 0.4*cm, 3.2*cm,
                  1.8*cm, 0.5*cm, 2.3*cm, 1.8*cm],
       rowHeights=[10*mm])
    heu_x.setStyle(TableStyle([
        ("LINEBELOW",     (4,0),(4,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(heu_x); story.append(Spacer(1, 3*mm))

    # â•â• 6  KRAFTFUTTER â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Kraftfutter, Erg\u00e4nzungsfutter & Mineralien", "6"))
    story.append(Spacer(1, 1.5*mm))
    story.append(Paragraph(
        "M\u00fcsl, Pellets, Mineralfutter, \u00d6le, Supplemente, Kr\u00e4uter, Leckerlis",
        s_hint))
    story.append(Spacer(1, 1.5*mm))

    # Gitter  (5.5+3.2+2.8+3.5+2.6 = 17.6)
    story.append(grid(
        spalten=["Produkt / Handelsname",
                 "Hersteller",
                 "Menge\ng oder kg/Tag",
                 "Verabreichung\n(morg. / abend. / ges.)",
                 "Anmerkung"],
        zeilen=9,
        col_breiten=[5.5*cm, 3.2*cm, 2.8*cm, 3.5*cm, 2.6*cm],
        zeilenhoehe=10.5*mm,
    ))
    story.append(Spacer(1, 3*mm))

    # â•â• 7  BEOBACHTUNGEN â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Beobachtungen & Allgemeinzustand", "7"))
    story.append(Spacer(1, 2*mm))

    beob_daten = [
        ("Fressverhalten:",
         ["normal", "w\u00e4hlerisch", "hastig/gierig",
          "wenig Appetit", "Kotwasser"]),
        ("Kotbeschaffenheit:",
         ["normal", "zu fest/trocken", "zu weich/breiig",
          "Pf\u00fctzenbildung", "unregelm\u00e4\u00dfig"]),
        ("Fellbild:",
         ["gl\u00e4nzend/gepflegt", "matt/stumpf",
          "Fellwechsel versp\u00e4tet", "sonstiges:__________"]),
        ("Kondition (BCS):",
         ["sehr gut (7\u20138)", "gut (5\u20136)", "mittel (4)",
          "zu d\u00fcnn (\u2264\u00a03)", "zu fett (\u2265\u00a07)"]),
        ("Allgemeinzustand:",
         ["sehr gut", "gut", "mittel",
          "schlecht \u2013 Tierarzt: \u25a1 informiert  \u25a1 noch nicht"]),
    ]
    beob_rows = [
        [Paragraph(f"<b>{lab}</b>", s_label),
         Paragraph("    ".join(cb(o) for o in opts), s_label)]
        for lab, opts in beob_daten
    ]
    beob = Table(beob_rows, colWidths=[3.8*cm, 13.8*cm])
    beob.setStyle(TableStyle([
        ("VALIGN",        (0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1),3),
        ("BOTTOMPADDING", (0,0),(-1,-1),3),
        ("ROWBACKGROUNDS",(0,0),(-1,-1),[WEISS, HELLGRAU]),
        ("BOX",           (0,0),(-1,-1),0.4,RAHMEN),
        ("LINEBELOW",     (0,0),(-1,-1),0.4,RAHMEN),
        ("LINEBEFORE",    (0,0),(0, -1),0.4,RAHMEN),
    ]))
    story.append(beob); story.append(Spacer(1, 3*mm))

    # â•â• 8  NOTIZEN â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    story.append(sektion("Notizen & besondere Beobachtungen", "8"))
    story.append(Spacer(1, 1.5*mm))

    nz = Table([[""] for _ in range(7)],
               colWidths=[PAGE_W], rowHeights=[9*mm] * 7)
    nz.setStyle(TableStyle([
        ("LINEBELOW",     (0,0),(-1,-1),0.6,RAHMEN),
        ("BOTTOMPADDING", (0,0),(-1,-1),0),
        ("TOPPADDING",    (0,0),(-1,-1),0),
    ]))
    story.append(nz); story.append(Spacer(1, 3*mm))

    # â”€â”€ Unterschrift  (2.5+4.8+0.5+6.0+3.8 = 17.6) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(linie(dicke=1.0, farbe=DUNKELBLAU))
    unt = Table([[
        Paragraph("Ort, Datum:", s_label), "",
        "",
        Paragraph("Unterschrift / K\u00fcrzel der erhebenden Person:", s_label),
        "",
    ]], colWidths=[2.5*cm, 4.8*cm, 0.5*cm, 6.0*cm, 3.8*cm],
       rowHeights=[10*mm])
    unt.setStyle(TableStyle([
        ("LINEBELOW",     (1,0),(1,0),0.6,RAHMEN),
        ("LINEBELOW",     (4,0),(4,0),0.6,RAHMEN),
        ("VALIGN",        (0,0),(-1,-1),"BOTTOM"),
        ("BOTTOMPADDING", (0,0),(-1,-1),2),
    ]))
    story.append(unt); story.append(Spacer(1, 2*mm))

    # â”€â”€ Fu\xdfzeile â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(linie(dicke=0.4))
    story.append(Paragraph(
        "Rationsrechner f\u00fcr Pferde  |  "
        "Dieses Formular dient der internen Datenhaltung und F\u00fctterungsberatung.  |  "
        "Alle Angaben werden vertraulich behandelt.",
        s_foot))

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
    headers = ["NÃ¤hrstoff", "Einheit", "Bedarf"] + [n for n, _ in varianten]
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
# Stallzettel PDF  â€“  einfacher Handzettel fÃ¼r den Stall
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
    ration_meta: dict = None,
):
    """
    Erstellt einen kompakten A4-Stallzettel mit FÃ¼tterungsplan.

    EnthÃ¤lt:
    - Pferdename + Datum + Gewicht
    - Heu-Mahlzeiten (Brutto-Menge pro Gabe)
    - Kraftfutter und ErgÃ¤nzungsmittel mit Menge pro Mahlzeit
    - Kurze NÃ¤hrstoffÃ¼bersicht (Energie, Rohprotein, Ca, P)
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

    # â”€â”€ Kopfzeile â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    name    = pferd.get("name", "â€“")
    gewicht = pferd.get("gewicht_kg") or "â€“"
    datum   = datetime.date.today().strftime("%d.%m.%Y")

    story.append(Paragraph(f"Stallzettel â€“ {name}", s_titel))
    story.append(Paragraph(
        f"Datum: {datum}  |  Gewicht: {gewicht} kg  |  "
        f"Rationsrechner fÃ¼r Pferde",
        s_sub))
    story.append(HRFlowable(width="100%", thickness=1,
                            color=DUNKELBLAU, spaceAfter=4*mm))

    # Status-Block (wenn Rations-Metadaten übergeben wurden)
    if ration_meta:
        PAGE_W = A4[0] - 2*cm - 2*cm
        story += _status_block(pferd, ration_meta, PAGE_W, styles)
        # Bei Plan: zusätzlicher Hinweis-Text in Orange
        if ration_meta.get("status") == "Plan":
            story.append(Paragraph(
                "\u26a0  Dies ist eine Beratungsempfehlung \u2014 bitte erst umsetzen "
                "wenn der \u00dcbergang mit dem Berater abgestimmt wurde.",
                ParagraphStyle("_warn", fontName="Helvetica-Bold",
                               fontSize=9, textColor=colors.HexColor("#7D5A00"),
                               backColor=colors.HexColor("#FFF3CD"),
                               borderPadding=6)))
            story.append(Spacer(1, 3*mm))

    # â”€â”€ Heu â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(Paragraph("Grundfutter (Heu)", s_head.__class__(
        "_heu_head", parent=s_head, textColor=DUNKELBLAU, fontSize=10,
        fontName="Helvetica-Bold", spaceAfter=1*mm)))

    heu_netto  = heu_menge
    heu_brutto = heu_netto * (1 + heu_verlust_pct / 100)
    pro_gabe   = heu_brutto / max(heu_mahlzeiten, 1)
    heu_name   = (heu_qualitaet.get("name", "Heu") if heu_qualitaet else "Heu")

    heu_daten = [
        ["Futtermittel", "TÃ¤gl. Menge (netto)", "Verlust", "Gaben/Tag", "Menge/Gabe (brutto)"],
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

    # â”€â”€ Kraft-/ErgÃ¤nzungsfutter â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    if positionen:
        story.append(Paragraph("Kraft- und ErgÃ¤nzungsfutter", s_head.__class__(
            "_kf_head", parent=s_head, textColor=DUNKELBLAU, fontSize=10,
            fontName="Helvetica-Bold", spaceAfter=1*mm)))

        kf_daten = [["Futtermittel", "Menge/Tag", "Mahlzeiten", "Menge/Gabe"]]
        for fm, menge in positionen:
            fname   = fm.get("name", "â€“")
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

    # â”€â”€ NÃ¤hrstoffÃ¼bersicht â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    story.append(HRFlowable(width="100%", thickness=0.5,
                            color=colors.HexColor("#AAAAAA"), spaceAfter=3*mm))
    story.append(Paragraph("NÃ¤hrstoffÃ¼bersicht (berechnete Ist-Versorgung vs. Bedarf)",
                            s_head.__class__("_naehr_head", parent=s_head,
                                             textColor=DUNKELBLAU, fontSize=10,
                                             fontName="Helvetica-Bold", spaceAfter=1*mm)))

    def _fmt(val):
        if val is None:
            return "â€“"
        try:
            return f"{float(val):.1f}"
        except (TypeError, ValueError):
            return "â€“"

    naehr_daten = [
        ["NÃ¤hrstoff", "Einheit", "Bedarf", "Ist", "Differenz"],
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
            diff_str = "â€“"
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

    # â”€â”€ Notizfeld â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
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
        "Erstellt mit Rationsrechner fÃ¼r Pferde  â€¢  Nur fÃ¼r den internen Gebrauch",
        s_klein))

    doc.build(story)

