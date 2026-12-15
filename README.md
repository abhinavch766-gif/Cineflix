# CINEFLIX — Advanced Movie Ticket Booking System

A modern, production-style **Modular Monolith** Movie Ticket Booking Platform built with **React + TypeScript + Vite + Tailwind CSS + Framer Motion + Recharts (PWA)** and **Python + Django 4.2 LTS + Django REST Framework + MySQL 8+ InnoDB**.

## Key Features

- **Transactional Seat Reservation Engine:** 5-minute temporary seat holds (`SELECT ... FOR UPDATE` with deterministic ID locking order), automatic expiry release, and database-enforced unique active booking constraints (`active_lock_token`) preventing double-booking under simultaneous load.
- **Dynamic Pricing Engine:** Rule-based pricing combining seat category (`Standard`, `Premium`, `Recliner`), peak hours, weekends, live occupancy surge, screen type (`IMAX`, `Dolby`, `4DX`), min/max bounds, and admin manual overrides.
- **Hybrid Recommendation Engine:** Transparent weighted scoring combining content-based genre similarity, ratings, popularity velocity, and city/language affinity with cold-start fallback.
- **Simulated Payments & Idempotency:** UPI, Card, and Wallet simulator supporting deterministic success and retryable failure modes (`INSUFFICIENT_FUNDS`, `GATEWAY_TIMEOUT`, `BANK_DECLINED`), idempotency keys, and cancellation refunds.
- **QR E-Tickets & PDF Invoices:** HMAC-SHA256 signed QR codes verified at an Admin Gate Scanner + downloadable PDF tax invoices (`reportlab` + `qrcode`).
- **Theatre-Wise F&B Inventory:** Combos, veg/non-veg filters, atomic stock decrement on checkout, restock on cancellation, and `InventoryMovement` audit trail.
- **Admin Studio & Analytics:** Live Recharts dashboards backed by MySQL aggregations, SQL Views, and Stored Procedures, plus full CRUD, TMDB sync, review moderation, broadcast notifications, and audit logs.

## Quick Start

See [docs/SETUP.md](docs/SETUP.md) for full installation instructions.

1. Configure `.env` (copy from `.env.example` and set your MySQL credentials).
2. Backend:
   ```bash
   cd backend
   .venv/bin/python manage.py migrate
   .venv/bin/python manage.py setup_db_routines
   .venv/bin/python manage.py seed_cineflix
   .venv/bin/python manage.py runserver 127.0.0.1:8000
   ```
3. Frontend:
   ```bash
   cd frontend
   npm run dev
   ```
4. Open `http://127.0.0.1:5173` (Swagger OpenAPI docs at `http://127.0.0.1:8000/api/docs/`).

### Demo Credentials (After `seed_cineflix`)
- **Customer:** `aarav@cineflix.local` / `Customer@123`
- **Admin:** `admin@cineflix.local` / `Admin@12345`
