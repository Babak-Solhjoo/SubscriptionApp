from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Customer:
    customer_id: str
    signup_date: Optional[date]
    country: Optional[str]


@dataclass(frozen=True)
class Subscription:
    customer_id: str
    start_date: date
    end_date: Optional[date]
    plan: str
    monthly_price: float


def safe_parse_date(raw: Optional[str]) -> Optional[date]:
    value = (raw or "").strip()
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def safe_parse_price(raw: Optional[str]) -> Optional[float]:
    value = (raw or "").strip().strip('"').strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def resolve_input_path(input_name: str, backend_root: Path) -> Path:
    candidate = Path(input_name)
    if candidate.exists():
        return candidate.resolve()

    input_data_candidate = backend_root / "InputData" / input_name
    if input_data_candidate.exists():
        return input_data_candidate.resolve()

    backend_candidate = backend_root / input_name
    if backend_candidate.exists():
        return backend_candidate.resolve()

    raise FileNotFoundError(f"Input file not found: {input_name}")


def read_customers_csv(path: Path) -> list[Customer]:
    """Read customers and clean the data.

    Cleaning policy:
    - strip whitespace on all fields
    - parse signup_date safely (None when invalid, e.g. 2024-13-05)
    - normalize country to uppercase, empty -> None
    - de-duplicate by customer_id, keeping the first occurrence
    """
    seen: set[str] = set()
    records: list[Customer] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            customer_id = (row.get("customer_id") or "").strip()
            if not customer_id or customer_id in seen:
                continue
            seen.add(customer_id)

            country_raw = (row.get("country") or "").strip().upper()
            records.append(
                Customer(
                    customer_id=customer_id,
                    signup_date=safe_parse_date(row.get("signup_date")),
                    country=country_raw or None,
                )
            )
    return records


def read_subscriptions_csv(path: Path) -> list[Subscription]:
    """Read subscriptions and clean the data.

    Cleaning policy:
    - strip whitespace on all fields
    - skip rows with a missing/invalid start_date (cannot place them in time)
    - end_date that is invalid OR earlier than start_date -> None (treated as ongoing)
    - monthly_price that is non-numeric (e.g. "thirty") -> 0.0 so the customer is
      still counted for churn/cohort metrics
    """
    records: list[Subscription] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            customer_id = (row.get("customer_id") or "").strip()
            start_date = safe_parse_date(row.get("start_date"))
            if not customer_id or start_date is None:
                continue

            end_date = safe_parse_date(row.get("end_date"))
            if end_date is not None and end_date < start_date:
                end_date = None

            price = safe_parse_price(row.get("monthly_price"))
            records.append(
                Subscription(
                    customer_id=customer_id,
                    start_date=start_date,
                    end_date=end_date,
                    plan=(row.get("plan") or "").strip(),
                    monthly_price=price if price is not None else 0.0,
                )
            )
    return records
