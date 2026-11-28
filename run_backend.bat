@echo off
REM HospitalOps - Terminal 1: start the Flask API on http://127.0.0.1:5000
cd /d "%~dp0backend"
call ..\venv\Scripts\activate.bat || (echo Run setup.bat first. & pause & exit /b 1)
python app.py
pause
