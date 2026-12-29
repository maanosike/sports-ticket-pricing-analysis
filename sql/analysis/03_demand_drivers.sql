-- Q3: What drives demand? Sell-through by opponent tier x day of week (season 2024-25, no price test noise)
SELECT opponent_tier,
       CASE WHEN day_of_week IN ('Friday', 'Saturday') THEN 'Fri/Sat'
            WHEN day_of_week = 'Sunday'                 THEN 'Sunday'
            ELSE 'Mon-Thu' END                          AS day_group,
       COUNT(DISTINCT event_id)                         AS games,
       ROUND(AVG(single_sell_through), 3)               AS avg_sell_through,
       ROUND(AVG(is_sold_out), 3)                       AS sold_out_rate,
       ROUND(AVG(resale_premium), 3)                    AS avg_resale_premium
FROM v_event_section_performance
WHERE season = '2024-25'
GROUP BY opponent_tier, day_group
ORDER BY opponent_tier, day_group;
