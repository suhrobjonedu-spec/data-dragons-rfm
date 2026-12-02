"""Segment explorer - the main page of the brief.

Choose a segment, country and date range; see the segment's size, revenue share
and average order value, a segment comparison, the cohort heatmap, more charts
and the top customers of the chosen segment, and download the data as CSV.
"""
import pandas as pd
import streamlit as st

from core import charts
from core.config import SEGMENT_ACTION, SEGMENT_DESCRIPTION, SEGMENT_PLAYBOOK, SEGMENTS
from core.rfm import pareto_curve, segment_summary, top_share_of_revenue
from ui import components as ui
from ui import state

f = state.current_filters()
rfm = state.rfm_table(f)

ui.page_header(
    "Customer groups",
    "Every customer is scored on three numbers – **days since the last order, number of orders and "
    "total spend** – and placed in one of 8 segments. Pick segments below to see who they are.",
    "Q3 score each customer 1–5 and assign a segment · Q4 revenue share of the top 20%",
    step="Step 1 · Know the customers",
)
ui.filter_note(f.label)

if rfm.empty:
    ui.empty_state("No customers match these filters. Widen the date range or choose another market.")
    st.stop()

_all = segment_summary(rfm)
_top20 = top_share_of_revenue(rfm["Monetary"], 0.2)
ui.in_short([
    f"**Champions** are {_all.loc['Champions', 'CustomerShare']:.0%} of customers but bring "
    f"**{_all.loc['Champions', 'RevenueShare']:.0%}** of revenue; the top 20% of customers bring **{_top20:.0%}**.",
    f"**Lost** customers are {_all.loc['Lost', 'CustomerShare']:.0%} of the base but only "
    f"{_all.loc['Lost', 'RevenueShare']:.0%} of revenue – no paid budget there.",
    "Click segments below: the numbers, charts and the customer table update. Colour = marketing action.",
])
ui.how_calculated(
    "- **Recency** = days since the customer's last order · **Frequency** = number of orders · "
    "**Monetary** = total spend (£).\n"
    "- Our function `score_1_to_5()` turns each into a score from 1 (worst) to 5 (best) with quintiles; "
    "customers with the same value always get the same score.\n"
    "- The R score and the average of the F and M scores place the customer in the 5 × 5 rule grid "
    "(`assign_segment()`, chart *The segment rules* below), which gives one of 8 segments.\n"
    "- The 8 segments roll up into 4 actions: **Reward** (Champions, Loyal), **Win back** (Can't Lose Them, "
    "At Risk), **Nurture** (Potential Loyalists, New, Need Attention), **Let go** (Lost).",
    label="How customers are scored",
)

# The Overview's "See the … customers" buttons pre-select segments through session state.
selected = st.pills("Segment", SEGMENTS, selection_mode="multi",
                    default=None if "seg_pick" in st.session_state else ["Champions"],
                    key="seg_pick", help="Click to add or remove segments. Empty = all customers.")
selected = list(selected) or list(SEGMENTS)
if len(selected) == 1:
    seg = selected[0]
    st.markdown(f"{ui.segment_badge(seg)} — {SEGMENT_DESCRIPTION[seg]} "
                f"**Action: {SEGMENT_ACTION[seg]}.** {SEGMENT_PLAYBOOK[seg]}", unsafe_allow_html=True)

summary = segment_summary(rfm)
chosen = rfm[rfm["Segment"].astype(str).isin(selected)]
total_rev = rfm["Monetary"].sum()
total_orders = rfm["Frequency"].sum()
n_sel = len(chosen)
rev_sel = chosen["Monetary"].sum()
aov_sel = rev_sel / chosen["Frequency"].sum() if n_sel else 0
aov_all = total_rev / total_orders if total_orders else 0

ui.kpi_row([
    {"label": "Segment size", "value": f"{n_sel:,}",
     "delta": f"{n_sel / len(rfm):.0%} of customers", "delta_color": "off",
     "help": "Identified customers (with a Customer ID) of the selected segment(s) in the date range and market."},
    {"label": "Revenue share", "value": f"{rev_sel / total_rev:.1%}" if total_rev else "–",
     "delta": ui.fmt_money(rev_sel), "delta_color": "off",
     "help": "Selected segment(s)' revenue as a share of all identified customers' revenue."},
    {"label": "Avg order value", "value": f"£{aov_sel:,.0f}",
     "delta": f"{(aov_sel / aov_all - 1):+.0%} vs all" if aov_all else None,
     "delta_color": "normal", "help": "Revenue divided by the number of orders (invoices)."},
    {"label": "Days since order", "value": f"{chosen['Recency'].median():,.0f}" if n_sel else "–",
     "delta": f"all: {rfm['Recency'].median():,.0f}", "delta_color": "off",
     "help": "Median days since the last order (Recency)."},
    {"label": "Orders per customer", "value": f"{chosen['Frequency'].median():,.0f}" if n_sel else "–",
     "delta": f"all: {rfm['Frequency'].median():,.0f}", "delta_color": "off",
     "help": "Median number of orders (Frequency)."},
])

# --- Row 1: segment comparison + cohort heatmap ---------------------------------
c1, c2 = st.columns(2)
with c1:
    top = summary.sort_values("RevenueShare", ascending=False).iloc[0]
    ui.chart(
        charts.segment_dumbbell(summary, selected),
        f"**{top.name}** are {top['CustomerShare']:.0%} of customers but bring "
        f"{top['RevenueShare']:.0%} of revenue; 'Lost' customers are "
        f"{summary.loc['Lost', 'CustomerShare']:.0%} of the base but only "
        f"{summary.loc['Lost', 'RevenueShare']:.1%} of revenue.",
        key="dumbbell",
    )
with c2:
    only_sel = st.toggle("Cohort heatmap for the selected segment(s) only", value=False, key="seg_cohort_only")
    seg_key = tuple(sorted(selected)) if only_sel and len(selected) < len(SEGMENTS) else ()
    coh = state.cohort_result(f.start, f.end, f.countries, seg_key)
    if coh["retention"].empty:
        ui.empty_state("No cohort starts inside this date range.")
    else:
        avg = coh["average"]
        m1 = avg.get(1, float("nan"))
        ui.chart(
            charts.cohort_heatmap(coh["retention"], coh["sizes"], max_months=6, compact=True),
            f"On average only {m1:.0%} of a new cohort orders again in the next month; "
            "the darkest rows are the oldest cohorts (Dec 2009 includes long-standing customers).",
            key="seg_cohort",
        )

# --- Row 2: customers scatter + revenue by action -------------------------------
c3, c4 = st.columns(2)
with c3:
    ui.chart(
        charts.rfm_scatter(rfm, selected),
        "Selected customers in blue: the further left (recent) and higher (big spend) a dot is, "
        "the more valuable the customer – that corner is where the Champions live.",
        key="scatter",
    )
with c4:
    tx_cust = state.filtered_transactions(f, include_guests=False)
    tx_cust = tx_cust[tx_cust["CustomerID"].isin(rfm.index)]
    action_of = rfm["Action"]
    monthly_action = (
        tx_cust.assign(Action=tx_cust["CustomerID"].map(action_of))
        .pivot_table(index="InvoiceMonth", columns="Action", values="Revenue", aggfunc="sum", fill_value=0)
    )
    lost_share = 0.0
    if "Win back" in monthly_action.columns and len(monthly_action) >= 2:
        first_half = monthly_action.iloc[: len(monthly_action) // 2]
        lost_share = first_half["Win back"].sum() / first_half.sum().sum()
    ui.chart(
        charts.revenue_by_action(monthly_action),
        f"Customers who now need a win-back e-mail brought {lost_share:.0%} of revenue in the first "
        "half of the period – that is the revenue walking out of the door.",
        key="by_action",
    )

# --- Top customers ---------------------------------------------------------------
st.subheader("Top customers in the selection")
top_n = st.slider("How many customers to show", 10, 100, 20, step=10, key="top_n")
table = (chosen.sort_values("Monetary", ascending=False).head(top_n).reset_index()
         [["CustomerID", "Segment", "Country", "Recency", "Frequency", "Monetary", "AvgOrderValue",
           "R_Score", "F_Score", "M_Score", "LastPurchase"]])
table["Segment"] = table["Segment"].astype(str)
table["Monetary"] = table["Monetary"].round(0).astype(int)
table["AvgOrderValue"] = table["AvgOrderValue"].round(0).astype(int)
st.dataframe(
    table, width="stretch", hide_index=True,
    column_config={
        "CustomerID": st.column_config.NumberColumn("Customer", format="%d"),
        "Recency": st.column_config.NumberColumn("Days since last order", format="%d"),
        "Frequency": st.column_config.NumberColumn("Orders", format="%d"),
        "Monetary": st.column_config.ProgressColumn("Total spend (£)", format="localized", min_value=0,
                                                    max_value=int(table["Monetary"].max()) if len(table) else 1),
        "AvgOrderValue": st.column_config.NumberColumn("Avg order (£)", format="localized"),
        "R_Score": st.column_config.NumberColumn("R", help="Recency score 1-5"),
        "F_Score": st.column_config.NumberColumn("F", help="Frequency score 1-5"),
        "M_Score": st.column_config.NumberColumn("M", help="Monetary score 1-5"),
        "LastPurchase": st.column_config.DatetimeColumn("Last order", format="D MMM YYYY"),
    },
)

d1, d2 = st.columns(2)
export = chosen.reset_index().assign(Segment=lambda d: d["Segment"].astype(str))
d1.download_button(
    f"Download {len(export):,} customers (CSV)", data=ui.to_csv_bytes(export),
    file_name="customers_filtered.csv", mime="text/csv", icon=":material/download:",
    width="stretch", on_click="ignore",
)
ids = set(chosen.index)


def _transactions_csv() -> bytes:
    lines = state.filtered_transactions(f, include_guests=False)
    return lines[lines["CustomerID"].isin(ids)].to_csv(index=False).encode("utf-8")


d2.download_button(
    "Download their order lines (CSV)", data=_transactions_csv,
    file_name="transactions_filtered.csv", mime="text/csv", icon=":material/download:",
    width="stretch", on_click="ignore", help="Every order line of the selected customers in the date range.",
)

# --- Behind the segments ----------------------------------------------------------
st.subheader("Behind the segments")
c5, c6 = st.columns(2)
with c5:
    ui.chart(
        charts.rfm_grid(rfm),
        "The grid is the rule book: recent + frequent/high-spend cells (top right) are Champions, "
        "old + low cells (bottom left) are Lost.",
        key="grid",
    )
with c6:
    share = top_share_of_revenue(rfm["Monetary"], 0.2)
    ui.chart(
        charts.pareto_chart(pareto_curve(rfm["Monetary"]), share),
        f"The top 20% of customers bring {share:.0%} of revenue – losing a few of them hurts "
        "more than losing hundreds of small buyers.",
        key="pareto",
    )
ui.chart(
    charts.segment_treemap(summary),
    "Large pale tiles are many low-value customers (Lost); small dark tiles are few but valuable "
    "customers – the Reward group is small in headcount but carries the business.",
    key="treemap",
)
summary_view = summary.reset_index().rename(columns={"AvgRecency": "Avg days since last order",
                                                     "AvgFrequency": "Avg orders", "AvgMonetary": "Avg spend"})
for col in ["Revenue", "Avg spend", "AvgOrderValue"]:
    summary_view[col] = summary_view[col].round(0).astype(int)
ui.table_view(
    summary_view,
    "Segment summary table",
    hide_index=True,
    column_config={
        "CustomerShare": st.column_config.NumberColumn("Customer share", format="percent"),
        "RevenueShare": st.column_config.NumberColumn("Revenue share", format="percent"),
        "Revenue": st.column_config.NumberColumn("Revenue (£)", format="localized"),
        "Avg spend": st.column_config.NumberColumn("Avg spend (£)", format="localized"),
        "AvgOrderValue": st.column_config.NumberColumn("Avg order value (£)", format="localized"),
        "Avg days since last order": st.column_config.NumberColumn(format="%.0f"),
        "Avg orders": st.column_config.NumberColumn(format="%.1f"),
    },
)
