# CINEFLIX — Customer & Admin User Manual

## Customer Guide
1. **Select Your City:** Use the city dropdown in the top bar (e.g., Mumbai, Bengaluru, Delhi NCR, Hyderabad, Pune).
2. **Discover Movies:** Browse **Recommended for You** on the homepage, search/filter by genre or language on **Movies**, or explore cinema venues under **Theatres**.
3. **Select Showtime & Seats:** Open a movie, pick a date and showtime, and click seats on the interactive auditorium map. Click **Lock Seats (5:00)** to reserve them atomically while you add snacks or pay.
4. **Pre-Order Food & Combos (Optional):** Add popcorn, nachos, or combos from that theatre's live inventory.
5. **Simulated Checkout:** Choose UPI, Card, or Wallet. You can test both **Success** and **Simulated Failure** modes (showing retry preservation within your 5-minute hold).
6. **QR E-Ticket & PDF Invoice:** Open **My Bookings** to view your signed QR code, download the PDF invoice, or cancel an upcoming booking for a simulated refund.

## Admin Studio Guide
Sign in as an Admin (`admin@cineflix.local` / `Admin@12345`) and click **Admin Studio**:
- **Analytics Overview:** View live KPIs, daily/movie/theatre revenue charts, payment method splits, and show occupancy.
- **Movies & TMDB:** Add movies manually or sync metadata from TMDB.
- **Theatres & Screens:** Add venues and rebuild auditorium seat grids.
- **Shows & Pricing:** Schedule non-overlapping shows, toggle dynamic pricing rules, and set manual show category overrides.
- **Bookings & QR Gate:** Paste a ticket's QR payload + HMAC signature to verify authenticity and check in guests.
- **Payments & Refunds / Food / Governance:** Approve pending refunds, restock F&B items, moderate reviews, broadcast announcements, and inspect audit logs.
