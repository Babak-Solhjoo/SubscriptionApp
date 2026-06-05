"""Metric 3: Signup cohorts with 3-month retention.

Group customers by signup month. For each cohort compute cohort_size,
active_after_3_months and retention_rate_3m.
"""
from __future__ import annotations

from collections import defaultdict

from ..data_access import Customer, Subscription
from .dateutils import add_months


def compute_signup_cohorts_3m(
    customers: list[Customer], subscriptions: list[Subscription]
) -> list[dict]:
    if not customers:
        return []

    subs_by_customer: dict[str, list[Subscription]] = defaultdict(list)
    for subscription in subscriptions:
        subs_by_customer[subscription.customer_id].append(subscription)

    cohorts: dict[str, list[Customer]] = defaultdict(list)
    for customer in customers:
        if customer.signup_date is None:
            continue
        cohort_key = customer.signup_date.strftime("%Y-%m")
        cohorts[cohort_key].append(customer)

    rows: list[dict] = []
    for cohort_month, cohort_customers in sorted(cohorts.items()):
        cohort_size = len(cohort_customers)
        active_after_3_months = 0

        for customer in cohort_customers:
            checkpoint = add_months(customer.signup_date, 3)
            customer_subs = subs_by_customer.get(customer.customer_id, [])
            has_active = any(
                s.start_date <= checkpoint
                and (s.end_date is None or s.end_date >= checkpoint)
                for s in customer_subs
            )
            if has_active:
                active_after_3_months += 1

        retention = (active_after_3_months / cohort_size) if cohort_size else 0.0
        rows.append(
            {
                "cohort_month": cohort_month,
                "cohort_size": cohort_size,
                "active_after_3_months": active_after_3_months,
                "retention_rate_3m": round(retention, 4),
            }
        )

    return rows
