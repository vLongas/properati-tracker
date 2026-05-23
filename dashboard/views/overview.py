"""Overview view: KPI cards and new-listings table."""
from __future__ import annotations

import pandas as pd
import streamlit as st


def render(df: pd.DataFrame, df_new: pd.DataFrame) -> None:
    """Render the overview page with key performance indicators.

    Args:
        df: DataFrame of all active listings.
        df_new: DataFrame of listings first seen in the last 24 hours.
    """
    st.header("Overview")

    col1, col2, col3, col4 = st.columns(4)

    total = len(df)
    new_today = len(df_new)
    avg_price = df["price_usd"].mean() if not df.empty else None

    if not df.empty and "m2_covered" in df.columns:
        m2 = df["m2_covered"].where(df["m2_covered"].gt(0), df.get("m2_total"))
        avg_ppm2 = (df["price_usd"] / m2.replace(0, pd.NA)).mean()
    else:
        avg_ppm2 = None

    col1.metric("Total Active Listings", f"{total:,}")
    col2.metric("New Today", f"{new_today:,}")
    col3.metric(
        "Avg Price (USD)",
        f"${avg_price:,.0f}" if pd.notna(avg_price) else "N/A",
    )
    col4.metric(
        "Avg Price / m² (USD)",
        f"${avg_ppm2:,.0f}" if avg_ppm2 is not None and pd.notna(avg_ppm2) else "N/A",
    )

    st.markdown("---")

    if not df_new.empty:
        st.subheader("New Listings Today")
        display_cols = [
            c for c in ["neighborhood", "title", "price_usd", "m2_total", "url"]
            if c in df_new.columns
        ]
        st.dataframe(
            df_new[display_cols].rename(columns={
                "neighborhood": "Neighborhood", "title": "Title",
                "price_usd": "Price (USD)", "m2_total": "m²", "url": "URL",
            }),
            use_container_width=True,
        )
    else:
        st.info("No new listings found in the last 24 hours. Run the scraper to populate data.")
