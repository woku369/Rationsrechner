# Rationsrechner für Pferde — Roadmap

> Stand: Dezember 2026 | v0.8.0
> Repository: https://github.com/woku369/Rationsrechner

---

## Designphilosophie

Diese vier Prinzipien leiten alle Implementierungsentscheidungen:

**1. Konservative Schätzung bei Unsicherheit.**
Wenn Daten fehlen oder ungenau sind (Heuqualität ohne Analyse, Diagnose ohne
gesichertes Labor), lieber leicht zu viel Bedarf ausweisen als zu wenig.
Ein Besitzer der etwas zu viel ergänzt schadet weniger als einer der eine
Unterversorgung nicht sieht.

**2. Transparenz statt Pseudopräzision.**
Schätzwerte klar kennzeichnen — nicht verstecken, aber auch nicht dramatisieren.
Heuqualitäten sind Richtwerte aus DLG-Tabellen; Abweichungen von ±15–20%
bei Energie und ±30% bei Spurenelementen sind ohne eigene Analyse möglich.

**3. Niedrigschwellige Diagnose-Eingabe.**
Diagnose-Felder sind kein tierärztliches Formular. Sie erfassen was der
Besitzer weiss oder der Tierarzt sinngemäss gesagt hat. Der Rationsrechner
berechnet daraus das Beste. Diagnoseverantwortung liegt beim Tierarzt.

**4. Offen für Verbesserung.**
Wenn eine Heuanalyse reinkommt, kann sie eingepflegt werden. Wenn ein
Tierarzt eine gesicherte Diagnose stellt, kann die Differenzierung folgen.
Die App wächst mit der Datenlage mit.

---

## Aktueller Stand (v0.8.0 — Dezember 2026)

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
| Winter/Sommer/Ganzjahr-Saisonrationen | ✅ fertig (v0.4) |
| Gedämpftes Heu in Qualitäten (Auto-Seeding) | ✅ fertig (v0.4) |
| Stockmass (cm) + Rassenindex-Bewertung (KI) | ✅ fertig (v0.4) |
| Preis/kg aller Futtermittel + Rationskostenberechnung | ✅ fertig (v0.4) |
| Fehler-Logging (APPDATA\Rationsrechner\error.log) | ✅ fertig (v0.5) |
| Ca:P-Verhältnis als Kennzahl + Warnhinweis | ✅ fertig (v0.5) |
| Methionin + Biotin im Nährstoffvergleich | ✅ fertig (v0.5) |
| Weide-Assistent (Paddock/Weidegang, NSC-Schätzung) | ✅ fertig (v0.5) |
| Futtermittel-Vollständigkeitsflag (gelbe Markierung) | ✅ fertig (v0.5) |
| Antagonismen-Erkennung im Optimierungsassistenten | ✅ fertig (v0.5) |
| Automatische pytest-Tests (19 Tests) | ✅ fertig (v0.5) |
| Rationsverläufe (Snapshot-Speicherung + Dialog) | ✅ fertig (v0.5) |
| Stallzettel PDF (druckbarer Fütterungsplan) | ✅ fertig (v0.5) |
| PSSM2_MIM Konsolidierung + min()-NSC-Logik | ✅ fertig (v0.6) |
| Kalium im Nährstoffvergleich + EMS/PPID-Warnung | ✅ fertig (v0.6) |
| Validierungsschicht (validierung.py) | ✅ fertig (v0.6) |
| pytest-Tests auf 33 erweitert (test_optimierung.py) | ✅ fertig (v0.6) |
| Win64-Standalone-EXE (PyInstaller onefile) | ✅ fertig (v0.6) |
| Stallzettel-Export Crash-Fix | ✅ fertig (v0.6) |
| Methionin in heu_als_position() | ✅ fertig (v0.6) |
| Bedienungsanleitung (ANLEITUNGEN.md + Sidebar-Tab) | ✅ fertig (v0.6) |
| Erhebungsblatt v2 (2-seitig: Bestand + Analyse-Abschnitt) | ✅ fertig (v0.7) |
| Ist/Plan/Archiv-Workflow (DB-Status + Timeline-Dialog) | ✅ fertig (v0.7) |
| Status-Badge im Rationsrechner (Ist / Plan / Archiv-Label) | ✅ fertig (v0.7) |
| Vorher/Nachher-PDF Export (Ist vs. Plan + Änderungsübersicht) | ✅ fertig (v0.7) |
| Globaler Exception-Handler (Fehler-Dialog + Log bei EXE-Crash) | ✅ fertig (v0.7) |
| pytest-Tests auf 35 erweitert | ✅ fertig (v0.7) |
| hiddenimports aller Views in PyInstaller-Spec | ✅ fertig (v0.7) |
| DB-Schicht-Refaktorierung: direkte conn.execute() in Views → database.*-Funktionen | ✅ fertig (v0.7.2) |
| pytest-Tests auf 60 erweitert (test_stockmass_validierung.py) | ✅ fertig (v0.7.2) |
| Erhebungsblatt DOCX-Export (python-docx) | ✅ fertig (v0.7.1) |
| Versionsnummer (APP_VERSION) in Fenstertitel + Sidebar | ✅ fertig (v0.7.1) |
| Heu-Aminosäuren Faktor-10-Fix, FM/TS-Bezugsbasis im Futtermittel-Dialog | ✅ fertig (v0.8.0) |
| Fehlende Aminosäurewerte als Untergrenze („unvollst. ≥") statt 0 | ✅ fertig (v0.8.0) |
| Plausibilitätscheck Berechnungslogik (Lysin, Spurenelemente je kg KGW, Vit A/B1, Heu-Mindestmenge, Selen, Katalog) | ✅ fertig (v0.8.0) |
| Bedarfsberechnung vollständig auf GfE 2014 (Energie nach Rassengruppe, pcv XP, Mineralstoffe, Spurenelemente, Vitamine; NRC nur Fallback) | ✅ fertig (v0.8.0) |
| Neue Felder: pcv XP je Futtermittel (sonst geschätzt), BCS je Pferd (Energie-Korrektur) | ✅ fertig (v0.8.0) |
| pytest-Tests auf 96 erweitert | ✅ fertig (v0.8.0) |
| Nur noch lokaler Betrieb: build.bat baut aus dem Repo, Netzlaufwerk-Startskripte entfernt | ✅ fertig (v0.8.0) |

---

## Phase 1 — Stabilität & Fachliche Grundlagen (Q2 2026)

**Ziel:** Produktionsreife für den ersten Kunden-Build.

### 1.1 Bugfixes ✅ erledigt
- [x] BUG-01: None-TypeError bei traechtigkeit/laktation (rations_view.py)
- [x] BUG-02: energie_pro_kg_heu falscher Divisor (optimierung.py)

### 1.2 Fehler-Logging ✅ v0.5

### 1.3 Fachliche Kennzahlen
- [x] Ca:P-Verhältnis, Methionin, Biotin — v0.5
- [x] **Kalium** im Vergleich anzeigen (relevant bei EMS/PPID) — v0.6

### 1.4 Weide-Assistent ✅ v0.5

### 1.5 Futtermittel-Vollständigkeitsflag ✅ v0.5

### 1.6 Diagnose-Konsolidierung — v0.6 ✅
- [x] PSSM2 + MIM zu einem Eintrag zusammengefasst ("PSSM2_MIM")
- [x] NSC-Limit-Logik: strengstes Limit gewinnt bei Mehrfachdiagnosen (BUG-D01/D02)
- [x] Vit-E-Zuschlag auch bei PSSM2_MIM (BUG-D04)
- [x] Ungültige Kombination PSSM1+PSSM2 gesperrt

### 1.7 Validierungsschicht — v0.6 ✅
- [x] validierung.py: biologisch unmögliche Kombinationen geprüft
- [x] Hinweise im UI (kunden_view.py)

### 1.8 Automatische Tests
- [x] pytest, test_bedarfsberechnung.py (17 Tests), test_rationsrechner.py (5 Tests) — v0.5/v0.6
- [x] tests/test_optimierung.py (11 Tests) — v0.6
- [x] **35 Tests gesamt** (v0.7)
- [x] test_stockmass_validierung.py, test_fm_ts_aminosaeuren.py, test_plausibilitaet_2026_12.py — **96 Tests gesamt** (12/2026)
- [ ] GitHub Actions Workflow

### 1.9 Win64-Standalone-EXE (PyInstaller) — v0.6 ✅
- [x] DB-Pfad auf APPDATA\Rationsrechner\ umgeleitet (frozen-Mode)
- [x] rationsrechner.spec finalisiert
- [x] Erster stabiler Build (57.8 MB) + Stallzettel-Crash-Fix

#### DB-Pfad im frozen-Mode (database.py)
```python
import sys
if getattr(sys, 'frozen', False):
    DB_PATH = Path(os.environ.get("APPDATA", "")) / "Rationsrechner" / "rationsrechner.db"
else:
    DB_PATH = Path(os.path.abspath(__file__)).parent / "rationsrechner.db"
```

#### Build-Workflow

Gearbeitet wird seit 12/2026 nur lokal (C:\Users\wolfg\Desktop\Rationsrechner + GitHub).
Das Netzlaufwerk wird nicht mehr verwendet; der Ordner dort ist ein veralteter Stand
vom März 2026. Mehrplatzbetrieb über das NAS folgt in Phase 4.1.
```bat
cd C:\Users\wolfg\Desktop\Rationsrechner
git pull
build.bat            REM sichert vorherige EXE als dist\Rationsrechner_vorher.exe,
                     REM baut neu nach dist\Rationsrechner.exe
```

#### PyInstaller-Stolperstellen
| Nr. | Problem | Lösung |
|---|---|---|
| 1 | UNC-Pfad als CWD | In main.py abgefangen (os.chdir auf lokales Profil) |
| 2 | DB-Pfad zeigt auf _MEIXXXXX | DB-Pfad wie oben auf APPDATA umleiten |
| 3 | Seed- vs. Benutzerdaten | .db im Bundle = Stammdaten; beim 1. Start nach APPDATA kopieren |
| 4 | reportlab / openpyxl | Werden automatisch erkannt wenn im venv installiert |
| 5 | Qt-Plugins | PyInstaller bündelt qwindows.dll automatisch |
| 6 | Lazy imports in Funktionskörpern (views.*) | Alle Views explizit in hiddenimports im Spec aufführen |
| 7 | Unbehandelte Qt-Slot-Exception → stiller Crash bei --windowed | Globaler sys.excepthook in main.py + try/except pro Dialog |
| 8 | build.bat kopierte veraltete Quellen vom Netzlaufwerk (ohne validierung.py, ANLEITUNGEN.md) | Build direkt aus dem Repo (12/2026) |

### 1.10 Fachliche Plausibilität & GfE 2014 — 12/2026

> Details und Quellen: docs/PLAUSIBILITAETSCHECK_2026-12.md

- [x] Heu-Aminosäuren (Faktor 10), FM/TS-Umrechnung, unvollständige AS-Werte gekennzeichnet
- [x] Lysin nach NRC, Spurenelemente je kg KGW, Vit A/B1, Heu-Untergrenze 1,5 kg TS/100 kg, Selen-Grenze, Katalogfehler (M1–M4, M9, N1, N4, N6)
- [x] Alle Bedarfswerte nach GfE 2014 (H7, M5, M6 entschieden); Vit E und B1 bei Arbeit ×2 (N2)
- [x] pcv XP als Proteinmaßstab, Rohprotein nur noch Orientierung
- [ ] **M10:** Energiewerte der Heuqualitäten an Gruber-Tabelle anpassen („Gering" vermutlich zu hoch)
- [ ] **Export:** export_module.py (Word/PDF) zeigt noch Rohprotein statt pcv XP; Encoding-Zeichensalat (N8)
- [ ] Alt-Diagnose „MIM" in der DB auf „PSSM2_MIM" migrieren (sonst Myopathie-Zuschläge inaktiv)
- [ ] Heu-Jod hinterlegen; Leckstein (Na, J) bilanzierbar machen
- [ ] M8: Heu-NSC-Schätzung je Qualität belegen (relevant für Rehepferde)
- [ ] N3: natürliches Vit E (d-α-Tocopherol) in IE umrechnen (1 mg ≈ 1,49 IE)
- [ ] N5: Dicalciumphosphat bilanziert nur Ca, nicht P (Schema: ein Feld je Supplement)
- [ ] Unbelegte Zuschläge prüfen: Senioren, Jungpferde, Trächtigkeit/Laktation (N7), Hengste; Methionin-„Bedarf" (M7)
- [ ] Datenpflege: Norbert (Hufrehe, BCS, aktuelle Ration), Uschi (MIM), pcv XP für eigene Futtermittel
- [x] Versionssprung auf v0.8.0 für die GfE-Umstellung

---

## Phase 2 — Beratungsqualität (Q3 2026)

**Ziel:** Vollständiges Beratungswerkzeug.

### 2.1 Verlauf der Rationsänderungen
- [x] DB-Tabelle rations_verlauf, automatisches Speichern, einfacher Dialog — v0.5
- [x] Ist/Plan/Archiv-Workflow: Status-Feld in DB, automatisches Archivieren beim Überschreiben — v0.7
- [x] Timeline-Dialog: alle Schemata (Ist/Plan/Archiv) farbcodiert, Plan → Ist übernehmen, In Rechner laden — v0.7
- [x] Vorher/Nachher-PDF: Ist vs. Plan mit Änderungsübersicht und Nährstoffvergleich — v0.7
- [ ] BCS-Verlauf (Gewicht + BCS-Note über Zeit) — BCS-Feld je Pferd existiert seit 12/2026, Verlauf fehlt noch

### 2.2 Druckbares Fütterungsprotokoll
- [x] Stallzettel PDF (Futtermittel, Mengen, Mahlzeiten) — v0.5
- [x] Vorher/Nachher-PDF mit Statusblock, Änderungsübersicht, Nährstoffvergleich Ist/Plan — v0.7
- [ ] Diagnose-Hinweise direkt auf dem Stallzettel (EMS, Hufrehe)
- [ ] Wochenübersicht: alle Pferde eines Kunden, 7-Tage-Schema

### 2.3 Optimierungslogik
- [x] Antagonismus-Matrix + Supplement-Sperre — v0.5
- [x] Visuelle Hervorhebung im Optimierungsassistenten (Defizit_blockiert-Kachel ⛔, kritische Überversorgung) — 12/2026

### 2.4 Kunden- & Tierarztnotizen
- [ ] Freitext-Felder notizen_berater und notizen_tierarzt in pferde-Tabelle
- [ ] Anzeige im Kunden-Tab; druckbar im Stallzettel

### 2.5 Auto-Backup & Branding
- [ ] Auto-Backup der DB vor Schema-Migrationen
- [ ] Regelmäßiges Backup von Arbeits-DB (%APPDATA%\Rationsrechner) und Stamm-DB (Repo, nicht in Git) — seit Verzicht aufs Netzlaufwerk nur auf einem PC
- [ ] Programm-Icon + Splash-Screen (assets/icon.ico fehlt noch, Spec ist vorbereitet)
- [x] Versionsnummer im Fenstertitel + Sidebar — v0.7.1
- [ ] Über-Dialog

---

## Phase 3 — Daten & Import (Q4 2026)

### 3.1 Blutbild-Import — Manueller Dialog (Vorstufe)
- [ ] Dialog: Felder Se, Cu, Zn, Vit E, Insulin, ACTH manuell eingeben
- [ ] Ampelbewertung gegen Referenzwerte
- [ ] Verknüpfung mit Optimierungsassistent als Constraints

### 3.2 Blutbild-Import — PDF-Parser (Laboklin / IDEXX)
- [ ] blutbild_import.py mit pdfplumber
- [ ] Labore: Laboklin, IDEXX, generisches CSV
- [ ] DB-Tabellen blutbefunde + blutbefund_werte
- [ ] Verlaufsansicht: Selen-Trend nach Supplementierung

#### Unterstützte Labore
| Labor | Format | Erkennungsmerkmal |
|---|---|---|
| Laboklin (Bad Kissingen) | PDF | Kopfzeile LABOKLIN |
| IDEXX Laboratories | PDF + CSV | Kopfzeile IDEXX |
| Generisch | CSV (Semikolon) | Spalten: Analyt, Wert, Einheit, Ref_min, Ref_max |

#### Relevante Blutparameter
| Parameter | Einheit | Fütterungsbezug |
|---|---|---|
| Selen (Se, Vollblut) | ug/l | selen_mg; enge therapeutische Breite |
| Glutathionperoxidase (GPX) | U/gHb | Indirekter Se-Status |
| Kupfer (Cu, Serum) | umol/l | kupfer_mg; Antagonismus Zn/Fe |
| Zink (Zn, Serum) | umol/l | zink_mg |
| Magnesium (Mg, Serum) | mmol/l | magnesium_g; EMS/PPID |
| Vitamin E (alpha-Tocopherol) | umol/l | vit_e_mg |
| ACTH | pg/ml | PPID-Screening → Cushing-Flag |
| Insulin (basal) | uU/ml | EMS-Marker → EMS-Flag |

### 3.3 Futtermittelanalyse-Import (LUFA / AGES / Eurofins)
- [ ] labor_import.py — CSV, XLSX, PDF (OCR-Fallback)
- [ ] Alias-Mapping per labor_aliase.json
- [ ] 3-Schritt-Wizard in views/labor_import_view.py

### 3.4 Futtermittel-Datenbank-Update (Online-Feed)
- [ ] JSON-Endpunkt (GitHub Releases) mit geprüften Stammdaten
- [ ] Versionsprüfung beim Start → optionaler Download
- [ ] Nur additiv — Benutzerdaten werden nie überschrieben

### 3.5 Etiketten-Erfassung per Handy (PWA für Android)

> Konzept und Inbetriebnahme: docs/ETIKETTEN_PWA.md — Muster wie die Beet-PWA vom GartenMeister.
> Handy → NAS-Eingang (nur Fotos, Port 3007) → Rationsrechner am PC (bleibt Master, DB bleibt lokal).

- [x] **Stufe 1 – Code (19.12.2026):** `nas/server-rationsrechner.js` nach Vorlage pwa-nas-tailscale (Port 3007, /api/health, x-api-key, safeWriteJson mit Backups, Aufräumen nach 30 Tagen), ohne Fremdpakete (kein sharp, kein npm install); PWA `nas/public/etiketten/` (Fotos je Rolle, Verkleinerung auf 2400 px, Entwurf und Warteschlange in IndexedDB, Schlüssel-Abfrage, Status „übernommen/verworfen“); PC: Ansicht „Etiketten-Eingang“ (`views/etiketten_view.py`, `etiketten_eingang.py`) mit zoombaren Fotos neben dem Futtermittel-Formular (FM voreingestellt, „Bestehendes aktualisieren“ rechnet gespeicherte TS-Werte für die Eingabe auf FM um), offene Meldungen werden nachgereicht; NasMeister: Eintrag in config.json + pm2-setup.sh. Getestet: Server-Endpunkte, PC-Logik (10 pytest), PWA Ende-zu-Ende in Edge
- [x] **Stufe 1 – Server auf dem NAS (20.12.2026):** `nas/` nach /volume1/Gurktaler/rationsrechner/nas kopiert, Schlüssel gesetzt, unter PM2 (root) gestartet und gespeichert, NasMeister-Eintrag aktiv, EXE neu gebaut. Port 3007, weil 3004 von der HufMacherin belegt ist
- [x] **Stufe 1 – Test (20.12.2026):** am Poco X7 Pro installiert, zwei Testaufnahmen gesendet (Schlüsselabfrage, Verkleinerung ok), am PC abgeholt und verworfen, Status auf dem NAS „verworfen“
- [ ] **Stufe 1 – erstes echtes Etikett:** Futtersack fotografieren (Vorderseite, Analyse, Zusatzstoffe), am PC „Als neues Futtermittel anlegen“, Lesbarkeit der Analysewerte im Zoom prüfen
- [ ] **Stufe 2:** Tabelle futtermittel_bilder + Spalte futtermittel.ean; Reiter „Etikett“ im Futtermittel-Dialog; Abgleich mit Bestand (aktualisieren statt doppelt anlegen)
- [ ] **Stufe 3:** Werte automatisch vorbefüllen, kostenfrei und lokal (Entscheidung 19.12.): Vergleichstest EasyOCR / Tesseract / RapidOCR mit 10–15 echten Etiketten; Sieger als eigenes Zusatzprogramm RationsrechnerOCR.exe, damit die Haupt-EXE schlank bleibt
- [ ] **Stufe 4:** HTTPS über Tailscale → volle Offline-PWA (gemeinsam mit GartenMeister einrichten); Strichcode-Scanner
- [ ] **Befund:** Der vorhandene OCR-Import (EasyOCR) funktioniert in der EXE nicht, weil easyocr/cv2 nicht im Build-Python sind. Bis Stufe 3 den Knopf in der EXE ausblenden oder mit Hinweis versehen

Entscheidungen 19.12.2026: eigener Server (Port 3004, am 20.12. auf 3007 verlegt), OCR kostenfrei/lokal, HTTPS zunächst wie beim GartenMeister über http://

---

## Phase 4 — Infrastruktur & Vertrieb (2027)

### 4.1 Zentrale Datenhaltung — PostgreSQL auf NAS via Tailscale

> Erst wenn Phase 1+2 stabil. PostgreSQL ist eine eigene Komplexitätsklasse.
> Vollständige Doku: SYNC_NAS_TAILSCALE.md

- [ ] Verteilung der EXE an mehrere PCs neu festlegen (seit 12/2026 kein Netzlaufwerk-Deploy mehr)
- [ ] Seed-DB im Build nur mit Stammdaten (derzeit enthält sie die lokalen Kunden/Pferde)
- [ ] PostgreSQL 16 als Docker-Container auf NAS
- [ ] database.py Dual-Mode: config.ini → mode = sqlite oder mode = postgres
- [ ] SQL-Syntax portieren (? → %s, AUTOINCREMENT → SERIAL, datetime('now') → NOW())
- [ ] migrate_sqlite_to_postgres.py (einmalige Übernahme)
- [ ] config.ini neben EXE, Fehler-Dialog bei Verbindungsausfall
- [ ] pg_dump-Backup täglich

#### config.ini (Vorlage)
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

### 4.2 Mehrsprachigkeit
- [ ] Qt Linguist / .ts-Dateien DE / EN

### 4.3 Automatische Updates & Installer
- [ ] Code Signing Certificate (Windows SmartScreen) — VOR Update-Mechanismus
- [ ] Versionsprüfung gegen GitHub Releases API
- [ ] Inno Setup Installer

---

## Technologie-Stack

| Schicht | Technologie |
|---|---|
| GUI | PyQt6 (Qt 6.x) |
| Berechnung | Python 3.13, reine stdlib + eigene Module |
| Datenbank (Dev) | SQLite 3 |
| Datenbank (Prod, Phase 4) | PostgreSQL 16 via Tailscale |
| Export | openpyxl (XLSX), reportlab (PDF), python-docx (DOCX) |
| Tests | pytest |
| Packaging | PyInstaller 6.x |
| Versionskontrolle | Git / GitHub |
| CI | GitHub Actions (geplant) |
