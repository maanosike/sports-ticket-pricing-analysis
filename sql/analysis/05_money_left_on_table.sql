-- Q5: Where did we underprice? Sold-out sections whose resale price ran well above face value.
-- (resale price - face value) x tickets = a rough upper bound on revenue captured by resellers instead of the club.
SELECT event_id,
       event_date,
       opponent_name,
       opponent_tier,
       section_name,
       list_price,
       ROUND(avg_resale_price, 2)                                        AS avg_resale_price,
       ROUND(resale_premium, 3)                                          AS resale_premium,
       single_tickets_sold,
       ROUND((avg_resale_price - list_price) * single_tickets_sold)      AS est_value_captured_by_resale_eur,
       RANK() OVER (ORDER BY (avg_resale_price - list_price) * single_tickets_sold DESC) AS rank_by_gap
FROM v_event_section_performance
WHERE is_sold_out = 1
  AND resale_premium > 0.15
ORDER BY rank_by_gap
LIMIT 25;
