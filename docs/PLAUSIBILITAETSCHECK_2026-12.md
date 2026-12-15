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

## Offene Entscheidungen

1. Rohproteinbedarf: NRC-CP (630 g/500 kg) oder den bisherigen Wert (1,4 g/kg) beibehalten? (H7)
2. Mineralstoffbasis NRC oder GfE, und sollen die NRC-Zuschläge für Arbeit übernommen werden? (M5)
3. Energie-Erhaltung auf GfE 0,509 absenken? Sollen die Rassenfaktoren bleiben? (M6)
4. Diagnose „Hufrehe“ bei Norbert in der App eintragen und die Ration in der DB aktualisieren.
