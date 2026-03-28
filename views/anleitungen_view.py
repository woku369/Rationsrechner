"""
AnleitungenView — zeigt ANLEITUNGEN.md als formatierte Hilfeseite.
Funktioniert sowohl im Dev-Modus (Datei im Projektverzeichnis) als auch
im PyInstaller-onefile-Modus (Datei via sys._MEIPASS gebündelt).
"""

import os
import sys
import re
import logging

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextBrowser,
    QLabel, QFrame, QPushButton, QScrollArea,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Einfacher Markdown → HTML Konverter
# ---------------------------------------------------------------------------

def _md_to_html(md: str) -> str:
    """Konvertiert einfaches Markdown in HTML für QTextBrowser."""
    lines = md.split("\n")
    html_lines = []
    in_table = False
    in_list = False
    in_code_block = False
    code_buf = []

    for i, line in enumerate(lines):

        # ── Code-Blöcke ──────────────────────────────────────────────
        if line.strip().startswith("```"):
            if not in_code_block:
                in_code_block = True
                code_buf = []
            else:
                in_code_block = False
                code = "\n".join(code_buf)
                code = code.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                html_lines.append(f'<pre style="background:#F4F4F0;border:1px solid #DDD;'
                                  f'border-radius:4px;padding:8px;font-family:Consolas,'
                                  f'monospace;font-size:11px;">{code}</pre>')
            continue
        if in_code_block:
            code_buf.append(line)
            continue

        # ── Tabellenzeilen ────────────────────────────────────────────
        if line.strip().startswith("|"):
            if not in_table:
                in_table = True
                html_lines.append('<table style="border-collapse:collapse;width:100%;'
                                  'margin:6px 0;">')
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            # Trenn-Zeile (|---|---|) überspringen
            if all(re.match(r'^[-:]+$', c) for c in cells if c):
                continue
            # Prüfen ob es die Header-Zeile ist (erste Zeile der Tabelle)
            prev_nonempty = ""
            for prev in reversed(lines[:i]):
                if prev.strip():
                    prev_nonempty = prev.strip()
                    break
            is_header = (not prev_nonempty.startswith("|")) or i == 0
            tag = "th" if is_header else "td"
            style = ("background:#2E4057;color:white;font-weight:bold;padding:6px 10px;"
                     "text-align:left;" if is_header else
                     "padding:5px 10px;border-bottom:1px solid #EEE;")
            row = "".join(f'<{tag} style="{style}">{_inline(c)}</{tag}>' for c in cells)
            html_lines.append(f"<tr>{row}</tr>")
            continue
        else:
            if in_table:
                in_table = False
                html_lines.append("</table>")

        # ── Listen ───────────────────────────────────────────────────
        if re.match(r'^- (.+)', line):
            if not in_list:
                in_list = True
                html_lines.append('<ul style="margin:4px 0 4px 16px;">')
            text = re.sub(r'^- ', '', line)
            html_lines.append(f"<li>{_inline(text)}</li>")
            continue
        else:
            if in_list:
                in_list = False
                html_lines.append("</ul>")

        # ── Horizontale Linie ────────────────────────────────────────
        if re.match(r'^---+$', line.strip()):
            html_lines.append('<hr style="border:none;border-top:1px solid #CCC;'
                              'margin:12px 0;">')
            continue

        # ── Überschriften ────────────────────────────────────────────
        m = re.match(r'^(#{1,4})\s+(.+)', line)
        if m:
            level = len(m.group(1))
            text  = _inline(m.group(2))
            sizes = {1: "20px", 2: "17px", 3: "14px", 4: "13px"}
            colors = {1: "#1E2D40", 2: "#2E4057", 3: "#4A7C9E", 4: "#4A7C9E"}
            mt = {1: "20px", 2: "16px", 3: "12px", 4: "10px"}
            s = (f'font-size:{sizes[level]};font-weight:bold;color:{colors[level]};'
                 f'margin-top:{mt[level]};margin-bottom:4px;')
            html_lines.append(f'<p style="{s}">{text}</p>')
            continue

        # ── Blockquote ────────────────────────────────────────────────
        if line.startswith("> "):
            text = _inline(line[2:])
            html_lines.append(
                f'<p style="border-left:3px solid #4A90D9;margin:6px 0;'
                f'padding:4px 10px;color:#555;font-style:italic;">{text}</p>')
            continue

        # ── Leerzeile ────────────────────────────────────────────────
        if not line.strip():
            html_lines.append("<br>")
            continue

        # ── Normaler Absatz ───────────────────────────────────────────
        html_lines.append(f'<p style="margin:2px 0;">{_inline(line)}</p>')

    # Offene Tags schließen
    if in_table:
        html_lines.append("</table>")
    if in_list:
        html_lines.append("</ul>")

    body = "\n".join(html_lines)
    return (
        '<html><head><meta charset="utf-8"></head>'
        '<body style="font-family:\'Segoe UI\',sans-serif;font-size:12px;'
        'color:#1A1A1A;max-width:780px;padding:10px;">'
        + body +
        "</body></html>"
    )


def _inline(text: str) -> str:
    """Inline-Markdown: Bold, Italic, Code, Links."""
    # HTML-Sonderzeichen maskieren (außer schon eingebundenen Tags)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Bold+Italic
    text = re.sub(r'\*\*\*(.+?)\*\*\*',
                  r'<strong><em>\1</em></strong>', text)
    # Bold
    text = re.sub(r'\*\*(.+?)\*\*',
                  r'<strong>\1</strong>', text)
    # Inline-Code
    text = re.sub(r'`([^`]+)`',
                  r'<code style="background:#F0F0F0;border-radius:3px;'
                  r'padding:1px 4px;font-family:Consolas,monospace;">\1</code>',
                  text)
    # Links [text](url)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)',
                  r'<a href="\2">\1</a>', text)
    return text


# ---------------------------------------------------------------------------
# View
# ---------------------------------------------------------------------------

def _lade_anleitungen_md() -> str:
    """Lädt ANLEITUNGEN.md; Dev-Modus und PyInstaller-onefile werden unterstützt."""
    # PyInstaller entpackt Dateien in sys._MEIPASS
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    else:
        # Dev: zwei Ebenen hoch vom views/-Ordner
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pfad = os.path.join(base, 'ANLEITUNGEN.md')
    try:
        with open(pfad, encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        log.warning("ANLEITUNGEN.md nicht gefunden: %s", pfad)
        return "# Anleitung\n\nDie Hilfedatei (ANLEITUNGEN.md) wurde nicht gefunden."


class AnleitungenView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        # ── Titelzeile ─────────────────────────────────────────────────
        titel = QLabel("❓  Bedienungsanleitung")
        titel.setObjectName("section_title")
        layout.addWidget(titel)

        info = QLabel("Rationsrechner für Pferde — Vollständige Hilfe")
        info.setObjectName("info_label")
        layout.addWidget(info)

        trennlinie = QFrame()
        trennlinie.setFrameShape(QFrame.Shape.HLine)
        trennlinie.setStyleSheet("color: #DEE2E6;")
        layout.addWidget(trennlinie)

        # ── Text-Browser ───────────────────────────────────────────────
        self._browser = QTextBrowser()
        self._browser.setOpenExternalLinks(True)
        self._browser.setFont(QFont("Segoe UI", 10))
        self._browser.setStyleSheet(
            "QTextBrowser {"
            "  background-color: white;"
            "  border: 1px solid #DEE2E6;"
            "  border-radius: 6px;"
            "  padding: 10px;"
            "}"
        )
        layout.addWidget(self._browser, 1)

        # Inhalt laden
        md = _lade_anleitungen_md()
        html = _md_to_html(md)
        self._browser.setHtml(html)
