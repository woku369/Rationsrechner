# Gurktaler Pferdefutter-Rationsrechner – Projekt-Instructions

## Domäne & Zweck

Lokale Desktop-App (Windows-EXE) für Pferdeernährungsberater und Tierärzte.  
Berechnet optimale Futterrationen nach **GfE 6. Auflage** auf Basis von Pferdegewicht, Alter, Rasse, Arbeitsbelastung und Diagnosen (z. B. EMS, PPID, PSSM2, Hufrehe).  
Verwaltet Kunden, Pferde, Futtermittelkatalog, Supplemente und exportiert Rationen als PDF/XLSX.

Aktuelle Version: **0.7.1** (März 2026)

## Stack

| Komponente | Technologie |
|---|---|
| GUI | **PyQt6** ≥ 6.10.2, `QMainWindow` + `QStackedWidget` |
| Datenbank | **SQLite** via `sqlite3` (kein ORM) |
| Build | **PyInstaller** (onefile-EXE), Spec: `rationsrechner.spec` |
| Tests | **pytest**, Ordner `tests/` |

## Architektur

```
database.py          → SQLite-Schicht (kein ORM, dict-Rows via row_factory)
bedarfsberechnung.py → GfE-Formeln; Input: PferdeParameter (dataclass)
rationsrechner.py    → Rationsberechnung; RationsPosition / RationsErgebnis (dataclass)
optimierung.py       → Optimierungsvorschläge, Mangelanalyse, Antagonismenerkennung
validierung.py       → Biologische Plausibilitätsprüfungen
export_module.py     → PDF/XLSX-Export (Ist/Plan/Archiv-Status)
views/*.py           → 9 PyQt6-Panels (je eine View-Klasse pro Datei)
main.py              → App-Einstiegspunkt, UNC-Pfad-Workaround für Python 3.13
```

DB-Seed liegt gebündelt im PyInstaller-Build; User-Daten unter `%APPDATA%\Rationsrechner\`.

## Konventionen

- **Sprache**: Code, Variablennamen, Kommentare auf **Deutsch** (fachsprachlich: Ration, Erhebungsblatt, Bedarfsberechnung, Trägertigkeit, Laktation, etc.)
- **Datenstrukturen**: `@dataclass` für Eingabe- und Ergebnistypen
- **Logging**: `log = logging.getLogger(__name__)` in jeder Datei; kein `print()`
- **Pfade**: `pathlib.Path` statt `os.path`
- **Typen**: Type-Hints in Funktionssignaturen und Dataclass-Feldern

## Build & Test

```bat
# Build (PyInstaller → dist/rationsrechner.exe)
build.bat

# Tests ausführen
pytest tests/

# App direkt starten (Entwicklung)
python main.py
```

## Wichtige Fachwörter

| Deutsch | Kontext |
|---|---|
| Ration | Zusammenstellung der Futtermittel für ein Pferd |
| Erhebungsblatt | Stammdatenbogen eines Pferdes |
| Bedarfsberechnung | GfE-Formel zur Nährstoffbedarfsermittlung |
| Ist/Plan/Archiv | Status-Workflow einer gespeicherten Ration |
| EMS / PPID / PSSM2 | Pferdediagnosen mit spezifischen Futtervorgaben |
| NSC | Non-Structural Carbohydrates (Zuckerwert im Futter) |
| RationsPosition | Einzelne Futterkomponente in einer Ration |
| Supplement | Ergänzungsfuttermittel (Vitamine, Mineralstoffe) |

## Anti-Patterns vermeiden

- Kein direktes `cursor.execute()` außerhalb von `database.py` einfügen
- Keine neuen GUI-Widgets direkt in `rationsrechner.py` oder Berechnungsmodulen
- SQLite-Ergebnisse immer als `dict` verarbeiten (row_factory ist gesetzt)
- Keine `print()`-Statements – stattdessen `log.debug()` / `log.warning()`
