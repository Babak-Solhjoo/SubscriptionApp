"""Metric 2: Monthly churned customers count.

A churn event is when a subscription has an end_date and the customer has no new
subscription starting within 30 days after that end_date.
"""
from __future__ import annotations

from collections import defaultdict

from ..data_access import Subscription


def compute_monthly_churned_customers(subscriptions: list[Subscription]) -> list[dict]:
    if not subscriptions:
        return []

    by_customer: dict[str, list[Subscription]] = defaultdict(list)
    for subscription in subscriptions:
        by_customer[subscription.customer_id].append(subscription)

    monthly_customer_sets: dict[str, set[str]] = defaultdict(set)

    for customer_id, customer_subs in by_customer.items():
        start_dates = sorted(s.start_date for s in customer_subs)
        for subscription in customer_subs:
            if subscription.end_date is None:
                continue
            window_end = subscription.end_date.toordinal() + 30
            has_reactivation = any(
                d > subscription.end_date and d.toordinal() <= window_end for d in start_dates
            )
            if not has_reactivation:
                month_key = subscription.end_date.strftime("%Y-%m")
                monthly_customer_sets[month_key].add(customer_id)

    return [
        {"month": month, "churned_customers": len(customers)}
        for month, customers in sorted(monthly_customer_sets.items())
    ]
