from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QHeaderView, QMessageBox, QInputDialog,
    QTextEdit,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush, QFont
import database

STATUS_FARBEN = {
    "Ist":    QColor("#D4EDDA"),   # Grün
    "Plan":   QColor("#FFF3CD"),   # Gelb
    "Archiv": QColor("#E9ECEF"),   # Grau
}
STATUS_ICONS = {"Ist": "✓ Ist", "Plan": "📋 Plan", "Archiv": "📁 Archiv"}


class TimelineDialog(QDialog):
    def __init__(self, pferd: dict, saison: str = "Ganzjahr", parent=None):
        super().__init__(parent)
        self.pferd  = pferd
        self.saison = saison
        self.gewaehlte_ration_id = None
        self.timeline = []
        self.setWindowTitle(f"Timeline — {pferd['name']} ({saison})")
        self.resize(840, 520)
        self._setup_ui()
        self._lade_timeline()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Tabelle: Status | Erstellt am | Heu kg | Kommentar | ID
        self.tabelle = QTableWidget(0, 5)
        self.tabelle.setHorizontalHeaderLabels(
            ["Status", "Erstellt am", "Heu kg/Tag", "Kommentar", "ID"])
        self.tabelle.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch)
        self.tabelle.setColumnWidth(0, 95)
        self.tabelle.setColumnWidth(1, 135)
        self.tabelle.setColumnWidth(2, 82)
        self.tabelle.setColumnWidth(4, 42)
        self.tabelle.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabelle.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabelle.currentRowChanged.connect(self._zeile_gewaehlt)
        layout.addWidget(self.tabelle)

        # Detail-Bereich: Futtermittel der gewählten Ration
        self.detail_label = QLabel("Futtermittel der gewählten Ration:")
        layout.addWidget(self.detail_label)
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(120)
        layout.addWidget(self.detail_text)

        # Buttons
        btn_lo = QHBoxLayout()

        self.uebernehmen_btn = QPushButton("✅ Als Ist übernehmen")
        self.uebernehmen_btn.setEnabled(False)
        self.uebernehmen_btn.setToolTip(
            "Plan-Ration als neuen Ist-Zustand übernehmen.\n"
            "Bisheriger Ist wird archiviert.")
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

    def _lade_timeline(self):
        self.timeline = database.lade_rations_timeline(self.pferd["id"], self.saison)
        self.tabelle.setRowCount(0)
        for eintrag in self.timeline:
            row = self.tabelle.rowCount()
            self.tabelle.insertRow(row)
            status = eintrag.get("status", "Archiv")
            farbe  = STATUS_FARBEN.get(status, QColor("#FFFFFF"))

            items = [
                STATUS_ICONS.get(status, status),
                (eintrag.get("erstellt_am") or "")[:16].replace("T", " "),
                f"{eintrag.get('heu_menge_kg') or 0:.1f}",
                eintrag.get("kommentar") or "—",
                str(eintrag.get("id", "")),
            ]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setBackground(QBrush(farbe))
                if col == 0:
                    item.setFont(QFont(
                        "Segoe UI", 9,
                        QFont.Weight.Bold if status != "Archiv" else QFont.Weight.Normal))
                self.tabelle.setItem(row, col, item)

    def _zeile_gewaehlt(self, row):
        if row < 0 or row >= len(self.timeline):
            self.uebernehmen_btn.setEnabled(False)
            self.laden_btn.setEnabled(False)
            self.detail_text.clear()
            return
        eintrag = self.timeline[row]
        status  = eintrag.get("status", "")
        ration_id = eintrag.get("id")

        self.uebernehmen_btn.setEnabled(status == "Plan")
        self.laden_btn.setEnabled(True)

        # Futtermittel anzeigen
        positionen = database.lade_ration_positionen(ration_id)
        lines = [f"Heu: {eintrag.get('heu_menge_kg') or 0:.1f} kg/Tag"]
        lines += [f"  {p['name']}: {p['_menge_kg']:.2f} kg/Tag" for p in positionen]
        self.detail_text.setPlainText("\n".join(lines))

    def _plan_uebernehmen(self):
        row = self.tabelle.currentRow()
        if row < 0 or row >= len(self.timeline):
            return
        eintrag = self.timeline[row]
        if eintrag.get("status") != "Plan":
            return

        kommentar, ok = QInputDialog.getText(
            self, "Plan übernehmen",
            "Kommentar zur Übernahme (optional):\n"
            "(z.B. 'Besitzer hat Fütterung umgestellt ab 01.04.2026')")
        if not ok:
            return

        try:
            database.plan_zu_ist(eintrag["id"], kommentar=kommentar or "Plan umgesetzt")
        except ValueError as e:
            QMessageBox.warning(self, "Fehler", str(e))
            return
        QMessageBox.information(
            self, "Übernommen",
            "Plan wurde als neuer Ist-Zustand übernommen.\n"
            "Der frühere Ist-Zustand ist jetzt archiviert.")
        self._lade_timeline()

    def _ration_laden(self):
        """Gibt die gewählte Rations-ID an den aufrufenden View zurück."""
        row = self.tabelle.currentRow()
        if row < 0 or row >= len(self.timeline):
            return
        self.gewaehlte_ration_id = self.timeline[row].get("id")
        self.accept()
