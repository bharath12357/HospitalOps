@echo off
REM ==================================================================
REM  HospitalOps - ONE-TIME SETUP (Windows 11)
REM  Double-click this file, or run in CMD / PowerShell:  .\setup.bat
REM  Needs: Python 3.10+ and Node.js 18+ installed and on PATH.
REM ==================================================================
cd /d "%~dp0"
echo.
echo [1/8] Checking Python and Node...
python --version || (echo ERROR: Python not found. Install from https://www.python.org/downloads/ and tick "Add python.exe to PATH". & pause & exit /b 1)
node --version || (echo ERROR: Node.js not found. Install the LTS version from https://nodejs.org/ & pause & exit /b 1)

echo [2/8] Creating virtual environment in venv\ ...
if not exist venv\Scripts\python.exe python -m venv venv
call venv\Scripts\activate.bat || (echo ERROR: could not activate venv & pause & exit /b 1)

echo [3/8] Installing Python packages...
python -m pip install --upgrade pip
pip install -r backend\requirements.txt || (echo ERROR: pip install failed & pause & exit /b 1)

if not exist .env (
  echo [4/8] Creating .env from .env.example with a random SECRET_KEY...
  python -c "import secrets,pathlib;t=pathlib.Path('.env.example').read_text();pathlib.Path('.env').write_text(t.replace('change-me-to-a-long-random-string',secrets.token_hex(32)))"
) else (
  echo [4/8] .env already exists - keeping it.
)

echo [5/8] Generating and cleaning synthetic data...
python scripts\generate_data.py || (pause & exit /b 1)
python scripts\clean_data.py || (pause & exit /b 1)

echo [6/8] Building SQLite database and demo accounts...
python sql\import_data.py || (pause & exit /b 1)
python backend\seed_admin.py || (pause & exit /b 1)

echo [7/8] Creating analytics reports, charts and Excel workbook...
python scripts\exploratory_analysis.py > nul
python scripts\operations_analysis.py
python scripts\create_charts.py
python scripts\export_excel.py

echo [8/8] Installing frontend packages (takes 1-3 minutes)...
cd frontend
call npm install || (echo ERROR: npm install failed & pause & exit /b 1)
cd ..

echo.
echo ==================================================================
echo  SETUP COMPLETE
echo  Next: double-click run_backend.bat, then run_frontend.bat
echo  Open http://localhost:5173
echo  Admin login : admin@hospitalops.local / Admin@12345
echo  User login  : analyst@hospitalops.local / Analyst@12345
echo ==================================================================
pause
