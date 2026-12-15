# CINEFLIX — Test & Performance Report

All results below were recorded directly against local **MySQL 9.7.1 (InnoDB)**, **Django 4.2.30**, and **Vite 5.4.21 + React 18**.

## 1. Backend Pytest Suite (`pytest -v --cov=apps`)
- **Result:** **7 passed, 0 failed** in `6.06s`
- **Overall Backend Coverage:** **74%** (`3260` statements, `863` missed, primarily management seed/setup scripts)
- **Test Cases Verified:**
  1. `test_register_hashes_with_argon2_and_forces_customer_role` — **PASSED** (verifies `argon2$` password prefix & privilege escalation protection).
  2. `test_rbac_blocks_customer_from_admin_endpoints` — **PASSED** (`403 Forbidden` for Customer on admin analytics/movie endpoints; `200 OK` for Admin).
  3. `test_full_booking_payment_failure_retry_qr_pdf_and_cancel_workflow` — **PASSED** (seat hold → booking + F&B stock decrement → simulated `INSUFFICIENT_FUNDS` 402 failure → retry `SUCCESS` + idempotency replay check → `%PDF-` invoice download → HMAC QR verification → cancellation restock & refund creation).
  4. `test_dynamic_pricing_rules_clamping_and_override` — **PASSED** (rule multipliers, `[min_price, max_price]` clamping, and admin manual override).
  5. `test_hybrid_recommendation_personalization_and_cold_start` — **PASSED** (cold-start popularity/rating ranking + personalized genre affinity ranking with `reason_tags`).
  6. `test_expired_hold_is_automatically_released` — **PASSED** (expired `SeatHold` transitions to `EXPIRED` and frees `ShowSeat` for another customer).
  7. `test_concurrent_seat_hold_prevents_double_booking` — **PASSED** (`ThreadPoolExecutor(max_workers=2)` hitting MySQL InnoDB simultaneously for the same `(show_id, seat_id)` yields `['CONFLICT', 'SUCCESS']` and `1` active `SeatHold`).

## 2. Controlled Load Test (`tests/load_test.py --users 220 --workers 30`)
- **Total Simulated User Journeys:** `220` (`30` concurrent worker threads)
- **Completion Time:** `6.76s` (`32.6 req/s`)
- **Browse Latency:** `p50 = 72.3 ms`, `max = 502.9 ms`
- **Contested Seat Holds (10 target seats across concurrent users):**
  - `201 Created`: **10**
  - `409 Conflict` (double-hold prevented): **25**
  - `429 Too Many Requests` (DRF burst rate limiting active): **163**
  - Connection/timeout errors: `4`

## 3. Database Views & Stored Procedures Check
- `manage.py setup_db_routines`: **7 MySQL views/procedures applied**
- `vw_movie_performance`: `14` rows queried cleanly
- `vw_show_occupancy_summary`: `292` rows queried cleanly
- `CALL sp_theatre_revenue_report('2026-01-01', '2027-12-31')`: returned live ticket, F&B, and total revenue across all `13` theatres.

## 4. Frontend Build & Playwright E2E (`npx playwright test`)
- **TypeScript + Vite + PWA Build (`npm run build`):** **PASSED** (`tsc -b && vite build`, `2623 modules transformed`, Workbox SW precached `7` entries).
- **Playwright E2E Suite:** **2 passed, 0 failed** in `4.3s`
  1. Customer login → movie discovery → showtime selection → live seat map lock (5:00 hold) → simulated payment → `/my-bookings?confirmed=CNFX-...` (`2.1s`)
  2. Admin login → `/admin` Executive Analytics dashboard (`1.5s`)
