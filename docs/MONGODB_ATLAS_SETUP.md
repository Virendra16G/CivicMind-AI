# MongoDB Atlas M0 Free-Tier Setup Guide — CivicMind AI

CivicMind AI works with either:
- **Local MongoDB Community Service** on Windows 11 (`mongodb://localhost:27017`), OR
- **MongoDB Atlas M0 Free Tier** (recommended for shared team development and Phase 3 Atlas Vector Search).

---

## Step-by-Step: Create a Free MongoDB Atlas M0 Cluster

1. Sign up or log in at [https://www.mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas).
2. Click **Create** -> select **M0 (Free)** tier.
3. Choose Provider **AWS** and Region **Mumbai (`ap-south-1`)** for lowest latency in Maharashtra.
4. Name the cluster `CivicMindAI` and click **Create Deployment**.
5. **Create Database User:**
   - Go to **Database Access** -> **Add New Database User**.
   - Use Password authentication (e.g., `civicmind_dev`), generate a strong password, and grant **Read and write to any database**.
6. **Configure Network Access:**
   - Go to **Network Access** -> **Add IP Address**.
   - For local development, click **Add Current IP Address** (avoid `0.0.0.0/0` in production).
7. **Copy Connection String:**
   - Go to **Database** -> **Connect** -> **Drivers** -> **Python (PyMongo)**.
   - Copy the `mongodb+srv://...` URI.
8. **Configure `backend/.env` (Never commit `.env`):**
   ```env
   MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority&appName=CivicMindAI
   MONGODB_DB_NAME=civicmind_ai
   ```
9. **Verify Connectivity:**
   Start the FastAPI backend and visit `http://localhost:8000/api/v1/health/db` in your browser or PowerShell.

---

## Atlas M0 Limits Reminder

- **512 MB storage:** Never store raw PDF binaries in MongoDB.
- **Max 3 combined Atlas Search + Vector Search indexes:** Reserved for Phase 3 (`vector_index_chunks` and `bm25_index_chunks`).
- **500 max connections:** `AsyncMongoClient` is configured with `maxPoolSize=20`.
