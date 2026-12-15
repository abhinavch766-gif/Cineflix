# CINEFLIX — Final B.Tech Project Report Summary

## 1. Executive Summary
**CINEFLIX** is a full-stack, modular monolithic Movie Ticket Booking System engineered for a four-member B.Tech software engineering team. Rather than implementing simple CRUD forms, the platform models production cinema-ticketing guarantees: atomic MySQL InnoDB seat locking (`SELECT ... FOR UPDATE`), rule-based dynamic ticket pricing, theatre-scoped food & beverage inventory, an explainable hybrid recommendation engine, HMAC-SHA256 signed QR/PDF e-tickets, and live Recharts analytics backed by SQL Views and Stored Procedures.

## 2. Technology Choices & Rationale
- **Django 4.2 LTS + DRF:** Clean 13-app modular separation (`accounts`, `movies`, `theatres`, `seating`, `shows`, `pricing`, `bookings`, `payments`, `food`, `recommendations`, `reviews`, `notifications`, `analytics`) with Swagger/OpenAPI (`drf-spectacular`) and Argon2 password hashing.
- **MySQL InnoDB:** Single source of truth for seat availability, ACID transactions, foreign-key integrity, and database-level unique active booking locks (`active_lock_token`).
- **React 18 + TypeScript + Vite + Tailwind CSS + Framer Motion + Recharts + PWA:** Responsive dark cinematic UI inspired by Netflix aesthetics and BookMyShow booking ergonomics.

## 3. Core Engineering Achievements
1. **Zero Double-Booking Guarantee:** Multi-threaded InnoDB concurrency tests and a 220-user controlled load test confirmed that competing requests for the same `(show, seat)` produce exactly one `201 Created` hold and `409 Conflict` for all contenders.
2. **Configurable Dynamic Pricing:** Combines category multipliers, peak-hour/weekend rules, live show occupancy, screen format, clamping bounds, and admin manual overrides.
3. **Simulated Sandbox Checkout & Refunds:** Supports UPI, Card, and Wallet flows with deterministic failure simulation (`INSUFFICIENT_FUNDS`, `GATEWAY_TIMEOUT`, `BANK_DECLINED`), idempotency keys, and cancellation refund workflows.
4. **End-to-End Verification:** Covered by Pytest unit/API/transaction/concurrency suites, SQL routine verification, controlled load simulation, and Playwright browser E2E tests.
