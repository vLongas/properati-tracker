"""Search view: filterable table with CSV export."""
from __future__ import annotations

import pandas as pd
import streamlit as st


def render(df: pd.DataFrame) -> None:
    """Render a filter panel, matching listings table, and CSV download button.

    Args:
        df: DataFrame of active listings.
    """
    st.header("Search Listings")

    if df.empty:
        st.warning("No listings in the database yet. Run the scraper first.")
        return

    with st.expander("Filters", expanded=True):
        col1, col2, col3 = st.columns(3)

        neighborhoods = ["All"] + sorted(df["neighborhood"].dropna().unique().tolist())
        selected_neighborhood = col1.selectbox("Neighborhood", neighborhoods)

        p_min = float(df["price_usd"].min(skipna=True) or 0)
        p_max = float(df["price_usd"].max(skipna=True) or 1_000_000)
        if p_min == p_max:
            p_max = p_min + 1
        price_range = col2.slider(
            "Price range (USD)",
            min_value=p_min, max_value=p_max,
            value=(p_min, p_max), step=1_000.0,
        )

        a_min = float(df["m2_total"].min(skipna=True) or 0)
        a_max = float(df["m2_total"].max(skipna=True) or 500)
        if a_min == a_max:
            a_max = a_min + 1
        area_range = col3.slider(
            "Area (m²)",
            min_value=a_min, max_value=a_max,
            value=(a_min, a_max), step=5.0,
        )

        rooms_options = ["Any"] + sorted([
            str(int(r)) for r in df["rooms"].dropna().unique() if r
        ])
        selected_rooms = col1.selectbox("Rooms", rooms_options)

    filtered = df.copy()

    if selected_neighborhood != "All":
        filtered = filtered[filtered["neighborhood"] == selected_neighborhood]

    filtered = filtered[
        filtered["price_usd"].isna() | filtered["price_usd"].between(*price_range)
    ]
    filtered = filtered[
        filtered["m2_total"].isna() | filtered["m2_total"].between(*area_range)
    ]

    if selected_rooms != "Any":
        filtered = filtered[filtered["rooms"] == int(selected_rooms)]

    st.write(f"**{len(filtered):,}** listings match your filters")

    display_cols = [
        c for c in [
            "neighborhood", "title", "price_usd", "m2_total", "m2_covered",
            "rooms", "bathrooms", "url", "first_seen_at",
        ]
        if c in filtered.columns
    ]

    st.dataframe(
        filtered[display_cols].rename(columns={
            "neighborhood": "Neighborhood", "title": "Title",
            "price_usd": "Price (USD)", "m2_total": "Total m²",
            "m2_covered": "Covered m²", "rooms": "Rooms",
            "bathrooms": "Bathrooms", "url": "URL",
            "first_seen_at": "First Seen",
        }),
        use_container_width=True,
    )

    csv_bytes = filtered[display_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download as CSV",
        data=csv_bytes,
        file_name="properati_listings.csv",
        mime="text/csv",
    )
