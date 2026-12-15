"""
Regressionstests für die Korrekturen 12/2026:
  1. Heu-Lysin/-Methionin (Faktor 10)
  2. FM/TS-Bezugsbasis (Etikettwerte, Wassergehalt 0 %)
  3. Fehlende Aminosäurewerte ≠ 0 (Kennzeichnung statt Scheinmangel)
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

import database
from rationsrechner import (
    berechne_ration, heu_als_position, position_aus_db_row,
)

HEU_GERING = {"id": 4, "bezeichnung": "Gering", "energie_min": 7.0,
              "energie_max": 8.0, "rp_min_pct": 7.0, "rp_max_pct": 9.0,
              "zucker_staerke_max_pct": 14.0}


# ---------------------------------------------------------------- Befund 1
def test_heu_lysin_methionin_in_g_je_kg_ts():
    pos = heu_als_position(HEU_GERING, 10.0)
    # RP 8 % TS = 80 g/kg TS → Lysin 3,8 % = 3,04 g, Methionin 1,3 % = 1,04 g
    assert pos.lysin_g == pytest.approx(3.04)
    assert pos.methionin_g == pytest.approx(1.04)


def test_heu_lysin_tagesmenge():
    # 10 kg FM × 0,88 = 8,8 kg TS × 3,04 g = 26,75 g Lysin/Tag
    erg = berechne_ration([heu_als_position(HEU_GERING, 10.0)])
    assert erg.lysin_g == pytest.approx(26.752, abs=0.01)
    assert erg.methionin_g == pytest.approx(9.152, abs=0.01)


# ---------------------------------------------------------------- Befund 2
def test_fm_zu_ts_umrechnung():
    ts = database.fm_zu_ts({"rohprotein_pct": 35.0, "energie_mj_me": 10.0,
                            "lysin_g": None}, 12.0)
    assert ts["rohprotein_pct"] == pytest.approx(35.0 / 0.88)
    assert ts["energie_mj_me"] == pytest.approx(10.0 / 0.88)
    assert ts["lysin_g"] is None


def test_fm_etikettwert_ergibt_korrekte_tagesmenge():
    # Etikett: 63 g Lysin je kg FM, 80 g Gabe → exakt 5,04 g/Tag,
    # unabhängig vom angenommenen Wassergehalt
    for wasser in (5.0, 12.0):
        ts = database.fm_zu_ts({"lysin_g": 63.0}, wasser)
        row = {"id": 1, "name": "X", "wassergehalt_pct": wasser, **ts}
        erg = berechne_ration([position_aus_db_row(row, 0.08)])
        assert erg.lysin_g == pytest.approx(5.04)


def test_wassergehalt_null_bleibt_null():
    row = {"id": 22, "name": "Rapsöl", "wassergehalt_pct": 0.0,
           "energie_mj_me": 34.3, "rohfett_pct": 99.0}
    pos = position_aus_db_row(row, 0.1)
    assert pos.wassergehalt_pct == 0.0
    assert berechne_ration([pos]).energie_mj == pytest.approx(3.43)


def test_mischung_oel_ohne_wasser():
    oel = {"wassergehalt_pct": 0.0, "rohfett_pct": 99.0}
    heu = {"wassergehalt_pct": 12.0, "rohfett_pct": 2.0}
    erg = database.berechne_misch_naehrstoffe([(oel, 1.0), (heu, 1.0)])
    # TS: 1,0 + 0,88 = 1,88 → Wasser 0,12/2 = 6 %
    assert erg["wassergehalt_pct"] == pytest.approx(6.0)
    assert erg["rohfett_pct"] == pytest.approx((99.0 + 2.0 * 0.88) / 1.88)


# ---------------------------------------------------------------- Befund 3
def test_fehlende_as_werden_gekennzeichnet():
    mit = {"id": 1, "name": "Mit AS", "lysin_g": 5.0, "methionin_g": 2.0}
    ohne = {"id": 2, "name": "Ohne AS", "lysin_g": None, "methionin_g": None}
    erg = berechne_ration([position_aus_db_row(mit, 1.0),
                           position_aus_db_row(ohne, 1.0)])
    assert erg.unvollstaendige_felder == ["lysin_g", "methionin_g"]
    assert erg.positionen_ohne_wert["lysin_g"] == ["Ohne AS"]
    assert erg.lysin_g == pytest.approx(4.4)      # Untergrenze


def test_vollstaendige_as_ohne_kennzeichnung():
    row = {"id": 1, "name": "A", "lysin_g": 5.0, "methionin_g": 2.0}
    erg = berechne_ration([position_aus_db_row(row, 1.0),
                           heu_als_position(HEU_GERING, 1.0)])
    assert erg.unvollstaendige_felder == []


def test_mischung_as_none_wenn_komponente_fehlt():
    a = {"wassergehalt_pct": 12.0, "lysin_g": 9.0, "methionin_g": 5.0}
    b = {"wassergehalt_pct": 12.0, "lysin_g": None, "methionin_g": None}
    erg = database.berechne_misch_naehrstoffe([(a, 1.0), (b, 9.0)])
    assert erg["lysin_g"] is None
    assert erg["methionin_g"] is None
    erg2 = database.berechne_misch_naehrstoffe([(a, 1.0), (a, 1.0)])
    assert erg2["lysin_g"] == pytest.approx(9.0)


# ---------------------------------------------------------------- Migration
@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()
    return tmp_path / "test.db"


def _fm_bodyguard(conn):
    conn.execute(
        "INSERT INTO futtermittel (name, hersteller, kategorie, wassergehalt_pct,"
        " energie_mj_me, rohprotein_pct, lysin_g, methionin_g, staerke_pct,"
        " zucker_pct, nsc_pct, selen_mg, quelle)"
        " VALUES ('WES Sensitive Bodyguard','St. Hippolyt / WES','Mineralfutter',"
        " 12.0, 10.0, 35.0, 63.0, 22.0, 2.9, 1.6, 4.5, 3.4, 'PDF 05.03.2026')")


def test_migration_bodyguard_einmalig(temp_db):
    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    conn.execute("DELETE FROM futtermittel WHERE name='WES Sensitive Bodyguard'")
    _fm_bodyguard(conn)
    database._migrate_fm_ts_bezug(conn)
    database._migrate_fm_ts_bezug(conn)       # zweiter Lauf darf nichts ändern
    r = conn.execute(
        "SELECT * FROM futtermittel WHERE name='WES Sensitive Bodyguard'").fetchone()
    assert r["rohprotein_pct"] == pytest.approx(35.0 / 0.88)
    assert r["lysin_g"] == pytest.approx(63.0 / 0.88)
    assert r["energie_mj_me"] == pytest.approx(10.0 / 0.88)
    assert r["selen_mg"] == pytest.approx(3.4 / 0.88)
    assert "auf TS umgerechnet" in r["quelle"]
    # Tagesmenge bei 80 g = Etikettwert × 0,08 kg
    erg = berechne_ration([position_aus_db_row(dict(r), 0.08)])
    assert erg.lysin_g == pytest.approx(5.04)


def test_migration_mischung_wird_neu_berechnet(temp_db):
    conn = sqlite3.connect(temp_db)
    cur = conn.execute(
        "INSERT INTO futtermittel (name, kategorie, wassergehalt_pct, lysin_g,"
        " rohprotein_pct) VALUES ('K1','Rohstoff',12.0,5.0,10.0)")
    k1 = cur.lastrowid
    cur = conn.execute(
        "INSERT INTO futtermittel (name, kategorie, wassergehalt_pct, lysin_g,"
        " rohprotein_pct) VALUES ('Mix','Mischfutter',12.0,0.5,99.0)")
    mix = cur.lastrowid
    conn.execute("INSERT INTO mischfuttermittel_komponenten (misch_fm_id,"
                 " komponente_fm_id, anteil_kg) VALUES (?,?,1.0)", (mix, k1))
    database._aktualisiere_alle_mischfutter(conn)
    lys, rp = conn.execute(
        "SELECT lysin_g, rohprotein_pct FROM futtermittel WHERE id=?", (mix,)).fetchone()
    assert lys == pytest.approx(5.0)
    assert rp == pytest.approx(10.0)
