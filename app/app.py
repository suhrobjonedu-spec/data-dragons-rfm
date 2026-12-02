"""Customer Segment Explorer - Team 3 "Data Dragons".

RFM segmentation and K-means clustering for a UK online gift wholesaler
(UCI Online Retail II, Dec 2009 - Dec 2011).

Run from the project root:
    streamlit run app/app.py
"""
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Customer Segment Explorer · Data Dragons",
    page_icon="🐉",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import state  # noqa: E402  (import after set_page_config)

APP_DIR = Path(__file__).parent
st.logo(str(APP_DIR / "assets" / "logo.svg"), icon_image=str(APP_DIR / "assets" / "icon.svg"), size="large")
# Small layout touches: less empty space above the page title, KPI numbers that fit
# six cards on one laptop row, tabular figures so numbers line up in cards and tables.
st.markdown(
    """<style>
    [data-testid="stMainBlockContainer"] {padding-top: 2.6rem; padding-bottom: 4rem;
                                          padding-left: 3rem; padding-right: 3rem;}
    [data-testid="stMetricValue"] {font-size: 1.65rem; font-variant-numeric: tabular-nums;}
    [data-testid="stMetricLabel"] p {font-size: 0.85rem;}
    /* Labels and notes wrap instead of being cut off with "…" on projector-size screens */
    [data-testid="stMetricLabel"] *, [data-testid="stMetricDelta"] * {
        white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
    @media (max-width: 1440px) {
        [data-testid="stMainBlockContainer"] {padding-left: 2rem; padding-right: 2rem;}
        [data-testid="stMetricValue"] {font-size: 1.45rem;}
    }
    [data-testid="stTable"] td {font-variant-numeric: tabular-nums;}
    h1 {letter-spacing: -0.02em;}
    </style>""",
    unsafe_allow_html=True,
)

if state.load_transactions() is None:
    st.error("The clean dataset was not found. Run `python scripts/prepare_data.py` once "
             "(see README.md), then refresh this page.", icon=":material/error:")
    st.stop()

pages = {
    "Overview": [
        st.Page("views/home.py", title="Executive summary", icon=":material/dashboard:", default=True),
    ],
    "Explore": [
        st.Page("views/segments.py", title="Segment explorer", icon=":material/groups:"),
        st.Page("views/sales.py", title="Sales & seasonality", icon=":material/trending_up:"),
        st.Page("views/cohorts.py", title="Cohort retention", icon=":material/grid_on:"),
        st.Page("views/customer.py", title="Customer look-up", icon=":material/person_search:"),
    ],
    "Model": [
        st.Page("views/clusters.py", title="K-means clustering", icon=":material/hub:"),
        st.Page("views/validation.py", title="Back-test & chi-square", icon=":material/fact_check:"),
    ],
    "Act": [
        st.Page("views/campaign.py", title="Budget planner & AI e-mail", icon=":material/campaign:"),
        st.Page("views/basket.py", title="Bought together", icon=":material/shopping_basket:"),
    ],
    "About": [
        st.Page("views/method.py", title="Data & method", icon=":material/menu_book:"),
    ],
}
navigation = st.navigation(pages, expanded=True)

st.session_state["filters"] = state.sidebar_filters()

with st.sidebar:
    st.divider()
    tx = state.load_transactions()
    st.caption(
        f"**Data:** UCI Online Retail II · {len(tx):,} clean order lines · "
        f"{tx['CustomerID'].nunique():,} customers · "
        f"{tx['InvoiceDate'].min():%d %b %Y} – {tx['InvoiceDate'].max():%d %b %Y}"
    )
    st.caption("Team 3 · Data Dragons · Programming for Business Analytics")

navigation.run()
