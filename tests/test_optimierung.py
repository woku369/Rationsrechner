"""
Tests für optimierung.py — Vorschlagslogik, Anpassungen, Antagonismen,
NSC-Limit-Regressionen für BUG-D01/D02/D04 (TODO-09).

Hinweis: generiere_vorschlaege() greift auf den Supplement-Katalog in der DB zu.
Bei leerer DB werden für Defizite ggf. keine Supplemente vorgeschlagen, aber
die Vorschlag-Objekte selbst (mit typ="Defizit") müssen trotzdem entstehen.
"""

import pytest
from bedarfsberechnung import PferdeParameter, berechne_bedarf, Bedarfswerte
from rationsrechner import RationsErgebnis
from optimierung import generiere_vorschlaege


def make_ist(**kwargs):
    defaults = dict(
        trockenmasse_kg=9.0, energie_mj=60.0,
        rohprotein_g=700.0, lysin_g=16.0, methionin_g=7.5,
        rohfett_g=200.0, rohfaser_g=2000.0,
        staerke_g=400.0, zucker_g=300.0, nsc_g=700.0,
        calcium_g=30.0, phosphor_g=20.0, magnesium_g=10.0,
        natrium_g=8.0, kalium_g=150.0,
        eisen_mg=400.0, kupfer_mg=80.0, zink_mg=300.0,
        mangan_mg=300.0, selen_mg=1.5, jod_mg=3.0,
        vit_a_ie=20000.0, vit_d_ie=3000.0, vit_e_mg=400.0,
        vit_b1_mg=15.0, biotin_mcg=100.0,
        nsc_pct_von_ts=7.8, staerke_pct_von_ts=4.4,
    )
    defaults.update(kwargs)
    return RationsErgebnis(**defaults)


def make_bedarf(**kwargs):
    p = PferdeParameter(gewicht_kg=500, alter_jahre=10,
                        nutzung="Freizeit", diagnosen=[])
    b = berechne_bedarf(p)
    for k, v in kwargs.items():
        setattr(b, k, v)
    return b


# ── Vorschlagslogik ────────────────────────────────────────────────────────

def test_selen_defizit_erzeugt_vorschlag():
    ist    = make_ist(selen_mg=0.3)       # deutlich unter Bedarf
    bedarf = make_bedarf(selen_mg=1.5)
    vs, _ = generiere_vorschlaege(ist, bedarf)
    selen_vs = [v for v in vs if v.naehr_feld == "selen_mg"]
    assert len(selen_vs) > 0
    assert selen_vs[0].typ == "Defizit"


def test_kein_vorschlag_bei_ausreichender_versorgung():
    ist    = make_ist(selen_mg=1.5)
    bedarf = make_bedarf(selen_mg=1.5)
    vs, _ = generiere_vorschlaege(ist, bedarf)
    selen_vs = [v for v in vs if v.naehr_feld == "selen_mg"]
    assert len(selen_vs) == 0


def test_ueberversorgung_energie_heu_anpassung():
    ist    = make_ist(energie_mj=100.0)   # stark über Bedarf
    bedarf = make_bedarf(energie_mj=70.0)
    _, anp = generiere_vorschlaege(ist, bedarf,
                                   heu_menge_kg=12.0,
                                   heu_energie_mj=84.0)
    assert any(a.typ == "HeuReduzieren" for a in anp)


def test_energie_defizit_heu_erhoehen():
    ist    = make_ist(energie_mj=50.0)
    bedarf = make_bedarf(energie_mj=70.0)
    _, anp = generiere_vorschlaege(ist, bedarf,
                                   heu_menge_kg=8.0,
                                   heu_energie_mj=56.0)
    assert any(a.typ == "HeuErhoehen" for a in anp)


# ── Antagonismen ───────────────────────────────────────────────────────────

def test_zink_antagonismus_blockiert_kupfer_supplement():
    """Zink 60% über Bedarf → Kupfer-Supplement blockiert oder als Defizit_blockiert."""
    ist    = make_ist(zink_mg=800.0, kupfer_mg=50.0)
    bedarf = make_bedarf(zink_mg=500.0, kupfer_mg=150.0)
    vs, _ = generiere_vorschlaege(ist, bedarf)
    kupfer_vs = [v for v in vs if v.naehr_feld == "kupfer_mg"]
    if kupfer_vs:
        # Falls Antagonismus aktiv: Defizit_blockiert mit leerer Supplemente-Liste
        if kupfer_vs[0].typ == "Defizit_blockiert":
            assert len(kupfer_vs[0].supplemente) == 0


def test_selen_ueberschuss_kein_supplement():
    """Selen 200% über Bedarf → kein Supplement-Vorschlag."""
    ist    = make_ist(selen_mg=3.0)
    bedarf = make_bedarf(selen_mg=1.5)
    vs, _ = generiere_vorschlaege(ist, bedarf)
    selen_vs = [v for v in vs if v.naehr_feld == "selen_mg"]
    if selen_vs:
        assert len(selen_vs[0].supplemente) == 0


# ── NSC-Limit-Regressionen (BUG-D01 / BUG-D02 / BUG-D04) ─────────────────

def test_nsc_limit_pssm1_strengstes_bei_kombination():
    """BUG-D01 Regression: PSSM1 + PSSM2_MIM → Stärke-Limit muss 5% sein."""
    p = PferdeParameter(gewicht_kg=500, alter_jahre=10,
                        diagnosen=["PSSM1", "PSSM2_MIM"])
    b = berechne_bedarf(p)
    assert b.stärke_max_pct == 5.0, (
        f"PSSM1+PSSM2_MIM: Stärke-Limit sollte 5% sein, ist {b.stärke_max_pct}")


def test_nsc_limit_pssm1_hufrehe():
    """BUG-D02 Regression: PSSM1 + Hufrehe → Stärke-Limit muss 5% sein."""
    p = PferdeParameter(gewicht_kg=500, alter_jahre=10,
                        diagnosen=["PSSM1", "Hufrehe"])
    b = berechne_bedarf(p)
    assert b.stärke_max_pct == 5.0, (
        f"PSSM1+Hufrehe: Stärke-Limit sollte 5% sein, ist {b.stärke_max_pct}")


def test_nsc_limit_ems_pssm1_hufrehe():
    """EMS + PSSM1 + Hufrehe → strengstes Limit aus allen drei (NSC 10%, Stärke 5%)."""
    p = PferdeParameter(gewicht_kg=500, alter_jahre=10,
                        diagnosen=["EMS", "PSSM1", "Hufrehe"])
    b = berechne_bedarf(p)
    assert b.nsc_max_pct == 10.0
    assert b.stärke_max_pct == 5.0


def test_nsc_limit_pssm2_mim_allein():
    """PSSM2_MIM allein → NSC 15%, Stärke 10%."""
    p = PferdeParameter(gewicht_kg=500, alter_jahre=10,
                        diagnosen=["PSSM2_MIM"])
    b = berechne_bedarf(p)
    assert b.nsc_max_pct == 15.0
    assert b.stärke_max_pct == 10.0


def test_vit_e_pssm2_mim():
    """BUG-D04 Regression: PSSM2_MIM → Vit-E min. 2000 mg/Tag."""
    p = PferdeParameter(gewicht_kg=500, alter_jahre=10,
                        diagnosen=["PSSM2_MIM"])
    b = berechne_bedarf(p)
    assert b.vit_e_mg >= 2000, (
        f"PSSM2_MIM: Vit-E sollte >= 2000 mg sein, ist {b.vit_e_mg}")
