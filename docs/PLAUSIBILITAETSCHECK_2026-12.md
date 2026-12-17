# Plausibilitätscheck Berechnungslogik Rationsrechner

Stand 15.12.2026, Codebasis v0.7.2 plus PR 1. Geprüft wurden `bedarfsberechnung.py`, `rationsrechner.py`, `optimierung.py`, `validierung.py`, der Supplement-Katalog in `database.py` sowie die Rechenpfade in `views/rations_view.py` und `views/optimierungs_view.py`.

**Referenzen** (nur Sekundärquellen, die online geprüft wurden; die Originalwerke lagen nicht vor):
- NRC 2007 (Nutrient Requirements of Horses, 6. Aufl.), zitiert über das MSD Veterinary Manual sowie die Extension-Seiten von Penn State und Mississippi State.
- GfE 2014, zitiert über die LfL-Gruber-Tabelle (Pferde).
- Kentucky Equine Research (KER) zur Selentoxizität.

**Kennzeichnung:** [Annahme], [Vermutung] und [Schlussfolgerung] markieren nicht direkt belegte Aussagen. **Offen** heißt: Es liegt kein belastbarer Beleg vor, deshalb wurde nichts geändert.

## Zusammenfassung

| Schweregrad | Anzahl | davon korrigiert |
|---|---|---|
| Kritisch | 3 | 3 |
| Hoch | 7 | 6 |
| Mittel | 9 | 5 |
| Niedrig | 8 | 3 |

Die Grundmechanik ist korrekt. Dazu gehören die TS-Bilanz, die Summierung je kg TS, die Verlustlogik der IST-Ration und die NSC-Prozentrechnung. Die Fehler liegen vor allem in drei Bereichen:
- **Bedarfskoeffizienten:** Ein Teil ist falsch belegt oder falsch beschriftet.
- **Optimierung:** Raufutter-Untergrenze und Selenlogik waren fehlerhaft.
- **Supplement-Katalog:** Stöchiometrie und Feldzuordnung enthielten Fehler.

## Kritisch

**K1 – Optimierung schlug Heureduktion bis 2,0 kg vor** (korrigiert)
- Problem: Untergrenze war fest `max(2.0, ziel_heu)`. GfE und NRC verlangen mindestens 1,5 kg TS Raufutter je 100 kg KGW (MSD: 1,5–2 % KGW TS). Bei 500 kg sind das 7,5 kg TS bzw. ca. 8,5 kg Heu-FM.
- Fix: Untergrenze `heu_mindestmenge_kg()` aus Gewicht, Heu-TS und Heuverlust. Reicht die Heureduktion nicht, erscheint der Hinweis „Kraftfutter/Öl reduzieren“.
- Für Norbert hätte der alte Assistent ca. 6,3 kg vorgeschlagen.

**K2 – Supplement „Vitamin B2“ zählte als Vitamin B1, „L-Tryptophan“ als Lysin** (korrigiert)
- Problem: falsche `naehr_feld`-Zuordnung. Riboflavin wurde mit 980.000 mg/kg auf B1 gebucht, Tryptophan auf Lysin. Beides verfälschte die Bilanz und die Dosierung auf Ziel.
- Fix: Die Felder heißen jetzt `vit_b2_mg` und `tryptophan_g`. Sie werden in der Bilanz nicht mitgerechnet, weil es keine Spalte dafür gibt.

**K3 – Kritische Hinweise waren in der Oberfläche unsichtbar** (korrigiert)
- Problem: Der Optimierungsdialog filterte nur auf `typ == "Defizit"` und `"Überversorgung"`. Vorschläge vom Typ `Defizit_blockiert` (Antagonismus) und `Ueberversorgung_kritisch` (Selen) wurden deshalb nie angezeigt.
- Fix: Beide Typen werden jetzt mit ⛔ angezeigt.

## Hoch

**H1 – Lysinbedarf rund 45 % zu niedrig** (korrigiert)
- Problem: Der Code rechnete 0,030 g/kg KGW × Nutzungsfaktor. Das ergibt 16,5 g für 500 kg Freizeit, NRC 2007 nennt 27,1 g (4,3 % des CP-Bedarfs von 630 g). Die frühere „Korrektur“ (Kommentar: Faktor beziehe sich auf nXP) ist nicht belegt. NRC bezieht die 4,3 % auf den Brutto-CP-Bedarf.
- Neu: Lysin = 0,043 × NRC-CP mit 1,26 / 1,398 / 1,536 / 1,724 g CP je kg KGW. Das ergibt 27,1 / 30,1 / 33,0 / 37,1 g bei 500 kg.
- [Annahme] „Freizeit“ entspricht der NRC-Erhaltung.

**H2 – Selen-Toxizitätstext um Faktor ~250 falsch** (korrigiert)
- Problem: Der Text nannte „ca. 0,5 mg/kg KGW/Tag“, das wären 250 mg/Tag. Richtig ist: Bedarf ca. 0,1 mg/kg TS, chronisch toxisch ab ca. 2 mg/kg TS der Ration, bei 500 kg also ca. 20 mg/Tag (NRC 2007, KER).
- [Vermutung] Die 0,5 mg/kg stammen aus dem EU-Futtermittelhöchstgehalt je kg Alleinfutter und wurden fälschlich auf das Körpergewicht bezogen.
- Gleicher Fehler im Katalog bei Natriumselenit („toxisch ab 3–5 mg/Tag“) und Selenomethionin („0,1–0,2 mg/kg KGW“).

**H3 – Selen galt schon ab 150 % des Bedarfs als „kritisch“** (korrigiert)
- Neu: Ab 150 % wird kein weiteres Se-Supplement mehr vorgeschlagen (Vorsorge). „Kritisch“ gilt erst ab 2 mg Se/kg TS der Gesamtration.

**H4 – Selenomethionin mit 32 % statt 40,3 % Se gerechnet** (korrigiert)
- C₅H₁₁NO₂Se: 78,97 / 196,11 = 40,27 % Se, bei 99 % Reinheit 398.700 mg/kg. Bisher waren 320.000 mg/kg hinterlegt.
- Folge: Bei Dosierung auf Ziel wurde Se um ca. 25 % überdosiert.

**H5 – Spurenelemente mit festen Mindestwerten** (korrigiert)
- Problem: `max(100, …)` Cu, `max(400, …)` Zn/Mn, `max(3,5, …)` I, `max(0,5, …)` Se/Co. Ponys und Kleinpferde bekamen dadurch 500-kg-Werte.
- Neu: linear je kg KGW nach NRC: Cu 0,2, Zn 0,8, Mn 0,8, Se 0,002, I 0,007, Co 0,001 mg/kg KGW. Bei 500 kg bleiben alle Werte gleich, außer Selen.

**H6 – Selenbedarf zu niedrig** (korrigiert)
- Alt: 0,0015 mg/kg KGW, das sind 0,75 mg bei 500 kg.
- NRC: 1,0 mg/500 kg. GfE: 1,2 mg/600 kg, also 0,002 mg/kg KGW.
- Neu: 0,002 mg/kg KGW.

**H7 – Rohproteinbedarf falsch beschriftet** (offen, Entscheidung nötig)
- Der Kommentar „GfE 2014: 1,26 g nXP/kg KGW“ ist falsch. 1,26 g/kg ist der NRC-Wert für Brutto-CP. GfE rechnet mit praecaecal verdaulichem Protein (Gruber: ca. 321 g DXP für 500 kg).
- Der Code verwendet 1,4 g RP/kg, also 11 % über NRC-Erhaltung. Die Herkunft dieses Zuschlags ist unbelegt.
- Nur der Kommentar wurde korrigiert, der Wert ist unverändert. Ob NRC-CP (630 g) oder der bisherige Wert gelten soll, ist eine fachliche Entscheidung.

## Mittel

**M1 – Varianten ignorierten den Heuverlust** (korrigiert)
- `berechne_variante_ergebnis` rechnete mit der vorgelegten Heumenge, die IST-Ration dagegen mit der aufgenommenen. Varianten waren dadurch systematisch „besser versorgt“.

**M2 – Heu-Energie im Optimierungsdialog ohne Verlust** (korrigiert)
- Die Energie pro kg Heu für den Reduktionsvorschlag wurde aus der vorgelegten Menge berechnet. Die Gesamtenergie stammte aber aus der Ration mit Verlust.

**M3 – Vitamin A pauschal 44 IE/kg** (korrigiert)
- NRC: 30 IE/kg Erhaltung, 45 IE/kg Arbeit, 60 IE/kg Trächtigkeit und Laktation. GfE: 18.000 IE/600 kg, also 30 IE/kg.

**M4 – Vitamin B1 0,03 mg/kg statt NRC-Minimum 0,06 mg/kg** (korrigiert)
- Die Zuschläge für Arbeit sind nicht übernommen (offen).

**M5 – Mineralstoffe als „GfE“ beschriftet, sind aber NRC-Werte** (offen)
- Code für 500 kg: Ca/P/Mg/Na/K = 20/14/7,5/10/25 g (NRC-Erhaltung).
- GfE (Gruber): 17,5/12,1/5,6/3,0/14,8 g.
- Die NRC-Zuschläge für Arbeit sind höher als im Code (Ca: leicht 30, mittel 35, schwer 40 g). Für leichte Arbeit fehlt der Zuschlag ganz.
- Die Entscheidung NRC oder GfE steht aus, deshalb wurde nichts geändert.

**M6 – Energie-Erhaltung ca. 4 % über GfE** (offen)
- Code: 0,53 MJ ME × KGW^0,75, das sind 56,0 MJ bei 500 kg. GfE (Gruber) gibt 53,8 MJ (≈ 0,509).
- Die Arbeitsfaktoren 1,25/1,50/1,85 passen zu Gruber (66,1/79,8/99,8 MJ).
- Die Rassenfaktoren (QH 0,95 usw.) sind unbelegt.

**M7 – Methionin-„Bedarf“ ohne Quelle** (offen)
- Weder NRC 2007 noch GfE 2014 nennen einen Methioninbedarf. 0,014 g/kg KGW ist nur ein Orientierungswert. Der Kommentar ist angepasst, die Anzeige als „Bedarf“ ist unverändert.

**M8 – Heu-NSC-Schätzung steigt mit sinkender Qualität** (offen)
- „Gering“ entspricht 11,2 % NSC i. TS (80 % von `zucker_staerke_max_pct`). Das ist unbelegt und für Rehepferde entscheidend.
- [Schlussfolgerung] Ohne Heuanalyse ist die NSC-Bewertung der Ration nur grob.

**M9 – Monokaliumphosphat 28 % P statt 22,8 % P** (korrigiert)
- KH₂PO₄: P = 30,97 / 136,09 = 22,76 %. Die 28,7 % sind der K-Gehalt. Der Eintrag wurde umbenannt und auf 227,6 g/kg gesetzt.

## Niedrig

- **N1 Beta-Carotin** (korrigiert): 555 IE/mg sind für Pferde nicht belegt. NRC 2007 rechnet 1 mg = 400 IE. Der 10-%-Pulver-Eintrag steht jetzt auf 40.000.000 IE/kg, auch in der Startmigration, die den alten Wert bei jedem Start erneut gesetzt hatte. Die Fehlerrichtung war eine Überschätzung des Vitamin-A-Beitrags um 39 %.
- **N2 Vitamin E** (offen): GfE verdoppelt den Bedarf bei jeder Arbeit, der Code nur bei mittlerer und schwerer.
- **N3 Natürliches d-α-Tocopherol** (offen): wird in mg gerechnet, 1 mg ≈ 1,49 IE. Der Bedarf ist faktisch in IE definiert.
- **N4 Leinöl/Hanföl** (korrigiert): 9000 g Fett/kg ist physikalisch unmöglich, jetzt 999 g/kg. Ohne Rechenwirkung, weil das Feld nicht bilanziert wird.
- **N5 Dicalciumphosphat** (offen): bilanziert nur Ca, nicht P. Das Schema erlaubt ein Feld je Supplement.
- **N6 Eisen-Supplement** (korrigiert): fehlte im Feld-Mapping und wurde nicht bilanziert.
- **N7 Trächtigkeit/Laktation** (offen): Die Energiezuschläge weichen von NRC ab (Trächtigkeit überschätzt, Laktation ×1,5 statt ca. ×1,9). Für den Bestand derzeit nicht relevant.
- **N8 Diverses** (offen): Seniorenfaktoren (+15 % RP/AS, +20 % Vit E) und Körperindex-Referenzen sind unbelegt. `export_module.py` zeigt Zeichensalat (Encoding). Heu-Jod ist nicht hinterlegt (0).

## Daten (keine Codefehler)

- Norbert hat in der DB **keine Diagnose „Hufrehe“** eingetragen. Deshalb sind kein NSC-Limit (10 %) und kein Biotin-Mindestwert (20 mg) aktiv.
- Die in der DB gespeicherte Ration ist veraltet: 12 kg / 2,5 kg / 70 g statt 10 kg / 2,1 kg / 80 g.
- Für die Agrobs-Produkte (MYO, AlpenGrün Müsli) und GlyxWiese fehlen Aminosäurewerte (siehe PR 1).

## Norbert nach allen Korrekturen

Ration: 10 kg Heu „Gering“ (5 % Verlust), 2,1 kg Eigenes Basisfutter, 80 g WES Sensitive Bodyguard. Bedarf: 500 kg, 26 Jahre, Freizeit, mit Seniorenzuschlag.

| Nährstoff | Bedarf alt | Bedarf neu | IST | Deckung neu |
|---|---|---|---|---|
| Energie (MJ ME) | 58,6 | 58,6 | 81,6 | +39 % |
| Rohprotein (g) | 885 | 885 | 922 | +4 % |
| Lysin (g) | 19,0 | 31,2 | ≥ 30,5 | ≥ −2 % (unvollständig) |
| Selen (mg) | 0,75 | 1,00 | 0,70 | −30 % |
| Kupfer (mg) | 100 | 100 | 93 | −7 % |
| Zink (mg) | 400 | 400 | 627 | +57 % |
| Jod (mg) | 3,5 | 3,5 | 0,2 | −94 % (Heu-Jod fehlt) |
| Vitamin A (IE) | 22.000 | 15.000 | 19.090 | +27 % |
| Natrium (g) | 10 | 10 | 6,6 | −34 % (Leckstein nicht bilanziert) |

[Schlussfolgerung]
- **Lysin:** Der Wert liegt jetzt knapp an der Bedarfsgrenze. Weil die Aminosäurewerte von Agrobs und GlyxWiese fehlen, ist der IST-Wert nur eine Untergrenze. Eine echte Lücke ist daher unwahrscheinlich, aber nicht belegt.
- **Selen:** Die Lücke bestätigt die Empfehlung, den Bodyguard von 80 auf 100 g zu erhöhen.
- **Jod:** Die Lücke ist vor allem ein Datenproblem, weil im Heu kein Jod hinterlegt ist und der Leckstein nicht bilanziert wird.
- **Energie:** Ein Überschuss von +39 % bei stabil sehr gutem Körperzustand spricht dafür, dass Heuaufnahme oder Heuenergie überschätzt sind.

## Nachtrag 16.12.2026: Umstellung auf GfE 2014

Entscheidung Wolfgang (16.12.): Alle Bedarfswerte nach GfE 2014. NRC 2007 bleibt nur als Fallback, wo GfE keinen Wert nennt. Damit sind die offenen Punkte H7, M5 und M6 entschieden und umgesetzt.

**Quellen**
- LWK NRW, „Empfehlungen Pferdefütterung“ (nach GfE 2014): Tabellen für 100–800 kg mit pcv XP, Ca, P, Mg, Na, K, Cl, Fe, Cu, Zn, Mn, Se, J und den Vitaminen A, D, E, B1.
- AK Pferd (nach GfE 2014 bzw. Kienzle et al. 2010): ME-Erhaltung je Rassengruppe und Haltungszuschläge.
- Gruber-Tabelle Pferd (LfL), Tab. 9, 18, 20, 22 und 27 sowie die Nährstofftabellen 8.5.

**Was gilt jetzt**

| Bereich | Neu | Quelle |
|---|---|---|
| Energie Erhaltung | f × KM^0,75 MJ ME: Warmblut 0,52, Engl. Vollblut 0,64, Pony 0,40, sonstige Rassen 0,45 | GfE 2014. Für „Sonstige“ nennt die GfE 0,40–0,50; 0,45 ist die Mitte [Annahme]. Gruber Tab. 9 (800 kg, sonstige Rassen) ergibt ≈ 0,446. |
| Energie Nutzung | Freizeit ×1,10 (Haltungszuschlag Auslauf ca. 10 %); Arbeit ×1,25 / 1,50 / 1,85 | AK Pferd nach GfE; Gruber Tab. 9 (1,23 / 1,48 / 1,86) |
| Energie BCS | ±5 % je BCS-Punkt außerhalb des Zielbereichs, max. ±15 %. Ziel 5, Senioren 5–6. | Zielbereich lt. Gruber S. 45/46. **Der Faktor ist eine Praxisannahme**, GfE und Gruber nennen keine Zahl. Das Feld ist optional; ohne Eingabe erfolgt keine Korrektur. |
| Protein | pcv XP lt. GfE-Tabelle (500 kg: 315 g); Arbeit ×1,10 / 1,23 / 1,48 | GfE 2014; Arbeitsverhältnis aus Gruber Tab. 9 (DXP) |
| pcv XP der Futtermittel | Neues Feld (% i. TS). Ist es leer, wird geschätzt: Raufutter DXP = 0,837 × XP − 26,1 g/kg TS, alle anderen 0,72 × XP. Die Anzeige trägt den Hinweis „geschätzt“. | Regression über 13 Wiesenheu-Zeilen der Gruber-Tabelle (r = 0,997); 0,72 = Gruber „Kraftfutter Reitpferd“ 96/133. [Annahme] Gruber-DXP ≈ GfE-pcv XP. |
| Rohprotein (XP) | Nur noch zur Orientierung, nach NRC (630 g/500 kg) | NRC 2007 |
| Lysin | unverändert, Fallback NRC (4,3 % des NRC-CP) | GfE nennt keinen Wert |
| Mineralstoffe | GfE-Tabelle, gleich für alle Arbeitsstufen; Na bei mittlerer und schwerer Arbeit ×2 / ×3 | Gruber Tab. 18. Der Na-Zuschlag bleibt [Annahme], weil die GfE nur „höher“ ohne Zahl angibt. |
| Spurenelemente | GfE-Tabelle, gleich für Erhaltung und Arbeit; Co 0,5 mg/600 kg über KM^0,75 | Gruber Tab. 20 |
| Vitamine | A, D, E, B1 nach GfE-Tabelle; Vit E und B1 bei Arbeit ×2; Vit A bei Trächtigkeit/Laktation 60 IE/kg (NRC-Fallback) | GfE/LWK-Fußnoten; Gruber Tab. 22 |

Nicht aus GfE belegt und unverändert übernommen sind die Zuschläge für Senioren, Jungpferde, Trächtigkeit, Laktation und Hengste. Das betrifft Energie, Protein, Ca und P.

**Abweichung alt (Stand PR 1, 15.12.) zu neu (GfE) je Pferd**

| Pferd | Energie MJ | pcv XP g | Ca g | Na g | Cu mg | Se mg | Jod mg | Vit A IE | Vit E mg |
|---|---|---|---|---|---|---|---|---|---|
| Norbert (500 kg, 26 J., Freizeit) | 58,6 → 52,3 (−11 %) | – → 362 | 20,0 → 17,4 | 10,0 → 2,9 | 100 → 105 | 1,00 → 1,05 | 3,5 → 1,6 | 15.000 → 16.000 | 600 → 636 |
| Uschi (550 kg, 21 J., Freizeit) | 62,9 → 56,2 (−11 %) | – → 391 | 22,0 → 18,7 | 11,0 → 3,1 | 110 → 113 | 1,10 → 1,13 | 3,9 → 1,7 | 16.500 → 17.000 | 660 → 684 |
| Bertram (600 kg, mittlere Arbeit) | 91,6 → 81,8 (−11 %) | – → 449 | 31,2 → 19,9 | 24,0 → 6,6 | 150 → 120 | 1,20 → 1,20 | 4,2 → 1,8 | 27.000 → 18.000 | 1.200 → 1.220 |
| Seppi (550 kg, leichte Arbeit) | 71,5 → 63,9 (−11 %) | – → 373 | 22,0 → 18,7 | 11,0 → 3,1 | 110 → 113 | 1,10 → 1,13 | 3,9 → 1,7 | 24.750 → 17.000 | 550 → 1.140 |

**Was die Tabelle zeigt**
- **Energie:** Die −11 % bei den Quarter Horses entstehen durch die GfE-Gruppe „sonstige Rassen“ (0,45 statt 0,53 × 0,95).
- **Mineralstoffe:** Die GfE-Werte liegen deutlich unter den bisherigen NRC-Werten, am stärksten bei Na, K und Jod. Bei Arbeit entfallen die NRC-Zuschläge für Ca, P und Mg; bei Bertram sinkt Ca deshalb um 36 %.
- **Vitamin E und B1:** Bei Arbeit gilt jetzt die GfE-Verdopplung, deshalb steigen die Werte bei Seppi deutlich.

**Norbert, IST gegen neuen Bedarf** (10 kg Heu „Gering“, 5 % Verlust, 2,1 kg Basisfutter, 80 g Bodyguard)

| Nährstoff | Bedarf | IST | Abweichung |
|---|---|---|---|
| Energie | 52,3 MJ | 81,6 MJ | +56 % |
| pcv XP | 362 g | 525 g (geschätzt) | +45 % |
| Selen | 1,05 mg | 0,70 mg | −33 % |
| Kupfer | 105 mg | 93 mg | −12 % |
| Jod | 1,6 mg | 0,2 mg | −87 % (Heu-Jod nicht hinterlegt) |
| Natrium | 2,9 g | 6,6 g | +126 % (ohne Leckstein) |

[Schlussfolgerung]
- **Energie:** Der Überschuss ist mit GfE noch größer. Die Heuqualität „Gering“ ist in der App mit 7,0–8,0 MJ ME/kg TS bei 7–9 % XP hinterlegt. Die Gruber-Tabelle nennt für Wiesenheu mit 8–10 % XP aber nur 6,6–7,2 MJ. Der Heuwert der App ist also wahrscheinlich zu hoch (Befund **M10**, Datenkorrektur offen).
- **Selen und Kupfer:** Die Empfehlung, den Bodyguard auf 100 g zu erhöhen, bleibt bestehen.

**Weitere Daten-Befunde**
- Uschi hat in der DB die Diagnose „MIM“ eingetragen. Die App erkennt nur „PSSM2_MIM“, deshalb sind die Myopathie-Zuschläge (Vit E ≥ 2.000 mg, Se ×1,5) bei ihr nicht aktiv.
- `export_module.py` (Word/PDF-Export) zeigt weiterhin Rohprotein statt pcv XP (offen).

## Offene Punkte

1. ~~RP, Mineralstoffe, Energie~~: am 16.12. zugunsten von GfE 2014 entschieden und umgesetzt.
2. Daten in der App:
   - Norbert: Diagnose „Hufrehe“ eintragen, BCS eintragen, die Ration aktualisieren.
   - Uschi: „MIM“ durch „PSSM2 / Myopathie“ ersetzen.
3. Energiewerte der Heuqualitäten an die Gruber-Tabelle anpassen (M10).
4. Für eigene Futtermittel pcv XP eintragen, wo der Hersteller oder eine Analyse einen Wert liefert.
