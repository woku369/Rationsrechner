from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QHeaderView, QMessageBox, QInputDialog,
    QTextEdit, QFrame,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush, QFont
import database

STATUS_FARBE = {
    "Ist":    QColor("#D4EDDA"),
    "Plan":   QColor("#FFF3CD"),
    "Archiv": QColor("#E9ECEF"),
}
STATUS_LABEL = {
    "Ist":    "✓  IST-RATION",
    "Plan":   "📋  PLAN",
    "Archiv": "📁  Archiv",
}
STATUS_TEXTFARBE = {
    "Ist":    "#1A5C2E",
    "Plan":   "#7D5A00",
    "Archiv": "#444444",
}


class TimelineDialog(QDialog):

    gewaehlte_ration_id = None   # wird gesetzt wenn "In Rechner laden" geklickt

    def __init__(self, pferd: dict, saison: str = "Ganzjahr", parent=None):
        super().__init__(parent)
        self.pferd  = pferd
        self.saison = saison
        self.timeline = []
        self.setWindowTitle(
            f"Timeline — {pferd['name']} ({pferd.get('rasse_typ','')})  |  Saison: {saison}")
        self.resize(860, 520)
        self._setup_ui()
        self._lade()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # Legende
        leg = QHBoxLayout()
        for status in ("Ist", "Plan", "Archiv"):
            badge = QLabel(STATUS_LABEL[status])
            badge.setFixedHeight(22)
            badge.setContentsMargins(8, 2, 8, 2)
            badge.setStyleSheet(
                f"background-color: {STATUS_FARBE[status].name()}; "
                f"color: {STATUS_TEXTFARBE[status]}; border-radius: 4px; "
                f"font-weight: bold; font-size: 10px;")
            leg.addWidget(badge)
        leg.addStretch()
        layout.addLayout(leg)

        # Trennlinie
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #DEE2E6;")
        layout.addWidget(sep)

        # Haupt-Tabelle
        self.tabelle = QTableWidget(0, 5)
        self.tabelle.setHorizontalHeaderLabels(
            ["Status", "Erstellt am", "Heu kg/Tag", "Kommentar", "ID"])
        h_header = self.tabelle.horizontalHeader()
        assert h_header is not None
        h_header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tabelle.setColumnWidth(0, 110)
        self.tabelle.setColumnWidth(1, 130)
        self.tabelle.setColumnWidth(2, 90)
        self.tabelle.setColumnHidden(4, True)  # ID verstecken
        self.tabelle.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabelle.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        v_header = self.tabelle.verticalHeader()
        assert v_header is not None
        v_header.setDefaultSectionSize(32)
        self.tabelle.currentCellChanged.connect(
            lambda cur_row, _c, _pr, _pc: self._zeile_gewaehlt(cur_row))
        layout.addWidget(self.tabelle, stretch=2)

        # Detail-Bereich
        detail_label = QLabel("Futtermittel der gewählten Ration:")
        detail_label.setObjectName("info_label")
        layout.addWidget(detail_label)
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(110)
        self.detail_text.setStyleSheet(
            "background: #F5F5F0; border: 1px solid #DEE2E6; "
            "border-radius: 4px; font-size: 11px;")
        layout.addWidget(self.detail_text)

        # Button-Leiste
        btn_lo = QHBoxLayout()

        self.uebernehmen_btn = QPushButton("✅ Als Ist übernehmen")
        self.uebernehmen_btn.setEnabled(False)
        self.uebernehmen_btn.setStyleSheet(
            "background:#1A5C2E; color:white; border-radius:4px; padding:5px 12px;")
        self.uebernehmen_btn.setToolTip(
            "Plan-Ration als neuen Ist-Zustand übernehmen.\n"
            "Bisheriger Ist wird archiviert (bleibt einsehbar).")
        self.uebernehmen_btn.clicked.connect(self._plan_uebernehmen)
        btn_lo.addWidget(self.uebernehmen_btn)

        self.laden_btn = QPushButton("📂 In Rationsrechner laden")
        self.laden_btn.setEnabled(False)
        self.laden_btn.setToolTip("Gewählte Ration in den Rationsrechner laden.")
        self.laden_btn.clicked.connect(self._ration_laden)
        btn_lo.addWidget(self.laden_btn)

        btn_lo.addStretch()

        schliessen_btn = QPushButton("Schließen")
        schliessen_btn.clicked.connect(self.accept)
        btn_lo.addWidget(schliessen_btn)
        layout.addLayout(btn_lo)

    def _lade(self):
        self.timeline = database.lade_rations_timeline(self.pferd["id"], self.saison)
        self.tabelle.setRowCount(0)
        for eintrag in self.timeline:
            row = self.tabelle.rowCount()
            self.tabelle.insertRow(row)
            status = eintrag.get("status", "Archiv")
            farbe  = STATUS_FARBE.get(status, QColor("#FFFFFF"))
            fett   = status in ("Ist", "Plan")

            datum = eintrag.get("erstellt_am", "")[:16].replace("T", " ")
            werte = [
                STATUS_LABEL.get(status, status),
                datum,
                f"{eintrag.get('heu_menge_kg', 0):.1f} kg",
                eintrag.get("kommentar", "") or "—",
                str(eintrag.get("id", "")),
            ]
            for col, text in enumerate(werte):
                item = QTableWidgetItem(text)
                item.setBackground(QBrush(farbe))
                if fett and col in (0, 3):
                    f = QFont()
                    f.setBold(True)
                    item.setFont(f)
                self.tabelle.setItem(row, col, item)

    def _zeile_gewaehlt(self, row):
        if row < 0 or row >= len(self.timeline):
            self.uebernehmen_btn.setEnabled(False)
            self.laden_btn.setEnabled(False)
            self.detail_text.clear()
            return
        eintrag   = self.timeline[row]
        status    = eintrag.get("status", "")
        ration_id = eintrag.get("id")

        self.uebernehmen_btn.setEnabled(status == "Plan")
        self.laden_btn.setEnabled(True)

        # Futtermittel-Detail
        positionen = database.lade_ration_positionen(ration_id)
        heu_kg = eintrag.get("heu_menge_kg", 0)
        zeilen = [f"  Heu: {heu_kg:.1f} kg/Tag"]
        zeilen += [f"  {p['name']}: {p['_menge_kg']:.2f} kg/Tag"
                   for p in positionen]
        self.detail_text.setPlainText("\n".join(zeilen))

    def _plan_uebernehmen(self):
        row = self.tabelle.currentRow()
        if row < 0 or self.timeline[row].get("status") != "Plan":
            return
        plan_id = self.timeline[row]["id"]
        kommentar, ok = QInputDialog.getText(
            self, "Plan als Ist übernehmen",
            "Kommentar (optional):\n"
            "(z.B. 'Besitzer hat umgestellt ab 01.04.2026')"
        )
        if not ok:
            return
        try:
            database.plan_zu_ist(plan_id, kommentar=kommentar or "Plan umgesetzt")
        except ValueError as e:
            QMessageBox.warning(self, "Fehler", str(e))
            return
        QMessageBox.information(
            self, "Übernommen",
            "✅ Plan wurde als neuer Ist-Zustand übernommen.\n"
            "Der bisherige Ist-Zustand ist jetzt archiviert."
        )
        self._lade()

    def _ration_laden(self):
        row = self.tabelle.currentRow()
        if row < 0:
            return
        self.gewaehlte_ration_id = self.timeline[row].get("id")
        self.accept()
