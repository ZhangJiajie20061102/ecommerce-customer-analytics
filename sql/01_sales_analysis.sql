-- Q1: monthly gross sales, refunds and net sales.
-- Gross = valid sale lines only. Refunds = cancellation lines
-- (negative). Net = gross + refunds. Missing-customer rows are
-- included here: they are real revenue even if we cannot
-- attribute them to a customer.
SELECT
    DATE_TRUNC('month', invoice_date)        AS month,
    COUNT(DISTINCT invoice) FILTER (WHERE is_valid_sale) AS orders,
    ROUND(COALESCE(SUM(line_amount) FILTER (WHERE is_valid_sale), 0), 2)  AS gross_sales_gbp,
    ROUND(COALESCE(SUM(line_amount) FILTER (WHERE is_cancellation), 0), 2) AS refunds_gbp,
    ROUND(COALESCE(SUM(line_amount) FILTER (WHERE is_valid_sale), 0)
        + COALESCE(SUM(line_amount) FILTER (WHERE is_cancellation), 0), 2) AS net_sales_gbp,
    COUNT(DISTINCT customer_id) FILTER (WHERE is_valid_sale) AS active_customers
FROM transactions
GROUP BY month
ORDER BY month;
