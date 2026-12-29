-- Q7: Sales channel mix and how late each channel sells
SELECT channel,
       SUM(quantity)                                               AS tickets,
       ROUND(100.0 * SUM(quantity) / SUM(SUM(quantity)) OVER (), 1) AS pct_tickets,
       ROUND(AVG(days_before_event), 1)                            AS avg_days_before_event,
       ROUND(SUM(quantity * booking_fee_per_ticket))               AS booking_fee_revenue_eur
FROM ticket_orders
GROUP BY channel
ORDER BY tickets DESC;
