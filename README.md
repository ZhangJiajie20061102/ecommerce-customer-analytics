# E-commerce Customer Lifecycle Analytics

SQL-first analysis of real e-commerce transactions: monthly net
sales, country/customer ranking, RFM segmentation, cohort
retention, and repeat-purchase behaviour. Python only downloads,
cleans, runs the SQL (DuckDB) and plots; every analytical number
comes from the `.sql` files in `sql/`.

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
(CC BY 4.0): 1,067,371 transaction lines from a UK-based online
retailer, 2009-12-01 to 2011-12-09. The raw file is **not**
committed; `src/download_data.py` fetches it from UCI and verifies
its SHA-256.

## Reproduce (Windows / VS Code)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py
.venv\Scripts\python.exe -m pytest -q
```

(No `activate` step: calling the venv's `python.exe` directly works
even when PowerShell's execution policy blocks activation scripts.)

`run.py` = download → clean → DuckDB SQL → `reports/results/*.csv`
+ `reports/figures/*.png`. Use `--skip-download --skip-clean` to
re-run only the SQL against the existing processed table.

Committed outputs (so the numbers below can be checked without
downloading 45 MB of Excel): the 8 result CSVs in
`reports/results/`, the 3 charts in `reports/figures/`
(`monthly_net_sales.png`, `cohort_retention.png`,
`rfm_segments.png`) and `data/processed/cleaning_audit.json`.
The raw workbook and the cleaned parquet stay untracked.

## Cleaning rules (audited, nothing dropped silently)

Counts below are from the actual run (`data/processed/cleaning_audit.json`,
committed in this repo):

| Item | Value |
|---|---|
| Rows in | 1,067,371 |
| Exact duplicates removed | 34,335 |
| Rows analysed | 1,033,036 |
| Cancellation lines (kept, flagged) | 19,104 |
| Missing customer_id (kept for sales, excluded from customer analysis) | 235,151 (22.8%) |
| Customers / countries | 5,942 / 43 |
| Gross sales / refunds / net sales | £20,476,260 / −£1,462,051 / £19,014,210 |

Key decisions:

- **Cancellations are kept** with negative amounts. Deleting them
  (a common notebook mistake) would overstate net sales by £1.46M.
- **Missing-customer rows stay in sales totals** but are excluded
  from RFM/cohort/repeat analysis, which therefore covers the
  attributable subset only.
- A line counts as a valid sale only if it is not a cancellation
  and quantity > 0 and price > 0; zero-price adjustment lines
  never count as sales.
- December 2011 contains only 9 days and is not comparable with
  full months in trend reading.

## SQL tasks

| File | Question | Technique |
|---|---|---|
| `01_sales_analysis.sql` | Monthly gross / refunds / net, orders, active customers | `FILTER`, `COALESCE` |
| `02_country_customer_ranking.sql` | Country share, top 20 customers | window share |
| `03_customer_rfm.sql` | RFM scores and segments | CTE, `NTILE(5)` |
| `04_cohort_retention.sql` | Monthly cohort retention | self-join on first purchase, `DATE_DIFF` |
| `05_repeat_purchase.sql` | Days between orders, cumulative spend, one-time vs repeat value | `LAG`, `SUM OVER` |

## Findings (from the run above; regenerate before quoting)

- **Repeat customers carry the business.** 72.4% of attributable
  customers bought more than once and they account for **96.8%**
  of attributable net sales (£15.83M of £16.35M); one-time buyers
  average £319 historical net spend vs £3,721 for repeat buyers.
  (Attributable = has customer_id; total net sales including
  unattributed rows is £19.01M.)
- **Typical repeat interval is about a month, with a long tail:**
  median 25 days between orders, mean 51.7 days (31,091 repeat
  orders). A 30-day win-back window matches observed behaviour
  better than a quarterly one.
- **Cohort retention stabilises rather than decaying to zero:**
  average retention is ~21% at month 1, ~18% at month 6 and ~18%
  at month 12 — consistent with a wholesale-like customer base
  that reorders on a cycle. Recent cohorts are right-censored and
  their later months must not be compared with older cohorts.
- **Champions dominate value:** the RFM Champions segment
  (1,285 customers) holds £11.40M historical net spend, about
  70% of attributable net sales; At Risk (827 customers, £1.36M)
  is the largest recoverable pool.
- **Geography is concentrated:** the United Kingdom is 84.9% of
  net sales; the next countries (EIRE 3.2%, Netherlands 2.9%)
  are an order of magnitude smaller.
- **Seasonality:** November is the peak month in both years
  (£1.42M in 2010, £1.46M in 2011), consistent with pre-Christmas
  wholesale ordering.

## Limitations

- RFM quintiles use `NTILE`, which splits tied frequencies
  arbitrarily; segment boundaries are indicative, not exact.
  `customer_id` is used only as a deterministic tie-breaker so a
  re-run reproduces the same file; it does not make the split
  statistically meaningful.
- "Customer value" here is **historical** net spend, not a
  predictive LTV model.
- 22.8% of lines have no customer_id, so customer-level results
  describe the attributable subset, which may not be a random
  sample of all buyers.
- Data ends 2011-12-09; behaviour, prices and channels have
  changed since. Conclusions are about this retailer's history,
  not today's market.

## Tests

`python -m pytest -q` — 4 tests covering cleaning rules
(duplicates, cancellations, zero-price, missing customer),
monthly net-sales SQL on a synthetic fixture (this caught a real
NULL-refund bug during development), cohort retention bounds, and
the SQL result splitter.
