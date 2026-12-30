-- Quick look at the loaded data.
SELECT count(*)                                              AS all_orders,
       count(is_late)                                        AS delivered_orders,
       count(*) FILTER (WHERE is_late)                       AS late_orders,
       round(100.0 * count(*) FILTER (WHERE NOT is_late)
             / nullif(count(is_late), 0), 2)                 AS on_time_pct,
       min(purchased_at)::date                               AS first_order,
       max(purchased_at)::date                               AS last_order
FROM orders;
