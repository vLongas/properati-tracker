"""Price Evolution view: time series for a user-selected listing."""
from __future__ import annotations

from typing import Callable

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def render(
    df: pd.DataFrame,
    get_price_history_fn: Callable[[int], pd.DataFrame],
) -> None:
    """Render a price-over-time chart for a selected listing.

    Args:
        df: DataFrame of active listings.
        get_price_history_fn: Callable(listing_id) -> price history DataFrame.
    """
    st.header("Price Evolution")

    if df.empty:
        st.warning("No listings available yet. Run the scraper first.")
        return

    priced = df.dropna(subset=["price_usd"]).copy()
    if priced.empty:
        st.warning("No listings have a USD price.")
        return

    priced["label"] = priced.apply(
        lambda r: (
            f"{r.get('neighborhood') or 'Unknown'} — "
            f"{str(r.get('title') or '')[:50]} "
            f"(${r.get('price_usd', 0):,.0f})"
        ),
        axis=1,
    )
    label_to_id: dict[str, int] = dict(zip(priced["label"], priced["id"]))

    selected_label = st.selectbox("Select a listing to inspect", list(label_to_id.keys()))
    if not selected_label:
        return

    listing_id = label_to_id[selected_label]
    history_df = get_price_history_fn(listing_id)
    row = priced[priced["id"] == listing_id].iloc[0]

    col1, col2, col3 = st.columns(3)
    col1.metric("Current Price (USD)", f"${row['price_usd']:,.0f}")
    col2.metric("Area (m²)", f"{row.get('m2_total') or '—'}")
    col3.metric("Neighborhood", row.get("neighborhood") or "—")

    if history_df.empty or len(history_df) < 2:
        st.info(
            "Only one price snapshot exists for this listing. "
            "Re-run the scraper tomorrow to see price evolution."
        )
        return

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=history_df["recorded_at"],
            y=history_df["price_usd"],
            mode="lines+markers",
            line=dict(color="#0068C9", width=2),
            marker=dict(size=7),
            name="Price (USD)",
            hovertemplate="<b>%{x|%Y-%m-%d}</b><br>USD %{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        title="Price Over Time",
        xaxis_title="Date",
        yaxis_title="Price (USD)",
        hovermode="x unified",
        yaxis=dict(tickformat="$,.0f"),
    )
    st.plotly_chart(fig, use_container_width=True)
