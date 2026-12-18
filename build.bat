@echo off
REM ============================================================
REM  Rationsrechner für Pferde
REM  Build-Skript  –  erstellt portable Rationsrechner.exe
REM
REM  Was dieses Skript macht:
REM   1. PyInstaller-Build direkt aus dem lokalen Repo (Ordner dieses Skripts)
REM   2. Alte EXE auf dem Netzlaufwerk als Backup umbenennen,
REM      neue EXE ins Netzlaufwerk kopieren
REM
REM  Hinweis: Das Netzlaufwerk ist nur noch Ziel fuer die EXE.
REM  Die Quellen dort sind NICHT aktuell – Quelle ist das Git-Repo.
REM  Vor dem Build:  git pull
REM
REM  Voraussetzungen:
REM   - Python 3.13+ inkl. PyInstaller, PyQt6, openpyxl, reportlab im PATH
REM   - Netzlaufwerk \\100.121.103.107 erreichbar (nur fuer Schritt 2)
REM
REM  Aufruf:  build.bat
REM           build.bat --no-copy   (nur bauen, nicht kopieren)
REM ============================================================

SETLOCAL ENABLEDELAYEDEXPANSION

SET SRC=%~dp0
IF "%SRC:~-1%"=="\" SET SRC=%SRC:~0,-1%
SET DEPLOY=\\100.121.103.107\Gurktaler Daten\Rationsrechner
SET WORK_DIR=C:\Build\work
SET DIST_DIR=C:\Build\dist
SET LOG=C:\Build\build.log
SET EXE_NAME=Rationsrechner.exe

REM --- Argument --no-copy auswerten ---
SET DO_COPY=1
IF /I "%~1"=="--no-copy" SET DO_COPY=0

echo.
echo ============================================================
echo  Rationsrechner für Pferde  –  Build  %DATE% %TIME%
echo  Quelle: %SRC%
echo ============================================================
echo.

IF NOT EXIST "C:\Build" mkdir "C:\Build"

REM ── Schritt 1: PyInstaller-Build ────────────────────────────────────────────
echo [1/2] Starte PyInstaller-Build ...
echo       Log: %LOG%
echo.

cd /d "%SRC%"
python -m PyInstaller rationsrechner.spec ^
    --distpath "%DIST_DIR%" ^
    --workpath "%WORK_DIR%" ^
    --noconfirm ^
    > "%LOG%" 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo  FEHLER beim Build! Letzte Zeilen aus dem Log:
    echo  ------------------------------------------------
    powershell -Command "Get-Content '%LOG%' | Select-Object -Last 20"
    echo.
    echo  Vollstaendiges Log: %LOG%
    pause
    exit /b 1
)

echo     Build erfolgreich abgeschlossen.
IF EXIST "%DIST_DIR%\%EXE_NAME%" (
    for %%A in ("%DIST_DIR%\%EXE_NAME%") do (
        echo     EXE: %%~nxA  ^(%%~zA Bytes^)
    )
)
echo.

REM ── Schritt 2: EXE ins Netzlaufwerk kopieren ────────────────────────────────
IF %DO_COPY% EQU 0 (
    echo [2/2] Kopieren uebersprungen ^(--no-copy^).
    goto :done
)

echo [2/2] Kopiere EXE nach %DEPLOY% ...
IF NOT EXIST "%DIST_DIR%\%EXE_NAME%" (
    echo  FEHLER: %DIST_DIR%\%EXE_NAME% nicht gefunden.
    pause
    exit /b 1
)

REM Alte EXE als Rationsrechner_backup_JJJJMMTT_HHMM.exe sichern
IF EXIST "%DEPLOY%\%EXE_NAME%" (
    powershell -NoProfile -Command "$f = Get-Item '%DEPLOY%\%EXE_NAME%'; Rename-Item $f.FullName ('Rationsrechner_backup_' + $f.LastWriteTime.ToString('yyyyMMdd_HHmm') + '.exe')"
    IF !ERRORLEVEL! NEQ 0 (
        echo  FEHLER: Alte EXE konnte nicht umbenannt werden ^(laeuft sie noch?^).
        pause
        exit /b 1
    )
    echo     Alte EXE als Backup gesichert.
)

copy /y "%DIST_DIR%\%EXE_NAME%" "%DEPLOY%\%EXE_NAME%" >nul
IF %ERRORLEVEL% NEQ 0 (
    echo  FEHLER beim Kopieren auf das Netzlaufwerk!
    echo  Pruefen: Ist \\100.121.103.107 erreichbar und beschreibbar?
    pause
    exit /b 1
)

echo     %EXE_NAME% erfolgreich auf Netzlaufwerk kopiert.
echo     Ziel: %DEPLOY%\%EXE_NAME%

:done
echo.
echo ============================================================
echo  Build abgeschlossen  –  %DATE% %TIME%
echo ============================================================
echo.
pause
