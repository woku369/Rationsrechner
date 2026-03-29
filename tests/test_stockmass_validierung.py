"""
pytest-Tests für _bewerte_stockmass (rations_view.py) und
validiere_pferd (validierung.py) — speziell Gewichts- und KI-Validierung.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from views.rations_view import _bewerte_stockmass
from validierung import validiere_pferd


# ─── _bewerte_stockmass ──────────────────────────────────────────────────────

class TestBewertestockmass:
    """KI = Gewicht(kg) / Stockmaß(m)²"""

    # ── Shetland ──────────────────────────────────────────────────────
    def test_shetland_normalgewicht(self):
        """130 kg bei 97 cm → KI ≈ 138 → Normalgewicht"""
        text, farbe = _bewerte_stockmass("Shetland Pony", 130, 97)
        assert "Normal" in text, f"Erwartet Normalgewicht, bekam: {text!r}"
        assert "#D4EDDA" in farbe

    def test_shetland_leicht_uebergewichtig(self):
        """175 kg bei 97 cm → KI ≈ 186 > ki_max=158 aber ≤ 158*1.15=182? 
        Nein: 186 > 182 → deutlich übergewichtig"""
        text, _ = _bewerte_stockmass("Shetland Pony", 175, 97)
        assert "übergewichtig" in text.lower(), f"Erwartet übergewichtig: {text!r}"

    def test_shetland_untergewichtig(self):
        """60 kg bei 97 cm → KI ≈ 64 < ki_min*0.88=77 → stark untergewichtig"""
        text, farbe = _bewerte_stockmass("Shetland Pony", 60, 97)
        assert "untergewichtig" in text.lower(), f"Erwartet untergewichtig: {text!r}"
        assert "#F8D7DA" in farbe

    # ── Deutsches Reitpony ────────────────────────────────────────────
    def test_drp_normalgewicht(self):
        """280 kg bei 145 cm → KI ≈ 133 → Normalgewicht"""
        text, farbe = _bewerte_stockmass("Deutsches Reitpony", 280, 145)
        assert "Normal" in text, f"Erwartet Normalgewicht: {text!r}"
        assert "#D4EDDA" in farbe

    # ── Fjordpferd ────────────────────────────────────────────────────
    def test_fjordpferd_normalgewicht(self):
        """420 kg bei 144 cm → KI ≈ 202 → Normalgewicht"""
        text, farbe = _bewerte_stockmass("Fjordpferd", 420, 144)
        assert "Normal" in text, f"Erwartet Normalgewicht: {text!r}"
        assert "#D4EDDA" in farbe

    # ── Isländer ──────────────────────────────────────────────────────
    def test_islamder_normalgewicht(self):
        """340 kg bei 138 cm → KI ≈ 178 → Normalgewicht"""
        text, farbe = _bewerte_stockmass("Isländer", 340, 138)
        assert "Normal" in text, f"Erwartet Normalgewicht: {text!r}"
        assert "#D4EDDA" in farbe

    # ── Haflinger ─────────────────────────────────────────────────────
    def test_haflinger_normalgewicht(self):
        """440 kg bei 150 cm → KI ≈ 196 → Normalgewicht"""
        text, farbe = _bewerte_stockmass("Haflinger", 440, 150)
        assert "Normal" in text, f"Erwartet Normalgewicht: {text!r}"
        assert "#D4EDDA" in farbe

    def test_haflinger_uebergewichtig(self):
        """560 kg bei 148 cm → KI ≈ 256 > ki_max*1.15=262? 256≤262 → leicht"""
        text, _ = _bewerte_stockmass("Haflinger", 560, 148)
        assert "übergewichtig" in text.lower(), f"Erwartet übergewichtig: {text!r}"

    # ── Warmblut ──────────────────────────────────────────────────────
    def test_warmblut_normalgewicht(self):
        """600 kg bei 168 cm → KI ≈ 213 → Normalgewicht"""
        text, farbe = _bewerte_stockmass("Hannoveraner Warmblut", 600, 168)
        assert "Normal" in text, f"Erwartet Normalgewicht: {text!r}"
        assert "#D4EDDA" in farbe

    def test_warmblut_untergewichtig(self):
        """350 kg bei 168 cm → KI ≈ 124 < ki_min*0.88=157 → stark untergewichtig"""
        text, farbe = _bewerte_stockmass("Warmblut", 350, 168)
        assert "untergewichtig" in text.lower(), f"Erwartet untergewichtig: {text!r}"

    # ── Kaltblut ──────────────────────────────────────────────────────
    def test_noriker_normalgewicht(self):
        """720 kg bei 162 cm → KI ≈ 274 → Normalgewicht"""
        text, farbe = _bewerte_stockmass("Noriker", 720, 162)
        assert "Normal" in text, f"Erwartet Normalgewicht: {text!r}"
        assert "#D4EDDA" in farbe

    # ── Kein Stockmaß ─────────────────────────────────────────────────
    def test_kein_stockmass(self):
        text, farbe = _bewerte_stockmass("Warmblut", 500, 0)
        assert text == ""
        assert farbe == ""

    def test_stockmass_zu_klein(self):
        text, farbe = _bewerte_stockmass("Warmblut", 500, 30)
        assert text == ""


# ─── validiere_pferd — Gewichtsplausibilität ─────────────────────────────────

def _pferd(**kwargs):
    base = dict(
        geschlecht="Wallach", alter_jahre=6,
        traechtigkeit=0, laktation=0,
        nutzung="Leichte_Arbeit", gewicht_kg=500,
        rasse_typ="Warmblut", diagnosen="",
    )
    base.update(kwargs)
    return base


class TestValidierePferdGewicht:

    def test_shetland_ok(self):
        h = validiere_pferd(_pferd(rasse_typ="Shetland Pony", gewicht_kg=130))
        gewicht_hinweise = [x for x in h if "kg" in x and "Gewicht" in x or "Shetland" in x or "zu hoch" in x or "zu niedrig" in x]
        assert gewicht_hinweise == [], f"Unerwarteter Hinweis: {gewicht_hinweise}"

    def test_shetland_zu_schwer(self):
        h = validiere_pferd(_pferd(rasse_typ="Shetland Pony", gewicht_kg=260))
        assert any("Shetland" in x for x in h), f"Kein Shetland-Gewichtshinweis in: {h}"

    def test_shetland_zu_leicht(self):
        h = validiere_pferd(_pferd(rasse_typ="Shetland Pony", gewicht_kg=30))
        assert any("Shetland" in x for x in h), f"Kein Hinweis bei 30 kg: {h}"

    def test_drp_ok(self):
        h = validiere_pferd(_pferd(rasse_typ="Deutsches Reitpony", gewicht_kg=280))
        gewicht_h = [x for x in h if "zu hoch" in x or "zu niedrig" in x]
        assert gewicht_h == [], f"Unerwarteter Gewichtshinweis: {gewicht_h}"

    def test_drp_zu_schwer(self):
        h = validiere_pferd(_pferd(rasse_typ="Deutsches Reitpony", gewicht_kg=500))
        assert any("Reitpony" in x or "zu hoch" in x for x in h), f"Kein Hinweis: {h}"

    def test_new_forest_ok(self):
        h = validiere_pferd(_pferd(rasse_typ="New Forest Pony", gewicht_kg=210))
        gewicht_h = [x for x in h if "zu hoch" in x or "zu niedrig" in x]
        assert gewicht_h == [], f"Unerwarteter Hinweis: {gewicht_h}"

    def test_islaender_ok(self):
        h = validiere_pferd(_pferd(rasse_typ="Isländer", gewicht_kg=330))
        gewicht_h = [x for x in h if "zu hoch" in x or "zu niedrig" in x]
        assert gewicht_h == [], f"Unerwarteter Hinweis: {gewicht_h}"

    def test_warmblut_ok(self):
        h = validiere_pferd(_pferd(rasse_typ="Hannoveraner Warmblut", gewicht_kg=580))
        gewicht_h = [x for x in h if "zu hoch" in x or "zu niedrig" in x]
        assert gewicht_h == [], f"Unerwarteter Hinweis: {gewicht_h}"

    def test_warmblut_zu_leicht(self):
        h = validiere_pferd(_pferd(rasse_typ="Warmblut", gewicht_kg=200))
        assert any("zu niedrig" in x for x in h), f"Kein Hinweis bei 200 kg Warmblut: {h}"

    def test_belgier_ok(self):
        h = validiere_pferd(_pferd(rasse_typ="Belgier", gewicht_kg=950))
        gewicht_h = [x for x in h if "zu hoch" in x or "zu niedrig" in x]
        assert gewicht_h == [], f"Unerwarteter Hinweis: {gewicht_h}"

    def test_unbekannte_rasse_kein_false_positive(self):
        """Unbekannte Rasse mit normalem Gewicht → keine Gewichtswarnung."""
        h = validiere_pferd(_pferd(rasse_typ="Exotische Rasse", gewicht_kg=450))
        gewicht_h = [x for x in h if "zu hoch" in x or "zu niedrig" in x]
        assert gewicht_h == [], f"Unerwarteter Hinweis: {gewicht_h}"

    def test_unbekannte_rasse_extrem_schwer(self):
        """Unbekannte Rasse mit 1500 kg → allgemeine Warnung."""
        h = validiere_pferd(_pferd(rasse_typ="Exotische Rasse", gewicht_kg=1500))
        assert any("ungewöhnlich hoch" in x for x in h), f"Kein Hinweis: {h}"
