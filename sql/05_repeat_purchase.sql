-- Q6/Q7/Q8: repeat-purchase intervals (LAG), cumulative spend
-- (SUM OVER) and historical customer value summary.
-- "Historical value" is past net spend, NOT a predictive LTV
-- model; the README says so explicitly.
-- invoice is the tie-breaker for rows sharing a timestamp, so the
-- result does not depend on scan order between runs.
-- @result repeat_intervals
WITH orders AS (
    SELECT customer_id, invoice, MIN(invoice_date) AS order_date,
           SUM(CAST(line_amount AS DECIMAL(18, 2))) AS order_amount
    FROM transactions
    WHERE customer_id IS NOT NULL AND is_valid_sale
    GROUP BY customer_id, invoice
),
with_lag AS (
    SELECT *,
        LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, invoice) AS prev_order_date,
        SUM(order_amount) OVER (PARTITION BY customer_id ORDER BY order_date, invoice
                                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_spend_gbp
    FROM orders
)
SELECT
    COUNT(*) AS repeat_orders,
    ROUND(AVG(DATE_DIFF('day', prev_order_date, order_date)), 1) AS mean_days_between_orders,
    MEDIAN(DATE_DIFF('day', prev_order_date, order_date)) AS median_days_between_orders,
    ROUND(AVG(order_amount), 2) AS mean_order_amount_gbp
FROM with_lag
WHERE prev_order_date IS NOT NULL;

-- @result customer_value_summary
WITH customer AS (
    SELECT customer_id,
           COUNT(DISTINCT invoice) FILTER (WHERE is_valid_sale) AS orders,
           SUM(line_amount) AS net_spend_gbp
    FROM transactions
    WHERE customer_id IS NOT NULL AND (is_valid_sale OR is_cancellation)
    GROUP BY customer_id
)
SELECT
    CASE WHEN orders = 1 THEN 'one-time' ELSE 'repeat' END AS customer_type,
    COUNT(*) AS customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS customer_share_pct,
    ROUND(SUM(net_spend_gbp), 2) AS net_sales_gbp,
    ROUND(100.0 * SUM(net_spend_gbp) / SUM(SUM(net_spend_gbp)) OVER (), 1) AS net_sales_share_pct,
    ROUND(AVG(net_spend_gbp), 2) AS mean_net_spend_per_customer_gbp
FROM customer
WHERE orders > 0
GROUP BY customer_type
ORDER BY customer_type;
