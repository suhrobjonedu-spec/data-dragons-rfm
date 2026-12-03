"""Overview: the client's question, the answer in four groups, why we trust it, and what to do."""
import streamlit as st

from core import charts, insights, validation
from core.config import ACTION_BUDGET, ACTION_COLOR, ACTION_TODO, ACTIONS, SEGMENT_ACTION, SEGMENTS
from core.rfm import segment_summary, top_share_of_revenue
from ui import components as ui
from ui import state

f = state.current_filters()
tx = state.filtered_transactions(f)
rfm = state.rfm_table(f)

if tx.empty or rfm.empty:
    ui.page_header("Know your best customers", "No data for these filters.")
    ui.empty_state("No data for these filters. Widen the date range or choose another market.")
    st.stop()

summary = segment_summary(rfm)
monthly = state.monthly_revenue(tx)
years = insights.years_between(f.start, min(f.end, state.data_end()))
revenue = tx["Revenue"].sum()
top20 = top_share_of_revenue(rfm["Monetary"], 0.2)
cutoff = validation.default_cutoff(state.data_end())
bt = state.backtest_result(cutoff, f.countries)["by_segment"]

# --- Hero ---------------------------------------------------------------------------
st.markdown(
    f"""<div class="dd-hero">
<div class="dd-eyebrow">Team 3 · Data Dragons · Customer Segment Explorer</div>
<div class="dd-hero-title">Know your best customers</div>
<div class="dd-hero-lead">A UK online gift wholesaler has <b>one budget</b> for loyalty rewards and win-back
e-mails. We scored all {len(rfm):,} customers on how recently, how often and how much they buy, put them
into four action groups, and tested the groups on what customers did next. Here is who deserves which.</div>
<div class="dd-hero-meta"><span>{f.label}</span><span>{len(tx):,} order lines</span><span>{len(rfm):,} customers</span>
<span>Change the period or market in the sidebar</span></div>
</div>""",
    unsafe_allow_html=True,
)

# --- The answer: four groups, four actions ------------------------------------------
by_action = summary.groupby("Action")[["Customers", "CustomerShare", "RevenueShare"]].sum().reindex(ACTIONS).fillna(0)
segments_of = {a: [s for s in SEGMENTS if SEGMENT_ACTION[s] == a] for a in ACTIONS}
CARD_ORDER = ["Reward", "Win back", "Nurture", "Let go"]          # in order of budget priority

ui.section("The answer: four groups, four actions",
           "Every customer belongs to exactly one group. The colour of a group is the same on every page.")
# One column per group: the card and, right under it, the button that opens that group
for col, action in zip(st.columns(4, gap="small"), CARD_ORDER):
    row = by_action.loc[action]
    with col:
        st.markdown(
            f"""<div class="dd-card" style="--c:{ACTION_COLOR[action]}">
<div class="dd-card-head"><div class="dd-card-budget">{ACTION_BUDGET[action]}</div></div>
<div class="dd-card-name">{action}</div>
<div class="dd-card-big">{int(row['Customers']):,}</div>
<div class="dd-card-small">customers ({row['CustomerShare']:.0%} of all)</div>
<div class="dd-card-bar"><div style="width:{row['RevenueShare'] * 100:.1f}%"></div></div>
<div class="dd-card-small"><b>{row['RevenueShare']:.0%} of revenue</b> · {', '.join(segments_of[action])}</div>
<div class="dd-card-do">{ACTION_TODO[action]}</div>
</div>""", unsafe_allow_html=True)
        if st.button(f"See the {action} customers", key=f"home_go_{action}", width="stretch",
                     icon=":material/arrow_forward:", type="tertiary"):
            st.session_state["seg_pick"] = segments_of[action]
            st.switch_page("views/segments.py")

# --- Why this split, and how we know it is right ------------------------------------
reward_rev = by_action.loc["Reward", "RevenueShare"]
reward_cust = by_action.loc["Reward", "CustomerShare"]
ui.section("At a glance")
proof = (f"{bt.loc['Champions', 'ReturnRate']:.0%}" if not bt.empty and bt.loc["Champions", "Customers"] > 0 else "–")
ui.kpi_row([
    {"label": "Revenue", "value": ui.fmt_money(revenue), "chart": monthly.tolist(), "chart_type": "bar",
     "help": "All valid sales in the filters, including guest checkouts. Bars = monthly revenue."},
    {"label": "Top 20% of customers", "value": f"{top20:.0%}", "delta": "of revenue", "icon": ":material/star:",
     "help": "Share of revenue from the 20% of customers who spend the most."},
    {"label": "Reward group", "value": f"{reward_rev:.0%}", "icon": ":material/workspace_premium:",
     "delta": f"of revenue from {reward_cust:.0%} of customers"},
    {"label": "Champions came back", "value": proof, "icon": ":material/verified:",
     "delta": "within 6 months (back-test)", "help": "Share of Champions (grouped on the cut-off date) who ordered "
                                                    "again in the next 6 months. See Proof: 6 months later."},
])
left, right = st.columns([1.15, 1], gap="large")
with left:
    ui.section("Why the budget follows this split")
    ui.chart(charts.action_split(summary),
             f"The Reward group is {reward_cust:.0%} of customers but {reward_rev:.0%} of revenue, while Let go is "
             f"{by_action.loc['Let go', 'CustomerShare']:.0%} of customers and "
             f"{by_action.loc['Let go', 'RevenueShare']:.0%} of revenue – the budget should follow the revenue.",
             key="home_split")
with right:
    ui.section("How we know the groups are right")
    steps = [
        ("Score every customer",
         "Three numbers per customer – <b>days since the last order, number of orders, total spend</b> – "
         "each scored 1 to 5, then 8 segments and 4 action groups.", "views/segments.py", "The groups"),
    ]
    elbow = state.elbow_result(f.start, f.end, f.countries)
    km = state.cluster_result(f.start, f.end, f.countries, elbow["recommended"])
    steps.append(
        ("Let an algorithm check it",
         f"K-means, which knows nothing about our rules, finds <b>{km['k']} groups</b>; "
         f"<b>{km['comparison']['agreement']:.0%}</b> of customers get the same action from both.",
         "views/clusters.py", "K-means check"))
    if not bt.empty and bt.loc["Champions", "Customers"] > 0:
        steps.append(
            ("Test it on the future",
             f"Grouped on {cutoff:%d %b %Y} using only older orders: <b>{bt.loc['Champions', 'ReturnRate']:.0%}</b> "
             f"of Champions ordered again within 6 months, against <b>{bt.loc['Lost', 'ReturnRate']:.0%}</b> of Lost "
             "(chi-square test: not chance).", "views/validation.py", "6-month proof"))
    html = "".join(
        f"<div class='dd-step'><div class='dd-step-n'>{i}</div><div><div class='dd-step-t'>{t}</div>"
        f"<div class='dd-step-d'>{d}</div></div></div>" for i, (t, d, _, _) in enumerate(steps, start=1))
    st.markdown(f"<div class='dd-steps'>{html}</div>", unsafe_allow_html=True)
    for col, (_, _, page, label) in zip(st.columns(len(steps)), steps):
        col.page_link(page, label=label, icon=":material/arrow_forward:")

# --- What to do -----------------------------------------------------------------------
coh = state.cohort_result(f.start, f.end, f.countries, ())
month1 = coh["average"].get(1) if not coh["average"].empty else None
pairs = state.pairs_result(f.start, f.end, f.countries, ())
bundles = insights.bundle_opportunity(pairs, tx)
repeaters = rfm[rfm["Frequency"] >= 2]
repeat_yearly = float(repeaters["Monetary"].median() / years) if len(repeaters) else 0.0
lapsed = bt.loc[["Can't Lose Them", "At Risk"]] if not bt.empty else None
natural = float(lapsed["CameBack"].sum() / lapsed["Customers"].sum()) \
    if lapsed is not None and lapsed["Customers"].sum() else None
recs = insights.build_recommendations(summary, years, top20, month1, monthly,
                                      state.data_end(), repeat_yearly, bundles, natural)

if recs:
    total = sum(r.impact_value for r in recs)
    low, high = sum(r.low for r in recs), sum(r.high for r in recs)
    ui.section(f"What to do: {len(recs)} recommendations worth about {ui.fmt_money(total)} a year",
               f"Between {ui.fmt_money(low)} and {ui.fmt_money(high)} depending on the assumptions. "
               "Click a recommendation for the finding, the action and the estimate.")
    c1, c2 = st.columns([1, 1.15], gap="large")
    with c1:
        ui.chart(charts.impact_range_chart(recs),
                 f"The biggest lever is {max(recs, key=lambda r: r.impact_value).short.lower()}; every estimate "
                 "rests on a stated assumption, so test it with a hold-out group first.",
                 key="home_impact")
    with c2:
        for i, rec in enumerate(recs, start=1):
            with st.expander(f"**{i} · {rec.short}** · ≈ {ui.fmt_money(rec.impact_value)} a year", expanded=i == 1):
                st.markdown(f"**{rec.title}.**\n\n"
                            f":material/insights: **Finding.** {rec.finding}\n\n"
                            f":material/task_alt: **Action.** {rec.action}\n\n"
                            f":material/payments: **Estimated impact.** {rec.impact}")
        st.page_link("views/campaign.py", label="Plan the budget and download the campaign lists",
                     icon=":material/arrow_forward:")
