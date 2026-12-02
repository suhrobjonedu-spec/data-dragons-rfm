"""Bought together - market basket analysis (stretch goal)."""
import pandas as pd
import streamlit as st

from core import charts, insights
from core.insights import nice_name
from core.basket import cross_sell_opportunity
from core.config import SEGMENTS
from ui import components as ui
from ui import state

f = state.current_filters()

ui.page_header(
    "Product bundles",
    "Which products end up in the **same order** much more often than chance? These pairs are ready-made "
    "bundles and ideas for every campaign e-mail.",
    "Stretch goal: product pairs that are often bought together",
    step="Step 4 · Take action",
)
ui.filter_note(f.label)

c1, c2 = st.columns([1.3, 1])
segs = c1.multiselect("Only orders from these segments (optional)", SEGMENTS, key="bk_segs",
                      placeholder="All customers (incl. guest checkouts)")
metric = c2.segmented_control("Rank pairs by", ["Lift", "Together", "ConfidenceAtoB"], default="Lift",
                              key="bk_metric", required=True,
                              format_func={"Lift": "Lift", "Together": "Orders together",
                                           "ConfidenceAtoB": "Confidence"}.get) or "Lift"

pairs = state.pairs_result(f.start, f.end, f.countries, tuple(sorted(segs)))
if pairs.empty:
    ui.empty_state("Not enough orders to find reliable pairs. Widen the filters.")
    st.stop()

min_n = st.slider("Minimum orders containing both products", int(pairs["Together"].min()),
                  int(min(pairs["Together"].max(), 500)), int(max(pairs["Together"].min(), 50)), step=10,
                  key="bk_min", help="Higher = more reliable pairs, fewer of them.")
shown = pairs[pairs["Together"] >= min_n].sort_values(metric, ascending=False)
if shown.empty:
    ui.empty_state("No pairs reach this minimum. Lower the slider.")
    st.stop()

top = shown.iloc[0]
ui.in_short([
    f"**{int((shown['Lift'] >= 3).sum()):,}** product pairs are bought together at least **3× more often than "
    f"chance** (each in {min_n}+ orders).",
    f"Example: **{nice_name(top['ProductA'])}** + **{nice_name(top['ProductB'])}** – "
    f"{top['ConfidenceAtoB']:.0%} of orders with the first also contain the second.",
    "So: show *often bought together* in the shop and in every campaign e-mail.",
])
ui.how_calculated(
    "For two products A and B, over all orders (invoices):\n\n"
    "- **Support** = share of all orders that contain both A and B.\n"
    "- **Confidence A→B** = share of orders with A that also contain B.\n"
    "- **Lift** = how many times more often A and B appear together than if they were unrelated "
    "(1 = no link, 20 = twenty times more often).\n\n"
    "Pairs are counted among the 400 most-ordered products with a sparse order × product matrix."
)
ui.kpi_row([
    {"label": "Orders analysed", "value": f"{pairs.attrs.get('n_invoices', 0):,}"},
    {"label": "Pairs found", "value": f"{len(shown):,}", "help": "Among the 400 most-ordered products."},
    {"label": "Strongest lift", "value": f"{shown['Lift'].max():.1f}x"},
    {"label": "Highest confidence", "value": f"{shown['ConfidenceAtoB'].max():.0%}"},
])

ui.chart(charts.pairs_chart(shown, metric=metric, n=12),
         f"'{nice_name(top['ProductA'])}' and '{nice_name(top['ProductB'])}' appear together in "
         f"{int(top['Together']):,} orders; {top['ConfidenceAtoB']:.0%} of orders with the first also "
         f"contain the second ({top['Lift']:.1f}x chance) – matching designs and sets sell together.",
         key="pairs")

st.subheader("Look up a product")
tx = state.filtered_transactions(f)
names = pd.concat([shown["ProductA"], shown["ProductB"]]).astype(str).value_counts().index.tolist()
product = st.selectbox("Product", names, key="bk_product", format_func=nice_name)
as_a = shown[shown["ProductA"] == product].rename(columns={"ProductB": "Bought with", "ConfidenceAtoB": "Confidence"})
as_b = shown[shown["ProductB"] == product].rename(columns={"ProductA": "Bought with", "ConfidenceBtoA": "Confidence"})
companions = (pd.concat([as_a[["Bought with", "Together", "Confidence", "Lift", "CodeA", "CodeB"]],
                         as_b[["Bought with", "Together", "Confidence", "Lift", "CodeA", "CodeB"]]])
              .sort_values("Confidence", ascending=False).head(10))
companions["Bought with"] = companions["Bought with"].map(nice_name)
cc1, cc2 = st.columns([1.4, 1])
with cc1:
    st.dataframe(companions[["Bought with", "Together", "Confidence", "Lift"]], hide_index=True, width="stretch",
                 column_config={"Confidence": st.column_config.ProgressColumn(
                                    f"Share of '{nice_name(product)[:25]}' orders", format="percent",
                                    min_value=0, max_value=1),
                                "Together": st.column_config.NumberColumn("Orders together"),
                                "Lift": st.column_config.NumberColumn(format="%.1fx")})
with cc2:
    if not companions.empty:
        best = shown[(shown["ProductA"] == product) | (shown["ProductB"] == product)] \
            .sort_values("Together", ascending=False).iloc[0]
        # orient the pair so that A = the looked-up product
        if best["ProductA"] != product:
            best = best.copy()
            best["CodeA"], best["CodeB"] = best["CodeB"], best["CodeA"]
            best["InvoicesA"], best["InvoicesB"] = best["InvoicesB"], best["InvoicesA"]
            best["ProductA"], best["ProductB"] = best["ProductB"], best["ProductA"]
        uptake = st.slider("If this share of orders with only the first product add the second", 1, 20,
                           int(insights.ASSUMED_CROSS_SELL_UPTAKE * 100), format="%d%%", key="bk_uptake") / 100
        opp = cross_sell_opportunity(best, tx, uptake)
        st.metric("Extra revenue from one bundle", ui.fmt_money(opp["extra_revenue"]), border=True,
                  help=f"{opp['invoices_a_only']:,} orders had '{nice_name(best['ProductA'])}' without "
                       f"'{nice_name(best['ProductB'])}'; average line value of the second product "
                       f"£{opp['avg_b_line']:,.2f}.")
        st.caption(f"Bundle: {nice_name(best['ProductA'])} + {nice_name(best['ProductB'])}")

ui.table_view(shown[["ProductA", "ProductB", "Together", "Support", "ConfidenceAtoB", "ConfidenceBtoA", "Lift"]]
              .head(200), "All pairs (top 200)", hide_index=True,
              column_config={"Support": st.column_config.NumberColumn(format="percent"),
                             "ConfidenceAtoB": st.column_config.NumberColumn("Confidence A→B", format="percent"),
                             "ConfidenceBtoA": st.column_config.NumberColumn("Confidence B→A", format="percent"),
                             "Lift": st.column_config.NumberColumn(format="%.1f")})
st.download_button("Download the pairs (CSV)", data=ui.to_csv_bytes(shown), file_name="product_pairs.csv",
                   mime="text/csv", icon=":material/download:", on_click="ignore")
