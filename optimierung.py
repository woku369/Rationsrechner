"""
Optimierungsassistent – Vorschlagslogik für Defizitausgleich und Variantenvergleich.

Architektur:
  - generiere_vorschlaege(): analysiert IST vs BEDARF und erzeugt Vorschläge
  - supplement_als_position(): wandelt ein Supplement + Tagesdosis in RationsPosition um
  - berechne_variante_ergebnis(): berechnet eine Variante aus DB-Daten
"""

import logging
from dataclasses import dataclass, field
from typing import List, Optional
import database

log = logging.getLogger(__name__)
from rationsrechner import (
    RationsPosition, RationsErgebnis, berechne_ration,
    heu_als_position, position_aus_db_row,
)
from bedarfsberechnung import Bedarfswerte


# ---------------------------------------------------------------------------
# Nährstoff-Konfiguration (Feldname IST → Bedarf, Anzeigename, Einheit,
#                           Schwelle für Defizit-Anzeige in %)
# ---------------------------------------------------------------------------

NAEHRSTOFFE = [
    # (ist_feld,       bedarf_feld,    anzeige,          einheit, defizit_ab_pct, max_ueberschuss_pct)
    ("energie_mj",    "energie_mj",   "Energie",         "MJ",     5,  30),
    ("pcv_xp_g",      "pcv_xp_g",     "pcv XP (GfE)",    "g",      5,  50),
    ("lysin_g",       "lysin_g",      "Lysin",           "g",      5,  80),
    ("methionin_g",   "methionin_g",  "Methionin",       "g",      5,  80),
    ("calcium_g",     "calcium_g",    "Calcium",         "g",      5,  80),
    ("phosphor_g",    "phosphor_g",   "Phosphor",        "g",      5,  80),
    ("magnesium_g",   "magnesium_g",  "Magnesium",       "g",      5,  80),
    ("natrium_g",     "natrium_g",    "Natrium",         "g",      5, 100),
    ("kupfer_mg",     "kupfer_mg",    "Kupfer",          "mg",     5,  80),
    ("zink_mg",       "zink_mg",      "Zink",            "mg",     5,  80),
    ("mangan_mg",     "mangan_mg",    "Mangan",          "mg",     5,  80),
    ("selen_mg",      "selen_mg",     "Selen",           "mg",     5,  80),
    ("jod_mg",        "jod_mg",       "Jod",             "mg",     5, 100),
    ("vit_a_ie",      "vit_a_ie",     "Vitamin A",       "IE",     5,  80),
    ("vit_d_ie",      "vit_d_ie",     "Vitamin D",       "IE",     5,  80),
    ("vit_e_mg",      "vit_e_mg",     "Vitamin E",       "mg",     5,  80),
    ("vit_b1_mg",     "vit_b1_mg",    "Vitamin B1",      "mg",     5, 100),
    ("biotin_mcg",    "biotin_mcg",   "Biotin",          "µg",     5, 100),
]

# Nährstoffe, die per Supplementierung korrigiert werden können
SUPPLEMENTIERBARE_FELDER = {
    "selen_mg", "kupfer_mg", "zink_mg", "mangan_mg", "jod_mg",
    "vit_a_ie", "vit_d_ie", "vit_e_mg", "vit_b1_mg", "biotin_mcg",
    "lysin_g", "methionin_g", "threonin_g",
    "calcium_g", "phosphor_g", "magnesium_g", "natrium_g",
}

# Antagonismus-Matrix: hoher Verursacher blockiert Resorption des betroffenen Nährstoffs
# Format: (verursacher_feld, betroffenes_feld, schwelle_pct_über_bedarf, hinweis)
ANTAGONISMEN = [
    ("zink_mg",   "kupfer_mg",   30,
     "Hoher Zinkgehalt hemmt Kupfer-Resorption (Zn:Cu-Antagonismus)."),
    ("eisen_mg",  "kupfer_mg",   50,
     "Hoher Eisengehalt hemmt Kupferaufnahme."),
    ("calcium_g", "magnesium_g", 80,
     "Überschuss Calcium kann Magnesium-Resorption einschränken."),
]


# ---------------------------------------------------------------------------
# Datenklassen
# ---------------------------------------------------------------------------

@dataclass
class Vorschlag:
    """Korrekturvorschlag für einen einzelnen Nährstoff."""
    naehr_feld: str           # z.B. 'selen_mg'
    anzeige_name: str         # z.B. 'Selen'
    einheit: str              # z.B. 'mg'
    bedarf: float             # Tagesbedarf (in Einheit)
    ist: float                # aktuelle Aufnahme
    differenz: float          # bedarf - ist  (positiv = Defizit)
    differenz_pct: float      # Defizit in % (positiv = Unterversorgung)

    # Vorgeschlagene Supplemente (Liste, damit mehrere Optionen angeboten werden)
    supplemente: List[dict] = field(default_factory=list)   # supplement_katalog-Einträge
    empfohlene_dosis_g: float = 0.0   # Supplement-Dosis in g/Tag für 1. Option

    typ: str = "Defizit"    # "Defizit" | "Überversorgung" | "OK"
    hinweis: str = ""


@dataclass
class FutteranpassungVorschlag:
    """Vorschlag zur Mengenänderung bei Heu oder Kraftfutter."""
    typ: str           # "HeuReduzieren" | "HeuErhoehen" | "KraftfutterReduzieren"
    naehr_anzeige: str # z.B. "Energie"
    aktuell_kg: float
    vorgeschlagen_kg: float
    aenderung_kg: float   # positiv = mehr, negativ = weniger
    begruendung: str


# ---------------------------------------------------------------------------
# Hauptfunktionen
# ---------------------------------------------------------------------------

SELEN_TOX_MG_JE_KG_TS = 2.0          # NRC 2007: chronisch toxisch ab ca. 2 mg/kg TS
RAUFUTTER_MIN_KG_TS_JE_100KG = 1.5   # GfE 2014 / NRC 2007 (1,5–2 % KGW TS)


def heu_mindestmenge_kg(gewicht_kg: float, heu_ts_anteil: float = 0.88,
                        heu_verlust_pct: float = 0.0) -> float:
    """Vorzulegende Heu-Mindestmenge (kg FM), damit nach Verlust mind.
    1,5 kg TS je 100 kg KGW aufgenommen werden. Ohne Gewicht: 2,0 kg."""
    if gewicht_kg <= 0 or heu_ts_anteil <= 0:
        return 2.0
    aufnahme = max(0.01, 1.0 - heu_verlust_pct / 100.0)
    return gewicht_kg * RAUFUTTER_MIN_KG_TS_JE_100KG / 100.0 / heu_ts_anteil / aufnahme


def generiere_vorschlaege(
    ist: RationsErgebnis,
    bedarf: Bedarfswerte,
    heu_menge_kg: float = 0.0,
    heu_energie_mj: float = 0.0,
    gewicht_kg: float = 0.0,
    heu_ts_anteil: float = 0.88,
    heu_verlust_pct: float = 0.0,
) -> tuple[List[Vorschlag], List[FutteranpassungVorschlag]]:
    """
    Analysiert IST vs BEDARF und gibt zwei Listen zurück:
      1. Vorschlag-Liste (Defizite + Überschüsse mit Supplement-Optionen)
      2. FutteranpassungVorschlag-Liste (Heu/Kraftfutter-Mengenänderungen)

    heu_menge_kg:   vorgelegte Heumenge (FM)
    heu_energie_mj: Energie der tatsächlich AUFGENOMMENEN Heumenge (nach Verlust)
    gewicht_kg:     KGW für die Raufutter-Untergrenze (GfE: mind. 1,5 kg TS je
                    100 kg KGW). 0 → Fallback 2,0 kg (alte Logik, nur für Tests).
    """
    # Supplement-Katalog: Feld → Liste verfügbarer Supplemente
    alle_supps = database.alle_supplemente()
    supps_pro_feld: dict[str, list] = {}
    for s in alle_supps:
        supps_pro_feld.setdefault(s["naehr_feld"], []).append(s)

    vorschlaege: List[Vorschlag] = []
    anpassungen: List[FutteranpassungVorschlag] = []

    for (ist_feld, bed_feld, anzeige, einheit, def_ab, max_ue) in NAEHRSTOFFE:
        ist_val: float = getattr(ist, ist_feld, 0.0) or 0.0
        bed_val: float = getattr(bedarf, bed_feld, 0.0) or 0.0

        if bed_val <= 0:
            continue

        diff = bed_val - ist_val          # positiv = Defizit
        diff_pct = diff / bed_val * 100   # positiv = Defizit in %

        # Schwelle nicht erreicht → überspringen
        if abs(diff_pct) < def_ab:
            continue

        typ = "Defizit" if diff_pct > 0 else "Überversorgung"

        supps = supps_pro_feld.get(ist_feld, [])

        # Empfohlene Dosis zum ersten Supplement berechnen
        dosis_g = 0.0
        if typ == "Defizit" and supps:
            primary = supps[0]
            konzentration = primary.get("konzentration_je_kg") or 1.0
            # diff ist in Einheit (mg/g/IE/mcg), konzentration_je_kg ist pro kg Supplement
            # → dosis_kg = diff / konzentration_je_kg → dosis_g = dosis_kg × 1000
            if konzentration > 0:
                dosis_g = (diff / konzentration) * 1000  # in g/Tag

            # Auf Maximum begrenzen (wenn vorhanden)
            max_d = primary.get("max_tagesdosis_einheit")
            if max_d and dosis_g * konzentration / 1000 > max_d:
                dosis_g = max_d / konzentration * 1000

        hinweis = _generiere_hinweis(ist_feld, diff_pct, ist_val, bed_val, einheit)

        # Antagonismus-Check: Supplement sperren wenn Verursacher am Limit
        antagonismus_hinweis = None
        for (verursacher, betroffen, schwelle_pct, ant_hinweis) in ANTAGONISMEN:
            if betroffen != ist_feld:
                continue
            v_ist = getattr(ist, verursacher, 0.0) or 0.0
            v_bed = getattr(bedarf, verursacher, 0.0) or 0.0
            if v_bed > 0 and (v_ist - v_bed) / v_bed * 100 > schwelle_pct:
                antagonismus_hinweis = ant_hinweis
                break

        v = Vorschlag(
            naehr_feld=ist_feld,
            anzeige_name=anzeige,
            einheit=einheit,
            bedarf=bed_val,
            ist=ist_val,
            differenz=diff,
            differenz_pct=diff_pct,
            supplemente=supps,
            empfohlene_dosis_g=max(0.0, dosis_g),
            typ=typ,
            hinweis=hinweis,
        )
        # Antagonismus anwenden: Supplement-Empfehlung sperren
        if antagonismus_hinweis and typ == "Defizit":
            v.supplemente = []
            v.typ = "Defizit_blockiert"
            v.hinweis = (
                f"⛔ Supplement nicht empfohlen: {antagonismus_hinweis}\n"
                f"→ Zuerst den Verursacher in der Ration reduzieren."
            )
        # Selen: > 150 % des Bedarfs → kein weiteres Se-Supplement (Vorsorge).
        # Kritisch erst ab ca. 2 mg Se/kg TS der Gesamtration (NRC 2007,
        # chronische Toxizität; bei 500 kg ≈ 20 mg/Tag). Früher galten schon
        # 150 % des Bedarfs als "kritisch" – das ist toxikologisch nicht belegt.
        if ist_feld == "selen_mg" and ist_val > bed_val * 1.5 and bed_val > 0:
            v.supplemente = []
            ts_kg = getattr(ist, "trockenmasse_kg", 0.0) or 0.0
            se_je_kg_ts = ist_val / ts_kg if ts_kg > 0 else 0.0
            if se_je_kg_ts >= SELEN_TOX_MG_JE_KG_TS:
                v.typ = "Ueberversorgung_kritisch"
                v.hinweis = (
                    f"⛔ Selen {se_je_kg_ts:.2f} mg/kg TS der Ration – im Bereich "
                    f"chronischer Toxizität (ab ca. {SELEN_TOX_MG_JE_KG_TS:.0f} mg/kg TS, "
                    f"NRC 2007). Se-Quellen sofort reduzieren, Tierarzt einbeziehen."
                )
            else:
                v.hinweis = (
                    "Selen über 150 % des Bedarfs: kein weiteres Se-Supplement. "
                    "Bedarf ca. 0,1 mg/kg TS, chronisch toxisch ab ca. 2 mg/kg TS "
                    "der Gesamtration (NRC 2007). Alle Se-Quellen addieren."
                )
        vorschlaege.append(v)

    # Energie-Anpassung über Heu vorschlagen
    energie_ist  = getattr(ist, "energie_mj", 0.0) or 0.0
    energie_bed  = getattr(bedarf, "energie_mj", 0.0) or 0.0
    if energie_bed > 0:
        e_diff_pct = (energie_ist - energie_bed) / energie_bed * 100
        if e_diff_pct > 20 and heu_menge_kg > 0:
            # Überversorgung Energie → Heu reduzieren
            # Nur Heu-Energie als Grundlage verwenden (nicht Gesamtration)
            if heu_energie_mj > 0 and heu_menge_kg > 0:
                energie_pro_kg_heu = heu_energie_mj / heu_menge_kg
            else:
                energie_pro_kg_heu = 7.5   # konservativer Fallback (MJ/kg FM Heu)
            # Zielenergie = Gesamtbedarf minus Nicht-Heu-Energie
            energie_nicht_heu = energie_ist - heu_energie_mj
            ziel_heu_energie = max(0.0, energie_bed - energie_nicht_heu)
            if energie_pro_kg_heu > 0:
                ziel_heu = ziel_heu_energie / energie_pro_kg_heu
            else:
                ziel_heu = heu_menge_kg * 0.8
            heu_min = heu_mindestmenge_kg(gewicht_kg, heu_ts_anteil, heu_verlust_pct)
            ziel_begrenzt = max(heu_min, ziel_heu)
            delta = ziel_begrenzt - heu_menge_kg
            if delta < -0.3:  # mind. 300g Reduktion
                text = (f"Energie-Überversorgung {e_diff_pct:+.0f}%. "
                        f"Heu auf ca. {ziel_begrenzt:.1f} kg/Tag reduzieren.")
                if ziel_heu < heu_min:
                    text += (f" Begrenzt durch die Raufutter-Mindestmenge "
                             f"({heu_min:.1f} kg FM = 1,5 kg TS/100 kg KGW, GfE); "
                             f"restlichen Überschuss über Kraftfutter/Öl reduzieren.")
                anpassungen.append(FutteranpassungVorschlag(
                    typ="HeuReduzieren",
                    naehr_anzeige="Energie",
                    aktuell_kg=heu_menge_kg,
                    vorgeschlagen_kg=ziel_begrenzt,
                    aenderung_kg=delta,
                    begruendung=text,
                ))
            elif gewicht_kg > 0:
                anpassungen.append(FutteranpassungVorschlag(
                    typ="KraftfutterPruefen",
                    naehr_anzeige="Energie",
                    aktuell_kg=heu_menge_kg,
                    vorgeschlagen_kg=heu_menge_kg,
                    aenderung_kg=0.0,
                    begruendung=(f"Energie-Überversorgung {e_diff_pct:+.0f}%. Heu liegt bereits "
                                 f"nahe der Raufutter-Mindestmenge ({heu_min:.1f} kg FM); "
                                 f"Überschuss über Kraftfutter/Öl reduzieren."),
                ))
        elif e_diff_pct < -15:
            # Defizit Energie → Heu erhöhen (moderat)
            ziel_heu = heu_menge_kg * 1.2
            anpassungen.append(FutteranpassungVorschlag(
                typ="HeuErhoehen",
                naehr_anzeige="Energie",
                aktuell_kg=heu_menge_kg,
                vorgeschlagen_kg=ziel_heu,
                aenderung_kg=ziel_heu - heu_menge_kg,
                begruendung=f"Energie-Defizit {e_diff_pct:.0f}%. "
                            f"Heu auf ca. {ziel_heu:.1f} kg/Tag erhöhen oder Kraftfutter ergänzen.",
            ))

    # Protein-Überversorgung (GfE: pcv XP)
    rp_ist = getattr(ist, "pcv_xp_g", 0.0) or 0.0
    rp_bed = getattr(bedarf, "pcv_xp_g", 0.0) or 0.0
    if rp_bed > 0:
        rp_pct = (rp_ist - rp_bed) / rp_bed * 100
        if rp_pct > 50:
            anpassungen.append(FutteranpassungVorschlag(
                typ="KraftfutterReduzieren",
                naehr_anzeige="pcv XP",
                aktuell_kg=0.0,
                vorgeschlagen_kg=0.0,
                aenderung_kg=0.0,
                begruendung=f"Protein-Überversorgung (pcv XP, GfE) {rp_pct:+.0f}%. "
                            f"Auf proteinärmere Kraftfuttermittel oder geringere Mengen wechseln.",
            ))

    return vorschlaege, anpassungen


def supplement_als_position(supplement: dict, dosis_g_per_day: float) -> RationsPosition:
    """
    Wandelt ein Supplement und eine Tagesdosis (in g) in eine RationsPosition um,
    damit es direkt mit berechne_ration() verwendet werden kann.

    Das Supplement hat 0% Wassergehalt; menge_kg = dosis_g / 1000.
    """
    dosis_kg = dosis_g_per_day / 1000.0
    konzentration = supplement.get("konzentration_je_kg", 0.0)
    naehr_feld     = supplement.get("naehr_feld", "")
    einheit        = supplement.get("einheit", "mg")

    # Wirkstoffmenge pro kg Supplement (in der jeweiligen Einheit)
    # Im RationsPosition-Feld muss der Wert pro kg TS (= kg Supplement) stehen.
    feld_mapping = {
        "selen_mg":    "selen_mg",
        "eisen_mg":    "eisen_mg",
        "kupfer_mg":   "kupfer_mg",
        "zink_mg":     "zink_mg",
        "mangan_mg":   "mangan_mg",
        "jod_mg":      "jod_mg",
        "kobalt_mg":   "kobalt_mg",
        "vit_a_ie":    "vit_a_ie",
        "vit_d_ie":    "vit_d_ie",
        "vit_e_mg":    "vit_e_mg",
        "vit_b1_mg":   "vit_b1_mg",
        "biotin_mcg":  "biotin_mcg",
        "lysin_g":     "lysin_g",
        "methionin_g": "methionin_g",
        "threonin_g":  None,   # kein direktes Feld in RationsPosition – wird ignoriert
        "calcium_g":   "calcium_g",
        "phosphor_g":  "phosphor_g",
        "magnesium_g": "magnesium_g",
        "natrium_g":   "natrium_g",
    }

    kwargs = {
        "futtermittel_id":  -(supplement.get("id", 0) + 10000),
        "name":             supplement.get("name", "Supplement"),
        "menge_kg":         dosis_kg,
        "wassergehalt_pct": 0.0,   # Pulver / Reinsubstanz
    }

    pos_feld = feld_mapping.get(naehr_feld)
    if pos_feld:
        kwargs[pos_feld] = konzentration  # Wirkstoff/kg Supplement = Wirkstoff/kg TS (da 0% Wasser)

    return RationsPosition(**kwargs)


def berechne_variante_ergebnis(
    positionen_daten: list,   # list of dicts aus variante_position Tabelle
    futtermittel_lookup: dict,   # {fm_id: fm_dict}
    supplement_lookup: dict,     # {supp_id: supp_dict}
    heu_lookup: dict,            # {heu_id: heu_dict}
    heu_verlust_pct: float = 0.0,
) -> RationsErgebnis:
    """
    Berechnet das Rations-Ergebnis einer Variante.
    positionen_daten: Zeilen aus variante_position (quell_typ, *_id, menge_kg).
    """
    rations_positionen: List[RationsPosition] = []

    for pos in positionen_daten:
        typ   = pos.get("quell_typ")
        menge = pos.get("menge_kg", 0.0) or 0.0

        if typ == "futtermittel":
            fm_id = pos.get("futtermittel_id")
            fm = futtermittel_lookup.get(fm_id)
            if fm and menge > 0:
                rations_positionen.append(position_aus_db_row(fm, menge))

        elif typ == "heu":
            heu_id = pos.get("heu_qualitaet_id")
            heu = heu_lookup.get(heu_id)
            if heu and menge > 0:
                rations_positionen.append(heu_als_position(heu, menge, heu_verlust_pct))

        elif typ == "supplement":
            supp_id = pos.get("supplement_id")
            supp = supplement_lookup.get(supp_id)
            if supp and menge > 0:
                # menge in kg (also g/1000 × 1000 g/kg = g pro Tag)
                dosis_g = menge * 1000.0
                rations_positionen.append(supplement_als_position(supp, dosis_g))

    return berechne_ration(rations_positionen)


def _generiere_hinweis(feld: str, diff_pct: float,
                       ist: float, bedarf: float, einheit: str) -> str:
    """Gibt einen praxisnahen Hinweis für einen Nährstoff zurück."""
    hinweise = {
        "selen_mg": (
            "Selen ist essentiell für Muskel- und Immunfunktion. "
            "Überdosierung vermeiden: Bedarf ca. 0,1 mg/kg TS der Ration, chronisch "
            "toxisch ab ca. 2 mg/kg TS (NRC 2007; bei 500 kg ≈ 20 mg/Tag). "
            "Selengehalt im Boden Mitteleuropas oft niedrig."
        ),
        "kupfer_mg": (
            "Kupfer wichtig für Huf- und Fellpigmentierung, Knochen, Enzymfunktionen. "
            "Zink und Eisen hemmen die Cu-Resorption (antagonistisches Verhältnis beachten)."
        ),
        "zink_mg": (
            "Zink essenziell für Wundheilung, Immunsystem, Huf und Fell. "
            "Praxisempfehlung Zn:Cu-Verhältnis ca. 3:1 bis 4:1 (kein GfE/NRC-Bedarfswert)."
        ),
        "mangan_mg": (
            "Mangan wichtig für Knorpelbildung und Reproduktion. "
            "Überschuss relativ gut toleriert, trotzdem Grenzen beachten."
        ),
        "vit_e_mg": (
            "Vitamin E als Antioxidans schützt Muskeln (EMND, EDM). "
            "Bei Muskelerkrankungen (PSSM, MIM) oft höhere Dosen empfohlen."
        ),
        "lysin_g": (
            "Lysin ist die erstlimitierende Aminosäure beim Pferd. "
            "Defizite beeinflussen Muskel- und Immunaufbau."
        ),
        "methionin_g": (
            "Methionin ist schwefelhaltige Aminosäure, wichtig für Huf, Fell und Leber."
        ),
        "calcium_g": (
            "Ca:P-Verhältnis sollte 1,5:1 bis 2:1 nicht unterschreiten (P > Ca vermeiden)."
        ),
        "phosphor_g": (
            "Überschuss an Phosphor hemmt Calciumresorption. Ca:P-Ratio prüfen."
        ),
        "magnesium_g": (
            "Mg-Mangel äussert sich oft in Nervosität, Muskelzittern. "
            "Weide-Tetanie-Risiko bei hohem K/Mg-Verhältnis im Gras."
        ),
        "jod_mg": (
            "Sowohl Unter- als auch Überversorgung mit Jod kann Schilddrüse schädigen."
        ),
        "biotin_mcg": (
            "Biotin verbessert Hufhornqualität. Effekte erst nach 6–12 Monaten sichtbar."
        ),
    }
    basis = hinweise.get(feld, "")

    if diff_pct > 0:
        status = f"Defizit: {abs(diff_pct):.0f}% unter Bedarf ({ist:.2g} von {bedarf:.2g} {einheit}/Tag)"
    else:
        status = f"Überschuss: {abs(diff_pct):.0f}% über Bedarf ({ist:.2g} vs {bedarf:.2g} {einheit}/Tag)"

    return f"{status}\n{basis}".strip()
