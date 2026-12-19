"""Expense analysis. Amounts are summed only within a single currency, never across currencies."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

import pandas as pd

from ingestion.models import EventRecord


@dataclass
class ExpenseReport:
    totals_by_currency: pd.DataFrame  # currency, expense_count, total
    monthly_by_currency: pd.DataFrame  # month, currency, total
    by_category: pd.DataFrame  # currency, category, total
    undated_count: int  # Expenses with an amount but no date. Excluded from the figures above.


def expense_report(records: list[EventRecord], year: int) -> ExpenseReport:
    dated = [
        r for r in records
        if r.amount is not None and r.event_date is not None and r.event_date.year == year
    ]
    undated_count = sum(1 for r in records if r.amount is not None and r.event_date is None)

    totals: dict[str, list] = defaultdict(lambda: [0, Decimal("0")])  # currency -> [count, total]
    monthly: dict[tuple[str, str], Decimal] = defaultdict(lambda: Decimal("0"))
    by_category: dict[tuple[str, str], Decimal] = defaultdict(lambda: Decimal("0"))

    for record in dated:
        currency = record.currency
        month = record.event_date.strftime("%Y-%m")
        category = record.category or "uncategorized"

        totals[currency][0] += 1
        totals[currency][1] += record.amount
        monthly[(month, currency)] += record.amount
        by_category[(currency, category)] += record.amount

    totals_df = pd.DataFrame(
        [{"currency": c, "expense_count": v[0], "total": v[1]} for c, v in sorted(totals.items())],
        columns=["currency", "expense_count", "total"],
    )
    monthly_df = pd.DataFrame(
        [{"month": m, "currency": c, "total": t} for (m, c), t in sorted(monthly.items())],
        columns=["month", "currency", "total"],
    )
    category_df = pd.DataFrame(
        [{"currency": c, "category": k, "total": t} for (c, k), t in sorted(by_category.items())],
        columns=["currency", "category", "total"],
    )

    return ExpenseReport(
        totals_by_currency=totals_df,
        monthly_by_currency=monthly_df,
        by_category=category_df,
        undated_count=undated_count,
    )