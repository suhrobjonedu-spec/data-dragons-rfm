"""Data loading, global filters and cached calculations for the Streamlit app.

The clean transactions are loaded once per server (st.cache_resource, no copy).
Heavier results (RFM, cohorts, clusters, product pairs) are cached per filter
combination with st.cache_data, so moving between pages is instant.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from core import basket, clustering, cohort, rfm, validation
from core.config import CLEAN_PARQUET, CLEANING_LOG_CSV, HOME_COUNTRY

MARKETS = ["All markets", HOME_COUNTRY, "International"]


@dataclass(frozen=True)
class Filters:
    start: pd.Timestamp          # first day of the first selected month
    end: pd.Timestamp            # last moment of the last selected month (capped at the data end)
    market: str
    countries: tuple[str, ...]   # the countries actually included

    @property
    def label(self) -> str:
        span = f"{self.start:%b %Y} – {self.end:%b %Y}"
        if self.market == "All markets" and len(self.countries) == len(all_countries()):
            where = "all markets"
        elif len(self.countries) <= 3:
            where = ", ".join(self.countries)
        else:
            where = f"{self.market} ({len(self.countries)} countries)"
        return f"{span} · {where}"


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading the cleaned transactions…")
def load_transactions() -> pd.DataFrame | None:
    if not CLEAN_PARQUET.exists():
        return None
    return pd.read_parquet(CLEAN_PARQUET)


@st.cache_data(show_spinner=False)
def load_cleaning_log() -> pd.DataFrame:
    return pd.read_csv(CLEANING_LOG_CSV)


@st.cache_data(show_spinner=False)
def month_options() -> list[pd.Timestamp]:
    tx = load_transactions()
    return list(pd.date_range(tx["InvoiceMonth"].min(), tx["InvoiceMonth"].max(), freq="MS"))


@st.cache_data(show_spinner=False)
def countries_by_revenue() -> pd.Series:
    tx = load_transactions()
    return tx.groupby("Country", observed=True)["Revenue"].sum().sort_values(ascending=False)


def all_countries() -> list[str]:
    return [str(c) for c in countries_by_revenue().index]


def data_end() -> pd.Timestamp:
    return load_transactions()["InvoiceDate"].max()


# ---------------------------------------------------------------------------
# Global filters (sidebar)
# ---------------------------------------------------------------------------
def _reset_filters() -> None:
    # New widget keys = widgets start again from their default values.
    st.session_state["filter_version"] = st.session_state.get("filter_version", 0) + 1


def sidebar_filters() -> Filters:
    months = month_options()
    v = st.session_state.get("filter_version", 0)

    with st.sidebar:
        st.markdown("#### Filters")
        st.caption("Apply to every page.")
        first, last = st.select_slider(
            "Date range", options=months, value=(months[0], months[-1]), key=f"f_months_{v}",
            format_func=lambda d: d.strftime("%b %Y"),
            help="Whole months. RFM is recalculated for the chosen window: recency is counted "
                 "from the day after its last order.",
        )
        market = st.segmented_control("Market", MARKETS, default=MARKETS[0], key=f"f_market_{v}",
                                      required=True, help="UK customers are about 85% of revenue.") or MARKETS[0]
        pool = all_countries()
        if market == HOME_COUNTRY:
            pool = [HOME_COUNTRY]
        elif market == "International":
            pool = [c for c in pool if c != HOME_COUNTRY]
        chosen = st.multiselect("Countries (optional)", pool, default=[], key=f"f_countries_{v}_{market}",
                                placeholder="All countries in this market",
                                help="Leave empty to include every country of the market.")
        st.button("Reset filters", on_click=_reset_filters, width="stretch", icon=":material/restart_alt:")

    selected = [c for c in chosen if c in pool] or pool
    end = min(last + pd.offsets.MonthEnd(0) + pd.Timedelta(hours=23, minutes=59, seconds=59), data_end())
    return Filters(start=first, end=end, market=market, countries=tuple(sorted(selected)))


def current_filters() -> Filters:
    """The filters chosen in the sidebar (set by app.py before the page runs)."""
    return st.session_state["filters"]


# ---------------------------------------------------------------------------
# Filtered data
# ---------------------------------------------------------------------------
def filtered_transactions(f: Filters, include_guests: bool = True) -> pd.DataFrame:
    tx = load_transactions()
    mask = (tx["InvoiceDate"] >= f.start) & (tx["InvoiceDate"] <= f.end)
    if len(f.countries) != len(all_countries()):
        mask &= tx["Country"].isin(f.countries)
    if not include_guests:
        mask &= ~tx["IsGuest"]
    return tx[mask]


def snapshot_date(f: Filters) -> pd.Timestamp:
    """Recency is measured from the day after the end of the window (or of the data)."""
    return min(f.end, data_end()).normalize() + pd.Timedelta(days=1)


@st.cache_data(show_spinner="Calculating RFM scores…")
def rfm_all_countries(start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """RFM table for every identified customer in the date window.
    Scores are relative to the whole customer base of the window."""
    tx = load_transactions()
    period = tx[(tx["InvoiceDate"] >= start) & (tx["InvoiceDate"] <= end) & ~tx["IsGuest"]]
    snap = min(end, data_end()).normalize() + pd.Timedelta(days=1)
    return rfm.build_rfm_table(period, snapshot_date=snap)


def rfm_table(f: Filters) -> pd.DataFrame:
    table = rfm_all_countries(f.start, f.end)
    if len(f.countries) != len(all_countries()):
        table = table[table["Country"].isin(f.countries)]
    return table


@st.cache_data(show_spinner="Building cohorts…")
def cohort_result(start, end, countries: tuple, segments: tuple) -> dict:
    f = Filters(start, end, "", countries)
    tx = load_transactions()
    customers = tx[~tx["IsGuest"]]
    first_month = cohort.first_purchase_month(customers)       # true first purchase (full history)
    window = filtered_transactions(f, include_guests=False)
    if segments:
        keep = rfm_table(f)
        keep = keep[keep["Segment"].astype(str).isin(segments)].index
        window = window[window["CustomerID"].isin(keep)]
    last_month = min(end, data_end()).to_period("M").to_timestamp()
    tables = cohort.cohort_tables(window, first_month, last_month)
    tables["average"] = cohort.average_retention(tables["counts"], max_offset=12)
    return tables


@st.cache_data(show_spinner="Running the elbow method (k = 1…10)…")
def elbow_result(start, end, countries: tuple) -> dict:
    table = rfm_table(Filters(start, end, "", countries))
    X, _ = clustering.prepare_features(table)
    elbow = clustering.elbow_table(X, range(1, min(10, len(table) - 1) + 1))
    knee, recommended = clustering.recommend_k(elbow)
    return {"elbow": elbow, "knee": knee, "recommended": recommended}


@st.cache_data(show_spinner="Fitting K-means…")
def cluster_result(start, end, countries: tuple, k: int) -> dict:
    table = rfm_table(Filters(start, end, "", countries))
    return clustering.cluster_customers(table, k)


@st.cache_data(show_spinner="Counting product pairs…")
def pairs_result(start, end, countries: tuple, segments: tuple) -> pd.DataFrame:
    f = Filters(start, end, "", countries)
    tx = filtered_transactions(f, include_guests=not segments)
    if segments:
        keep = rfm_table(f)
        keep = keep[keep["Segment"].astype(str).isin(segments)].index
        tx = tx[tx["CustomerID"].isin(keep)]
    min_together = 30 if tx["Invoice"].nunique() > 5000 else 10
    return basket.product_pairs(tx, top_n_products=400, min_together=min_together)


@st.cache_data(show_spinner="Going back in time: segmenting on the past, scoring the next 6 months…")
def backtest_result(cutoff: pd.Timestamp, countries: tuple) -> dict:
    """Back-test on the full history (the sidebar date range does not apply; countries do)."""
    tx = load_transactions()
    customers = tx[~tx["IsGuest"]]
    if len(countries) != len(all_countries()):
        customers = customers[customers["Country"].isin(countries)]
    return validation.backtest(customers, cutoff)


@st.cache_data(show_spinner="Comparing segments then and now…")
def migration_result(cutoff: pd.Timestamp, countries: tuple) -> dict:
    tx = load_transactions()
    customers = tx[~tx["IsGuest"]]
    if len(countries) != len(all_countries()):
        customers = customers[customers["Country"].isin(countries)]
    return validation.segment_migration(customers, cutoff)


def monthly_revenue(tx: pd.DataFrame) -> pd.Series:
    """Required technique: resample the revenue to calendar months."""
    if tx.empty:
        return pd.Series(dtype=float)
    return tx.set_index("InvoiceDate")["Revenue"].resample("MS").sum()


def is_full_dataset(f: Filters) -> bool:
    months = month_options()
    return f.start == months[0] and f.end >= data_end() and len(f.countries) == len(all_countries())
