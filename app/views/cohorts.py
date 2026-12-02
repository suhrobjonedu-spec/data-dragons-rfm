"""Cohort retention - business question 5."""
import pandas as pd
import streamlit as st

from core import charts
from core.config import SEGMENTS
from ui import components as ui
from ui import state

f = state.current_filters()

ui.page_header(
    "Repeat buying",
    "Do new customers come back after their first order? Each row is the group of customers who "
    "**first ordered in that month**; each cell is the share who ordered again later.",
    "Q5 cohort retention 1, 2 and 3 months after the first purchase",
    step="Step 2 · Sales patterns",
)
ui.filter_note(f.label)

c1, c2 = st.columns([1, 1])
group = c1.selectbox("Customers", ["All customers"] + SEGMENTS, key="coh_group",
                     help="Segments are assigned at the end of the date range, so a segment's "
                          "cohorts partly reflect how the segment is defined (e.g. Lost = stopped buying).")
months = c2.slider("Months after the first purchase to show", 3, 24, 12, key="coh_months")

seg_key = () if group == "All customers" else (group,)
coh = state.cohort_result(f.start, f.end, f.countries, seg_key)
if coh["retention"].empty:
    ui.empty_state("No cohort starts inside this date range. Choose a longer range.")
    st.stop()

avg = coh["average"]
sizes = coh["sizes"]


def pct(k: int) -> str:
    return f"{avg[k]:.1%}" if k in avg.index else "–"


ui.in_short([
    f"Only **{pct(1)}** of new customers order again the next month ({pct(2)} after two, {pct(3)} after "
    "three months).",
    "The rate stays flat after that: most customers are lost straight after their **first** order.",
    "So: a second-order offer within **30 days** is the cheapest way to grow.",
])
ui.how_calculated(
    "- A **cohort** = all customers whose first order (in the whole history) fell in the same month.\n"
    "- Cell = customers of the cohort who ordered *k* months later ÷ cohort size. The table is built with "
    "`pivot_table` (cohort × months since the first order).\n"
    "- Cells that cannot be observed yet (e.g. 6 months after November 2011) stay empty; the averages are "
    "weighted by cohort size and use only cohorts old enough to be observed.\n"
    "- The December 2009 row is higher because the data starts there, so it includes long-standing customers."
)
ui.kpi_row([
    {"label": "Month 1", "value": pct(1),
     "help": "Share of new customers buying again 1 month after the first order "
             "(size-weighted average of the cohorts that can already be observed)."},
    {"label": "Month 2", "value": pct(2), "help": "Share buying again 2 months after the first order."},
    {"label": "Month 3", "value": pct(3), "help": "Share buying again 3 months after the first order."},
    {"label": "Cohorts", "value": f"{len(sizes):,}"},
    {"label": "New customers", "value": f"{int(sizes.sum()):,}"},
])

ui.chart(
    charts.cohort_heatmap(coh["retention"], sizes, max_months=months),
    f"Typically only {pct(1)} of new customers order again in the next month and the rate stays "
    "near that level – most loss happens straight after the first order, so the onboarding e-mails "
    "in the first 30 days matter most.",
    key="cohort_full",
)

c3, c4 = st.columns([1.2, 1])
with c3:
    ui.chart(
        charts.retention_curve(avg),
        "The curve is flat after month 1: customers who come back once tend to keep coming back "
        "(wholesalers re-order seasonally, which is why month 12 rises again).",
        key="ret_curve",
    )
with c4:
    st.markdown("#### How to read it")
    st.markdown(
        "- **Rows** = month of the first order (cohort), with its size *n*.\n"
        "- **Columns** = months after that first order.\n"
        "- **Cell** = % of the cohort that ordered in that month.\n"
        "- Empty cells are months that are not in the data yet.\n"
        "- **Caveat:** the data starts in December 2009, so the *Dec 2009* cohort also holds "
        "long-standing customers whose real first order was earlier – that is why its retention "
        "is much higher than the others."
    )
    st.markdown("**Business use:** a 5-point rise in month-1 retention is worth more than the same rise "
                "in month 6, because every later month is built on the customers kept in month 1.")

counts = coh["counts"].copy()
counts.index = counts.index.strftime("%b %Y")
pct_table = (coh["retention"] * 100).round(1)
pct_table.index = pct_table.index.strftime("%b %Y")
ui.table_view(pct_table, "Retention table (%)")
ui.table_view(counts, "Active customers per cohort and month (counts)")
st.download_button("Download the retention table (CSV)",
                   data=ui.to_csv_bytes(pct_table.reset_index().rename(columns={"Cohort": "Cohort"})),
                   file_name="cohort_retention.csv", mime="text/csv", icon=":material/download:",
                   on_click="ignore")
