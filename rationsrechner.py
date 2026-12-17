"""
Rationsberechnung - berechnet Nährstoffgehalt einer Futterration
und zeigt die Differenz zum Bedarf an.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional
from bedarfsberechnung import Bedarfswerte

# Aminosäure-Anteile am Rohprotein für Heu (Schätzwerte, keine Analyse):
# Lysin ~3,8 % des RP, Methionin ~1,3 % des RP.
HEU_LYSIN_ANTEIL_RP     = 0.038
HEU_METHIONIN_ANTEIL_RP = 0.013

# Felder, bei denen ein fehlender DB-Wert (NULL) nicht als 0 gewertet,
# sondern als "unbekannt" gekennzeichnet wird. Ein Ist-Wert mit fehlenden
# Komponenten ist eine Untergrenze, kein echter Mangel.
AS_FELDER = ("lysin_g", "methionin_g")

log = logging.getLogger(__name__)


@dataclass
class RationsPosition:
    """Eine Komponente in der Ration."""
    futtermittel_id: int
    name: str
    menge_kg: float          # Frischmasse in kg (nach Verlustabzug = aufgenommene Menge)
    wassergehalt_pct: float  # Wassergehalt in %
    menge_verabreicht_kg: float = 0.0   # tatsächlich vorgelegte Menge (vor Verlust)
    verlust_pct: float = 0.0            # Verlust in % (Fress-/Liegeverlust)

    # Nährwerte pro kg TS (aus Datenbank)
    energie_mj_me: float = 0.0
    rohprotein_pct: float = 0.0
    lysin_g: float = 0.0
    methionin_g: float = 0.0
    rohfett_pct: float = 0.0
    rohfaser_pct: float = 0.0
    staerke_pct: float = 0.0
    zucker_pct: float = 0.0
    nsc_pct: float = 0.0
    calcium_g: float = 0.0
    phosphor_g: float = 0.0
    magnesium_g: float = 0.0
    natrium_g: float = 0.0
    kalium_g: float = 0.0
    eisen_mg: float = 0.0
    kupfer_mg: float = 0.0
    zink_mg: float = 0.0
    mangan_mg: float = 0.0
    selen_mg: float = 0.0
    jod_mg: float = 0.0
    vit_a_ie: float = 0.0
    vit_d_ie: float = 0.0
    vit_e_mg: float = 0.0
    vit_b1_mg: float = 0.0
    biotin_mcg: float = 0.0
    # Felder aus AS_FELDER, für die in der DB kein Wert hinterlegt ist
    fehlende_felder: tuple = ()
    # pcv XP (GfE 2014) in % der TS; None → Schätzung aus Rohprotein
    pcv_xp_pct: Optional[float] = None
    kategorie: str = ""


@dataclass
class RationsErgebnis:
    """Ergebnis der Rationsberechnung (Istwerte)."""
    trockenmasse_kg: float = 0.0
    energie_mj: float = 0.0
    rohprotein_g: float = 0.0
    pcv_xp_g: float = 0.0           # praecaecal verdauliches Rohprotein (GfE)
    lysin_g: float = 0.0
    methionin_g: float = 0.0
    rohfett_g: float = 0.0
    rohfaser_g: float = 0.0
    staerke_g: float = 0.0
    zucker_g: float = 0.0
    nsc_g: float = 0.0
    calcium_g: float = 0.0
    phosphor_g: float = 0.0
    magnesium_g: float = 0.0
    natrium_g: float = 0.0
    kalium_g: float = 0.0
    eisen_mg: float = 0.0
    kupfer_mg: float = 0.0
    zink_mg: float = 0.0
    mangan_mg: float = 0.0
    selen_mg: float = 0.0
    jod_mg: float = 0.0
    vit_a_ie: float = 0.0
    vit_d_ie: float = 0.0
    vit_e_mg: float = 0.0
    vit_b1_mg: float = 0.0
    biotin_mcg: float = 0.0

    # Prozentwerte bezogen auf TS
    nsc_pct_von_ts: float = 0.0
    staerke_pct_von_ts: float = 0.0

    # Felder, deren Ist-Wert unvollständig ist (mind. eine Position ohne Wert)
    # → Ist-Wert ist eine Untergrenze. Positionsnamen je Feld in
    #   positionen_ohne_wert.
    unvollstaendige_felder: list = field(default_factory=list)
    positionen_ohne_wert: dict = field(default_factory=dict)
    # Positionen, deren pcv XP aus dem Rohprotein geschätzt wurde
    pcv_xp_geschaetzt: list = field(default_factory=list)


@dataclass
class DifferenzWerte:
    """Differenz Ist - Bedarf. Negativ = Unterversorgung."""
    energie_mj: float = 0.0
    rohprotein_g: float = 0.0
    lysin_g: float = 0.0
    calcium_g: float = 0.0
    phosphor_g: float = 0.0
    magnesium_g: float = 0.0
    natrium_g: float = 0.0
    kupfer_mg: float = 0.0
    zink_mg: float = 0.0
    mangan_mg: float = 0.0
    selen_mg: float = 0.0
    vit_e_mg: float = 0.0
    # Status
    nsc_uebersteigt_limit: bool = False
    staerke_uebersteigt_limit: bool = False
    # TS-Aufnahme in % des Bedarfs (>120% = Warnschwelle, >150% = kritisch)
    ts_ueberschreitung_pct: float = 0.0


# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# pcv XP-Schätzung aus Rohprotein (wenn kein Analysen-/Herstellerwert vorliegt)
# Grundlage: DXP-/XP-Werte der Gruber-Tabelle Pferd (LfL), Nährstofftabellen
# 8.5.3–8.5.7. [Annahme] DXP der Gruber-Tabelle ≈ pcv XP der GfE 2014
# (Erhaltung 500 kg: Gruber 321 g DXP, GfE 315 g pcv XP).
#  • Raufutter: lineare Regression über 13 Wiesenheu-Zeilen (XP 82–160 g/kg TS,
#    r = 0,997): DXP = 0,837 × XP − 26,1 (g/kg TS). Unter 80 g XP: Anteil 0,51,
#    über 160 g XP: Anteil 0,674 (Randwerte der Regression).
#  • Alle anderen Kategorien: 0,72 (Gruber 8645 "Kraftfutter Reit-, Fahr-,
#    Zugpferd mineralisiert": 96/133 g). Einzelfuttermittel weichen ab
#    (Hafer 0,79, Mais 0,72, Sonnenblumensamen 0,62, Soja-ES 0,91).
# ---------------------------------------------------------------------------
PCV_ANTEIL_KRAFTFUTTER = 96 / 133
_HEU_REG_STEIGUNG, _HEU_REG_ACHSE = 0.8372, -26.09


def pcv_xp_aus_xp(xp_pct: float, raufutter: bool) -> float:
    """Schätzt pcv XP (% i. TS) aus Rohprotein (% i. TS)."""
    if xp_pct <= 0:
        return 0.0
    if not raufutter:
        return xp_pct * PCV_ANTEIL_KRAFTFUTTER
    xp_g = xp_pct * 10
    if xp_g < 80:
        return xp_pct * 0.511
    if xp_g > 160:
        return xp_pct * 0.674
    return (_HEU_REG_STEIGUNG * xp_g + _HEU_REG_ACHSE) / 10


def pcv_xp_je_kg_ts(pos: "RationsPosition") -> tuple:
    """(pcv XP % i. TS, geschätzt?) für eine Position."""
    if pos.pcv_xp_pct is not None:
        return pos.pcv_xp_pct, False
    raufutter = (pos.kategorie or "").lower().startswith("raufutter")
    return pcv_xp_aus_xp(pos.rohprotein_pct, raufutter), True


def berechne_ration(positionen: list[RationsPosition]) -> RationsErgebnis:
    """
    Berechnet den Gesamt-Nährstoffgehalt einer Futterration.
    Alle Mengen in Frischmasse, alle Nährwerte pro kg TS.
    Gibt absolute Mengen pro Tag zurück.
    """
    erg = RationsErgebnis()

    for pos in positionen:
        # Trockenmasse dieser Position
        ts_faktor = 1.0 - pos.wassergehalt_pct / 100.0
        tm_kg = pos.menge_kg * ts_faktor

        erg.trockenmasse_kg += tm_kg
        erg.energie_mj      += tm_kg * pos.energie_mj_me
        erg.rohprotein_g    += tm_kg * pos.rohprotein_pct * 10      # % → g/kg → g
        pcv_pct, geschaetzt = pcv_xp_je_kg_ts(pos)
        erg.pcv_xp_g        += tm_kg * pcv_pct * 10
        if geschaetzt and tm_kg > 0 and pos.rohprotein_pct > 0:
            erg.pcv_xp_geschaetzt.append(pos.name)
        erg.lysin_g         += tm_kg * pos.lysin_g
        erg.methionin_g     += tm_kg * pos.methionin_g
        erg.rohfett_g       += tm_kg * pos.rohfett_pct * 10
        erg.rohfaser_g      += tm_kg * pos.rohfaser_pct * 10
        erg.staerke_g       += tm_kg * pos.staerke_pct * 10
        erg.zucker_g        += tm_kg * pos.zucker_pct * 10
        erg.nsc_g           += tm_kg * pos.nsc_pct * 10
        erg.calcium_g       += tm_kg * pos.calcium_g
        erg.phosphor_g      += tm_kg * pos.phosphor_g
        erg.magnesium_g     += tm_kg * pos.magnesium_g
        erg.natrium_g       += tm_kg * pos.natrium_g
        erg.kalium_g        += tm_kg * pos.kalium_g
        erg.eisen_mg        += tm_kg * pos.eisen_mg
        erg.kupfer_mg       += tm_kg * pos.kupfer_mg
        erg.zink_mg         += tm_kg * pos.zink_mg
        erg.mangan_mg       += tm_kg * pos.mangan_mg
        erg.selen_mg        += tm_kg * pos.selen_mg
        erg.jod_mg          += tm_kg * pos.jod_mg
        erg.vit_a_ie        += tm_kg * pos.vit_a_ie
        erg.vit_d_ie        += tm_kg * pos.vit_d_ie
        erg.vit_e_mg        += tm_kg * pos.vit_e_mg
        erg.vit_b1_mg       += tm_kg * pos.vit_b1_mg
        erg.biotin_mcg      += tm_kg * pos.biotin_mcg

        if tm_kg > 0:
            for feld in pos.fehlende_felder:
                erg.positionen_ohne_wert.setdefault(feld, []).append(pos.name)

    erg.unvollstaendige_felder = sorted(erg.positionen_ohne_wert)

    if erg.trockenmasse_kg > 0:
        erg.staerke_pct_von_ts = (erg.staerke_g / erg.trockenmasse_kg) / 10
        erg.nsc_pct_von_ts     = (erg.nsc_g     / erg.trockenmasse_kg) / 10

    return erg


def berechne_differenz(ist: RationsErgebnis, bedarf: Bedarfswerte,
                       diagnosen: list = None) -> DifferenzWerte:
    """
    Berechnet die Differenz Ist minus Bedarf.
    Negative Werte = Unterversorgung.
    """
    dif = DifferenzWerte()
    dif.energie_mj    = ist.energie_mj    - bedarf.energie_mj
    dif.rohprotein_g  = ist.rohprotein_g  - bedarf.rp_g
    dif.lysin_g       = ist.lysin_g       - bedarf.lysin_g
    dif.calcium_g     = ist.calcium_g     - bedarf.calcium_g
    dif.phosphor_g    = ist.phosphor_g    - bedarf.phosphor_g
    dif.magnesium_g   = ist.magnesium_g   - bedarf.magnesium_g
    dif.natrium_g     = ist.natrium_g     - bedarf.natrium_g
    dif.kupfer_mg     = ist.kupfer_mg     - bedarf.kupfer_mg
    dif.zink_mg       = ist.zink_mg       - bedarf.zink_mg
    dif.mangan_mg     = ist.mangan_mg     - bedarf.mangan_mg
    dif.selen_mg      = ist.selen_mg      - bedarf.selen_mg
    dif.vit_e_mg      = ist.vit_e_mg      - bedarf.vit_e_mg

    if diagnosen is None:
        diagnosen = []

    # NSC-Limit-Prüfung
    if bedarf.nsc_max_pct and ist.nsc_pct_von_ts > bedarf.nsc_max_pct:
        dif.nsc_uebersteigt_limit = True
    if bedarf.stärke_max_pct and ist.staerke_pct_von_ts > bedarf.stärke_max_pct:
        dif.staerke_uebersteigt_limit = True

    # TS-Überschreitung berechnen (>120% = Hinweis, Mineralwerte werden dann
    # fälschlicherweise als überhöht ausgewiesen – eigentlich ein Mengenproblem)
    if bedarf.trockenmasse_kg > 0:
        dif.ts_ueberschreitung_pct = (
            ist.trockenmasse_kg / bedarf.trockenmasse_kg * 100
        )

    return dif


def position_aus_db_row(row: dict, menge_kg: float) -> RationsPosition:
    """Erstellt eine RationsPosition aus einem Datenbankdatensatz."""
    def s(key):
        return row.get(key) or 0.0

    nsc = s("nsc_pct") or (s("staerke_pct") + s("zucker_pct"))

    return RationsPosition(
        futtermittel_id = row["id"],
        name            = row["name"],
        menge_kg        = menge_kg,
        # 0 % Wasser (z. B. Öl) ist gültig → nur bei fehlendem Wert 12 % annehmen
        wassergehalt_pct= (12.0 if row.get("wassergehalt_pct") is None
                           else row["wassergehalt_pct"]),
        energie_mj_me   = s("energie_mj_me"),
        rohprotein_pct  = s("rohprotein_pct"),
        lysin_g         = s("lysin_g"),
        methionin_g     = s("methionin_g"),
        rohfett_pct     = s("rohfett_pct"),
        rohfaser_pct    = s("rohfaser_pct"),
        staerke_pct     = s("staerke_pct"),
        zucker_pct      = s("zucker_pct"),
        nsc_pct         = nsc,
        calcium_g       = s("calcium_g"),
        phosphor_g      = s("phosphor_g"),
        magnesium_g     = s("magnesium_g"),
        natrium_g       = s("natrium_g"),
        kalium_g        = s("kalium_g"),
        eisen_mg        = s("eisen_mg"),
        kupfer_mg       = s("kupfer_mg"),
        zink_mg         = s("zink_mg"),
        mangan_mg       = s("mangan_mg"),
        selen_mg        = s("selen_mg"),
        jod_mg          = s("jod_mg"),
        vit_a_ie        = s("vit_a_ie"),
        vit_d_ie        = s("vit_d_ie"),
        vit_e_mg        = s("vit_e_mg"),
        vit_b1_mg       = s("vit_b1_mg"),
        biotin_mcg      = s("biotin_mcg"),
        fehlende_felder = tuple(f for f in AS_FELDER if row.get(f) is None),
        pcv_xp_pct      = row.get("pcv_xp_pct"),
        kategorie       = row.get("kategorie") or "",
    )


def heu_als_position(qualitaet: dict, menge_kg: float,
                     verlust_pct: float = 0.0) -> RationsPosition:
    """Erstellt eine RationsPosition für Heu aus einem Heu-Qualitätsdatensatz."""
    e_mitte = (qualitaet["energie_min"] + qualitaet["energie_max"]) / 2
    rp_mitte = (qualitaet["rp_min_pct"] + qualitaet["rp_max_pct"]) / 2
    zs_max = qualitaet.get("zucker_staerke_max_pct", 12.0)
    nsc_heu = zs_max * 0.8  # konservative Schätzung
    aufgenommen_kg = menge_kg * (1.0 - verlust_pct / 100.0)

    return RationsPosition(
        futtermittel_id      = -qualitaet["id"],
        name                 = f"Heu (Qualität: {qualitaet['bezeichnung']})",
        menge_kg             = aufgenommen_kg,
        menge_verabreicht_kg = menge_kg,
        verlust_pct          = verlust_pct,
        wassergehalt_pct= 12.0,
        energie_mj_me   = e_mitte,
        rohprotein_pct  = rp_mitte,
        kategorie       = "Raufutter",
        # rp_mitte ist in % TS → ×10 = g RP/kg TS; davon Lysin ~3,8 % bzw.
        # Methionin ~1,3 % des RP (Schätzwert Wiesenheu). Vorher fehlte der
        # Faktor 10 (Ergebnis um Faktor 10 zu niedrig).
        lysin_g         = rp_mitte * 10 * HEU_LYSIN_ANTEIL_RP,
        methionin_g     = rp_mitte * 10 * HEU_METHIONIN_ANTEIL_RP,
        rohfaser_pct    = 30.0,
        zucker_pct      = zs_max * 0.6,
        staerke_pct     = zs_max * 0.2,
        nsc_pct         = nsc_heu,
        calcium_g       = 5.0,
        phosphor_g      = 2.0,
        magnesium_g     = 1.5,
        natrium_g       = 0.5,
        kalium_g        = 20.0,
        eisen_mg        = 200.0,
        kupfer_mg       = 6.0,
        zink_mg         = 25.0,
        mangan_mg       = 60.0,
        selen_mg        = 0.05,
        vit_e_mg        = 20.0,    # konservativ (gelagertes Heu), Frischheu bis 40 mg/kg TS
        vit_a_ie        = 1500.0,  # DLG-Mittelwert Wiesenheu 800–2500 IE/kg TS;
                                   # nach 6 Mon. Lagerung ggf. unter 1000 IE/kg TS
        biotin_mcg      = 150.0,   # DLG: 100–300 µg/kg TS, konservativer Mittelwert
    )
