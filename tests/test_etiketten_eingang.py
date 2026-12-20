"""
Tests für den Etiketten-Eingang (etiketten_eingang.py) gegen ein nachgebautes
NAS (gleiche Endpunkte wie nas/server-rationsrechner.js), ohne Node und ohne Netz.
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

import etiketten_eingang as eg

FOTO = b"\xff\xd8\xff\xe0" + bytes(200)
KEY = "geheim"


class FakeNas(BaseHTTPRequestHandler):
    katalog = {}

    def log_message(self, *args):
        pass

    def _json(self, status, daten):
        body = json.dumps(daten).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        if self.headers.get("x-api-key") != KEY:
            self._json(401, {"success": False, "error": "Zugangsschlüssel"})
            return False
        return True

    def do_GET(self):
        if self.path == "/api/health":
            self._json(200, {"success": True, "app": "rationsrechner",
                             "neu": sum(e["status"] == "neu" for e in self.katalog.values())})
        elif not self._auth():
            return
        elif self.path == "/api/etiketten?status=neu":
            self._json(200, {"success": True,
                             "etiketten": [e for e in self.katalog.values() if e["status"] == "neu"]})
        elif "/foto/" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(FOTO)))
            self.end_headers()
            self.wfile.write(FOTO)
        else:
            self._json(404, {"success": False})

    def do_PATCH(self):
        if not self._auth():
            return
        eid = self.path.rsplit("/", 1)[-1]
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if eid not in self.katalog:
            self._json(404, {"success": False, "error": "nicht gefunden"})
            return
        self.katalog[eid].update(status=body["status"], futtermittel=body.get("futtermittel", ""))
        self._json(200, {"success": True})


def _eintrag(eid, name):
    return {"id": eid, "clientRef": "ref-" + eid, "aufgenommen": "2026-12-19T08:00:00.000Z",
            "produktname": name, "hersteller": "Pavo", "kategorie": "Mineralfutter",
            "ean": "4012345678901", "notiz": "", "status": "neu", "futtermittel": "",
            "fotos": [{"n": 1, "rolle": "vorderseite"}, {"n": 2, "rolle": "analyse"}]}


@pytest.fixture
def nas(tmp_path, monkeypatch):
    monkeypatch.setattr(eg, "DATEN_DIR", tmp_path)
    monkeypatch.setattr(eg, "EINGANG_DIR", tmp_path / "eingang")
    monkeypatch.setattr(eg, "EINSTELLUNGEN_PFAD", tmp_path / "nas.json")
    FakeNas.katalog = {
        "2026-12-19_aaaaaa": _eintrag("2026-12-19_aaaaaa", "Pavo Vital"),
        "2026-12-19_bbbbbb": _eintrag("2026-12-19_bbbbbb", "Unscharf"),
    }
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeNas)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}"
    eg.speichere_einstellungen(url + "/", KEY)
    yield url
    server.shutdown()


def test_einstellungen_standard_und_link(tmp_path, monkeypatch):
    monkeypatch.setattr(eg, "EINSTELLUNGEN_PFAD", tmp_path / "fehlt.json")
    assert eg.lade_einstellungen() == {"url": eg.STANDARD_URL, "key": ""}
    assert eg.handy_link("http://x:3004/") == "http://x:3004/etiketten/"


def test_abholen_laedt_fotos_einmal(nas):
    assert eg.lade_einstellungen()["url"] == nas      # Schrägstrich am Ende entfernt
    assert eg.abholen() == {"neu": 2, "gemeldet": 0}
    lokal = eg.lokale_eingaenge()
    assert [e["produktname"] for e in lokal] == ["Pavo Vital", "Unscharf"]
    assert [f["rolle"] for f in lokal[0]["fotos"]] == ["vorderseite", "analyse"]
    assert open(lokal[0]["fotos"][1]["pfad"], "rb").read() == FOTO
    assert eg.abholen() == {"neu": 0, "gemeldet": 0}


def test_uebernehmen_behaelt_fotos_verwerfen_loescht(nas):
    eg.abholen()
    assert eg.erledige("2026-12-19_aaaaaa", "uebernommen", "Pavo Vital", 42) is True
    assert eg.erledige("2026-12-19_bbbbbb", "verworfen") is True
    assert FakeNas.katalog["2026-12-19_aaaaaa"]["status"] == "uebernommen"
    assert FakeNas.katalog["2026-12-19_aaaaaa"]["futtermittel"] == "Pavo Vital"
    assert FakeNas.katalog["2026-12-19_bbbbbb"]["status"] == "verworfen"
    assert eg.lokale_eingaenge() == []
    beleg = eg.lokale_eingaenge("uebernommen")
    assert beleg[0]["futtermittel_id"] == 42 and os.path.exists(beleg[0]["fotos"][0]["pfad"])
    assert not (eg.EINGANG_DIR / "2026-12-19_bbbbbb").exists()


def test_meldung_wird_nachgereicht(nas):
    eg.abholen()
    eg.speichere_einstellungen("http://127.0.0.1:9", KEY)   # Port 9: nichts erreichbar
    assert eg.erledige("2026-12-19_aaaaaa", "uebernommen", "Pavo Vital", 42) is False
    assert len(eg.offene_meldungen()) == 1
    with pytest.raises(eg.NasFehler):
        eg.abholen()
    eg.speichere_einstellungen(nas, KEY)
    assert eg.abholen() == {"neu": 0, "gemeldet": 1}
    assert eg.offene_meldungen() == []
    assert FakeNas.katalog["2026-12-19_aaaaaa"]["status"] == "uebernommen"


def test_falscher_schluessel(nas):
    eg.speichere_einstellungen(nas, "falsch")
    with pytest.raises(eg.NasFehler, match="Zugangsschlüssel"):
        eg.abholen()
    with pytest.raises(eg.NasFehler, match="Zugangsschlüssel"):
        eg.pruefe_verbindung()


@pytest.mark.parametrize("eid", ["../x", "a/b", "..", "C:x", "a\\b"])
def test_ids_vom_nas_werden_nicht_als_pfad_benutzt(eid):
    with pytest.raises(ValueError):
        eg._ordner(eid)
