# DESIGN

## Code structure

```
backend/
  main.py              # CLI entry + server launcher (thin orchestrator)
  app/
    api.py             # FastAPI endpoints (health, metrics, report, generate)
    data_access.py     # CSV reading, cleaning, domain models (Customer, Subscription)
    report.py          # assembles full report, adds metadata, saves to OutputData
    metrics/
      dateutils.py     # shared month math (month_start, add_months, is_active_in_month)
      mrr.py           # Metric 1: monthly recurring revenue
      churn.py         # Metric 2: monthly churned customers
      cohorts.py       # Metric 3: signup cohorts + 3-month retention
  InputData/           # source CSV files (customers.csv, subscriptions.csv)
  OutputData/          # generated JSON reports
  tests/               # pytest suite (churn, retention, MRR)
```

The flow is one-directional: `data_access` (load + clean) -> `metrics/*` (pure
functions) -> `report` (assemble/persist) -> exposed by both `api.py` (HTTP) and
`main.py` (CLI). Each metric lives in its own file and is a pure function of the
input records, which keeps them independently testable.

## Business rules

- **MRR** ([metrics/mrr.py](app/metrics/mrr.py)): for every calendar month between
  the earliest start and the latest end (open subscriptions extend to today), sum
  `monthly_price` of all subscriptions active in that month. A subscription is
  active in a month if it starts before the month ends and has not ended before the
  month begins (`end_date >= month_start`).
- **Churn** ([metrics/churn.py](app/metrics/churn.py)): a churn event is a
  subscription with an `end_date` where the same customer has **no** new
  subscription starting within 30 days after that end date. Counted per end-month,
  de-duplicated per customer.
- **Cohorts / 3-month retention** ([metrics/cohorts.py](app/metrics/cohorts.py)):
  group customers by signup month. A customer is retained if they have any
  subscription active on the date exactly 3 months after signup
  (`start <= checkpoint <= end`, open end treated as active).
  `retention_rate_3m = active_after_3_months / cohort_size`.

## Adding another metric

1. Create `app/metrics/<new_metric>.py` with a pure function
   `compute_<metric>(customers, subscriptions) -> list|dict`, reusing helpers in
   `dateutils.py`.
2. Add one line in [report.py](app/report.py) `build_report()` to include it.
3. (Optional) expose a dedicated endpoint in [api.py](app/api.py) following the
   `/metrics/*` pattern.
4. Add tests under `tests/`.

No changes to data loading or the CLI are required.

## Assumptions & trade-offs

- **Data quality:** inputs contain dirty rows, so loading is defensive — invalid
  dates become null/skipped, `end_date` before `start_date` is treated as ongoing,
  and non-numeric prices fall back to `0.0`. Trade-off: keeps the customer in
  churn/cohort counts but may slightly understate MRR for those rows.
- **Active boundary is inclusive** (`end_date == month_start` / `== checkpoint`
  counts as active). This is a deliberate, documented convention.
- **Open-ended MRR horizon** extends to "today", so the trailing months repeat the
  current run-rate. Acceptable for a report; would be parameterized in production.
- **Storage:** CSV-only (no DB). Simpler and stateless; trade-off is no querying or
  concurrent persistence.
- **Churn window is a fixed 30 calendar days** (not 1 month) per the spec.
- **30s/per-request in-memory processing** assumes datasets fit comfortably in
  memory; very large files would need streaming/aggregation.
