"""
Regressionstests Plausibilitätscheck 12/2026.
Quellen: NRC 2007 (Nutrient Requirements of Horses, 6th ed.) über MSD Vet
Manual / Penn State Extension; GfE 2014 über LfL-Gruber-Tabelle.
"""
import sqlite3

import pytest

import database
from bedarfsberechnung import PferdeParameter, berechne_bedarf
from optimierung import (generiere_vorschlaege, heu_mindestmenge_kg,
                         berechne_variante_ergebnis, supplement_als_position)
from tests.test_optimierung import make_ist, make_bedarf


def pferd(**kw):
    d = dict(gewicht_kg=500, alter_jahre=10, rasse_typ="Warmblut (allgemein)",
             nutzung="Freizeit", geschlecht="Stute", diagnosen=[])
    d.update(kw)
    return PferdeParameter(**d)  # type: ignore[arg-type]


# ── Bedarf ─────────────────────────────────────────────────────────────────
def test_lysin_nrc_erhaltung_500kg():
    # NRC 2007: 27,1 g Lysin für 500 kg Erhaltung (4,3 % von 630 g CP)
    assert berechne_bedarf(pferd()).lysin_g == pytest.approx(27.09, abs=0.05)


def test_lysin_nrc_arbeit_steigt():
    leicht = berechne_bedarf(pferd(nutzung="Leichte_Arbeit")).lysin_g
    mittel = berechne_bedarf(pferd(nutzung="Mittlere_Arbeit")).lysin_g
    schwer = berechne_bedarf(pferd(nutzung="Schwere_Arbeit")).lysin_g
    assert leicht == pytest.approx(30.06, abs=0.1)   # NRC 30,1 g
    assert mittel == pytest.approx(33.02, abs=0.1)   # NRC 33,0 g
    assert schwer == pytest.approx(37.07, abs=0.1)   # NRC 37,1 g


def test_spurenelemente_500kg_gfe():
    # GfE 2014 (Tabelle LWK NRW), 500 kg
    b = berechne_bedarf(pferd())
    assert b.kupfer_mg == pytest.approx(105)
    assert b.zink_mg == pytest.approx(425)
    assert b.mangan_mg == pytest.approx(425)
    assert b.eisen_mg == pytest.approx(425)
    assert b.selen_mg == pytest.approx(1.05)
    assert b.jod_mg == pytest.approx(1.6)


def test_spurenelemente_interpoliert_und_skaliert():
    pony = berechne_bedarf(pferd(gewicht_kg=250, rasse_typ="Pony"))
    assert pony.kupfer_mg == pytest.approx(62.5)     # zwischen 55 und 70
    assert pony.selen_mg == pytest.approx(0.625)
    gross = berechne_bedarf(pferd(gewicht_kg=900))
    assert gross.kupfer_mg == pytest.approx(150 * (900 / 800) ** 0.75)


def test_selen_gfe_600kg():
    assert berechne_bedarf(pferd(gewicht_kg=600)).selen_mg == pytest.approx(1.2)


def test_vitamine_gfe():
    b = berechne_bedarf(pferd())
    assert b.vit_a_ie == pytest.approx(16000)
    assert b.vit_d_ie == pytest.approx(3200)
    assert b.vit_e_mg == pytest.approx(530)
    assert b.vit_b1_mg == pytest.approx(30)
    arbeit = berechne_bedarf(pferd(nutzung="Mittlere_Arbeit"))
    assert arbeit.vit_e_mg == pytest.approx(1060)
    assert arbeit.vit_a_ie == pytest.approx(16000)        # GfE: kein Arbeitszuschlag
    # Trächtigkeit: NRC-Fallback 60 IE/kg
    assert berechne_bedarf(pferd(traechtigkeit=9)).vit_a_ie == pytest.approx(30000)


def test_mineralstoffe_gfe_500kg():
    b = berechne_bedarf(pferd())
    assert (b.calcium_g, b.phosphor_g, b.magnesium_g, b.natrium_g, b.kalium_g) == \
        pytest.approx((17.4, 12.0, 5.6, 2.9, 14.7))
    leicht = berechne_bedarf(pferd(nutzung="Leichte_Arbeit"))
    assert leicht.calcium_g == pytest.approx(17.4)        # Gruber Tab. 18


def test_pcv_xp_gfe():
    assert berechne_bedarf(pferd()).pcv_xp_g == pytest.approx(315)
    assert berechne_bedarf(pferd(nutzung="Mittlere_Arbeit")).pcv_xp_g == \
        pytest.approx(315 * 395 / 321)
    assert berechne_bedarf(pferd()).rp_g == pytest.approx(630)   # NRC-Orientierung


def test_energie_gfe_rassengruppen():
    # Freizeit = Erhaltung × 1,10 (Haltungszuschlag)
    wb = berechne_bedarf(pferd()).energie_mj
    assert wb == pytest.approx(0.52 * 500 ** 0.75 * 1.10)
    qh = berechne_bedarf(pferd(rasse_typ="Quarter Horse")).energie_mj
    assert qh == pytest.approx(0.45 * 500 ** 0.75 * 1.10)
    pony = berechne_bedarf(pferd(gewicht_kg=300, rasse_typ="Shetland Pony")).energie_mj
    assert pony == pytest.approx(0.40 * 300 ** 0.75 * 1.10)


def test_bcs_korrektur():
    basis = berechne_bedarf(pferd()).energie_mj
    assert berechne_bedarf(pferd(bcs=5)).energie_mj == pytest.approx(basis)
    assert berechne_bedarf(pferd(bcs=7)).energie_mj == pytest.approx(basis * 0.90)
    assert berechne_bedarf(pferd(bcs=9)).energie_mj == pytest.approx(basis * 0.85)
    assert berechne_bedarf(pferd(bcs=3)).energie_mj == pytest.approx(basis * 1.10)
    senior = dict(alter_jahre=25)
    s_basis = berechne_bedarf(pferd(**senior)).energie_mj
    assert berechne_bedarf(pferd(bcs=6, **senior)).energie_mj == pytest.approx(s_basis)


# ── Optimierung ────────────────────────────────────────────────────────────
def test_heu_mindestmenge_gfe():
    # 500 kg × 1,5 kg TS/100 kg = 7,5 kg TS → 8,52 kg FM bei 88 % TS
    assert heu_mindestmenge_kg(500, 0.88) == pytest.approx(8.52, abs=0.01)
    # mit 10 % Verlust muss mehr vorgelegt werden
    assert heu_mindestmenge_kg(500, 0.88, 10) == pytest.approx(9.47, abs=0.01)
    assert heu_mindestmenge_kg(0) == 2.0


def test_heu_reduktion_nicht_unter_mindestmenge():
    ist = make_ist(energie_mj=120.0)
    bedarf = make_bedarf(energie_mj=60.0)
    _, anp = generiere_vorschlaege(ist, bedarf, heu_menge_kg=12.0,
                                   heu_energie_mj=84.0, gewicht_kg=500)
    red = [a for a in anp if a.typ == "HeuReduzieren"]
    assert red and red[0].vorgeschlagen_kg >= 8.5
    assert "Mindestmenge" in red[0].begruendung


def test_heu_an_mindestmenge_kein_reduktionsvorschlag():
    ist = make_ist(energie_mj=100.0)
    bedarf = make_bedarf(energie_mj=70.0)
    _, anp = generiere_vorschlaege(ist, bedarf, heu_menge_kg=8.6,
                                   heu_energie_mj=60.0, gewicht_kg=500)
    assert not any(a.typ == "HeuReduzieren" for a in anp)
    assert any(a.typ == "KraftfutterPruefen" for a in anp)


def test_selen_150_prozent_nicht_kritisch():
    # 2 mg Se bei 9 kg TS = 0,22 mg/kg TS → weit unter Toxizität
    vs, _ = generiere_vorschlaege(make_ist(selen_mg=2.0), make_bedarf(selen_mg=1.0))
    se = [v for v in vs if v.naehr_feld == "selen_mg"]
    assert se and se[0].typ == "Überversorgung" and not se[0].supplemente


def test_selen_ab_2mg_je_kg_ts_kritisch():
    vs, _ = generiere_vorschlaege(make_ist(selen_mg=20.0), make_bedarf(selen_mg=1.0))
    se = [v for v in vs if v.naehr_feld == "selen_mg"]
    assert se and se[0].typ == "Ueberversorgung_kritisch"


def test_variante_beruecksichtigt_heuverlust():
    heu = {"id": 1, "bezeichnung": "Test", "energie_min": 7.0, "energie_max": 8.0,
           "rp_min_pct": 8.0, "rp_max_pct": 10.0, "zucker_staerke_max_pct": 10.0}
    pos = [{"quell_typ": "heu", "heu_qualitaet_id": 1, "menge_kg": 10.0}]
    ohne = berechne_variante_ergebnis(pos, {}, {}, {1: heu})
    mit = berechne_variante_ergebnis(pos, {}, {}, {1: heu}, heu_verlust_pct=10)
    assert mit.energie_mj == pytest.approx(ohne.energie_mj * 0.9)


def test_eisen_supplement_wird_gezaehlt():
    p = supplement_als_position({"id": 1, "name": "Fe", "naehr_feld": "eisen_mg",
                                 "konzentration_je_kg": 200_000.0}, 1.0)
    assert p.eisen_mg == pytest.approx(200_000.0)


# ── Supplement-Katalog ─────────────────────────────────────────────────────
def _katalog():
    return {e[0]: e for e in database._ALLE_SUPPLEMENTE}


def test_katalog_stoechiometrie():
    k = _katalog()
    assert k["Selenomethionin (Reinsubstanz, 99%)"][4] == pytest.approx(
        78.97 / 196.11 * 0.99 * 1e6, rel=0.002)
    assert k["Monokaliumphosphat (22,8% P)"][4] == pytest.approx(
        30.974 / 136.086 * 1000, rel=0.002)
    assert k["Vitamin A (Beta-Carotin, 10% Pulver)"][4] == pytest.approx(40_000_000)


def test_katalog_feldzuordnung():
    k = _katalog()
    assert k["Vitamin B2 (Riboflavin 98%)"][2] == "vit_b2_mg"
    assert k["L-Tryptophan (98%)"][2] == "tryptophan_g"


def test_katalog_migration_bestehende_db(tmp_path, monkeypatch):
    db = tmp_path / "t.db"
    monkeypatch.setattr(database, "DB_PATH", db)
    database.init_db()
    conn = sqlite3.connect(db)
    # Altzustand simulieren
    conn.execute("UPDATE supplement_katalog SET name='Monokaliumphosphat (28% P)', "
                 "konzentration_je_kg=280 WHERE name='Monokaliumphosphat (22,8% P)'")
    conn.execute("UPDATE supplement_katalog SET naehr_feld='lysin_g' "
                 "WHERE name='L-Tryptophan (98%)'")
    conn.commit(); conn.close()
    database.init_db()
    database.init_db()
    conn = sqlite3.connect(db)
    rows = conn.execute("SELECT name, konzentration_je_kg FROM supplement_katalog "
                        "WHERE name LIKE 'Monokaliumphosphat%'").fetchall()
    assert rows == [("Monokaliumphosphat (22,8% P)", 227.6)]
    assert conn.execute("SELECT naehr_feld FROM supplement_katalog WHERE "
                        "name='L-Tryptophan (98%)'").fetchone()[0] == "tryptophan_g"
    bc = conn.execute("SELECT konzentration_je_kg FROM supplement_katalog WHERE "
                      "name='Vitamin A (Beta-Carotin, 10% Pulver)'").fetchone()[0]
    assert bc == pytest.approx(40_000_000)
    conn.close()


# ── pcv XP (GfE 2014) ──────────────────────────────────────────────────────
from rationsrechner import (RationsPosition, berechne_ration, pcv_xp_aus_xp,
                            position_aus_db_row, heu_als_position)


def test_pcv_schaetzung_heu_gruber():
    # Gruber Wiesenheu 1. Schnitt Rispenspreizen: XP 115 → DXP 71 g/kg TS
    assert pcv_xp_aus_xp(11.5, raufutter=True) * 10 == pytest.approx(71, abs=3)
    # 2. Schnitt Schossen: XP 155 → DXP 102
    assert pcv_xp_aus_xp(15.5, raufutter=True) * 10 == pytest.approx(102, abs=3)


def test_pcv_schaetzung_kraftfutter():
    assert pcv_xp_aus_xp(13.3, raufutter=False) * 10 == pytest.approx(96, abs=0.5)


def test_pcv_herstellerwert_hat_vorrang():
    row = {"id": 1, "name": "Mit pcv", "kategorie": "Kraftfutter",
           "wassergehalt_pct": 12.0, "rohprotein_pct": 12.0, "pcv_xp_pct": 9.0,
           "lysin_g": 5.0, "methionin_g": 2.0}
    erg = berechne_ration([position_aus_db_row(row, 1.0)])
    assert erg.pcv_xp_g == pytest.approx(0.88 * 90)
    assert erg.pcv_xp_geschaetzt == []


def test_pcv_heu_wird_als_geschaetzt_markiert():
    heu = {"id": 1, "bezeichnung": "T", "energie_min": 7.0, "energie_max": 8.0,
           "rp_min_pct": 9.0, "rp_max_pct": 11.0, "zucker_staerke_max_pct": 10.0}
    erg = berechne_ration([heu_als_position(heu, 10.0)])
    assert erg.pcv_xp_geschaetzt and erg.pcv_xp_g > 0


def test_misch_pcv_nur_bei_vollstaendigen_werten():
    a = {"wassergehalt_pct": 12.0, "pcv_xp_pct": 9.0}
    b = {"wassergehalt_pct": 12.0, "pcv_xp_pct": None}
    assert database.berechne_misch_naehrstoffe([(a, 1), (b, 1)])["pcv_xp_pct"] is None
    assert database.berechne_misch_naehrstoffe([(a, 1), (a, 1)])["pcv_xp_pct"] == pytest.approx(9.0)
