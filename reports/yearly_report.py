"""Shareable year-in-review report. Built only from records marked shareable, so private records never reach this code."""

from dataclasses import dataclass

from analytics.monthly_analysis import monthly_report
from analytics.turning_points import find_turning_points
from ingestion.models import EventRecord, PrivacyLevel


@dataclass
class ShareableReport:
    markdown: str
    included_count: int
    excluded_private_count: int


def build_shareable_report(records: list[EventRecord], year: int) -> ShareableReport:
    # Filter first. Private records are removed before any text is generated.
    shareable = [r for r in records if r.privacy_level == PrivacyLevel.SHAREABLE]
    excluded = len(records) - len(shareable)

    dated_in_year = [r for r in shareable if r.event_date is not None and r.event_date.year == year]
    if not dated_in_year:
        markdown = (
            f"# Year in review, {year}\n\n"
            "There are no shareable records dated in this year, so there is nothing to share yet."
        )
        return ShareableReport(markdown=markdown, included_count=0, excluded_private_count=excluded)

    monthly = monthly_report(shareable, year)
    table = monthly.table
    active = table[table["event_count"] > 0]
    points = find_turning_points(monthly)

    lines = [
        f"# Year in review, {year}",
        "",
        "## Overview",
        f"- Shareable records dated in {year}: {len(dated_in_year)}.",
        f"- Active months: {len(active)}.",
    ]
    if not active.empty:
        busiest = table.loc[table["event_count"].idxmax()]
        lines.append(f"- Busiest month: {busiest['month']} ({int(busiest['event_count'])} recorded).")

    lines += ["", "## Monthly activity"]
    lines += [f"- {row.month}: {int(row.event_count)} recorded" for row in table.itertuples(index=False)]

    lines += ["", "## Turning points"]
    if points:
        lines += [f"- {point.explanation}" for point in points]
    else:
        lines.append("No month-to-month change met the threshold.")

    if monthly.undated_count:
        lines += [
            "",
            "## Limitations",
            f"- {monthly.undated_count} shareable records have no date and are not in the monthly figures.",
        ]

    return ShareableReport(
        markdown="\n".join(lines),
        included_count=len(shareable),
        excluded_private_count=excluded,
    )