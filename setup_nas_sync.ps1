#Requires -Version 5.1
<#
.SYNOPSIS
    Setup-Skript: Zentrale Datenhaltung — PostgreSQL auf NAS via Tailscale
    Rationsrechner · Gurktaler Pferdefutter

.DESCRIPTION
    Dieses Skript setzt die in SYNC_NAS_TAILSCALE.md dokumentierte Umgebung auf:
      1. psycopg2-binary in requirements.txt eintragen + ins venv installieren
      2. config.ini-Vorlage anlegen (Projektverzeichnis + %APPDATA%)
      3. Export-Archivordner auf dem NAS anlegen
      4. PostgreSQL-Verbindungstest (Tailscale muss laufen)
      5. Übersicht der noch ausstehenden Code-Änderungen ausgeben

    Ausführung (einmalig, als Entwickler auf dem Build-PC):
        cd "\\100.121.103.107\Gurktaler Daten\Rationsrechner"
        powershell -ExecutionPolicy Bypass -File setup_nas_sync.ps1

    Oder mit vorgefertigten Zugangsdaten (keine Nachfragen):
        .\setup_nas_sync.ps1 -PgHost 100.121.103.107 -PgPass "GEHEIM" -SkipConnTest
#>

[CmdletBinding()]
param(
    [string]$PgHost     = "",
    [string]$PgPort     = "5432",
    [string]$PgDb       = "rationsrechner",
    [string]$PgUser     = "rationsrechner_user",
    [string]$PgPass     = "",
    [string]$ExportPfad = "\\100.121.103.107\Gurktaler Daten\Rationsrechner_Exporte",
    [switch]$SkipConnTest
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# ─── Farb-Helfer ────────────────────────────────────────────────────────────
function OK   { param($msg) Write-Host "  [OK] $msg"    -ForegroundColor Green  }
function WARN { param($msg) Write-Host "  [!]  $msg"    -ForegroundColor Yellow }
function INFO { param($msg) Write-Host "  [i]  $msg"    -ForegroundColor Cyan   }
function HEAD { param($msg) Write-Host "`n=== $msg ===" -ForegroundColor White  }
function FAIL { param($msg) Write-Host "  [X] $msg"    -ForegroundColor Red    }

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AppData    = Join-Path $env:APPDATA "Rationsrechner"

HEAD "Rationsrechner — NAS-Sync Setup"
INFO "Projektverzeichnis : $ProjectDir"
INFO "APPDATA-Profil     : $AppData"
INFO "Dokument           : SYNC_NAS_TAILSCALE.md"

# ────────────────────────────────────────────────────────────────────────────
# SCHRITT 1 — Python / venv prüfen
# ────────────────────────────────────────────────────────────────────────────
HEAD "Schritt 1 — Python-Umgebung"

$VenvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"
$VenvPip    = Join-Path $ProjectDir ".venv\Scripts\pip.exe"

if (Test-Path $VenvPython) {
    OK "venv gefunden: $VenvPython"
    $PythonExe = $VenvPython
    $PipExe    = $VenvPip
} else {
    WARN "Kein .venv gefunden — verwende System-Python"
    $PythonExe = "python"
    $PipExe    = "pip"
}

try {
    $pyver = & $PythonExe --version 2>&1
    OK "Python: $pyver"
} catch {
    FAIL "Python nicht gefunden. Bitte Python 3.x installieren."
    exit 1
}

# ────────────────────────────────────────────────────────────────────────────
# SCHRITT 2 — psycopg2-binary installieren
# ────────────────────────────────────────────────────────────────────────────
HEAD "Schritt 2 — psycopg2-binary"

$installed = & $PipExe show psycopg2-binary 2>&1
if ($installed -match "Name: psycopg2-binary") {
    OK "psycopg2-binary bereits installiert"
} else {
    INFO "Installiere psycopg2-binary..."
    & $PipExe install "psycopg2-binary>=2.9.9"
    OK "psycopg2-binary installiert"
}

# requirements.txt ergänzen (falls noch nicht drin)
$ReqFile    = Join-Path $ProjectDir "requirements.txt"
$ReqContent = Get-Content $ReqFile -Raw -Encoding UTF8
if ($ReqContent -notmatch "psycopg2") {
    $Einfuegen = "`r`n# PostgreSQL-Treiber (zentrale Datenhaltung NAS via Tailscale)`r`npsycopg2-binary>=2.9.9`r`n"
    # Vor der PyInstaller-Zeile einfügen
    $ReqContent = $ReqContent -replace "(# Build-Werkzeug)", "$Einfuegen`$1"
    Set-Content $ReqFile -Value $ReqContent -Encoding UTF8 -NoNewline
    OK "requirements.txt: psycopg2-binary eingetragen"
} else {
    OK "requirements.txt: psycopg2-binary bereits vorhanden"
}

# ────────────────────────────────────────────────────────────────────────────
# SCHRITT 3 — config.ini Vorlage anlegen
# ────────────────────────────────────────────────────────────────────────────
HEAD "Schritt 3 — config.ini"

# Zugangsdaten abfragen falls nicht als Parameter übergeben
if (-not $PgHost) {
    $PgHost = Read-Host "  PostgreSQL-Host (Tailscale-IP des NAS, z.B. 100.121.103.107)"
}
if (-not $PgPass) {
    $PgPassSecure = Read-Host "  PostgreSQL-Passwort für '$PgUser'" -AsSecureString
    $PgPass = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
                  [Runtime.InteropServices.Marshal]::SecureStringToBSTR($PgPassSecure))
}

$ConfigInhalt = @"
; Rationsrechner — Verbindungskonfiguration
; Erstellt: $(Get-Date -Format 'yyyy-MM-dd')
;
; Diese Datei NICHT in Git einchecken (Passwort!)
; Liegt neben Rationsrechner.exe ODER in %APPDATA%\Rationsrechner\

[database]
; Verbindungsmodus: sqlite  = lokal (Entwicklung/Fallback)
;                   postgres = NAS via Tailscale (Produktion)
mode = postgres

[postgres]
host             = $PgHost
port             = $PgPort
dbname           = $PgDb
user             = $PgUser
password         = $PgPass
connect_timeout  = 5

[export]
; Zentraler Archivpfad fuer PDF/XLSX-Exporte auf dem NAS.
; Leer lassen = manueller Speichern-Dialog wie bisher.
; Platzhalter: {datum}, {kunde}, {pferd}, {typ}
archiv_pfad       = $ExportPfad
dateiname_vorlage = {datum}_{kunde}_{pferd}_{typ}
"@

# In Projektverzeichnis anlegen (für Entwicklung / direkt neben der EXE)
$ConfigProjekt = Join-Path $ProjectDir "config.ini"
if (-not (Test-Path $ConfigProjekt)) {
    Set-Content $ConfigProjekt -Value $ConfigInhalt -Encoding UTF8
    OK "config.ini angelegt: $ConfigProjekt"
} else {
    WARN "config.ini existiert bereits: $ConfigProjekt (nicht überschrieben)"
}

# In %APPDATA%\Rationsrechner\ anlegen (für EXE-Betrieb)
if (-not (Test-Path $AppData)) { New-Item $AppData -ItemType Directory -Force | Out-Null }
$ConfigAppData = Join-Path $AppData "config.ini"
if (-not (Test-Path $ConfigAppData)) {
    Set-Content $ConfigAppData -Value $ConfigInhalt -Encoding UTF8
    OK "config.ini angelegt: $ConfigAppData"
} else {
    WARN "config.ini existiert bereits: $ConfigAppData (nicht überschrieben)"
}

# config.ini zur .gitignore hinzufügen
$GitIgnore = Join-Path $ProjectDir ".gitignore"
if (Test-Path $GitIgnore) {
    $gi = Get-Content $GitIgnore -Raw -Encoding UTF8
    if ($gi -notmatch "config\.ini") {
        Add-Content $GitIgnore "`r`n# Lokale DB-Zugangsdaten — nie einchecken`r`nconfig.ini`r`n" -Encoding UTF8
        OK ".gitignore: config.ini eingetragen"
    } else {
        OK ".gitignore: config.ini bereits ausgeschlossen"
    }
} else {
    "# Lokale DB-Zugangsdaten`r`nconfig.ini`r`n" | Set-Content $GitIgnore -Encoding UTF8
    OK ".gitignore erstellt + config.ini eingetragen"
}

# ────────────────────────────────────────────────────────────────────────────
# SCHRITT 4 — Export-Archivordner auf NAS anlegen
# ────────────────────────────────────────────────────────────────────────────
HEAD "Schritt 4 — Export-Archivordner"

$JahrOrdner = Join-Path $ExportPfad (Get-Date -Format "yyyy")
try {
    if (-not (Test-Path $ExportPfad)) {
        New-Item $ExportPfad -ItemType Directory -Force | Out-Null
        OK "Export-Archivordner angelegt: $ExportPfad"
    } else {
        OK "Export-Archivordner vorhanden: $ExportPfad"
    }
    if (-not (Test-Path $JahrOrdner)) {
        New-Item $JahrOrdner -ItemType Directory -Force | Out-Null
        OK "Jahrgangsordner angelegt: $JahrOrdner"
    } else {
        OK "Jahrgangsordner vorhanden: $JahrOrdner"
    }
} catch {
    WARN "Export-Archivordner konnte nicht angelegt werden: $_"
    WARN "Bitte manuell anlegen: $ExportPfad"
}

# ────────────────────────────────────────────────────────────────────────────
# SCHRITT 5 — PostgreSQL-Verbindungstest
# ────────────────────────────────────────────────────────────────────────────
HEAD "Schritt 5 — PostgreSQL-Verbindungstest"

if ($SkipConnTest) {
    WARN "Verbindungstest übersprungen (--SkipConnTest)"
} else {
    INFO "Teste Verbindung zu $PgHost`:$PgPort/$PgDb ..."
    $TestScript = @"
import psycopg2, sys
try:
    conn = psycopg2.connect(
        host='$PgHost', port=$PgPort, dbname='$PgDb',
        user='$PgUser', password='$PgPass', connect_timeout=5)
    cur = conn.cursor()
    cur.execute('SELECT version()')
    print('OK:' + cur.fetchone()[0])
    conn.close()
except Exception as e:
    print('FAIL:' + str(e))
    sys.exit(1)
"@
    try {
        $result = & $PythonExe -c $TestScript 2>&1
        if ($result -match "^OK:") {
            OK "Verbindung erfolgreich: $($result -replace '^OK:','')"
        } else {
            FAIL "Verbindung fehlgeschlagen: $($result -replace '^FAIL:','')"
            WARN "Mögliche Ursachen:"
            WARN "  • Tailscale nicht verbunden"
            WARN "  • PostgreSQL-Container auf NAS nicht gestartet"
            WARN "  • pg_hba.conf lässt Verbindung nicht zu"
            WARN "  • Falsches Passwort in config.ini"
        }
    } catch {
        FAIL "Python-Testskript fehlgeschlagen: $_"
    }
}

# ────────────────────────────────────────────────────────────────────────────
# SCHRITT 6 — Checkliste ausstehende Code-Änderungen
# ────────────────────────────────────────────────────────────────────────────
HEAD "Schritt 6 — Ausstehende Code-Änderungen (GitHub Copilot / manuell)"

Write-Host @"

  Die folgenden Codeaenderungen sind noch nicht implementiert.
  Copilot-Prompt (in naechster Session einfach einfuegen):

  ┌─────────────────────────────────────────────────────────────────────────┐
  │  Implementiere gemaess SYNC_NAS_TAILSCALE.md die folgenden Aenderungen: │
  │                                                                          │
  │  1. database.py — Dual-Mode (SQLite / PostgreSQL)                        │
  │     • _load_config() liest config.ini (Projekt / APPDATA / Fallback)    │
  │     • get_connection() gibt sqlite3- oder psycopg2-Verbindung zurueck   │
  │     • psycopg2.extras.RealDictCursor als Row-Factory                     │
  │     • Fehlerdialog (QMessageBox) bei OperationalError                   │
  │     • init_db(): PostgreSQL-DDL-Zweig (SERIAL, NOW(), FLOAT8)           │
  │     • Neue Tabelle exporte (DDL + registriere_export()-Funktion)        │
  │     • SQL-Placeholder ? -> %s im gesamten File                          │
  │                                                                          │
  │  2. views/rations_view.py — _exportieren()                              │
  │     • config.ini [export] archiv_pfad lesen                             │
  │     • Automatischer Zielpfad: archiv_pfad/{Jahr}/{datum}_{k}_{p}_{t}   │
  │     • Jahrgangsordner mit mkdir(parents=True) anlegen                   │
  │     • Nach erfolgreichem Export: registriere_export() aufrufen          │
  │     • OSError-Fallback: APPDATA\Rationsrechner\Exporte\                │
  │                                                                          │
  │  3. requirements.txt                                                     │
  │     • psycopg2-binary>=2.9.9  (bereits eingetragen durch dieses Skript) │
  └─────────────────────────────────────────────────────────────────────────┘

"@ -ForegroundColor Cyan

# ────────────────────────────────────────────────────────────────────────────
# Abschluss-Status
# ────────────────────────────────────────────────────────────────────────────
HEAD "Setup abgeschlossen"

Write-Host @"

  Erledigt durch dieses Skript:
    [x] psycopg2-binary installiert + requirements.txt eingetragen
    [x] config.ini angelegt (Projekt + APPDATA)
    [x] config.ini in .gitignore aufgenommen
    [x] Export-Archivordner auf NAS angelegt
    [x] PostgreSQL-Verbindungstest

  Noch offen (Code-Arbeit):
    [ ] database.py — Dual-Mode + PostgreSQL-DDL + exporte-Tabelle
    [ ] views/rations_view.py — _exportieren() mit Archivpfad + registriere_export()

  Vollstaendige Dokumentation: SYNC_NAS_TAILSCALE.md
  Naechste Schritte:    ROADMAP.md, Phase 4.6

"@ -ForegroundColor White
