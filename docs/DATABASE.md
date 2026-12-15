# CINEFLIX — Database Design & SQL Documentation

## 1. Normalization (1NF → BCNF)
- **1NF:** All columns store atomic values; multi-valued relationships (`movie_genres`, `booking_seats`, `food_order_items`) are decomposed into junction tables.
- **2NF:** All non-key attributes depend on the full primary key (e.g., `booking_seats.unit_price` depends on `(booking_id, show_seat_id)`).
- **3NF / BCNF:** Transitive dependencies are eliminated: `cities` → `theatres` → `screens` → `seats` → `show_seats`; `roles` separated from `users`; `seat_categories` separated from `seats`; `food_categories` separated from `food_items`.

## 2. Tables Overview (31 Tables)
- **Identity:** `roles`, `users`, `user_profiles`
- **Catalog:** `genres`, `movies`, `movie_genres`
- **Venues & Inventory:** `cities`, `theatres`, `screens`, `seat_categories`, `seats`, `shows`, `show_seats`, `seat_holds`
- **Pricing:** `pricing_rules`, `show_pricing`
- **Orders & Payments:** `bookings`, `booking_seats`, `payments`, `payment_transactions`, `refunds`
- **Food & Beverage:** `food_categories`, `food_items`, `food_orders`, `food_order_items`, `inventory_movements`
- **Engagement & Governance:** `reviews`, `watchlists`, `notifications`, `notification_logs`, `audit_logs`

## 3. Critical Constraints & Indexes
- `show_seats`: `UNIQUE(show_id, seat_id)` + composite index `idx_showseat_status_exp (show_id, status, hold_expires_at)` for rapid availability & expiry cleanup.
- `booking_seats`: `active_lock_token` unique nullable column (`"<show_id>:<seat_id>"` when `ACTIVE`, `NULL` when `CANCELLED`), guaranteeing at the MySQL storage level that two active bookings can never claim the same seat while allowing rebooking after cancellation.
- `bookings` & `payments`: `UNIQUE(idempotency_key)` preventing duplicate charges/orders on network retries.

## 4. MySQL Views & Stored Procedures
Defined in [backend/sql/views_and_procs.sql](../backend/sql/views_and_procs.sql) and applied via `python manage.py setup_db_routines`:
- **`vw_show_occupancy_summary`**: Real-time booked/held/available counts and occupancy percentage per show.
- **`vw_daily_revenue_summary`**: Daily confirmed ticket, F&B, and gross revenue rollup.
- **`vw_movie_performance`**: Movie-level confirmed bookings, tickets sold, and gross revenue.
- **`sp_release_expired_seat_holds()`**: Atomic stored procedure releasing expired `HELD` seats.
- **`sp_theatre_revenue_report(start_date, end_date)`**: Parameterized date-range revenue report by theatre.
