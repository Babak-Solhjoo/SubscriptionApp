from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

from .data_access import (
    Customer,
    Subscription,
    read_customers_csv,
    read_subscriptions_csv,
    resolve_input_path,
)
from .metrics.churn import compute_monthly_churned_customers
from .metrics.cohorts import compute_signup_cohorts_3m
from .metrics.mrr import compute_monthly_mrr
from .report import add_metadata, build_report, save_report

backend_root = Path(__file__).resolve().parent.parent

app = FastAPI(title="Subscription Reporting API", version="1.0.0")


def _load_data(
    customers_file: str, subscriptions_file: str
) -> tuple[list[Customer], list[Subscription], Path, Path]:
    """Resolve and load customers + subscriptions, raising HTTP errors on failure."""
    try:
        customers_path = resolve_input_path(customers_file, backend_root)
        subscriptions_path = resolve_input_path(subscriptions_file, backend_root)
        customers = read_customers_csv(customers_path)
        subscriptions = read_subscriptions_csv(subscriptions_path)
        return customers, subscriptions, customers_path, subscriptions_path
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid input data: {exc}") from exc


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/datasources")
def datasources() -> dict:
    return {
        "supported": ["csv"],
        "default_csv_files": {
            "customers": "customers.csv",
            "subscriptions": "subscriptions.csv",
        },
    }


@app.get("/metrics/mrr")
def get_mrr(
    customers_file: str = Query("customers.csv"),
    subscriptions_file: str = Query("subscriptions.csv"),
) -> dict:
    _, subscriptions, _, _ = _load_data(customers_file, subscriptions_file)
    return {"monthly_mrr": compute_monthly_mrr(subscriptions)}


@app.get("/metrics/churn")
def get_churn(
    customers_file: str = Query("customers.csv"),
    subscriptions_file: str = Query("subscriptions.csv"),
) -> dict:
    _, subscriptions, _, _ = _load_data(customers_file, subscriptions_file)
    return {"monthly_churned_customers": compute_monthly_churned_customers(subscriptions)}


@app.get("/metrics/cohorts")
def get_cohorts(
    customers_file: str = Query("customers.csv"),
    subscriptions_file: str = Query("subscriptions.csv"),
) -> dict:
    customers, subscriptions, _, _ = _load_data(customers_file, subscriptions_file)
    return {"signup_cohorts_3m": compute_signup_cohorts_3m(customers, subscriptions)}


@app.get("/report")
def get_report(
    customers_file: str = Query("customers.csv"),
    subscriptions_file: str = Query("subscriptions.csv"),
    include_metadata: bool = Query(True),
) -> dict:
    customers, subscriptions, customers_path, subscriptions_path = _load_data(
        customers_file, subscriptions_file
    )
    report = build_report(customers, subscriptions)
    if include_metadata:
        report = add_metadata(report, customers_path, subscriptions_path)
    return report


@app.post("/report/generate")
def generate_report_file(
    customers_file: str = Query("customers.csv"),
    subscriptions_file: str = Query("subscriptions.csv"),
    output_file: str = Query("output.json"),
) -> dict:
    """Build the full report and write it into the OutputData folder."""
    customers, subscriptions, customers_path, subscriptions_path = _load_data(
        customers_file, subscriptions_file
    )
    report = build_report(customers, subscriptions)
    report = add_metadata(report, customers_path, subscriptions_path)
    output_path = save_report(report, output_file, backend_root)
    return {
        "message": "Report generated successfully.",
        "output_file": str(output_path),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }


