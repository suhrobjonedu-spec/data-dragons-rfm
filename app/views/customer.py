"""Customer look-up: everything we know about one customer, and what to do next."""
import pandas as pd
import streamlit as st

from core import basket, charts
from core.config import ACTION_COLOR, SEGMENT_ACTION, SEGMENT_DESCRIPTION, SEGMENT_PLAYBOOK
from core.insights import money, nice_name
from ui import components as ui
from ui import state

f = state.current_filters()
rfm = state.rfm_table(f)

ui.page_header(
    "Customer look-up",
    "Type or pick a **Customer ID** to see the customer's RFM scores, segment, K-means cluster, "
    "order history and the action the plan gives them – the view an account manager would use "
    "before a call.",
)
ui.filter_note(f.label)

if rfm.empty:
    ui.empty_state("No customers match these filters. Widen the date range or choose another market.")
    st.stop()

ranked = rfm.sort_values("Monetary", ascending=False)
ids = list(ranked.index)
labels = {cid: f"{int(cid)} · {ranked.at[cid, 'Segment']} · {money(ranked.at[cid, 'Monetary'])}" for cid in ids}
cid = st.selectbox("Customer", ids, index=0, format_func=lambda c: labels[c], key="cust_pick",
                   help="Sorted by total spend. Start typing a Customer ID to search.")

row = rfm.loc[cid]
seg = str(row["Segment"])
action = SEGMENT_ACTION[seg]
color = ACTION_COLOR[action]

# Cluster of this customer at the recommended k (same model as the K-means page)
elbow = state.elbow_result(f.start, f.end, f.countries)
clusters = state.cluster_result(f.start, f.end, f.countries, elbow["recommended"])
c_id = int(clusters["rfm"].at[cid, "Cluster"])
c_name = clusters["profiles"].at[c_id, "Name"]

st.markdown(
    f"<div style='border-left:4px solid {color};padding:0.6rem 1rem;margin:0.4rem 0 1rem 0;"
    f"background:rgba(0,0,0,0.025);border-radius:0 0.5rem 0.5rem 0'>"
    f"<div style='font-size:1.25rem;font-weight:600'>Customer {int(cid)} · {seg}</div>"
    f"<div>{SEGMENT_DESCRIPTION[seg]}</div>"
    f"<div style='margin-top:0.35rem'><b>Action: {action}.</b> {SEGMENT_PLAYBOOK[seg]}</div>"
    f"<div style='margin-top:0.35rem;color:#52514e;font-size:0.9rem'>{row['Country']} · "
    f"K-means cluster C{c_id} ({c_name}) · first order {row['FirstPurchase']:%d %b %Y}</div></div>",
    unsafe_allow_html=True,
)


def top_share(column: str, value: float, lower_is_better: bool = False) -> str:
    """'top 3%' = only 3% of customers have an equal or better value."""
    share = (rfm[column] <= value).mean() if lower_is_better else (rfm[column] >= value).mean()
    return f"top {max(share, 0.01):.0%}"


ui.kpi_row([
    {"label": "Days since last order", "value": f"{int(row['Recency']):,}",
     "delta": f"R {int(row['R_Score'])} · {top_share('Recency', row['Recency'], True)}"},
    {"label": "Orders", "value": f"{int(row['Frequency']):,}",
     "delta": f"F {int(row['F_Score'])} · {top_share('Frequency', row['Frequency'])}"},
    {"label": "Total spend", "value": money(row["Monetary"]),
     "delta": f"M {int(row['M_Score'])} · {top_share('Monetary', row['Monetary'])}"},
    {"label": "Average order", "value": f"£{row['AvgOrderValue']:,.0f}",
     "delta": f"all customers: £{rfm['Monetary'].sum() / rfm['Frequency'].sum():,.0f}"},
    {"label": "RFM cell", "value": row["RFM_Cell"], "delta": f"FM score {int(row['FM_Score'])}",
     "help": "R, F and M scores side by side (5 = best). The segment comes from R and FM (see Segment explorer)."},
])

# Order history of this customer inside the filters
tx = state.filtered_transactions(f, include_guests=False)
mine = tx[tx["CustomerID"] == cid]
months = pd.date_range(f.start, min(f.end, state.data_end()), freq="MS")
monthly = mine.groupby("InvoiceMonth")["Revenue"].sum().reindex(months, fill_value=0)

left, right = st.columns([1.5, 1])
with left:
    active = int((monthly > 0).sum())
    ui.chart(charts.customer_timeline(monthly, color),
             f"Ordered in {active} of {len(monthly)} months; last order on {row['LastPurchase']:%d %b %Y}.",
             key="cust_timeline")
with right:
    st.markdown("#### Favourite products")
    fav = (mine.groupby("Description", observed=True)
           .agg(Orders=("Invoice", "nunique"), Spend=("Revenue", "sum"))
           .sort_values("Spend", ascending=False).head(8).reset_index())
    fav["Description"] = fav["Description"].astype(str).map(nice_name)
    fav["Spend"] = fav["Spend"].round(0).astype(int)
    st.dataframe(fav, hide_index=True, width="stretch", column_config={
        "Description": st.column_config.TextColumn("Product", width="medium"),
        "Spend": st.column_config.NumberColumn("Spend (£)", format="localized"),
    })
    st.page_link("views/campaign.py", label=f"Draft an e-mail for the {seg} segment",
                 icon=":material/arrow_forward:")

# Next best product: often bought with what this customer buys, never ordered by them
st.markdown("#### What to offer next")
pairs = state.pairs_result(f.start, f.end, f.countries, ())
offer = basket.suggest_for_customer(pairs, set(mine["StockCode"].astype(str)), n=5)
if offer.empty:
    st.caption("No strong product pairs for this customer's products in the current filters.")
else:
    for col in ["Suggested product", "Because they buy"]:
        offer[col] = offer[col].astype(str).map(nice_name)
    offer["Confidence"] = offer["Confidence"] * 100
    st.dataframe(offer, hide_index=True, width="stretch", column_config={
        "Confidence": st.column_config.ProgressColumn(
            "Orders with their product that also contain it", format="%.0f%%", min_value=0, max_value=100),
        "Lift": st.column_config.NumberColumn(format="%.1fx"),
    })
    st.caption("From the *Bought together* analysis: products that other customers usually order together with "
               "this customer's products, which this customer has never ordered. Add them to the next e-mail or call.")

orders = (mine.groupby("Invoice", observed=True)
          .agg(Date=("InvoiceDate", "min"), Lines=("StockCode", "size"), Units=("Quantity", "sum"),
               Value=("Revenue", "sum"))
          .sort_values("Date", ascending=False).reset_index())
ui.table_view(orders, f"All {len(orders):,} orders of customer {int(cid)}", hide_index=True, column_config={
    "Date": st.column_config.DatetimeColumn(format="D MMM YYYY, HH:mm"),
    "Units": st.column_config.NumberColumn(format="localized"),
    "Value": st.column_config.NumberColumn("Value (£)", format="localized"),
})
st.download_button(f"Download customer {int(cid)}'s order lines (CSV)", data=ui.to_csv_bytes(mine),
                   file_name=f"customer_{int(cid)}.csv", mime="text/csv", icon=":material/download:",
                   on_click="ignore")
