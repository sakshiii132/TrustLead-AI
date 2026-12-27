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

**Backend window**, from `trustlead-ai`:

```powershell
Set-Location backend
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

**Frontend window**, from `trustlead-ai`:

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

## Production Troubleshooting (Vercel + Render)

This section applies to the hosted application, not your local development setup.

### Understanding production errors

The deployed application uses:

- **Frontend:** https://trust-lead-ai.vercel.app
- **Backend:** https://trustlead-ai-backend.onrender.com

If the frontend displays `Backend offline`, `Failed to fetch`, or a `502 Bad Gateway` error, the hosted backend may be temporarily unavailable.

A browser message such as `No Access-Control-Allow-Origin header` does not automatically mean that CORS is incorrectly configured. If Render returns a 502 response, the error response may not contain the expected CORS headers.

### Verify backend availability

Open PowerShell and run:

**1. Check backend health**

```powershell
curl.exe -i https://trustlead-ai-backend.onrender.com/health
```

Expected result: `HTTP 200 OK` with a healthy service response.

**2. Verify production CORS**

```powershell
curl.exe -i -H "Origin: https://trust-lead-ai.vercel.app" https://trustlead-ai-backend.onrender.com/health
```

Look for the following response header:

```text
access-control-allow-origin: https://trust-lead-ai.vercel.app
```

**3. Check dashboard metrics**

```powershell
curl.exe -i -H "Origin: https://trust-lead-ai.vercel.app" https://trustlead-ai-backend.onrender.com/api/dashboard/metrics
```

Expected result: `HTTP 200 OK` with a successful dashboard metrics response.

### If the backend returns HTTP 502

1. Open the [Render Dashboard](https://dashboard.render.com/).
2. Select the TRUSTLEAD AI backend service.
3. Check the service status and latest deployment.
4. Inspect deployment logs for startup failures, application crashes, or database connection errors.
5. If necessary, investigate the reported error before restarting or redeploying the service.
6. Once the backend responds successfully, return to the deployed frontend.

Hard-refresh the application using:

```text
Ctrl + Shift + R
```

Then verify that the dashboards and API requests are working.

**Important:** Check the actual HTTP response and Render deployment logs before changing application code, CORS settings, or environment variables.

### December 27, 2026: Production diagnostic note

During the investigation of intermittent production errors:

- The frontend initially reported HTTP 502, failed API requests, and missing CORS headers.
- Subsequent tests confirmed that the backend health endpoint returned HTTP 200.
- The dashboard metrics endpoint also returned HTTP 200.
- The production CORS header was successfully verified.
- No application-code failure was confirmed during the subsequent checks.

The available evidence points to intermittent Render backend availability rather than a confirmed application-code or CORS configuration defect. However, the original cause remains unconfirmed because it has not been conclusively established from Render deployment logs.

If similar errors occur again, verify backend availability and inspect Render logs before making application changes.

---

**Local development:** Uses SQLite and does not require a separate database installation.

**Production deployment:** Uses the hosted Vercel frontend, Render backend, and configured production database.
