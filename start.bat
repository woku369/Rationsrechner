@echo off
REM ============================================================
REM  Gurktaler Pferdefutter-Rationsrechner
REM  Startskript fuer \\100.121.103.107
REM  Hinweis: Fuer lautlosen Doppelklick-Start "Rationsrechner starten.vbs" verwenden
REM ============================================================

TITLE Gurktaler Rationsrechner

REM --- Umgebungsvariablen bereinigen (verhindert site.py-Fehler bei UNC-venv) ---
SET VIRTUAL_ENV=
SET VIRTUAL_ENV_PROMPT=
SET PYTHONHOME=
SET PYTHONPATH=

REM --- App-Verzeichnis und Skript ---
SET APP_DIR=\\100.121.103.107\Gurktaler Daten\Rationsrechner
SET APP_SCRIPT=%APP_DIR%\main.py

REM --- Auf lokales Verzeichnis wechseln (UNC-Pfad als CWD macht Python 3.13+PyQt6 Probleme) ---
pushd "%USERPROFILE%"

REM --- Python suchen (mehrere gaengige Installationsorte) ---
SET PYTHON=

IF EXIST "C:\Python313\python.exe"                                           SET PYTHON=C:\Python313\python.exe
IF "%PYTHON%"=="" IF EXIST "C:\Python312\python.exe"                        SET PYTHON=C:\Python312\python.exe
IF "%PYTHON%"=="" IF EXIST "C:\Python311\python.exe"                        SET PYTHON=C:\Python311\python.exe
IF "%PYTHON%"=="" IF EXIST "C:\Python310\python.exe"                        SET PYTHON=C:\Python310\python.exe
IF "%PYTHON%"=="" IF EXIST "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" SET PYTHON=%LOCALAPPDATA%\Programs\Python\Python313\python.exe
IF "%PYTHON%"=="" IF EXIST "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" SET PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe
IF "%PYTHON%"=="" IF EXIST "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" SET PYTHON=%LOCALAPPDATA%\Programs\Python\Python311\python.exe

IF "%PYTHON%"=="" (
    echo.
    echo ============================================================
    echo  FEHLER: Python wurde auf diesem Rechner nicht gefunden.
    echo.
    echo  Gesuchte Pfade:
    echo    C:\Python313\python.exe
    echo    C:\Python312\python.exe  usw.
    echo    %%LOCALAPPDATA%%\Programs\Python\Python31x\python.exe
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
