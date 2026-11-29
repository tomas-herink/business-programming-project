@echo off
REM Start the support ticket app and open it in the default browser.
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo Setting up Python packages. This only happens the first time.
    python -m venv venv
    if errorlevel 1 (
        echo Python was not found. Install Python 3, then run this file again.
        pause
        exit /b 1
    )
    venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Could not install the required packages.
        pause
        exit /b 1
    )
)

echo Starting the application at http://127.0.0.1:5000
echo Close this window, or press Ctrl+C, to stop it.
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:5000"
venv\Scripts\python.exe app.py
pause
