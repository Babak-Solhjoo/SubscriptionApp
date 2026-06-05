"""Metric 1: Monthly MRR = sum of monthly_price of subscriptions active in a month."""
from __future__ import annotations

from datetime import date

from ..data_access import Subscription
from .dateutils import is_active_in_month, month_range


def compute_monthly_mrr(subscriptions: list[Subscription]) -> list[dict]:
    if not subscriptions:
        return []

    start = min(s.start_date for s in subscriptions)
    end_candidates = [s.end_date for s in subscriptions if s.end_date is not None]
    if any(s.end_date is None for s in subscriptions):
        end_candidates.append(date.today())
    end = max(end_candidates) if end_candidates else date.today()

    result: list[dict] = []
    for month in month_range(start, end):
        mrr = sum(s.monthly_price for s in subscriptions if is_active_in_month(s, month))
        result.append({"month": month.strftime("%Y-%m"), "mrr": round(mrr, 2)})
    return result
