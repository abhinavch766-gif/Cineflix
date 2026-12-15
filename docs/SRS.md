# CINEFLIX — Software Requirements Specification (SRS)

## 1. Introduction
### 1.1 Purpose
CINEFLIX is a database-driven, transactional Movie Ticket Booking Platform designed to model real-world cinema ticketing reliability, dynamic pricing, theatre food inventory, and personalized discovery.

### 1.2 Scope
The platform supports two strict roles (**Customer** and **Admin**) across a modular monolithic architecture backed by MySQL InnoDB.

## 2. User Roles & Capabilities
- **Customer:** Registration/login, city selection, movie search/filtering, trailer viewing, real-time auditorium seat selection with 5-minute locks, F&B pre-ordering, simulated UPI/Card/Wallet checkout, QR/PDF e-tickets, booking cancellation & refunds, reviews, watchlist, and notifications.
- **Admin:** Full management of movies (including TMDB API sync), cities/theatres/screens/seat maps, show scheduling, dynamic pricing rules & overrides, booking inspection & QR gate verification, refund approvals, F&B inventory adjustments, review moderation, notification broadcasts, analytics dashboards, and audit logs.

## 3. Functional Requirements
- **FR-01 Authentication & RBAC:** Argon2 password hashing, JWT access/refresh tokens with rotation & blacklist, and strict role enforcement (`IsAdminRole` vs `IsCustomerRole`).
- **FR-02 Transactional Seat Locking:** Holding seats acquires InnoDB row locks (`SELECT ... FOR UPDATE`), enforces max 10 seats/hold, sets a 300-second TTL, and automatically releases expired holds.
- **FR-03 Double-Booking Prevention:** Concurrent attempts to lock or confirm the same `(show, seat)` must allow at most one winner and return `409 Conflict` to competing clients.
- **FR-04 Dynamic Pricing:** Server computes category prices using base price, category multiplier, time/weekend rules, occupancy ratio, demand velocity, and optional admin manual overrides clamped to `[min_price, max_price]`.
- **FR-05 Idempotent Checkout & Simulated Payments:** `POST /api/bookings/` and `POST /api/payments/checkout/` enforce unique `idempotency_key`s. No real payment credentials are collected.
- **FR-06 Cryptographic QR & PDF E-Tickets:** Confirmed bookings generate HMAC-SHA256 signed QR payloads verifiable by Admins and downloadable as PDF invoices.
- **FR-07 Theatre-Wise F&B Inventory:** Stock is atomically decremented on order creation, logged in `inventory_movements`, and restocked upon booking cancellation.
- **FR-08 Hybrid Recommendations:** Combines genre preference vector similarity (40%), normalized rating (25%), popularity (20%), and language/city affinity (15%), with popularity/rating cold-start fallback.
- **FR-09 Live Analytics:** All Admin charts and KPIs query real MySQL tables, Views, and Stored Procedures.

## 4. Non-Functional Requirements
- **Reliability & ACID:** All seat holds, bookings, payments, refunds, and inventory changes execute inside `django.db.transaction.atomic()`.
- **Security:** Rate limiting on auth/booking endpoints, server-side price/availability validation, CORS restriction, and audit logging for admin mutations.
- **Usability & Accessibility:** Dark cinematic UI, keyboard-navigable seat buttons with descriptive `aria-label`s, loading skeletons, and PWA installability.
