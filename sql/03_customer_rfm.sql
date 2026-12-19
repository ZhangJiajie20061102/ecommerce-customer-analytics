-- Q4: RFM segmentation.
-- Snapshot date = day after the last transaction in the data.
-- Recency: days since last valid purchase (lower is better).
-- Frequency: distinct valid invoices. Monetary: net spend
-- (valid sales + cancellations), so heavy returners are not
-- rewarded. Scores are quintiles via NTILE; note that many
-- customers share the same frequency, so NTILE splits ties
-- arbitrarily -- segment labels are therefore indicative,
-- not exact. This limitation is stated in the README.
-- customer_id is used as a deterministic tie-breaker so re-runs
-- assign the same customer to the same bucket.
WITH snapshot AS (
    SELECT MAX(invoice_date)::DATE + 1 AS snapshot_date FROM transactions
),
rfm AS (
    SELECT
        t.customer_id,
        DATE_DIFF('day', MAX(t.invoice_date)::DATE, s.snapshot_date) AS recency_days,
        COUNT(DISTINCT t.invoice) FILTER (WHERE t.is_valid_sale) AS frequency,
        ROUND(SUM(t.line_amount), 2) AS monetary_gbp
    FROM transactions t CROSS JOIN snapshot s
    WHERE t.customer_id IS NOT NULL AND (t.is_valid_sale OR t.is_cancellation)
    GROUP BY t.customer_id, s.snapshot_date
    HAVING COUNT(DISTINCT t.invoice) FILTER (WHERE t.is_valid_sale) > 0
),
scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days DESC, customer_id) AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC, customer_id)     AS f_score,
        NTILE(5) OVER (ORDER BY monetary_gbp ASC, customer_id)  AS m_score
    FROM rfm
)
SELECT
    customer_id, recency_days, frequency, monetary_gbp,
    r_score, f_score, m_score,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'New / Promising'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
        WHEN r_score = 1 AND f_score <= 2 THEN 'Lost / Hibernating'
        ELSE 'Regular'
    END AS segment
FROM scored
ORDER BY monetary_gbp DESC, customer_id;
