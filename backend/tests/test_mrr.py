"""Tests for monthly MRR with month-boundary edge cases."""
from __future__ import annotations

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.data_access import Subscription  # noqa: E402
from app.metrics.mrr import compute_monthly_mrr  # noqa: E402


def sub(customer_id, start, end=None, price=20.0, plan="basic"):
    return Subscription(
        customer_id=customer_id,
        start_date=date.fromisoformat(start),
        end_date=date.fromisoformat(end) if end else None,
        plan=plan,
        monthly_price=price,
    )


def mrr_for(result, month):
    return next(item["mrr"] for item in result if item["month"] == month)


def test_subscription_ending_first_of_month_still_counts_that_month():
    # Ends 2024-03-01: active >= month start, so March is still counted.
    subs = [sub("C1", "2024-01-01", "2024-03-01", price=30.0)]
    result = compute_monthly_mrr(subs)
    assert mrr_for(result, "2024-03") == 30.0


def test_subscription_starting_last_day_counts_that_month():
    subs = [sub("C1", "2024-01-31", None, price=40.0)]
    result = compute_monthly_mrr(subs)
    assert mrr_for(result, "2024-01") == 40.0


def test_mrr_sums_multiple_active_subscriptions():
    subs = [
        sub("C1", "2024-01-01", None, price=30.0),
        sub("C2", "2024-01-15", None, price=20.0),
    ]
    result = compute_monthly_mrr(subs)
    assert mrr_for(result, "2024-01") == 50.0
