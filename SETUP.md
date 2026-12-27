# TRUSTLEAD AI: Setup Guide (Windows PowerShell)

## 1. Install these first

- [Git](https://git-scm.com/downloads)
- [Python 3.14](https://www.python.org/downloads/)
- [Node.js](https://nodejs.org/) 22.12 or later

Check the versions:

```powershell
git --version
py -3.14 --version
node --version
npm --version
```

## 2. Download the project

```powershell
git clone https://github.com/sakshiii132/trustlead-ai.git
Set-Location trustlead-ai
```

## 3. Set up and start the backend

From the `trustlead-ai` folder:

```powershell
Set-Location backend
py -3.14 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Keep this window open. Check that http://127.0.0.1:8000/health shows `healthy`.

## 4. Set up and start the frontend

Open a **second** PowerShell window in the `trustlead-ai` folder:

```powershell
Set-Location frontend
npm ci
npm run dev -- --port 5173 --strictPort
```

Open **http://localhost:5173**. Use `localhost`, not `127.0.0.1`.

## 5. Try it with the sample data

1. Open **Lead Intelligence**.
2. Choose `sample_data\sample_leads.csv`.
3. Select **Upload dataset**, then run the analyses.

## Starting it again later

Backend window, from `trustlead-ai`:

```powershell
Set-Location backend
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

Frontend window, from `trustlead-ai`:

```powershell
Set-Location frontend
npm run dev -- --port 5173 --strictPort
```

Press `Ctrl + C` in each window to stop.

## Common problems

| Problem | Fix |
|---|---|
| `py -3.14` not found | Install Python 3.14, then open a new window |
| Script activation is blocked | Run the `Set-ExecutionPolicy` line, then activate again |
| `No module named app` | Run the backend command from the `backend` folder |
| Page says "Backend offline" | Check that the backend window is still running |
| Port 5173 or 8000 is busy | Close the other program using it |

The application stores data in a local SQLite file, so no database setup is needed. Leave `DATABASE_URL` unset for local use.

## Live deployment errors

This applies to the hosted app, not your local setup.

> **Troubleshooting note (project health vs. Render availability):** During the December 27, 2026 investigation, no application-code failure was confirmed in TRUSTLEAD AI. The health and dashboard metrics endpoints and the production CORS header passed subsequent verification. The intermittent 502 errors appear to be associated with Render backend availability, but the original cause remains unconfirmed because it has not been established from deployment logs. A 502 can also follow an application crash or failed start, so application code is not ruled out. If this happens again, check Render service status and deployment logs before modifying application code or CORS settings.
