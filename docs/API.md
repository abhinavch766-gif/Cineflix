# CINEFLIX — REST API Contract Reference

Interactive Swagger UI is served at **`http://127.0.0.1:8000/api/docs/`** and OpenAPI schema at **`/api/schema/`**.

| Module | Endpoint | Method | Auth / Role | Purpose |
|---|---|---|---|---|
| Health | `/api/health/` | GET | Public | Verify API & MySQL connectivity |
| Accounts | `/api/auth/register/` | POST | Public | Register customer (Argon2) |
| Accounts | `/api/auth/login/` | POST | Public | Obtain JWT access & refresh tokens |
| Accounts | `/api/auth/me/` | GET/PATCH | Authenticated | View/update profile & preferred city |
| Movies | `/api/movies/` | GET | Public | Search, filter, sort movies |
| Movies | `/api/movies/<slug>/` | GET | Public | Movie details, cast, trailer |
| Movies | `/api/movies/admin/tmdb-sync/` | POST | Admin | Sync movies & genres from TMDB |
| Theatres | `/api/theatres/cities/` | GET | Public | Active cities |
| Theatres | `/api/theatres/` | GET | Public | Theatres with screens & amenities |
| Shows | `/api/shows/` | GET | Public | Shows filtered by movie/city/date |
| Shows | `/api/shows/<id>/seats/` | GET | Public | Live seat layout + dynamic pricing |
| Seating | `/api/seating/holds/` | POST | Authenticated | Lock seats for 5 minutes (InnoDB TX) |
| Seating | `/api/seating/holds/<token>/` | GET/DELETE | Owner | Check timer or release hold |
| Pricing | `/api/pricing/admin/rules/` | GET/POST | Admin | Manage dynamic pricing rules |
| Pricing | `/api/pricing/admin/shows/<id>/override/` | POST | Admin | Manual show category price override |
| Bookings | `/api/bookings/` | GET/POST | Authenticated | List bookings / create pending booking |
| Bookings | `/api/bookings/<id>/pdf/` | GET | Owner/Admin | Download PDF e-ticket & tax invoice |
| Bookings | `/api/bookings/<id>/qr/` | GET | Owner/Admin | Get signed QR image & payload |
| Bookings | `/api/bookings/<id>/cancel/` | POST | Owner/Admin | Cancel booking, restock F&B, refund |
| Bookings | `/api/bookings/verify-qr/` | POST | Admin | Verify HMAC QR ticket at gate |
| Payments | `/api/payments/checkout/` | POST | Authenticated | Idempotent simulated UPI/Card/Wallet |
| Payments | `/api/payments/admin/refunds/<id>/action/` | POST | Admin | Approve or reject refund |
| Food | `/api/food/items/` | GET | Public | Theatre-wise F&B items & combos |
| Food | `/api/food/admin/items/<id>/adjust-stock/` | POST | Admin | Restock or adjust F&B inventory |
| Recommendations | `/api/recommendations/` | GET | Public/Auth | Hybrid personalized movie ranking |
| Reviews | `/api/reviews/movies/<id>/` | GET/POST | Public/Auth | Movie reviews & verified-booking tags |
| Reviews | `/api/reviews/watchlist/` | GET/POST | Authenticated | View or toggle movie watchlist |
| Notifications | `/api/notifications/` | GET | Authenticated | In-app notifications & unread count |
| Analytics | `/api/analytics/admin/overview/` | GET | Admin | Live MySQL KPIs & Recharts data |
| Analytics | `/api/analytics/admin/audit-logs/` | GET | Admin | Immutable admin audit trail |
