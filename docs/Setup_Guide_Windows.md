# HospitalOps – Beginner Setup & Execution Guide (Windows 11)

Follow the phases in order. Each step says **what to do, the exact command, what you should see, and how to check it worked.**

## Progress checklist
| # | Phase | Status in this zip |
|---|---|---|
| 1 | Environment setup & folder structure | You do this (Phase 1 below) |
| 2 | Data generation & cleaning | Code complete – run `setup.bat` |
| 3 | SQLite schema, import, 30 SQL queries, 5 views | Code complete |
| 4 | Flask backend + authentication | Code complete |
| 5 | React login / register / dashboard | Code complete |
| 6 | Patients, admissions, appointments pages | Code complete |
| 7 | Python analytics & Excel export | Code complete |
| 8 | Power BI dashboard | **You build it** – `powerbi/PowerBI_Instructions.md` |
| 9 | Tableau dashboard | **You build it** – `tableau/Tableau_Instructions.md` |
| 10 | Testing, README, GitHub | Tests included; you push to GitHub |

---

## Phase 1 – Install the software (≈ 30–45 min, all free)

### 1. Python
1. Go to https://www.python.org/downloads/ → **Download Python 3.12** (any 3.10+ works).
2. Run the installer. **Tick "Add python.exe to PATH"** at the bottom of the first screen → *Install Now*.
3. Windows Settings → *Apps → Advanced app settings → App execution aliases* → turn **off** `python.exe` and `python3.exe` (stops the Microsoft Store popping up).

### 2. Node.js
https://nodejs.org/ → download **LTS** → install with defaults (npm comes with it).

### 3. VS Code
https://code.visualstudio.com/ → install → tick *Add "Open with Code"*. Recommended extensions (Extensions icon, left bar): **Python** (Microsoft), **ES7+ React snippets**, **SQLite Viewer**.

### 4. Git
https://git-scm.com/downloads → Windows → install with defaults.

### 5. Power BI Desktop (for Phase 8)
Microsoft Store → search *Power BI Desktop* → Get. (Windows only, free.)

### 6. Tableau Public (for Phase 9)
https://public.tableau.com/ → *Create → Download the app* → install → create a free account.

### Verify (open a **new** Command Prompt: Win + R → `cmd` → Enter)
```bat
python --version
pip --version
node --version
npm --version
git --version
```
Expected (numbers may be higher):
```
Python 3.12.x
pip 24.x from ...
v20.x.x  (or v22.x.x)
10.x.x
git version 2.4x.x.windows.1
```
If any says *"is not recognized"*, reinstall that tool and reopen the terminal.

### Put the project in place
1. Unzip `HospitalOps.zip` to drive D: so you have `D:\HospitalOps\README.md`.
   (No D: drive? Use `C:\HospitalOps` and replace `D:` in every command.)
2. Check:
   ```bat
   cd /d D:\HospitalOps
   dir
   ```
   You should see `backend`, `frontend`, `data`, `scripts`, `sql`, `setup.bat` …

The folder structure is already created. To recreate the empty data/report folders manually (only if missing):
```bat
mkdir data\raw data\processed data\exports reports\charts screenshots
```
PowerShell: `New-Item -ItemType Directory -Force data\raw, data\processed, data\exports, reports\charts, screenshots`

### Create the virtual environment & install packages
**Easiest:** double-click `setup.bat` – it does everything in Phases 1–7 (≈ 3–6 min). Expected last lines:
```
SETUP COMPLETE
Admin login : admin@hospitalops.local / Admin@12345
User login  : analyst@hospitalops.local / Analyst@12345
```

**Manual (to learn each step)** – CMD:
```bat
cd /d D:\HospitalOps
python -m venv venv                     REM creates an isolated Python in venv\
venv\Scripts\activate                   REM prompt now starts with (venv)
python -m pip install --upgrade pip
pip install -r backend\requirements.txt REM Flask, pandas, numpy, matplotlib, openpyxl, pytest...
copy .env.example .env                  REM then edit SECRET_KEY inside .env
```
PowerShell:
```powershell
cd D:\HospitalOps
python -m venv venv
.\venv\Scripts\Activate.ps1      # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
Copy-Item .env.example .env
```
Verify: `pip list` shows Flask, pandas, numpy, matplotlib, openpyxl, pytest.

### The React app (already created with Vite)
The `frontend` folder was scaffolded the same way `npm create vite@latest frontend -- --template react` would, then filled with the project code. You only need:
```bat
cd /d D:\HospitalOps\frontend
npm install
```
Expected: `added ~100 packages`. Verify: a `node_modules` folder appears.

### Two terminals in VS Code
1. VS Code → **File → Open Folder → D:\HospitalOps**.
2. **Terminal → New Terminal** (or Ctrl + `). This is Terminal 1.
3. Click the **+** icon in the terminal panel → Terminal 2. Click the names on the right side of the panel to switch. Rename: right-click → *Rename* → "backend" / "frontend".
4. Default shell: click ▾ next to **+** → *Select Default Profile* → **Command Prompt** (simplest for this guide).

✅ **Phase 1 done when:** all five version commands work, `setup.bat` finished without errors.

---

## Phases 2–7 – what setup.bat ran (you can re-run any step)
```bat
cd /d D:\HospitalOps
venv\Scripts\activate
python scripts\generate_data.py      REM data\raw\*.csv  (10 files, seed 42)
python scripts\clean_data.py         REM data\processed\*.csv + reports\data_quality_report.md
python sql\import_data.py            REM data\hospitalops.db with tables + views
python backend\seed_admin.py         REM demo admin + analyst accounts
python scripts\run_sql.py sql\advanced_queries.sql
python scripts\exploratory_analysis.py
python scripts\operations_analysis.py   REM shows "SQL vs Python validation ... OK"
python scripts\create_charts.py
python scripts\export_excel.py
```
Expected for `generate_data.py`:
```
Generating SYNTHETIC data for <start> .. <today> (seed=42)
  data/raw/patients.csv             8015 rows
  data/raw/admissions.csv           ~8600 rows
  ...
```
(Exact admission counts depend on the end date; with `--end-date 2026-11-27` they are always identical.)

---

## Running the project every day
**Terminal 1**
```bat
cd D:\HospitalOps\backend
..\venv\Scripts\activate
python app.py
```
**Terminal 2**
```bat
cd D:\HospitalOps\frontend
npm run dev
```
Open **http://localhost:5173** → choose **User Login** or **Admin Login**. Stop servers with **Ctrl + C**.

Verify the API alone: open http://127.0.0.1:5000/api/health → `{"success": true, "data": {"status": "ok", "database": "ok", "patients": 8000 ...}}`.

---

## Phase 10 – tests
```bat
cd D:\HospitalOps\backend
..\venv\Scripts\activate
python -m pytest -v
```
Expected final line: `32 passed in …s`.

---

## One-day plan (10 hours)
| Hour | Task | Done when |
|---|---|---|
| 1 | Install tools, unzip, `setup.bat` | Version checks + setup complete |
| 2 | Read `generate_data.py`, `clean_data.py`, `reports/data_quality_report.md` | You can explain each cleaning step |
| 3 | Run the 3 SQL files; read views.sql | You can explain Q21–Q30 |
| 4 | Read backend routes & `analytics_service.py`; try Postman | Login + summary work in Postman |
| 5 | Run app; test both logins, register, dashboard filters | Screens match screenshots |
| 6 | Patients, admissions, appointments CRUD | Add patient, admit, discharge |
| 7 | Open the Excel workbook; build one PivotTable | Pivot works |
| 8 | Power BI (guide) | PBIX saved + screenshots |
| 9 | Tableau (guide) | ≥1 dashboard published |
| 10 | pytest, push to GitHub, practise the demo script | Repo live |

**If short on time:** app + SQL + Excel are already done; prioritise Power BI page 1, one Tableau dashboard, GitHub push, and write any unfinished items under *Future enhancements* honestly.
