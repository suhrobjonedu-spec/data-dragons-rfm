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
    initial_sidebar_state="auto",          # open on desktop, closed on phones
)

from ui import state, style  # noqa: E402  (import after set_page_config)

APP_DIR = Path(__file__).parent
st.logo(str(APP_DIR / "assets" / "logo.svg"), icon_image=str(APP_DIR / "assets" / "icon.svg"), size="large")
style.apply()

if state.load_transactions() is None:
    st.error("The clean dataset was not found. Run `python scripts/prepare_data.py` once "
             "(see README.md), then refresh this page.", icon=":material/error:")
    st.stop()

# The pages tell one story, in order: the answer first, then the evidence, then the plan.
pages = {
    "Start here": [
        st.Page("views/home.py", title="Overview: the answer", icon=":material/dashboard:", default=True),
    ],
    "1 · Know the customers": [
        st.Page("views/segments.py", title="Customer groups", icon=":material/groups:"),
        st.Page("views/customer.py", title="Customer profile", icon=":material/person_search:"),
    ],
    "2 · Sales patterns": [
        st.Page("views/sales.py", title="Sales & seasons", icon=":material/trending_up:"),
        st.Page("views/cohorts.py", title="Repeat buying", icon=":material/autorenew:"),
    ],
    "3 · Check the groups": [
        st.Page("views/clusters.py", title="Algorithm check (K-means)", icon=":material/hub:"),
        st.Page("views/validation.py", title="Proof: 6 months later", icon=":material/verified:"),
    ],
    "4 · Take action": [
        st.Page("views/campaign.py", title="Budget plan & AI e-mail", icon=":material/campaign:"),
        st.Page("views/basket.py", title="Product bundles", icon=":material/shopping_basket:"),
    ],
    "Reference": [
        st.Page("views/method.py", title="Data, method & glossary", icon=":material/menu_book:"),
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
    st.caption("Team 3 · Data Dragons · Programming for Business Analytics  \n"
               "Nuriddin Inoyatov · Suhrobjon Shokirov · Shukhrat Mamaragimov")

navigation.run()
