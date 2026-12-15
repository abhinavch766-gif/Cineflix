# CINEFLIX — Installation & Local Setup Guide

## Prerequisites
- Python 3.9+ (with `venv`)
- Node.js 20+ & `npm`
- MySQL 8+ (InnoDB enabled)
- Optional: TMDB API Key (if omitted, `seed_cineflix` provides a complete local movie dataset)

## 1. MySQL Database Provisioning
Start your local MySQL daemon and run:
```sql
CREATE DATABASE IF NOT EXISTS cineflix_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'cineflix_user'@'127.0.0.1' IDENTIFIED BY 'Cineflix@2026!';
GRANT ALL PRIVILEGES ON cineflix_db.* TO 'cineflix_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON test_cineflix_db.* TO 'cineflix_user'@'127.0.0.1';
FLUSH PRIVILEGES;
```

## 2. Environment Configuration
Copy `.env.example` to `.env` at the repository root and update `DB_USER`, `DB_PASSWORD`, and optionally `TMDB_API_KEY`.

## 3. Backend Setup
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py setup_db_routines
.venv/bin/python manage.py seed_cineflix
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

## 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open **`http://127.0.0.1:5173`**.
