@echo off
REM HospitalOps - Terminal 2: start the React app on http://localhost:5173
cd /d "%~dp0frontend"
if not exist node_modules call npm install
call npm run dev
pause
