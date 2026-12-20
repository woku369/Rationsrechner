"""
Etiketten-Eingang: holt Etikettenfotos vom NAS (server-rationsrechner.js, Port 3007)
und meldet zurück, ob sie übernommen oder verworfen wurden.

Der PC bleibt Master. Abgeholte Aufnahmen liegen lokal neben der Datenbank unter
etiketten/eingang/<id>/ (meta.json + Fotos), damit sie auch ohne NAS-Verbindung
bearbeitet werden können. Meldungen, die das NAS nicht erreicht haben, werden
beim nächsten Abholen nachgereicht.

Siehe docs/ETIKETTEN_PWA.md.
"""

import json
import logging
import os
import shutil
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

import database

log = logging.getLogger(__name__)

DATEN_DIR = Path(database.DB_PATH).parent / "etiketten"
EINGANG_DIR = DATEN_DIR / "eingang"
EINSTELLUNGEN_PFAD = DATEN_DIR / "nas.json"

STANDARD_URL = "http://100.121.103.107:3007"  # Tailscale: fest, LAN-Adresse kommt per DHCP
TIMEOUT_S = 15

ROLLEN = {
    "vorderseite":  "Vorderseite",
    "analyse":      "Analytische Bestandteile",
    "zusatzstoffe": "Zusatzstoffe je kg",
    "fuetterung":   "Fütterungsempfehlung",
    "sonstiges":    "Sonstiges",
}


class NasFehler(Exception):
    """NAS nicht erreichbar oder Anfrage abgelehnt."""


# ---------------------------------------------------------------------------
# Einstellungen (NAS-Adresse + Zugangsschlüssel), nur lokal
# ---------------------------------------------------------------------------

def lade_einstellungen() -> dict:
    try:
        with open(EINSTELLUNGEN_PFAD, encoding="utf-8") as f:
            daten = json.load(f)
    except (OSError, ValueError):
        daten = {}
    return {"url": daten.get("url") or STANDARD_URL, "key": daten.get("key") or ""}


def speichere_einstellungen(url: str, key: str) -> None:
    _schreibe_json(EINSTELLUNGEN_PFAD, {"url": url.strip().rstrip("/"), "key": key.strip()})


def handy_link(url: str = None) -> str:
    return (url or lade_einstellungen()["url"]).rstrip("/") + "/etiketten/"


# ---------------------------------------------------------------------------
# Lokale Ablage
# ---------------------------------------------------------------------------

def _schreibe_json(pfad: Path, daten) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_suffix(pfad.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=2)
    os.replace(tmp, pfad)


def _ordner(eingang_id: str) -> Path:
    # IDs kommen vom NAS: 2026-12-19_a1b2c3 → keine Pfadbestandteile zulassen
    if not eingang_id or any(c in eingang_id for c in "/\\:.") or len(eingang_id) > 40:
        raise ValueError(f"Ungültige Eingangs-ID: {eingang_id!r}")
    return EINGANG_DIR / eingang_id


def _lade_meta(ordner: Path) -> dict | None:
    try:
        with open(ordner / "meta.json", encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        return None
    meta["ordner"] = str(ordner)
    for foto in meta.get("fotos", []):
        foto["pfad"] = str(ordner / foto["datei"])
    return meta


def _speichere_meta(meta: dict) -> None:
    daten = {k: v for k, v in meta.items() if k != "ordner"}
    daten["fotos"] = [{k: v for k, v in f.items() if k != "pfad"} for f in meta.get("fotos", [])]
    _schreibe_json(Path(meta["ordner"]) / "meta.json", daten)


def lokale_eingaenge(pc_status: str = "neu") -> list:
    """Abgeholte Aufnahmen mit dem gegebenen Bearbeitungsstand, älteste zuerst."""
    if not EINGANG_DIR.exists():
        return []
    ergebnis = []
    for ordner in EINGANG_DIR.iterdir():
        if ordner.is_dir() and not ordner.name.endswith(".laden"):
            meta = _lade_meta(ordner)
            if meta and (pc_status is None or meta.get("pc_status") == pc_status):
                ergebnis.append(meta)
    return sorted(ergebnis, key=lambda m: m.get("aufgenommen") or "")


# ---------------------------------------------------------------------------
# NAS-Zugriff
# ---------------------------------------------------------------------------

def _anfrage(methode: str, pfad: str, body: dict = None, roh: bool = False,
             einstellungen: dict = None, timeout: float = TIMEOUT_S):
    e = einstellungen or lade_einstellungen()
    url = e["url"].rstrip("/") + pfad
    daten = None
    headers = {"Accept": "application/json"}
    if body is not None:
        daten = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if e["key"]:
        headers["x-api-key"] = e["key"]
    req = urllib.request.Request(url, data=daten, headers=headers, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            inhalt = res.read()
    except urllib.error.HTTPError as err:
        if err.code == 401:
            raise NasFehler("Zugangsschlüssel fehlt oder ist falsch (siehe „Verbindung …“).") from err
        try:
            meldung = json.loads(err.read().decode("utf-8")).get("error") or ""
        except Exception:
            meldung = ""
        raise NasFehler(f"NAS meldet Fehler {err.code}: {meldung or err.reason}") from err
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        grund = getattr(err, "reason", err)
        raise NasFehler(f"NAS unter {e['url']} nicht erreichbar ({grund}).") from err
    if roh:
        return inhalt
    try:
        return json.loads(inhalt.decode("utf-8"))
    except ValueError as err:
        raise NasFehler(f"Unerwartete Antwort von {url} – läuft dort der Rationsrechner-Eingang?") from err


def pruefe_verbindung(einstellungen: dict = None) -> dict:
    """Health-Check plus Schlüsselprüfung. Gibt die Health-Antwort zurück."""
    health = _anfrage("GET", "/api/health", einstellungen=einstellungen)
    if health.get("app") != "rationsrechner":
        raise NasFehler("Unter dieser Adresse läuft nicht der Rationsrechner-Eingang (Port 3007?).")
    _anfrage("GET", "/api/etiketten?status=neu", einstellungen=einstellungen)
    return health


def _melde_an_nas(meta: dict, timeout: float = TIMEOUT_S) -> None:
    body = {"status": meta["pc_status"]}
    if meta["pc_status"] == "uebernommen":
        body["futtermittel"] = meta.get("futtermittel") or ""
    _anfrage("PATCH", "/api/etikett/" + urllib.parse.quote(meta["id"]), body, timeout=timeout)


def _nach_meldung_aufraeumen(meta: dict) -> None:
    # Verworfene Aufnahmen werden am PC nicht gebraucht; übernommene bleiben als Beleg
    if meta["pc_status"] == "verworfen":
        shutil.rmtree(meta["ordner"], ignore_errors=True)


def offene_meldungen() -> list:
    return [m for m in lokale_eingaenge(None)
            if m.get("pc_status") != "neu" and not m.get("nas_gemeldet")]


def abholen() -> dict:
    """Reicht offene Meldungen nach und lädt neue Aufnahmen samt Fotos.

    Gibt {"neu": Anzahl neu geladener Aufnahmen, "gemeldet": nachgereichte Meldungen} zurück.
    Wirft NasFehler, wenn das NAS nicht erreichbar ist.
    """
    gemeldet = 0
    for meta in offene_meldungen():
        _melde_an_nas(meta)
        meta["nas_gemeldet"] = True
        _speichere_meta(meta)
        _nach_meldung_aufraeumen(meta)
        gemeldet += 1

    liste = _anfrage("GET", "/api/etiketten?status=neu").get("etiketten", [])
    neu = 0
    for e in liste:
        ordner = _ordner(e["id"])
        if (ordner / "meta.json").exists():
            continue
        tmp = ordner.with_name(ordner.name + ".laden")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        fotos = []
        for f in e.get("fotos", []):
            rolle = f.get("rolle") if f.get("rolle") in ROLLEN else "sonstiges"
            datei = f"{int(f['n'])}_{rolle}.jpg"
            inhalt = _anfrage("GET", f"/api/etikett/{urllib.parse.quote(e['id'])}/foto/{int(f['n'])}", roh=True)
            (tmp / datei).write_bytes(inhalt)
            fotos.append({"n": int(f["n"]), "rolle": rolle, "datei": datei})
        meta = {
            "id": e["id"],
            "aufgenommen": e.get("aufgenommen") or "",
            "empfangen": e.get("empfangen") or "",
            "produktname": e.get("produktname") or "",
            "hersteller": e.get("hersteller") or "",
            "kategorie": e.get("kategorie") or "",
            "ean": e.get("ean") or "",
            "notiz": e.get("notiz") or "",
            "fotos": fotos,
            "abgeholt": datetime.now().isoformat(timespec="seconds"),
            "pc_status": "neu",
            "nas_gemeldet": False,
        }
        _schreibe_json(tmp / "meta.json", meta)
        # Erst vollständig geladen umbenennen: halb geladene Aufnahmen tauchen nie auf
        os.replace(tmp, ordner)
        neu += 1
    return {"neu": neu, "gemeldet": gemeldet}


def erledige(eingang_id: str, pc_status: str, futtermittel: str = "",
             futtermittel_id: int = None) -> bool:
    """Markiert eine Aufnahme als übernommen/verworfen und meldet es dem NAS.

    Gibt True zurück, wenn das NAS die Meldung erhalten hat. Sonst bleibt sie
    offen und wird beim nächsten Abholen nachgereicht.
    """
    if pc_status not in ("uebernommen", "verworfen"):
        raise ValueError(pc_status)
    meta = _lade_meta(_ordner(eingang_id))
    if meta is None:
        raise ValueError(f"Aufnahme {eingang_id} ist nicht abgeholt")
    meta.update({
        "pc_status": pc_status,
        "futtermittel": futtermittel if pc_status == "uebernommen" else "",
        "futtermittel_id": futtermittel_id if pc_status == "uebernommen" else None,
        "erledigt_am": datetime.now().isoformat(timespec="seconds"),
        "nas_gemeldet": False,
    })
    _speichere_meta(meta)
    try:
        # Läuft im UI-Thread: kurz warten, sonst später nachreichen
        _melde_an_nas(meta, timeout=5)
    except NasFehler as err:
        log.warning("Meldung an NAS offen (%s): %s", eingang_id, err)
        return False
    meta["nas_gemeldet"] = True
    _speichere_meta(meta)
    _nach_meldung_aufraeumen(meta)
    return True
