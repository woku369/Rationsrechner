@echo off
REM ============================================================
REM  Rationsrechner für Pferde
REM  Build-Skript  –  erstellt portable Rationsrechner.exe
REM
REM  Was dieses Skript macht:
REM   1. PyInstaller-Build direkt aus dem lokalen Repo (Ordner dieses Skripts)
REM   2. Vorherige EXE im Repo-Ordner als Rationsrechner_vorher.exe sichern,
REM      neue EXE in den Repo-Ordner kopieren
REM
REM  Vor dem Build:  git pull
REM  Die EXE ist nicht versioniert (*.exe in .gitignore).
REM
REM  Voraussetzungen:
REM   - Python 3.13+ inkl. PyInstaller, PyQt6, openpyxl, reportlab im PATH
REM
REM  Aufruf:  build.bat
REM           build.bat --no-copy   (nur bauen, EXE bleibt in C:\Build\dist)
REM ============================================================

SETLOCAL ENABLEDELAYEDEXPANSION

SET SRC=%~dp0
IF "%SRC:~-1%"=="\" SET SRC=%SRC:~0,-1%
SET WORK_DIR=C:\Build\work
SET DIST_DIR=C:\Build\dist
SET LOG=C:\Build\build.log
SET EXE_NAME=Rationsrechner.exe
SET EXE_PREV=Rationsrechner_vorher.exe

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

REM ── Schritt 2: EXE in den Repo-Ordner kopieren ──────────────────────────────
IF %DO_COPY% EQU 0 (
    echo [2/2] Kopieren uebersprungen ^(--no-copy^).
    goto :done
)

echo [2/2] Kopiere EXE nach %SRC% ...
IF NOT EXIST "%DIST_DIR%\%EXE_NAME%" (
    echo  FEHLER: %DIST_DIR%\%EXE_NAME% nicht gefunden.
    pause
    exit /b 1
)

REM Vorherige EXE als Rationsrechner_vorher.exe sichern
IF EXIST "%SRC%\%EXE_NAME%" (
    move /y "%SRC%\%EXE_NAME%" "%SRC%\%EXE_PREV%" >nul
    IF !ERRORLEVEL! NEQ 0 (
        echo  FEHLER: Vorherige EXE konnte nicht gesichert werden ^(laeuft sie noch?^).
        pause
        exit /b 1
    )
    echo     Vorherige EXE als %EXE_PREV% gesichert.
)

copy /y "%DIST_DIR%\%EXE_NAME%" "%SRC%\%EXE_NAME%" >nul
IF %ERRORLEVEL% NEQ 0 (
    echo  FEHLER beim Kopieren der EXE!
    pause
    exit /b 1
)

echo     Ziel: %SRC%\%EXE_NAME%

:done
echo.
echo ============================================================
echo  Build abgeschlossen  –  %DATE% %TIME%
echo ============================================================
echo.
pause
