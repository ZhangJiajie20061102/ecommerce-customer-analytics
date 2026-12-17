-- Q5: monthly cohort retention.
-- Cohort = month of a customer's first valid purchase.
-- cohort_index = months since that first purchase.
-- Retention = share of the cohort active in that month.
-- Right-censoring: recent cohorts have fewer observable months;
-- do not compare their later indices with older cohorts.
WITH first_purchase AS (
    SELECT customer_id,
           DATE_TRUNC('month', MIN(invoice_date)) AS cohort_month
    FROM transactions
    WHERE customer_id IS NOT NULL AND is_valid_sale
    GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT
        t.customer_id,
        f.cohort_month,
        DATE_DIFF('month', f.cohort_month,
                  DATE_TRUNC('month', t.invoice_date)) AS cohort_index
    FROM transactions t
    JOIN first_purchase f USING (customer_id)
    WHERE t.is_valid_sale
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers
    FROM first_purchase GROUP BY cohort_month
)
SELECT
    a.cohort_month,
    s.cohort_customers,
    a.cohort_index,
    COUNT(DISTINCT a.customer_id) AS active_customers,
    ROUND(1.0 * COUNT(DISTINCT a.customer_id) / s.cohort_customers, 4) AS retention_rate
FROM activity a
JOIN cohort_size s USING (cohort_month)
GROUP BY a.cohort_month, s.cohort_customers, a.cohort_index
ORDER BY a.cohort_month, a.cohort_index;
