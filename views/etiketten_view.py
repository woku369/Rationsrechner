"""Etiketten-Eingang: Fotos vom Handy (über das NAS) abholen und als Futtermittel übernehmen."""

from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QSplitter, QGraphicsView, QGraphicsScene, QDialog,
    QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox, QInputDialog,
    QListView, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QIcon, QPainter

import database
import etiketten_eingang as eingang
from views.futtermittel_view import FuttermittelDialog, KATEGORIEN

KATEGORIE_NAMEN = {"Ergaenzungsfutter": "Ergänzungsfutter", "Rohstoff": "Rohstoff / Öl"}


def _datum(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone().strftime("%d.%m.%Y %H:%M")
    except (ValueError, AttributeError):
        return ""


class _Hintergrund(QThread):
    """Führt einen NAS-Zugriff aus, ohne die Oberfläche zu blockieren."""
    fertig = pyqtSignal(object)
    fehler = pyqtSignal(str)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self._fn, self._args, self._kwargs = fn, args, kwargs

    def run(self):
        try:
            self.fertig.emit(self._fn(*self._args, **self._kwargs))
        except eingang.NasFehler as e:
            self.fehler.emit(str(e))
        except Exception as e:  # unerwartet: trotzdem nicht die App abstürzen lassen
            self.fehler.emit(f"{type(e).__name__}: {e}")


class VerbindungDialog(QDialog):
    """NAS-Adresse und Zugangsschlüssel des Etiketten-Eingangs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Verbindung zum NAS-Eingang")
        self.setMinimumWidth(520)
        e = eingang.lade_einstellungen()

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.url_edit = QLineEdit(e["url"])
        self.url_edit.setPlaceholderText(eingang.STANDARD_URL)
        self.key_edit = QLineEdit(e["key"])
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("leer, wenn am NAS kein API_KEY gesetzt ist")
        form.addRow("NAS-Adresse:", self.url_edit)
        form.addRow("Zugangsschlüssel:", self.key_edit)
        layout.addLayout(form)

        hinweis = QLabel(
            "Über Tailscale (zu Hause und unterwegs): http://100.121.103.107:3007 · "
            "nur im WLAN: http://192.168.0.9:3007 (Adresse kann sich ändern)")
        hinweis.setObjectName("info_label")
        hinweis.setWordWrap(True)
        layout.addWidget(hinweis)

        test_zeile = QHBoxLayout()
        test_btn = QPushButton("Verbindung testen")
        test_btn.setObjectName("secondary_btn")
        test_btn.clicked.connect(self._testen)
        test_zeile.addWidget(test_btn)
        self.test_label = QLabel("")
        self.test_label.setWordWrap(True)
        test_zeile.addWidget(self.test_label, 1)
        layout.addLayout(test_zeile)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._speichern)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _werte(self) -> dict:
        return {"url": self.url_edit.text().strip().rstrip("/") or eingang.STANDARD_URL,
                "key": self.key_edit.text().strip()}

    def _testen(self):
        self.test_label.setText("⏳ prüfe …")
        self.test_label.setStyleSheet("")
        self._thread = _Hintergrund(eingang.pruefe_verbindung, self._werte())
        self._thread.fertig.connect(self._test_ok)
        self._thread.fehler.connect(self._test_fehler)
        self._thread.start()

    def _test_ok(self, health: dict):
        self.test_label.setText(f"✓ Verbunden · {health.get('neu', 0)} neue Aufnahme(n) auf dem NAS")
        self.test_label.setStyleSheet("color: green;")

    def _test_fehler(self, text: str):
        self.test_label.setText(f"✗ {text}")
        self.test_label.setStyleSheet("color: red;")

    def _speichern(self):
        w = self._werte()
        eingang.speichere_einstellungen(w["url"], w["key"])
        self.accept()


class FotoAnsicht(QGraphicsView):
    """Foto mit Mausrad-Zoom, Ziehen zum Verschieben und Drehen."""

    def __init__(self):
        super().__init__()
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self._item = None
        self._einpassen = True
        self._drehung = 0
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setMinimumSize(300, 300)
        self.setStyleSheet("background: #2b2b2b; border: 1px solid #DDD; border-radius: 4px;")

    def zeige(self, pfad: str | None):
        self._scene.clear()
        self._item = None
        self._drehung = 0
        if pfad:
            pix = QPixmap(pfad)
            if not pix.isNull():
                self._item = self._scene.addPixmap(pix)
                self._item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
                self._item.setTransformOriginPoint(self._item.boundingRect().center())
        self.einpassen()

    def einpassen(self):
        self._einpassen = True
        self.resetTransform()
        if self._item:
            self._scene.setSceneRect(self._item.sceneBoundingRect())
            self.fitInView(self._item, Qt.AspectRatioMode.KeepAspectRatio)

    def originalgroesse(self):
        self._einpassen = False
        self.resetTransform()

    def zoom(self, faktor: float):
        self._einpassen = False
        self.scale(faktor, faktor)

    def drehen(self):
        if not self._item:
            return
        self._drehung = (self._drehung + 90) % 360
        self._item.setRotation(self._drehung)
        self.einpassen()

    def wheelEvent(self, event):
        self.zoom(1.25 if event.angleDelta().y() > 0 else 0.8)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._einpassen:
            self.einpassen()


class EtikettenView(QWidget):
    def __init__(self):
        super().__init__()
        self._eintraege = []
        self._aktuell = None
        self._thread = None
        self._dialog = None
        self._setup_ui()
        self._lade_lokal()

    # ------------------------------------------------------------------
    # Oberfläche
    # ------------------------------------------------------------------
    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(12)

        titel = QLabel("Etiketten-Eingang")
        titel.setObjectName("section_title")
        main_layout.addWidget(titel)

        self.link_label = QLabel()
        self.link_label.setObjectName("info_label")
        self.link_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.link_label.setWordWrap(True)
        main_layout.addWidget(self.link_label)

        leiste = QHBoxLayout()
        self.abholen_btn = QPushButton("⟳ Vom NAS abholen")
        self.abholen_btn.clicked.connect(self.abholen)
        leiste.addWidget(self.abholen_btn)
        verb_btn = QPushButton("Verbindung …")
        verb_btn.setObjectName("secondary_btn")
        verb_btn.clicked.connect(self._verbindung)
        leiste.addWidget(verb_btn)
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        leiste.addWidget(self.status_label, 1)
        main_layout.addLayout(leiste)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Links: Liste der Aufnahmen
        self.liste = QListWidget()
        self.liste.setMinimumWidth(240)
        self.liste.setIconSize(QSize(48, 64))
        self.liste.setSpacing(2)
        self.liste.setWordWrap(True)
        self.liste.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.liste.currentRowChanged.connect(self._auswahl)
        splitter.addWidget(self.liste)

        # Rechts: Angaben, Fotostreifen, Foto, Aktionen
        rechts = QWidget()
        r = QVBoxLayout(rechts)
        r.setContentsMargins(10, 0, 0, 0)
        r.setSpacing(8)

        self.angaben_label = QLabel("")
        self.angaben_label.setWordWrap(True)
        self.angaben_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        r.addWidget(self.angaben_label)

        self.streifen = QListWidget()
        self.streifen.setViewMode(QListView.ViewMode.IconMode)
        self.streifen.setFlow(QListView.Flow.LeftToRight)
        self.streifen.setWrapping(False)
        self.streifen.setIconSize(QSize(72, 96))
        self.streifen.setGridSize(QSize(170, 132))
        self.streifen.setWordWrap(True)
        self.streifen.setFixedHeight(150)
        self.streifen.setMovement(QListView.Movement.Static)
        self.streifen.currentRowChanged.connect(self._foto_wahl)
        r.addWidget(self.streifen)

        zoom = QHBoxLayout()
        for text, tip, fn in (
            ("Einpassen", "Ganzes Foto zeigen", lambda: self.foto.einpassen()),
            ("100 %", "Originalgröße", lambda: self.foto.originalgroesse()),
            ("+", "Vergrößern (auch Mausrad)", lambda: self.foto.zoom(1.25)),
            ("−", "Verkleinern", lambda: self.foto.zoom(0.8)),
            ("↻ Drehen", "Um 90° drehen", lambda: self.foto.drehen()),
        ):
            b = QPushButton(text)
            b.setObjectName("secondary_btn")
            b.setToolTip(tip)
            b.clicked.connect(fn)
            zoom.addWidget(b)
        zoom.addStretch()
        r.addLayout(zoom)

        self.foto = FotoAnsicht()
        r.addWidget(self.foto, 1)

        trenn = QFrame()
        trenn.setFrameShape(QFrame.Shape.HLine)
        r.addWidget(trenn)

        aktionen = QHBoxLayout()
        self.neu_btn = QPushButton("+ Als neues Futtermittel anlegen …")
        self.neu_btn.setToolTip("Öffnet das Futtermittel-Formular neben den Fotos. "
                                "Nährwerte vom Etikett (je kg FM) eintippen.")
        self.neu_btn.clicked.connect(self._als_neu)
        self.update_btn = QPushButton("Bestehendes aktualisieren …")
        self.update_btn.setObjectName("secondary_btn")
        self.update_btn.setToolTip("Für neue Rezepturen eines Futtermittels, das schon in der Datenbank ist")
        self.update_btn.clicked.connect(self._bestehendes)
        self.verwerfen_btn = QPushButton("Verwerfen")
        self.verwerfen_btn.setObjectName("danger_btn")
        self.verwerfen_btn.clicked.connect(self._verwerfen)
        aktionen.addWidget(self.neu_btn)
        aktionen.addWidget(self.update_btn)
        aktionen.addStretch()
        aktionen.addWidget(self.verwerfen_btn)
        r.addLayout(aktionen)

        splitter.addWidget(rechts)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([300, 900])
        main_layout.addWidget(splitter, 1)

        self._link_aktualisieren()

    def _link_aktualisieren(self):
        self.link_label.setText(
            "Am Handy fotografieren: " + eingang.handy_link() +
            "  ·  Die Fotos kommen über das NAS hierher. Übernommene Fotos bleiben am PC als Beleg.")

    def showEvent(self, event):
        super().showEvent(event)
        # Beim Öffnen der Ansicht still im Hintergrund nachsehen
        if self._thread is None and self._dialog is None:
            self.abholen()

    # ------------------------------------------------------------------
    # Daten
    # ------------------------------------------------------------------
    def _lade_lokal(self, auswahl_id: str = None):
        self._eintraege = eingang.lokale_eingaenge("neu")
        self.liste.blockSignals(True)
        self.liste.clear()
        zeile = 0
        for i, e in enumerate(self._eintraege):
            name = e.get("produktname") or "(ohne Namen)"
            teile = [e.get("hersteller"), _datum(e.get("aufgenommen")),
                     f"{len(e['fotos'])} Foto(s)"]
            item = QListWidgetItem(name + "\n" + " · ".join(t for t in teile if t))
            if e["fotos"]:
                item.setIcon(QIcon(QPixmap(e["fotos"][0]["pfad"]).scaled(
                    96, 128, Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)))
            if e.get("notiz"):
                item.setToolTip(e["notiz"])
            self.liste.addItem(item)
            if e["id"] == auswahl_id:
                zeile = i
        self.liste.blockSignals(False)
        if self._eintraege:
            self.liste.setCurrentRow(zeile)
            self._auswahl(zeile)
        else:
            self._auswahl(-1)

        offen = len(eingang.offene_meldungen())
        if offen:
            self._status(f"{offen} Meldung(en) ans NAS noch offen – werden beim nächsten Abholen nachgereicht.", "orange")

    def _auswahl(self, zeile: int):
        self._aktuell = self._eintraege[zeile] if 0 <= zeile < len(self._eintraege) else None
        e = self._aktuell
        for b in (self.neu_btn, self.update_btn, self.verwerfen_btn):
            b.setEnabled(e is not None and self._dialog is None)
        self.streifen.blockSignals(True)
        self.streifen.clear()
        self.streifen.blockSignals(False)
        if e is None:
            self.angaben_label.setText(
                "<b>Keine neuen Etiketten.</b> Am Handy die Seite "
                f"{eingang.handy_link()} öffnen, Etikett fotografieren und senden.")
            self.foto.zeige(None)
            return

        kat = KATEGORIE_NAMEN.get(e.get("kategorie"), e.get("kategorie") or "–")
        zeilen = [
            f"<b style='font-size:14px'>{_esc(e.get('produktname') or '(ohne Namen)')}</b>",
            f"Hersteller: {_esc(e.get('hersteller') or '–')} · Kategorie: {_esc(kat)}"
            f" · EAN: {_esc(e.get('ean') or '–')} · aufgenommen {_datum(e.get('aufgenommen'))}",
        ]
        if e.get("notiz"):
            zeilen.append(f"Notiz: <i>{_esc(e['notiz'])}</i>")
        self.angaben_label.setText("<br>".join(zeilen))

        self.streifen.blockSignals(True)
        for f in e["fotos"]:
            pix = QPixmap(f["pfad"]).scaled(144, 192, Qt.AspectRatioMode.KeepAspectRatio,
                                            Qt.TransformationMode.SmoothTransformation)
            item = QListWidgetItem(QIcon(pix), eingang.ROLLEN.get(f["rolle"], f["rolle"]))
            item.setToolTip(f["pfad"])
            self.streifen.addItem(item)
        self.streifen.blockSignals(False)
        # Analytische Bestandteile zuerst zeigen: dort stehen die Nährwerte
        start = next((i for i, f in enumerate(e["fotos"]) if f["rolle"] == "analyse"), 0)
        self.streifen.setCurrentRow(start)
        self._foto_wahl(start)

    def _foto_wahl(self, zeile: int):
        e = self._aktuell
        if e and 0 <= zeile < len(e["fotos"]):
            self.foto.zeige(e["fotos"][zeile]["pfad"])

    def _status(self, text: str, farbe: str = ""):
        self.status_label.setText(text)
        self.status_label.setStyleSheet(f"color: {farbe};" if farbe else "")

    # ------------------------------------------------------------------
    # NAS
    # ------------------------------------------------------------------
    def abholen(self):
        if self._thread is not None:
            return
        self.abholen_btn.setEnabled(False)
        self._status("⏳ Frage NAS …")
        self._thread = _Hintergrund(eingang.abholen)
        self._thread.fertig.connect(self._abgeholt)
        self._thread.fehler.connect(self._abhol_fehler)
        self._thread.finished.connect(self._thread_fertig)
        self._thread.start()

    def _thread_fertig(self):
        self._thread = None
        self.abholen_btn.setEnabled(True)

    def _abgeholt(self, ergebnis: dict):
        auswahl = self._aktuell["id"] if self._aktuell else None
        self._lade_lokal(auswahl)
        teile = []
        if ergebnis["neu"]:
            teile.append(f"{ergebnis['neu']} neue Aufnahme(n) abgeholt")
        if ergebnis["gemeldet"]:
            teile.append(f"{ergebnis['gemeldet']} offene Meldung(en) nachgereicht")
        jetzt = datetime.now().strftime("%H:%M")
        self._status(("✓ " + ", ".join(teile) if teile else "✓ Nichts Neues auf dem NAS") + f" ({jetzt})", "green")

    def _abhol_fehler(self, text: str):
        self._status(f"✗ {text} Bereits abgeholte Aufnahmen sind weiter bearbeitbar.", "red")

    def _verbindung(self):
        if VerbindungDialog(self).exec():
            self._link_aktualisieren()
            self.abholen()

    # ------------------------------------------------------------------
    # Übernehmen / Verwerfen
    # ------------------------------------------------------------------
    def _quelle(self, e: dict) -> str:
        teile = ["Etikett-Foto " + (_datum(e.get("aufgenommen"))[:10] or "")]
        if e.get("ean"):
            teile.append("EAN " + e["ean"])
        return ", ".join(t.strip() for t in teile if t.strip())

    def _als_neu(self):
        e = self._aktuell
        if not e:
            return
        vorlage = {
            "name": e.get("produktname") or "",
            "hersteller": e.get("hersteller") or "",
            "quelle": self._quelle(e),
        }
        if e.get("kategorie") in KATEGORIEN:
            vorlage["kategorie"] = e["kategorie"]
        dialog = FuttermittelDialog(futtermittel=vorlage, parent=self)
        dialog.setWindowTitle("Neues Futtermittel aus Etikett")
        self._dialog_oeffnen(dialog, e)

    def _bestehendes(self):
        e = self._aktuell
        if not e:
            return
        alle = [f for f in database.alle_futtermittel() if f.get("kategorie") != "Mischfutter"]
        if not alle:
            return
        namen = [f"{f['name']}  ({f.get('hersteller') or 'ohne Hersteller'})" for f in alle]
        # Vorschlag: gleicher oder ähnlicher Name
        such = (e.get("produktname") or "").lower()
        start = next((i for i, f in enumerate(alle) if such and f["name"].lower() == such), None)
        if start is None:
            start = next((i for i, f in enumerate(alle) if such and (such in f["name"].lower() or f["name"].lower() in such)), 0)
        wahl, ok = QInputDialog.getItem(
            self, "Bestehendes Futtermittel aktualisieren",
            "Welches Futtermittel bekommt die Werte von diesem Etikett?", namen, start, False)
        if not ok:
            return
        fm = alle[namen.index(wahl)]
        fm["quelle"] = " | ".join(q for q in (fm.get("quelle"), self._quelle(e)) if q)
        dialog = FuttermittelDialog(futtermittel=fm, parent=self, werte_je_fm=True)
        dialog.setWindowTitle(f"{fm['name']} aus Etikett aktualisieren (Werte je kg FM)")
        self._dialog_oeffnen(dialog, e)

    def _dialog_oeffnen(self, dialog: FuttermittelDialog, e: dict):
        """Formular nicht-modal öffnen, damit die Fotos zoombar bleiben."""
        self._dialog = dialog
        self.liste.setEnabled(False)
        for b in (self.abholen_btn, self.neu_btn, self.update_btn, self.verwerfen_btn):
            b.setEnabled(False)
        dialog.setWindowModality(Qt.WindowModality.NonModal)
        dialog.finished.connect(lambda ergebnis: self._dialog_zu(ergebnis, e, dialog))
        # Rechts neben die Fotos stellen
        fenster = self.window().frameGeometry()
        dialog.adjustSize()
        dialog.move(max(fenster.left(), fenster.right() - dialog.width() - 20), fenster.top() + 60)
        dialog.show()

    def _dialog_zu(self, ergebnis: int, e: dict, dialog: FuttermittelDialog):
        self._dialog = None
        self.liste.setEnabled(True)
        self.abholen_btn.setEnabled(self._thread is None)
        if ergebnis == QDialog.DialogCode.Accepted and dialog.gespeicherte_id:
            self._uebernommen(e, dialog)
            self._lade_lokal()
        else:
            self._auswahl(self.liste.currentRow())

    def _uebernommen(self, e: dict, dialog: FuttermittelDialog):
        name = dialog.name_edit.text().strip()
        gemeldet = eingang.erledige(e["id"], "uebernommen", name, dialog.gespeicherte_id)
        if gemeldet:
            self._status(f"✓ „{name}“ gespeichert, Aufnahme als übernommen gemeldet.", "green")
        else:
            self._status(f"✓ „{name}“ gespeichert. NAS nicht erreichbar – Meldung wird nachgereicht.", "orange")

    def _verwerfen(self):
        e = self._aktuell
        if not e:
            return
        antwort = QMessageBox.question(
            self, "Aufnahme verwerfen",
            f"Aufnahme „{e.get('produktname') or '(ohne Namen)'}“ verwerfen?\n\n"
            "Die Fotos werden am PC gelöscht und am Handy als verworfen angezeigt.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if antwort != QMessageBox.StandardButton.Yes:
            return
        gemeldet = eingang.erledige(e["id"], "verworfen")
        self._status("✓ Verworfen." if gemeldet else
                     "✓ Verworfen. NAS nicht erreichbar – Meldung wird nachgereicht.",
                     "green" if gemeldet else "orange")
        self._lade_lokal()


def _esc(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
