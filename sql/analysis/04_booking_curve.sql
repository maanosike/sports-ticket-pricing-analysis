-- Q4: When do fans buy? Cumulative % of single tickets sold by days before tip-off, by opponent tier.
-- Uses a window function to build the running total.
WITH daily AS (
    SELECT o.tier                       AS opponent_tier,
           t.days_before_event,
           SUM(t.quantity)              AS tickets
    FROM ticket_orders t
    JOIN events    e ON e.event_id    = t.event_id
    JOIN opponents o ON o.opponent_id = e.opponent_id
    WHERE t.days_before_event <= 60
    GROUP BY o.tier, t.days_before_event
)
SELECT opponent_tier,
       days_before_event,
       tickets,
       ROUND(1.0 * SUM(tickets) OVER (PARTITION BY opponent_tier
                                      ORDER BY days_before_event DESC
                                      ROWS UNBOUNDED PRECEDING)
             / SUM(tickets) OVER (PARTITION BY opponent_tier), 4) AS cumulative_share_sold
FROM daily
ORDER BY opponent_tier, days_before_event DESC;
