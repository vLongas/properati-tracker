"""Main Streamlit application entry point for properati-tracker."""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

# Ensure project root is importable when launched from any working directory
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from db.database import get_engine, get_session, get_session_factory, init_db
from db.repository import ListingRepository
from dashboard.views import by_neighborhood, overview, price_evolution, search

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

_engine = get_engine()
init_db(_engine)
_session_factory = get_session_factory(_engine)


@st.cache_data(ttl=300)
def _load_all_active() -> pd.DataFrame:
    """Load all active listings from the database (cached 5 min).

    Returns:
        DataFrame of active listings.
    """
    with get_session(_session_factory) as session:
        return ListingRepository(session).get_all_active()


@st.cache_data(ttl=300)
def _load_new_today() -> pd.DataFrame:
    """Load listings first seen in the last 24 hours (cached 5 min).

    Returns:
        DataFrame of new listings.
    """
    with get_session(_session_factory) as session:
        return ListingRepository(session).get_new_today()


def _get_price_history(listing_id: int) -> pd.DataFrame:
    """Fetch price history for a listing from the database.

    Args:
        listing_id: Database ID of the target listing.

    Returns:
        DataFrame with price_usd and recorded_at columns.
    """
    with get_session(_session_factory) as session:
        return ListingRepository(session).get_price_history(listing_id)


def main() -> None:
    """Configure and launch the Streamlit dashboard."""
    st.set_page_config(
        page_title="Properati Tracker",
        page_icon="🏠",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.sidebar.title("🏠 Properati Tracker")
    st.sidebar.markdown("CABA real estate intelligence")

    view = st.sidebar.radio(
        "Navigate",
        ["Overview", "By Neighborhood", "Price Evolution", "Search"],
    )

    if st.sidebar.button("Refresh Data"):
        _load_all_active.clear()
        _load_new_today.clear()
        st.rerun()

    df = _load_all_active()
    df_new = _load_new_today()

    if view == "Overview":
        overview.render(df, df_new)
    elif view == "By Neighborhood":
        by_neighborhood.render(df)
    elif view == "Price Evolution":
        price_evolution.render(df, _get_price_history)
    elif view == "Search":
        search.render(df)

    st.sidebar.markdown("---")
    st.sidebar.caption(f"Active listings: {len(df):,}")


if __name__ == "__main__":
    main()
