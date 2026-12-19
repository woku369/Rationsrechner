# Etiketten-Erfassung per Handy (PWA für Android) — Lösungsskizze

Stand 19.12.2026 · Status: Skizze, Grundsatzentscheidungen getroffen, nicht umgesetzt · Roadmap: Phase 3.5

## Ziel

Im Stall oder in der Futterkammer Etiketten von Futtersäcken, Mineral- und Zusatzfutter mit dem
Android-Handy fotografieren. Die Fotos landen im Rationsrechner am PC. Dort werden die Nährwerte
übernommen und das Futtermittel angelegt oder aktualisiert. Die Fotos bleiben am Futtermittel
gespeichert, als Beleg für die eingetragenen Werte.

## Prinzip: wie die Beet-PWA vom GartenMeister

```
Handy (PWA)  ──Fotos + Angaben──▶  NAS: Etiketten-Eingang (Port 3004)  ◀──holt ab── Rationsrechner (PC)
Handy        ◀──── Status (neu / übernommen / verworfen) ────  NAS      ◀──meldet Status──
```

- **Der PC bleibt Master.** Die Datenbank bleibt lokal in `%APPDATA%\Rationsrechner`. Das NAS ist nur
  ein Briefkasten für Fotos, keine zweite Datenbank. Das passt zur Entscheidung vom 12/2026, vorerst
  nur lokal zu arbeiten. Für den späteren Mehrplatzbetrieb (Phase 4.1) muss man den Eingang nicht
  umbauen.
- Die Infrastruktur gibt es schon: Synology DS124, Node-Server wie beim GartenMeister (Port 3003) und
  bei zweipunktnull (Port 3002), Zugang zu Hause per WLAN und unterwegs per Tailscale.

## 1. PWA auf dem Handy

**Bildschirm „Neues Etikett“**

| Feld | Pflicht | Hinweis |
|---|---|---|
| Fotos | ja, mind. 1 | Je Foto eine Rolle: *Vorderseite*, *Analytische Bestandteile*, *Zusatzstoffe je kg*, *Fütterungsempfehlung*, *Sonstiges* |
| Produktname | nein | Kann am PC nachgetragen werden |
| Hersteller | nein | Auswahl aus bisher verwendeten Herstellern |
| Kategorie | nein | Heu/Raufutter, Kraftfutter, Mineralfutter, Ergänzer, Öl, Sonstiges |
| EAN-Code | nein | Nummer unter dem Strichcode, als Text. Ein Scanner ist für Stufe 4 geplant. |
| Notiz | nein | z. B. „Sack von Uschi“, „neue Rezeptur?“ |

Mit **Senden** geht die Aufnahme an das NAS. Eine zweite Liste zeigt, was in der Warteschlange ist,
was gesendet wurde und was am PC schon übernommen wurde.

**Technik (Android/Chrome)**
- Kamera über `<input type="file" accept="image/*" capture="environment">`. Das öffnet die normale
  Kamera-App mit Autofokus und voller Auflösung, das ist für kleine Etikettenschrift wichtig. Es
  funktioniert auch ohne HTTPS. Eine Live-Vorschau im Browser (`getUserMedia`) bringt schlechtere
  Bilder und braucht HTTPS, deshalb verzichten wir darauf.
- Vor dem Senden verkleinert die App die Fotos im Browser auf ca. 2400 px an der langen Seite
  (JPEG, Qualität 0,85, also etwa 0,5–1 MB). Das genügt für die Texterkennung, und der Upload bleibt
  auch über Mobilfunk schnell.
- Fotos und Angaben speichert die App zuerst lokal in IndexedDB und schickt sie, sobald eine
  Verbindung besteht. In der Futterkammer gibt es oft kein WLAN.
- Die App ist eine einzelne HTML-Datei ohne Build-Schritt, so wie `beete/index.html` beim GartenMeister.

**HTTPS ist die eigentliche Hürde.** Wie in `TABLET_PWA.md` vom GartenMeister beschrieben,
registriert Chrome den Service Worker über `http://<IP>:Port` nicht. Ohne HTTPS:
- funktionieren Fotos, Warteschlange und Senden,
- lässt sich die App aber nicht ohne Netz *öffnen*. Die Seite muss einmal geladen sein.
- „Zum Startbildschirm hinzufügen“ legt dann nur eine Verknüpfung an, keine echte App.

Das gilt genauso für die Beet-PWA vom GartenMeister. Sie läuft derzeit auch über `http://` und
funktioniert im Alltag. Für Stufe 1 reicht dieser Stand also.

Lösungsweg für später: Tailscale-HTTPS (`tailscale serve` bzw. `tailscale cert`) stellt ein
gültiges Zertifikat für `<nas-name>.<tailnet>.ts.net` aus. Dann ist die PWA voll offlinefähig und
installierbar. Das Handy braucht dafür die Tailscale-App. Am besten richtet man das einmal für
beide Apps ein, GartenMeister und Rationsrechner.

## 2. Etiketten-Eingang auf dem NAS

Ein eigener kleiner Server `server-rationsrechner.js` auf Port 3004. Er nutzt Node ohne
Fremdpakete, nach demselben Muster wie `server-gartenmeister.js`.

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/etiketten/` | PWA ausliefern (index.html, sw.js, manifest.json, Icons) |
| GET | `/api/health` | Erreichbarkeit prüfen |
| POST | `/api/etikett` | Neue Aufnahme: Angaben + Fotos (base64, wie beim GartenMeister) |
| GET | `/api/etiketten?status=neu` | Liste für den PC |
| GET | `/api/etikett/{id}/foto/{n}` | Einzelnes Foto |
| PATCH | `/api/etikett/{id}` | Status setzen: `uebernommen` (mit Futtermittel-Name) oder `verworfen` |

**Ablage auf dem NAS**
```
/volume1/rationsrechner/eingang/
    etiketten.json                 Katalog aller Aufnahmen mit Status
    2026-12-19_a1b2c3/
        meta.json                  Angaben aus der PWA
        1_vorderseite.jpg
        2_analyse.jpg
        3_zusatzstoffe.jpg
```
Aufnahmen mit Status „übernommen“ oder „verworfen“ werden nach 30 Tagen gelöscht. Dann sind
die Fotos längst am PC.

**Absicherung:** Zugriff nur aus dem Heimnetz und über Tailscale, keine Portfreigabe ins Internet.
Dazu ein einfacher Zugangsschlüssel im Header, den die PWA einmalig speichert. Auf dem NAS liegen
nur Etikettenfotos, keine Kunden- oder Pferdedaten.

## 3. Rationsrechner am PC: „Etiketten-Eingang“

Neue Ansicht in der Sidebar, `views/etiketten_view.py`:

1. **Abholen** lädt die neuen Aufnahmen vom NAS. Ist das NAS nicht erreichbar, kommt nur ein Hinweis,
   die App läuft normal weiter.
2. Liste links, Fotos rechts (zoombar). Daneben das bekannte Futtermittel-Formular mit der Auswahl
   **„Nährwerte je kg FM (Etikett)“** als Voreinstellung. Die Umrechnung auf TS gibt es schon.
3. Abgleich mit dem Bestand: Wenn Name oder EAN schon vorhanden sind, bietet die App „bestehendes
   Futtermittel aktualisieren“ statt „neu anlegen“ an. Wichtig bei Rezepturänderungen der Hersteller.
4. **Übernehmen** speichert das Futtermittel, kopiert die Fotos nach
   `%APPDATA%\Rationsrechner\etiketten\` und meldet dem NAS „übernommen“.

**Datenbank-Erweiterung** (über eine Migration, wie bisher)
- Neue Tabelle `futtermittel_bilder`: `id`, `futtermittel_id`, `pfad`, `rolle`, `eingang_id`, `aufgenommen_am`
- Neue Spalte `futtermittel.ean` (optional)
- Im Futtermittel-Dialog ein Reiter „Etikett“, der die gespeicherten Fotos zeigt

## 4. Texterkennung: Werte automatisch vorbefüllen

**Befund 19.12.2026:** Der vorhandene OCR-Import (`ocr_import.py`, EasyOCR) funktioniert in der EXE
nicht. EasyOCR und OpenCV sind nur in der `.venv` installiert, nicht im Python, mit dem gebaut wird.
PyInstaller meldet „missing module easyocr / cv2“. Im Code wird der Fehler abgefangen.

**Entscheidung 19.12.2026:** kostenfrei und lokal, also keine Cloud- oder KI-Dienste. Die Erkennung
läuft am PC, weder am Handy noch auf dem NAS (die DS124 ist dafür zu schwach).

| Kandidat | Stärken | Schwächen |
|---|---|---|
| **EasyOCR** (ist schon eingebaut) | Deutsch, robust bei schräg fotografierten Etiketten, Code und Parser vorhanden | Braucht PyTorch: EXE wird mehrere hundert MB groß. Eine Onefile-EXE entpackt das bei *jedem* Start, die App startet also deutlich langsamer |
| **Tesseract** (+ pytesseract) | Klein (ca. 50–80 MB inkl. deutschem Sprachpaket), schnell, sehr gut bei sauberem Druck | Empfindlich bei Falten, Glanzfolie, gewölbten Säcken. Braucht gute Vorverarbeitung (die gibt es schon: CLAHE, Schärfen) |
| **RapidOCR** (PaddleOCR-Modelle über ONNX Runtime) | Gute Erkennung ohne PyTorch, deutlich kleiner als EasyOCR | Deutsch und Umlaute müssen mit dem Latein-Modell geprüft werden, weniger verbreitet |

**Vorgehen:**
- Stufe 1 und 2 laufen ohne automatische Erkennung, die Werte werden vom Foto abgetippt. Dabei
  entstehen ganz nebenbei echte Testfotos.
- Stufe 3 beginnt mit einem **Vergleichstest**. 10–15 echte Etiketten (Heu-Analyse, Müsli,
  Mineralfutter, Öl) laufen durch alle drei Kandidaten. Gemessen wird, wie viele Nährwerte der
  vorhandene Parser `extrahiere_naehrwerte()` richtig zuordnet. Der Parser bleibt gleich, nur die
  Funktion `ocr_text_aus_bild()` wird austauschbar.
- Die Texterkennung wird als **eigenes Zusatzprogramm** gebaut (`RationsrechnerOCR.exe`, wird nur
  bei Bedarf gestartet). So bleibt die Haupt-EXE klein und startet schnell, egal welcher Kandidat
  gewinnt.
- Erkannte Werte sind immer nur ein **Vorschlag**: Erkannte Felder werden markiert, gespeichert wird
  erst nach Prüfung. Das entspricht der Designphilosophie „Transparenz statt Pseudopräzision“.
- Bis dahin den bestehenden OCR-Knopf in der EXE ausblenden oder mit einem Hinweis versehen
  (derzeit passiert beim Klick nichts Sinnvolles).

## 5. Ausbaustufen

| Stufe | Inhalt | Ergebnis |
|---|---|---|
| 1 | NAS-Eingang (Port 3004) + PWA: fotografieren, Warteschlange, senden. Am PC: Eingang abholen, Fotos neben dem Formular, übernehmen | Etiketten kommen ohne Kabel und Mail vom Handy in den Rechner |
| 2 | Fotos dauerhaft am Futtermittel (Tabelle `futtermittel_bilder`), Reiter „Etikett“, EAN-Abgleich mit Bestand | Beleg für jeden Wert, Rezepturänderungen erkennbar |
| 3 | Vergleichstest EasyOCR / Tesseract / RapidOCR mit echten Etiketten, Sieger als `RationsrechnerOCR.exe`, Vorbefüllung des Formulars | Weniger Abtippen, Haupt-EXE bleibt schlank |
| 4 | HTTPS über Tailscale → volle Offline-PWA; Strichcode-Scanner in der PWA | Funktioniert auch ohne Netz in der Futterkammer |
| später | Mit Phase 4.1 (PostgreSQL auf dem NAS) kann der PC-Schritt entfallen, wenn mehrere PCs auf eine DB zugreifen | – |

## Entscheidungen (19.12.2026)

1. **Texterkennung:** kostenfrei und lokal (EasyOCR oder eine andere freie Lösung), Auswahl per
   Vergleichstest in Stufe 3.
2. **Server:** eigener `server-rationsrechner.js` auf Port 3004, getrennt vom GartenMeister.
3. **HTTPS:** zunächst wie beim GartenMeister über `http://`. Tailscale-HTTPS kommt in Stufe 4,
   möglichst gemeinsam für beide Apps.

Noch offen: Die Etikettenfotos am PC sollen ins selbe Backup wie die Arbeits-DB (siehe Roadmap 2.5).
