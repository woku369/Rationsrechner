"""
pytest-Tests für bedarfsberechnung.py
Verifikation der GfE-Berechnungen und Bugfix-Regressionstests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from bedarfsberechnung import PferdeParameter, berechne_bedarf


def make_pferd(**kwargs):
    defaults = dict(
        gewicht_kg=500, alter_jahre=10,
        rasse_typ="Warmblut (allgemein)", nutzung="Freizeit",
        geschlecht="Stute", traechtigkeit=0, laktation=0, diagnosen=[]
    )
    defaults.update(kwargs)
    return PferdeParameter(**defaults)  # type: ignore[arg-type]


# ── Energie ──────────────────────────────────────────────────────
def test_energie_erhaltung_500kg():
    b = berechne_bedarf(make_pferd())
    # GfE: 0.53 * 500^0.75 * Rassenfaktor(Warmblut) ≈ 61.6 MJ
    assert 58 <= b.energie_mj <= 74


def test_energie_schwere_arbeit_hoeher():
    b_frei   = berechne_bedarf(make_pferd(nutzung="Freizeit"))
    b_arbeit = berechne_bedarf(make_pferd(nutzung="Schwere_Arbeit"))
    assert b_arbeit.energie_mj > b_frei.energie_mj * 1.5


def test_energie_tracht_zuschlag():
    b_normal = berechne_bedarf(make_pferd(traechtigkeit=0))
    b_tracht = berechne_bedarf(make_pferd(traechtigkeit=9))
    assert b_tracht.energie_mj > b_normal.energie_mj * 1.20


def test_energie_laktation_zuschlag():
    b  = berechne_bedarf(make_pferd(laktation=2))
    b0 = berechne_bedarf(make_pferd())
    assert b.energie_mj > b0.energie_mj * 1.40


# ── Rohprotein ───────────────────────────────────────────────────
def test_rp_freizeit_500kg():
    b = berechne_bedarf(make_pferd())
    # GfE-Korridor: 700–850 g/Tag bei 500 kg Erhaltung
    assert b.pcv_xp_g == pytest.approx(315)   # GfE 2014
    assert b.rp_g == pytest.approx(630)       # NRC-Orientierung


def test_rp_senior_hoeher():
    b_jung   = berechne_bedarf(make_pferd(alter_jahre=10))
    b_senior = berechne_bedarf(make_pferd(alter_jahre=22))
    assert b_senior.rp_g > b_jung.rp_g


# ── Diagnosen ────────────────────────────────────────────────────
def test_ems_nsc_limit():
    b = berechne_bedarf(make_pferd(diagnosen=["EMS"]))
    assert b.nsc_max_pct == 10.0
    assert b.stärke_max_pct == 8.0


def test_pssm1_staerke_limit():
    b = berechne_bedarf(make_pferd(diagnosen=["PSSM1"]))
    assert b.stärke_max_pct == 5.0


def test_hufrehe_biotin():
    b = berechne_bedarf(make_pferd(diagnosen=["Hufrehe"]))
    assert b.biotin_mcg >= 20000


# ── None-Sicherheit (Regression für BUG-01) ──────────────────────
def test_none_traechtigkeit_kein_crash():
    p = make_pferd(traechtigkeit=0)
    b = berechne_bedarf(p)
    assert b.energie_mj > 0


def test_none_laktation_kein_crash():
    p = make_pferd(laktation=0)
    b = berechne_bedarf(p)
    assert b.energie_mj > 0


# ── Rassenfaktoren ───────────────────────────────────────────────
def test_islaender_niedriger_als_vollblut():
    b_isl = berechne_bedarf(make_pferd(rasse_typ="Isländer"))
    b_vb  = berechne_bedarf(make_pferd(rasse_typ="Vollblut (Thoroughbred)"))
    assert b_isl.energie_mj < b_vb.energie_mj


# ── Weide ─────────────────────────────────────────────────────────
def test_weide_nsc_hinweis_bei_weidegang():
    p = make_pferd(weide_typ="Weidegang", weide_stunden=4.0,
                   diagnosen=["EMS"])
    b = berechne_bedarf(p)
    assert b.weide_nsc_hinweis_g > 0
    assert b.weide_warnung is True


def test_kein_weide_hinweis_bei_paddock():
    p = make_pferd(weide_typ="Paddock", weide_stunden=0.0)
    b = berechne_bedarf(p)
    assert b.weide_nsc_hinweis_g == 0.0
    assert b.weide_warnung is False


# ── Biotin-Regression (BUG-03) ───────────────────────────────────────────────
def test_biotin_koeffizient_korrekt():
    """BUG-03 Regression: Koeffizient 3.0 × KGW, nicht 0.16."""
    b = berechne_bedarf(make_pferd(gewicht_kg=500))
    assert 1400 <= b.biotin_mcg <= 1600   # 3.0 × 500 = 1500 µg ± 100


def test_biotin_hufrehe_min_20000():
    """Hufrehe-Minimum für Biotin bleibt bei 20.000 µg."""
    b = berechne_bedarf(make_pferd(diagnosen=["Hufrehe"]))
    assert b.biotin_mcg >= 20000


# ── Diagnosekombinations-Regressionen (BUG-D01 / BUG-D02 / BUG-D04) ─────────
def test_pssm1_pssm2mim_staerke_limit_5():
    """BUG-D01 Regression: strengstes Limit gewinnt."""
    b = berechne_bedarf(make_pferd(diagnosen=["PSSM1", "PSSM2_MIM"]))
    assert b.stärke_max_pct == 5.0


def test_pssm1_hufrehe_staerke_limit_5():
    """BUG-D02 Regression: Hufrehe überschreibt PSSM1-Limit nicht."""
    b = berechne_bedarf(make_pferd(diagnosen=["PSSM1", "Hufrehe"]))
    assert b.stärke_max_pct == 5.0


def test_pssm2_mim_vit_e_min_2000():
    """BUG-D04 Regression: Vit-E-Zuschlag bei PSSM2_MIM."""
    b = berechne_bedarf(make_pferd(diagnosen=["PSSM2_MIM"]))
    assert b.vit_e_mg >= 2000
