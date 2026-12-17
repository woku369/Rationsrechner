@echo off
REM ============================================================
REM  Rationsrechner für Pferde
REM  Startskript fuer Benutzer: wolfg
REM  Rechner-spezifischer Python-Pfad hartcodiert
REM ============================================================

TITLE Rationsrechner für Pferde

REM --- Umgebungsvariablen bereinigen (verhindert site.py-Fehler bei UNC-venv) ---
SET VIRTUAL_ENV=
SET VIRTUAL_ENV_PROMPT=
SET PYTHONHOME=
SET PYTHONPATH=

REM --- App-Verzeichnis und Skript ---
SET APP_DIR=\\100.121.103.107\Gurktaler Daten\Rationsrechner
SET APP_SCRIPT=%APP_DIR%\main.py

REM --- Python fuer Benutzer wolfg ---
SET PYTHON=C:\Users\wolfg\AppData\Local\Programs\Python\Python313\python.exe

REM --- Auf lokales Verzeichnis wechseln (UNC-Pfad als CWD macht Python 3.13+PyQt6 Probleme) ---
pushd "%USERPROFILE%"

REM --- Python pruefen ---
IF NOT EXIST "%PYTHON%" (
    echo.
    echo ============================================================
    echo  FEHLER: Python nicht gefunden unter:
    echo    %PYTHON%
    echo.
    echo  Bitte Python 3.11 oder neuer installieren:
    echo    https://www.python.org/downloads/
    echo ============================================================
    echo.
    popd
    pause
    exit /b 1
)

REM --- Skript pruefen ---
IF NOT EXIST "%APP_SCRIPT%" (
    echo.
    echo ============================================================
    echo  FEHLER: Hauptskript nicht gefunden:
    echo    %APP_SCRIPT%
    echo.
    echo  Bitte Netzwerkverbindung zu 100.121.103.107 pruefen.
    echo ============================================================
    echo.
    popd
    pause
    exit /b 1
)

REM --- Anwendung starten ---
"%PYTHON%" "%APP_SCRIPT%"

IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo ============================================================
    echo  FEHLER: Rationsrechner wurde mit Fehlercode %ERRORLEVEL% beendet.
    echo  Bitte die Fehlermeldung oben pruefen.
    echo ============================================================
    echo.
    popd
    pause
    exit /b %ERRORLEVEL%
)

popd
