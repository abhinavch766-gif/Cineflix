-- CINEFLIX MySQL 8+ Views & Stored Procedures
-- Executed via: python manage.py setup_db_routines

CREATE OR REPLACE VIEW vw_show_occupancy_summary AS
SELECT
    s.id AS show_id,
    m.id AS movie_id,
    m.title AS movie_title,
    t.id AS theatre_id,
    t.name AS theatre_name,
    c.name AS city_name,
    sc.name AS screen_name,
    sc.screen_type,
    s.start_time,
    s.status AS show_status,
    COUNT(ss.id) AS total_seats,
    SUM(CASE WHEN ss.status = 'BOOKED' THEN 1 ELSE 0 END) AS booked_seats,
    SUM(CASE WHEN ss.status = 'HELD' THEN 1 ELSE 0 END) AS held_seats,
    SUM(CASE WHEN ss.status = 'AVAILABLE' THEN 1 ELSE 0 END) AS available_seats,
    ROUND(
        COALESCE(SUM(CASE WHEN ss.status = 'BOOKED' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(ss.id), 0), 0),
        2
    ) AS occupancy_pct
FROM shows s
INNER JOIN movies m ON m.id = s.movie_id
INNER JOIN screens sc ON sc.id = s.screen_id
INNER JOIN theatres t ON t.id = sc.theatre_id
INNER JOIN cities c ON c.id = t.city_id
LEFT JOIN show_seats ss ON ss.show_id = s.id
GROUP BY
    s.id, m.id, m.title, t.id, t.name, c.name, sc.name, sc.screen_type, s.start_time, s.status;

CREATE OR REPLACE VIEW vw_daily_revenue_summary AS
SELECT
    DATE(b.created_at) AS booking_date,
    COUNT(b.id) AS total_bookings,
    SUM(CASE WHEN b.status = 'CONFIRMED' THEN 1 ELSE 0 END) AS confirmed_bookings,
    SUM(CASE WHEN b.status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_bookings,
    COALESCE(SUM(CASE WHEN b.status = 'CONFIRMED' THEN b.ticket_subtotal ELSE 0 END), 0) AS ticket_revenue,
    COALESCE(SUM(CASE WHEN b.status = 'CONFIRMED' THEN b.food_subtotal ELSE 0 END), 0) AS food_revenue,
    COALESCE(SUM(CASE WHEN b.status = 'CONFIRMED' THEN b.total_amount ELSE 0 END), 0) AS gross_revenue
FROM bookings b
GROUP BY DATE(b.created_at);

CREATE OR REPLACE VIEW vw_movie_performance AS
SELECT
    m.id AS movie_id,
    m.title,
    m.language,
    m.rating_avg,
    m.popularity_score,
    COUNT(DISTINCT CASE WHEN b.status = 'CONFIRMED' THEN b.id END) AS confirmed_bookings,
    COUNT(DISTINCT CASE WHEN b.status = 'CONFIRMED' AND bs.status = 'ACTIVE' THEN bs.id END) AS tickets_sold,
    COALESCE(SUM(CASE WHEN b.status = 'CONFIRMED' THEN b.total_amount ELSE 0 END), 0) AS gross_revenue
FROM movies m
LEFT JOIN shows s ON s.movie_id = m.id
LEFT JOIN bookings b ON b.show_id = s.id
LEFT JOIN booking_seats bs ON bs.booking_id = b.id
GROUP BY m.id, m.title, m.language, m.rating_avg, m.popularity_score;

DROP PROCEDURE IF EXISTS sp_release_expired_seat_holds;
CREATE PROCEDURE sp_release_expired_seat_holds()
BEGIN
    DECLARE v_now DATETIME(6);
    SET v_now = UTC_TIMESTAMP(6);

    START TRANSACTION;
        UPDATE show_seats
        SET status = 'AVAILABLE',
            locked_by_id = NULL,
            hold_expires_at = NULL,
            version = version + 1
        WHERE status = 'HELD' AND hold_expires_at < v_now;

        UPDATE seat_holds
        SET status = 'EXPIRED',
            updated_at = v_now
        WHERE status = 'ACTIVE' AND expires_at < v_now;
    COMMIT;
END;

DROP PROCEDURE IF EXISTS sp_theatre_revenue_report;
CREATE PROCEDURE sp_theatre_revenue_report(IN p_start_date DATE, IN p_end_date DATE)
BEGIN
    SELECT
        t.id AS theatre_id,
        t.name AS theatre_name,
        c.name AS city_name,
        COUNT(DISTINCT CASE WHEN b.status = 'CONFIRMED' THEN b.id END) AS total_bookings,
        COALESCE(SUM(CASE WHEN b.status = 'CONFIRMED' THEN b.ticket_subtotal ELSE 0 END), 0) AS ticket_revenue,
        COALESCE(SUM(CASE WHEN b.status = 'CONFIRMED' THEN b.food_subtotal ELSE 0 END), 0) AS food_revenue,
        COALESCE(SUM(CASE WHEN b.status = 'CONFIRMED' THEN b.total_amount ELSE 0 END), 0) AS total_revenue
    FROM theatres t
    INNER JOIN cities c ON c.id = t.city_id
    LEFT JOIN screens sc ON sc.theatre_id = t.id
    LEFT JOIN shows s ON s.screen_id = sc.id
    LEFT JOIN bookings b ON b.show_id = s.id
        AND DATE(b.created_at) BETWEEN p_start_date AND p_end_date
    GROUP BY t.id, t.name, c.name
    ORDER BY total_revenue DESC;
END;
