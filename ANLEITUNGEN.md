# Rationsrechner für Pferde — Bedienungsanleitung

> Version 0.7 | Stand: März 2026
> Grundlage: GfE Empfehlungen zur Energie- und Nährstoffversorgung der Pferde, 6. Auflage (2014)

---

## Inhaltsverzeichnis

1. Erste Schritte
2. Kunden & Pferde verwalten
3. Futtermittel-Datenbank pflegen
4. Supplemente verwalten
5. Rationsrechner bedienen
6. Nährstoffvergleich interpretieren
7. Optimierungsassistent
8. Exports (PDF, Excel, Stallzettel, Vorher/Nachher)
9. Heuqualitäten & Schätzwerte
10. Diagnosen richtig eingeben
11. Weide & Paddock einstellen
12. Häufige Fragen & Fehlermeldungen

---

## 1. Erste Schritte

Beim ersten Start legt die App automatisch die Datenbank an und befüllt
sie mit Grunddaten (Heuqualitäten, Beispiel-Futtermittel).

**Empfohlene Startreihenfolge:**
1. Futtermittel-Datenbank prüfen und ergänzen (Tab "Futtermittel")
2. Ersten Kunden anlegen (Tab "Kunden & Pferde")
3. Pferde des Kunden anlegen
4. Erste Ration im Rationsrechner aufbauen

**Datenspeicherung:** Alle Daten werden lokal in einer SQLite-Datenbank
gespeichert (`%APPDATA%\Rationsrechner\rationsrechner.db`). Es gibt
keinen Cloud-Sync — regelmäßige Backups empfohlen.

---

## 2. Kunden & Pferde verwalten

### Kunden anlegen
- Tab "Kunden & Pferde" → Button "Neuer Kunde"
- Name, Kontaktdaten und Notizen eingeben
- Ein Kunde kann beliebig viele Pferde haben

### Pferd anlegen
Pflichtfelder:
- **Name** des Pferdes
- **Körpergewicht (kg):** Schätzung mit Maßband oder Waage
- **Alter (Jahre):** auch Dezimalwerte möglich (z.B. 2.5 für zweieinhalb Jahre)
- **Rasse/Typ:** aus Dropdown auswählen — bestimmt den Energiebedarf
- **Geschlecht:** Stute / Hengst / Wallach
- **Nutzung:** (siehe unten)

Optionale Felder:
- **Stockmaß (cm):** wenn bekannt; App berechnet automatisch den Körperindex
  und bewertet das Gewicht als rassetypisch / unter- / übergewichtig
- **Trächtigkeit:** Monat 1–11 (0 = nicht trächtig)
- **Laktation:** Monat 1–6 (0 = keine Laktation)
- **Diagnosen:** (siehe Abschnitt 10)
- **Weide/Paddock:** (siehe Abschnitt 11)

### Nutzungsstufen
| Stufe | Beschreibung | Beispiele |
|---|---|---|
| Freizeit | Stallhaltung, Koppel, gelegentlicher Ausritt | Rentner, Gnadenbrotpferd |
| Leichte Arbeit | 1–3 Stunden Training/Woche | Freizeitreiten, leichte Dressur |
| Mittlere Arbeit | 3–5 Stunden Training/Woche | Regelmäßiges Reiten, Ausbildung |
| Schwere Arbeit | > 5 Stunden/Woche, Wettkampf | Turnierpferd, Rennpferd |

### Individuelle Energie-Overrides
Wenn der Tierarzt einen anderen Energiebedarf empfiehlt als der GfE-Standard:
- Im Pferd-Formular: "Individuelle Overrides" aufklappen
- Energie (MJ/Tag), Rohprotein (g/Tag) oder Selen (mg/Tag) direkt eintragen
- Begründung im Textfeld dokumentieren
- Override überschreibt die GfE-Berechnung — nur auf tierärztliche Empfehlung!

---

## 3. Futtermittel-Datenbank pflegen

### Übersicht
Die Datenbank enthält Nährwertdaten für Kraftfutter, Ergänzungsfutter
und Rohstoffe. Alle Werte beziehen sich auf **1 kg Trockensubstanz (TS)**.

### Gelbe Markierung = unvollständige Analyse
Produkte mit gelber Hintergrundfarbe haben fehlende Spurenelemente oder
Energiedaten. Rationen mit diesen Produkten können Unterversorgungen
unterschätzen. Warnhinweis erscheint automatisch im Rationsrechner.

**Was tun bei unvollständigen Daten?**
- Analysewerte beim Hersteller anfragen (Deklaration nach VO (EU) 2017/1017)
- Werte von der Hersteller-Webseite (Tab "Analysegarantie" oder "Nährwertanalyse")
- Foto des Etiketts → OCR-Import (Tab "Futtermittel" → "Etikett einlesen")
- Als Schätzwert aus DLG-Futterwerttabellen eintragen und
  `Analyse vollständig` NICHT ankreuzen

### Neues Futtermittel anlegen
1. Tab "Futtermittel" → "Neu"
2. Name, Hersteller, Kategorie eingeben
3. Wassergehalt eingeben (Heu: ~12%, Frischgras: ~80%, Kraftfutter: ~12%)
4. Alle verfügbaren Nährwerte eintragen (pro kg TS)
5. Preis pro kg eintragen (optional, für Kostenkalkulation)
6. "Analyse vollständig" ankreuzen wenn alle Hauptwerte befüllt sind
7. Speichern

### Wassergehalt & Trockensubstanz
Alle Nährwertangaben in der DB beziehen sich auf **kg TS (Trockensubstanz)**.
Der Rationsrechner rechnet automatisch von Frischmasse auf TS um:

    TS [kg] = Frischmasse [kg] × (1 - Wassergehalt [%] / 100)

Typische Wassergehalte:
- Heu trocken: 12–15%
- Heulage/Silage: 40–55%
- Frischgras: 75–85%
- Kraftfutter/Pellets: 10–14%
- Öl: 0%

### Etiketten per Handy erfassen (Etiketten-Eingang)
Etiketten von Futtersäcken, Mineral- und Zusatzfutter im Stall mit dem Handy fotografieren
und am PC als Futtermittel übernehmen. Die Fotos laufen über das NAS. Die Datenbank bleibt am PC.

**Am Handy** (Chrome):
1. Mit eingeschaltetem Tailscale `http://100.121.103.107:3007/etiketten/` öffnen (geht zu Hause
   und unterwegs), einmal „Zum Startbildschirm hinzufügen“
2. "📷 Foto aufnehmen": zuerst die Vorderseite, dann die **Analytischen Bestandteile**, dann die
   **Zusatzstoffe je kg**. Was ein Foto zeigt, lässt sich unter jedem Bild ändern.
3. Produktname, Hersteller, Kategorie, EAN und Notiz sind freiwillig
4. "Speichern & senden". Ohne Netz wartet die Aufnahme am Handy und geht von selbst raus,
   sobald wieder Verbindung besteht.
5. Beim ersten Senden fragt die App nach dem Zugangsschlüssel des NAS-Eingangs
6. Unter "Gesendet" steht, ob der PC die Aufnahme schon übernommen hat

**Am PC:**
1. Sidebar → "Etiketten-Eingang". Neue Aufnahmen werden beim Öffnen automatisch abgeholt
   (oder "⟳ Vom NAS abholen"). Beim ersten Mal unter "Verbindung …" Adresse und Schlüssel eintragen.
2. Links die Aufnahme wählen. Rechts erscheint gleich das Foto mit den Analysewerten
   (Mausrad = Zoom, Ziehen = Verschieben, "↻ Drehen").
3. "+ Als neues Futtermittel anlegen …" öffnet das Formular **neben** den Fotos. Name, Hersteller,
   Kategorie und Datenquelle (mit EAN) sind schon ausgefüllt, "Nährwerte eingegeben" steht auf
   **je kg FM (Etikett)**. Werte so eintippen, wie sie auf dem Etikett stehen, und den
   Wassergehalt prüfen. Beim Speichern rechnet die App auf TS um.
4. Gibt es das Futtermittel schon (z. B. neue Rezeptur): "Bestehendes aktualisieren …".
   Die gespeicherten Werte werden dann ebenfalls je kg FM angezeigt.
5. Unscharfe oder doppelte Aufnahmen: "Verwerfen"

Übernommene Fotos bleiben am PC als Beleg (Ordner `etiketten` neben der Datenbank, in der EXE
unter `%APPDATA%\Rationsrechner\etiketten`). Ist das NAS beim Übernehmen nicht erreichbar,
meldet der PC das Ergebnis beim nächsten Abholen nach.

---

## 4. Supplemente verwalten

### Supplement anlegen
1. Tab "Supplemente" → "Neu"
2. Name, Hersteller, Kategorie
3. **Nährstoff-Feld:** welchen Nährstoff das Supplement primär liefert
   (z.B. "selen_mg", "kupfer_mg", "vit_e_mg")
4. **Konzentration je kg:** Wirkstoffmenge pro kg Supplement
   (z.B. Selen-Hefe 2000 mg Se/kg → 2000 eingeben)
5. **Maximale Tagesdosis** (wenn vom Hersteller angegeben)
6. Preis pro kg (für Kostenkalkulation)

### Wichtig bei Selen-Supplementen
Selen hat einen sehr engen therapeutischen Bereich. Der Optimierungsassistent
sperrt Selen-Supplement-Empfehlungen automatisch wenn die Ist-Versorgung
bereits über 150% des Bedarfs liegt.

---

## 5. Rationsrechner bedienen

### Pferd auswählen
Dropdown oben links → Pferd auswählen → Bedarf wird automatisch berechnet
und in der Informationszeile angezeigt.

### Heu eingeben
- **Qualität:** Heuqualitäts-Stufe aus Dropdown (Schätzwert, siehe Abschnitt 9)
- **Menge:** täglich vorgelegte Gesamtmenge in kg Frischmasse
- **Mahlzeiten:** Anzahl der täglichen Heugaben (Hinweis-Berechnung)
- **Verlust %:** geschätzter Fress-/Liegeverlust
  - Bodenvorlage ohne Netz: 15–25%
  - Heuraufe mit weitem Gitter: 8–12%
  - Heuautomat/enges Netz: 3–5%
- **Preis/kg:** optional, für Monatskostenberechnung

Der Hinweistext unter den Heu-Feldern zeigt:
  → kg pro Mahlzeit | tatsächlich aufgenommene Menge FM | TS-Menge

### Kraftfutter / Ergänzungen hinzufügen
1. Futtermittel aus Dropdown auswählen
2. Tagesmenge in kg eingeben
3. "Hinzufügen" klicken
4. Menge kann direkt in der Tabelle über den SpinBox angepasst werden
5. "Entfernen" löscht die markierte Position

### Saison wählen
Drei Schaltflächen: 🌿 Ganzjahr | ☀️ Sommer | ❄️ Winter

Jede Saison speichert ein eigenes Ist-Schema pro Pferd. So können
Sommer- und Winterration getrennt hinterlegt werden.

### Ist-Schema speichern
"💾 Ist-Schema speichern" speichert die aktuelle Ration dauerhaft für
dieses Pferd und diese Saison. Beim nächsten Öffnen wird sie automatisch
geladen.

Der Status-Badge (grün = **IST**, gelb = **PLAN**, grau = **Archiv**)
zeigt oben im Rationsrechner den Zustand der zuletzt geladenen Ration.

### Plan-Ration speichern
„💾 Plan speichern“ speichert die aktuelle Ration als **Beratungsempfehlung
(Plan)**. Eine Plan-Ration ersetzt die Ist-Ration nicht — sie kann später
über den Timeline-Dialog als neuer Ist-Zustand übernommen werden.

**Typischer Beratungs-Workflow:**
1. Ist-Ration des Pferdes einstellen und als Ist-Schema speichern
2. Ration optimieren (z. B. andere Mengen, anderes Supplement)
3. Als Plan speichern
4. „📈 Verlauf“ → Plan auswählen → „Übernehmen“ wenn Kunde zustimmt
   (bisheriger Ist wird automatisch archiviert)
5. Vorher/Nachher-PDF für die Kundenmappe exportieren

### Rationsverlauf (Timeline)
„📈 Verlauf“ zeigt alle gespeicherten Schemata mit Datum, Status und
Energie-Wert. Farbcodes:
| Farbe | Status | Bedeutung |
|---|---|---|
| Grün | IST | Aktuell umgesetzte Ration |
| Gelb | PLAN | Beratungsempfehlung, noch nicht umgesetzt |
| Grau | Archiv | Früherer Zustand, nur zur Dokumentation |

Im Dialog: Zeile anklicken → „In Rechner laden“ lädt die Ration in den
Rationsrechner. Bei Plan-Einträgen zusätzlich: „Übernehmen als Ist“.

---

## 6. Nährstoffvergleich interpretieren

### Farbcodes in der Tabelle
| Farbe | Bedeutung |
|---|---|
| Grün | Bedarf gedeckt (Ist ≥ Bedarf) |
| Rot | Unterversorgung (Ist < Bedarf) |
| Gelb | Deutliche Überversorgung |
| Dunkelrot | Limit überschritten (NSC/Stärke bei Diagnose) |

### Ca:P-Verhältnis
Erscheint als eigene Zeile mit Richtwert 1.5–2.5:1.
- Grün: Verhältnis im Normalbereich
- Rot mit "⚠ P zu hoch!": Phosphor überwiegt Calcium → Knochensubstanz gefährdet
  Ursache oft: viel Kleie, Getreidemischungen
- Gelb "⚠ Ca sehr hoch": Calcium stark überschritten → Magnesium-/Phosphoraufnahme gehemmt
  Ursache oft: viel Luzerne, Kalkergänzung

### NSC und Stärke (% der TS)
Diese Werte erscheinen nur wenn eine NSC-relevante Diagnose eingetragen ist
(EMS, Cushing, PSSM1, Hufrehe, PSSM2/Myopathie).
- Bedarf-Spalte zeigt das diagnostische Limit (z.B. 10% NSC bei EMS)
- Ist-Spalte zeigt die tatsächliche NSC-Zufuhr aus der Ration
- Übersteigt Ist das Limit → dunkelrote Farbe + Warnmeldung unten

### Warnhinweise (roter Kasten unten)
Erscheinen bei:
- Energie-Überversorgung > 15% (mit Hauptverursacher und Mengenempfehlung)
- Rohprotein-Überversorgung > 35%
- Calcium-Überversorgung > 100%
- Selen-Überversorgung (kritisch — immer anzeigen)
- NSC/Stärke-Limit überschritten
- Hohe Trockenmasse-Aufnahme (>120% des Richtwerts)
- Weide-NSC-Hinweis bei sensiblen Diagnosen

### Kostenanzeige (blauer Kasten)
Erscheint wenn bei Heu oder Futtermitteln ein Preis/kg hinterlegt ist.
Zeigt: Tageskosten | Monatskosten | Jahreskosten | Aufschlüsselung

---

## 7. Optimierungsassistent

### Aufrufen
"🔍 Optimierungsassistent" im Rationsrechner-Tab (nur aktiv wenn Pferd
ausgewählt und Ration berechnet).

### Was der Assistent macht
1. Analysiert Defizite und Überversorgungen aus dem Nährstoffvergleich
2. Schlägt passende Supplemente aus dem Katalog vor
3. Berechnet eine Tagesdosis für das erste passende Supplement
4. Schlägt Heuanpassungen bei starker Energie-Über/Unterversorgung vor
5. Prüft Antagonismen (z.B. Zink hemmt Kupfer-Resorption)

### Antagonismen
Wenn ein Antagonismus aktiv ist, erscheint ⛔ statt eines Supplement-Vorschlags:
- **Zink ↔ Kupfer:** Zink >30% über Bedarf → kein Kupfer-Supplement
- **Eisen ↔ Kupfer:** Eisen >50% über Bedarf → kein Kupfer-Supplement
- **Calcium ↔ Magnesium:** Calcium >80% über Bedarf → kein Mg-Supplement
→ In diesen Fällen zuerst den Verursacher (z.B. Zinköberschuss) reduzieren.

### Selen-Sperre
Bei Selen-Überversorgung > 150% des Bedarfs wird kein Se-Supplement
vorgeschlagen und ein Toxizitätshinweis angezeigt. Selen hat einen
sehr engen therapeutischen Bereich — Überdosierung ist gefährlich.

### Varianten-Vergleich
Im Assistenten können 2–3 Rations-Varianten aufgebaut und direkt
verglichen werden (Nährstoffprofil, Kosten, NSC).

---

## 8. Exports

### PDF-Nährstoffbericht ("📄 PDF")
Vollständiger Bericht: Pferdedetails, Bedarfsberechnungsgrundlage,
Nährstoffvergleichstabelle, Warnhinweise.
Geeignet für Tierarztgespräche und Kundenmappe.

Der Statusblock oben im PDF zeigt, ob es sich um ein **Ist**-, **Plan**-
oder **Archiv**-Dokument handelt.

### Excel-Export ("📊 Excel")
Tabellarischer Nährstoffvergleich, alle Werte numerisch.
Geeignet für eigene Weiterverarbeitung und Dokumentation.

### Stallzettel ("🐴 Stallzettel")
A4-PDF in großer Schrift — für den Aushang im Stall:
- Futtermittelliste mit Mengen
- Anzahl Mahlzeiten (Heu)
- Diagnose-Hinweise bei EMS, Hufrehe, COPD etc.
- Energie-Kurzübersicht
Ideal für Stallpersonal das die Fütterung übernimmt.

### Erhebungsblatt ("📋 Erhebungsblatt")
Leeres 2-seitiges Formular zum Ausfüllen im Stall (Ist-Status-Erhebung
bei Erstberatung). Ausdruck mitbringen, handschriftlich ausfüllen,
dann in die App eingeben.

### Vorher/Nachher-PDF ("📄 PDF" + Checkbox "Vorher/Nachher")
Erstellt einen zweiseitigen Vergleichs-Bericht: Ist-Ration (Seite 1)
vs. Plan-Ration (Seite 2) plus eine Änderungsübersicht mit allen
Mengendifferenzen und Nährstoffvergleich Ist/Plan.

**Voraussetzung:** Es muss eine gespeicherte Plan-Ration für das aktuelle
Pferd und die aktuelle Saison vorhanden sein. Die Checkbox "Vorher/Nachher"
ist grau (inaktiv) wenn kein Plan existiert.

**Typischer Anwendungsfall:** Nach dem Beratungsgespräch ausdrucken und
dem Kunden mitgeben damit er sieht was sich ändert.

---

## 9. Heuqualitäten & Schätzwerte

### Wichtiger Hinweis zur Datenqualität
**Ohne eigene Laboranalyse sind alle Heuwerte Schätzungen.**
Abweichungen von ±15–20% bei Energie und ±30% bei Spurenelementen
sind ohne Analyse möglich. Die App kommuniziert das transparent.

### Verfügbare Qualitätsstufen
| Stufe | Beschreibung | Energie | NSC |
|---|---|---|---|
| Sehr gut | 1. Schnitt, früh gemäht, optimal gelagert | hoch | mittel |
| Gut | Normaler Wiesenschnitt, gut gelagert | mittel-hoch | mittel |
| Mittel | Älterer Schnitt oder leichte Mängel | mittel | mittel |
| Einfach | Spätschnitt, älteres Heu, Lagerungsverluste | niedrig | niedriger |
| Gedämpftes Heu | Eingeweicht/gedämpft — NSC deutlich reduziert | niedrig | sehr niedrig |

### Einweichen von Heu (bei Hufrehe, EMS)
Gedämpftes Heu in der App entspricht eingeweichtem Heu:
- 30–60 Minuten einweichen reduziert lösliche Zucker um 20–45%
- Wasser danach wegschütten (Nährstoffe sind ausgelaugt)
- Einweichzeit: 30 min bei warmem Wasser, 60 min bei kaltem Wasser

### Eigene Heuanalyse einpflegen
Wenn eine Laboranalyse vorliegt (LUFA, AGES, Eurofins):
1. Tab "Futtermittel" → "Neue Heuqualität" (falls vorhanden)
   oder eigenes Heu als Futtermittel anlegen
2. Analysewerte direkt aus dem Laborbericht eintragen
3. `Analyse vollständig` ankreuzen
4. Als eigene Heuqualität oder direkt als Futtermittelposition verwenden

---

## 10. Diagnosen richtig eingeben

### Grundsatz
Diagnosen werden so eingegeben wie der Tierarzt sie kommuniziert hat —
oder wie der Besitzer das Pferd einschätzt. Die App macht daraus das Beste.
Die Diagnoseverantwortung liegt beim Tierarzt, nicht bei der App.

### Verfügbare Diagnosen und ihre Auswirkungen

**EMS (Equines Metabolisches Syndrom)**
- Diagnose durch Tierarzt: Insulin-Test (basal > 40 µU/ml), ACTH
- NSC-Limit: max. 10% der TS (Stärke + Zucker)
- Stärke-Limit: max. 8% der TS
- Häufig kombiniert mit Cushing und/oder Hufrehe

**Cushing / PPID**
- Diagnose durch Tierarzt: ACTH-Messung (> 80 pg/ml, saisonal)
- Gleiche NSC-Limits wie EMS
- Oft kombiniert mit EMS

**PSSM1 (Polysaccharid-Speicher-Myopathie Typ 1)**
- Diagnose: GYS1-Gentest positiv (Blut oder Haare) — einziger nicht-invasiver,
  peer-reviewed validierter Test für eine Muskelerkrankung beim Pferd
- Stärke-Limit: max. 5% der TS (strengstes Limit)
- NSC-Limit: max. 10% der TS
- Verbreitung: Kaltblut (bis 62%), Noriker, Quarter Horse, Paint, Appaloosa
  NICHT in: Vollblut, Araber, Hannoveraner
- Bei Kombination mit anderen Diagnosen gilt immer das 5%-Stärke-Limit

**PSSM2 / Myopathie (Verdacht)**
- Umfasst: klinischen Verdacht auf Muskelerkrankung, PSSM2-Histopathologie,
  MFM/MIM-Diagnose — alle Fälle ohne positiven GYS1-Test
- Hinweis: Kommerzielle P-Varianten-Gentests (P2, P3, P4) sind laut
  wissenschaftlicher Peer-Review nicht valide (Valberg et al. 2020/2022)
- NSC-Limit: max. 15% der TS
- Vit-E-Bedarf: mindestens 2000 mg/Tag
- Selen-Bedarf: +50% über GfE-Standard
- Kann mit PSSM1 NICHT kombiniert werden (PSSM1 = GYS1+, PSSM2 = GYS1-)

**Hufrehe**
- Klinische Diagnose oder Vorgeschichte
- NSC-Limit: max. 10% der TS
- Biotin-Bedarf: mindestens 20.000 µg/Tag (Hufhornqualität)
- Weidegang stark einschränken (→ Abschnitt 11)

**COPD / Dämpfigkeit**
- Keine anderen Nährstoffbedarfswerte
- App gibt Hinweise zu Futtermanagement: Heu einweichen, kein Staub
- Kein NSC-Limit gesetzt (keine Stoffwechselerkrankung)

### Mehrfachdiagnosen
Mehrere Diagnosen können kombiniert werden. Bei Widersprüchen gilt:
- NSC/Stärke-Limits: Das strengste Limit gewinnt immer
  (PSSM1 + EMS + Hufrehe → Stärke max. 5%)
- Biologisch unmögliche Kombinationen werden beim Speichern gewarnt

---

## 11. Weide & Paddock einstellen

### Weidetype
Im Pferd-Formular unter "Weide":
- **Kein Weidegang:** Pferd steht im Stall oder auf befestigtem Platz
- **Paddock:** Auslauf ohne oder mit sehr wenig Grasbewuchs
  → kein NSC-Beitrag aus der Weide
- **Weidegang:** echte Grasfläche mit Bewuchs
  → NSC-Schätzung aktiv

### Weidestunden (nur bei "Weidegang")
Durchschnittliche tägliche Stunden auf der Weide.
Die App schätzt: ca. 2 kg TS/Stunde × 20% NSC = 400 g NSC/Stunde

**Beispiel:** 4 Stunden Weidegang → ~1.600 g NSC zusätzlich zur Ration

### Warnhinweis bei sensiblen Diagnosen
Bei EMS, Cushing, Hufrehe und PSSM1 wird bei Weidegang automatisch
ein Warnhinweis im Rationsrechner angezeigt mit der geschätzten
zusätzlichen NSC-Zufuhr.

### Praktische Empfehlungen bei NSC-sensiblen Pferden
- Weidegang nur frühmorgens (nach Frost am niedrigsten NSC-Gehalt)
- Frühling und Herbst: höchster NSC-Gehalt im Gras → besonders einschränken
- Maulkorb oder Paddock-Haltung als Alternative
- Diese Empfehlungen erscheinen als Diagnose-Hinweise im Rationsrechner

---

## 12. Häufige Fragen & Fehlermeldungen

**"Kein Pferd ausgewählt" beim Export**
→ Zuerst ein Pferd im Dropdown auswählen und mindestens Heu einstellen.

**"Ration leeren" löscht das gespeicherte Schema nicht**
→ Richtig. "Leeren" setzt nur die aktuelle Ansicht zurück.
   Das Schema bleibt in der Datenbank erhalten.

**Methionin zeigt immer Defizit**
→ Wenn nur Heu in der Ration ist: Heu hat wenig Methionin.
   Ergänzungsfutter oder methioninreiche Produkte (Leinsamen, Bierhefe)
   hinzufügen oder individuellen Override prüfen.

**Ca:P-Verhältnis "P zu hoch" obwohl keine Kleie verwendet**
→ Viele Kraftfuttermischungen und Getreidemixe haben hohen P-Anteil.
   Futtermitteldetails prüfen (phosphor_g-Wert im DB-Eintrag).

**Selen-Supplement wird nicht vorgeschlagen obwohl Defizit**
→ Möglichkeit 1: Antagonismus aktiv (Eisen oder Zink zu hoch)
→ Möglichkeit 2: Selen ist bereits > 150% des Bedarfs
   (dann Toxizitätswarnung statt Supplement-Vorschlag)
→ Möglichkeit 3: Kein Selen-Supplement im Katalog eingetragen

**App startet nicht / schwarzes Fenster**
→ error.log prüfen: %APPDATA%\Rationsrechner\error.log

**Timeline öffnet sich nicht / App friert ein**
→ Dasselbe error.log prüfen. Ab v0.7 erscheint außerdem ein Fehler-Dialog
   mit dem genauen Fehlertext wenn der Timeline-Button einen Absturz auslöst.
   Häufige Ursachen: kein Pferd ausgewählt, Datenbank-Migration fehlt.
   Lösung: App neu starten, error.log dem Entwickler schicken.

**„Vorher/Nachher“-Checkbox ist grau**
→ Für dieses Pferd und diese Saison ist kein Plan-Schema gespeichert.
   Erst eine Ration als Plan speichern, dann wird die Checkbox aktiv.

**Futtermittel erscheinen gelb markiert**
→ Analyse unvollständig (Spurenelemente fehlen).
   Ration mit diesem Produkt kann Unterversorgungen unterschätzen.
   Nährwerte beim Hersteller erfragen und ergänzen.

**"PSSM1 und PSSM2/Myopathie schließen sich aus"**
→ Diese Diagnosen sind per Definition unvereinbar:
   PSSM1 = GYS1-Gentest positiv, PSSM2 = GYS1-Gentest negativ.
   Nur eine der beiden Diagnosen eintragen.

---

## Abkürzungen & Einheiten

| Kürzel | Bedeutung |
|---|---|
| MJ ME | Megajoule metabolisierbare Energie |
| TS | Trockensubstanz |
| FM | Frischmasse |
| KGW | Körpergewicht |
| GfE | Gesellschaft für Ernährungsphysiologie |
| NSC | Non-Structural Carbohydrates (Stärke + Zucker) |
| DLG | Deutsche Landwirtschafts-Gesellschaft |
| BCS | Body Condition Score (Körperkondition 1–9) |
| EMS | Equines Metabolisches Syndrom |
| PPID | Pituitary Pars Intermedia Dysfunction (= Cushing) |
| PSSM | Polysaccharid-Speicher-Myopathie |

---

*Berechnung nach GfE (2014): Empfehlungen zur Energie- und Nährstoffversorgung
der Pferde, 6. überarbeitete Auflage.*
*Für tierärztliche Diagnosen und medizinische Entscheidungen ist stets ein
Tierarzt hinzuzuziehen.*
