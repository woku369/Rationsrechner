"""Verlaufs-Dialog – zeigt gespeicherte Rationsverläufe eines Pferdes."""

import json
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView,
)
from PyQt6.QtCore import Qt


class VerlaufDialog(QDialog):
    def __init__(self, verlauf: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Rationsverläufe")
        self.resize(750, 420)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Gespeicherte Rationen (neueste zuerst):"))

        tabelle = QTableWidget(len(verlauf), 4)
        tabelle.setHorizontalHeaderLabels(
            ["Datum", "Saison", "Energie (MJ)", "Kommentar"])
        tabelle.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch)
        tabelle.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tabelle.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        for i, eintrag in enumerate(verlauf):
            try:
                snap = json.loads(eintrag["snapshot"])
            except Exception:
                snap = {}
            energie = snap.get("ist", {}).get("energie_mj", 0)
            datum_item = QTableWidgetItem(eintrag["datum"][:16])
            datum_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            tabelle.setItem(i, 0, datum_item)
            tabelle.setItem(i, 1, QTableWidgetItem(eintrag.get("saison") or ""))
            en_item = QTableWidgetItem(f"{energie:.1f}")
            en_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            tabelle.setItem(i, 2, en_item)
            tabelle.setItem(i, 3, QTableWidgetItem(eintrag.get("kommentar") or ""))

        layout.addWidget(tabelle)
