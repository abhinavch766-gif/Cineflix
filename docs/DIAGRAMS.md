# CINEFLIX — Architecture, ERD, DFD & UML Diagrams

## 1. High-Level System Architecture

```mermaid
flowchart LR
    Browser["React 18 + TS + Tailwind + PWA<br/>(localhost:5173)"] -->|REST JSON + JWT| DRF["Django 4.2 + DRF Modular Monolith<br/>(localhost:8000)"]
    DRF -->|InnoDB ACID TX + FOR UPDATE| MySQL[("MySQL 8+ InnoDB<br/>31 Tables + Views + Procs")]
    DRF -->|HTTPS| TMDB["TMDB v3 API (Optional Sync)"]
    DRF -->|In-Memory / ReportLab| PDF["QR + PDF Invoice Engine"]
```

## 2. Data Flow Diagrams (DFD)

### Level 0 (Context Diagram)
```mermaid
flowchart LR
    Customer((Customer)) -->|Browse, Hold Seats, Pay, Cancel| System["CINEFLIX Booking System"]
    System -->|Showtimes, Seat Map, QR/PDF Ticket, Notifications| Customer
    Admin((Admin)) -->|Manage Movies, Theatres, Rules, Refunds| System
    System -->|Analytics, Audit Logs, QR Verification| Admin
    System <-->|Movie Metadata| TMDB[(TMDB API)]
```

### Level 1 (Core Booking & Payment Data Flow)
```mermaid
flowchart TD
    C((Customer)) -->|1. Select Show| P1["1.0 Show & Dynamic Pricing"]
    P1 -->|Read| D1[(shows / show_seats / pricing_rules)]
    C -->|2. Lock Seats| P2["2.0 Seat Reservation Engine"]
    P2 -->|FOR UPDATE + TTL| D2[(seat_holds / show_seats)]
    C -->|3. Attach F&B + Checkout| P3["3.0 Booking & Inventory"]
    P3 -->|Decrement Stock| D3[(food_items / inventory_movements)]
    P3 -->|Write Pending| D4[(bookings / booking_seats)]
    C -->|4. Pay UPI/Card/Wallet| P4["4.0 Simulated Payment Gateway"]
    P4 -->|Confirm + Sign QR| D4
    P4 -->|Log TX| D5[(payments / payment_transactions)]
    P4 -->|Dispatch| P5["5.0 Notification & PDF Service"]
```

## 3. UML Use Case Diagram

```mermaid
flowchart LR
    Cust((Customer))
    Adm((Admin))

    Cust --> UC1([Register / Login JWT])
    Cust --> UC2([Discover Movies & Theatres])
    Cust --> UC3([Lock Seats with 5-Min Hold])
    Cust --> UC4([Order F&B Combos])
    Cust --> UC5([Simulated Payment & Retry])
    Cust --> UC6([Download QR/PDF & Cancel])
    Cust --> UC7([Review & Watchlist])

    Adm --> UC8([Manage Movies & TMDB Sync])
    Adm --> UC9([Manage Theatres, Screens & Seats])
    Adm --> UC10([Schedule Shows & Pricing Rules])
    Adm --> UC11([Verify QR Tickets at Gate])
    Adm --> UC12([Approve Refunds & Restock F&B])
    Adm --> UC13([View Analytics & Audit Logs])
```

## 4. UML Sequence Diagram — Concurrent Seat Hold & Booking

```mermaid
sequenceDiagram
    actor C1 as Customer A
    actor C2 as Customer B
    participant API as Django DRF
    participant DB as MySQL InnoDB

    C1->>API: POST /api/seating/holds/ [Seat A1]
    C2->>API: POST /api/seating/holds/ [Seat A1]
    API->>DB: BEGIN TX + SELECT ... FOR UPDATE (C1)
    DB-->>API: A1 is AVAILABLE -> Update status='HELD'
    API-->>C1: 201 Created (hold_token, 300s TTL)
    DB-->>API: Unblock C2 -> A1 is HELD by C1
    API-->>C2: 409 Conflict (Seat A1 unavailable)
    C1->>API: POST /api/bookings/ + POST /api/payments/checkout/
    API->>DB: Verify Hold + Confirm Booking + Mark Seat BOOKED
    API-->>C1: 200 OK (CONFIRMED + Signed QR + PDF)
```

## 5. Deployment Diagram (Localhost Development)

```mermaid
flowchart TB
    subgraph Localhost["Developer Workstation (macOS / Linux / Windows)"]
        FE["Vite Dev Server / PWA<br/>127.0.0.1:5173"]
        BE["Django WSGI Server<br/>127.0.0.1:8000"]
        DB["MySQL 8+ InnoDB Daemon<br/>127.0.0.1:3306"]
    end
    FE -->|Proxy /api/*| BE
    BE -->|PyMySQL TCP| DB
```
