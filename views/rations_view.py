"""Rationsrechner - Hauptansicht mit Bedarfs- und Istwertsvergleich."""

from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QComboBox, QDoubleSpinBox, QSpinBox,
    QGroupBox, QSplitter, QScrollArea, QFrame, QHeaderView,
    QFileDialog, QMessageBox, QSizePolicy, QButtonGroup, QRadioButton,
    QCheckBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor, QBrush
import database
from bedarfsberechnung import PferdeParameter, berechne_bedarf
from rationsrechner import (
    berechne_ration, berechne_differenz,
    position_aus_db_row, heu_als_position, pcv_xp_je_kg_ts
)
from views.optimierungs_view import OptimierungsDialog


# ---------------------------------------------------------------------------
# Farben für die Differenzanzeige
# ---------------------------------------------------------------------------

FARBE_OK      = QColor("#D4EDDA")   # Grün: Bedarf gedeckt
FARBE_MANGEL  = QColor("#F8D7DA")   # Rot: Unterversorgung
FARBE_UEBER   = QColor("#FFF3CD")   # Gelb: deutliche Überversorgung
FARBE_LIMIT   = QColor("#FF6B6B")   # Dunkelrot: Limit überschritten
FARBE_HEADER  = QColor("#2E4057")

STATUS_STIL = {
    "Ist":    ("\u2713 IST-RATION",   "#D4EDDA", "#1A5C2E"),  # gr\u00fcn
    "Plan":   ("\U0001f4cb PLAN",       "#FFF3CD", "#7D5A00"),  # gelb
    "Archiv": ("\U0001f4c1 ARCHIV",    "#E9ECEF", "#444444"),  # grau
}


# ---------------------------------------------------------------------------
# Stockma\u00df-Referenzwerte: K\u00f6rperindex (KI) = kg / Stockma\u00df_m\u00b2
# ---------------------------------------------------------------------------
# Reihenfolge: spezifischere Namen zuerst (werden bei Suche priorisiert)
_STOCKMASS_REFERENZ = [
    # name_teil (lowercase), (ki_min, ki_max)
    # KI = Gewicht(kg) / Stockmaß(m)²
    # Richtwerte: normal-gesundes Tier (ca. 10.–90. Perzentile je Rasse).
    #
    # ── Kaltblut leicht ──
    ("schwarzwälder",         (205, 285)),   # 450–680 kg / 152–160 cm
    ("süddeutsches kaltblut", (238, 315)),   # 600–850 kg / 155–165 cm
    # ── Kaltblut schwer ──
    ("shire",                 (265, 368)),   # 800–1200 kg / 168–193 cm
    ("clydesdale",            (255, 355)),   # 700–1000 kg / 163–180 cm
    ("percheron",             (268, 368)),   # 700–1050 kg / 155–173 cm
    ("belgier",               (278, 382)),   # 800–1100 kg / 163–173 cm
    ("schleswig",             (258, 348)),   # 650–900 kg  / 155–165 cm
    ("noriker",               (248, 328)),   # 600–850 kg  / 155–165 cm
    ("kaltblut",              (242, 348)),   # catch-all Kaltblut
    # ── Haflinger / Tinker ──
    ("haflinger",             (162, 228)),   # 350–550 kg / 140–155 cm
    ("gypsy cob",             (188, 258)),   # 450–630 kg / 142–158 cm
    ("irish cob",             (188, 255)),
    ("tinker",                (185, 258)),
    # ── Pony / Kleinpferd ──
    # Hinweis: KI ist bei kleinen Rassen naturgemäß niedriger,
    # da Stockmaß² im Nenner klein ist.
    ("shetland",               (88, 158)),   # 80–175 kg  / 87–107 cm
    ("deutsches reitpony",    (118, 162)),   # 220–340 kg / 138–148 cm
    ("new forest",             (98, 148)),   # 180–270 kg / 120–148 cm
    ("connemara",             (115, 162)),   # 200–360 kg / 130–148 cm
    ("fjordpferd",            (162, 228)),   # 350–490 kg / 138–150 cm
    ("isländer",              (152, 208)),   # 280–390 kg / 132–145 cm
    ("exmoor",                (122, 168)),   # 165–300 kg / 115–130 cm
    ("dülmener",              (102, 152)),   # 140–260 kg / 118–130 cm
    ("lewitzer",              (112, 158)),   # 195–340 kg / 130–148 cm
    ("paso fino",             (128, 178)),   # 240–420 kg / 132–155 cm
    ("welsh",                  (92, 162)),   # 100–380 kg / 100–148 cm (alle Sections)
    ("pony",                  (108, 175)),   # catch-all Kleinpferd
    # ── Quarter Horse / Paint / Morgan ──
    ("quarter horse",         (192, 242)),   # 430–590 kg / 148–163 cm
    ("paint horse",           (188, 242)),
    ("rocky mountain",        (188, 235)),
    ("appaloosa",             (188, 238)),
    ("morgan",                (168, 218)),   # 360–480 kg / 142–152 cm
    # ── Vollblut / Araber ──
    ("thoroughbred",          (155, 212)),   # 430–590 kg / 158–168 cm
    ("vollblut",              (155, 212)),
    ("shagya",                (178, 222)),
    ("anglo-araber",          (162, 220)),
    ("araber",                (152, 208)),   # 350–500 kg / 147–160 cm
    # ── Friese / Barock ──
    ("lusitano",              (188, 242)),
    ("andalusier",            (185, 242)),
    ("freiberger",            (198, 268)),
    ("friese",                (205, 268)),
    # ── Warmblut ──
    ("österreichisches",      (182, 238)),
    ("selle français",        (185, 232)),
    ("schwedisches warmblut", (185, 232)),
    ("bayerisches warmblut",  (185, 245)),
    ("trakehner",             (178, 242)),
    ("oldenburger",           (208, 268)),
    ("holsteiner",            (205, 252)),
    ("hannoveraner",          (185, 248)),
    ("westfale",              (185, 248)),
    ("kwpn",                  (185, 248)),
    ("warmblut",              (178, 252)),   # catch-all Warmblut zuletzt
]


def _bewerte_stockmass(rasse: str, gewicht_kg: float, stockmass_cm: float
                       ) -> tuple[str, str]:
    """
    Gibt (Bewertungstext, Hintergrundfarbe-HEX) zurück.
    Körperindex KI = Gewicht(kg) / Stockmaß(m)²
    Leerer String → kein Stockmaß vorhanden.
    """
    if not stockmass_cm or stockmass_cm < 50:
        return "", ""
    ki = gewicht_kg / (stockmass_cm / 100.0) ** 2
    rasse_l = rasse.lower()
    ki_min, ki_max = 170, 238   # Default: Warmblut
    for schluessel, (lo, hi) in _STOCKMASS_REFERENZ:
        if schluessel in rasse_l:
            ki_min, ki_max = lo, hi
            break
    if ki < ki_min * 0.88:
        farbe, icon = "#F8D7DA", "⚠️"
        text = f"{icon} Stark untergewichtig für Rasse (KI {ki:.0f} · Referenz {ki_min}–{ki_max})"
    elif ki < ki_min:
        farbe, icon = "#FFF3CD", "⚠"
        text = f"{icon} Leicht untergewichtig (KI {ki:.0f} · Referenz {ki_min}–{ki_max})"
    elif ki <= ki_max:
        farbe, icon = "#D4EDDA", "✓"
        text = f"{icon} Rassetypisches Normalgewicht (KI {ki:.0f} · Referenz {ki_min}–{ki_max})"
    elif ki <= ki_max * 1.15:
        farbe, icon = "#FFF3CD", "⚠"
        text = f"{icon} Leicht übergewichtig, Adipositas möglich (KI {ki:.0f} · Referenz {ki_min}–{ki_max})"
    else:
        farbe, icon = "#F8D7DA", "⚠️"
        text = f"{icon} Deutlich übergewichtig / Adipositas (KI {ki:.0f} · Referenz {ki_min}–{ki_max})"
    return text, farbe


class RationsView(QWidget):
    def __init__(self):
        super().__init__()
        self._pferde = []
        self._futtermittel = []
        self._heu_qualitaeten = []
        self._rations_positionen = []   # list of (db_row, menge_kg)
        self._aktuelles_pferd = None
        self._aktueller_saison = 'Ganzjahr'
        self._aktueller_status       = "Ist"
        self._aktueller_kommentar    = ""
        self._aktuelles_schema_datum = ""
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(8)

        # ── Kompakte Titelzeile: Titel + Pferd + Bedarf-Info + Export ──
        top_lo = QHBoxLayout()
        top_lo.setSpacing(10)

        titel = QLabel("Rationsrechner")
        titel.setObjectName("section_title")
        top_lo.addWidget(titel)

        top_lo.addWidget(QLabel("Pferd:"))
        self.pferd_combo = QComboBox()
        self.pferd_combo.setMinimumWidth(260)
        self.pferd_combo.currentIndexChanged.connect(self._pferd_gewaehlt)
        top_lo.addWidget(self.pferd_combo)

        self.status_badge = QLabel("")
        self.status_badge.setFixedHeight(24)
        self.status_badge.setContentsMargins(8, 2, 8, 2)
        self.status_badge.setVisible(False)
        top_lo.addWidget(self.status_badge)

        self.bedarf_info = QLabel("")
        self.bedarf_info.setObjectName("info_label")
        top_lo.addWidget(self.bedarf_info, stretch=1)

        timeline_btn_tb = QPushButton("📅 Timeline")
        timeline_btn_tb.setFixedWidth(100)
        timeline_btn_tb.setToolTip(
            "Alle Rationen dieses Pferdes — Ist, Pläne, Archiv.\n"
            "Pläne können hier als Ist übernommen werden.")
        timeline_btn_tb.clicked.connect(self._oeffne_timeline)
        top_lo.addWidget(timeline_btn_tb)

        opt_btn = QPushButton("🔍 Optimierung")
        opt_btn.setFixedWidth(120)
        opt_btn.setStyleSheet(
            "background:#2E4057; color:white; border-radius:4px; padding:3px;"
        )
        opt_btn.clicked.connect(self._oeffne_optimierungsassistent)
        top_lo.addWidget(opt_btn)

        pdf_btn = QPushButton("📄 PDF")
        pdf_btn.setFixedWidth(90)
        pdf_btn.clicked.connect(
            lambda: self._exportieren(
                "vorher_nachher" if self.vn_checkbox.isChecked() else "pdf"))
        xlsx_btn = QPushButton("📊 Excel")
        xlsx_btn.setFixedWidth(90)
        xlsx_btn.clicked.connect(lambda: self._exportieren("xlsx"))
        stall_btn = QPushButton("🐴 Stallzettel")
        stall_btn.setFixedWidth(110)
        stall_btn.clicked.connect(lambda: self._exportieren("stallzettel"))
        self.vn_checkbox = QCheckBox("Vorher/Nachher")
        self.vn_checkbox.setEnabled(False)
        self.vn_checkbox.setToolTip(
            "2-seitiger Vergleich: Ist-Ration vs. Plan-Empfehlung\n"
            "(nur aktiv wenn ein Plan gespeichert ist)")
        top_lo.addWidget(pdf_btn)
        top_lo.addWidget(self.vn_checkbox)
        top_lo.addWidget(xlsx_btn)
        top_lo.addWidget(stall_btn)
        layout.addLayout(top_lo)

        # ── Stockmaß-Bewertung (erscheint wenn Stockmaß hinterlegt) ──
        self.stockmass_label = QLabel("")
        self.stockmass_label.setWordWrap(True)
        self.stockmass_label.setContentsMargins(8, 4, 8, 4)
        self.stockmass_label.setVisible(False)
        layout.addWidget(self.stockmass_label)

        # ── Haupt-Splitter ──
        splitter = QSplitter(Qt.Orientation.Horizontal)

        linke_seite = self._baue_rations_panel()
        splitter.addWidget(linke_seite)

        rechte_seite = self._baue_vergleich_panel()
        splitter.addWidget(rechte_seite)

        splitter.setSizes([420, 820])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        layout.addWidget(splitter, stretch=1)

    def _baue_rations_panel(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 5, 0)
        layout.setSpacing(10)

        # Heu-Gruppe
        heu_group = QGroupBox("Heu")
        heu_lo_v = QVBoxLayout(heu_group)
        heu_lo = QHBoxLayout()

        self.heu_combo = QComboBox()
        self.heu_combo.setMinimumWidth(160)
        self.heu_combo.currentIndexChanged.connect(self._berechne)
        heu_lo.addWidget(QLabel("Qualität:"))
        heu_lo.addWidget(self.heu_combo)

        heu_lo.addWidget(QLabel("Menge:"))
        self.heu_menge = QDoubleSpinBox()
        self.heu_menge.setRange(0, 50)
        self.heu_menge.setSuffix(" kg/Tag")
        self.heu_menge.setSingleStep(0.5)
        self.heu_menge.setValue(8.0)
        self.heu_menge.valueChanged.connect(self._berechne)
        self.heu_menge.valueChanged.connect(self._aktualisiere_heu_hinweis)
        heu_lo.addWidget(self.heu_menge)

        heu_lo.addWidget(QLabel("Mahlzeiten:"))
        self.heu_mahlzeiten_spin = QSpinBox()
        self.heu_mahlzeiten_spin.setRange(1, 6)
        self.heu_mahlzeiten_spin.setValue(2)
        self.heu_mahlzeiten_spin.setSuffix(" ×/Tag")
        self.heu_mahlzeiten_spin.valueChanged.connect(self._aktualisiere_heu_hinweis)
        heu_lo.addWidget(self.heu_mahlzeiten_spin)

        heu_lo.addWidget(QLabel("Verlust:"))
        self.heu_verlust_spin = QDoubleSpinBox()
        self.heu_verlust_spin.setRange(0, 40)
        self.heu_verlust_spin.setSuffix(" %")
        self.heu_verlust_spin.setSingleStep(5.0)
        self.heu_verlust_spin.valueChanged.connect(self._aktualisiere_heu_hinweis)
        self.heu_verlust_spin.valueChanged.connect(self._berechne)
        heu_lo.addWidget(self.heu_verlust_spin)

        heu_lo.addWidget(QLabel("Preis:"))
        self.heu_preis_spin = QDoubleSpinBox()
        self.heu_preis_spin.setRange(0, 5.0)
        self.heu_preis_spin.setDecimals(3)
        self.heu_preis_spin.setSuffix(" €/kg")
        self.heu_preis_spin.setSingleStep(0.01)
        self.heu_preis_spin.setSpecialValueText("– kein Preis –")
        self.heu_preis_spin.setToolTip("Heu-Preis pro kg (optional, für Rationskostenberechnung)")
        self.heu_preis_spin.valueChanged.connect(self._berechne)
        heu_lo.addWidget(self.heu_preis_spin)

        self.heu_hinweis_label = QLabel("")
        self.heu_hinweis_label.setStyleSheet("color: #6C757D; font-size: 11px;")

        heu_lo_v.addLayout(heu_lo)
        heu_lo_v.addWidget(self.heu_hinweis_label)
        layout.addWidget(heu_group)

        # Kraftfutter/Ergänzung hinzufügen
        add_group = QGroupBox("Futtermittel hinzufügen")
        add_lo = QHBoxLayout(add_group)

        self.fm_combo = QComboBox()
        self.fm_combo.setMinimumWidth(220)
        add_lo.addWidget(self.fm_combo)

        add_lo.addWidget(QLabel("Menge:"))
        self.fm_menge = QDoubleSpinBox()
        self.fm_menge.setRange(0.01, 100)
        self.fm_menge.setSuffix(" kg/Tag")
        self.fm_menge.setSingleStep(0.1)
        self.fm_menge.setValue(1.0)
        add_lo.addWidget(self.fm_menge)

        hinzu_btn = QPushButton("Hinzufügen")
        hinzu_btn.clicked.connect(self._position_hinzufuegen)
        add_lo.addWidget(hinzu_btn)
        layout.addWidget(add_group)

        # Rations-Tabelle
        r_label = QLabel("Aktuelle Ration:")
        r_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        layout.addWidget(r_label)

        self.rations_tabelle = QTableWidget(0, 4)
        self.rations_tabelle.setHorizontalHeaderLabels(
            ["Futtermittel", "Menge FM", "TS (kg)", "Menge ändern"])
        self.rations_tabelle.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch)
        self.rations_tabelle.setColumnWidth(1, 90)
        self.rations_tabelle.setColumnWidth(2, 80)
        self.rations_tabelle.setColumnWidth(3, 130)
        self.rations_tabelle.verticalHeader().setDefaultSectionSize(36)
        self.rations_tabelle.setMinimumHeight(100)
        self.rations_tabelle.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.rations_tabelle, stretch=1)

        akt_btn_lo = QHBoxLayout()
        akt_btn_lo.addStretch()
        entf_btn = QPushButton("Entfernen")
        entf_btn.setObjectName("danger_btn")
        entf_btn.clicked.connect(self._position_entfernen)
        akt_btn_lo.addWidget(entf_btn)
        layout.addLayout(akt_btn_lo)

        # ---- Saison-Auswahl ------------------------------------------
        saison_lo = QHBoxLayout()
        saison_lo.setSpacing(4)
        saison_lo.addWidget(QLabel("Saison:"))
        self._saison_gruppe = QButtonGroup(self)
        for label, wert in [("\U0001f33f Ganzjahr", "Ganzjahr"),
                            ("\u2600\ufe0f Sommer",  "Sommer"),
                            ("\u2744\ufe0f Winter",  "Winter")]:
            rb = QRadioButton(label)
            rb.setProperty("saison_wert", wert)
            if wert == 'Ganzjahr':
                rb.setChecked(True)
            self._saison_gruppe.addButton(rb)
            saison_lo.addWidget(rb)
        saison_lo.addStretch()
        self._saison_gruppe.buttonClicked.connect(self._saison_gewechselt)
        layout.addLayout(saison_lo)

        # ---- Ist-Schema-Leiste (zwei Zeilen) --------------------------------
        aktions_lo = QHBoxLayout()

        leeren_btn = QPushButton("↺ Leeren")
        leeren_btn.setToolTip("Ansicht leeren — Schema bleibt gespeichert")
        leeren_btn.clicked.connect(self._ration_leeren)
        aktions_lo.addWidget(leeren_btn)

        aktions_lo.addStretch()

        self.plan_btn = QPushButton("📋 Als Plan speichern")
        self.plan_btn.setStyleSheet(
            "background:#BA7517; color:white; border-radius:4px; padding:4px 10px;")
        self.plan_btn.setToolTip(
            "Speichert die aktuelle Ration als Beratungsempfehlung (Plan).\n"
            "Der Plan wird erst Ist wenn der Besitzer ihn umsetzt.")
        self.plan_btn.clicked.connect(self._plan_speichern)
        aktions_lo.addWidget(self.plan_btn)

        self.ist_btn = QPushButton("💾 Als Ist speichern")
        self.ist_btn.setStyleSheet(
            "background:#1A5C2E; color:white; border-radius:4px; padding:4px 10px;")
        self.ist_btn.setToolTip(
            "Speichert als aktuellen Ist-Zustand.\n"
            "Bisheriger Ist wird archiviert (nicht gelöscht).")
        self.ist_btn.clicked.connect(self._schema_speichern)
        aktions_lo.addWidget(self.ist_btn)

        layout.addLayout(aktions_lo)

        self.schema_info_label = QLabel("Kein Ist-Schema gespeichert")
        self.schema_info_label.setObjectName("info_label")
        layout.addWidget(self.schema_info_label)

        # Summen
        self.summen_label = QLabel("")
        self.summen_label.setObjectName("info_label")
        self.summen_label.setWordWrap(True)
        layout.addWidget(self.summen_label)

        # Monatskosten
        self.kosten_label = QLabel("")
        self.kosten_label.setWordWrap(True)
        self.kosten_label.setStyleSheet(
            "background:#EBF5FB; color:#1A5276; padding:5px 8px; "
            "border-radius:4px; font-size:11px;")
        self.kosten_label.setVisible(False)
        layout.addWidget(self.kosten_label)

        return widget

    def _baue_vergleich_panel(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(5, 0, 0, 0)
        layout.setSpacing(5)

        v_label = QLabel("Nährstoffvergleich: Bedarf vs. Ist")
        v_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        layout.addWidget(v_label)

        self.vergleich_tabelle = QTableWidget(0, 6)
        self.vergleich_tabelle.setHorizontalHeaderLabels(
            ["Parameter", "Einheit", "Bedarf", "Ist", "Differenz", "Diff %"])
        self.vergleich_tabelle.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch)
        self.vergleich_tabelle.setColumnWidth(1, 68)   # Einheit
        self.vergleich_tabelle.setColumnWidth(2, 72)   # Bedarf
        self.vergleich_tabelle.setColumnWidth(3, 72)   # Ist
        self.vergleich_tabelle.setColumnWidth(4, 80)   # Differenz
        self.vergleich_tabelle.setColumnWidth(5, 62)   # Diff %
        self.vergleich_tabelle.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.vergleich_tabelle.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.vergleich_tabelle, stretch=1)

        # Warnungen
        self.warn_label = QLabel("")
        self.warn_label.setWordWrap(True)
        self.warn_label.setTextFormat(Qt.TextFormat.RichText)
        self.warn_label.setStyleSheet(
            "color: #7B2D00; background: #FDECEA; "
            "padding: 10px 12px; border-radius: 4px; "
            "border-left: 4px solid #E74C3C; font-size: 11px;")
        self.warn_label.setVisible(False)
        layout.addWidget(self.warn_label)

        return widget

    # ----------------------------------------------------------------
    # Status-Badge
    # ----------------------------------------------------------------

    def _aktualisiere_status_badge(self, status: str = "Ist"):
        label, bg, fg = STATUS_STIL.get(status, STATUS_STIL["Ist"])
        self.status_badge.setText(label)
        self.status_badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; "
            f"border-radius: 4px; font-weight: bold; font-size: 11px;"
        )
        self.status_badge.setVisible(True)

    def _pruefe_plan_verfuegbar(self):
        """Aktiviert vn_checkbox wenn ein Plan für das aktuelle Pferd/Saison existiert."""
        if not self._aktuelles_pferd:
            self.vn_checkbox.setEnabled(False)
            self.vn_checkbox.setChecked(False)
            return
        timeline = database.lade_rations_timeline(
            self._aktuelles_pferd["id"], self._aktueller_saison)
        hat_plan = any(e.get("status") == "Plan" for e in timeline)
        self.vn_checkbox.setEnabled(hat_plan)
        if not hat_plan:
            self.vn_checkbox.setChecked(False)

    # ----------------------------------------------------------------
    # Datenladen
    # ----------------------------------------------------------------

    def lade_pferde(self):
        """Muss aufgerufen werden wenn Tab aktiviert wird."""
        self._pferde = database.alle_pferde_mit_kunden()
        self.pferd_combo.blockSignals(True)
        self.pferd_combo.clear()
        self.pferd_combo.addItem("– Pferd auswählen –", None)
        for p in self._pferde:
            self.pferd_combo.addItem(
                f"{p['name']} ({p['kunden_name']}, {p['gewicht_kg']:.0f} kg)",
                p["id"])
        self.pferd_combo.blockSignals(False)

        # Futtermittel laden
        self._futtermittel = database.alle_futtermittel()
        self.fm_combo.clear()
        for fm in self._futtermittel:
            self.fm_combo.addItem(
                f"{fm['name']}" + (f" ({fm.get('hersteller','')})" if fm.get("hersteller") else ""),
                fm)

        # Heu laden
        self._heu_qualitaeten = database.heu_qualitaeten()
        self.heu_combo.clear()
        for h in self._heu_qualitaeten:
            self.heu_combo.addItem(h["bezeichnung"], h)

    def _pferd_gewaehlt(self):
        idx = self.pferd_combo.currentIndex()
        if idx <= 0:
            self._aktuelles_pferd = None
            return

        pid = self.pferd_combo.currentData()
        self._aktuelles_pferd = next((p for p in self._pferde if p["id"] == pid), None)

        if self._aktuelles_pferd:
            p = self._aktuelles_pferd
            diag = [d.strip() for d in (p.get("diagnosen") or "").split(",") if d.strip()]
            info = (f"GfE-Bedarf berechnet | {p['rasse_typ']} | "
                    f"{', '.join(diag) if diag else 'Keine Diagnosen'}")
            self.bedarf_info.setText(info)
            # Stockmaß-Bewertung
            sm = p.get("stockmass_cm") or 0
            bewertung, farbe = _bewerte_stockmass(
                p.get("rasse_typ", ""), p["gewicht_kg"], sm)
            if bewertung:
                self.stockmass_label.setText(
                    f"📏 Stockmaß {sm:.1f} cm | {bewertung}  "
                    f"<span style='color:#666;font-size:10px;'>"
                    f"(KI = Gewicht/Stockmaß² – rassetypischer Referenzbereich)</span>")
                self.stockmass_label.setStyleSheet(
                    f"background:{farbe}; padding:4px 8px; border-radius:4px; font-size:11px;")
                self.stockmass_label.setVisible(True)
            else:
                self.stockmass_label.setVisible(False)
            self._lade_schema_fuer_pferd(pid)
            self._berechne()
            self._pruefe_plan_verfuegbar()

    # ----------------------------------------------------------------
    # Ist-Schema: speichern / leeren / laden
    # ----------------------------------------------------------------

    def _saison_gewechselt(self, button):
        """Wird aufgerufen wenn ein anderer Saison-Radiobutton geklickt wird."""
        neue_saison = button.property("saison_wert")
        if neue_saison == self._aktueller_saison:
            return
        self._aktueller_saison = neue_saison
        if self._aktuelles_pferd:
            self._lade_schema_fuer_pferd(self._aktuelles_pferd["id"])
            self._berechne()

    def _schema_speichern(self):
        """Speichert die aktuelle Ration dauerhaft als Ist-Schema (je Saison getrennt)."""
        if not self._aktuelles_pferd:
            QMessageBox.information(self, "Hinweis", "Bitte zuerst ein Pferd auswählen.")
            return
        from PyQt6.QtWidgets import QInputDialog
        kommentar, ok = QInputDialog.getText(
            self, "Ist-Schema speichern",
            "Begründung / Anmerkung (optional):\n"
            "(z.B. 'Ersterfassung', 'neuer Heu-Lieferant', 'nach Blutbild 03/2026')")
        kommentar = kommentar if ok else ""
        heu_q    = self.heu_combo.currentData()
        heu_id   = heu_q["id"] if heu_q else None
        heu_menge = self.heu_menge.value()
        positionen = [(fm["id"], menge) for fm, menge in self._rations_positionen]
        database.speichere_ist_schema(
            self._aktuelles_pferd["id"], heu_id, heu_menge, positionen,
            heu_mahlzeiten=self.heu_mahlzeiten_spin.value(),
            heu_verlust_pct=self.heu_verlust_spin.value(),
            saison=self._aktueller_saison,
            heu_preis_kg=self.heu_preis_spin.value(),
            kommentar=kommentar)

        # Verlaufs-Snapshot anlegen
        if hasattr(self, "_letzter_bedarf") and hasattr(self, "_letztes_ist"):
            import dataclasses
            try:
                database.speichere_rations_snapshot(
                    pferd_id         = self._aktuelles_pferd["id"],
                    saison           = self._aktueller_saison,
                    heu_menge        = heu_menge,
                    heu_qualitaet_id = heu_id,
                    positionen       = positionen,
                    bedarf_dict      = dataclasses.asdict(self._letzter_bedarf),
                    ist_dict         = dataclasses.asdict(self._letztes_ist),
                )
            except Exception as e:
                import logging
                logging.getLogger(__name__).exception("Verlaufs-Snapshot fehlgeschlagen")

        jetzt = datetime.now().strftime("%d.%m.%Y %H:%M")
        saison_lbl = {'Sommer': '\u2600\ufe0f Sommer', 'Winter': '\u2744\ufe0f Winter'}.get(
            self._aktueller_saison, '\U0001f33f Ganzjahr')
        self._aktueller_status       = "Ist"
        self._aktueller_kommentar    = kommentar
        self._aktuelles_schema_datum = datetime.now().isoformat()
        self._aktualisiere_status_badge("Ist")
        komm_str = f" — {kommentar}" if kommentar else ""
        self.schema_info_label.setText(
            f"{STATUS_STIL['Ist'][0]}  {saison_lbl} vom {jetzt}{komm_str}")
        QMessageBox.information(
            self, "Gespeichert",
            f"Ist-Schema ({saison_lbl}) für \u201e{self._aktuelles_pferd['name']}\u201c gespeichert.\n"
            "Es wird beim nächsten Öffnen automatisch geladen.")

    def _ration_leeren(self):
        """Leert die Ration in der Ansicht; gespeichertes Schema bleibt in der DB."""
        self._rations_positionen.clear()
        self._aktualisiere_rations_tabelle()
        self.heu_menge.setValue(8.0)
        self.heu_mahlzeiten_spin.setValue(2)
        self.heu_verlust_spin.setValue(0.0)
        self.heu_preis_spin.setValue(0.0)
        self._aktualisiere_heu_hinweis()
        self._berechne()

    def _oeffne_verlauf(self):
        if not self._aktuelles_pferd:
            return
        verlauf = database.lade_rations_verlauf(self._aktuelles_pferd["id"])
        if not verlauf:
            QMessageBox.information(self, "Verlauf", "Noch kein Verlauf gespeichert.")
            return
        from views.verlauf_view import VerlaufDialog
        dlg = VerlaufDialog(verlauf, parent=self)
        dlg.exec()

    def _plan_speichern(self):
        if not self._aktuelles_pferd:
            QMessageBox.information(self, "Hinweis", "Bitte zuerst ein Pferd auswählen.")
            return
        from PyQt6.QtWidgets import QInputDialog
        kommentar, ok = QInputDialog.getText(
            self, "Plan speichern",
            "Begründung / Anmerkung (optional):\n"
            "(z.B. 'Se-Defizit ergänzt', 'Energie reduziert', 'Heu-Lieferant gewechselt')")
        if not ok:
            return
        heu_q  = self.heu_combo.currentData()
        heu_id = heu_q["id"] if heu_q else None
        positionen = [(fm["id"], menge) for fm, menge in self._rations_positionen]
        plan_id = database.speichere_plan(
            pferd_id         = self._aktuelles_pferd["id"],
            heu_qualitaet_id = heu_id,
            heu_menge_kg     = self.heu_menge.value(),
            positionen       = positionen,
            saison           = self._aktueller_saison,
            heu_mahlzeiten   = self.heu_mahlzeiten_spin.value(),
            heu_verlust_pct  = self.heu_verlust_spin.value(),
            heu_preis_kg     = self.heu_preis_spin.value(),
            kommentar        = kommentar or "",
        )
        self._aktueller_status       = "Plan"
        self._aktueller_kommentar    = kommentar or ""
        self._aktuelles_schema_datum = datetime.now().isoformat()
        self._aktualisiere_status_badge("Plan")
        QMessageBox.information(
            self, "Plan gespeichert",
            f"Plan-Ration gespeichert (ID {plan_id}).\n\n"
            "Wenn der Besitzer die Änderungen umsetzt:\n"
            "Timeline öffnen → Plan auswählen → 'Als Ist übernehmen'.")
        self._pruefe_plan_verfuegbar()

    def _oeffne_timeline(self):
        if not self._aktuelles_pferd:
            return
        try:
            from views.timeline_view import TimelineDialog
            dlg = TimelineDialog(
                pferd  = self._aktuelles_pferd,
                saison = self._aktueller_saison,
                parent = self,
            )
            dlg.exec()
            if hasattr(dlg, 'gewaehlte_ration_id') and dlg.gewaehlte_ration_id:
                self._lade_ration_aus_id(dlg.gewaehlte_ration_id)
        except Exception as e:
            import traceback
            log.exception("Timeline-Dialog fehlgeschlagen")
            QMessageBox.critical(
                self, "Fehler in Timeline",
                f"Die Timeline konnte nicht geöffnet werden:\n\n"
                f"{type(e).__name__}: {e}\n\n"
                f"Details wurden in die Fehlerprotokolldatei geschrieben.")

    def _lade_ration_aus_id(self, ration_id: int):
        """Lädt eine beliebige Ration (Ist/Plan/Archiv) in den Rationsrechner."""
        schema = database.lade_ist_schema_by_id(ration_id)
        if not schema:
            return
        ration = schema["ration"]

        self.heu_menge.blockSignals(True)
        self.heu_menge.setValue(ration.get("heu_menge_kg") or 0.0)
        self.heu_menge.blockSignals(False)

        self.heu_mahlzeiten_spin.blockSignals(True)
        self.heu_mahlzeiten_spin.setValue(ration.get("heu_mahlzeiten") or 2)
        self.heu_mahlzeiten_spin.blockSignals(False)
        self.heu_verlust_spin.blockSignals(True)
        self.heu_verlust_spin.setValue(ration.get("heu_verlust_pct") or 0.0)
        self.heu_verlust_spin.blockSignals(False)
        self.heu_preis_spin.blockSignals(True)
        self.heu_preis_spin.setValue(ration.get("heu_preis_kg") or 0.0)
        self.heu_preis_spin.blockSignals(False)
        self._aktualisiere_heu_hinweis()

        if schema["heu"]:
            idx = self.heu_combo.findText(schema["heu"]["bezeichnung"])
            if idx >= 0:
                self.heu_combo.blockSignals(True)
                self.heu_combo.setCurrentIndex(idx)
                self.heu_combo.blockSignals(False)

        self._rations_positionen.clear()
        for pos in schema["positionen"]:
            fm = {k: v for k, v in pos.items() if k != "_menge_kg"}
            self._rations_positionen.append((fm, pos["_menge_kg"]))

        self._aktualisiere_rations_tabelle()
        self._berechne()

    def _lade_schema_fuer_pferd(self, pferd_id: int):
        """Lädt das gespeicherte Ist-Schema für die aktuelle Saison und befüllt Heu + Positionen."""
        schema = database.lade_ist_schema(pferd_id, saison=self._aktueller_saison)
        if not schema:
            self.schema_info_label.setText("Kein Ist-Schema gespeichert")
            self._rations_positionen.clear()
            self._aktualisiere_rations_tabelle()
            return

        ration = schema["ration"]

        # Heu-Menge
        heu_menge = ration.get("heu_menge_kg") or 0.0
        self.heu_menge.blockSignals(True)
        self.heu_menge.setValue(heu_menge)
        self.heu_menge.blockSignals(False)

        # Heu-Mahlzeiten und Verlust
        self.heu_mahlzeiten_spin.blockSignals(True)
        self.heu_mahlzeiten_spin.setValue(ration.get("heu_mahlzeiten") or 2)
        self.heu_mahlzeiten_spin.blockSignals(False)
        self.heu_verlust_spin.blockSignals(True)
        self.heu_verlust_spin.setValue(ration.get("heu_verlust_pct") or 0.0)
        self.heu_verlust_spin.blockSignals(False)
        self.heu_preis_spin.blockSignals(True)
        self.heu_preis_spin.setValue(ration.get("heu_preis_kg") or 0.0)
        self.heu_preis_spin.blockSignals(False)
        self._aktualisiere_heu_hinweis()

        # Heu-Qualit\u00e4t
        if schema["heu"]:
            idx = self.heu_combo.findText(schema["heu"]["bezeichnung"])
            if idx >= 0:
                self.heu_combo.blockSignals(True)
                self.heu_combo.setCurrentIndex(idx)
                self.heu_combo.blockSignals(False)

        # Futtermittel-Positionen
        self._rations_positionen.clear()
        fm_lookup = {fm["id"]: fm for fm in self._futtermittel}
        for pos in schema["positionen"]:
            fm_data = fm_lookup.get(pos["id"])
            if fm_data:
                self._rations_positionen.append((fm_data, pos["_menge_kg"]))
        self._aktualisiere_rations_tabelle()

        # Info-Label: Datum leserlich formatieren
        datum_roh = ration.get("geaendert_am", "")[:16].replace("T", " ")
        try:
            dt    = datetime.strptime(datum_roh, "%Y-%m-%d %H:%M")
            datum = dt.strftime("%d.%m.%Y %H:%M")
        except Exception:
            datum = datum_roh
        saison_lbl = {'Sommer': '\u2600\ufe0f Sommer', 'Winter': '\u2744\ufe0f Winter'}.get(
            ration.get('saison', 'Ganzjahr'), '\U0001f33f Ganzjahr')
        status    = ration.get("status", "Ist")
        kommentar = ration.get("kommentar", "") or ""
        komm_str  = f" — {kommentar}" if kommentar else ""
        self.schema_info_label.setText(
            f"{STATUS_STIL.get(status, STATUS_STIL['Ist'])[0]}  "
            f"{saison_lbl} vom {datum}{komm_str}"
        )
        self._aktueller_status       = status
        self._aktueller_kommentar    = kommentar
        self._aktuelles_schema_datum = ration.get("geaendert_am", "")
        self._aktualisiere_status_badge(status)

    # ----------------------------------------------------------------
    # Positions-Management
    # ----------------------------------------------------------------

    def _position_hinzufuegen(self):
        fm_daten = self.fm_combo.currentData()
        if not fm_daten:
            return
        menge = self.fm_menge.value()
        self._rations_positionen.append((fm_daten, menge))
        self._aktualisiere_rations_tabelle()
        self._berechne()

    def _position_entfernen(self):
        row = self.rations_tabelle.currentRow()
        if 0 <= row < len(self._rations_positionen):
            self._rations_positionen.pop(row)
            self._aktualisiere_rations_tabelle()
            self._berechne()

    def _aktualisiere_rations_tabelle(self):
        self.rations_tabelle.setRowCount(0)
        for fm_daten, menge_kg in self._rations_positionen:
            row = self.rations_tabelle.rowCount()
            self.rations_tabelle.insertRow(row)
            self.rations_tabelle.setRowHeight(row, 36)
            self.rations_tabelle.setItem(row, 0, QTableWidgetItem(fm_daten["name"]))
            self.rations_tabelle.setItem(row, 1, QTableWidgetItem(f"{menge_kg:.2f} kg"))
            tm = menge_kg * (1 - (fm_daten.get("wassergehalt_pct") or 12) / 100)
            self.rations_tabelle.setItem(row, 2, QTableWidgetItem(f"{tm:.2f} kg"))
            # SpinBox zum direkten Ändern der Menge
            edit_spin = QDoubleSpinBox()
            edit_spin.setRange(0.01, 100)
            edit_spin.setValue(menge_kg)
            edit_spin.setSuffix(" kg")
            edit_spin.setMinimumHeight(28)
            idx = row
            edit_spin.valueChanged.connect(
                lambda v, i=idx: self._menge_aendern(i, v))
            self.rations_tabelle.setCellWidget(row, 3, edit_spin)

    def _menge_aendern(self, idx: int, wert: float):
        if 0 <= idx < len(self._rations_positionen):
            fm, _ = self._rations_positionen[idx]
            self._rations_positionen[idx] = (fm, wert)
            tm = wert * (1 - (fm.get("wassergehalt_pct") or 12) / 100)
            self.rations_tabelle.setItem(idx, 1, QTableWidgetItem(f"{wert:.2f} kg"))
            self.rations_tabelle.setItem(idx, 2, QTableWidgetItem(f"{tm:.2f} kg"))
            self._berechne()

    # ----------------------------------------------------------------
    # Berechnung
    # ----------------------------------------------------------------

    def _aktualisiere_heu_hinweis(self):
        """Aktualisiert den Hinweistext unter den Heu-Spinboxen."""
        menge     = self.heu_menge.value()
        mahlzeiten = self.heu_mahlzeiten_spin.value()
        verlust   = self.heu_verlust_spin.value()
        aufgenommen = menge * (1.0 - verlust / 100.0)
        je_mahlzeit = menge / mahlzeiten if mahlzeiten > 0 else menge
        self.heu_hinweis_label.setText(
            f"→ {je_mahlzeit:.1f} kg/Mahlzeit  |  "
            f"aufgen.: {aufgenommen:.1f} kg FM  ({aufgenommen * 0.88:.1f} kg TS)"
        )

    def _berechne(self):
        if not self._aktuelles_pferd:
            return

        p = self._aktuelles_pferd
        diag = [d.strip() for d in (p.get("diagnosen") or "").split(",") if d.strip()]

        pferde_param = PferdeParameter(
            gewicht_kg           = p["gewicht_kg"],
            alter_jahre          = p["alter_jahre"],
            rasse_typ            = p.get("rasse_typ") or "Warmblut",
            nutzung              = p.get("nutzung") or "Freizeit",
            geschlecht           = p.get("geschlecht") or "Stute",
            traechtigkeit        = p.get("traechtigkeit") or 0,
            laktation            = p.get("laktation") or 0,
            diagnosen            = diag,
            override_energie_mj  = p.get("override_energie_mj") or None,
            override_rp_g        = p.get("override_rp_g") or None,
            override_selen_mg    = p.get("override_selen_mg") or None,
            override_nsc_max_pct = p.get("override_nsc_max_pct") or None,
            override_begruendung = p.get("override_begruendung") or None,
            raufutter_min_kg     = p.get("raufutter_min_kg") or None,
            bcs                  = p.get("bcs") or None,
            weide_typ            = p.get("weide_typ") or "Kein_Weidegang",
            weide_stunden        = p.get("weide_stunden") or 0.0,
        )

        bedarf = berechne_bedarf(pferde_param)

        # Positions aufbauen
        positionen = []

        # Heu
        heu_q     = self.heu_combo.currentData()
        heu_menge = self.heu_menge.value()
        verlust_pct = self.heu_verlust_spin.value()
        if heu_q and heu_menge > 0:
            positionen.append(heu_als_position(heu_q, heu_menge, verlust_pct))

        # Kraftfutter etc.
        for fm_daten, menge_kg in self._rations_positionen:
            positionen.append(position_aus_db_row(fm_daten, menge_kg))

        ist = berechne_ration(positionen)
        diff = berechne_differenz(ist, bedarf, diag)

        # Summen-Info
        gesamt_fm = heu_menge + sum(m for _, m in self._rations_positionen)
        self.summen_label.setText(
            f"Gesamt FM: {gesamt_fm:.1f} kg/Tag | "
            f"TS: {ist.trockenmasse_kg:.2f} kg/Tag | "
            f"Energie: {ist.energie_mj:.1f} MJ/Tag")

        # Kosten
        kosten_tag = 0.0
        kosten_details = []
        heu_preis = self.heu_preis_spin.value()
        if heu_preis > 0 and heu_menge > 0:
            k = heu_menge * heu_preis
            kosten_tag += k
            kosten_details.append(f"Heu {k:.2f} €/Tag")
        for fm_daten, menge_kg in self._rations_positionen:
            preis = fm_daten.get("preis_pro_kg") or 0.0
            if preis > 0:
                k = menge_kg * preis
                kosten_tag += k
                kosten_details.append(f"{fm_daten['name']} {k:.2f} €/Tag")
        if kosten_tag > 0:
            detail_str = "  |  ".join(kosten_details)
            self.kosten_label.setText(
                f"💰 Rationskosten:  {kosten_tag:.2f} €/Tag  ·  "
                f"~{kosten_tag * 30:.2f} €/Monat  ·  "
                f"~{kosten_tag * 365:.0f} €/Jahr\n"
                f"  {detail_str}")
            self.kosten_label.setVisible(True)
        else:
            self.kosten_label.setVisible(False)

        # Vergleichstabelle aktualisieren
        self._befuelle_vergleich(bedarf, ist, diff)

        # Warnungen + Steuerpunkt-Hinweise
        hinweise = self._baue_steuerpunkt_hinweise(bedarf, ist, diff, positionen, diag)

        # Weide-NSC-Warnung
        if bedarf.weide_warnung and bedarf.weide_nsc_hinweis_g > 0:
            nsc_g = bedarf.weide_nsc_hinweis_g
            diag_str = ', '.join(diag)
            hinweise.insert(0,
                f"<b>⚠ Weide-NSC-Hinweis:</b> Bei {p.get('weide_stunden', 0):.1f} h Weidegang "
                f"nimmt das Pferd geschätzt <b>{nsc_g:.0f} g NSC</b> zusätzlich auf "
                f"(~20% NSC in Weidegras, 2 kg TS/h).<br>"
                f"&nbsp;&nbsp;Diagnose: {diag_str} → Weidezeit einschränken oder "
                f"nur frühmorgens nach Frost."
            )

        # Vollständigkeits-Check der Futtermittel in der Ration
        unvollstaendige = [
            fm["name"] for fm, _ in self._rations_positionen
            if not fm.get("analyse_vollstaendig") and not database.ist_analyse_vollstaendig(fm)
        ]
        if unvollstaendige:
            hinweise.append(
                f"<b>ℹ Unvollständige Analysedaten:</b> "
                f"{', '.join(unvollstaendige)}<br>"
                f"&nbsp;&nbsp;Spurenelemente dieser Produkte fehlen — "
                f"Unterversorgung kann unterschätzt sein."
            )

        if hinweise:
            html = (
                "<style>p{margin:0 0 6px 0;}</style>"
                + "<br>".join(hinweise)
            )
            self.warn_label.setText(html)
            self.warn_label.setTextFormat(Qt.TextFormat.RichText)
            self.warn_label.setVisible(True)
        else:
            self.warn_label.setVisible(False)

        # Speichern für Export
        self._letzter_bedarf   = bedarf
        self._letztes_ist      = ist
        self._letzter_diff     = diff
        self._letzte_positionen= positionen

    # ----------------------------------------------------------------
    # Steuerpunkt-Analyse (Überschreitungen)
    # ----------------------------------------------------------------

    def _baue_steuerpunkt_hinweise(self, bedarf, ist, diff, positionen, diag=None) -> list[str]:
        """
        Analysiert Über- und Unterversorgungen und gibt strukturierte HTML-Hinweise zurück.
        Identifiziert den Hauptverursacher und berechnet eine konkrete Mengenempfehlung.
        """
        hinweise = []

        def beitraege(fn):
            """fn(pos, tm_kg) → float. Gibt sortierte Liste (name, beitrag, aufgen_kg, verabrcht_kg)."""
            result = []
            for pos in positionen:
                tm = pos.menge_kg * (1 - pos.wassergehalt_pct / 100)
                b = fn(pos, tm)
                mv = pos.menge_verabreicht_kg if pos.menge_verabreicht_kg > 0 else pos.menge_kg
                result.append((pos.name, b, pos.menge_kg, mv))
            result.sort(key=lambda x: x[1], reverse=True)
            return result

        def empfehlung(top_name, top_b, top_aufgen, top_verabrcht, ist_wert, ziel):
            """Berechnet konkrete Mengenempfehlung für den Top-Verursacher."""
            if top_aufgen <= 0 or top_b <= 0:
                return f'Menge von "{top_name}" reduzieren'
            kg_reduz = (ist_wert - ziel) / (top_b / top_aufgen)
            if top_verabrcht > top_aufgen:
                kg_reduz *= top_verabrcht / top_aufgen
            neue = max(0.1, top_verabrcht - kg_reduz)
            return (f'"{top_name}" von {top_verabrcht:.1f} kg '
                    f'auf ca. <b>{neue:.1f} kg/Tag</b> reduzieren')

        def anteil_txt(b, gesamt):
            if gesamt > 0:
                return f"{b / gesamt * 100:.0f}%"
            return "–"

        # ── Energie ─────────────────────────────────────────────────
        if bedarf.energie_mj > 0 and ist.energie_mj > bedarf.energie_mj * 1.15:
            pct = (ist.energie_mj / bedarf.energie_mj - 1) * 100
            bs = beitraege(lambda p, tm: tm * p.energie_mj_me)
            n, b, ma, mv = bs[0]
            hinweise.append(
                f"<b>⚠ Energie +{pct:.0f}%</b> "
                f"({ist.energie_mj:.1f} MJ, Bedarf {bedarf.energie_mj:.1f} MJ/Tag)<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i> "
                f"({anteil_txt(b, ist.energie_mj)} der Energiezufuhr)<br>"
                f"&nbsp;&nbsp;→ {empfehlung(n, b, ma, mv, ist.energie_mj, bedarf.energie_mj)}")

        # ── Protein (GfE: pcv XP) ───────────────────────────────────
        if bedarf.pcv_xp_g > 0 and ist.pcv_xp_g > bedarf.pcv_xp_g * 1.35:
            pct = (ist.pcv_xp_g / bedarf.pcv_xp_g - 1) * 100
            bs = beitraege(lambda p, tm: tm * pcv_xp_je_kg_ts(p)[0] * 10)
            n, b, ma, mv = bs[0]
            hinweise.append(
                f"<b>⚠ pcv XP +{pct:.0f}%</b> "
                f"({ist.pcv_xp_g:.0f} g, Bedarf {bedarf.pcv_xp_g:.0f} g/Tag, GfE)<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i> "
                f"({anteil_txt(b, ist.pcv_xp_g)} der Proteinzufuhr)<br>"
                f"&nbsp;&nbsp;→ {empfehlung(n, b, ma, mv, ist.pcv_xp_g, bedarf.pcv_xp_g)}")

        # ── Calcium ─────────────────────────────────────────────────
        if bedarf.calcium_g > 0 and ist.calcium_g > bedarf.calcium_g * 2.0:
            pct = (ist.calcium_g / bedarf.calcium_g - 1) * 100
            bs = beitraege(lambda p, tm: tm * p.calcium_g)
            n, b, ma, mv = bs[0]
            hinweise.append(
                f"<b>⚠ Calcium +{pct:.0f}%</b> "
                f"– kann Phosphor- und Magnesium-Aufnahme hemmen<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i> "
                f"({anteil_txt(b, ist.calcium_g)} der Ca-Zufuhr)<br>"
                f"&nbsp;&nbsp;→ {empfehlung(n, b, ma, mv, ist.calcium_g, bedarf.calcium_g)}")

        # ── Phosphor ────────────────────────────────────────────────
        if bedarf.phosphor_g > 0 and ist.phosphor_g > bedarf.phosphor_g * 1.8:
            pct = (ist.phosphor_g / bedarf.phosphor_g - 1) * 100
            bs = beitraege(lambda p, tm: tm * p.phosphor_g)
            n, b, ma, mv = bs[0]
            hinweise.append(
                f"<b>⚠ Phosphor +{pct:.0f}%</b> "
                f"– Kalzium-Phosphor-Verhältnis prüfen<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i><br>"
                f"&nbsp;&nbsp;→ {empfehlung(n, b, ma, mv, ist.phosphor_g, bedarf.phosphor_g)}")

        # ── Selen ───────────────────────────────────────────────────
        if bedarf.selen_mg > 0 and ist.selen_mg > bedarf.selen_mg * 1.5:
            pct = (ist.selen_mg / bedarf.selen_mg - 1) * 100
            bs = beitraege(lambda p, tm: tm * p.selen_mg)
            n, b, ma, mv = bs[0]
            hinweise.append(
                f"<b>⚠ Selen +{pct:.0f}%</b> "
                f"– <b>Vorsicht:</b> enger therapeutischer Bereich, "
                f"Toxizität möglich!<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i><br>"
                f"&nbsp;&nbsp;→ {empfehlung(n, b, ma, mv, ist.selen_mg, bedarf.selen_mg)}")

        # ── Ca:P-Verhältnis ─────────────────────────────────────────
        cap = ist.calcium_g / ist.phosphor_g if ist.phosphor_g > 0 else 0.0
        if ist.phosphor_g > 0 and cap < 1.2:
            hinweise.append(
                f"<b>⚠ Ca:P-Verhältnis kritisch ({cap:.2f}:1)</b> "
                f"– Phosphor überwiegt Calcium. "
                f"Knochensubstanz und Ca-Resorption gefährdet.<br>"
                f"&nbsp;&nbsp;→ Calciumquelle ergänzen oder Phosphorlieferanten reduzieren")
        elif ist.phosphor_g > 0 and cap > 3.5:
            hinweise.append(
                f"<b>⚠ Ca:P-Verhältnis sehr hoch ({cap:.2f}:1)</b> "
                f"– Überschuss an Calcium hemmt Phosphor- und Mg-Aufnahme.<br>"
                f"&nbsp;&nbsp;→ Calciumreiche Futtermittel (Luzerne, Kalk) reduzieren")

        # ── Kupfer ──────────────────────────────────────────────────
        if bedarf.kupfer_mg > 0 and ist.kupfer_mg > bedarf.kupfer_mg * 2.5:
            pct = (ist.kupfer_mg / bedarf.kupfer_mg - 1) * 100
            bs = beitraege(lambda p, tm: tm * p.kupfer_mg)
            n, b, ma, mv = bs[0]
            hinweise.append(
                f"<b>⚠ Kupfer +{pct:.0f}%</b> "
                f"– kann bei empfindlichen Rassen akkumulieren<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i><br>"
                f"&nbsp;&nbsp;→ {empfehlung(n, b, ma, mv, ist.kupfer_mg, bedarf.kupfer_mg)}")

        # ── Zink ────────────────────────────────────────────────────
        if bedarf.zink_mg > 0 and ist.zink_mg > bedarf.zink_mg * 3.0:
            pct = (ist.zink_mg / bedarf.zink_mg - 1) * 100
            bs = beitraege(lambda p, tm: tm * p.zink_mg)
            n, b, ma, mv = bs[0]
            hinweise.append(
                f"<b>⚠ Zink +{pct:.0f}%</b> "
                f"– hohe Zinkmengen beeinflussen Kupfer-Absorption<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i><br>"
                f"&nbsp;&nbsp;→ {empfehlung(n, b, ma, mv, ist.zink_mg, bedarf.zink_mg)}")

        # ── TS-Überschreitung (Interpretation) ──────────────────────
        if diff.ts_ueberschreitung_pct > 120:
            hinweise.append(
                f"<b>ℹ Hohe Trockenmasse-Aufnahme "
                f"({diff.ts_ueberschreitung_pct:.0f}% des Richtwerts)</b><br>"
                f"&nbsp;&nbsp;Erhöhte Absolut-Werte bei Mineralstoffen können "
                f"ein reines Mengenproblem sein – bitte Ca/P/Mg verhältnismäßig beurteilen.")

        # ── NSC / Stärke ────────────────────────────────────────────
        if diff.nsc_uebersteigt_limit:
            bs = beitraege(lambda p, tm: tm * p.nsc_pct * 10)
            n = bs[0][0] if bs else "–"
            hinweise.append(
                f"<b>⚠ NSC-Limit überschritten</b> "
                f"({ist.nsc_pct_von_ts:.1f}% TS, Limit {bedarf.nsc_max_pct:.0f}%)<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i><br>"
                f"&nbsp;&nbsp;→ Zucker-/stärkereiche Futtermittel reduzieren oder ersetzen")

        if diff.staerke_uebersteigt_limit:
            bs = beitraege(lambda p, tm: tm * p.staerke_pct * 10)
            n = bs[0][0] if bs else "–"
            hinweise.append(
                f"<b>⚠ Stärke-Limit überschritten</b> "
                f"({ist.staerke_pct_von_ts:.1f}% TS, Limit {bedarf.stärke_max_pct:.0f}%)<br>"
                f"&nbsp;&nbsp;Hauptverursacher: <i>{n}</i><br>"
                f"&nbsp;&nbsp;→ Stärkereiche Futtermittel (Getreide, Kraftfutter) reduzieren")

        # ── Kalium (EMS/PPID) ───────────────────────────────────────
        kalium_ist = getattr(ist, "kalium_g", 0.0) or 0.0
        kalium_bed = getattr(bedarf, "kalium_g", 0.0) or 0.0
        _diag = diag or []
        if kalium_bed > 0 and kalium_ist > kalium_bed * 2.5:
            if any(d in _diag for d in ("EMS", "Cushing")):
                hinweise.append(
                    f"<b>ℹ Kalium stark erhöht ({kalium_ist:.0f} g/Tag, "
                    f"Bedarf {kalium_bed:.0f} g/Tag)</b><br>"
                    f"&nbsp;&nbsp;Bei EMS/PPID: K:Mg-Verhältnis beachten. "
                    f"Weidegras und Heu oft kaliumreich.")

        return hinweise

    # ----------------------------------------------------------------
    # Nährstoffvergleich befüllen
    # ----------------------------------------------------------------

    def _befuelle_vergleich(self, bedarf, ist, diff):
        # Aminosäuren: fehlen Werte einzelner Futtermittel, ist der Ist-Wert
        # nur eine Untergrenze → in der Bezeichnung kennzeichnen.
        unvollst = set(getattr(ist, "unvollstaendige_felder", []) or [])
        lys_name = "Lysin (unvollst. ≥)" if "lysin_g" in unvollst else "Lysin"
        met_name = "Methionin (unvollst. ≥)" if "methionin_g" in unvollst else "Methionin"
        pcv_name = ("pcv XP (GfE, geschätzt)" if getattr(ist, "pcv_xp_geschaetzt", None)
                    else "pcv XP (GfE)")
        kennzahlen = [
            ("Trockenmasse", "kg/Tag",  bedarf.trockenmasse_kg, ist.trockenmasse_kg),
            ("Energie",      "MJ/Tag",  bedarf.energie_mj,      ist.energie_mj),
            (pcv_name,       "g/Tag",   bedarf.pcv_xp_g,        ist.pcv_xp_g),
            ("Rohprotein (NRC, Orient.)", "g/Tag", bedarf.rp_g, ist.rohprotein_g),
            (lys_name,       "g/Tag",   bedarf.lysin_g,         ist.lysin_g),
            (met_name,       "g/Tag",   bedarf.methionin_g,     ist.methionin_g),
            ("Rohfett",      "g/Tag",   None,                   ist.rohfett_g),
            ("Rohfaser",     "g/Tag",   None,                   ist.rohfaser_g),
            ("Stärke",       "% TS",    bedarf.stärke_max_pct,  ist.staerke_pct_von_ts),
            ("NSC",          "% TS",    bedarf.nsc_max_pct,     ist.nsc_pct_von_ts),
            (None, None, None, None),   # Trennzeile
            ("Calcium",      "g/Tag",   bedarf.calcium_g,       ist.calcium_g),
            ("Phosphor",     "g/Tag",   bedarf.phosphor_g,      ist.phosphor_g),
            ("Magnesium",    "g/Tag",   bedarf.magnesium_g,     ist.magnesium_g),
            ("Natrium",      "g/Tag",   bedarf.natrium_g,       ist.natrium_g),
            ("Kalium",       "g/Tag",   bedarf.kalium_g,        ist.kalium_g),
            (None, None, None, None),
            ("Kupfer",       "mg/Tag",  bedarf.kupfer_mg,       ist.kupfer_mg),
            ("Zink",         "mg/Tag",  bedarf.zink_mg,         ist.zink_mg),
            ("Mangan",       "mg/Tag",  bedarf.mangan_mg,       ist.mangan_mg),
            ("Eisen",        "mg/Tag",  bedarf.eisen_mg,        ist.eisen_mg),
            ("Selen",        "mg/Tag",  bedarf.selen_mg,        ist.selen_mg),
            (None, None, None, None),
            ("Vitamin A",    "IE/Tag",  bedarf.vit_a_ie,        ist.vit_a_ie),
            ("Vitamin E",    "mg/Tag",  bedarf.vit_e_mg,        ist.vit_e_mg),
            ("Biotin",       "µg/Tag",  bedarf.biotin_mcg,      ist.biotin_mcg),
        ]

        self.vergleich_tabelle.setRowCount(0)

        for eintrag in kennzahlen:
            name, einheit, bed_val, ist_val = eintrag
            row = self.vergleich_tabelle.rowCount()
            self.vergleich_tabelle.insertRow(row)

            if name is None:
                # Trennzeile
                for col in range(6):
                    item = QTableWidgetItem("")
                    item.setBackground(QColor("#EEEEEE"))
                    self.vergleich_tabelle.setItem(row, col, item)
                self.vergleich_tabelle.setRowHeight(row, 6)
                continue

            name_item = QTableWidgetItem(name)
            if "(unvollst." in name:
                feld = "lysin_g" if name.startswith("Lysin") else "methionin_g"
                ohne = ", ".join(getattr(ist, "positionen_ohne_wert", {}).get(feld, []))
                name_item.setToolTip(
                    "Kein Wert hinterlegt für: " + ohne +
                    ". Der Ist-Wert ist eine Untergrenze, kein gesicherter Mangel.")
            elif name.startswith("pcv XP"):
                geschaetzt = getattr(ist, "pcv_xp_geschaetzt", []) or []
                name_item.setToolTip(
                    "Praecaecal verdauliches Rohprotein (GfE 2014). "
                    + ("Aus Rohprotein geschätzt (Gruber-Tabelle, DXP/XP) für: "
                       + ", ".join(geschaetzt) + "." if geschaetzt
                       else "Alle Werte aus Futtermittelangaben."))
            elif name.startswith("Rohprotein (NRC"):
                name_item.setToolTip(
                    "Brutto-Rohprotein nach NRC 2007 – nur zur Orientierung. "
                    "Maßgeblich ist pcv XP (GfE 2014).")
            self.vergleich_tabelle.setItem(row, 0, name_item)
            self.vergleich_tabelle.setItem(row, 1, QTableWidgetItem(einheit))

            if bed_val is not None:
                self.vergleich_tabelle.setItem(
                    row, 2, QTableWidgetItem(f"{bed_val:.2f}"))
            else:
                self.vergleich_tabelle.setItem(row, 2, QTableWidgetItem("–"))

            if ist_val is not None:
                ist_item = QTableWidgetItem(f"{ist_val:.2f}")
                self.vergleich_tabelle.setItem(row, 3, ist_item)
            else:
                self.vergleich_tabelle.setItem(row, 3, QTableWidgetItem("–"))

            if bed_val is not None and ist_val is not None and bed_val != 0:
                diff_val = ist_val - bed_val
                diff_item = QTableWidgetItem(f"{diff_val:+.2f}")

                # Farbgebung
                if abs(diff_val) < 0.01 * max(1, bed_val):
                    farbe = FARBE_OK
                elif diff_val < 0:
                    farbe = FARBE_MANGEL
                elif diff_val > 2 * max(1, bed_val):
                    farbe = FARBE_UEBER
                else:
                    farbe = FARBE_OK

                # NSC/Stärke: Limit-Logik umgekehrt
                if name in ("NSC", "Stärke") and bed_val > 0:
                    farbe = FARBE_MANGEL if diff_val > 0 else FARBE_OK

                diff_item.setBackground(QBrush(farbe))
                self.vergleich_tabelle.setItem(row, 4, diff_item)

                # Diff % Spalte
                diff_pct = (ist_val - bed_val) / bed_val * 100
                pct_item = QTableWidgetItem(f"{diff_pct:+.0f} %")
                pct_item.setBackground(QBrush(farbe))
                pct_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.vergleich_tabelle.setItem(row, 5, pct_item)
            elif bed_val is not None and ist_val is not None and bed_val == 0:
                # Bedarf = 0, trotzdem absolute Differenz zeigen
                diff_val = ist_val - bed_val
                self.vergleich_tabelle.setItem(row, 4, QTableWidgetItem(f"{diff_val:+.2f}"))
                self.vergleich_tabelle.setItem(row, 5, QTableWidgetItem("–"))
            else:
                self.vergleich_tabelle.setItem(row, 4, QTableWidgetItem(""))
                self.vergleich_tabelle.setItem(row, 5, QTableWidgetItem(""))

        # ── Ca:P-Verhältnis (Sonderbehandlung) ─────────────────────────────────
        row = self.vergleich_tabelle.rowCount()
        self.vergleich_tabelle.insertRow(row)
        cap_ratio = ist.calcium_g / ist.phosphor_g if ist.phosphor_g > 0 else 0.0
        self.vergleich_tabelle.setItem(row, 0, QTableWidgetItem("Ca:P-Verhältnis"))
        self.vergleich_tabelle.setItem(row, 1, QTableWidgetItem("Ratio"))
        self.vergleich_tabelle.setItem(row, 2, QTableWidgetItem("1.5 – 2.5"))
        self.vergleich_tabelle.setItem(row, 3, QTableWidgetItem(f"{cap_ratio:.2f}" if ist.phosphor_g > 0 else "–"))
        if 1.5 <= cap_ratio <= 2.5:
            farbe_cap = FARBE_OK
            cap_text = "✓ OK"
        elif cap_ratio < 1.2 and ist.phosphor_g > 0:
            farbe_cap = FARBE_LIMIT
            cap_text = "⚠ P zu hoch!"
        elif cap_ratio < 1.5 and ist.phosphor_g > 0:
            farbe_cap = FARBE_UEBER
            cap_text = "⚠ Ca:P niedrig"
        elif cap_ratio > 3.5:
            farbe_cap = FARBE_UEBER
            cap_text = "⚠ Ca sehr hoch"
        else:
            farbe_cap = FARBE_OK
            cap_text = "✓ OK"
        if ist.phosphor_g > 0:
            cap_item = QTableWidgetItem(cap_text)
            cap_item.setBackground(QBrush(farbe_cap))
            self.vergleich_tabelle.setItem(row, 4, cap_item)
        else:
            self.vergleich_tabelle.setItem(row, 4, QTableWidgetItem(""))
        self.vergleich_tabelle.setItem(row, 5, QTableWidgetItem(""))

    # ----------------------------------------------------------------
    # Export
    # ----------------------------------------------------------------

    def _exportieren(self, format: str):
        if not hasattr(self, "_letzter_bedarf") or not self._aktuelles_pferd:
            QMessageBox.information(self, "Hinweis",
                "Bitte zuerst ein Pferd auswählen und die Ration berechnen.")
            return

        import os
        ration_meta = {
            "status":       getattr(self, "_aktueller_status", "Ist"),
            "kommentar":    getattr(self, "_aktueller_kommentar", ""),
            "geaendert_am": getattr(self, "_aktuelles_schema_datum", ""),
        }
        pferd_name = self._aktuelles_pferd["name"].replace(" ", "_")
        status     = ration_meta["status"]
        datum_str  = datetime.now().strftime("%Y%m%d")
        DATEINAME = {
            "Ist":    f"{pferd_name}_Ist_{datum_str}",
            "Plan":   f"{pferd_name}_Plan_{datum_str}",
            "Archiv": f"{pferd_name}_Archiv_{datum_str}",
        }

        if format == "pdf":
            vorschlag = os.path.join(
                os.path.expanduser("~"),
                DATEINAME.get(status, pferd_name) + ".pdf")
            pfad, _ = QFileDialog.getSaveFileName(
                self, "PDF speichern", vorschlag, "PDF-Dateien (*.pdf)")
            if not pfad:
                return
            try:
                from export_module import export_pdf
                export_pdf(
                    self._aktuelles_pferd,
                    self._letzter_bedarf,
                    self._letztes_ist,
                    self._letzter_diff,
                    self._letzte_positionen,
                    pfad,
                    ration_meta=ration_meta)
                QMessageBox.information(self, "Erfolg", f"PDF gespeichert:\n{pfad}")
            except Exception as e:
                QMessageBox.critical(self, "Fehler", str(e))

        elif format == "xlsx":
            vorschlag = os.path.join(
                os.path.expanduser("~"),
                DATEINAME.get(status, pferd_name) + ".xlsx")
            pfad, _ = QFileDialog.getSaveFileName(
                self, "Excel speichern", vorschlag, "Excel-Dateien (*.xlsx)")
            if not pfad:
                return
            try:
                from export_module import export_xlsx
                export_xlsx(
                    self._aktuelles_pferd,
                    self._letzter_bedarf,
                    self._letztes_ist,
                    self._letzter_diff,
                    self._letzte_positionen,
                    pfad,
                    ration_meta=ration_meta)
                QMessageBox.information(self, "Erfolg", f"Excel gespeichert:\n{pfad}")
            except Exception as e:
                QMessageBox.critical(self, "Fehler", str(e))

        elif format == "stallzettel":
            vorschlag = os.path.join(
                os.path.expanduser("~"),
                DATEINAME.get(status, pferd_name) + "_Stallzettel.pdf")
            pfad, _ = QFileDialog.getSaveFileName(
                self, "Stallzettel speichern", vorschlag, "PDF-Dateien (*.pdf)")
            if not pfad:
                return
            try:
                from export_module import export_stallzettel_pdf
                export_stallzettel_pdf(
                    pferd=self._aktuelles_pferd,
                    positionen=self._rations_positionen,
                    heu_menge=self.heu_menge.value(),
                    heu_qualitaet=self.heu_combo.currentData(),
                    heu_verlust_pct=self.heu_verlust_spin.value(),
                    heu_mahlzeiten=self.heu_mahlzeiten_spin.value(),
                    bedarf=self._letzter_bedarf,
                    ist=self._letztes_ist,
                    pfad=pfad,
                    ration_meta=ration_meta,
                )
                QMessageBox.information(self, "Fertig", f"Stallzettel gespeichert:\n{pfad}")
                if os.sys.platform == "win32":
                    os.startfile(pfad)
            except Exception as e:
                log.exception("Stallzettel-Export fehlgeschlagen: %s", pfad)
                QMessageBox.critical(self, "Fehler", str(e))

        elif format == "vorher_nachher":
            timeline = database.lade_rations_timeline(
                self._aktuelles_pferd["id"], self._aktueller_saison)
            plan_eintrag = next(
                (e for e in timeline if e.get("status") == "Plan"), None)
            if not plan_eintrag:
                QMessageBox.information(
                    self, "Kein Plan vorhanden",
                    "Kein Plan gespeichert.\n"
                    "Erst unter '📋 Als Plan speichern' eine Empfehlung erstellen.")
                self.vn_checkbox.setChecked(False)
                return
            plan_schema = database.lade_ist_schema_by_id(plan_eintrag["id"])
            if not plan_schema:
                QMessageBox.warning(
                    self, "Fehler", "Plan-Schema konnte nicht geladen werden.")
                return

            # Plan-Positionen aufbauen
            plan_pos = []
            plan_ration = plan_schema["ration"]
            plan_heu = plan_schema.get("heu")
            if plan_heu and plan_ration.get("heu_menge_kg", 0) > 0:
                plan_pos.append(heu_als_position(
                    plan_heu,
                    plan_ration["heu_menge_kg"],
                    plan_ration.get("heu_verlust_pct") or 0.0))
            for pos in plan_schema["positionen"]:
                fm = {k: v for k, v in pos.items() if k != "_menge_kg"}
                plan_pos.append(position_aus_db_row(fm, pos["_menge_kg"]))

            diag = [d.strip() for d in
                    (self._aktuelles_pferd.get("diagnosen") or "").split(",")
                    if d.strip()]
            ist_plan  = berechne_ration(plan_pos)
            diff_plan = berechne_differenz(ist_plan, self._letzter_bedarf, diag)

            ration_meta_ist = {
                "status":       getattr(self, "_aktueller_status", "Ist"),
                "kommentar":    getattr(self, "_aktueller_kommentar", ""),
                "geaendert_am": getattr(self, "_aktuelles_schema_datum", ""),
            }
            ration_meta_plan = {
                "status":       "Plan",
                "kommentar":    plan_ration.get("kommentar", "") or "",
                "geaendert_am": plan_ration.get("geaendert_am", "") or "",
            }

            vorschlag = os.path.join(
                os.path.expanduser("~"),
                f"{pferd_name}_VorherNachher_{datum_str}.pdf")
            pfad, _ = QFileDialog.getSaveFileName(
                self, "Vorher/Nachher-PDF speichern",
                vorschlag, "PDF-Dateien (*.pdf)")
            if not pfad:
                return
            try:
                from export_module import export_vorher_nachher_pdf
                export_vorher_nachher_pdf(
                    pferd            = self._aktuelles_pferd,
                    bedarf           = self._letzter_bedarf,
                    ist_ist          = self._letztes_ist,
                    positionen_ist   = self._letzte_positionen,
                    ration_meta_ist  = ration_meta_ist,
                    ist_plan         = ist_plan,
                    positionen_plan  = plan_pos,
                    ration_meta_plan = ration_meta_plan,
                    differenz_ist    = self._letzter_diff,
                    differenz_plan   = diff_plan,
                    ziel_pfad        = pfad,
                )
                QMessageBox.information(
                    self, "Erfolg", f"Vorher/Nachher-PDF gespeichert:\n{pfad}")
                if os.sys.platform == "win32":
                    os.startfile(pfad)
            except Exception as e:
                log.exception("Vorher/Nachher-Export fehlgeschlagen: %s", pfad)
                QMessageBox.critical(self, "Fehler", str(e))

    # ----------------------------------------------------------------
    # Optimierungsassistent
    # ----------------------------------------------------------------

    def _oeffne_optimierungsassistent(self):
        if not hasattr(self, "_letzter_bedarf") or not self._aktuelles_pferd:
            QMessageBox.information(
                self, "Hinweis",
                "Bitte zuerst ein Pferd auswählen und die Ration berechnen."
            )
            return

        heu_q    = self.heu_combo.currentData()
        heu_menge = self.heu_menge.value()

        # Basis-Positionen als (dict, menge_kg) für den Dialog aufbereiten
        basis_pos = [(fm, menge) for fm, menge in self._rations_positionen]

        dlg = OptimierungsDialog(
            pferd            = self._aktuelles_pferd,
            ist              = self._letztes_ist,
            bedarf           = self._letzter_bedarf,
            heu_menge_kg     = heu_menge,
            heu_qualitaet    = heu_q,
            basis_positionen = basis_pos,
            heu_verlust_pct  = self.heu_verlust_spin.value(),
            parent           = self,
        )
        dlg.exec()
