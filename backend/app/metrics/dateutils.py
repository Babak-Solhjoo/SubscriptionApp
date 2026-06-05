"""Shared calendar/date helpers used by the metric calculations."""
from __future__ import annotations

from datetime import date

from ..data_access import Subscription


def month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def days_in_month(year: int, month: int) -> int:
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)
    return (next_month - date(year, month, 1)).days


def add_months(d: date, months: int) -> date:
    month_index = (d.month - 1) + months
    year = d.year + month_index // 12
    month = (month_index % 12) + 1
    day = min(d.day, days_in_month(year, month))
    return date(year, month, day)


def month_range(start: date, end: date) -> list[date]:
    months: list[date] = []
    cursor = month_start(start)
    end_month = month_start(end)
    while cursor <= end_month:
        months.append(cursor)
        cursor = add_months(cursor, 1)
    return months


def is_active_in_month(subscription: Subscription, month: date) -> bool:
    month_begin = month_start(month)
    month_finish = add_months(month_begin, 1)
    starts_before_end = subscription.start_date < month_finish
    not_ended_before_month = subscription.end_date is None or subscription.end_date >= month_begin
    return starts_before_end and not_ended_before_month
