@echo off
REM =====================================================================
REM  Label Studio starten (Doppelklick genuegt)
REM  Gemeinsam im Netzwerk labeln:  label_studio_starten.bat --host 0.0.0.0
REM
REM  Label Studio laeuft in einer eigenen, festen Umgebung:
REM  Python 3.12, label-studio 1.23.2, sentry-sdk unter Version 3.
REM  Diese Werte nur gemeinsam aendern und vorher testen!
REM =====================================================================
setlocal
cd /d "%~dp0.."
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
REM Bereits installiertes Python 3.12 bevorzugen, sonst eines herunterladen.
REM Heruntergeladene Python-Versionen landen im Projektordner (umgeht Probleme
REM mit umgeleiteten Benutzerprofilen auf Schul-PCs).
set UV_PYTHON_PREFERENCE=system
set "UV_PYTHON_INSTALL_DIR=%~dp0..\.uv-python"
where uv >nul 2>nul
if errorlevel 1 (
    echo uv fehlt. Bitte zuerst einrichten.bat im Projektordner ausfuehren.
    pause
    exit /b 1
)

REM Labeling-Oberflaeche aus config\klassen.yaml erzeugen
uv run --no-project --python 3.12 --with pyyaml python schritt2_labeln\label_studio_vorbereiten.py
if not exist daten\rohbilder mkdir daten\rohbilder

set LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true
set "LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT=%CD%\daten"

echo.
echo ^>^> Starte Label Studio (beim ersten Mal werden Pakete geladen, bitte warten) ...
echo    Beenden: dieses Fenster schliessen oder Strg + C
uvx --python 3.12 --with "sentry-sdk<3" label-studio@1.23.2 start %*
pause
