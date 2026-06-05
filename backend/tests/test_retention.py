"""Tests for the signup cohort 3-month retention logic.

For each signup-month cohort:
- cohort_size
- active_after_3_months: customers with any active subscription exactly 3 months
  after their signup date
- retention_rate_3m = active_after_3_months / cohort_size
"""
from __future__ import annotations

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.data_access import Customer, Subscription  # noqa: E402
from app.metrics.cohorts import compute_signup_cohorts_3m  # noqa: E402


def customer(customer_id, signup, country="NL"):
    return Customer(
        customer_id=customer_id,
        signup_date=date.fromisoformat(signup),
        country=country,
    )


def sub(customer_id, start, end=None, price=20.0, plan="basic"):
    return Subscription(
        customer_id=customer_id,
        start_date=date.fromisoformat(start),
        end_date=date.fromisoformat(end) if end else None,
        plan=plan,
        monthly_price=price,
    )


def test_retained_customer_counts_as_active():
    customers = [customer("C1", "2024-01-10")]
    subs = [sub("C1", "2024-01-10", None)]
    result = compute_signup_cohorts_3m(customers, subs)
    assert result == [
        {
            "cohort_month": "2024-01",
            "cohort_size": 1,
            "active_after_3_months": 1,
            "retention_rate_3m": 1.0,
        }
    ]


def test_churned_before_checkpoint_not_active():
    # Signup 2024-01-10, checkpoint 2024-04-10. Sub ends 2024-02-01 -> not active.
    customers = [customer("C1", "2024-01-10")]
    subs = [sub("C1", "2024-01-10", "2024-02-01")]
    result = compute_signup_cohorts_3m(customers, subs)
    assert result[0]["active_after_3_months"] == 0
    assert result[0]["retention_rate_3m"] == 0.0


def test_end_date_exactly_on_checkpoint_is_active():
    # Signup 2024-01-10, checkpoint 2024-04-10. end_date == checkpoint -> active (>=).
    customers = [customer("C1", "2024-01-10")]
    subs = [sub("C1", "2024-01-10", "2024-04-10")]
    result = compute_signup_cohorts_3m(customers, subs)
    assert result[0]["active_after_3_months"] == 1


def test_end_date_one_day_before_checkpoint_not_active():
    customers = [customer("C1", "2024-01-10")]
    subs = [sub("C1", "2024-01-10", "2024-04-09")]
    result = compute_signup_cohorts_3m(customers, subs)
    assert result[0]["active_after_3_months"] == 0


def test_mixed_cohort_retention_rate():
    customers = [
        customer("C1", "2024-01-05"),
        customer("C2", "2024-01-20"),
        customer("C3", "2024-01-25"),
    ]
    subs = [
        sub("C1", "2024-01-05", None),           # active at checkpoint
        sub("C2", "2024-01-20", "2024-02-01"),   # churned early
        sub("C3", "2024-01-25", None),           # active at checkpoint
    ]
    result = compute_signup_cohorts_3m(customers, subs)
    assert result[0]["cohort_size"] == 3
    assert result[0]["active_after_3_months"] == 2
    assert result[0]["retention_rate_3m"] == 0.6667


def test_customer_with_invalid_signup_date_excluded():
    customers = [customer("C1", "2024-01-10"), Customer("C2", None, "NL")]
    subs = [sub("C1", "2024-01-10", None)]
    result = compute_signup_cohorts_3m(customers, subs)
    # Only the 2024-01 cohort with C1 should appear.
    assert result == [
        {
            "cohort_month": "2024-01",
            "cohort_size": 1,
            "active_after_3_months": 1,
            "retention_rate_3m": 1.0,
        }
    ]
