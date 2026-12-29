-- Q6: Randomised price test (2025-26). How did sell-through and revenue per available seat react to price changes?
SELECT section_name,
       price_test_multiplier,
       COUNT(*)                                                     AS event_sections,
       ROUND(AVG(single_sell_through), 3)                           AS avg_sell_through,
       ROUND(AVG(single_ticket_revenue / single_ticket_inventory), 2) AS revenue_per_available_seat
FROM v_event_section_performance
WHERE season = '2025-26'
GROUP BY section_id, section_name, price_test_multiplier
ORDER BY section_id, price_test_multiplier;
