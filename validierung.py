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
    if "shetland" in rasse and kgw > 200:
        hinweise.append(f"Shetland Pony mit {kgw:.0f} kg: Gewicht prüfen.")
    if "warmblut" in rasse and kgw < 300:
        hinweise.append(f"Warmblut mit {kgw:.0f} kg: Gewicht prüfen.")
    if kgw > 900:
        hinweise.append(f"Gewicht {kgw:.0f} kg: ungewöhnlich hoch — bitte prüfen.")

    return hinweise
