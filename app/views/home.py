"""Executive summary: the client's question, headline numbers and the recommendations."""
import pandas as pd
import streamlit as st

from core import charts, insights
from core.rfm import segment_summary, top_share_of_revenue
from ui import components as ui
from ui import state

f = state.current_filters()
tx = state.filtered_transactions(f)
rfm = state.rfm_table(f)

st.title("Know your best customers")
st.markdown(
    "**Client:** Marketing Manager of a UK online giftware retailer that sells mainly to wholesalers.  \n"
    "**Decision:** there is **one budget** for loyalty rewards and win-back e-mails - "
    "*who deserves which?*  \n"
    "**How we answer it:** we score every customer on Recency, Frequency and Monetary value (RFM), "
    "group them into 8 segments, check the grouping with K-means clustering, and turn the result "
    "into a budget plan and campaign e-mails."
)
ui.filter_note(f.label)

if tx.empty or rfm.empty:
    ui.empty_state("No data for these filters. Widen the date range or choose another market.")
    st.stop()

monthly = state.monthly_revenue(tx)
years = insights.years_between(f.start, min(f.end, state.data_end()))
revenue = tx["Revenue"].sum()
orders = tx["Invoice"].nunique()
top20 = top_share_of_revenue(rfm["Monetary"], 0.2)
summary = segment_summary(rfm)
reward = summary.loc[["Champions", "Loyal Customers"]]
winback = summary.loc[["Can't Lose Them", "At Risk"]]

ui.kpi_row([
    {"label": "Revenue", "value": ui.fmt_money(revenue), "chart": monthly.tolist(),
     "help": "All valid sales in the filters, including guest checkouts. Sparkline = monthly revenue."},
    {"label": "Orders", "value": f"{orders:,}", "delta": f"£{revenue / orders:,.0f} per order",
     "delta_color": "off"},
    {"label": "Customers", "value": f"{len(rfm):,}", "delta": f"{tx['IsGuest'].mean():.0%} guests",
     "delta_color": "off", "help": "Customers with a Customer ID. Guest checkouts cannot be segmented."},
    {"label": "Top 20% share", "value": f"{top20:.0%}", "delta": "of revenue",
     "delta_color": "off", "help": "Business question 4: share of revenue from the top 20% of customers."},
    {"label": "Reward pool", "value": f"{int(reward['Customers'].sum()):,}", "delta": "customers",
     "delta_color": "off", "help": "Champions + Loyal Customers: candidates for loyalty rewards."},
    {"label": "Win-back pool", "value": f"{int(winback['Customers'].sum()):,}", "delta": "customers",
     "delta_color": "off", "help": "Can't Lose Them + At Risk: candidates for win-back e-mails."},
])

# --- The answer in one picture -------------------------------------------------
left, right = st.columns([1.15, 1])
with left:
    ui.chart(
        charts.segment_dumbbell(summary, []),
        f"Champions + Loyal Customers are {reward['CustomerShare'].sum():.0%} of customers and "
        f"{reward['RevenueShare'].sum():.0%} of revenue - they get the loyalty rewards; "
        f"Can't Lose Them + At Risk ({winback['CustomerShare'].sum():.0%} of customers) get the "
        "win-back e-mails.",
        key="home_dumbbell",
    )
with right:
    st.markdown("#### Who gets which budget")
    ui.action_legend()
    budget_table = pd.DataFrame({
        "Action": ["Reward", "Win back", "Nurture", "Let go"],
        "Segments": ["Champions · Loyal", "Can't Lose Them · At Risk",
                     "Potential Loyalists · New · Need Attention", "Lost"],
    })
    by_action = summary.groupby("Action").agg(Customers=("Customers", "sum"),
                                              RevenueShare=("RevenueShare", "sum"))
    budget_table["Customers"] = budget_table["Action"].map(by_action["Customers"]).fillna(0).astype(int)
    budget_table["Revenue share"] = budget_table["Action"].map(by_action["RevenueShare"]).fillna(0)
    st.dataframe(budget_table, hide_index=True, width="stretch",
                 column_config={
                     "Segments": st.column_config.TextColumn(width="medium"),
                     "Revenue share": st.column_config.ProgressColumn(format="percent", min_value=0,
                                                                      max_value=1, width="small")})
    st.markdown("**Reward** = loyalty rewards and VIP perks · **Win back** = win-back e-mails with an "
                "offer · **Nurture** = cheap automated e-mails · **Let go** = no paid budget.")
    st.page_link("views/campaign.py", label="Plan the budget and draft the e-mails",
                 icon=":material/arrow_forward:")
    st.page_link("views/segments.py", label="Explore the segments", icon=":material/arrow_forward:")

# --- Recommendations -------------------------------------------------------------
st.subheader("Recommendations")
st.caption("Each one is tied to a number from the data and an estimated impact. Impact estimates use "
           "stated planning assumptions (e.g. '10% of contacted customers return'), not observed results.")

coh = state.cohort_result(f.start, f.end, f.countries, ())
month1 = coh["average"].get(1) if not coh["average"].empty else None
pairs = state.pairs_result(f.start, f.end, f.countries, ())
bundles = insights.bundle_opportunity(pairs, tx)
repeaters = rfm[rfm["Frequency"] >= 2]
repeat_yearly = float(repeaters["Monetary"].median() / years) if len(repeaters) else 0.0

recs = insights.build_recommendations(summary, years, top20, month1, monthly,
                                      state.data_end(), repeat_yearly, bundles)
for i, rec in enumerate(recs, start=1):
    with st.container(border=True):
        st.markdown(f"**{i}. {rec.title}**")
        a, b, c = st.columns(3)
        a.markdown(f":material/insights: **Finding**  \n{rec.finding}")
        b.markdown(f":material/task_alt: **Action**  \n{rec.action}")
        c.markdown(f":material/payments: **Estimated impact**  \n{rec.impact}")

st.subheader("Where each business question is answered")
st.dataframe(pd.DataFrame({
    "Question": [
        "Q1 How do monthly sales change through the year? (resample, peak season)",
        "Q2 Which countries and products bring the most revenue?",
        "Q3 RFM for each customer, scored 1-5 and assigned to a segment",
        "Q4 What share of revenue comes from the top 20% of customers?",
        "Q5 Cohort retention 1, 2 and 3 months after the first purchase",
        "Required method: K-means on scaled R, F, M (elbow) vs rule-based segments",
        "Stretch: product pairs bought together; LLM e-mail for a segment",
    ],
    "Page": ["Sales & seasonality", "Sales & seasonality", "Segment explorer", "Segment explorer",
             "Cohort retention", "K-means clustering", "Bought together · Budget planner & AI e-mail"],
}), hide_index=True, width="stretch")
