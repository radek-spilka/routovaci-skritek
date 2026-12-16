@echo off
rem Spusti web. Kdyz chybi virtualni prostredi .venv, nejdriv ho vytvori a nainstaluje knihovny.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Vytvarim virtualni prostredi .venv ...
    py -m venv .venv 2>nul || python -m venv .venv
    if not exist ".venv\Scripts\python.exe" (
        echo Nepodarilo se vytvorit .venv - je nainstalovany Python?
        pause
        exit /b 1
    )
    echo Instaluji knihovny z requirements.txt ...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Instalace knihoven selhala - zkontroluj pripojeni k internetu.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -m uvicorn app.main:app --reload
pause
