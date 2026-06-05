"""Assembles the full JSON report by calling each metric function."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .data_access import Customer, Subscription
from .metrics.churn import compute_monthly_churned_customers
from .metrics.cohorts import compute_signup_cohorts_3m
from .metrics.mrr import compute_monthly_mrr


def build_report(customers: list[Customer], subscriptions: list[Subscription]) -> dict:
    return {
        "monthly_mrr": compute_monthly_mrr(subscriptions),
        "monthly_churned_customers": compute_monthly_churned_customers(subscriptions),
        "signup_cohorts_3m": compute_signup_cohorts_3m(customers, subscriptions),
    }


def add_metadata(report: dict, customers_path: Path, subscriptions_path: Path) -> dict:
    report["metadata"] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": {
            "type": "csv",
            "customers_file": str(customers_path),
            "subscriptions_file": str(subscriptions_path),
        },
    }
    return report


def save_report(report: dict, output_file: str, backend_root: Path) -> Path:
    """Write a report dict to OutputData and return the resolved path.

    Relative output file names are written into the OutputData folder.
    """
    output_path = Path(output_file)
    if not output_path.is_absolute():
        output_path = (backend_root / "OutputData" / output_path.name).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)

    return output_path

