-- Q2: Which sections drive revenue, and where is there unsold inventory?
SELECT season,
       section_name,
       ROUND(AVG(list_price), 2)                         AS avg_list_price,
       ROUND(AVG(single_sell_through), 3)                AS avg_single_sell_through,
       SUM(single_ticket_inventory - single_tickets_sold) AS unsold_seats,
       ROUND(SUM(single_ticket_revenue))                 AS single_revenue_eur,
       ROUND(100.0 * SUM(single_ticket_revenue)
             / SUM(SUM(single_ticket_revenue)) OVER (PARTITION BY season), 1) AS pct_of_season_single_revenue
FROM v_event_section_performance
GROUP BY season, section_id, section_name
ORDER BY season, section_id;
