"""
Validierungsschicht — prüft Pferdedaten auf biologisch unmögliche oder
klinisch bedenkliche Parameterkombinationen.

Gibt nur Hinweistexte zurück — kein Absturz, kein Speicher-Block.
Ausnahme: PSSM1 + PSSM2_MIM wird in kunden_view.py hart geblockt (nicht hier).
"""

import logging
log = logging.getLogger(__name__)


def validiere_pferd(daten: dict) -> list:
    """
    Prüft Pferdedata auf biologisch unmögliche oder bedenkliche Kombinationen.
    Gibt eine Liste von Hinweistexten zurück (leer = alles OK).
    """
    hinweise = []
    geschlecht = daten.get("geschlecht") or ""
    diag = [d.strip() for d in (daten.get("diagnosen") or "").split(",")
            if d.strip()]
    nutzung = daten.get("nutzung") or ""
    alter   = daten.get("alter_jahre") or 0
    tracht  = daten.get("traechtigkeit") or 0
    lakt    = daten.get("laktation") or 0
    kgw     = daten.get("gewicht_kg") or 0

    # ── Biologisch unmöglich ────────────────────────────────────────
    if geschlecht == "Hengst" and lakt > 0:
        hinweise.append("Hengst + Laktation: biologisch nicht möglich.")
    if geschlecht == "Wallach" and tracht > 0:
        hinweise.append("Wallach + Trächtigkeit: biologisch nicht möglich.")
    if geschlecht == "Wallach" and lakt > 0:
        hinweise.append("Wallach + Laktation: biologisch nicht möglich.")
    if tracht > 0 and lakt > 0:
        # Kurzzeitig möglich: letzter Trächtigkeitsmonat + erste Laktation
        if not (tracht >= 10 and lakt <= 1):
            hinweise.append(
                f"Trächtigkeit Monat {tracht} + Laktation Monat {lakt}: "
                "Kombination prüfen — gleichzeitig nur im Abfohlmonat möglich.")

    # ── Klinisch bedenklich ──────────────────────────────────────────
    if alter < 1 and nutzung in ("Mittlere_Arbeit", "Schwere_Arbeit"):
        hinweise.append(
            f"Fohlen ({alter:.1f} Jahre) + {nutzung.replace('_', ' ')}: "
            "Belastung im ersten Lebensjahr nicht empfohlen.")
    if alter < 3 and nutzung == "Schwere_Arbeit":
        hinweise.append(
            f"Jungpferd ({alter:.1f} Jahre) + Schwere Arbeit: "
            "Skelettreife noch nicht abgeschlossen — bitte prüfen.")

    # ── Gewicht plausibel? ───────────────────────────────────────────
    rasse = (daten.get("rasse_typ") or "").lower()

    # Geordnete Tabelle: spezifische Rassen zuerst, catch-alls zuletzt.
    # Erste Übereinstimmung gewinnt (break nach Fund).
    _GEWICHT_GRENZEN = [
        # (schluessel, min_kg, max_kg, bezeichnung)
        # ── Pony / Kleinpferd ──
        ("shetland",             50,  225, "Shetland Pony"),
        ("exmoor",              100,  340, "Exmoor Pony"),
        ("dülmener",            100,  320, "Dülmener"),
        ("new forest",          120,  400, "New Forest Pony"),
        ("welsh",                80,  460, "Welsh Pony/Cob"),
        ("lewitzer",            150,  420, "Lewitzer"),
        ("deutsches reitpony",  170,  440, "Deutsches Reitpony"),
        ("reitpony",            150,  440, "Reitpony"),
        ("connemara",           170,  440, "Connemara"),
        ("fjordpferd",          280,  540, "Fjordpferd"),
        ("isländer",            240,  440, "Isländer"),
        ("paso fino",           200,  480, "Paso Fino"),
        ("pony",                 80,  520, "Pony"),           # catch-all Kleinpferd
        # ── Robustpferd / Cob ──
        ("haflinger",           300,  620, "Haflinger"),
        ("tinker",              350,  720, "Tinker"),
        ("gypsy cob",           350,  720, "Gypsy Cob"),
        ("irish cob",           350,  720, "Irish Cob"),
        # ── Vollblut / Araber ──
        ("araber",              270,  580, "Araber"),
        ("vollblut",            270,  620, "Vollblut"),
        ("thoroughbred",        270,  620, "Thoroughbred"),
        # ── Kaltblut schwer ──
        ("belgier",             600, 1350, "Belgier"),
        ("percheron",           580, 1250, "Percheron"),
        ("shire",               680, 1400, "Shire"),
        ("clydesdale",          580, 1200, "Clydesdale"),
        # ── Kaltblut leicht ──
        ("schwarzwälder",       380,  780, "Schwarzwälder"),
        ("noriker",             500, 1000, "Noriker"),
        ("schleswig",           500,  980, "Schleswig"),
        ("kaltblut",            450, 1050, "Kaltblut"),       # catch-all Kaltblut
        # ── Warmblut ──
        ("warmblut",            350,  850, "Warmblut"),       # catch-all → last!
    ]

    _rasse_erkannt = False
    for schluessel, g_min, g_max, bezeichnung in _GEWICHT_GRENZEN:
        if schluessel in rasse:
            _rasse_erkannt = True
            if kgw > 0:
                if kgw < g_min:
                    hinweise.append(
                        f"{bezeichnung} mit {kgw:.0f} kg: Gewicht scheint zu niedrig"
                        f" (Richtwert {g_min}–{g_max} kg) — bitte prüfen.")
                elif kgw > g_max:
                    hinweise.append(
                        f"{bezeichnung} mit {kgw:.0f} kg: Gewicht scheint zu hoch"
                        f" (Richtwert {g_min}–{g_max} kg) — bitte prüfen.")
            break

    # Allgemeine Grenzen wenn keine Rasse erkannt wurde
    if not _rasse_erkannt:
        if kgw > 1400:
            hinweise.append(f"Gewicht {kgw:.0f} kg: ungewöhnlich hoch — bitte prüfen.")
        elif 0 < kgw < 30:
            hinweise.append(f"Gewicht {kgw:.0f} kg: ungewöhnlich niedrig — bitte prüfen.")

    return hinweise
