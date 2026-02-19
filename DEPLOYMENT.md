# Deployment Guide for NewsAnalyzer.AI

Yes, you can absolutely make your project go live! Since your application has a separate **Frontend (Next.js)** and **Backend (Python FastAPI)**, the best way to deploy for free/cheap is using two specialized services:

1.  **Frontend:** **Vercel** (Best for Next.js).
2.  **Backend:** **Render.com** (Best for Python).
3.  **Database:** **Neon.tech** (PostgreSQL) - *Highly Recommended* because your current SQLite database (`newsanalyze.db`) will effectively "reset" every time you redeploy on most cloud platforms.

---

## 🚀 Option 1: The "Professional" Free Tier Way (Recommended)

### Step 1: Prepare the Backend
1.  **Sign up for Render:** Go to [render.com](https://render.com) and create an account.
2.  **Create a New Web Service:** Connect your GitHub repository.
3.  **Settings:**
    *   **Root Directory:** `newsanalyze-prototype/backend`
    *   **Runtime:** Python 3
    *   **Build Command:** `pip install -r requirements.txt`
    *   **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
4.  **Environment Variables:** Add your `SECRET_KEY` and any API keys here.
5.  **Deploy:** Click "Create Web Service". Render will give you a URL (e.g., `https://newsanalyze-api.onrender.com`).

### Step 2: Prepare the Frontend
1.  **Update API URL:** In your frontend code (`frontend/app/page.tsx`, `login/page.tsx`, etc.), you currently point to `http://127.0.0.1:8000`. You need to change this to your new Render Backend URL.
    *   *Tip: Use an Environment Variable like `NEXT_PUBLIC_API_URL` instead of hardcoding it.*
2.  **Sign up for Vercel:** Go to [vercel.com](https://vercel.com).
3.  **Import Project:** Import your GitHub repository.
4.  **Framework Preset:** It should auto-detect "Next.js".
5.  **Root Directory:** Edit this to `newsanalyze-prototype/frontend`.
6.  **Environment Variables:** Add `NEXT_PUBLIC_API_URL` = `https://your-backend-url.onrender.com`.
7.  **Deploy:** Vercel will give you a live domain (e.g., `newsanalyze.vercel.app`).

---

## ⚠️ Important Note About Your Database (SQLite)
Your current project uses **SQLite** (`newsanalyze.db`), which is a file saved on the disk.
*   **The Problem:** Cloud platforms like Render/Heroku have "ephemeral" file systems. If the server restarts (which happens daily), **your database file gets deleted/reset**, and you lose all user accounts and comments.
*   **The Solution:** Use a real cloud database like **PostgreSQL**.
    1.  Sign up for **Neon.tech** (Free Tier).
    2.  Get a "Connection String" (starts with `postgres://...`).
    3.  Update your `backend/main.py` code to use this URL instead of `sqlite:///./newsanalyze.db`.
    4.  Update `requirements.txt` to include `psycopg2-binary`.

---

## ⚡ Option 2: The "All-in-One" VPS Way (Advanced)
If you want to keep using SQLite without losing data, you need a **Virtual Private Server (VPS)** like a "Droplet" on DigitalOcean or an EC2 instance on AWS (~$5/month).
1.  Rent a Linux Ubuntu server.
2.  SSH into it.
3.  Clone your repo.
4.  Run the backend with `gunicorn` or `systemd`.
5.  Run the frontend with `pm2` or build it statically.
6.  Use Nginx to map your domain to the correct ports.

---

### Need Help?
I can help you:
1.  **Refactor the frontend** to use an environment variable for the API URL (Crucial for deployment).
2.  **Switch to PostgreSQL** code if you want to use the free cloud options (Recommended).
