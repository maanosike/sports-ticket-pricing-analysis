-- Q1: How did ticketing perform season over season?
SELECT season,
       COUNT(DISTINCT event_id)                                        AS home_games,
       SUM(single_tickets_sold + season_ticket_seats)                  AS tickets_total,
       ROUND(SUM(single_ticket_revenue + season_ticket_revenue_alloc)) AS ticket_revenue_eur,
       ROUND(SUM(single_ticket_revenue) / SUM(single_tickets_sold), 2) AS avg_single_ticket_price,
       ROUND(1.0 * SUM(single_tickets_sold + season_ticket_seats)
                 / SUM(capacity), 3)                                   AS avg_occupancy,
       SUM(is_sold_out)                                                AS sold_out_event_sections
FROM v_event_section_performance
GROUP BY season
ORDER BY season;
