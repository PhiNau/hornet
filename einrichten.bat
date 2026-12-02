@echo off
REM =====================================================================
REM  Einmalige Einrichtung unter Windows (ohne Administratorrechte)
REM  Doppelklick genuegt. Installiert "uv", das die passende Python-
REM  Version (3.12) und alle Pakete in festen Versionen besorgt.
REM =====================================================================
setlocal
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
REM Bereits installiertes Python 3.12 bevorzugen, sonst eines herunterladen.
REM Heruntergeladene Python-Versionen landen im Projektordner (umgeht Probleme
REM mit umgeleiteten Benutzerprofilen auf Schul-PCs).
set UV_PYTHON_PREFERENCE=system
set "UV_PYTHON_INSTALL_DIR=%~dp0.uv-python"

where uv >nul 2>nul
if errorlevel 1 (
    echo ^>^> Installiere uv ...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    set "PATH=%USERPROFILE%\.local\bin;%PATH%"
)
where uv >nul 2>nul
if errorlevel 1 (
    echo FEHLER: uv konnte nicht installiert werden. Alternative:  winget install astral-sh.uv
    pause
    exit /b 1
)

echo ^>^> Richte Projekt-Umgebung .venv ein (Python 3.12 + Pakete, dauert beim ersten Mal einige Minuten) ...
uv sync
if errorlevel 1 (
    echo FEHLER bei uv sync. Bitte die Meldung oben an die Lehrkraft geben.
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo  Fertig!
echo  In jedem neuen Terminal im Projektordner zuerst:   .venv\Scripts\activate
echo  Danach z. B.:  python schritt1_bilder_sammeln\bilder_laden.py --test
echo  Label Studio:  schritt2_labeln\label_studio_starten.bat
echo ======================================================================
pause
