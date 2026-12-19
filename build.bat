@echo off
REM ============================================================
REM  Rationsrechner für Pferde
REM  Build-Skript  –  erstellt portable Rationsrechner.exe
REM
REM  Was dieses Skript macht:
REM   1. Vorherige EXE als dist\Rationsrechner_vorher.exe sichern
REM   2. PyInstaller-Build aus dem Repo (Ordner dieses Skripts)
REM      Ergebnis: dist\Rationsrechner.exe
REM
REM  Vor dem Build:  git pull
REM  dist\ und build\ sind nicht versioniert (.gitignore).
REM
REM  Voraussetzungen:
REM   - Python 3.13+ inkl. PyInstaller, PyQt6, openpyxl, reportlab im PATH
REM
REM  Aufruf:  build.bat
REM ============================================================

SETLOCAL ENABLEDELAYEDEXPANSION

SET SRC=%~dp0
IF "%SRC:~-1%"=="\" SET SRC=%SRC:~0,-1%
SET DIST_DIR=%SRC%\dist
SET WORK_DIR=%SRC%\build
SET LOG=%WORK_DIR%\build.log
SET EXE_NAME=Rationsrechner.exe
SET EXE_PREV=Rationsrechner_vorher.exe

echo.
echo ============================================================
echo  Rationsrechner für Pferde  –  Build  %DATE% %TIME%
echo  Quelle: %SRC%
echo ============================================================
echo.

IF NOT EXIST "%WORK_DIR%" mkdir "%WORK_DIR%"

REM ── Schritt 1: Vorherige EXE sichern ────────────────────────────────────────
IF EXIST "%DIST_DIR%\%EXE_NAME%" (
    echo [1/2] Sichere vorherige EXE als %EXE_PREV% ...
    copy /y "%DIST_DIR%\%EXE_NAME%" "%DIST_DIR%\%EXE_PREV%" >nul
    IF !ERRORLEVEL! NEQ 0 (
        echo  FEHLER: Vorherige EXE konnte nicht gesichert werden.
        pause
        exit /b 1
    )
) ELSE (
    echo [1/2] Keine vorherige EXE vorhanden.
)
echo.

REM ── Schritt 2: PyInstaller-Build ────────────────────────────────────────────
echo [2/2] Starte PyInstaller-Build ...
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
        echo     EXE: %%~fA  ^(%%~zA Bytes^)
    )
)

echo.
echo ============================================================
echo  Build abgeschlossen  –  %DATE% %TIME%
echo ============================================================
echo.
pause
