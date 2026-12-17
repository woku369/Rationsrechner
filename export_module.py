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
    label     = STATUS_LABELS.get(status) or status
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
                ration_meta: dict | None = None):
    """Exportiert die Rationsauswertung als Excel-Datei."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise RuntimeError("openpyxl ist nicht installiert.")

    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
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
               ration_meta: dict | None = None):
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
    2 Seiten, doppelseitig bedruckt = 1 Blatt pro Pferd.
    Seite 1: Abschnitte 1-4  (Pferd, Gesundheit, Haltung, Weide)
    Seite 2: Abschnitte 5-8  (Grundfutter, Kraftfutter, Beobachtungen, Notizen)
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
    except ImportError:
        raise RuntimeError("reportlab ist nicht installiert.")

    # -- Farben -----------------------------------------------------------
    DB   = colors.HexColor("#2E4057")   # Dunkelblau
    HB   = colors.HexColor("#D0E8FF")   # Hellblau (Tabellenkopf)
    HG   = colors.HexColor("#F5F5F0")   # Hellgrau (Tabellenzeilen alternierend)
    RH   = colors.HexColor("#9BAAB8")   # Rahmen / Linien
    AK   = colors.HexColor("#88C7FF")   # Akzent hell (Kopfbalken rechts)
    W    = colors.white

    # -- Seitengeometrie --------------------------------------------------
    LM = 1.7 * cm
    RM = 1.7 * cm
    TM = 1.5 * cm
    BM = 1.8 * cm
    PW = A4[0] - LM - RM   # = 17.60 cm

    # -- Styles -----------------------------------------------------------
    _ss = getSampleStyleSheet()

    def S(n, **kw):
        return ParagraphStyle(f"_eb3_{n}_{id(kw)}",
                              parent=_ss.get(n, _ss["Normal"]), **kw)

    SL   = S("Normal", fontSize=10, leading=14)
    SLB  = S("Normal", fontSize=10, leading=14, fontName="Helvetica-Bold")
    SK   = S("Normal", fontSize=8,  textColor=colors.grey, leading=11)
    SH   = S("Normal", fontSize=8.5, textColor=DB, leading=12)
    STK  = S("Normal", fontSize=8.5, fontName="Helvetica-Bold", leading=11)
    SEKT = S("Normal", fontSize=10,  textColor=W,
             fontName="Helvetica-Bold", spaceAfter=0, spaceBefore=0)
    SF   = S("Normal", fontSize=8,   textColor=colors.grey)

    # -- Hilfsfunktionen --------------------------------------------------

    def sekt(text, nr=""):
        """Farbiger Abschnitts-Header."""
        lab = f"  {nr}  {text}" if nr else f"  {text}"
        t = Table([[Paragraph(lab, SEKT)]],
                  colWidths=[PW], rowHeights=[9 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), DB),
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        return t

    def linie(w=None, f=RH, d=0.4):
        return HRFlowable(width=w or PW, thickness=d,
                          color=f, spaceAfter=1 * mm, spaceBefore=0)

    def cb(label):
        """Checkbox als Inline-Text (Outline-Quadrat)."""
        return f'<font name="ZapfDingbats" size="10">\u274f</font> {label}'

    def cbz(*opts, pre=""):
        """Zeile mit Checkboxen, optionalem Fett-Label."""
        parts = ([f"<b>{pre}</b>"] if pre else []) + [cb(o) for o in opts]
        return Paragraph("    ".join(parts), SL)

    def grid(spalten, zeilen, col_breiten, zeilenhoehe=11 * mm):
        """Ausfuellbare Tabelle mit beschrifteten Spaltenkoepfen."""
        hdr  = [Paragraph(sp, STK) for sp in spalten]
        data = [hdr] + [[""] * len(spalten) for _ in range(zeilen)]
        t = Table(data, colWidths=col_breiten,
                  rowHeights=[7 * mm] + [zeilenhoehe] * zeilen)
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0),  HB),
            ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 9),
            ("GRID",          (0, 0), (-1, -1), 0.5, RH),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [W, HG]),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",    (0, 1), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 2),
        ]))
        return t

    def VS(h):
        return Spacer(1, h * mm)

    # -- Dokument ---------------------------------------------------------
    doc = SimpleDocTemplate(
        ziel_pfad, pagesize=A4,
        leftMargin=LM, rightMargin=RM,
        topMargin=TM, bottomMargin=BM,
    )
    datum = datetime.now().strftime("%d.%m.%Y")
    s = []   # story

    # ====================================================================
    # SEITE 1
    # ====================================================================

    # -- Logo-Balken (nur Titel) -----------------------------------------
    logo = Table([[
        Paragraph("Pferde-F\u00fctterungs-Erhebungsblatt",
                  S("Normal", fontSize=16, textColor=W,
                    fontName="Helvetica-Bold", alignment=TA_CENTER)),
    ]], colWidths=[PW], rowHeights=[12 * mm])
    logo.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DB),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
    ]))
    s.append(logo)
    s.append(VS(2))

    # -- Meta-Zeile: 3.8 + 4.8 + 0.3 + 2.4 + 5.5 + 0.8 = 17.6 ----------
    meta = Table([[
        Paragraph("Datum der Erhebung:", SL), "",
        "",
        Paragraph("Erhoben von:", SL), "",
        "",
    ]], colWidths=[3.8*cm, 4.8*cm, 0.3*cm, 2.4*cm, 5.5*cm, 0.8*cm],
       rowHeights=[10*mm])
    meta.setStyle(TableStyle([
        ("LINEBELOW", (1, 0), (1, 0), 0.6, RH),
        ("LINEBELOW", (4, 0), (4, 0), 0.6, RH),
        ("VALIGN",    (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(meta)
    s.append(linie(d=1.0, f=DB))
    s.append(VS(1))

    # -- ABSCHNITT 1: PFERD & BETRIEB ------------------------------------
    s.append(sekt("Pferd & Betrieb", "1"))
    s.append(VS(2.5))

    # Zeile: Name | Besitzer -- 3.5 + 6.4 + 3.5 + 4.2 = 17.6
    r1 = Table([[
        Paragraph("Name des Pferdes:", SL), "",
        Paragraph("Besitzer / Betrieb:", SL), "",
    ]], colWidths=[3.5*cm, 6.4*cm, 3.5*cm, 4.2*cm], rowHeights=[10*mm])
    r1.setStyle(TableStyle([
        ("LINEBELOW", (1, 0), (1, 0), 0.6, RH),
        ("LINEBELOW", (3, 0), (3, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(r1)
    s.append(VS(2))

    # Zeile: Rasse | Stall -- 3.0 + 6.8 + 3.0 + 4.8 = 17.6
    r2 = Table([[
        Paragraph("Rasse / Typ:", SL), "",
        Paragraph("Stall / Standort:", SL), "",
    ]], colWidths=[3.0*cm, 6.8*cm, 3.0*cm, 4.8*cm], rowHeights=[10*mm])
    r2.setStyle(TableStyle([
        ("LINEBELOW", (1, 0), (1, 0), 0.6, RH),
        ("LINEBELOW", (3, 0), (3, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(r2)
    s.append(VS(2))

    # Zeile: KGW | Alter | Geburtsjahr -- 3.0+3.0+0.8+1.2+2.5+0.8+2.4+3.9 = 17.6
    r3a = Table([[
        Paragraph("K\u00f6rpergewicht (kg):", SL), "",
        "",
        Paragraph("Alter (Jahre):", SL), "",
        "",
        Paragraph("Geburtsjahr:", SL), "",
    ]], colWidths=[3.0*cm, 3.0*cm, 0.8*cm, 2.4*cm, 2.5*cm, 0.8*cm, 2.4*cm, 2.7*cm],
       rowHeights=[10*mm])
    r3a.setStyle(TableStyle([
        ("LINEBELOW", (1, 0), (1, 0), 0.6, RH),
        ("LINEBELOW", (4, 0), (4, 0), 0.6, RH),
        ("LINEBELOW", (7, 0), (7, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(r3a)
    s.append(VS(2.5))

    s.append(cbz("Stute", "Hengst", "Wallach", pre="Geschlecht:"))
    s.append(VS(2))
    s.append(cbz("Rente / Haltung", "Freizeitreiten",
                  "Leichte Arbeit (< 1 h/Tag)",
                  "Mittlere Arbeit (1\u20132 h/Tag)",
                  "Schwere Arbeit (> 2 h/Tag)", pre="Nutzung:"))
    s.append(VS(2.5))

    # Traechtigkeit / Laktation -- 2.8 + 5.0 + 2.0 + 0.4 + 2.8 + 4.6 = 17.6
    tl = Table([[
        Paragraph("<b>Tr\u00e4chtigkeit:</b>", SL),
        Paragraph(f"  {cb('nein')}    {cb('ja \u2013 Monat:')}", SL),
        "",
        "",
        Paragraph("<b>Laktation:</b>", SL),
        Paragraph(f"  {cb('nein')}    {cb('ja \u2013 Monat:')}", SL),
    ]], colWidths=[2.8*cm, 5.0*cm, 2.0*cm, 0.4*cm, 2.8*cm, 4.6*cm],
       rowHeights=[10*mm])
    tl.setStyle(TableStyle([
        ("LINEBELOW", (2, 0), (2, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(tl)
    s.append(VS(3))

    # -- ABSCHNITT 2: GESUNDHEIT & DIAGNOSEN -----------------------------
    s.append(sekt("Gesundheit & besondere Diagnosen", "2"))
    s.append(VS(2))
    s.append(Paragraph(
        "Bitte alle zutreffenden Erkrankungen ankreuzen:",
        SH))
    s.append(VS(2))

    s.append(cbz("EMS", "Cushing / PPID", "PSSM1",
                  "MIM / Myopathie", "Hufrehe", "Magenprobleme"))
    s.append(VS(2.5))

    s.append(cbz("Arthrose / Lahmheit", "Zahnprobleme",
                  "Atemwege (COPD)", "Herz / Kreislauf", "Ekzem / Allergie"))
    s.append(VS(2.5))

    # Sonstige -- 5.5 + (PW-5.5) = 17.6
    diag = Table([[
        Paragraph("Sonstige / Medikamente:", SL), "",
    ]], colWidths=[5.5*cm, PW - 5.5*cm], rowHeights=[10*mm])
    diag.setStyle(TableStyle([
        ("LINEBELOW", (1, 0), (1, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(diag)
    s.append(VS(3))

    # -- ABSCHNITT 3: HALTUNG & BEWEGUNG ---------------------------------
    s.append(sekt("Haltung & Bewegung", "3"))
    s.append(VS(2.5))

    s.append(cbz("Einzelbox", "Paddockbox", "Offenstall",
                  pre="Haltungsform:"))
    s.append(VS(2))
    s.append(cbz("Selbstt\u00e4nke (unbegrenzt)",
                  "Eimer (t\u00e4gl. Menge: ____ L)",
                  "Bach / Teich / Naturquelle", pre="Wasser:"))
    s.append(VS(2.5))

    s.append(cbz("keine", "< 30 min", "30\u201360 min",
                  "1\u20132 h", "> 2 h", pre="Bewegung / Arbeit:"))
    s.append(VS(3))

    # -- ABSCHNITT 4: WEIDE & GRUENFUTTER --------------------------------
    s.append(sekt("Weide & Gr\u00fcnfutter", "4"))
    s.append(VS(2.5))

    s.append(cbz("kein Weidegang",
                  "Paddock / Koppel (kein Bewuchs)",
                  "Weide (m\u00e4\u00dfiger Bewuchs)",
                  "Weide (\u00fcppiger Bewuchs)", pre="Weidetyp:"))
    s.append(VS(2))

    # Weidestunden + Saison -- 3.8+1.5+1.5+0.3+2.6+1.2+2.5+4.2 = 17.6
    wsg = Table([[
        Paragraph("<b>Weidegang t\u00e4gl.:</b>", SL),
        "",
        Paragraph("h/Tag", SL),
        "",
        Paragraph("<b>Weidesaison:</b>", SL),
        Paragraph("von:", SL),
        "",
        Paragraph("bis: ____________", SL),
    ]], colWidths=[3.8*cm, 1.5*cm, 1.5*cm, 0.3*cm, 2.6*cm,
                   1.2*cm, 2.5*cm, 4.2*cm],
       rowHeights=[10*mm])
    wsg.setStyle(TableStyle([
        ("LINEBELOW", (1, 0), (1, 0), 0.6, RH),
        ("LINEBELOW", (6, 0), (6, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(wsg)
    s.append(VS(2))

    # -- SEITENUMBRUCH ---------------------------------------------------
    s.append(PageBreak())

    # ====================================================================
    # SEITE 2
    # ====================================================================

    # -- Kopf Seite 2 ---------------------------------------------------
    k2 = Table([[
        Paragraph("Erhebungsblatt  (Fortsetzung)",
                  S("Normal", fontSize=10, textColor=W,
                    fontName="Helvetica-Bold")),
    ]], colWidths=[PW], rowHeights=[9*mm])
    k2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DB),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",(0, 0), (0, -1),  6),
    ]))
    s.append(k2)
    s.append(VS(1))

    # -- ABSCHNITT 5: GRUNDFUTTER / HEU / RAUFUTTER ----------------------
    s.append(sekt("Grundfutter / Heu / Raufutter", "5"))
    s.append(VS(1.5))
    s.append(Paragraph(
        "Heu, Heulage, Stroh, Heucobs, H\u00e4cksel, Silage, Faserpellets u.\u00e4.",
        SH))
    s.append(VS(1.5))

    # Spalten: 5.8 + 5.0 + 2.2 + 2.0 + 2.6 = 17.6
    s.append(grid(
        spalten=["Produkt / Beschreibung",
                 "Qualit\u00e4t  (sehr gut / gut / mittel / gering)",
                 "kg/Tag\n(FM)",
                 "Verlust\n%",
                 "Anmerkung"],
        zeilen=3,
        col_breiten=[5.8*cm, 5.0*cm, 2.2*cm, 2.0*cm, 2.6*cm],
        zeilenhoehe=11*mm,
    ))
    s.append(VS(1))

    # Heu-Vorlage / Mahlzeiten / Einweichen
    # Spalten: 1.8+3.6+0.2+2.4+1.2+0.2+2.4+5.8 = 17.6
    heu_x = Table([[
        Paragraph("<b>Vorlage:</b>", SL),
        Paragraph(f"{cb('Boden')}  {cb('Raufe')}", SL),
        "",
        Paragraph("<b>Mahlz./Tag:</b>", SL),
        "",
        "",
        Paragraph("<b>Einweichen:</b>", SL),
        Paragraph(f"{cb('nein')}  {cb('ja, ___ min')}", SL),
    ]], colWidths=[1.8*cm, 3.6*cm, 0.2*cm, 2.4*cm, 1.2*cm,
                   0.2*cm, 2.4*cm, 5.8*cm],
       rowHeights=[10*mm])
    heu_x.setStyle(TableStyle([
        ("LINEBELOW", (4, 0), (4, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(heu_x)
    s.append(VS(1.5))

    # -- ABSCHNITT 6: KRAFTFUTTER & ERGAENZUNGEN -------------------------
    s.append(sekt("Kraftfutter, Erg\u00e4nzungsfutter & Mineralien", "6"))
    s.append(VS(1.5))
    s.append(Paragraph(
        "M\u00fcsl, Pellets, Mineralfutter, \u00d6le, Supplemente, Kr\u00e4uter, Leckerlis",
        SH))
    s.append(VS(1.5))

    # Spalten: 5.5 + 3.2 + 2.8 + 3.5 + 2.6 = 17.6
    s.append(grid(
        spalten=["Produkt / Handelsname",
                 "Hersteller",
                 "Menge\ng oder kg/Tag",
                 "Verabreichung\n(morg. / abend. / ges.)",
                 "Anmerkung"],
        zeilen=5,
        col_breiten=[5.5*cm, 3.2*cm, 2.8*cm, 3.5*cm, 2.6*cm],
        zeilenhoehe=10*mm,
    ))
    s.append(VS(1.5))

    # -- ABSCHNITT 7: BEOBACHTUNGEN & ALLGEMEINZUSTAND -------------------
    s.append(sekt("Beobachtungen & Allgemeinzustand", "7"))
    s.append(VS(1))

    beob_zeilen = [
        ("Fressverhalten:",
         ["normal", "w\u00e4hlerisch", "hastig / gierig", "wenig Appetit"]),
        ("Kotbeschaffenheit:",
         ["normal", "zu fest / trocken",
          "zu weich / breiig", "Kotwasser"]),
        ("Fellbild:",
         ["gl\u00e4nzend / gepflegt", "matt / stumpf",
          "auff\u00e4llig / sonstiges: _________"]),
        ("K\u00f6rperkondition:",
         ["zu d\u00fcnn", "gut", "zu dick"]),
    ]
    beob_rows = [
        [Paragraph(f"<b>{lab}</b>", SL),
         Paragraph("    ".join(cb(o) for o in opts), SL)]
        for lab, opts in beob_zeilen
    ]
    beob = Table(beob_rows, colWidths=[3.8*cm, 13.8*cm])
    beob.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [W, HG]),
        ("BOX",           (0, 0), (-1, -1), 0.4, RH),
        ("LINEBELOW",     (0, 0), (-1, -2), 0.4, RH),
        ("LINEBEFORE",    (0, 0), (0, -1),  0.4, RH),
    ]))
    s.append(beob)
    s.append(VS(1.5))

    # -- ABSCHNITT 8: NOTIZEN --------------------------------------------
    s.append(sekt("Notizen & besondere Beobachtungen", "8"))
    s.append(VS(1.5))

    nz = Table([[""] for _ in range(5)],
               colWidths=[PW], rowHeights=[7*mm] * 5)
    nz.setStyle(TableStyle([
        ("LINEBELOW",     (0, 0), (-1, -1), 0.6, RH),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
    ]))
    s.append(nz)
    s.append(VS(2))

    # -- SCHLUSSZEILE ----------------------------------------------------
    s.append(linie(d=1.0, f=DB))

    # Datum -- 2.5 + 5.5 + 9.6 = 17.6
    schluss = Table([[
        Paragraph("Ausgef\u00fcllt am:", SL),
        "",
        Paragraph(
            "Bitte vollst\u00e4ndig und nach bestem Wissen ausf\u00fcllen \u2014 "
            "alle Angaben werden vertraulich behandelt.",
            SK),
    ]], colWidths=[2.5*cm, 5.5*cm, 9.6*cm], rowHeights=[10*mm])
    schluss.setStyle(TableStyle([
        ("LINEBELOW", (1, 0), (1, 0), 0.6, RH),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    s.append(schluss)
    s.append(VS(1))

    # -- FUSSZEILE -------------------------------------------------------
    s.append(linie(d=0.4))
    s.append(Paragraph(
        "Gurktaler Pferdefutter-Rationsrechner  |  "
        "Dieses Formular dient der internen Datenhaltung und F\u00fctterungsberatung.",
        SF))

    doc.build(s)


# ---------------------------------------------------------------------------
# Erhebungsblatt  –  druckbares Leerformular als DOCX
# ---------------------------------------------------------------------------

def export_erhebungsblatt_docx(ziel_pfad: str):
    """
    Erstellt ein editierbares A4-Leerformular zur Ist-Status-Erhebung im Stall.
    Inhaltlich identisch mit export_erhebungsblatt_pdf().
    """
    try:
        from docx import Document
        from docx.shared import Cm, Mm, Pt, RGBColor, Emu
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.enum.section import WD_ORIENT
        from docx.oxml.ns import qn, nsdecls
        from docx.oxml import parse_xml
    except ImportError:
        raise RuntimeError("python-docx ist nicht installiert.")

    doc = Document()

    # -- Seitengeometrie (A4) --------------------------------------------
    section = doc.sections[0]
    section.page_width  = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin   = Cm(1.7)
    section.right_margin  = Cm(1.7)
    section.top_margin    = Cm(1.5)
    section.bottom_margin = Cm(1.8)
    PW = Cm(17.6)

    # -- Farben ----------------------------------------------------------
    DB  = "2E4057"
    HB  = "D0E8FF"
    HG  = "F5F5F0"
    RH  = "9BAAB8"
    WHI = "FFFFFF"

    # -- Hilfsfunktionen -------------------------------------------------

    def _set_cell_shading(cell, color_hex):
        shading = parse_xml(
            f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
        cell._tc.get_or_add_tcPr().append(shading)

    def _set_cell_border_bottom(cell, color="9BAAB8", sz="4"):
        tc_pr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'</w:tcBorders>')
        tc_pr.append(borders)

    def _set_cell_borders_all(cell, color="9BAAB8", sz="4"):
        tc_pr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'</w:tcBorders>')
        tc_pr.append(borders)

    def _remove_table_borders(table):
        tbl = table._tbl
        tbl_pr = tbl.tblPr if tbl.tblPr is not None else parse_xml(
            f'<w:tblPr {nsdecls("w")}/>'); tbl.insert(0, tbl_pr)
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            f'</w:tblBorders>')
        existing = tbl_pr.find(qn('w:tblBorders'))
        if existing is not None:
            tbl_pr.remove(existing)
        tbl_pr.append(borders)

    def _set_row_height(row, h_cm):
        tr = row._tr
        tr_pr = tr.get_or_add_trPr()
        rh = parse_xml(
            f'<w:trHeight {nsdecls("w")} w:val="{int(h_cm * 567)}" w:hRule="exact"/>')
        existing = tr_pr.find(qn('w:trHeight'))
        if existing is not None:
            tr_pr.remove(existing)
        tr_pr.append(rh)

    def _cell_text(cell, text, bold=False, size=10.0, color=None, align=None):
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(0)
        if align:
            p.alignment = align
        run = p.add_run(text)
        run.font.size = Pt(size)
        run.font.name = "Calibri"
        if bold:
            run.bold = True
        if color:
            run.font.color.rgb = RGBColor.from_string(color)

    def _p(text, bold=False, size=10.0, color=None, space_after=Pt(2),
           space_before=Pt(0), align=None):
        """Fügt einen Paragraph zum Dokument hinzu."""
        p = doc.add_paragraph()
        p.paragraph_format.space_before = space_before
        p.paragraph_format.space_after  = space_after
        if align:
            p.alignment = align
        run = p.add_run(text)
        run.font.size = Pt(size)
        run.font.name = "Calibri"
        if bold:
            run.bold = True
        if color:
            run.font.color.rgb = RGBColor.from_string(color)
        return p

    CB = "\u2610"   # Unicode ballot box (☐)

    def cb(label):
        return f"{CB} {label}"

    def cbz(*opts, pre=""):
        parts = ([pre] if pre else []) + [cb(o) for o in opts]
        return "    ".join(parts)

    def sekt(text, nr=""):
        """Farbiger Abschnitts-Header als 1-Zellen-Tabelle."""
        lab = f"  {nr}  {text}" if nr else f"  {text}"
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        _remove_table_borders(tbl)
        cell = tbl.cell(0, 0)
        _set_cell_shading(cell, DB)
        _cell_text(cell, lab, bold=True, size=10, color=WHI)
        cell.paragraphs[0].paragraph_format.space_before = Pt(0)
        cell.paragraphs[0].paragraph_format.space_after  = Pt(0)
        _set_row_height(tbl.rows[0], 0.9)
        # Tabellenbreite auf PW setzen
        tbl_pr = tbl._tbl.tblPr
        tbl_w = parse_xml(
            f'<w:tblW {nsdecls("w")} w:w="{int(17.6 * 567)}" w:type="dxa"/>')
        existing = tbl_pr.find(qn('w:tblW'))
        if existing is not None:
            tbl_pr.remove(existing)
        tbl_pr.append(tbl_w)

    def _label_field_row(pairs, col_widths):
        """Zeile mit Label + Unterstrich-Feld Paaren."""
        ncols = len(col_widths)
        tbl = doc.add_table(rows=1, cols=ncols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        _remove_table_borders(tbl)
        tbl_pr = tbl._tbl.tblPr
        tbl_w = parse_xml(
            f'<w:tblW {nsdecls("w")} w:w="{int(17.6 * 567)}" w:type="dxa"/>')
        existing = tbl_pr.find(qn('w:tblW'))
        if existing is not None:
            tbl_pr.remove(existing)
        tbl_pr.append(tbl_w)
        for i, w in enumerate(col_widths):
            cell = tbl.cell(0, i)
            tc_pr = cell._tc.get_or_add_tcPr()
            cw = parse_xml(
                f'<w:tcW {nsdecls("w")} w:w="{int(w * 567)}" w:type="dxa"/>')
            existing_w = tc_pr.find(qn('w:tcW'))
            if existing_w is not None:
                tc_pr.remove(existing_w)
            tc_pr.append(cw)
        for idx, (text, is_field) in enumerate(pairs):
            cell = tbl.cell(0, idx)
            if text:
                _cell_text(cell, text, bold=False, size=10)
            if is_field:
                _set_cell_border_bottom(cell)
        _set_row_height(tbl.rows[0], 1.0)
        return tbl

    def data_grid(spalten, zeilen, col_cm, row_h_cm=1.1):
        """Ausfüllbare Tabelle mit beschrifteten Spaltenköpfen."""
        nrows = 1 + zeilen
        ncols = len(spalten)
        tbl = doc.add_table(rows=nrows, cols=ncols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        # Breite
        tbl_pr = tbl._tbl.tblPr
        tbl_w = parse_xml(
            f'<w:tblW {nsdecls("w")} w:w="{int(17.6 * 567)}" w:type="dxa"/>')
        existing = tbl_pr.find(qn('w:tblW'))
        if existing is not None:
            tbl_pr.remove(existing)
        tbl_pr.append(tbl_w)
        # Spaltenbreiten
        for i, w in enumerate(col_cm):
            for row in tbl.rows:
                cell = row.cells[i]
                tc_pr = cell._tc.get_or_add_tcPr()
                cw = parse_xml(
                    f'<w:tcW {nsdecls("w")} w:w="{int(w * 567)}" w:type="dxa"/>')
                existing_w = tc_pr.find(qn('w:tcW'))
                if existing_w is not None:
                    tc_pr.remove(existing_w)
                tc_pr.append(cw)
        # Header
        _set_row_height(tbl.rows[0], 0.7)
        for i, sp in enumerate(spalten):
            cell = tbl.rows[0].cells[i]
            _set_cell_shading(cell, HB)
            _set_cell_borders_all(cell)
            _cell_text(cell, sp, bold=True, size=8.5)
        # Datenzeilen
        for r in range(1, nrows):
            _set_row_height(tbl.rows[r], row_h_cm)
            bg = WHI if (r % 2 == 1) else HG
            for c in range(ncols):
                cell = tbl.rows[r].cells[c]
                _set_cell_shading(cell, bg)
                _set_cell_borders_all(cell)

    # ====================================================================
    # SEITE 1
    # ====================================================================

    # -- Logo-Balken (nur Titel) -----------------------------------------
    sekt_tbl = doc.add_table(rows=1, cols=1)
    sekt_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(sekt_tbl)
    cell = sekt_tbl.cell(0, 0)
    _set_cell_shading(cell, DB)
    _cell_text(cell, "Pferde-Fütterungs-Erhebungsblatt",
               bold=True, size=16, color=WHI,
               align=WD_ALIGN_PARAGRAPH.CENTER)
    _set_row_height(sekt_tbl.rows[0], 1.2)
    tbl_pr = sekt_tbl._tbl.tblPr
    tbl_w = parse_xml(
        f'<w:tblW {nsdecls("w")} w:w="{int(17.6 * 567)}" w:type="dxa"/>')
    existing = tbl_pr.find(qn('w:tblW'))
    if existing is not None:
        tbl_pr.remove(existing)
    tbl_pr.append(tbl_w)

    # -- Meta-Zeile ------------------------------------------------------
    _label_field_row([
        ("Datum der Erhebung:", False),
        ("", True),               # Feld
        ("", False),              # Spacer
        ("Erhoben von:", False),
        ("", True),               # Feld
        ("", False),
    ], [3.8, 4.8, 0.3, 2.4, 5.5, 0.8])

    # Trennlinie
    _p("", size=2, space_after=Pt(0))
    p_line = doc.add_paragraph()
    p_line.paragraph_format.space_before = Pt(0)
    p_line.paragraph_format.space_after  = Pt(2)
    # Horizontale Linie via bottom border des Paragraphs
    p_pr = p_line._p.get_or_add_pPr()
    p_borders = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="1" w:color="{DB}"/>'
        f'</w:pBdr>')
    p_pr.append(p_borders)

    # -- ABSCHNITT 1: PFERD & BETRIEB ------------------------------------
    sekt("Pferd & Betrieb", "1")

    # Name | Besitzer
    _label_field_row([
        ("Name des Pferdes:", False),
        ("", True),
        ("Besitzer / Betrieb:", False),
        ("", True),
    ], [3.5, 6.4, 3.5, 4.2])

    # Rasse | Stall
    _label_field_row([
        ("Rasse / Typ:", False),
        ("", True),
        ("Stall / Standort:", False),
        ("", True),
    ], [3.0, 6.8, 3.0, 4.8])

    # KGW | Alter | Geburtsjahr
    _label_field_row([
        ("Körpergewicht (kg):", False),
        ("", True),
        ("", False),
        ("Alter (Jahre):", False),
        ("", True),
        ("", False),
        ("Geburtsjahr:", False),
        ("", True),
    ], [3.0, 3.0, 0.8, 2.4, 2.5, 0.8, 2.4, 2.7])

    _p(cbz("Stute", "Hengst", "Wallach", pre="Geschlecht:"),
       space_before=Pt(4))
    _p(cbz("Rente / Haltung", "Freizeitreiten",
            "Leichte Arbeit (< 1 h/Tag)",
            "Mittlere Arbeit (1–2 h/Tag)",
            "Schwere Arbeit (> 2 h/Tag)", pre="Nutzung:"))

    # Trächtigkeit / Laktation
    _label_field_row([
        (f"Trächtigkeit:  {cb('nein')}    {cb('ja – Monat:')}", False),
        ("", True),
        ("", False),
        (f"Laktation:  {cb('nein')}    {cb('ja – Monat:')}", False),
        ("", True),
    ], [5.0, 2.0, 0.4, 5.6, 4.6])

    # -- ABSCHNITT 2: GESUNDHEIT & DIAGNOSEN -----------------------------
    sekt("Gesundheit & besondere Diagnosen", "2")

    _p("Bitte alle zutreffenden Erkrankungen ankreuzen:", size=8.5,
       color="808080", space_before=Pt(2))

    _p(cbz("EMS", "Cushing / PPID", "PSSM1",
            "MIM / Myopathie", "Hufrehe", "Magenprobleme"))
    _p(cbz("Arthrose / Lahmheit", "Zahnprobleme",
            "Atemwege (COPD)", "Herz / Kreislauf", "Ekzem / Allergie"))

    # Sonstige
    _label_field_row([
        ("Sonstige / Medikamente:", False),
        ("", True),
    ], [5.5, 12.1])

    # -- ABSCHNITT 3: HALTUNG & BEWEGUNG ---------------------------------
    sekt("Haltung & Bewegung", "3")

    _p(cbz("Einzelbox", "Paddockbox", "Offenstall",
            pre="Haltungsform:"), space_before=Pt(4))
    _p(cbz("Selbsttränke (unbegrenzt)",
            "Eimer (tägl. Menge: ____ L)",
            "Bach / Teich / Naturquelle", pre="Wasser:"))
    _p(cbz("keine", "< 30 min", "30–60 min",
            "1–2 h", "> 2 h", pre="Bewegung / Arbeit:"))

    # -- ABSCHNITT 4: WEIDE & GRÜNFUTTER --------------------------------
    sekt("Weide & Grünfutter", "4")

    _p(cbz("kein Weidegang",
            "Paddock / Koppel (kein Bewuchs)",
            "Weide (mäßiger Bewuchs)",
            "Weide (üppiger Bewuchs)", pre="Weidetyp:"),
       space_before=Pt(4))

    # Weidestunden + Saison
    _label_field_row([
        ("Weidegang tägl.:", False),
        ("", True),
        ("h/Tag", False),
        ("", False),
        ("Weidesaison:", False),
        ("von:", False),
        ("", True),
        ("bis: ____________", False),
    ], [3.8, 1.5, 1.5, 0.3, 2.6, 1.2, 2.5, 4.2])

    # ====================================================================
    # SEITE 2  (Seitenumbruch)
    # ====================================================================
    doc.add_page_break()

    # -- Kopf Seite 2 ---------------------------------------------------
    sekt_tbl2 = doc.add_table(rows=1, cols=1)
    sekt_tbl2.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(sekt_tbl2)
    cell = sekt_tbl2.cell(0, 0)
    _set_cell_shading(cell, DB)
    _cell_text(cell, "  Erhebungsblatt  (Fortsetzung)",
               bold=True, size=10, color=WHI)
    _set_row_height(sekt_tbl2.rows[0], 0.9)
    tbl_pr = sekt_tbl2._tbl.tblPr
    tbl_w = parse_xml(
        f'<w:tblW {nsdecls("w")} w:w="{int(17.6 * 567)}" w:type="dxa"/>')
    existing = tbl_pr.find(qn('w:tblW'))
    if existing is not None:
        tbl_pr.remove(existing)
    tbl_pr.append(tbl_w)

    # -- ABSCHNITT 5: GRUNDFUTTER / HEU / RAUFUTTER ----------------------
    sekt("Grundfutter / Heu / Raufutter", "5")
    _p("Heu, Heulage, Stroh, Heucobs, Häcksel, Silage, Faserpellets u.ä.",
       size=8.5, color="808080", space_before=Pt(2))

    data_grid(
        spalten=["Produkt / Beschreibung",
                 "Qualität  (sehr gut / gut / mittel / gering)",
                 "kg/Tag (FM)", "Verlust %", "Anmerkung"],
        zeilen=3,
        col_cm=[5.8, 5.0, 2.2, 2.0, 2.6],
        row_h_cm=1.1,
    )

    # Heu-Vorlage / Mahlzeiten / Einweichen
    _label_field_row([
        ("Vorlage:", False),
        (f"{cb('Boden')}  {cb('Raufe')}", False),
        ("", False),
        ("Mahlz./Tag:", False),
        ("", True),
        ("", False),
        ("Einweichen:", False),
        (f"{cb('nein')}  {cb('ja, ___ min')}", False),
    ], [1.8, 3.6, 0.2, 2.4, 1.2, 0.2, 2.4, 5.8])

    # -- ABSCHNITT 6: KRAFTFUTTER & ERGÄNZUNGEN -------------------------
    sekt("Kraftfutter, Ergänzungsfutter & Mineralien", "6")
    _p("Müsli, Pellets, Mineralfutter, Öle, Supplemente, Kräuter, Leckerlis",
       size=8.5, color="808080", space_before=Pt(2))

    data_grid(
        spalten=["Produkt / Handelsname", "Hersteller",
                 "Menge g oder kg/Tag",
                 "Verabreichung (morg. / abend. / ges.)", "Anmerkung"],
        zeilen=5,
        col_cm=[5.5, 3.2, 2.8, 3.5, 2.6],
        row_h_cm=1.0,
    )

    # -- ABSCHNITT 7: BEOBACHTUNGEN & ALLGEMEINZUSTAND -------------------
    sekt("Beobachtungen & Allgemeinzustand", "7")

    beob_data = [
        ("Fressverhalten:",
         ["normal", "wählerisch", "hastig / gierig", "wenig Appetit"]),
        ("Kotbeschaffenheit:",
         ["normal", "zu fest / trocken",
          "zu weich / breiig", "Kotwasser"]),
        ("Fellbild:",
         ["glänzend / gepflegt", "matt / stumpf",
          "auffällig / sonstiges: _________"]),
        ("Körperkondition:",
         ["zu dünn", "gut", "zu dick"]),
    ]
    beob_tbl = doc.add_table(rows=len(beob_data), cols=2)
    beob_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_pr = beob_tbl._tbl.tblPr
    tbl_w = parse_xml(
        f'<w:tblW {nsdecls("w")} w:w="{int(17.6 * 567)}" w:type="dxa"/>')
    existing = tbl_pr.find(qn('w:tblW'))
    if existing is not None:
        tbl_pr.remove(existing)
    tbl_pr.append(tbl_w)
    for r, (lab, opts) in enumerate(beob_data):
        c0 = beob_tbl.rows[r].cells[0]
        c1 = beob_tbl.rows[r].cells[1]
        # Spaltenbreiten
        for c, w in [(c0, 3.8), (c1, 13.8)]:
            tc_pr = c._tc.get_or_add_tcPr()
            cw = parse_xml(
                f'<w:tcW {nsdecls("w")} w:w="{int(w * 567)}" w:type="dxa"/>')
            existing_w = tc_pr.find(qn('w:tcW'))
            if existing_w is not None:
                tc_pr.remove(existing_w)
            tc_pr.append(cw)
        bg = WHI if (r % 2 == 0) else HG
        _set_cell_shading(c0, bg)
        _set_cell_shading(c1, bg)
        _set_cell_borders_all(c0)
        _set_cell_borders_all(c1)
        _cell_text(c0, lab, bold=True, size=10)
        _cell_text(c1, "    ".join(cb(o) for o in opts), size=10)

    # -- ABSCHNITT 8: NOTIZEN --------------------------------------------
    sekt("Notizen & besondere Beobachtungen", "8")

    nz_tbl = doc.add_table(rows=5, cols=1)
    nz_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(nz_tbl)
    tbl_pr = nz_tbl._tbl.tblPr
    tbl_w = parse_xml(
        f'<w:tblW {nsdecls("w")} w:w="{int(17.6 * 567)}" w:type="dxa"/>')
    existing = tbl_pr.find(qn('w:tblW'))
    if existing is not None:
        tbl_pr.remove(existing)
    tbl_pr.append(tbl_w)
    for r in range(5):
        _set_row_height(nz_tbl.rows[r], 0.7)
        cell = nz_tbl.rows[r].cells[0]
        _set_cell_border_bottom(cell)

    # -- SCHLUSSZEILE ----------------------------------------------------
    p_line2 = doc.add_paragraph()
    p_line2.paragraph_format.space_before = Pt(4)
    p_line2.paragraph_format.space_after  = Pt(2)
    p_pr2 = p_line2._p.get_or_add_pPr()
    p_borders2 = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="1" w:color="{DB}"/>'
        f'</w:pBdr>')
    p_pr2.append(p_borders2)

    _label_field_row([
        ("Ausgefüllt am:", False),
        ("", True),
        ("Bitte vollständig und nach bestem Wissen ausfüllen — "
         "alle Angaben werden vertraulich behandelt.", False),
    ], [2.5, 5.5, 9.6])

    # -- FUSSZEILE -------------------------------------------------------
    _p("Gurktaler Pferdefutter-Rationsrechner  |  "
       "Dieses Formular dient der internen Datenhaltung und Fütterungsberatung.",
       size=8, color="808080", space_before=Pt(2))

    doc.save(ziel_pfad)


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
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise RuntimeError("openpyxl ist nicht installiert.")
    from optimierung import NAEHRSTOFFE

    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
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
        col_letter = get_column_letter(4 + i)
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
    ration_meta: dict | None = None,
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

