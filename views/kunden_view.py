"""Kunden & Pferde Verwaltung."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QDialog, QFormLayout,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QGroupBox, QDialogButtonBox, QSplitter, QMessageBox,
    QTextEdit, QScrollArea
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import database
from validierung import validiere_pferd


WEIDE_TYPEN = ["Kein_Weidegang", "Paddock", "Weidegang"]
WEIDE_LABEL = {
    "Kein_Weidegang": "Kein Weidegang",
    "Paddock":        "Paddock (ohne Bewuchs)",
    "Weidegang":      "Weidegang (Bewuchs)",
}


DIAGNOSEN_LISTE = ["EMS", "Cushing", "PSSM1", "PSSM2_MIM",
                   "Hufrehe", "COPD"]

# Anzeigenamen für Diagnose-Checkboxen (DB-Key → Label)
DIAGNOSEN_LABELS = {
    "PSSM2_MIM": "PSSM2 / Myopathie (Verdacht)",
}
DIAGNOSEN_TOOLTIPS = {
    "PSSM2_MIM": (
        "Umfasst: klinischen Verdacht auf Muskelerkrankung, PSSM2 nach "
        "Histopathologie, MFM/MIM-Diagnose.\n"
        "PSSM2-Gentests (P-Varianten) gelten wissenschaftlich als nicht valide "
        "(EVJ 2020/2022).\nDiagnosesicherheit liegt beim Tierarzt."
    ),
}


# Format: (Anzeigename, wählbar)
# Nicht-wählbare Einträge werden als Gruppenüberschrift (deaktiviert) dargestellt
_RASSEN_GRUPPEN = [
    ("─── Warmblut ───────────────────", False),
    ("Warmblut (allgemein)",  True),
    ("Hannoveraner",          True),
    ("Holsteiner",            True),
    ("Westfale",              True),
    ("Oldenburger",           True),
    ("Trakehner",             True),
    ("KWPN",                  True),
    ("Bayerisches Warmblut",  True),
    ("Schwedisches Warmblut", True),
    ("Selle Français",        True),
    ("Österreichisches Warmblut", True),
    ("Andalusier / PRE",      True),
    ("Lusitano",              True),
    ("Appaloosa",             True),
    ("Quarter Horse",         True),
    ("Paint Horse",           True),
    ("Morgan",                True),
    ("─── Vollblut / Araber ─────────", False),
    ("Vollblut (Thoroughbred)", True),
    ("Araber / Vollblutaraber", True),
    ("Anglo-Araber",          True),
    ("Shagya-Araber",         True),
    ("─── Friesen / Halbblut ────────", False),
    ("Friese",                True),
    ("Freiberger",            True),
    ("Rocky Mountain Horse",  True),
    ("─── Haflinger & Cobs ──────────", False),
    ("Haflinger",             True),
    ("Tinker / Irish Cob",    True),
    ("Gypsy Cob",             True),
    ("─── Kaltblut ──────────────────", False),
    ("Kaltblut (allgemein)",  True),
    ("Noriker",               True),
    ("Schwarzwälder Fuchs",   True),
    ("Süddeutsches Kaltblut", True),
    ("Belgier",               True),
    ("Shire",                 True),
    ("Clydesdale",            True),
    ("Percheron",             True),
    ("Schleswig",             True),
    ("─── Pony / Kleinpferd ─────────", False),
    ("Pony (allgemein)",      True),
    ("Deutsches Reitpony",    True),
    ("Connemara",             True),
    ("New Forest Pony",       True),
    ("Welsh Pony",            True),
    ("Fjordpferd",            True),
    ("Paso Fino",             True),
    ("Dülmener",              True),
    ("Lewitzer",              True),
    ("Exmoor Pony",           True),
    ("Isländer",              True),
    ("Shetland Pony",         True),
]

RASSEN_TYPEN = [name for name, sel in _RASSEN_GRUPPEN if sel]


def _fuelle_rassen_combo(combo):
    """Befüllt eine QComboBox mit Rassen, gruppiert durch deaktivierte Überschriften."""
    from PyQt6.QtGui import QFont
    for name, selectable in _RASSEN_GRUPPEN:
        combo.addItem(name)
        if not selectable:
            idx = combo.count() - 1
            item = combo.model().item(idx)
            item.setEnabled(False)
            f = item.font()
            f.setBold(True)
            item.setFont(f)
NUTZUNGEN    = ["Freizeit", "Leichte_Arbeit", "Mittlere_Arbeit", "Schwere_Arbeit"]
NUTZUNG_LABEL = {
    "Freizeit":        "Freizeit / Erhaltung",
    "Leichte_Arbeit":  "Leichte Arbeit",
    "Mittlere_Arbeit": "Mittlere Arbeit",
    "Schwere_Arbeit":  "Schwere Arbeit",
}
GESCHLECHTER = ["Stute", "Hengst", "Wallach"]


class PferdDialog(QDialog):
    """Dialog zum Anlegen/Bearbeiten eines Pferdes."""

    def __init__(self, kunde_id: int, pferd: dict = None, parent=None):
        super().__init__(parent)
        self.kunde_id = kunde_id
        self.pferd = pferd or {}
        self.setWindowTitle("Pferd bearbeiten" if pferd else "Neues Pferd anlegen")
        self.setMinimumWidth(450)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        form = QFormLayout()
        form.setSpacing(10)

        self.name_edit = QLineEdit(self.pferd.get("name", ""))
        form.addRow("Name:", self.name_edit)

        self.gewicht_spin = QDoubleSpinBox()
        self.gewicht_spin.setRange(50, 1200)
        self.gewicht_spin.setSuffix(" kg")
        self.gewicht_spin.setValue(self.pferd.get("gewicht_kg", 500))
        form.addRow("Gewicht:", self.gewicht_spin)

        self.stockmass_spin = QDoubleSpinBox()
        self.stockmass_spin.setRange(0, 230)
        self.stockmass_spin.setSuffix(" cm")
        self.stockmass_spin.setDecimals(1)
        self.stockmass_spin.setSpecialValueText("– nicht bekannt –")
        self.stockmass_spin.setValue(self.pferd.get("stockmass_cm") or 0.0)
        self.stockmass_spin.setToolTip(
            "Stockmaß (Widerristhöhe) in cm – optional.\n"
            "Wird für die rassetypische Gewichtsbewertung verwendet.")
        form.addRow("Stockmaß (optional):", self.stockmass_spin)

        self.bcs_spin = QDoubleSpinBox()
        self.bcs_spin.setRange(0, 9)
        self.bcs_spin.setDecimals(1)
        self.bcs_spin.setSingleStep(0.5)
        self.bcs_spin.setSpecialValueText("– nicht bewertet –")
        self.bcs_spin.setValue(self.pferd.get("bcs") or 0.0)
        self.bcs_spin.setToolTip(
            "Body Condition Score 1–9 (Henneke), optional.\n"
            "Ziel lt. Gruber-Tabelle (LfL): 5, ältere Pferde 5–6.\n"
            "Energie-Korrektur: ±5 % je Punkt außerhalb des Zielbereichs,\n"
            "max. ±15 % (Praxisannahme – GfE nennt keinen Zahlenfaktor).")
        form.addRow("BCS (optional):", self.bcs_spin)

        self.alter_spin = QDoubleSpinBox()
        self.alter_spin.setRange(0, 40)
        self.alter_spin.setSuffix(" Jahre")
        self.alter_spin.setSingleStep(0.5)
        self.alter_spin.setValue(self.pferd.get("alter_jahre", 8))
        form.addRow("Alter:", self.alter_spin)

        self.geburtsjahr_spin = QSpinBox()
        self.geburtsjahr_spin.setRange(0, 2030)
        self.geburtsjahr_spin.setSpecialValueText("\u2013 nicht angegeben \u2013")
        self.geburtsjahr_spin.setValue(self.pferd.get("geburtsjahr") or 0)
        self.geburtsjahr_spin.valueChanged.connect(self._geburtsjahr_geaendert)
        form.addRow("Geburtsjahr:", self.geburtsjahr_spin)

        self.rasse_combo = QComboBox()
        self.rasse_combo.setMaxVisibleItems(25)
        _fuelle_rassen_combo(self.rasse_combo)
        gespeicherte_rasse = self.pferd.get("rasse_typ", "Warmblut (allgemein)")
        # Rückwärtskompatibilität: alte generische Namen auf neue mappen
        _alte_namen = {"Warmblut": "Warmblut (allgemein)", "Vollblut": "Vollblut (Thoroughbred)",
                       "Pony": "Pony (allgemein)", "Kaltblut": "Kaltblut (allgemein)"}
        gespeicherte_rasse = _alte_namen.get(gespeicherte_rasse, gespeicherte_rasse)
        self.rasse_combo.setCurrentText(gespeicherte_rasse)
        form.addRow("Rasse/Typ:", self.rasse_combo)

        self.nutzung_combo = QComboBox()
        for n in NUTZUNGEN:
            self.nutzung_combo.addItem(NUTZUNG_LABEL[n], n)
        nutz = self.pferd.get("nutzung", "Freizeit")
        self.nutzung_combo.setCurrentIndex(NUTZUNGEN.index(nutz))
        form.addRow("Nutzung:", self.nutzung_combo)

        # Weide
        weide_lo = QHBoxLayout()
        self.weide_combo = QComboBox()
        for wt in WEIDE_TYPEN:
            self.weide_combo.addItem(WEIDE_LABEL[wt], wt)
        akt_weide = self.pferd.get("weide_typ") or "Kein_Weidegang"
        if akt_weide in WEIDE_TYPEN:
            self.weide_combo.setCurrentIndex(WEIDE_TYPEN.index(akt_weide))
        self.weide_combo.currentTextChanged.connect(self._weide_typ_geaendert)
        weide_lo.addWidget(self.weide_combo)
        weide_lo.addWidget(QLabel("Stunden/Tag:"))
        self.weide_stunden_spin = QDoubleSpinBox()
        self.weide_stunden_spin.setRange(0, 24)
        self.weide_stunden_spin.setSuffix(" h")
        self.weide_stunden_spin.setSingleStep(0.5)
        self.weide_stunden_spin.setValue(self.pferd.get("weide_stunden") or 0.0)
        self.weide_stunden_spin.setEnabled(akt_weide == "Weidegang")
        weide_lo.addWidget(self.weide_stunden_spin)
        form.addRow("Weide:", weide_lo)
        self.geschlecht_combo = QComboBox()
        self.geschlecht_combo.addItems(GESCHLECHTER)
        gespeichertes_geschlecht = self.pferd.get("geschlecht") or "Stute"
        idx_g = GESCHLECHTER.index(gespeichertes_geschlecht) if gespeichertes_geschlecht in GESCHLECHTER else 0
        self.geschlecht_combo.setCurrentIndex(idx_g)
        form.addRow("Geschlecht:", self.geschlecht_combo)

        # Trächtigkeit
        self.traecht_spin = QSpinBox()
        self.traecht_spin.setRange(0, 11)
        self.traecht_spin.setSpecialValueText("Nein")
        self.traecht_spin.setSuffix(". Monat")
        self.traecht_spin.setValue(self.pferd.get("traechtigkeit", 0))
        form.addRow("Trächtigkeit:", self.traecht_spin)

        # Laktation
        self.lakt_spin = QSpinBox()
        self.lakt_spin.setRange(0, 6)
        self.lakt_spin.setSpecialValueText("Nein")
        self.lakt_spin.setSuffix(". Laktationsmonat")
        self.lakt_spin.setValue(self.pferd.get("laktation", 0))
        form.addRow("Laktation:", self.lakt_spin)

        layout.addLayout(form)

        # Diagnosen
        diag_group = QGroupBox("Erkrankungen / Besonderheiten")
        diag_layout = QHBoxLayout(diag_group)
        aktive_diag = (self.pferd.get("diagnosen") or "").split(",")
        aktive_diag = [d.strip() for d in aktive_diag if d.strip()]

        self.diag_checks = {}
        for d in DIAGNOSEN_LISTE:
            label = DIAGNOSEN_LABELS.get(d, d)
            cb = QCheckBox(label)
            if d in DIAGNOSEN_TOOLTIPS:
                cb.setToolTip(DIAGNOSEN_TOOLTIPS[d])
            cb.setChecked(d in aktive_diag)
            diag_layout.addWidget(cb)
            self.diag_checks[d] = cb

        layout.addWidget(diag_group)

        # Notiz
        self.notiz_edit = QTextEdit()
        self.notiz_edit.setFixedHeight(60)
        self.notiz_edit.setPlainText(self.pferd.get("notiz", ""))
        self.notiz_edit.setPlaceholderText("Notizen (Fütterungsbesonderheiten, Tierarzthinweise...)")
        form2 = QFormLayout()
        form2.addRow("Notiz:", self.notiz_edit)
        layout.addLayout(form2)

        # Override-Gruppe
        override_group = QGroupBox("Individueller Energiebedarf (Override)")
        override_lo = QFormLayout(override_group)

        self.override_aktiv_check = QCheckBox("GfE-Standard überschreiben")
        aktiv = bool(self.pferd.get("override_energie_mj"))
        self.override_aktiv_check.setChecked(aktiv)
        self.override_aktiv_check.toggled.connect(self._toggle_override)
        override_lo.addRow("", self.override_aktiv_check)

        self.override_energie_spin = QDoubleSpinBox()
        self.override_energie_spin.setRange(20, 300)
        self.override_energie_spin.setSuffix(" MJ/Tag")
        self.override_energie_spin.setValue(self.pferd.get("override_energie_mj") or 60.0)
        self.override_energie_spin.setEnabled(aktiv)
        override_lo.addRow("Energie:", self.override_energie_spin)

        self.override_begruendung_edit = QLineEdit(self.pferd.get("override_begruendung") or "")
        self.override_begruendung_edit.setPlaceholderText("Begründung (Tierarzt, Gewichtsverlust …)")
        self.override_begruendung_edit.setEnabled(aktiv)
        override_lo.addRow("Begründung:", self.override_begruendung_edit)

        self.raufutter_min_spin = QDoubleSpinBox()
        self.raufutter_min_spin.setRange(0, 50)
        self.raufutter_min_spin.setSuffix(" kg FM/Tag")
        self.raufutter_min_spin.setSpecialValueText("Automatisch (GfE)")
        self.raufutter_min_spin.setValue(self.pferd.get("raufutter_min_kg") or 0.0)
        override_lo.addRow("Raufutter-Min.:", self.raufutter_min_spin)

        layout.addWidget(override_group)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.speichern)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def speichern(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Fehler", "Bitte einen Namen eingeben.")
            return

        diagnosen = [d for d, cb in self.diag_checks.items() if cb.isChecked()]

        # PSSM1 und PSSM2_MIM schließen sich gegenseitig aus (GYS1-Logik)
        if "PSSM1" in diagnosen and "PSSM2_MIM" in diagnosen:
            QMessageBox.warning(
                self, "Diagnose-Kombination ungültig",
                "PSSM1 und PSSM2 / Myopathie schliessen sich aus:\n\n"
                "PSSM1 = GYS1-Mutation nachgewiesen (positiver Gentest)\n"
                "PSSM2 = GYS1-Mutation ausgeschlossen\n\n"
                "Bitte nur eine der beiden Diagnosen eintragen.\n"
                "Bei Unsicherheit: Tierarzt konsultieren."
            )
            return

        daten = {
            "kunde_id":             self.kunde_id,
            "name":                 self.name_edit.text().strip(),
            "gewicht_kg":           self.gewicht_spin.value(),
            "stockmass_cm":         self.stockmass_spin.value() or None,
            "bcs":                  self.bcs_spin.value() or None,
            "alter_jahre":          self.alter_spin.value(),
            "geburtsjahr":          self.geburtsjahr_spin.value() or None,
            "rasse_typ":            self.rasse_combo.currentText(),
            "nutzung":              self.nutzung_combo.currentData(),
            "geschlecht":           self.geschlecht_combo.currentText(),
            "traechtigkeit":        self.traecht_spin.value(),
            "laktation":            self.lakt_spin.value(),
            "diagnosen":            ", ".join(diagnosen),
            "notiz":                self.notiz_edit.toPlainText().strip(),
            "override_energie_mj":  self.override_energie_spin.value() if self.override_aktiv_check.isChecked() else None,
            "override_begruendung": self.override_begruendung_edit.text().strip() or None,
            "raufutter_min_kg":     self.raufutter_min_spin.value() or None,
            "weide_typ":            self.weide_combo.currentData(),
            "weide_stunden":        self.weide_stunden_spin.value() if self.weide_combo.currentData() == "Weidegang" else 0.0,
        }

        if self.pferd.get("id"):
            daten["id"] = self.pferd["id"]

        # Plausibilitätsprüfung (biologisch unmöglich / klinisch bedenklich)
        warnungen = validiere_pferd(daten)
        if warnungen:
            from PyQt6.QtWidgets import QMessageBox as _MB
            msg = _MB(self)
            msg.setWindowTitle("Eingabe prüfen")
            msg.setIcon(_MB.Icon.Warning)
            msg.setText("Folgende Eingaben scheinen unplausibel:")
            msg.setInformativeText("\n".join(f"• {w}" for w in warnungen))
            msg.setDetailedText("Das Pferd wird trotzdem gespeichert, "
                                "wenn Sie auf 'Trotzdem speichern' klicken.")
            ok_btn  = msg.addButton("Trotzdem speichern", _MB.ButtonRole.AcceptRole)
            abb_btn = msg.addButton("Abbrechen",          _MB.ButtonRole.RejectRole)
            msg.exec()
            if msg.clickedButton() == abb_btn:
                return

        database.speichere_pferd(daten)
        self.accept()

    def _geburtsjahr_geaendert(self, year: int):
        if year > 0:
            from datetime import date
            alter = date.today().year - year
            self.alter_spin.setValue(max(0.0, float(alter)))

    def _toggle_override(self, aktiv: bool):
        """Aktiviert / deaktiviert die Override-Eingabefelder."""
        self.override_energie_spin.setEnabled(aktiv)
        self.override_begruendung_edit.setEnabled(aktiv)

    def _weide_typ_geaendert(self, _):
        wert = self.weide_combo.currentData()
        self.weide_stunden_spin.setEnabled(wert == "Weidegang")


class KundenView(QWidget):
    def __init__(self):
        super().__init__()
        self._setup_ui()
        self._lade_kunden()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(15)

        # Titel
        titel = QLabel("Kunden & Pferde")
        titel.setObjectName("section_title")
        layout.addWidget(titel)

        # Splitter: Kunden links, Pferde rechts
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Linke Seite: Kunden
        kunden_widget = QWidget()
        kunden_layout = QVBoxLayout(kunden_widget)
        kunden_layout.setContentsMargins(0, 0, 0, 0)

        k_header = QHBoxLayout()
        k_titel = QLabel("Kundenliste")
        k_titel.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        k_header.addWidget(k_titel)
        k_header.addStretch()

        k_neu_btn = QPushButton("+ Neuer Kunde")
        k_neu_btn.clicked.connect(self._neuer_kunde)
        k_header.addWidget(k_neu_btn)

        kunden_layout.addLayout(k_header)

        self.kunden_tabelle = QTableWidget(0, 3)
        self.kunden_tabelle.setHorizontalHeaderLabels(["Name", "Telefon", "E-Mail"])
        self.kunden_tabelle.horizontalHeader().setStretchLastSection(True)
        self.kunden_tabelle.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.kunden_tabelle.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.kunden_tabelle.selectionModel().selectionChanged.connect(
            self._kunde_gewaehlt)
        kunden_layout.addWidget(self.kunden_tabelle)

        k_btn_layout = QHBoxLayout()
        self.k_bearbeiten_btn = QPushButton("Bearbeiten")
        self.k_bearbeiten_btn.clicked.connect(self._kunde_bearbeiten)
        self.k_loeschen_btn = QPushButton("Löschen")
        self.k_loeschen_btn.setObjectName("danger_btn")
        self.k_loeschen_btn.clicked.connect(self._kunde_loeschen)
        k_btn_layout.addStretch()
        k_btn_layout.addWidget(self.k_bearbeiten_btn)
        k_btn_layout.addWidget(self.k_loeschen_btn)
        kunden_layout.addLayout(k_btn_layout)

        splitter.addWidget(kunden_widget)

        # Rechte Seite: Pferde
        pferde_widget = QWidget()
        pferde_layout = QVBoxLayout(pferde_widget)
        pferde_layout.setContentsMargins(0, 0, 0, 0)

        p_header = QHBoxLayout()
        self.pferde_titel = QLabel("Pferde")
        self.pferde_titel.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        p_header.addWidget(self.pferde_titel)
        p_header.addStretch()

        self.p_neu_btn = QPushButton("+ Neues Pferd")
        self.p_neu_btn.clicked.connect(self._neues_pferd)
        self.p_neu_btn.setEnabled(False)
        p_header.addWidget(self.p_neu_btn)

        pferde_layout.addLayout(p_header)

        self.pferde_tabelle = QTableWidget(0, 5)
        self.pferde_tabelle.setHorizontalHeaderLabels(
            ["Name", "Gewicht", "Alter", "Nutzung", "Diagnosen"])
        self.pferde_tabelle.horizontalHeader().setStretchLastSection(True)
        self.pferde_tabelle.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.pferde_tabelle.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        pferde_layout.addWidget(self.pferde_tabelle)

        p_btn_layout = QHBoxLayout()
        self.p_bearbeiten_btn = QPushButton("Bearbeiten")
        self.p_bearbeiten_btn.clicked.connect(self._pferd_bearbeiten)
        self.p_loeschen_btn = QPushButton("Löschen")
        self.p_loeschen_btn.setObjectName("danger_btn")
        self.p_loeschen_btn.clicked.connect(self._pferd_loeschen)
        p_btn_layout.addStretch()
        p_btn_layout.addWidget(self.p_bearbeiten_btn)
        p_btn_layout.addWidget(self.p_loeschen_btn)
        pferde_layout.addLayout(p_btn_layout)

        splitter.addWidget(pferde_widget)
        splitter.setSizes([400, 600])

        layout.addWidget(splitter)

        self._aktueller_kunde_id = None
        self._kunden_daten = []
        self._pferde_daten = []

    def _lade_kunden(self):
        self._kunden_daten = database.alle_kunden()
        self.kunden_tabelle.setRowCount(0)
        for k in self._kunden_daten:
            row = self.kunden_tabelle.rowCount()
            self.kunden_tabelle.insertRow(row)
            self.kunden_tabelle.setItem(row, 0, QTableWidgetItem(k["name"]))
            self.kunden_tabelle.setItem(row, 1, QTableWidgetItem(k.get("telefon") or ""))
            self.kunden_tabelle.setItem(row, 2, QTableWidgetItem(k.get("email") or ""))

    def _lade_pferde(self, kunde_id: int):
        self._pferde_daten = database.pferde_von_kunde(kunde_id)
        self.pferde_tabelle.setRowCount(0)
        for p in self._pferde_daten:
            row = self.pferde_tabelle.rowCount()
            self.pferde_tabelle.insertRow(row)
            self.pferde_tabelle.setItem(row, 0, QTableWidgetItem(p["name"]))
            self.pferde_tabelle.setItem(row, 1, QTableWidgetItem(f"{p['gewicht_kg']:.0f} kg"))
            self.pferde_tabelle.setItem(row, 2, QTableWidgetItem(f"{p['alter_jahre']:.1f} J."))
            self.pferde_tabelle.setItem(row, 3, QTableWidgetItem(
                NUTZUNG_LABEL.get(p["nutzung"], p["nutzung"])))
            self.pferde_tabelle.setItem(row, 4, QTableWidgetItem(p.get("diagnosen") or "–"))

    def _kunde_gewaehlt(self):
        rows = self.kunden_tabelle.selectedItems()
        if rows:
            row_idx = self.kunden_tabelle.currentRow()
            k = self._kunden_daten[row_idx]
            self._aktueller_kunde_id = k["id"]
            self.pferde_titel.setText(f"Pferde von: {k['name']}")
            self.p_neu_btn.setEnabled(True)
            self._lade_pferde(k["id"])

    def _neuer_kunde(self):
        dialog = _KundenDialog(parent=self)
        if dialog.exec():
            self._lade_kunden()

    def _kunde_bearbeiten(self):
        row = self.kunden_tabelle.currentRow()
        if row < 0:
            return
        k = self._kunden_daten[row]
        dialog = _KundenDialog(kunde=k, parent=self)
        if dialog.exec():
            self._lade_kunden()

    def _kunde_loeschen(self):
        row = self.kunden_tabelle.currentRow()
        if row < 0:
            return
        k = self._kunden_daten[row]
        antwort = QMessageBox.question(
            self, "Löschen bestätigen",
            f"Kunde '{k['name']}' und alle Pferde wirklich löschen?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if antwort == QMessageBox.StandardButton.Yes:
            database.loesche_kunde(k["id"])
            self._lade_kunden()
            self.pferde_tabelle.setRowCount(0)

    def _neues_pferd(self):
        if not self._aktueller_kunde_id:
            return
        dialog = PferdDialog(self._aktueller_kunde_id, parent=self)
        if dialog.exec():
            self._lade_pferde(self._aktueller_kunde_id)

    def _pferd_bearbeiten(self):
        row = self.pferde_tabelle.currentRow()
        if row < 0:
            return
        p = self._pferde_daten[row]
        dialog = PferdDialog(self._aktueller_kunde_id, pferd=p, parent=self)
        if dialog.exec():
            self._lade_pferde(self._aktueller_kunde_id)

    def _pferd_loeschen(self):
        row = self.pferde_tabelle.currentRow()
        if row < 0:
            return
        p = self._pferde_daten[row]
        antwort = QMessageBox.question(
            self, "Löschen bestätigen",
            f"Pferd '{p['name']}' wirklich löschen?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if antwort == QMessageBox.StandardButton.Yes:
            database.loesche_pferd(p["id"])
            self._lade_pferde(self._aktueller_kunde_id)


class _KundenDialog(QDialog):
    def __init__(self, kunde: dict = None, parent=None):
        super().__init__(parent)
        self.kunde = kunde or {}
        self.setWindowTitle("Kunde bearbeiten" if kunde else "Neuer Kunde")
        self.setMinimumWidth(400)
        self._setup_ui()

    def _setup_ui(self):
        layout = QFormLayout(self)
        layout.setSpacing(10)

        self.name_edit  = QLineEdit(self.kunde.get("name", ""))
        self.adr_edit   = QLineEdit(self.kunde.get("adresse", ""))
        self.tel_edit   = QLineEdit(self.kunde.get("telefon", ""))
        self.mail_edit  = QLineEdit(self.kunde.get("email", ""))

        layout.addRow("Name *:",    self.name_edit)
        layout.addRow("Adresse:",   self.adr_edit)
        layout.addRow("Telefon:",   self.tel_edit)
        layout.addRow("E-Mail:",    self.mail_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._speichern)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _speichern(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Fehler", "Name ist Pflichtfeld.")
            return
        daten = {
            "name":     self.name_edit.text().strip(),
            "adresse":  self.adr_edit.text().strip(),
            "telefon":  self.tel_edit.text().strip(),
            "email":    self.mail_edit.text().strip(),
        }
        if self.kunde.get("id"):
            daten["id"] = self.kunde["id"]
        database.speichere_kunden(daten)
        self.accept()
