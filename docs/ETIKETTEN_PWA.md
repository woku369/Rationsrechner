# Etiketten-Erfassung per Handy (PWA für Android) — Lösungsskizze

Stand 19.12.2026 · Status: **Stufe 1 programmiert und getestet, Inbetriebnahme auf dem NAS offen** · Roadmap: Phase 3.5

| Teil | Datei |
|---|---|
| NAS-Server | `nas/server-rationsrechner.js`, `nas/package.json` |
| Handy-PWA | `nas/public/etiketten/` (index.html, sw.js, manifest.json, Icons) |
| PC | `etiketten_eingang.py` (NAS-Zugriff, lokale Ablage), `views/etiketten_view.py` (Ansicht) |
| Tests | `tests/test_etiketten_eingang.py` |

## Ziel

Im Stall oder in der Futterkammer Etiketten von Futtersäcken, Mineral- und Zusatzfutter mit dem
Android-Handy fotografieren. Die Fotos landen im Rationsrechner am PC. Dort werden die Nährwerte
übernommen und das Futtermittel angelegt oder aktualisiert. Die Fotos bleiben am Futtermittel
gespeichert, als Beleg für die eingetragenen Werte.

## Prinzip: wie die Beet-PWA vom GartenMeister

```
Handy (PWA)  ──Fotos + Angaben──▶  NAS: Etiketten-Eingang (Port 3007)  ◀──holt ab── Rationsrechner (PC)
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
  Verbindung besteht. In der Futterkammer gibt es oft kein WLAN. Auch der halbfertige Entwurf liegt
  in IndexedDB: Beendet Android den Browser, während die Kamera offen ist, gehen die Fotos davor
  nicht verloren.
- Nach erfolgreichem Senden behält das Handy nur ein kleines Vorschaubild. Die großen Fotos liegen
  dann auf dem NAS.
- Die App ist eine einzelne HTML-Datei ohne Build-Schritt, so wie `beete/index.html` beim GartenMeister.
- Wie die Beet-PWA spricht sie immer den Server an, von dem sie geladen wurde. Eine NAS-Adresse muss
  man am Handy nicht einstellen, WLAN- und Tailscale-Adresse funktionieren gleichermaßen. Gespeichert
  wird nur der Zugangsschlüssel (`localStorage` `rr_api_key`) und die Liste der bisherigen
  Hersteller (`rr_hersteller`).

**HTTPS ist die eigentliche Hürde.** Wie in `TABLET_PWA.md` vom GartenMeister beschrieben,
registriert Chrome den Service Worker über `http://<IP>:Port` nicht. Ohne HTTPS:
- funktionieren Fotos, Warteschlange und Senden,
- lässt sich die App aber nicht ohne Netz *öffnen*. Die Seite muss einmal geladen sein.
- „Zum Startbildschirm hinzufügen“ legt dann nur eine Verknüpfung an, keine echte App.

Das gilt genauso für die Beet-PWA vom GartenMeister. Sie läuft derzeit auch über `http://` und
funktioniert im Alltag. Für Stufe 1 reicht dieser Stand also.

Die Vorlage `pwa-nas-tailscale` sagt dazu „HTTPS nicht nötig bei Tailscale“. Das widerspricht
`TABLET_PWA.md` vom GartenMeister. Chrome behandelt nur `https://` und `localhost` als sicher,
eine Tailscale-IP über `http://` nicht. Ob der Service Worker auf dem Poco X7 Pro trotzdem läuft,
zeigt ein kurzer Test unter `chrome://serviceworker-internals`.

Lösungswege für später, alle Meister-Apps (NasMeister, GartenMeister, Rationsrechner) profitieren:
- **Tailscale-HTTPS** (`tailscale serve` bzw. `tailscale cert`): ein gültiges Zertifikat für
  `<nas-name>.<tailnet>.ts.net`. Die saubere Lösung.
- **Schnelle Abhilfe nur fürs eigene Handy:** In Chrome unter
  `chrome://flags/#unsafely-treat-insecure-origin-as-secure` die NAS-Adressen mit Port eintragen.
  Dann behandelt Chrome sie als sicher.

## 2. Etiketten-Eingang auf dem NAS

Ein eigener kleiner Server `server-rationsrechner.js`. Er folgt den bestehenden Vorlagen:
- **Vorlage `pwa-nas-tailscale`** (`Desktop\copilot skills\pwa-nas-tailscale\SKILL.md`):
  Node-HTTP-Server, `safePath()` gegen Path-Traversal, `safeWriteJson()` mit Datenverlust-Schutz
  und Backup (hier: atomar geschrieben, die letzten 30 Backups bleiben), Base64-Upload.
  **Abweichung:** ohne `sharp`, also ganz ohne Fremdpakete. Die Fotos verkleinert schon das Handy,
  Vorschaubilder erzeugen Handy und PC selbst. Damit entfällt `npm install` auf dem NAS, laut
  Vorlage ein bekannter Stolperstein.
- **NasMeister** (`Desktop\NasMeister`): Der Server läuft als PM2-Prozess und wird im NasMeister
  überwacht und neu gestartet. Er braucht dafür `/api/health` mit HTTP 200. Der Zugangsschlüssel
  wird wie bei NasMeister und Zeiterfassung über die Umgebungsvariable `API_KEY` gesetzt und im
  Header `x-api-key` geprüft. Die PWA fragt beim ersten 401 danach und speichert ihn.

| Einstellung | Wert |
|---|---|
| Port | **3007** (3004 aus der Vorlage ist schon von der HufMacherin belegt, geprüft 20.12.2026; belegt sind 3000, 3002, 3003, 3004, 3005, 3006, 4000) |
| BASE_PATH | `/volume1/Gurktaler/rationsrechner` (Freigabe `\\DS124-RockingK\Gurktaler\rationsrechner`) |
| Code auf dem NAS | `/volume1/Gurktaler/rationsrechner/nas/` — im Repo als Ordner `nas/`, wie beim GartenMeister |
| PM2-Name | `rationsrechner` (Umgebung: `APP_PORT=3007 APP_BASE=… API_KEY=…`) |
| localStorage der PWA | `rr_api_key` (Zugangsschlüssel), `rr_hersteller` (Vorschlagsliste) |
| Aufruf | Tailscale (fest, überall): `http://100.121.103.107:3007/etiketten/` · WLAN: `http://192.168.0.9:3007/etiketten/` (Adresse vom Router per DHCP, war vorher .25; für dauerhafte Nutzung im Router reservieren) |

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/etiketten/` | PWA ausliefern (index.html, sw.js, manifest.json, Icons); `/` leitet dorthin um |
| GET | `/api/health` | Erreichbarkeit prüfen, ohne Schlüssel (für NasMeister); meldet `app: "rationsrechner"` und die Zahl neuer Aufnahmen |
| POST | `/api/etikett` | Neue Aufnahme: `clientRef` (UUID vom Handy), Angaben, 1–10 Fotos als base64 mit Rolle. Wiederholter Versand mit derselben `clientRef` legt nichts doppelt an |
| GET | `/api/etiketten?status=neu` | Liste für den PC; ohne `status` alle (das Handy holt damit „übernommen/verworfen“) |
| GET | `/api/etikett/{id}/foto/{n}` | Einzelnes Foto |
| PATCH | `/api/etikett/{id}` | Status setzen: `uebernommen` (mit Futtermittel-Name), `verworfen` oder zurück auf `neu` |

Alle `/api/`-Pfade außer `/api/health` verlangen den Schlüssel im Header `x-api-key`, wenn am NAS
`API_KEY` gesetzt ist. Ohne `API_KEY` ist die API offen, der Server meldet das beim Start.

**Ablage auf dem NAS**
```
/volume1/Gurktaler/rationsrechner/
    nas/                           server-rationsrechner.js, package.json, public/etiketten/ (PWA)
    database/etiketten.json        Katalog aller Aufnahmen mit Status (über safeWriteJson)
    eingang/2026-12-19_a1b2c3/
        meta.json                  Angaben aus der PWA
        1_vorderseite.jpg
        2_analyse.jpg
        3_zusatzstoffe.jpg
    backups/                       etiketten_<Zeitstempel>.json, die letzten 30
    logs/
```
Aufnahmen mit Status „übernommen“ oder „verworfen“ werden nach 30 Tagen gelöscht. Dann sind
die Fotos längst am PC.

**Absicherung:** Zugriff nur aus dem Heimnetz und über Tailscale, keine Portfreigabe ins Internet.
Dazu der Zugangsschlüssel (`x-api-key`, siehe oben). Auf dem NAS liegen nur Etikettenfotos, keine
Kunden- oder Pferdedaten.

**Inbetriebnahme** (Fallstricke aus der Vorlage beachten)

1. **Hochladen** über die Windows-Freigabe (Laufwerk Y: = `\\100.121.103.107\Gurktaler`) oder die
   DSM File Station, nicht per PowerShell-SSH-Pipe. Die Pipe beschädigt Umlaute und Binärdateien
   wie die Icons. Ordner `Gurktaler/rationsrechner/nas` anlegen und den
   Inhalt des Repo-Ordners `nas/` hineinladen, also `server-rationsrechner.js`, `package.json` und
   den Ordner `public` (darin `etiketten/` mit 5 Dateien). Ein `npm install` ist nicht nötig.
2. **Schlüssel festlegen.** Per SSH zum Beispiel mit `openssl rand -hex 16`. Den Schlüssel im
   Passwortmanager ablegen, nicht im Repo.
3. **Probelauf** per SSH, mit Strg+C beenden:

   ```sh
   cd /volume1/Gurktaler/rationsrechner/nas
   APP_BASE=/volume1/Gurktaler/rationsrechner API_KEY='<Schlüssel>' \
     /var/packages/Node.js_v20/target/usr/local/bin/node server-rationsrechner.js
   ```

4. **Unter PM2 starten.** Nur diese eine App, die anderen laufen schon. PM2 läuft unter **root**:
   zuerst `sudo -i` (als Benutzer Wolfgang gibt es kein `pm2`), danach erst `export`, weil der
   Wechsel zu root die Variable verwirft. Jede Zeile einzeln eingeben. Der Befehl entspricht dem
   Eintrag in `pm2-setup.sh` vom NasMeister:

   ```sh
   sudo -i
   export RR_API_KEY='<Schlüssel>'
   cd /volume1/Gurktaler/rationsrechner/nas
   APP_PORT=3007 APP_BASE=/volume1/Gurktaler/rationsrechner API_KEY=$RR_API_KEY pm2 start server-rationsrechner.js --name rationsrechner --cwd /volume1/Gurktaler/rationsrechner/nas
   pm2 save
   ```

   Erledigt am 20.12.2026: `rationsrechner` läuft unter PM2 (id 6), `/api/health` antwortet über
   Tailscale und WLAN, `/api/etiketten` ohne Schlüssel gibt 401.

5. **NasMeister:** Die geänderte `config.json` (Eintrag `rationsrechner`, Port 3007) nach
   `Gurktaler/nasmeister/` hochladen. Erscheint die Kachel nicht, NasMeister neu starten
   (`pm2 restart nasmeister`).
6. **Prüfen:** `http://100.121.103.107:3007/api/health` im Browser zeigt `"status":"online"`. Danach
   wird die Ampel im NasMeister grün.
7. **Handy:** `http://100.121.103.107:3007/etiketten/` in Chrome öffnen, „Zum Startbildschirm
   hinzufügen“, ein Testetikett senden und beim ersten Senden den Schlüssel eingeben.
8. **PC:** Rationsrechner → „Etiketten-Eingang“ → „Verbindung …“: Adresse und Schlüssel eintragen,
   „Verbindung testen“.

**Updates:** geänderte Dateien hochladen, dann `pm2 restart rationsrechner`. Das Handy holt die
neue Seite beim nächsten Öffnen, denn HTML und JS werden mit `no-cache` ausgeliefert.

## 3. Rationsrechner am PC: „Etiketten-Eingang“

Neue Ansicht in der Sidebar, `views/etiketten_view.py`. Die Logik ohne Oberfläche steckt in
`etiketten_eingang.py`.

1. **Abholen** passiert beim Öffnen der Ansicht automatisch im Hintergrund oder per Knopf. Ist das
   NAS nicht erreichbar, erscheint nur ein Hinweis, die App läuft normal weiter. Die Fotos landen
   unter `etiketten\eingang\<id>\` neben der Datenbank, in der EXE also unter
   `%APPDATA%\Rationsrechner\etiketten\`. Damit lassen sie sich auch ohne NAS bearbeiten. Adresse
   und Schlüssel stehen in `etiketten\nas.json`.
2. Liste links, Fotos rechts, mit Zoom über das Mausrad, Verschieben und Drehen. Zuerst erscheint
   das Foto „Analytische Bestandteile“.
3. **Als neues Futtermittel anlegen** öffnet das bekannte Futtermittel-Formular *nicht-modal*
   neben den Fotos. Die Fotos bleiben also zoombar, während man tippt. Name, Hersteller, Kategorie
   und Datenquelle (`Etikett-Foto 19.12.2026, EAN …`) sind vorbefüllt, **„je kg FM (Etikett)“** ist
   voreingestellt.
4. **Bestehendes aktualisieren** schlägt ein Futtermittel mit passendem Namen vor. Die gespeicherten
   TS-Werte werden für die Eingabe auf FM umgerechnet, damit beim Speichern alle Felder einheitlich
   zurück auf TS gehen. Ohne diese Umrechnung würden unveränderte Felder doppelt umgerechnet.
   Wichtig bei Rezepturänderungen der Hersteller.
5. Nach dem Speichern meldet der PC dem NAS „übernommen“ mit dem Futtermittel-Namen. Das sieht man
   dann am Handy. Die Fotos bleiben samt `futtermittel_id` in `meta.json` als Beleg am PC.
   **Verwerfen** löscht die Fotos am PC. Erreicht eine Meldung das NAS nicht, wird sie beim
   nächsten Abholen nachgereicht.

**Datenbank-Erweiterung (Stufe 2)** über eine Migration, wie bisher. Die Belegfotos aus Stufe 1
werden dabei anhand von `futtermittel_id` übernommen.
- Neue Tabelle `futtermittel_bilder`: `id`, `futtermittel_id`, `pfad`, `rolle`, `eingang_id`, `aufgenommen_am`
- Neue Spalte `futtermittel.ean` (optional)
- Im Futtermittel-Dialog ein Reiter „Etikett“, der die gespeicherten Fotos zeigt
- Abgleich mit dem Bestand über die EAN: „bestehendes Futtermittel aktualisieren“ wird vorgeschlagen,
  statt doppelt anzulegen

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
| 1 ✅ Code | NAS-Eingang (Port 3007) + PWA: fotografieren, Warteschlange, senden. Am PC: Eingang abholen, Fotos neben dem Formular, übernehmen. Offen: Inbetriebnahme auf dem NAS | Etiketten kommen ohne Kabel und Mail vom Handy in den Rechner |
| 2 | Fotos dauerhaft am Futtermittel (Tabelle `futtermittel_bilder`), Reiter „Etikett“, EAN-Abgleich mit Bestand | Beleg für jeden Wert, Rezepturänderungen erkennbar |
| 3 | Vergleichstest EasyOCR / Tesseract / RapidOCR mit echten Etiketten, Sieger als `RationsrechnerOCR.exe`, Vorbefüllung des Formulars | Weniger Abtippen, Haupt-EXE bleibt schlank |
| 4 | HTTPS über Tailscale → volle Offline-PWA; Strichcode-Scanner in der PWA | Funktioniert auch ohne Netz in der Futterkammer |
| später | Mit Phase 4.1 (PostgreSQL auf dem NAS) kann der PC-Schritt entfallen, wenn mehrere PCs auf eine DB zugreifen | – |

## Entscheidungen (19.12.2026)

1. **Texterkennung:** kostenfrei und lokal (EasyOCR oder eine andere freie Lösung), Auswahl per
   Vergleichstest in Stufe 3.
2. **Server:** eigener `server-rationsrechner.js` auf Port 3007, getrennt vom GartenMeister.
3. **HTTPS:** zunächst wie beim GartenMeister über `http://`. Tailscale-HTTPS kommt in Stufe 4,
   möglichst gemeinsam für beide Apps.

Noch offen: Die Etikettenfotos am PC sollen ins selbe Backup wie die Arbeits-DB (siehe Roadmap 2.5).
