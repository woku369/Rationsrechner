@echo off
REM ============================================================
REM  Gurktaler Pferdefutter-Rationsrechner
REM  Build-Skript  –  erstellt portable Rationsrechner.exe
REM
REM  Was dieses Skript macht:
REM   1. Quelldateien vom Netzlaufwerk nach C:\Build\Rationsrechner kopieren
REM   2. PyInstaller-Build ausfuehren (--onefile, --windowed)
REM   3. Fertige EXE zurueck ins Netzlaufwerk kopieren
REM
REM  Voraussetzungen:
REM   - Python 3.13+ inkl. PyInstaller, PyQt6, openpyxl, reportlab im PATH
REM   - Netzlaufwerk \\DS124-RockingK erreichbar
REM
REM  Aufruf:  build.bat
REM           build.bat --no-copy   (nur bauen, nicht kopieren)
REM ============================================================

SETLOCAL ENABLEDELAYEDEXPANSION

SET SRC=\\DS124-RockingK\Gurktaler Daten\Rationsrechner
SET BUILD_LOCAL=C:\Build\Rationsrechner
SET WORK_DIR=C:\Build\work
SET DIST_DIR=C:\Build\dist
SET LOG=C:\Build\build.log
SET EXE_NAME=Rationsrechner.exe

REM --- Argument --no-copy auswerten ---
SET DO_COPY=1
IF /I "%~1"=="--no-copy" SET DO_COPY=0

echo.
echo ============================================================
echo  Gurktaler Rationsrechner  –  Build  %DATE% %TIME%
echo ============================================================
echo.

REM ── Schritt 1: Quellen in lokales Build-Verzeichnis kopieren ────────────────
echo [1/3] Kopiere Quellen nach %BUILD_LOCAL% ...
IF EXIST "%BUILD_LOCAL%" (
    rmdir /s /q "%BUILD_LOCAL%"
)
mkdir "%BUILD_LOCAL%"

REM Hauptdateien
for %%F in (
    main.py database.py bedarfsberechnung.py optimierung.py
    export_module.py ocr_import.py rationsrechner.py
    rationsrechner.spec rationsrechner.db requirements.txt
) do (
    IF EXIST "%SRC%\%%F" (
        copy /y "%SRC%\%%F" "%BUILD_LOCAL%\%%F" >nul
    )
)

REM views-Package
xcopy /e /i /q "%SRC%\views" "%BUILD_LOCAL%\views" >nul

REM assets (Icon etc.) – nur wenn vorhanden
IF EXIST "%SRC%\assets" (
    xcopy /e /i /q "%SRC%\assets" "%BUILD_LOCAL%\assets" >nul
)

echo     Quellen bereit.
echo.

REM ── Schritt 2: PyInstaller-Build ────────────────────────────────────────────
echo [2/3] Starte PyInstaller-Build ...
echo       Log: %LOG%
echo.

cd /d "%BUILD_LOCAL%"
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

REM ── Schritt 3: EXE ins Netzlaufwerk kopieren ────────────────────────────────
IF %DO_COPY% EQU 0 (
    echo [3/3] Kopieren uebersprungen (--no-copy).
    goto :done
)

echo [3/3] Kopiere EXE nach %SRC% ...
IF NOT EXIST "%DIST_DIR%\%EXE_NAME%" (
    echo  FEHLER: %DIST_DIR%\%EXE_NAME% nicht gefunden.
    pause
    exit /b 1
)

copy /y "%DIST_DIR%\%EXE_NAME%" "%SRC%\%EXE_NAME%" >nul
IF %ERRORLEVEL% NEQ 0 (
    echo  FEHLER beim Kopieren auf das Netzlaufwerk!
    echo  Pruefen: Ist \\DS124-RockingK erreichbar und beschreibbar?
    pause
    exit /b 1
)

echo     %EXE_NAME% erfolgreich auf Netzlaufwerk kopiert.
echo     Ziel: %SRC%\%EXE_NAME%

:done
echo.
echo ============================================================
echo  Build abgeschlossen  –  %DATE% %TIME%
echo ============================================================
echo.
pause
