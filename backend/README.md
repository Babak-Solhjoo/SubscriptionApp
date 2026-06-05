# Subscription Backend (FastAPI)

This backend produces a JSON report (Monthly MRR, churned customers, and signup
cohorts with 3-month retention) from subscription CSV data.

## Setup

```bash
pip install -r requirements.txt
```

## Two ways to test the application

The application can be tested in **two** ways:

### 1. Directly via the CLI

Run the report generator from the `backend` folder:

```bash
python main.py customers.csv subscriptions.csv output.json
```

- Reads the CSV files (resolved from `InputData/`, see *Input resolution* below).
- Writes the JSON report into `backend/OutputData/output.json`.

### 2. Via Postman / PowerShell (HTTP endpoints)

Start the API server first:

```bash
python main.py
```

The server runs at `http://127.0.0.1:8000`. Then send requests to the endpoints
documented below using Postman, the browser, PowerShell, or the built-in Swagger
UI at `http://127.0.0.1:8000/docs`.

---

## API endpoints

Base URL: `http://127.0.0.1:8000`

All `GET` endpoints take **no request body**. `POST /report/generate` also takes no
body — its parameters are passed as query string values.

| Method | Endpoint | Description | Query parameters |
|--------|----------|-------------|------------------|
| GET | `/health` | Liveness check. Returns `{"status": "ok"}`. | — |
| GET | `/datasources` | Lists supported sources and default CSV file names. | — |
| GET | `/report` | Full report (all three metrics + metadata). | `customers_file`, `subscriptions_file`, `include_metadata` |
| GET | `/metrics/mrr` | Metric 1 only: monthly recurring revenue. | `customers_file`, `subscriptions_file` |
| GET | `/metrics/churn` | Metric 2 only: monthly churned customers. | `customers_file`, `subscriptions_file` |
| GET | `/metrics/cohorts` | Metric 3 only: signup cohorts + 3-month retention. | `customers_file`, `subscriptions_file` |
| POST | `/report/generate` | Builds the full report and **writes it to `OutputData/`**. | `customers_file`, `subscriptions_file`, `output_file` |

### Query parameter defaults

| Parameter | Default | Notes |
|-----------|---------|-------|
| `customers_file` | `customers.csv` | Resolved from `InputData/`. |
| `subscriptions_file` | `subscriptions.csv` | Resolved from `InputData/`. |
| `include_metadata` | `true` | When `true`, adds a `metadata` block to the report. |
| `output_file` | `output.json` | Relative names are written into `OutputData/`. |

### Example requests

Browser / Postman (GET — paste the URL):

```
http://127.0.0.1:8000/health
http://127.0.0.1:8000/datasources
http://127.0.0.1:8000/report
http://127.0.0.1:8000/report?include_metadata=false
http://127.0.0.1:8000/metrics/mrr
http://127.0.0.1:8000/metrics/churn
http://127.0.0.1:8000/metrics/cohorts
```

Generate an output file (POST):

```
POST http://127.0.0.1:8000/report/generate?output_file=output.json
```

Response:

```json
{
  "message": "Report generated successfully.",
  "output_file": "C:\\SubscriptionApp\\backend\\OutputData\\output.json",
  "generated_at_utc": "2026-06-05T14:39:25.767802+00:00"
}
```

PowerShell examples:

```powershell
# Full report
Invoke-RestMethod -Uri "http://127.0.0.1:8000/report" -Method Get

# A single metric
Invoke-RestMethod -Uri "http://127.0.0.1:8000/metrics/churn" -Method Get

# Generate the output file in OutputData/
Invoke-RestMethod -Uri "http://127.0.0.1:8000/report/generate?output_file=output.json" -Method Post
```

---

## Input resolution

For both the CLI and the endpoints, a file name is resolved in this order:

1. direct path
2. `backend/InputData/<filename>`
3. `backend/<filename>`

Output: a relative output file name (e.g. `output.json`) is written into
`backend/OutputData/`.

## Data schema

### customers.csv
- `customer_id` (text, PK)
- `signup_date` (YYYY-MM-DD)
- `country` (text)

### subscriptions.csv
- `customer_id` (text)
- `start_date` (YYYY-MM-DD)
- `end_date` (YYYY-MM-DD or empty)
- `plan` (text)
- `monthly_price` (float)

### Data cleaning applied on load
- Whitespace is stripped from all fields.
- Customers: invalid `signup_date` -> null; `country` upper-cased; duplicate `customer_id` keeps first row.
- Subscriptions: rows with invalid `start_date` are skipped; `end_date` that is invalid or before `start_date` -> null (ongoing); non-numeric `monthly_price` -> 0.0.

## Report fields
- `monthly_mrr`
- `monthly_churned_customers`
- `signup_cohorts_3m`
- `metadata`

## Running the tests

```bash
python -m pytest tests -q
```

Covers churn logic, 3-month retention, and MRR with edge cases (30-day
re-subscription boundary, end dates on month/checkpoint boundaries).
