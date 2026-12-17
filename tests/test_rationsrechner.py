"""
pytest-Tests für rationsrechner.py
Verifikation der Rations- und Nährstoffberechnungen.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from rationsrechner import RationsPosition, berechne_ration


def make_position(**kwargs):
    defaults = dict(
        futtermittel_id=1, name="Test", menge_kg=1.0,
        wassergehalt_pct=12.0, energie_mj_me=8.0,
        rohprotein_pct=10.0, lysin_g=0.0, methionin_g=0.0,
        rohfett_pct=2.0, rohfaser_pct=25.0,
        staerke_pct=5.0, zucker_pct=5.0, nsc_pct=10.0,
        calcium_g=5.0, phosphor_g=2.5, magnesium_g=1.5,
        natrium_g=0.3, kalium_g=15.0,
        eisen_mg=100.0, kupfer_mg=8.0, zink_mg=30.0,
        mangan_mg=40.0, selen_mg=0.05, jod_mg=0.1,
        vit_a_ie=2000.0, vit_d_ie=300.0, vit_e_mg=25.0,
        vit_b1_mg=2.0, biotin_mcg=50.0,
    )
    defaults.update(kwargs)
    return RationsPosition(**defaults)  # type: ignore[arg-type]


def test_ts_berechnung():
    pos = make_position(menge_kg=1.0, wassergehalt_pct=12.0)
    erg = berechne_ration([pos])
    assert abs(erg.trockenmasse_kg - 0.88) < 0.01


def test_rohprotein_g_pro_tag():
    # 0.88 kg TS × 10% RP × 10 (% zu g/kg) = 88 g
    pos = make_position(menge_kg=1.0, wassergehalt_pct=12.0, rohprotein_pct=10.0)
    erg = berechne_ration([pos])
    assert abs(erg.rohprotein_g - 88.0) < 1.0


def test_nsc_pct_von_ts():
    # staerke=5, zucker=5 → nsc_pct=10 → nsc_pct_von_ts ≈ 10%
    pos = make_position(menge_kg=1.0, wassergehalt_pct=12.0,
                        staerke_pct=5.0, zucker_pct=5.0, nsc_pct=10.0)
    erg = berechne_ration([pos])
    assert abs(erg.nsc_pct_von_ts - 10.0) < 0.5


def test_mehrere_positionen_summiert():
    pos1 = make_position(menge_kg=8.0, wassergehalt_pct=12.0, energie_mj_me=7.0)
    pos2 = make_position(menge_kg=2.0, wassergehalt_pct=12.0, energie_mj_me=12.0)
    erg = berechne_ration([pos1, pos2])
    # Energie: (8×0.88×7) + (2×0.88×12) = 49.28 + 21.12 = 70.4
    assert abs(erg.energie_mj - 70.4) < 1.0


def test_leere_ration():
    erg = berechne_ration([])
    assert erg.energie_mj == 0.0
    assert erg.trockenmasse_kg == 0.0
