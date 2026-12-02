"""Data & method: source, cleaning log, definitions, assumptions and limitations."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.charts import TEMPLATE
from core.config import (HIGHLIGHT, SEGMENT_ACTION, SEGMENT_DESCRIPTION, SEGMENT_GRID, SEGMENT_PLAYBOOK,
                         SEGMENTS)
from ui import components as ui
from ui import state

ui.page_header(
    "Data & method",
    "Where the data comes from, how we cleaned it, and how every number in this app is calculated.",
)

tx = state.load_transactions()
st.subheader("Data source")
st.markdown(
    "**Online Retail II** - UCI Machine Learning Repository (Chen, D., 2019), "
    "[archive.ics.uci.edu/dataset/502](https://archive.ics.uci.edu/dataset/502/online+retail+ii). "
    "All transactions of a UK-based online giftware retailer (many customers are wholesalers), "
    "1 Dec 2009 – 9 Dec 2011, in one Excel file with two sheets. We use **both years**.  \n"
    f"After cleaning: **{len(tx):,} order lines**, **{tx['Invoice'].nunique():,} orders**, "
    f"**{tx['CustomerID'].nunique():,} customers**, **{tx['StockCode'].nunique():,} products**, "
    f"**{tx['Country'].nunique()} countries**."
)

st.subheader("Cleaning log")
log = state.load_cleaning_log()
st.dataframe(log.drop(columns=["Detail"]), hide_index=True, width="stretch",
             column_config={"Step": st.column_config.NumberColumn(width="small"),
                            "Cleaning step": st.column_config.TextColumn(width="medium"),
                            "Reason": st.column_config.TextColumn(width="large"),
                            "Rows before": st.column_config.NumberColumn(format="localized", width="small"),
                            "Rows after": st.column_config.NumberColumn(format="localized", width="small"),
                            "Rows removed": st.column_config.NumberColumn(format="localized", width="small")})
with st.expander("What happened in each step (details)", icon=":material/fact_check:"):
    st.markdown("\n".join(f"{int(r['Step'])}. **{r['Cleaning step']}** - {r['Detail']}" for _, r in log.iterrows()))
removed = log[log["Rows removed"] > 0]
fig = go.Figure(go.Bar(
    x=removed["Rows removed"][::-1], y=[f"{s}. {n}" for s, n in zip(removed["Step"], removed["Cleaning step"])][::-1],
    orientation="h", marker_color=HIGHLIGHT, text=[f"{v:,}" for v in removed["Rows removed"][::-1]],
    textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>%{x:,} rows<extra></extra>",
))
fig.update_layout(template=TEMPLATE, height=360, showlegend=False,
                  title="Rows removed (or set aside) at each cleaning step")
fig.update_xaxes(title_text="Rows (log scale)", type="log", showgrid=True,
                 tickvals=[1e3, 1e4, 1e5, 1e6], ticktext=["1K", "10K", "100K", "1M"], range=[3, 5.7])
fig.update_yaxes(showgrid=False, ticks="")
ui.chart(fig, f"The two biggest steps are not errors in sales: guest checkouts ({int(log.iloc[-1]['Rows removed']):,} "
              "lines) are kept for sales totals, and 22,523 lines were simply in both yearly sheets.",
         key="clean_bars")
st.download_button("Download the cleaning log (CSV)", data=ui.to_csv_bytes(log), file_name="cleaning_log.csv",
                   mime="text/csv", icon=":material/download:", on_click="ignore")

st.subheader("Data dictionary (clean file)")
st.dataframe(pd.DataFrame([
    ("Invoice", "Order number. Cancellations ('C…') were removed."),
    ("StockCode", "Product code, upper-cased."),
    ("Description", "Product name - one name per product (the most common spelling)."),
    ("Quantity", "Units on the order line (> 0)."),
    ("InvoiceDate", "Date and time of the order."),
    ("Price", "Unit price in pounds sterling (> 0)."),
    ("CustomerID", "Customer number; empty for guest checkouts."),
    ("Country", "Customer's country (EIRE → Ireland, RSA → South Africa, USA → United States)."),
    ("Revenue", "New: Quantity × Price."),
    ("InvoiceMonth", "New: first day of the order's month (for monthly and cohort analysis)."),
    ("IsGuest", "New: True when there is no Customer ID."),
], columns=["Column", "Meaning"]), hide_index=True, width="stretch")

st.subheader("How the segments are built")
c1, c2 = st.columns([1, 1])
with c1:
    st.markdown(
        "1. **Recency** = days from the customer's last order to the day after the end of the date range.  \n"
        "2. **Frequency** = number of different orders (invoices).  \n"
        "3. **Monetary** = total revenue (£).  \n"
        "4. Our function `score_1_to_5()` turns each into a **score from 1 to 5** with quintiles "
        "(lower recency = better). Customers with the same value always get the same score.  \n"
        "5. **FM score** = average of the F and M scores, rounded half up.  \n"
        "6. `assign_segment()` looks up the (R, FM) pair in the grid on the right."
    )
with c2:
    grid = pd.DataFrame({f"FM {fm}": [SEGMENT_GRID[r][fm - 1] for r in (5, 4, 3, 2, 1)] for fm in range(1, 6)},
                        index=[f"R {r}" for r in (5, 4, 3, 2, 1)])
    st.dataframe(grid, width="stretch")
st.dataframe(pd.DataFrame({"Segment": SEGMENTS,
                           "Who they are": [SEGMENT_DESCRIPTION[s] for s in SEGMENTS],
                           "Action": [SEGMENT_ACTION[s] for s in SEGMENTS],
                           "Playbook": [SEGMENT_PLAYBOOK[s] for s in SEGMENTS]}),
             hide_index=True, width="stretch")

st.subheader("Other methods")
st.markdown(
    "- **Monthly sales:** `resample('MS')` of revenue + `rolling(3)` average.  \n"
    "- **Pareto (top 20%):** customers sorted by total spend; share of revenue from the first 20%.  \n"
    "- **Cohorts:** first-purchase month from the full history; `pivot_table` of active customers by "
    "cohort × months since first purchase, divided by cohort size.  \n"
    "- **K-means (scikit-learn):** `log1p` + `StandardScaler` on R, F, M; k chosen with the elbow method "
    "(inertia, k = 1…10) and the silhouette score; `n_init=10`, `random_state=42`. Compared with the "
    "rule-based segments by crosstab, action agreement and the adjusted Rand index. Stability: fit on a "
    "random 80% of customers, predict the other 20% (`train_test_split`).  \n"
    "- **Product pairs:** sparse invoice × product matrix (top 400 products); pair counts = XᵀX; "
    "support, confidence and lift.  \n"
    "- **AI e-mail:** Claude (Anthropic API) receives only the segment's numbers shown on the page and "
    "is told not to invent facts; without an API key a template e-mail is used."
)

st.subheader("Limitations")
st.markdown(
    "- **Partial cancellations:** cancellations that do not match an earlier line exactly (e.g. 6 of 12 "
    "units returned) cannot be paired with their order, so a little revenue is slightly overstated.  \n"
    "- **Guest checkouts** (22.7% of lines, 13.5% of revenue) have no Customer ID and cannot be segmented.  \n"
    "- **Left-censoring:** the data starts in December 2009, so customers who first bought earlier look "
    "'new' in December 2009, and their recency/frequency history is cut.  \n"
    "- **December 2011 is partial** (1–9 Dec); it is marked and left out of the seasonality comparison.  \n"
    "- **Scores are relative:** quintiles compare customers with each other within the chosen date range, "
    "so a customer's segment can change when the filters change.  \n"
    "- **Impact estimates** use planning assumptions (uplift, return rates), not results of real campaigns; "
    "an A/B test with a hold-out group should measure them."
)
