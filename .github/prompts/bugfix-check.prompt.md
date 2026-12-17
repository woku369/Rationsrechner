---
description: "Checkliste für GfE-Berechnungsfehler und typische Bugmuster im Rationsrechner"
name: "Bugfix-Check: GfE-Berechnung"
argument-hint: "Fehlerbeschreibung oder betroffene Funktion/Modul"
agent: "agent"
tools: [codebase, search]
---

Analysiere den beschriebenen Fehler anhand der folgenden Checkliste und schlage einen konkreten Fix vor.

## Eingabe

Fehlerbeschreibung / betroffene Stelle: **$input**

---

## Checkliste

### 1. NULL/None aus der Datenbank
- Liefert `p.get("feld", default)` `None` statt des Defaults, weil das DB-Feld explizit `NULL` enthält?
- Fix-Muster: `int(p.get("traechtigkeit") or 0)` statt `p.get("traechtigkeit", 0)`
- Betroffen: alle `PferdeParameter`-Konstruktionen in `views/rations_view.py`

### 2. Falscher Divisor / Energierechnung
- Wird als Basis die **Gesamtenergie** der Ration verwendet, wo nur die Energie eines einzelnen Futtermittels (z. B. Heu) gemeint ist?
- Prüfe: `energie_pro_kg = energie_heu / heu_kg` (nicht `energie_gesamt / heu_kg`)
- Betroffen: `optimierung.py`, `generiere_vorschlaege()`

### 3. Einheitenfehler (µg / mg / g)
- Ist der Koeffizient in `bedarfsberechnung.py` in der richtigen Einheit?
  - Biotin: µg/kg KGW (Faktor ~3.0, nicht 0.16)
  - Beta-Carotin: mg/kg KGW
  - Selen: mg/kg KGW (Oberlimit beachten!)
- Ist in `_ALLE_SUPPLEMENTE` (`database.py`) die `konzentration_je_kg` passend zur Einheit des Bedarfswerts?
- Prüfe: Ist Bedarf vs. Istwert in derselben Einheit, bevor Differenz berechnet wird?

### 4. Rassenspezifische Referenzwerte
- Gelten `ki_min`/`ki_max`-Werte aus `_STOCKMASS_REFERENZ` für die betroffene Rasse?
- Ponyrassen haben strukturell niedrigere KI-Werte (KI = kg / Stockmaß_m²) — Warmblut-Werte nicht übertragen.
- Betroffen: `views/rations_view.py`, `validierung.py`

### 5. Diagnose-spezifische Logik
- Werden `EMS`, `PPID`, `PSSM2`/`PSSM2_MIM`, `Hufrehe` korrekt aus den `diagnosen` ausgelesen?
- Ist `override_nsc_max_pct` gesetzt und wird er in der Rationsberechnung berücksichtigt?
- Greift die NSC-Min-Logik für `PSSM2_MIM` nicht versehentlich für andere Diagnosen?

### 6. Status-Workflow (Ist/Plan/Archiv)
- Wird ein falscher Status in DB gespeichert oder ausgelesen?
- Prüfe: `status`-Feld in der `rationen`-Tabelle — erlaubte Werte: `Ist`, `Plan`, `Archiv`
- Ist der Export-PDF die richtige Vorlage für den jeweiligen Status?

### 7. Allgemeine GfE-Formel-Fehler
- GfE-Grundenergiebedarf: `GEb = a * KGW^b` — sind `a` und `b` korrekt für die Nutzungsstufe?
- Trächtigkeitsmonat-Faktoren: erst ab Monat 9 relevant (Monate 1–8 → kein Aufschlag)
- Laktationsmonat-Faktoren: Monat 1–3 höher als Monat 4–6
- Wachstum: Alterskorrektur greift nur für `alter_jahre < 4`

---

## Erwartete Ausgabe

1. **Ursache** (1–3 Sätze): Welcher der obigen Punkte zutrifft und warum
2. **Betroffene Datei(en) + Zeilen**
3. **IST-Code** (fehlerhaft, aus dem Workspace gelesen)
4. **SOLL-Code** (korrigiert, mit Erklärung)
5. **Test-Vorschlag**: Welcher pytest-Test in `tests/` diesen Fall abdecken sollte
