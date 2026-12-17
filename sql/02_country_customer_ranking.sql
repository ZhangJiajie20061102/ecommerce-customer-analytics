-- Q2/Q3: country ranking and top customers by net spend.
-- Two result sets are exported separately by run.py using the
-- markers below.
-- @result country_ranking
SELECT
    country,
    COUNT(DISTINCT invoice) AS orders,
    COUNT(DISTINCT customer_id) AS customers,
    ROUND(SUM(line_amount), 2) AS net_sales_gbp,
    ROUND(100.0 * SUM(line_amount) / SUM(SUM(line_amount)) OVER (), 2) AS net_sales_share_pct
FROM transactions
WHERE is_valid_sale OR is_cancellation
GROUP BY country
ORDER BY net_sales_gbp DESC;

-- @result top_customers
SELECT
    customer_id,
    COUNT(DISTINCT invoice) FILTER (WHERE is_valid_sale) AS orders,
    ROUND(SUM(line_amount), 2) AS net_spend_gbp,
    MIN(invoice_date) FILTER (WHERE is_valid_sale) AS first_purchase,
    MAX(invoice_date) FILTER (WHERE is_valid_sale) AS last_purchase
FROM transactions
WHERE customer_id IS NOT NULL AND (is_valid_sale OR is_cancellation)
GROUP BY customer_id
ORDER BY net_spend_gbp DESC
LIMIT 20;
