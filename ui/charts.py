"""Plotly chart builders. Each function takes an analytics table and returns a figure."""

import pandas as pd
import plotly.graph_objects as go

LAYOUT = dict(margin=dict(l=20, r=20, t=50, b=20), height=340, font=dict(size=13))
CATEGORY_AXIS = dict(type="category")


def monthly_events_chart(table: pd.DataFrame) -> go.Figure:
    """Bars show events per month. Months flagged in the analysis get a marker and their reason."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=table["month"], y=table["event_count"], name="Events"))

    flagged = table[table["flag"].notna()]
    if not flagged.empty:
        fig.add_trace(
            go.Scatter(
                x=flagged["month"],
                y=flagged["event_count"],
                mode="markers",
                marker=dict(size=12, symbol="diamond"),
                name="Flagged",
                text=flagged["flag"],
                hovertemplate="%{x}: %{text}<extra></extra>",
            )
        )

    fig.update_layout(
        title="Recorded events per month",
        xaxis_title="Month",
        yaxis_title="Events",
        xaxis=CATEGORY_AXIS,
        **LAYOUT,
    )
    return fig


def monthly_expenses_chart(monthly: pd.DataFrame) -> go.Figure:
    """One bar series per currency. Currencies are never added together."""
    fig = go.Figure()
    for currency, group in monthly.groupby("currency"):
        fig.add_trace(
            go.Bar(
                x=group["month"],
                y=[float(value) for value in group["total"]],
                name=str(currency),
            )
        )

    fig.update_layout(
        title="Expenses per month (separate series per currency)",
        xaxis_title="Month",
        yaxis_title="Amount",
        barmode="group",
        xaxis=CATEGORY_AXIS,
        **LAYOUT,
    )
    return fig


def category_chart(category_table: pd.DataFrame) -> go.Figure:
    """Horizontal bars of event counts by category, largest at the top."""
    ordered = category_table.sort_values("event_count", ascending=True)
    fig = go.Figure(
        go.Bar(
            x=ordered["event_count"],
            y=ordered["category"],
            orientation="h",
            name="Events",
        )
    )
    fig.update_layout(
        title="Events by category",
        xaxis_title="Events",
        yaxis_title="Category",
        **LAYOUT,
    )
    return fig