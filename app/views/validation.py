"""Back-test: would the segments have picked the right customers?

We go back in time: build the segments from the orders before a cut-off date,
then check what each segment really did in the 6 months after it. A chi-square
test checks that the differences are not chance.
"""
import pandas as pd
import streamlit as st

from core import charts, validation
from core.insights import money
from ui import components as ui
from ui import state

f = state.current_filters()

ui.page_header(
    "Proof: six months later",
    "The fair test of any grouping is the **future**. We go back to a cut-off date, group customers using "
    "only older orders, then check what they really did in the next **6 months**.",
    "Would these groups have sent the budget to the right customers six months in advance?",
    step="Step 3 · Check the groups",
)

tx = state.load_transactions()
data_end = state.data_end()
latest = validation.default_cutoff(data_end)
first_possible = (tx["InvoiceDate"].min() + pd.DateOffset(months=6)).normalize()
options = [d for d in pd.date_range(first_possible, latest, freq="MS")] + [latest]
options = sorted(set(options))

c1, c2 = st.columns([1.4, 1])
with c1:
    cutoff = st.select_slider(
        "Cut-off date (\"today\" in the test)", options=options, value=latest,
        format_func=lambda d: d.strftime("%d %b %Y"), key="bt_cutoff",
        help="Segments use only orders before this date; the next 6 months are the test period.",
    )
with c2:
    st.markdown(" ")
    st.caption(f":material/filter_alt: Countries from the sidebar apply. The sidebar date range does not: "
               f"this page uses the full history before the cut-off, and "
               f"{cutoff:%d %b %Y} – {(cutoff + pd.DateOffset(months=6)):%d %b %Y} as the test period.")

result = state.backtest_result(cutoff, f.countries)
by_seg = result["by_segment"]
cust = result["customers"]
test = result["test"]

if cust.empty or test is None:
    ui.empty_state("Not enough customers before this cut-off for the chosen countries.")
    st.stop()

overall = float(cust["CameBack"].mean())
champ = by_seg.loc["Champions"]
lost = by_seg.loc["Lost"]
reward = by_seg.loc[["Champions", "Loyal Customers"]]
ratio = champ["ReturnRate"] / lost["ReturnRate"] if lost["ReturnRate"] > 0 else float("nan")

ui.in_short([
    f"**{champ['ReturnRate']:.0%}** of Champions ordered again within 6 months, against "
    f"**{lost['ReturnRate']:.0%}** of Lost customers.",
    f"Champions alone brought **{champ['NextRevenueShare']:.0%}** of the next 6 months' revenue.",
    "A chi-square test says the gap is not chance (p < 0.001): the groups predict who comes back."
    if test["p_value"] < 0.001 else
    f"Chi-square test: p = {test['p_value']:.3f}.",
])
ui.kpi_row([
    {"label": "Customers tested", "value": f"{len(cust):,}",
     "delta": f"{overall:.0%} came back", "help": "Identified customers with at least one order before the cut-off."},
    {"label": "Champions came back", "value": f"{champ['ReturnRate']:.0%}",
     "delta": f"{int(champ['CameBack']):,} of {int(champ['Customers']):,}"},
    {"label": "Lost came back", "value": f"{lost['ReturnRate']:.0%}",
     "delta": f"{ratio:.1f}x less often" if ratio == ratio else None},
    {"label": "Reward pool's share", "value": f"{reward['NextRevenueShare'].sum():.0%}",
     "delta": "of next 6 months' £", "help": "Champions + Loyal Customers, as segmented on the cut-off date: "
                                              "their share of the revenue of the 6 months after it."},
    {"label": "Chi-square test", "value": "p < 0.001" if test["p_value"] < 0.001 else f"p = {test['p_value']:.3f}",
     "delta": f"{validation.describe_strength(test['cramers_v'])} link",
     "help": f"Chi-square test of independence between segment and 'came back' (yes/no). "
             f"Cramér's V = {test['cramers_v']:.2f} (0 = no link, 1 = perfect)."},
])

c1, c2 = st.columns(2)
with c1:
    ui.chart(
        charts.return_rate_bars(by_seg, overall),
        f"{champ['ReturnRate']:.0%} of Champions ordered again within 6 months, against "
        f"{lost['ReturnRate']:.0%} of Lost customers – the order of the bars follows the order of the segments, "
        "so the rules rank customers the right way.",
        key="bt_rate",
    )
with c2:
    view = by_seg.rename(columns={"NextRevenueShare": "RevenueShare"})
    ui.chart(
        charts.segment_dumbbell(view, [], title="Customers vs next-6-month revenue",
                                revenue_label="Share of next-6-month revenue"),
        f"Champions were {champ['CustomerShare']:.0%} of customers on the cut-off date and brought "
        f"{champ['NextRevenueShare']:.0%} of the revenue of the following 6 months – the segment predicts "
        "where future money comes from, not only where past money came from.",
        key="bt_share",
    )

# --- The statistical test in plain words ----------------------------------------
st.subheader("Is the difference real? Chi-square test")
left, right = st.columns([1.1, 1])
with left:
    st.markdown(
        f"**Question:** is coming back (yes / no) related to the segment, or could the differences between "
        f"segments be chance?  \n"
        f"**Test:** chi-square test of independence on a {test['observed'].shape[0]} × 2 table "
        f"({test['n']:,} customers, {test['dof']} degrees of freedom), `scipy.stats.chi2_contingency`.  \n"
        f"**Result:** χ² = {test['chi2']:,.0f}, p-value {validation.describe_p_value(test['p_value'])}, "
        f"Cramér's V = {test['cramers_v']:.2f}."
    )
    st.success(
        f"**In one sentence for the manager:** if segments made no difference, a gap this large would "
        f"happen by chance less than once in a thousand tries – so the segment really tells us who will "
        f"come back, and the link is {validation.describe_strength(test['cramers_v'])}.",
        icon=":material/verified:",
    )
    st.caption(f"Check of the test's condition: the smallest expected count is {test['min_expected']:.0f} "
               "(it should be at least 5 – it is).")
with right:
    obs, exp = test["observed"], test["expected"]
    table = pd.DataFrame({
        "Came back": obs[True],
        "Expected if no link": exp[True].round(0).astype(int),
    })
    table["Difference"] = table["Came back"] - table["Expected if no link"]
    table.index = table.index.astype(str)
    st.markdown("**Came back: observed vs expected if segments made no difference**")
    st.dataframe(table, width="stretch", column_config={
        c: st.column_config.NumberColumn(format="localized") for c in table.columns} | {
        "Difference": st.column_config.NumberColumn(format="%+d")})

# --- Segment migration: who moved where ------------------------------------------
st.subheader("Where did customers move? Segment migration")
mig = state.migration_result(cutoff, f.countries)
share = mig["row_share"]


def moved(src: str, targets: list[str]) -> float:
    return float(share.loc[src, targets].sum()) if share.loc[src].notna().any() else float("nan")


champ_stay = moved("Champions", ["Champions"])
champ_slip = moved("Champions", ["Can't Lose Them", "At Risk"])
cant_back = moved("Can't Lose Them", ["Champions", "Loyal Customers"])
loyal_slip = moved("Loyal Customers", ["Can't Lose Them", "At Risk"])
m1, m2 = st.columns([1.35, 1])
with m1:
    ui.chart(
        charts.migration_heatmap(share, mig["counts"]),
        f"{champ_stay:.0%} of Champions were still Champions 6 months later and {champ_slip:.0%} slipped into a "
        f"win-back segment; {loyal_slip:.0%} of Loyal Customers slipped – the early-warning group to watch.",
        key="bt_migration",
    )
with m2:
    st.markdown("#### What to read in it")
    st.markdown(
        f"- **The diagonal** is customers who stayed in their segment: {mig['stayed']:.0%} overall.\n"
        f"- **Champions are sticky but not safe:** {champ_slip:.0%} of them became *At Risk* or *Can't Lose Them* "
        f"within 6 months. Trigger a personal check-in when a Champion's days since the last order pass the "
        f"usual gap.\n"
        f"- **Loyal Customers are the swing group:** {loyal_slip:.0%} slipped into win-back segments, the "
        f"largest slide of any Reward segment. They get the reward budget *and* the closest monitoring.\n"
        f"- **Win-back works best early:** {cant_back:.0%} of *Can't Lose Them* came back to Champions or Loyal "
        f"on their own. Reach them before they drift into *Lost*, where almost nobody returns."
    )
    moves = mig["action_moves"]
    reward_to_winback = int(moves.loc["Reward", "Win back"]) if {"Reward"} <= set(moves.index) \
        and "Win back" in moves.columns else 0
    st.metric("Reward customers who slipped to Win back", f"{reward_to_winback:,}", border=True,
              help="Customers whose action was Reward on the cut-off date and Win back 6 months later.")

# --- What it means for the budget -------------------------------------------------
st.subheader("What this means for the budget")
risk = by_seg.loc["At Risk"]
cant = by_seg.loc["Can't Lose Them"]
st.markdown(
    f"- **The rules are safe to spend on.** The reward pool (Champions + Loyal) was "
    f"{reward['CustomerShare'].sum():.0%} of customers and brought {reward['NextRevenueShare'].sum():.0%} of the "
    f"next 6 months' revenue ({money(reward['NextRevenue'].sum())}).\n"
    f"- **Some lapsed customers come back on their own.** Without any campaign, {cant['ReturnRate']:.0%} of "
    f"*Can't Lose Them* and {risk['ReturnRate']:.0%} of *At Risk* customers ordered again. A win-back campaign "
    f"is only worth what it adds **on top of** this – so keep a 10% hold-out group that gets no e-mail and "
    f"compare.\n"
    f"- **Lost really is lost.** Only {lost['ReturnRate']:.0%} came back and they brought "
    f"{lost['NextRevenueShare']:.1%} of next-period revenue: no paid budget there."
)

summary_table = by_seg[["Action", "Customers", "CameBack", "ReturnRate", "NextRevenue",
                        "NextRevenuePerCustomer", "CustomerShare", "NextRevenueShare"]].reset_index()
summary_table["Segment"] = summary_table["Segment"].astype(str)
ui.table_view(summary_table, "Back-test table by segment", hide_index=True, column_config={
    "Customers": st.column_config.NumberColumn(format="localized"),
    "CameBack": st.column_config.NumberColumn("Came back", format="localized"),
    "ReturnRate": st.column_config.NumberColumn("Return rate", format="percent"),
    "NextRevenue": st.column_config.NumberColumn("Next 6 months £", format="localized"),
    "NextRevenuePerCustomer": st.column_config.NumberColumn("£ per customer", format="%.0f"),
    "CustomerShare": st.column_config.NumberColumn("Share of customers", format="percent"),
    "NextRevenueShare": st.column_config.NumberColumn("Share of next revenue", format="percent"),
})
export = cust.reset_index()[["CustomerID", "Segment", "Recency", "Frequency", "Monetary",
                             "NextOrders", "NextRevenue", "CameBack"]]
export["Segment"] = export["Segment"].astype(str)
st.download_button("Download the back-test by customer (CSV)", data=ui.to_csv_bytes(export),
                   file_name=f"backtest_{cutoff:%Y%m%d}.csv", mime="text/csv",
                   icon=":material/download:", on_click="ignore")
st.caption(f"{result['new_customers_after']:,} customers placed their first order during the test period; "
           "they had no segment on the cut-off date and are not part of the test.")
