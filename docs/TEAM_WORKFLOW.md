# CINEFLIX — 4-Member Team Ownership & Git Workflow

## Modular Developer Ownership
1. **Member 1 — Frontend & UI/UX:** `frontend/src/components`, `layouts`, `pages/customer`, `pages/admin`, Tailwind design system, Framer Motion animations, PWA manifest.
2. **Member 2 — Auth, Theatres & Seat Engine:** `backend/apps/accounts`, `theatres`, `shows`, `seating` (InnoDB `SELECT ... FOR UPDATE` hold engine).
3. **Member 3 — Database, Pricing, Bookings, Payments & F&B:** `backend/sql`, `pricing`, `bookings` (QR/PDF), `payments`, `food`.
4. **Member 4 — Recommendations, Analytics, Integrations & QA:** `movies` (TMDB), `recommendations`, `reviews`, `notifications`, `analytics`, `backend/tests`, `frontend/tests/e2e`.

## Git Branching Strategy
- `main`: Protected stable release branch.
- `develop`: Integration branch for weekly sprint merges.
- Feature branches: `feat/<module>-<short-desc>` (e.g., `feat/seating-atomic-holds`, `feat/ui-seat-map`).
- Pull requests require passing `pytest` + `npm run build` checks and at least 1 peer review before merging into `develop`.
