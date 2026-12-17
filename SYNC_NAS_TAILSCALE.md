# Zentrale Datenhaltung — PostgreSQL auf NAS via Tailscale

> Stand: März 2026  
> Betrifft: Futtermitteldatenbank, Pferdedaten, Rationen, Supplemente, Export-Archiv — alle persistenten Daten

---

## Kurzfassung

Statt einer lokalen SQLite-Datei pro Rechner betreibt der Rationsrechner künftig eine
**PostgreSQL-Datenbank auf dem NAS** (`100.121.103.107`).  
Jede Instanz der EXE — egal auf welchem Rechner — verbindet sich beim Start über das
lokale Netzwerk oder das **Tailscale-VPN** direkt mit dieser zentralen Datenbank.  
Alle Rechner sehen so immer denselben, aktuellen Datenstand.

```
┌─────────────────────────────────────────────────────────────────┐
│                        Tailscale-Netz                           │
│                                                                  │
│  PC Büro           PC Stall           Laptop unterwegs          │
│  EXE ──────┐       EXE ──────┐        EXE ──────┐               │
│            │                 │                   │               │
│            └────────┬────────┘                   │               │
│                     │         Tailscale-Tunnel ◄─┘               │
│                     ▼                                            │
│              NAS (100.121.103.107)                               │
│              PostgreSQL :5432                                    │
│              DB: rationsrechner                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Voraussetzungen

| Was | Zustand |
|---|---|
| NAS unter `100.121.103.107` | ✅ läuft permanent |
| Tailscale auf NAS installiert | bestätigen / installieren |
| Tailscale auf Client-PCs | ✅ läuft bereits |
| PostgreSQL auf NAS | ⬜ installieren (→ Schritt 1) |
| `psycopg2-binary` im Python-Env | ⬜ `pip install psycopg2-binary` |

---

## Schritt 1 — PostgreSQL auf dem NAS installieren

### Option A: QNAP-NAS (Container Station / App Center)

```
Container Station → Docker Hub → Suche: "postgres:16"
→  Image pullen
→  Container erstellen:
     Name:          rationsrechner-db
     Port:          5432:5432
     Volume:        /share/CACHEDEV1_DATA/postgres_data → /var/lib/postgresql/data
     Environment:
       POSTGRES_PASSWORD=GEHEIM_AENDERN
       POSTGRES_DB=rationsrechner
       POSTGRES_USER=rationsrechner_user
→  Starten
```

Oder über QNAP App Center: **PostgreSQL** (falls im Store verfügbar).  
Docker ist jedoch robuster und versionsstabiler.

### Option B: Synology-NAS (Synology Docker / Container Manager)

```
Container Manager → Registrierung → docker.io/library/postgres → Tag: 16
→  Ausführen:
     Porteinstellungen:   5432 → 5432 (NAS lokal)
     Volume:              /volume1/docker/postgres → /var/lib/postgresql/data
     Umgebungsvariablen:
       POSTGRES_PASSWORD = GEHEIM_AENDERN
       POSTGRES_DB       = rationsrechner
       POSTGRES_USER     = rationsrechner_user
```

### Option C: TrueNAS / anderes Linux-NAS (SSH)

```bash
# Als root:
apt-get install -y postgresql-16     # Debian/Ubuntu-Basis
systemctl enable postgresql
systemctl start postgresql

sudo -u postgres psql -c "CREATE USER rationsrechner_user WITH PASSWORD 'GEHEIM_AENDERN';"
sudo -u postgres psql -c "CREATE DATABASE rationsrechner OWNER rationsrechner_user;"
```

---

## Schritt 2 — PostgreSQL einrichten (Benutzer, Schema, Berechtigungen)

Verbindung zur neuen PostgreSQL-Instanz herstellen (vom NAS direkt oder über
`psql` vom lokalen PC aus, solange Tailscale läuft):

```bash
psql -h 100.121.103.107 -U postgres
```

```sql
-- Datenbank + Benutzer anlegen (falls nicht via Docker-Env erledigt):
CREATE USER rationsrechner_user WITH PASSWORD 'GEHEIM_AENDERN';
CREATE DATABASE rationsrechner
    ENCODING 'UTF8'
    LC_COLLATE 'de_DE.UTF-8'
    LC_CTYPE   'de_DE.UTF-8'
    TEMPLATE template0
    OWNER rationsrechner_user;

-- Nur auf diese DB zugreifen:
REVOKE ALL ON DATABASE rationsrechner FROM PUBLIC;
GRANT CONNECT ON DATABASE rationsrechner TO rationsrechner_user;
GRANT ALL PRIVILEGES ON DATABASE rationsrechner TO rationsrechner_user;

-- Auf dem NAS: Verbindungs-Whitelist (postgresql.conf / pg_hba.conf im Container-Volume):
-- pg_hba.conf Zeile hinzufügen:
host  rationsrechner  rationsrechner_user  0.0.0.0/0  scram-sha-256
-- postgresql.conf:
listen_addresses = '*'
```

> **Sicherheitshinweis:** `0.0.0.0/0` erlaubt Verbindungen von allen IPs.  
> Da der Zugang ausschließlich über Tailscale erfolgt (privates VPN, keine öffentliche Firewall-Öffnung nötig),
> ist das ausreichend sicher. NAS-Firewall: Port 5432 **nur intern / Tailscale**, niemals WAN!

---

## Schritt 3 — Tailscale auf dem NAS

Falls noch nicht installiert:

### QNAP / Synology (Docker):

```bash
# Tailscale als Container (empfohlen für NAS):
docker run -d \
  --name tailscale-nas \
  --restart unless-stopped \
  --cap-add NET_ADMIN \
  --cap-add SYS_MODULE \
  --net host \
  -v /var/lib:/var/lib \
  -e TS_AUTHKEY=tskey-auth-XXXXXXXXXXXX \
  -e TS_EXTRA_ARGS=--advertise-exit-node \
  tailscale/tailscale:latest
```

Alternativ: Synology hat seit DSM 7.2 ein offizielles Tailscale-Paket im Package Center.

### Nach der Installation

```
tailscale status         # Zeigt Tailscale-IP des NAS (z.B. 100.121.103.107)
tailscale up --accept-routes
```

Alle Client-PCs, auf denen Tailscale läuft und im selben Tailnet sind,
können die PostgreSQL-Datenbank nun unter der **Tailscale-IP des NAS** erreichen —
auch von unterwegs via Mobilfunk oder fremdem WLAN.

---

## Schritt 4 — `config.ini` auf den Client-Rechnern

Neben der EXE-Datei (oder in `%APPDATA%\Rationsrechner\`) liegt eine `config.ini`:

```ini
[database]
; Verbindungsmodus: "sqlite" (lokal, Entwicklung) oder "postgres" (NAS/Tailscale)
mode = postgres

[postgres]
host     = 100.121.103.107
port     = 5432
dbname   = rationsrechner
user     = rationsrechner_user
password = GEHEIM_AENDERN
; Verbindungs-Timeout in Sekunden (Snappy Feedback wenn NAS nicht erreichbar):
connect_timeout = 5
```

Die EXE sucht `config.ini` in dieser Reihenfolge:
1. Im selben Verzeichnis wie die EXE
2. `%APPDATA%\Rationsrechner\config.ini`
3. Fallback: SQLite-Modus (wie bisher)

Das ermöglicht:
- **Entwicklungsrechner** (ohne NAS): `mode = sqlite` → altes Verhalten
- **Alle produktiven Rechner**: `mode = postgres` → zentrale Datenbank

---

## Schritt 5 — Codeänderungen in `database.py`

### 5.1 Neues Abhängigkeit

```
pip install psycopg2-binary>=2.9.9
# requirements.txt ergänzen:
psycopg2-binary>=2.9.9
```

### 5.2 Strukturelle Änderung (Dual-Mode)

`database.py` wird so umgebaut, dass er **entweder SQLite oder PostgreSQL** verwendet —
gesteuert durch `config.ini`. Die restliche Applikation (Views, Optimierung, etc.) erhält
**keinen einzigen Code-Eingriff**, da `get_connection()` in beiden Modi dieselbe Schnittstelle bietet.

```python
# database.py — neuer Kopfbereich (Ersatz für aktuellen DB_PATH-Block)

import configparser
import sqlite3
import psycopg2
import psycopg2.extras
import os, sys
from pathlib import Path

def _load_config() -> configparser.ConfigParser:
    """Sucht config.ini neben der EXE oder in APPDATA."""
    cfg = configparser.ConfigParser()
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).parent / "config.ini")
    candidates.append(
        Path(os.environ.get("APPDATA", Path.home())) / "Rationsrechner" / "config.ini"
    )
    candidates.append(Path(os.path.abspath(__file__)).parent / "config.ini")
    for p in candidates:
        if p.exists():
            cfg.read(str(p), encoding="utf-8")
            return cfg
    return cfg   # leer → Fallback SQLite


_CONFIG = _load_config()
_DB_MODE = _CONFIG.get("database", "mode", fallback="sqlite").lower()


# ── SQLite-Pfad (Fallback / Entwicklung) ────────────────────────────────────
if getattr(sys, "frozen", False):
    _appdata = Path(os.environ.get("APPDATA", Path.home())) / "Rationsrechner"
    _appdata.mkdir(parents=True, exist_ok=True)
    _SQLITE_PATH = _appdata / "rationsrechner.db"
    _bundle_db = Path(sys._MEIPASS) / "rationsrechner.db"
    if not _SQLITE_PATH.exists() and _bundle_db.exists():
        import shutil; shutil.copy2(_bundle_db, _SQLITE_PATH)
else:
    _SQLITE_PATH = Path(os.path.abspath(__file__)).parent / "rationsrechner.db"


def get_connection():
    """Gibt eine Datenbankverbindung zurück — SQLite oder PostgreSQL je nach config.ini."""
    if _DB_MODE == "postgres":
        pg = _CONFIG["postgres"]
        conn = psycopg2.connect(
            host    = pg.get("host",    "localhost"),
            port    = pg.getint("port", 5432),
            dbname  = pg.get("dbname",  "rationsrechner"),
            user    = pg.get("user",    "rationsrechner_user"),
            password= pg.get("password",""),
            connect_timeout = pg.getint("connect_timeout", 5),
        )
        conn.autocommit = False
        return conn
    else:
        conn = sqlite3.connect(str(_SQLITE_PATH))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
```

### 5.3 Wichtige SQL-Unterschiede SQLite → PostgreSQL

| Konstrukt | SQLite (aktuell) | PostgreSQL (neu) |
|---|---|---|
| Auto-Increment PK | `INTEGER PRIMARY KEY AUTOINCREMENT` | `SERIAL PRIMARY KEY` oder `BIGSERIAL` |
| Aktuelles Datum/Zeit | `datetime('now')` | `NOW()` |
| Parameter-Placeholder | `?` | `%s` |
| Boolean | `INTEGER (0/1)` | `BOOLEAN` |
| Zeilenrückgabe nach INSERT | `cursor.lastrowid` | `RETURNING id` + `cursor.fetchone()[0]` |
| `REAL` | `REAL` | `FLOAT8` (kompatibel) |
| Volltextsuche | `LIKE '%x%'` | `ILIKE '%x%'` (case-insensitiv ohne Aufwand) |
| `PRAGMA foreign_keys` | nötig | nicht nötig (FK immer aktiv) |

> **Strategie:** Da der Umbau alle SQL-Statements betrifft, empfiehlt sich
> ein schrittweiser Umbau mit parallelem SQLite-Betrieb während der Übergangszeit
> (Dual-Mode in `get_connection()` ist bereits vorbereitet, siehe 5.2).

### 5.4 Row-Factory für PostgreSQL

`psycopg2` liefert Zeilen standardmäßig als Tupel. Damit der Rest der App
weiter per Spaltenname zugreifen kann (`row["name"]`), `RealDictCursor` verwenden:

```python
import psycopg2.extras

conn = psycopg2.connect(...)
# Alle Abfragen über diesen Cursor liefern dict-artige Zeilen:
cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
```

Alternativ: eigene Row-Wrapper-Klasse, damit `sqlite3.Row`-kompatibler Code
unverändert bleibt.

---

## Schritt 6 — Einmalige Datenmigration SQLite → PostgreSQL

Dieser Schritt wird **einmal** ausgeführt, wenn die Umstellung produktiv geht.
Ein Migrations-Skript `migrate_sqlite_to_postgres.py` wird erstellt:

```python
"""
migrate_sqlite_to_postgres.py
Einmalige Migration: lokale SQLite → PostgreSQL auf NAS.
Aufruf: python migrate_sqlite_to_postgres.py --sqlite pfad/rationsrechner.db
"""
import sqlite3, psycopg2, argparse, sys

TABLES_IN_ORDER = [
    "kunden", "pferde", "heu_qualitaet", "futtermittel",
    "supplement_katalog", "rationen", "rationen_futtermittel",
    "rationen_supplemente", "blutbefunde", "blutbefund_werte",
]

def migrate(sqlite_path: str, pg_dsn: str):
    src = sqlite3.connect(sqlite_path)
    src.row_factory = sqlite3.Row
    dst = psycopg2.connect(pg_dsn)
    dst.autocommit = False

    with dst.cursor() as cur:
        for table in TABLES_IN_ORDER:
            rows = src.execute(f"SELECT * FROM {table}").fetchall()
            if not rows:
                continue
            cols  = rows[0].keys()
            ph    = ", ".join(["%s"] * len(cols))
            col_s = ", ".join(cols)
            cur.executemany(
                f"INSERT INTO {table} ({col_s}) VALUES ({ph}) ON CONFLICT DO NOTHING",
                [tuple(r) for r in rows],
            )
            print(f"  {table}: {len(rows)} Zeilen migriert")
    dst.commit()
    print("Migration abgeschlossen.")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sqlite",  required=True)
    ap.add_argument("--pghost",  default="100.121.103.107")
    ap.add_argument("--pgport",  default=5432, type=int)
    ap.add_argument("--pgdb",    default="rationsrechner")
    ap.add_argument("--pguser",  default="rationsrechner_user")
    ap.add_argument("--pgpass",  required=True)
    args = ap.parse_args()
    pg_dsn = (f"host={args.pghost} port={args.pgport} dbname={args.pgdb}"
              f" user={args.pguser} password={args.pgpass}")
    migrate(args.sqlite, pg_dsn)
```

Aufruf:
```bat
python migrate_sqlite_to_postgres.py ^
  --sqlite "%APPDATA%\Rationsrechner\rationsrechner.db" ^
  --pgpass GEHEIM_AENDERN
```

---

## Schritt 7 — PyInstaller-Build (angepasst)

Mit PostgreSQL entfällt die gebündelte Seed-Datenbank in der EXE.
Stattdessen wird `config.ini` als separate Datei neben der EXE ausgeliefert.

### `rationsrechner.spec` (relevante Änderung)

```python
a = Analysis(
    ['main.py'],
    datas=[
        ('views', 'views'),
        # ('rationsrechner.db', '.'),   ← ENTFERNT: keine lokale DB mehr
    ],
    hiddenimports=['PyQt6.sip', 'psycopg2'],
    ...
)
```

### Distributionspaket

```
Rationsrechner_v1.x/
├── Rationsrechner.exe
└── config.ini          ← muss vom Installateur ausgefüllt werden
```

`config.ini` enthält beim Ausliefern nur Platzhalter:

```ini
[database]
mode = postgres

[postgres]
host     = TAILSCALE-IP-DES-NAS
port     = 5432
dbname   = rationsrechner
user     = rationsrechner_user
password = BITTE_AENDERN
```

---

## Offline-Verhalten / Fehlerbehandlung

Da gleichzeitiger Zugriff vorerst nicht angedacht ist, gibt es keinen Write-Conflict.
Dennoch kann die NAS-Verbindung temporär fehlen (Tailscale noch nicht eingeloggt, NAS startet gerade).

**Empfohlenes Verhalten im Code (`main.py` / `database.py`):**

```python
def get_connection():
    if _DB_MODE == "postgres":
        try:
            return _connect_postgres()
        except psycopg2.OperationalError as e:
            # Fehlerdialog anzeigen, nicht still abstürzen:
            from PyQt6.QtWidgets import QMessageBox, QApplication
            QMessageBox.critical(
                None,
                "Datenbankverbindung fehlgeschlagen",
                f"Verbindung zur zentralen Datenbank nicht möglich:\n\n{e}\n\n"
                f"Bitte sicherstellen, dass:\n"
                f"  • Tailscale verbunden ist\n"
                f"  • Das NAS erreichbar ist\n"
                f"  • Die config.ini die richtigen Zugangsdaten enthält\n\n"
                f"Das Programm wird beendet.",
            )
            sys.exit(1)
```

Alternativ (für robusteren Betrieb): **Automatischer SQLite-Fallback** mit Hinweis-Banner
in der App-Titelleiste ("⚠ Offline-Modus – lokale Daten"), und Sync beim nächsten Start.
Dieser Komfort-Modus ist aber nur sinnvoll, wenn die lokale SQLite regelmäßig mit der
Zentral-DB synchronisiert wird (erhöhter Implementierungsaufwand, vorerst nicht vorgesehen).

---

## Automatisches Backup auf dem NAS

PostgreSQL bietet `pg_dump` für konsistente Backups:

```bat
:: backup_db.bat — täglich per Aufgabenplanung ausführen (auf dem NAS oder einem Client-PC)
@echo off
SET PGPASSWORD=GEHEIM_AENDERN
SET DATUM=%DATE:~6,4%-%DATE:~3,2%-%DATE:~0,2%
pg_dump -h 100.121.103.107 -U rationsrechner_user -F c -f ^
  "\\100.121.103.107\Gurktaler Daten\Backups\rationsrechner_%DATUM%.pgdump" ^
  rationsrechner
```

Ältere Backups automatisch löschen (7 Tage Aufbewahrung):

```bat
forfiles /P "\\100.121.103.107\Gurktaler Daten\Backups" /M "rationsrechner_*.pgdump" ^
         /D -7 /C "cmd /c del @path"
```

---

## Export-Archiv auf dem NAS-Share

Exportierte PDF- und XLSX-Dateien werden **nicht** als BLOB in PostgreSQL gespeichert
(schlechte Handhabbarkeit, erhöhter DB-Overhead), sondern direkt in einen
**Archivordner auf dem NAS-Netzwerklaufwerk** geschrieben.  
Zusätzlich wird in der zentralen Datenbank ein Metadatensatz angelegt — für
Chronologie, Suche und Verlinkung zum Pferd/Kunden.

### Ordnerstruktur auf dem NAS

```
\\100.121.103.107\Gurktaler Daten\Rationsrechner_Exporte\
    2026\
        2026-03-09_Muster_Bella_Ration.pdf
        2026-03-09_Muster_Bella_Ration.xlsx
        2026-03-15_Gruber_Max_Optimierung_Var1-3.pdf
    2025\
        ...
```

Jahrgangsunterordner werden automatisch angelegt.

### `config.ini` — Erweiterung

```ini
[export]
; Zentraler Archivpfad (UNC-Pfad auf NAS oder lokaler Pfad).
; Leer lassen = Benutzer wählt Pfad manuell wie bisher (kein DB-Eintrag).
archiv_pfad = \\100.121.103.107\Gurktaler Daten\Rationsrechner_Exporte
; Platzhalter: {datum}, {kunde}, {pferd}, {typ} — werden automatisch befüllt.
dateiname_vorlage = {datum}_{kunde}_{pferd}_{typ}
```

### Neue DB-Tabelle `exporte`

```sql
CREATE TABLE IF NOT EXISTS exporte (
    id              SERIAL PRIMARY KEY,
    pferd_id        INTEGER REFERENCES pferde(id) ON DELETE SET NULL,
    ration_id       INTEGER REFERENCES rationen(id) ON DELETE SET NULL,
    typ             TEXT NOT NULL,
        -- 'pdf_ration' | 'xlsx_ration' | 'pdf_optimierung'
        -- 'xlsx_optimierung' | 'pdf_erhebungsblatt'
    dateiname       TEXT NOT NULL,
    pfad            TEXT NOT NULL,   -- vollständiger Pfad inkl. Dateiname
    erstellt_am     TIMESTAMP DEFAULT NOW(),
    erstellt_von_pc TEXT             -- socket.gethostname()
);
```

### Namenskonvention

```
{JJJJ-MM-TT}_{Kundenname}_{Pferdname}_{Typ}.{ext}

Beispiele:
  2026-03-09_Muster_Bella_Ration.pdf
  2026-03-09_Muster_Bella_Ration.xlsx
  2026-03-15_Gruber_Max_Optimierung_Var1-3.pdf
```

Sonderzeichen in Namen werden durch `_` ersetzt, Umlaute transliteriert (ä→ae usw.).

### Codeänderung `views/rations_view.py` — `_exportieren()` (Skizze)

```python
def _exportieren(self, format: str):
    ...
    archiv_pfad = _CONFIG.get("export", "archiv_pfad", fallback="").strip()
    if archiv_pfad:
        # Automatischer Pfad im NAS-Archiv
        datum    = datetime.now().strftime("%Y-%m-%d")
        kunde    = _sanitize(self._aktuelles_pferd.get("kunde_name", "Unbekannt"))
        pferd    = _sanitize(self._aktuelles_pferd.get("name", "Pferd"))
        vorlage  = _CONFIG.get("export", "dateiname_vorlage",
                               fallback="{datum}_{kunde}_{pferd}_{typ}")
        dateiname = vorlage.format(datum=datum, kunde=kunde, pferd=pferd, typ=format)
        # Jahrgangsordner anlegen
        zielordner = Path(archiv_pfad) / str(datetime.now().year)
        zielordner.mkdir(parents=True, exist_ok=True)
        ziel_pfad = str(zielordner / f"{dateiname}.{format}")
    else:
        ziel_pfad, _ = QFileDialog.getSaveFileName(self, f"{format.upper()} speichern", "", ...)
        if not ziel_pfad:
            return

    try:
        _export_funktion(ziel_pfad)          # export_pdf / export_xlsx
        from database import registriere_export
        registriere_export(
            pferd_id  = self._aktuelles_pferd["id"],
            ration_id = self._aktuelle_ration_id,
            typ       = format,
            pfad      = ziel_pfad,
        )
        QMessageBox.information(self, "Erfolg", f"Gespeichert:\n{ziel_pfad}")
    except OSError:
        # NAS nicht erreichbar → Fallback: lokal in APPDATA speichern
        fallback = Path(os.environ.get("APPDATA","")) / "Rationsrechner" / "Exporte"
        fallback.mkdir(parents=True, exist_ok=True)
        lokaler_pfad = fallback / Path(ziel_pfad).name
        _export_funktion(str(lokaler_pfad))
        QMessageBox.warning(self, "NAS nicht erreichbar",
            f"NAS-Archivpfad nicht erreichbar.\nLokal gespeichert:\n{lokaler_pfad}")
```

### Hilfsfunktion `registriere_export()` in `database.py`

```python
import socket

def registriere_export(pferd_id: int | None, ration_id: int | None,
                       typ: str, pfad: str) -> int:
    """Schreibt einen Metadatensatz in die exporte-Tabelle."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO exporte
               (pferd_id, ration_id, typ, dateiname, pfad, erstellt_von_pc)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            (pferd_id, ration_id, typ,
             Path(pfad).name, pfad, socket.gethostname())
        )
        return cur.fetchone()[0]
```

### Fallback-Verhalten

| Situation | Verhalten |
|---|---|
| NAS erreichbar, `archiv_pfad` gesetzt | Datei → NAS-Archivordner + DB-Metadatensatz |
| NAS nicht erreichbar (`OSError`) | Datei → `%APPDATA%\Rationsrechner\Exporte\` + Warndialog |
| `archiv_pfad` leer | `QFileDialog` wie bisher — kein DB-Eintrag |

---

## Umsetzungsreihenfolge (empfohlen)

```
[ ] 1.  PostgreSQL-Container auf NAS starten + testen (psql-Verbindungstest)
[ ] 2.  Tailscale auf NAS einrichten + Tailscale-IP notieren
[ ] 3.  pg_hba.conf anpassen, Firewall NAS: Port 5432 nur intern/Tailscale
[ ] 4.  psycopg2-binary in requirements.txt + venv installieren
[ ] 5.  database.py auf Dual-Mode umbauen (SQLite bleibt als Fallback)
[ ] 6.  SQL-Statements in database.py auf PostgreSQL-Syntax portieren
[ ] 7.  init_db() für PostgreSQL-Tabellen-DDL erweitern (SERIAL statt AUTOINCREMENT usw.)
[ ] 8.  Lokalen Test: config.ini auf "mode = postgres" setzen, App starten
[ ] 9.  migrate_sqlite_to_postgres.py ausführen (Bestandsdaten übernehmen)
[ ] 10. Auf allen Produktiv-PCs config.ini ausrollen
[ ] 11. Backup-Skript einrichten (Aufgabenplanung Windows oder Cron auf NAS)
[ ] 12. Export-Archiv: Ordner auf NAS anlegen, config.ini [export]-Sektion befüllen,
        exporte-Tabelle erstellen, _exportieren() + registriere_export() implementieren
```

---

## Zusammenfassung Abhängigkeiten

| Paket | Verwendung | bereits vorhanden |
|---|---|---|
| `psycopg2-binary>=2.9.9` | PostgreSQL-Treiber | ⬜ neu |
| `configparser` | config.ini lesen | ✅ stdlib |
| `psycopg2.extras.RealDictCursor` | dict-artige Zeilen | ✅ Teil von psycopg2 |

---

*Dokument erstellt: März 2026 — GitHub Copilot / Rationsrechner-Projekt*
