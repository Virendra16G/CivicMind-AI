# Environment Variables Reference — CivicMind AI

Never commit `.env` files to Git. Always copy from `.env.example` and fill in local values.

| File | Variable | Default (Local) | Purpose |
| :--- | :--- | :--- | :--- |
| `backend/.env` | `APP_NAME` | `CivicMind AI API` | Display name in FastAPI docs & health responses |
| `backend/.env` | `APP_ENV` | `development` | `development`, `staging`, or `production` |
| `backend/.env` | `API_V1_PREFIX` | `/api/v1` | REST API version prefix |
| `backend/.env` | `LOG_LEVEL` | `INFO` | Python logging level (`DEBUG`, `INFO`, `WARNING`) |
| `backend/.env` | `MONGODB_URI` | `mongodb://localhost:27017` | Local MongoDB or MongoDB Atlas SRV URI |
| `backend/.env` | `MONGODB_DB_NAME` | `civicmind_ai` | Target MongoDB database name |
| `backend/.env` | `MONGODB_MAX_POOL_SIZE` | `20` | Max PyMongo Async connection pool size (M0 safe) |
| `backend/.env` | `MONGODB_MIN_POOL_SIZE` | `2` | Min PyMongo Async connection pool size |
| `backend/.env` | `MONGODB_CONNECT_TIMEOUT_MS` | `5000` | Server selection timeout in milliseconds |
| `backend/.env` | `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed Web/Expo origins |
| `apps/web/.env` | `VITE_API_BASE_URL` | `http://localhost:8000` | Base URL for FastAPI backend |
| `apps/mobile/.env` | `EXPO_PUBLIC_API_BASE_URL` | `http://localhost:8000` | Base URL for FastAPI (`10.0.2.2:8000` on Android emulator; `<LAN_IP>:8000` on physical phone) |
