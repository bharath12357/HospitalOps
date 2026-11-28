@echo off
REM HospitalOps - run the pytest suite
cd /d "%~dp0backend"
call ..\venv\Scripts\activate.bat || (echo Run setup.bat first. & pause & exit /b 1)
python -m pytest -v
pause
