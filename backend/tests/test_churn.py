"""Tests for the monthly churned customers logic.

Churn definition: a subscription has an end_date and the customer has NO new
subscription starting within 30 days after that end_date.
"""
from __future__ import annotations

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.data_access import Subscription  # noqa: E402
from app.metrics.churn import compute_monthly_churned_customers  # noqa: E402


def sub(customer_id, start, end=None, price=20.0, plan="basic"):
    return Subscription(
        customer_id=customer_id,
        start_date=date.fromisoformat(start),
        end_date=date.fromisoformat(end) if end else None,
        plan=plan,
        monthly_price=price,
    )


def test_simple_churn_is_counted():
    subs = [sub("C1", "2024-01-01", "2024-03-31")]
    result = compute_monthly_churned_customers(subs)
    assert result == [{"month": "2024-03", "churned_customers": 1}]


def test_ongoing_subscription_is_not_churn():
    subs = [sub("C1", "2024-01-01", None)]
    assert compute_monthly_churned_customers(subs) == []


def test_resubscription_within_30_days_is_not_churn():
    # Ends 2024-03-31, restarts 2024-04-20 (20 days later) -> not churn.
    subs = [
        sub("C1", "2024-01-01", "2024-03-31"),
        sub("C1", "2024-04-20", None),
    ]
    assert compute_monthly_churned_customers(subs) == []


def test_resubscription_exactly_on_day_30_boundary_is_not_churn():
    # Ends 2024-03-01, restarts 2024-03-31 -> exactly 30 days later -> not churn.
    subs = [
        sub("C1", "2024-01-01", "2024-03-01"),
        sub("C1", "2024-03-31", None),
    ]
    assert compute_monthly_churned_customers(subs) == []


def test_resubscription_on_day_31_is_churn():
    # Ends 2024-03-01, restarts 2024-04-01 -> 31 days later -> churn.
    subs = [
        sub("C1", "2024-01-01", "2024-03-01"),
        sub("C1", "2024-04-01", None),
    ]
    assert compute_monthly_churned_customers(subs) == [
        {"month": "2024-03", "churned_customers": 1}
    ]


def test_multiple_customers_same_month():
    subs = [
        sub("C1", "2024-01-01", "2024-04-30"),
        sub("C2", "2024-02-01", "2024-04-15"),
    ]
    assert compute_monthly_churned_customers(subs) == [
        {"month": "2024-04", "churned_customers": 2}
    ]
