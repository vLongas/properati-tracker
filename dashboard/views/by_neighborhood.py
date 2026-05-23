"""By-Neighborhood view: listing counts and avg price/m² charts."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st


def render(df: pd.DataFrame) -> None:
    """Render neighbourhood analysis charts and summary table.

    Args:
        df: DataFrame of active listings.
    """
    st.header("By Neighborhood")

    if df.empty or "neighborhood" not in df.columns:
        st.warning("No neighbourhood data available yet. Run the scraper first.")
        return

    working = df.dropna(subset=["neighborhood"]).copy()
    if working.empty:
        st.warning("No listings have a neighbourhood value.")
        return

    # Compute price/m² using covered area, falling back to total area
    if "m2_covered" in working.columns:
        m2 = working["m2_covered"].where(working["m2_covered"].gt(0), working.get("m2_total"))
    else:
        m2 = working.get("m2_total", pd.Series(dtype=float))

    working["_ppm2"] = working["price_usd"] / m2.replace(0, pd.NA)

    hood_df = (
        working.groupby("neighborhood")
        .agg(
            listings=("price_usd", "count"),
            avg_price_usd=("price_usd", "mean"),
            avg_m2=("m2_total", "mean"),
            avg_ppm2=("_ppm2", "mean"),
        )
        .reset_index()
        .sort_values("listings", ascending=False)
        .head(20)
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            hood_df,
            x="neighborhood",
            y="listings",
            title="Listings per Neighborhood (top 20)",
            labels={"listings": "# Listings", "neighborhood": "Neighborhood"},
            color="listings",
            color_continuous_scale="Blues",
        )
        fig.update_layout(xaxis_tickangle=-45, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        ppm2_df = hood_df.dropna(subset=["avg_ppm2"]).sort_values("avg_ppm2", ascending=False)
        fig2 = px.bar(
            ppm2_df,
            x="neighborhood",
            y="avg_ppm2",
            title="Avg Price / m² (USD) by Neighborhood",
            labels={"avg_ppm2": "USD / m²", "neighborhood": "Neighborhood"},
            color="avg_ppm2",
            color_continuous_scale="RdYlGn_r",
        )
        fig2.update_layout(xaxis_tickangle=-45, coloraxis_showscale=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Summary Table")
    st.dataframe(
        hood_df.rename(columns={
            "neighborhood": "Neighborhood",
            "listings": "Listings",
            "avg_price_usd": "Avg Price (USD)",
            "avg_m2": "Avg m²",
            "avg_ppm2": "Avg USD / m²",
        }).style.format({
            "Avg Price (USD)": "${:,.0f}",
            "Avg m²": "{:.1f}",
            "Avg USD / m²": "${:,.0f}",
        }, na_rep="—"),
        use_container_width=True,
    )
