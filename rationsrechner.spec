# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Spec für den Gurktaler Pferdefutter-Rationsrechner
# Build-Befehl (aus lokalem Verzeichnis):
#   pyinstaller rationsrechner.spec

from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT
import os

# Projektverzeichnis (absolut, unabhängig vom Arbeitsverzeichnis beim Aufruf)
PROJECT_DIR = os.path.dirname(os.path.abspath(SPEC))  # noqa: F821

a = Analysis(
    [os.path.join(PROJECT_DIR, 'main.py')],
    pathex=[PROJECT_DIR],
    binaries=[],
    datas=[
        # views-Package muss explizit eingebunden werden
        (os.path.join(PROJECT_DIR, 'views'), 'views'),
        # Seed-Datenbank (nur Stammdaten; Benutzerdaten landen in APPDATA)
        (os.path.join(PROJECT_DIR, 'rationsrechner.db'), '.'),
        # Bedienungsanleitung (für den Anleitung-Tab)
        (os.path.join(PROJECT_DIR, 'ANLEITUNGEN.md'), '.'),
    ],
    hiddenimports=[
        # Eigene Module – werden per lazy import (innerhalb von Funktionen)
        # eingebunden und deshalb von PyInstaller nicht automatisch erkannt.
        'export_module',
        'database',
        'bedarfsberechnung',
        'optimierung',
        'validierung',
        'ocr_import',   # OCR-Modul (easyocr/cv2 optional – ImportError wird abgefangen)
        'etiketten_eingang',
        # Views – explizit angeben da lazy imports manchmal übersehen werden
        'views',
        'views.rations_view',
        'views.timeline_view',
        'views.optimierungs_view',
        'views.dashboard_view',
        'views.kunden_view',
        'views.futtermittel_view',
        'views.supplement_view',
        'views.anleitungen_view',
        'views.verlauf_view',
        'views.etiketten_view',
        # PyQt6-Extras
        'PyQt6.sip',
        'PyQt6.QtPrintSupport',
        # python-docx (lazy import in export_module)
        'docx',
        'lxml',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Rationsrechner',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    # --windowed: kein Konsolfenster
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # Icon: assets/icon.ico falls vorhanden, sonst weglassen
    icon=os.path.join(PROJECT_DIR, 'assets', 'icon.ico')
        if os.path.exists(os.path.join(PROJECT_DIR, 'assets', 'icon.ico'))
        else None,
)
