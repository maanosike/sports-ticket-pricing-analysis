-- Star schema for arena ticketing (SQLite dialect; portable to PostgreSQL with minor type changes)

DROP TABLE IF EXISTS ticket_orders;
DROP TABLE IF EXISTS event_section_pricing;
DROP TABLE IF EXISTS resale_snapshot;
DROP TABLE IF EXISTS season_tickets;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS opponents;
DROP TABLE IF EXISTS sections;

CREATE TABLE sections (
    section_id           INTEGER PRIMARY KEY,
    section_name         TEXT    NOT NULL,
    level                TEXT    NOT NULL,
    capacity             INTEGER NOT NULL CHECK (capacity > 0),
    base_price           REAL    NOT NULL,
    season_ticket_share  REAL    NOT NULL
);

CREATE TABLE opponents (
    opponent_id    INTEGER PRIMARY KEY,
    opponent_name  TEXT NOT NULL,
    competition    TEXT NOT NULL CHECK (competition IN ('EuroLeague', 'BBL')),
    tier           TEXT NOT NULL CHECK (tier IN ('A', 'B', 'C')),
    is_rival       INTEGER NOT NULL
);

CREATE TABLE events (
    event_id              INTEGER PRIMARY KEY,
    season                TEXT    NOT NULL,
    competition           TEXT    NOT NULL,
    opponent_id           INTEGER NOT NULL REFERENCES opponents(opponent_id),
    event_date            DATE    NOT NULL,
    tip_off               TEXT    NOT NULL,
    team_win_pct_to_date  REAL,
    day_of_week           TEXT    NOT NULL,
    is_holiday_period     INTEGER NOT NULL
);

CREATE TABLE season_tickets (
    season          TEXT    NOT NULL,
    section_id      INTEGER NOT NULL REFERENCES sections(section_id),
    seats           INTEGER NOT NULL,
    price_per_game  REAL    NOT NULL,
    home_games      INTEGER NOT NULL,
    PRIMARY KEY (season, section_id)
);

CREATE TABLE event_section_pricing (
    event_id                 INTEGER NOT NULL REFERENCES events(event_id),
    section_id               INTEGER NOT NULL REFERENCES sections(section_id),
    list_price               REAL    NOT NULL,
    reference_price          REAL    NOT NULL,
    price_test_multiplier    REAL    NOT NULL,
    single_ticket_inventory  INTEGER NOT NULL,
    PRIMARY KEY (event_id, section_id)
);

CREATE TABLE ticket_orders (
    order_id                INTEGER PRIMARY KEY,
    event_id                INTEGER NOT NULL REFERENCES events(event_id),
    section_id              INTEGER NOT NULL REFERENCES sections(section_id),
    purchase_ts             TIMESTAMP NOT NULL,
    days_before_event       INTEGER NOT NULL,
    quantity                INTEGER NOT NULL CHECK (quantity > 0),
    unit_price              REAL    NOT NULL,
    booking_fee_per_ticket  REAL    NOT NULL,
    channel                 TEXT    NOT NULL
);

CREATE TABLE resale_snapshot (
    event_id          INTEGER NOT NULL REFERENCES events(event_id),
    section_id        INTEGER NOT NULL REFERENCES sections(section_id),
    active_listings   INTEGER NOT NULL,
    avg_resale_price  REAL    NOT NULL,
    face_value        REAL    NOT NULL,
    PRIMARY KEY (event_id, section_id)
);

CREATE INDEX idx_orders_event_section ON ticket_orders(event_id, section_id);
CREATE INDEX idx_orders_days ON ticket_orders(days_before_event);

-- Reusable analytical view: one row per event x section with sales, revenue and flags
DROP VIEW IF EXISTS v_event_section_performance;
CREATE VIEW v_event_section_performance AS
WITH sales AS (
    SELECT event_id,
           section_id,
           SUM(quantity)                    AS single_tickets_sold,
           SUM(quantity * unit_price)       AS single_ticket_revenue,
           MIN(days_before_event)           AS last_sale_days_out
    FROM ticket_orders
    GROUP BY event_id, section_id
)
SELECT e.event_id,
       e.season,
       e.competition,
       e.event_date,
       e.day_of_week,
       e.tip_off,
       o.opponent_name,
       o.tier                                   AS opponent_tier,
       o.is_rival,
       s.section_id,
       s.section_name,
       s.level,
       s.capacity,
       p.list_price,
       p.price_test_multiplier,
       p.single_ticket_inventory,
       COALESCE(sa.single_tickets_sold, 0)      AS single_tickets_sold,
       COALESCE(sa.single_ticket_revenue, 0)    AS single_ticket_revenue,
       st.seats                                 AS season_ticket_seats,
       st.seats * st.price_per_game             AS season_ticket_revenue_alloc,
       1.0 * COALESCE(sa.single_tickets_sold, 0) / p.single_ticket_inventory AS single_sell_through,
       1.0 * (COALESCE(sa.single_tickets_sold, 0) + st.seats) / s.capacity    AS total_occupancy,
       CASE WHEN COALESCE(sa.single_tickets_sold, 0) >= p.single_ticket_inventory
            THEN 1 ELSE 0 END                   AS is_sold_out,
       r.avg_resale_price,
       r.avg_resale_price / p.list_price - 1    AS resale_premium
FROM event_section_pricing p
JOIN events          e  ON e.event_id   = p.event_id
JOIN opponents       o  ON o.opponent_id = e.opponent_id
JOIN sections        s  ON s.section_id = p.section_id
JOIN season_tickets  st ON st.season = e.season AND st.section_id = p.section_id
LEFT JOIN sales      sa ON sa.event_id = p.event_id AND sa.section_id = p.section_id
LEFT JOIN resale_snapshot r ON r.event_id = p.event_id AND r.section_id = p.section_id;
