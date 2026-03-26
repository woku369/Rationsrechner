# Gurktaler Pferdefutter-Rationsrechner â€” Roadmap

> Stand: März 2026 | v0.5  
> Repository: https://github.com/woku369/Rationsrechner

---

## Aktueller Stand (v0.5 — März 2026)

| Modul | Status |
|---|---|
| Kunden- & Pferde-Verwaltung | ✅ fertig |
| Futtermittel-Datenbank (CRUD) | ✅ fertig |
| Supplement-Katalog (CRUD, org. Formen) | ✅ fertig |
| Rationsberechnung (GfE 6. Aufl. 2014) | ✅ fertig |
| Bedarfsberechnung K1–K6 (Plausibilität) | ✅ fertig |
| Raufutter-Verlust & Mahlzeiten | ✅ fertig |
| Individueller Energie-Override pro Pferd | ✅ fertig |
| Optimierungsassistent (3-Varianten-Vergleich) | ✅ fertig |
| Export XLSX + PDF (inkl. Diff-%) | ✅ fertig |
| Erhebungsblatt PDF (Leerformular) | ✅ fertig |
| Eisen in allen Ausgaben | ✅ fertig |
| Winter/Sommer/Ganzjahr-Saisonrationen | ✅ fertig (v0.4) |
| Gedämpftes Heu in Qualitäten (Auto-Seeding) | ✅ fertig (v0.4) |
| Stockmaß (cm) + Rassenindex-Bewertung (KI) | ✅ fertig (v0.4) |
| Preis/kg aller Futtermittel + Rationskostenberechnung | ✅ fertig (v0.4) |
| Fehler-Logging (`APPDATA\Rationsrechner\error.log`) | ✅ fertig (v0.5) |
| Ca:P-Verhältnis als Kennzahl + Warnhinweis | ✅ fertig (v0.5) |
| Methionin + Biotin im Nährstoffvergleich | ✅ fertig (v0.5) |
| Weide-Assistent (Paddock/Weidegang, NSC-Schätzung) | ✅ fertig (v0.5) |
| Futtermittel-Vollständigkeitsflag (gelbe Markierung) | ✅ fertig (v0.5) |
| Antagonismen-Erkennung im Optimierungsassistenten | ✅ fertig (v0.5) |
| Automatische pytest-Tests (19 Tests) | ✅ fertig (v0.5) |
| Rationsverläufe (Snapshot-Speicherung + Dialog) | ✅ fertig (v0.5) |
| Stallzettel PDF (druckbarer Fütterungsplan) | ✅ fertig (v0.5) |

---

## Phase 1 — Stabilität & Fachliche Grundlagen (Q2 2026)

**Ziel:** Produktionsreife für den ersten echten Beratungseinsatz.
Alle Punkte dieser Phase müssen vor dem ersten Kunden-Build abgeschlossen sein.

### 1.1 Bugfixes (erledigt)
- [x] BUG-01: None-TypeError bei traechtigkeit/laktation (`views/rations_view.py`)
- [x] BUG-02: energie_pro_kg_heu falscher Divisor (`optimierung.py`)

### 1.2 Fehler-Logging ✅ v0.5
- [x] `logging`-Modul in alle Module einbinden
- [x] Logfile nach `%APPDATA%\Rationsrechner\error.log`
- [x] Alle stummen `except`-Blöcke loggen statt ignorieren

### 1.3 Fachliche Kennzahlen ergänzen
- [x] Ca:P-Verhältnis als eigene Zeile im Nährstoffvergleich (Warnung < 1.2:1 und > 3.5:1) — v0.5
- [x] Methionin im Vergleich anzeigen — v0.5
- [x] Biotin im Vergleich anzeigen — v0.5
- [ ] **Kalium** im Vergleich anzeigen (relevant bei EMS/PPID)

### 1.4 Weidestunden-Modell ✅ v0.5
- [x] Pferd-Stammdaten: Feld `weide_typ` (Kein_Weidegang | Paddock | Weidegang)
- [x] Pferd-Stammdaten: Feld `weide_stunden` (0–24 h/Tag)
- [x] NSC-Schätzung aus Weidestunden + Saison in Bedarfsberechnung
- [x] Warnhinweis für EMS/Hufrehe-Pferde bei Weidegang

### 1.5 Futtermittel-Vollständigkeitsflag ✅ v0.5
- [x] DB-Feld `analyse_vollstaendig` (INTEGER 0/1) in Tabelle `futtermittel`
- [x] Gelbe Markierung unvollständiger Produkte in Futtermittel-Auswahl
- [x] Warnung in Vergleichstabelle wenn unvollständige Produkte in Ration

### 1.6 Validierungsschicht
- [ ] `validierung.py` — prüft PferdeParameter auf biologisch unmögliche Kombinationen
- [ ] Hinweise (keine Exceptions): Hengst+Laktation, Fohlen+Schwere_Arbeit, etc.
- [ ] Integration in `rations_view._berechne()` als gelbe Info-Box

### 1.7 Automatische Tests ✅ v0.5
- [x] `pytest` einrichten
- [x] `tests/test_bedarfsberechnung.py` — 14 Regressionstests (GfE K1–K6, Diagnosen, Weide)
- [x] `tests/test_rationsrechner.py` — 5 Tests (TS-Berechnung, NSC, Summierung)
- [ ] `tests/test_optimierung.py` — Vorschlagslogik, Dosisberechnung, Antagonismen
- [ ] GitHub Actions Workflow: Tests bei jedem Push

### 1.8 Win64-Standalone-EXE (PyInstaller)
- [ ] DB-Pfad auf `APPDATA\Rationsrechner\` umleiten (frozen-Mode; Code-Vorlage unten)
- [ ] `rationsrechner.spec` finalisieren
- [ ] Erster stabiler Build + Testlauf auf Fremd-PC

#### DB-Pfad im frozen-Mode (`database.py`)
```python
import sys
if getattr(sys, 'frozen', False):
    DB_PATH = Path(os.environ.get("APPDATA", "")) / "Rationsrechner" / "rationsrechner.db"
else:
    DB_PATH = Path(os.path.abspath(__file__)).parent / "rationsrechner.db"
```

#### Build-Workflow
```bat
xcopy /E /I "\\100.121.103.107\Gurktaler Daten\Rationsrechner" "C:\Build\Rationsrechner"
cd C:\Build\Rationsrechner
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install pyinstaller
pyinstaller rationsrechner.spec
```

#### `rationsrechner.spec` (Ausschnitt)
```python
a = Analysis(
    ['main.py'],
    pathex=['.'],
    datas=[('views', 'views'), ('rationsrechner.db', '.'), ('assets', 'assets')],
    hiddenimports=['PyQt6.sip'],
)
```

#### PyInstaller-Stolperstellen
| Nr. | Problem | Lösung |
|---|---|---|
| 1 | UNC-Pfad als CWD | In `main.py` abgefangen (`os.chdir` auf lokales Profil) |
| 2 | DB-Pfad zeigt auf `_MEIXXXXX` | DB-Pfad wie oben auf `APPDATA` umleiten |
| 3 | Seed- vs. Benutzerdaten | `.db` im Bundle = Stammdaten; beim 1. Start nach `APPDATA` kopieren |
| 4 | reportlab / openpyxl | Werden automatisch erkannt wenn im venv installiert |
| 5 | Qt-Plugins | PyInstaller bündelt `qwindows.dll` automatisch |

---

## Phase 2 — Beratungsqualität (Q3 2026)

**Ziel:** Der Rationsrechner wird zum vollständigen Beratungswerkzeug.

### 2.1 Verlauf der Rationsänderungen ✅ v0.5 (teilweise)
- [x] DB-Tabelle `rations_verlauf` (Datum, Pferd, Snapshot als JSON)
- [x] Automatisches Speichern bei jeder Schema-Speicherung
- [x] Verlaufs-Dialog: Liste der Snapshots mit Energie-Anzeige
- [ ] Verlaufs-Dialog: Vergleich zweier Rationen nebeneinander
- [ ] BCS-Verlauf integrieren (Gewicht, BCS-Note über Zeit)

### 2.2 Druckbares Fütterungsprotokoll (Stallzettel) ✅ v0.5
- [x] PDF-Ausgabe „Stallzettel" (A4, großer Text): Futtermittel, Mengen, Heu-Mahlzeiten
- [x] Nährstoffübersicht (Bedarf vs. Ist) auf dem Blatt
- [x] Button im Rationsrechner-Tab
- [ ] Warnhinweise für Diagnosen (EMS, Hufrehe) direkt auf dem Stallzettel
- [ ] Wochenübersicht: alle Pferde eines Kunden, 7-Tage-Schema (XLSX/PDF)

### 2.3 Optimierungslogik — Antagonismen ✅ v0.5 (teilweise)
- [x] Antagonismus-Matrix (Zn↔Cu, Fe↔Cu, Ca↔Mg, Se-Limit)
- [x] Supplement-Vorschläge gegen Matrix geprüft; blockiert bei aktivem Antagonismus
- [ ] Visuelle Hervorhebung im Optimierungsassistenten (oranges Kachel-Layout für `Defizit_blockiert`)

### 2.4 Kunden- & Tierarztnotizen
- [ ] Freitext-Felder `notizen_berater` und `notizen_tierarzt` in `pferde`-Tabelle
- [ ] Anzeige im Kunden-Tab; druckbar im Stallzettel / Fütterungsprotokoll

### 2.5 Auto-Backup & Branding
- [ ] Auto-Backup der DB vor Schema-Migrationen
- [ ] Programm-Icon + Splash-Screen
- [ ] Versionsnummer im Fenstertitel / Über-Dialog

---

## Phase 3 — Daten & Import (Q4 2026)

### 3.1 Blutbild-Import — Manueller Dialog (Vorstufe)
- [ ] Dialog: Felder Se, Cu, Zn, Vit E, Insulin, ACTH manuell eingeben
- [ ] Ampelbewertung gegen Referenzwerte
- [ ] Verknüpfung mit Optimierungsassistent als Constraints

### 3.2 Blutbild-Import — PDF-Parser (Laboklin / IDEXX)
- [ ] `blutbild_import.py` mit `pdfplumber`
- [ ] Labore: Laboklin, IDEXX, generisches CSV
- [ ] DB-Tabellen `blutbefunde` + `blutbefund_werte`
- [ ] Verlaufsansicht: Selen-Trend nach Supplementierung

#### Unterstützte Labore
| Labor | Format | Erkennungsmerkmal |
|---|---|---|
| Laboklin (Bad Kissingen) | PDF | Kopfzeile „LABOKLIN" |
| IDEXX Laboratories | PDF + CSV | Kopfzeile „IDEXX" |
| Generisch | CSV (Semikolon) | Spalten: Analyt, Wert, Einheit, Ref_min, Ref_max |

#### Relevante Blutparameter
| Parameter | Einheit | Fütterungsbezug |
|---|---|---|
| Selen (Se, Vollblut) | µg/l | selen_mg; enge therapeutische Breite |
| Glutathionperoxidase (GPX) | U/gHb | Indirekter Se-Status |
| Kupfer (Cu, Serum) | µmol/l | kupfer_mg; Antagonismus Zn/Fe |
| Zink (Zn, Serum) | µmol/l | zink_mg |
| Eisen (Fe, Serum) | µmol/l | eisen_mg; hemmt Cu-Resorption |
| Magnesium (Mg, Serum) | mmol/l | magnesium_g; EMS/PPID |
| Vitamin E (alpha-Tocopherol) | µmol/l | vit_e_mg |
| Vitamin A (Retinol) | µmol/l | vit_a_ie |
| ACTH | pg/ml | PPID-Screening → Cushing-Flag |
| Insulin (basal) | µU/ml | EMS-Marker → EMS-Flag |

#### Bewertungslogik
```
Wert < Referenz_min * 0.85  ->  "Mangel"          (rot)
Wert < Referenz_min         ->  "Grenzwertig"      (orange)
Referenz_min <= Wert <= max ->  "Optimal"          (gruen)
Wert > Referenz_max * 1.15  ->  "Ueberversorgung"  (lila)
```
Selen: `> 300 µg/l` Vollblut → Toxizitätswarnung, Supplement gesperrt.

#### Referenzwerte-Fallback (`blutbild_referenz.json`)
```json
{
  "selen_vollblut_ug_l":    { "min": 120, "max": 250, "einheit": "ug/l" },
  "kupfer_serum_umol_l":    { "min": 12,  "max": 22,  "einheit": "umol/l" },
  "zink_serum_umol_l":      { "min": 10,  "max": 18,  "einheit": "umol/l" },
  "vit_e_umol_l":           { "min": 4.0, "max": 20.0, "einheit": "umol/l" },
  "magnesium_serum_mmol_l": { "min": 0.7, "max": 1.1,  "einheit": "mmol/l" }
}
```

#### Architektur
```
blutbild_import.py
  erkenne_labor(pfad)           -> "laboklin" | "idexx" | "generisch"
  parse_laboklin_pdf(pfad)      -> list[BlutWert]
  bewerte(werte, referenzen)    -> list[BlutBewertung]
  als_pferd_constraints(bew.)   -> dict   <- fuer Optimierungsassistent

views/blutbild_view.py
  Schritt 1: PDF/CSV auswaehlen
  Schritt 2: Werte + Ampelfarben anzeigen
  Schritt 3: Datum + Labor speichern
  Schritt 4: "Optimierungsassistent oeffnen" -> Constraints uebernehmen
```

#### Datenbank
```sql
CREATE TABLE IF NOT EXISTS blutbefunde (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    pferd_id    INTEGER NOT NULL REFERENCES pferde(id) ON DELETE CASCADE,
    datum       TEXT NOT NULL,
    labor       TEXT,
    tierarzt    TEXT,
    erstellt_am TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS blutbefund_werte (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    befund_id INTEGER NOT NULL REFERENCES blutbefunde(id) ON DELETE CASCADE,
    analyt    TEXT NOT NULL,
    wert      REAL NOT NULL,
    einheit   TEXT,
    ref_min   REAL,
    ref_max   REAL,
    status    TEXT,
    db_feld   TEXT
);
```

> **Hinweis:** Laboklin/IDEXX-PDFs sind maschinenlesbar → `pdfplumber` bevorzugen.
> OCR (`ocr_import.py`) nur als Fallback bei eingescannten Altbefunden.

---

### 3.3 Futtermittelanalyse-Import (LUFA / AGES / Eurofins)
- [ ] `labor_import.py` — CSV, XLSX, PDF (OCR-Fallback)
- [ ] Alias-Mapping per `labor_aliase.json` (kein Code-Eingriff nötig)
- [ ] 3-Schritt-Wizard in `views/labor_import_view.py`

#### Mapping (Auswahl)
| Labor-Bezeichnung | DB-Feld | Einheit |
|---|---|---|
| Trockensubstanz / TS / DM | `wassergehalt_pct` (= 100 − TS) | % |
| Metabolisierbare Energie / ME | `energie_mj_me` | MJ/kg TS |
| Rohprotein / XP | `rohprotein_pct` | % TS |
| Stärke / Starch | `staerke_pct` | % TS |
| Calcium / Ca | `calcium_g` | g/kg TS |
| Selen / Se | `selen_mg` | mg/kg TS |

### 3.4 Futtermittel-Datenbank-Update (Online-Feed)
- [ ] JSON-Endpunkt (GitHub Releases) mit geprüften Stammdaten
- [ ] Beim Start prüfen ob neuere Stammdaten verfügbar → optionaler Download
- [ ] Nur additiv — Benutzerdaten werden nie überschrieben

---

## Phase 4 — Infrastruktur & Vertrieb (2027)

### 4.1 Zentrale Datenhaltung — PostgreSQL auf NAS via Tailscale

> **Entscheidung (März 2026):** PostgreSQL 16 auf dem NAS (`100.121.103.107`)
> als zentraler Datenspeicher. Alle EXE-Instanzen verbinden über LAN oder
> Tailscale-VPN. Vollständige Doku: [SYNC_NAS_TAILSCALE.md](SYNC_NAS_TAILSCALE.md)

```
 PC Buero / PC Stall / Laptop unterwegs
      |                    |
      +------ Tailscale ---+
                  |
           NAS :5432
        PostgreSQL 16
        DB: rationsrechner
```

- [ ] PostgreSQL 16 als Docker-Container auf NAS (QNAP/Synology Container Station)
- [ ] Tailscale auf NAS aktivieren
- [ ] `psycopg2-binary>=2.9.9` in `requirements.txt`
- [ ] `database.py` Dual-Mode: liest `config.ini` → `mode = sqlite` oder `mode = postgres`
- [ ] SQL-Syntax portieren (Tabelle unten)
- [ ] `migrate_sqlite_to_postgres.py` schreiben + ausführen
- [ ] `config.ini` neben die EXE legen (Host, Port, User, Password)
- [ ] Fehler-Dialog bei fehlgeschlagener Verbindung (Tailscale-Hinweis)
- [ ] Automatisches `pg_dump`-Backup täglich per Windows-Aufgabenplanung
- [ ] Export-Archiv auf NAS-Share: PDF/XLSX nach `Rationsrechner_Exporte\{Jahr}\`; Fallback auf `%APPDATA%`

#### `config.ini` (Vorlage)
```ini
[database]
mode = postgres

[postgres]
host            = 100.121.103.107
port            = 5432
dbname          = rationsrechner
user            = rationsrechner_user
password        = BITTE_AENDERN
connect_timeout = 5
```

#### SQL-Unterschiede SQLite → PostgreSQL
| Konstrukt | SQLite | PostgreSQL |
|---|---|---|
| Auto-PK | `INTEGER PRIMARY KEY AUTOINCREMENT` | `SERIAL PRIMARY KEY` |
| Platzhalter | `?` | `%s` |
| Datum/Zeit | `datetime('now')` | `NOW()` |
| Letzte Insert-ID | `cursor.lastrowid` | `RETURNING id` |
| LIKE case-insensitiv | `LIKE` + `COLLATE` | `ILIKE` |

### 4.2 Mehrsprachigkeit
- [ ] Qt Linguist / `.ts`-Dateien DE / EN
- [ ] Sprachauswahl in den Einstellungen

### 4.3 Automatische Updates & Installer
- [ ] Versionsprüfung gegen GitHub Releases API → Download-Hinweis
- [ ] Inno Setup Installer mit Desktop-Verknüpfung
- [ ] Code Signing Certificate (Windows SmartScreen)
- [ ] 64-Bit ARM (Windows on ARM) — PyInstaller ab v6

---

## Technologie-Stack

| Schicht | Technologie |
|---|---|
| GUI | PyQt6 (Qt 6.x) |
| Berechnung | Python 3.13, reine stdlib + eigene Module |
| Datenbank (Entwicklung) | SQLite 3 (via `sqlite3` stdlib) |
| Datenbank (Produktion) | PostgreSQL 16 auf NAS via Tailscale (`psycopg2-binary`) |
| Export | `openpyxl` (XLSX), `reportlab` (PDF) |
| Packaging | PyInstaller 6.x |
| Tests | pytest |
| Versionskontrolle | Git / GitHub |
| CI (geplant) | GitHub Actions (Build + pytest) |
- [ ] `psycopg2-binary>=2.9.9` in `requirements.txt`
- [ ] `database.py` Dual-Mode: liest `config.ini` → `mode = sqlite` oder `mode = postgres`
- [ ] SQL-Syntax portieren (Tabelle unten)
- [ ] `migrate_sqlite_to_postgres.py` schreiben + ausführen
- [ ] `config.ini` neben die EXE legen (Host, Port, User, Password)
- [ ] Fehler-Dialog bei fehlgeschlagener Verbindung (Tailscale-Hinweis)
- [ ] Automatisches `pg_dump`-Backup täglich per Windows-Aufgabenplanung
- [ ] Export-Archiv auf NAS-Share: PDF/XLSX nach `Rationsrechner_Exporte\{Jahr}\`; Fallback auf `%APPDATA%`

#### `config.ini` (Vorlage)
```ini
[database]
mode = postgres

[postgres]
host            = 100.121.103.107
port            = 5432
dbname          = rationsrechner
user            = rationsrechner_user
password        = BITTE_AENDERN
connect_timeout = 5
```

#### SQL-Unterschiede SQLite → PostgreSQL
| Konstrukt | SQLite | PostgreSQL |
|---|---|---|
| Auto-PK | `INTEGER PRIMARY KEY AUTOINCREMENT` | `SERIAL PRIMARY KEY` |
| Platzhalter | `?` | `%s` |
| Datum/Zeit | `datetime('now')` | `NOW()` |
| Letzte Insert-ID | `cursor.lastrowid` | `RETURNING id` |
| LIKE case-insensitiv | `LIKE` + `COLLATE` | `ILIKE` |

### 4.2 Mehrsprachigkeit
- [ ] Qt Linguist / `.ts`-Dateien DE / EN
- [ ] Sprachauswahl in den Einstellungen

### 4.3 Automatische Updates & Installer
- [ ] Versionsprüfung gegen GitHub Releases API → Download-Hinweis
- [ ] Inno Setup Installer mit Desktop-Verknüpfung
- [ ] Code Signing Certificate (Windows SmartScreen)
- [ ] 64-Bit ARM (Windows on ARM) — PyInstaller ab v6

---

## Technologie-Stack

| Schicht | Technologie |
|---|---|
| GUI | PyQt6 (Qt 6.x) |
| Berechnung | Python 3.13, reine stdlib + eigene Module |
| Datenbank (Entwicklung) | SQLite 3 (via `sqlite3` stdlib) |
| Datenbank (Produktion) | PostgreSQL 16 auf NAS via Tailscale (`psycopg2-binary`) |
| Export | `openpyxl` (XLSX), `reportlab` (PDF) |
| Packaging | PyInstaller 6.x |
| Tests | pytest |
| Versionskontrolle | Git / GitHub |
| CI (geplant) | GitHub Actions (Build + pytest) |
