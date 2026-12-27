# Local Development Setup Guide (Windows 11 PowerShell)

All services run directly on Windows 11 **without requiring Docker**.

---

## Prerequisites

- **Python 3.11+** (tested on Python 3.13)
- **Node.js 20+** and **npm 10+** (tested on Node 22)
- **MongoDB** (Local Windows Service running on `localhost:27017` OR a free MongoDB Atlas M0 cluster — see `docs/MONGODB_ATLAS_SETUP.md`)

---

## 1. Backend Setup (`backend/`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify in another PowerShell window:
```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/health/db
```

Run automated backend tests:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -v -p no:cacheprovider
```

Bootstrap the initial administrator account (run once per environment; never hardcode credentials):
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.cli.bootstrap_admin
```

---

## 2. Web Frontend Setup (`apps/web/`)

```powershell
cd apps\web
Copy-Item .env.example .env
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 3. Mobile Application Setup (`apps/mobile/`)

```powershell
cd apps\mobile
Copy-Item .env.example .env
npm install
npx expo start
```

- Press **`w`** to test in a browser, or scan the QR code with **Expo Go** on Android.
- **Android Emulator:** Set `EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8000` in `apps/mobile/.env`.
- **Physical Android Phone (same Wi-Fi):** Run `ipconfig` in PowerShell to find your IPv4 address (e.g., `192.168.1.10`) and set `EXPO_PUBLIC_API_BASE_URL=http://192.168.1.10:8000`. Make sure the backend is started with `--host 0.0.0.0`.

---

## 4. Optional Docker Setup

If Docker Desktop is installed:
```powershell
Copy-Item backend\.env.example backend\.env
docker compose up --build
```
