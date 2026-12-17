"""
Nährstoffbedarfsberechnung nach GfE (Gesellschaft für Ernährungsphysiologie)
Empfehlungen zur Energie- und Nährstoffversorgung der Pferde, 6. Auflage
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Datenklassen
# ---------------------------------------------------------------------------

@dataclass
class PferdeParameter:
    """Eingabeparameter für ein Pferd."""
    gewicht_kg: float
    alter_jahre: float
    rasse_typ: str = "Warmblut (allgemein)"   # siehe RASSENFAKTOR_ENERGIE für vollständige Liste
    nutzung: str = "Freizeit"        # Freizeit | Leichte_Arbeit | Mittlere_Arbeit | Schwere_Arbeit
    geschlecht: str = "Stute"        # Stute | Hengst | Wallach
    traechtigkeit: int = 0           # 0 = nein, 1..11 = Trächtigkeitsmonat
    laktation: int = 0               # 0 = nein, 1..6 = Laktationsmonat
    diagnosen: list = field(default_factory=list)
        # mögliche Werte: EMS, Cushing, PSSM1, PSSM2_MIM, Hufrehe, COPD
        # PSSM2_MIM = klinischer Verdacht Muskelerkrankung / PSSM2 histopathol. / MFM
        # PSSM1     = GYS1-Gentest positiv (einzig valider nicht-invasiver Test)

    # Individuelle Overrides (None = GfE-Standard)
    override_energie_mj:  Optional[float] = None
    override_rp_g:        Optional[float] = None
    override_selen_mg:    Optional[float] = None
    override_nsc_max_pct: Optional[float] = None
    override_begruendung: Optional[str]   = None
    raufutter_min_kg:     Optional[float] = None   # Verhaltensminimum Raufutter
    bcs:                  Optional[float] = None   # Body Condition Score 1–9 (Henneke), optional
    weide_typ:     str   = "Kein_Weidegang"  # Kein_Weidegang | Paddock | Weidegang
    weide_stunden: float = 0.0               # Stunden/Tag (nur bei Weidegang relevant)


@dataclass
class Bedarfswerte:
    """Täglicher Nährstoffbedarf."""
    # Energie
    energie_mj: float = 0.0         # MJ ME/Tag

    # Protein
    rp_g: float = 0.0               # Rohprotein (XP) g/Tag – nur Orientierung (NRC 2007)
    pcv_xp_g: float = 0.0           # praecaecal verdauliches Rohprotein g/Tag (GfE 2014)
    energie_bcs_faktor: float = 1.0 # angewandte BCS-Korrektur auf die Energie
    gfe_typ: str = ""               # GfE-Rassengruppe (Warmblut/Vollblut/Pony/Sonstige)
    lysin_g: float = 0.0            # g/Tag
    methionin_g: float = 0.0        # g/Tag

    # Makromineralien (g/Tag)
    calcium_g: float = 0.0
    phosphor_g: float = 0.0
    magnesium_g: float = 0.0
    natrium_g: float = 0.0
    kalium_g: float = 0.0

    # Spurenelemente (mg/Tag)
    eisen_mg: float = 0.0
    kupfer_mg: float = 0.0
    zink_mg: float = 0.0
    mangan_mg: float = 0.0
    selen_mg: float = 0.0
    jod_mg: float = 0.0
    kobalt_mg: float = 0.0

    # Vitamine
    vit_a_ie: float = 0.0           # IE/Tag
    vit_d_ie: float = 0.0           # IE/Tag
    vit_e_mg: float = 0.0           # mg/Tag
    vit_b1_mg: float = 0.0          # mg/Tag
    biotin_mcg: float = 0.0         # µg/Tag

    # Sondergrenzen (bei Erkrankungen)
    nsc_max_pct: Optional[float] = None   # max. NSC (Stärke+Zucker) in % der TS
    stärke_max_pct: Optional[float] = None
    trockenmasse_kg: float = 0.0         # empfohlene TS-Aufnahme/Tag
    trockenmasse_quelle: str = "GfE Nährstoffbedarf"  # oder "Verhaltensminimum"

    # Weide-Zusatzinfo (kein GfE-Bedarf, nur Hinweis)
    weide_nsc_hinweis_g: float = 0.0
    weide_warnung: bool = False


# ---------------------------------------------------------------------------
# Faktoren
# ---------------------------------------------------------------------------

# Nutzungs-Energiefaktoren (Multiplikator auf Erhaltungsbedarf)
# Freizeit 1,10 = GfE-Haltungszuschlag ca. 10 % (Auslauf/Offenstall, AK Pferd
# nach GfE 2014). Arbeit: Verhältnis Arbeit/Erhaltung lt. Gruber-Tab. 9
# (500 kg: 66,1/79,8/99,8 zu 53,8 MJ = 1,23/1,48/1,86).
NUTZUNGSFAKTOR_ENERGIE = {
    "Freizeit":        1.10,   # GfE: Erhaltung=1.0, Freizeit/Weidegang max. 1.10
    "Leichte_Arbeit":  1.25,   # angepasst nach unten wegen verschobener Skala
    "Mittlere_Arbeit": 1.50,
    "Schwere_Arbeit":  1.85,
}

# Nutzungs-Proteinfaktoren
# NRC 2007 Rohprotein-Bedarf (g CP/kg KGW) – nur Basis für die Lysinberechnung.
NRC_CP_G_JE_KG = {
    "Freizeit":        1.26,
    "Leichte_Arbeit":  1.398,
    "Mittlere_Arbeit": 1.536,
    "Schwere_Arbeit":  1.724,
}
LYSIN_ANTEIL_NRC_CP = 0.043   # NRC 2007: Lysin = 4,3 % des CP-Bedarfs

NUTZUNGSFAKTOR_PROTEIN = {
    "Freizeit":        1.10,
    "Leichte_Arbeit":  1.15,
    "Mittlere_Arbeit": 1.35,   # K3: GfE-Soll 900-1100g/500kg → 945g ✅
    "Schwere_Arbeit":  1.60,   # K3: GfE-Soll 1200-1500g/600kg → 1344g ✅
}

# Rasse-/Typ-Korrekturfaktor (Vorversion) – wird für die Energie NICHT mehr
# verwendet (Ersatz: GFE_ME_ERHALTUNG / gfe_typ). Nur noch als Rassenliste.
RASSENFAKTOR_ENERGIE = {
    # ── Warmblut (Sportpferde, europäische Reitpferde) ─────────────
    "Warmblut (allgemein)": 1.00,
    "Hannoveraner":         1.00,
    "Holsteiner":           1.00,
    "Westfale":             1.00,
    "Oldenburger":          1.00,
    "Trakehner":            1.00,
    "KWPN":                 1.00,
    "Bayerisches Warmblut": 1.00,
    "Schwedisches Warmblut":1.00,
    "Selle Français":       1.00,
    "Österreichisches Warmblut": 1.00,
    "Andalusier / PRE":     1.00,
    "Lusitano":             1.00,
    "Appaloosa":            0.97,   # leichter Futtertyp
    "Quarter Horse":        0.95,   # leichter Futtertyp (American stock horse)
    "Paint Horse":          0.95,
    "Morgan":               0.95,
    # ── Vollblut / orientalische Rassen ────────────────────────────
    "Vollblut (Thoroughbred)": 1.10,  # höherer Grundumsatz
    "Araber / Vollblutaraber": 1.05,
    "Anglo-Araber":         1.05,
    "Shagya-Araber":        1.03,
    # ── Friesen / Halbblut ─────────────────────────────────────────
    "Friese":               0.93,   # schwerer Körperbau, leichter Futtertyp
    "Freiberger":           0.93,
    "Rocky Mountain Horse": 0.95,
    # ── Haflinger & Cobs (leichte Futtertypen) ─────────────────────
    "Haflinger":            0.88,   # bekannter leichter Futtertyp
    "Tinker / Irish Cob":   0.87,   # sehr leichter Futtertyp
    "Gypsy Cob":            0.87,
    "Shire":                0.90,
    "Clydesdale":           0.90,
    "Percheron":            0.90,
    # ── Kaltblut ───────────────────────────────────────────────────
    "Kaltblut (allgemein)": 0.90,
    "Noriker":              0.90,
    "Belgier":              0.88,
    "Schwarzwälder Fuchs":  0.90,
    "Süddeutsches Kaltblut":0.90,
    "Schleswig":            0.90,
    # ── Pony / Kleinpferd ──────────────────────────────────────────
    "Pony (allgemein)":     0.85,
    "Deutsches Reitpony":   0.85,
    "Connemara":            0.85,
    "New Forest Pony":      0.85,
    "Paso Fino":            0.85,
    "Lewitzer":             0.85,
    "Dülmener":             0.84,
    "Fjordpferd":           0.83,   # leichter Futtertyp
    "Welsh Pony":           0.83,
    "Exmoor Pony":          0.82,
    "Isländer":             0.80,   # extrem leichter Futtertyp
    "Shetland Pony":        0.78,   # sehr leichter Futtertyp
    # ── Rückwärtskompatibilität (alte DB-Einträge) ──────────────────
    "Warmblut":             1.00,
    "Vollblut":             1.10,
    "Pony":                 0.85,
    "Kaltblut":             0.90,
}


# ---------------------------------------------------------------------------
# GfE 2014 – Versorgungsempfehlungen Erhaltung je Tier und Tag
# Quelle: LWK NRW, "Empfehlungen Pferdefütterung" (nach GfE 2014), Tabellen
# 100–800 kg Lebendmasse. Zwischenwerte linear interpoliert; außerhalb
# 100–800 kg über KM^0,75 vom Randwert skaliert (GfE-Werte folgen KM^0,75).
# ---------------------------------------------------------------------------
GFE_LM_STUETZSTELLEN = (100, 200, 300, 400, 500, 600, 700, 800)
GFE_ERHALTUNG = {
    "pcv_xp_g":    (95, 160, 215, 270, 315, 365, 410, 450),
    "calcium_g":   (5.2, 8.7, 11.9, 14.7, 17.4, 19.9, 22.4, 24.7),
    "phosphor_g":  (3.6, 6.0, 8.2, 10.1, 12.0, 13.7, 15.4, 17.0),
    "magnesium_g": (1.7, 2.8, 3.8, 4.8, 5.6, 6.5, 7.3, 8.0),
    "natrium_g":   (0.9, 1.4, 2.0, 2.4, 2.9, 3.3, 3.7, 4.1),
    "kalium_g":    (4.4, 7.4, 10.0, 12.4, 14.7, 16.8, 18.9, 20.9),
    "chlorid_g":   (0.5, 0.8, 1.1, 1.3, 1.6, 1.8, 2.0, 2.2),
    "eisen_mg":    (125, 215, 290, 360, 425, 485, 545, 600),
    "kupfer_mg":   (30, 55, 70, 90, 105, 120, 135, 150),
    "zink_mg":     (125, 215, 290, 360, 425, 485, 545, 600),
    "mangan_mg":   (125, 215, 290, 360, 425, 485, 545, 600),
    "selen_mg":    (0.30, 0.55, 0.70, 0.90, 1.05, 1.20, 1.35, 1.50),
    "jod_mg":      (0.50, 0.80, 1.10, 1.35, 1.60, 1.80, 2.05, 2.25),
    "vit_a_ie":    (4500, 8000, 11000, 13500, 16000, 18000, 20500, 22500),
    "vit_d_ie":    (900, 1600, 2200, 2700, 3200, 3600, 4100, 4500),
    "vit_e_mg":    (160, 270, 360, 450, 530, 610, 680, 750),
    "vit_b1_mg":   (10, 15, 20, 25, 30, 35, 40, 45),
}


def gfe_tabellenwert(feld: str, kgw: float) -> float:
    """GfE-2014-Erhaltungsempfehlung für ein Feld bei kgw kg Lebendmasse."""
    xs, ys = GFE_LM_STUETZSTELLEN, GFE_ERHALTUNG[feld]
    if kgw <= xs[0]:
        return ys[0] * (kgw / xs[0]) ** 0.75
    if kgw >= xs[-1]:
        return ys[-1] * (kgw / xs[-1]) ** 0.75
    for i in range(len(xs) - 1):
        if xs[i] <= kgw <= xs[i + 1]:
            t = (kgw - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]


# GfE 2014: ME-Erhaltung MJ/kg KM^0,75 nach Rassengruppe (Kienzle et al. 2010)
GFE_ME_ERHALTUNG = {
    "Warmblut": 0.52,
    "Vollblut": 0.64,
    "Pony":     0.40,
    "Sonstige": 0.45,   # GfE: 0,40–0,50 → Mitte [Annahme]
}

# pcv XP: Verhältnis Arbeit/Erhaltung aus Gruber-Tab. 9 (500 kg: 321/352/395/475 g)
GFE_PCV_ARBEIT = {
    "Freizeit":        1.0,
    "Leichte_Arbeit":  352 / 321,
    "Mittlere_Arbeit": 395 / 321,
    "Schwere_Arbeit":  475 / 321,
}

_GFE_WARMBLUT = {
    "Warmblut (allgemein)", "Hannoveraner", "Holsteiner", "Westfale",
    "Oldenburger", "Trakehner", "KWPN", "Bayerisches Warmblut",
    "Schwedisches Warmblut", "Selle Français", "Österreichisches Warmblut",
    "Warmblut",
}
_GFE_VOLLBLUT = {"Vollblut (Thoroughbred)", "Vollblut"}
_GFE_PONY = {
    "Pony (allgemein)", "Deutsches Reitpony", "Connemara", "New Forest Pony",
    "Lewitzer", "Dülmener", "Fjordpferd", "Welsh Pony", "Exmoor Pony",
    "Isländer", "Shetland Pony", "Pony",
}


def gfe_typ(rasse: str) -> str:
    """Ordnet eine Rasse einer GfE-Gruppe zu (Warmblut/Vollblut/Pony/Sonstige)."""
    if rasse in _GFE_WARMBLUT:
        return "Warmblut"
    if rasse in _GFE_VOLLBLUT:
        return "Vollblut"
    if rasse in _GFE_PONY:
        return "Pony"
    return "Sonstige"


def bcs_energiefaktor(bcs: Optional[float], alter_jahre: float) -> float:
    """Energie-Korrektur nach Body Condition Score (1–9).
    Zielbereich nach Gruber (LfL): BCS 5, alte Pferde 5–6.
    GfE/Gruber nennen keinen Zahlenfaktor ("entsprechend korrigieren"),
    daher [Annahme]: je BCS-Punkt außerhalb des Zielbereichs ±5 %, max. ±15 %."""
    if bcs is None or bcs <= 0:
        return 1.0
    ziel_min, ziel_max = (5.0, 6.0) if alter_jahre >= 20 else (5.0, 5.0)
    if bcs > ziel_max:
        abw = -(bcs - ziel_max)
    elif bcs < ziel_min:
        abw = ziel_min - bcs
    else:
        return 1.0
    return max(0.85, min(1.15, 1.0 + 0.05 * abw))


# ---------------------------------------------------------------------------
# Kernberechnung
# ---------------------------------------------------------------------------

def berechne_bedarf(p: PferdeParameter) -> Bedarfswerte:
    """
    Berechnet den täglichen Nährstoffbedarf nach GfE-Empfehlungen.
    Gibt ein Bedarfswerte-Objekt zurück.
    """
    b = Bedarfswerte()
    kgw = p.gewicht_kg

    # ----------------------------------------------------------------
    # 1. TROCKENMASSE-Aufnahme (GfE: 1,5–2% des KGW/Tag als TS)
    # ----------------------------------------------------------------
    if p.nutzung in ("Mittlere_Arbeit", "Schwere_Arbeit"):
        tm_pct = 0.020
    else:
        tm_pct = 0.018

    # K6: Jungpferde haben höhere TS-Aufnahme als adulte Pferde (GfE: <2J 2.5-3.5%)
    if p.alter_jahre < 2:
        tm_pct = 0.030
    elif p.alter_jahre < 3:
        tm_pct = 0.025

    b.trockenmasse_kg = kgw * tm_pct

    # ----------------------------------------------------------------
    # 2. ENERGIE (MJ ME/Tag)
    # GfE 2014: E_erh = f_typ × KM^0,75 (MJ ME); f_typ Warmblut 0,52,
    # Engl. Vollblut 0,64, Pony 0,40, sonstige Rassen 0,40–0,50 (Kienzle et al.
    # 2010, in GfE 2014; Tabellen LWK NRW / AK Pferd). Für "Sonstige" wird die
    # Mitte 0,45 verwendet [Annahme]; Gruber-Tab. 9 (800 kg sonstige) ≈ 0,446.
    # ----------------------------------------------------------------
    b.gfe_typ = gfe_typ(p.rasse_typ)
    e_erhalt = GFE_ME_ERHALTUNG[b.gfe_typ] * (kgw ** 0.75)

    nf_e = NUTZUNGSFAKTOR_ENERGIE.get(p.nutzung, 1.2)
    b.energie_mj = e_erhalt * nf_e

    # Trächtigkeit: letztes Drittel (ab Monat 8) → +10–25%
    if p.traechtigkeit >= 9:
        b.energie_mj *= 1.25
    elif p.traechtigkeit >= 7:
        b.energie_mj *= 1.12

    # Laktation: frühe Laktation +50%, spätere +25%
    if p.laktation >= 1:
        if p.laktation <= 3:
            b.energie_mj *= 1.50
        else:
            b.energie_mj *= 1.25

    # Jungpferde < 3 Jahre: Wachstumszuschlag
    if p.alter_jahre < 1:
        b.energie_mj *= 1.70
    elif p.alter_jahre < 2:
        b.energie_mj *= 1.40
    elif p.alter_jahre < 3:
        b.energie_mj *= 1.20

    # Hengst: +10%
    if p.geschlecht == "Hengst" and p.nutzung != "Freizeit":
        b.energie_mj *= 1.10

    # BCS-Korrektur (optional)
    b.energie_bcs_faktor = bcs_energiefaktor(p.bcs, p.alter_jahre)
    b.energie_mj *= b.energie_bcs_faktor

    # ----------------------------------------------------------------
    # 3. PROTEIN
    # Maßstab GfE 2014: praecaecal verdauliches Rohprotein (pcv XP).
    # Erhaltung lt. GfE-Tabelle (≈ 3 g pcv XP/kg KM^0,75; 500 kg: 315 g).
    # Arbeitszuschläge: Verhältnis Arbeit/Erhaltung aus Gruber-Tab. 9 (DXP,
    # GfE 1994/2014): leicht 1,10, mittel 1,23, schwer 1,48.
    # Rohprotein (XP) wird nur noch als Orientierung nach NRC 2007 berechnet.
    # ----------------------------------------------------------------
    b.pcv_xp_g = gfe_tabellenwert("pcv_xp_g", kgw) * GFE_PCV_ARBEIT.get(p.nutzung, 1.0)
    b.rp_g = NRC_CP_G_JE_KG.get(p.nutzung, 1.26) * kgw

    # Zuschläge (nicht aus GfE-Quellen belegt, aus Vorversion übernommen)
    prot_faktor = 1.0
    if p.laktation >= 1:
        prot_faktor *= 1.40 if p.laktation <= 3 else 1.20
    if p.traechtigkeit >= 9:
        prot_faktor *= 1.20
    if p.alter_jahre < 2:
        prot_faktor *= 1.30
    elif p.alter_jahre < 3:   # K5: 2-3J noch aktiver Muskelaufbau
        prot_faktor *= 1.10
    if p.geschlecht == "Hengst":   # K4
        prot_faktor *= 1.05
    b.pcv_xp_g *= prot_faktor
    b.rp_g     *= prot_faktor

    # Lysin: GfE nennt keinen Bedarfswert → Fallback NRC 2007:
    # Lysin = 4,3 % des NRC-CP-Bedarfs (500 kg Erhaltung: 27,1 g).
    # [Annahme] Nutzung "Freizeit" = NRC-Erhaltung (Durchschnitt).
    b.lysin_g = LYSIN_ANTEIL_NRC_CP * NRC_CP_G_JE_KG.get(p.nutzung, 1.26) * kgw
    # Methionin: weder NRC 2007 noch GfE 2014 nennen einen Bedarf. Der Wert
    # 0,014 g/kg KGW ist ein ungeprüfter Orientierungswert (kein Bedarfswert).
    b.methionin_g = 0.014 * kgw * NUTZUNGSFAKTOR_PROTEIN.get(p.nutzung, 1.1)

    # K4: Lysin/Methionin-Zuschlag Hengst (nach Basisberechnung anwenden)
    if p.geschlecht == "Hengst":
        b.lysin_g     *= 1.05
        b.methionin_g *= 1.05

    # ----------------------------------------------------------------
    # 4. MINERALSTOFFE – GfE 2014, Erhaltung (Tabelle 100–800 kg, LWK NRW).
    # Gruber-Tab. 18: für leichte bis schwere Arbeit gleiche Werte; Ergänzung
    # nur bei Na/Cl wegen Schweißverlust (über Salz/Leckstein). GfE nennt dafür
    # keinen festen Wert → bisherige Na-Zuschläge (×2 / ×3) beibehalten [Annahme].
    # ----------------------------------------------------------------
    b.calcium_g   = gfe_tabellenwert("calcium_g", kgw)
    b.phosphor_g  = gfe_tabellenwert("phosphor_g", kgw)
    b.magnesium_g = gfe_tabellenwert("magnesium_g", kgw)
    b.natrium_g   = gfe_tabellenwert("natrium_g", kgw)
    b.kalium_g    = gfe_tabellenwert("kalium_g", kgw)
    if p.nutzung == "Mittlere_Arbeit":
        b.natrium_g *= 2.00
    elif p.nutzung == "Schwere_Arbeit":
        b.natrium_g *= 3.00

    # Laktation
    if p.laktation >= 1:
        b.calcium_g   *= 1.80
        b.phosphor_g  *= 1.50
        b.magnesium_g *= 1.40

    # K1: Trächtigkeit – Ca/P-Zuschlag für Knochenaufbau des Fohlens (GfE 6. Aufl.)
    if p.traechtigkeit >= 9:
        b.calcium_g  *= 1.50   # GfE: letztes Drittel +50% Ca
        b.phosphor_g *= 1.40
    elif p.traechtigkeit >= 7:
        b.calcium_g  *= 1.25
        b.phosphor_g *= 1.20

    # ----------------------------------------------------------------
    # 5. SPURENELEMENTE (mg/Tag)
    # ----------------------------------------------------------------
    # GfE 2014 (Tabelle 100–800 kg, LWK NRW); laut Gruber-Tab. 20 gleich für
    # Erhaltung und Arbeit. Kobalt fehlt in der GfE-Tabelle → Gruber 0,5 mg
    # bei 600 kg, über KM^0,75 skaliert.
    b.eisen_mg   = gfe_tabellenwert("eisen_mg", kgw)
    b.kupfer_mg  = gfe_tabellenwert("kupfer_mg", kgw)
    b.zink_mg    = gfe_tabellenwert("zink_mg", kgw)
    b.mangan_mg  = gfe_tabellenwert("mangan_mg", kgw)
    b.selen_mg   = gfe_tabellenwert("selen_mg", kgw)
    b.jod_mg     = gfe_tabellenwert("jod_mg", kgw)
    b.kobalt_mg  = 0.5 * (kgw / 600.0) ** 0.75

    # PSSM2_MIM: erhöhter Vit-E und Se-Bedarf
    if "PSSM2_MIM" in p.diagnosen:
        b.selen_mg   *= 1.50
        b.kupfer_mg  *= 1.20

    # ----------------------------------------------------------------
    # 6. VITAMINE
    # ----------------------------------------------------------------
    # GfE 2014 (Tabelle LWK NRW): A, D, E, B1 Erhaltung.
    # Vit E: doppelte Menge bei sportlicher Beanspruchung (Gruber-Tab. 22:
    # alle Arbeitsstufen ×2). B1: doppelte Menge bei sportlich beanspruchten
    # Pferden (LWK-Fußnote) → hier ebenfalls für alle Arbeitsstufen [Annahme].
    # Vit A Trächtigkeit/Laktation: kein GfE-Wert in den Quellen → NRC 2007
    # (60 IE/kg KGW) als Fallback.
    arbeit = p.nutzung in ("Leichte_Arbeit", "Mittlere_Arbeit", "Schwere_Arbeit")
    b.vit_a_ie = gfe_tabellenwert("vit_a_ie", kgw)
    if p.traechtigkeit > 0 or p.laktation > 0:
        b.vit_a_ie = max(b.vit_a_ie, 60 * kgw)
    b.vit_d_ie = gfe_tabellenwert("vit_d_ie", kgw)
    b.vit_e_mg = gfe_tabellenwert("vit_e_mg", kgw) * (2.0 if arbeit else 1.0)

    if "PSSM2_MIM" in p.diagnosen:
        b.vit_e_mg = max(b.vit_e_mg, 2000)  # min. 2000 mg/Tag bei Myopathie

    b.vit_b1_mg  = gfe_tabellenwert("vit_b1_mg", kgw) * (2.0 if arbeit else 1.0)
    # Kein GfE-Mindestbedarf für gesunde Pferde (Darmsynthese);
    # Koeffizient 3.0 × KGW = 1.5 mg/Tag als praxisnahe Vergleichsbasis.
    # Therapeutisch bei Huf-/Hufhorn-Problemen: mind. 20.000 µg = 20 mg/Tag.
    b.biotin_mcg = 3.0 * kgw    # µg/Tag; bei Hufproblemen mind. 20.000 µg

    # ----------------------------------------------------------------
    # 7. SENIOREN-ANPASSUNG (> 20 Jahre)
    # Verdaulichkeit von RP und Phosphor sinkt; Vit-E-Bedarf steigt;
    # Trockenmasseaufnahme oft durch Zahnprobleme eingeschränkt.
    # ----------------------------------------------------------------
    if p.alter_jahre >= 20:
        b.rp_g        *= 1.15   # geringere RP-Verdaulichkeit ab 20 Jahren
        b.pcv_xp_g    *= 1.15   # (Faktor unbelegt, aus Vorversion)
        b.lysin_g     *= 1.15
        b.methionin_g *= 1.15
        b.phosphor_g  *= 1.10   # leicht reduzierte P-Verfügbarkeit
        b.vit_e_mg    *= 1.20   # erhöhter antioxidativer Bedarf
        b.trockenmasse_kg *= 0.95  # Zahnprobleme → geringere TS-Aufnahme

    # ----------------------------------------------------------------
    # 8. SONDERGRENZEN bei Erkrankungen
    # NSC-/Stärke-Limits sammeln; min() = restriktivster Wert gewinnt (BUG-D01/D02)
    # ----------------------------------------------------------------
    _nsc: list = []
    _st:  list = []

    if any(d in p.diagnosen for d in ("EMS", "Cushing")):
        _nsc.append(10.0); _st.append(8.0)
    if "PSSM1" in p.diagnosen:
        _nsc.append(10.0); _st.append(5.0)   # strengstes Stärke-Limit
    if "PSSM2_MIM" in p.diagnosen:
        _nsc.append(15.0); _st.append(10.0)
    if "Hufrehe" in p.diagnosen:
        _nsc.append(10.0); _st.append(8.0)
        b.biotin_mcg = max(b.biotin_mcg, 20000)  # Biotinbedarf bei Hufproblemen

    if _nsc: b.nsc_max_pct    = min(_nsc)
    if _st:  b.stärke_max_pct = min(_st)

    # ----------------------------------------------------------------
    # 9. INDIVIDUELLE OVERRIDES (überschreiben GfE-Berechnung)
    # ----------------------------------------------------------------
    if p.override_energie_mj is not None:
        b.energie_mj = p.override_energie_mj
    if p.override_rp_g is not None:
        b.rp_g = p.override_rp_g
    if p.override_selen_mg is not None:
        b.selen_mg = p.override_selen_mg
    # HINWEIS: Override überschreibt auch diagnosebasierte Limits (PSSM1 etc.)
    # Nur verwenden wenn Tierarzt explizit anderen Wert vorgibt.
    if p.override_nsc_max_pct is not None:
        b.nsc_max_pct = p.override_nsc_max_pct

    # Verhaltensminimum Raufutter (schlägt GfE-TS wenn höher)
    if p.raufutter_min_kg is not None:
        raufutter_ts = p.raufutter_min_kg * 0.88   # Heu ~88% TS
        if raufutter_ts > b.trockenmasse_kg:
            b.trockenmasse_kg = raufutter_ts
            b.trockenmasse_quelle = "Verhaltensminimum"

    # ----------------------------------------------------------------
    # 10. WEIDE — NSC-Schätzung aus Weidestunden
    # Faustregel: Weidegras enthält ~20% NSC in der TS, ca. 2 kg TS/h
    # ----------------------------------------------------------------
    if p.weide_typ == "Weidegang" and p.weide_stunden > 0:
        b.weide_nsc_hinweis_g = p.weide_stunden * 2.0 * 0.20 * 1000  # g NSC
        b.weide_warnung = any(d in p.diagnosen for d in
                               ("EMS", "Cushing", "Hufrehe", "PSSM1"))
    else:
        b.weide_nsc_hinweis_g = 0.0
        b.weide_warnung = False

    return b


# ---------------------------------------------------------------------------
# Übersichtstext
# ---------------------------------------------------------------------------

NUTZUNG_LABELS = {
    "Freizeit":        "Freizeit / Erhaltung",
    "Leichte_Arbeit":  "Leichte Arbeit (1–3 Std./Woche)",
    "Mittlere_Arbeit": "Mittlere Arbeit (3–5 Std./Woche)",
    "Schwere_Arbeit":  "Schwere Arbeit (>5 Std./Woche)",
}


def bedarf_als_text(p: PferdeParameter, b: Bedarfswerte) -> str:
    """Gibt eine formatierte Übersicht der Bedarfswerte zurück."""
    lines = [
        f"Bedarfsberechnung nach GfE",
        f"{'=' * 40}",
        f"Pferd:        {p.gewicht_kg:.0f} kg, {p.alter_jahre:.1f} Jahre, {p.rasse_typ}",
        f"Nutzung:      {NUTZUNG_LABELS.get(p.nutzung, p.nutzung)}",
    ]
    if p.diagnosen:
        lines.append(f"Diagnosen:    {', '.join(p.diagnosen)}")
    lines += [
        f"",
        f"Trockenmasse:     {b.trockenmasse_kg:.1f} kg/Tag",
        f"Energie:          {b.energie_mj:.1f} MJ ME/Tag",
        f"Rohprotein:       {b.rp_g:.0f} g/Tag",
        f"Lysin:            {b.lysin_g:.1f} g/Tag",
        f"",
        f"Calcium:          {b.calcium_g:.1f} g/Tag",
        f"Phosphor:         {b.phosphor_g:.1f} g/Tag",
        f"Magnesium:        {b.magnesium_g:.1f} g/Tag",
        f"Natrium:          {b.natrium_g:.1f} g/Tag",
        f"",
        f"Kupfer:           {b.kupfer_mg:.0f} mg/Tag",
        f"Zink:             {b.zink_mg:.0f} mg/Tag",
        f"Mangan:           {b.mangan_mg:.0f} mg/Tag",
        f"Selen:            {b.selen_mg:.2f} mg/Tag",
        f"",
        f"Vitamin A:        {b.vit_a_ie:.0f} IE/Tag",
        f"Vitamin E:        {b.vit_e_mg:.0f} mg/Tag",
    ]
    if b.nsc_max_pct:
        lines.append(f"NSC-Limit:        max. {b.nsc_max_pct:.0f}% der TS  ⚠")
    if b.stärke_max_pct:
        lines.append(f"Stärke-Limit:     max. {b.stärke_max_pct:.0f}% der TS  ⚠")
    if "Hufrehe" in p.diagnosen:
        lines += [
            "",
            "⚠  Hufrehe-Hinweise:",
            "   • NSC max. 10% der TS (Stärke + Zucker streng begrenzen)",
            "   • Weidegang nur frühmorgens nach Frost, max. 1–2 h",
            "   • Heu einweichen (30–60 min) um Zucker auszuspülen",
            "   • Kein frisches Grüngras, kein Obst, keine Stärketräger",
        ]
    if "COPD" in p.diagnosen:
        lines += [
            "",
            "⚠  COPD / Dämpfigkeit-Hinweise:",
            "   • Heu nur gut eingeweicht anbieten (30–60 min) oder als Heucobs",
            "   • Heulage / Silage ist Alternative zu trockenem Heu",
            "   • Keine staubigen Kraftfutter, keine trockenen Mischungen",
            "   • Stallhaltung während Pollenflug und hoher Feuchtigkeit reduzieren",
        ]
    if p.alter_jahre >= 20:
        lines += [
            "",
            f"i  Senior ({p.alter_jahre:.0f} Jahre): RP- und Vit-E-Bedarf erhöht,"
            " Trockenmasse-Aufnahme reduziert.",
        ]
    return "\n".join(lines)
