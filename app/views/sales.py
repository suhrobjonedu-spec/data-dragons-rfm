"""Sales & seasonality - business questions 1 and 2."""
import pandas as pd
import streamlit as st

from core import charts, insights
from core.insights import nice_name
from core.config import HOME_COUNTRY
from ui import components as ui
from ui import state

f = state.current_filters()

ui.page_header(
    "Sales & seasons",
    "When do customers buy, and where does the money come from? Use this page to **time the campaigns** "
    "and plan stock.",
    "Q1 monthly sales and the peak season · Q2 top countries and products",
    step="Step 2 · Sales patterns",
)
include_guests = st.toggle("Include guest checkouts (orders without a Customer ID)", value=True,
                           help="Guest orders are real sales, so they count in sales totals. "
                                "They are left out only of the customer analysis.")
tx = state.filtered_transactions(f, include_guests=include_guests)
ui.filter_note(f.label + ("" if include_guests else " · identified customers only"))
if tx.empty:
    ui.empty_state("No sales for these filters.")
    st.stop()

end = state.data_end()
monthly_s = state.monthly_revenue(tx)
monthly = monthly_s.to_frame("Revenue")
monthly["Rolling3"] = monthly["Revenue"].rolling(3, min_periods=3).mean()
partial = [m for m in monthly.index if insights.is_partial_month(m, min(f.end, end))]
revenue = tx["Revenue"].sum()
orders = tx["Invoice"].nunique()
season = insights.peak_season(monthly_s, min(f.end, end)) if len(monthly_s) >= 3 else None
complete = monthly.drop(index=partial, errors="ignore")
peak_m = complete["Revenue"].idxmax() if not complete.empty else monthly["Revenue"].idxmax()

_uk = tx.loc[tx["Country"] == HOME_COUNTRY, "Revenue"].sum() / revenue if revenue else 0
ui.in_short([
    (f"Sales peak every **{season['peak_month_name']}**, about {season['peak_vs_avg']:.1f}× an average month; "
     f"September–November bring **{season['sep_nov_share']:.0%}** of the year's revenue.") if season else "",
    f"The UK brings **{_uk:.0%}** of revenue; abroad, most money comes from nearby EU markets.",
    "So: send the loyalty and win-back campaigns in **late August–September**, before wholesalers order "
    "their Christmas stock.",
])
ui.kpi_row([
    {"label": "Revenue", "value": ui.fmt_money(revenue), "chart": monthly_s.tolist()},
    {"label": "Orders", "value": f"{orders:,}"},
    {"label": "Average order value", "value": f"£{revenue / orders:,.0f}"},
    {"label": "Best month", "value": f"{peak_m:%b %Y}",
     "delta": ui.fmt_money(monthly.loc[peak_m, "Revenue"]), "delta_color": "off"},
    {"label": "Sep–Nov share", "value": f"{season['sep_nov_share']:.0%}" if season else "–",
     "help": "Share of revenue (complete months) earned in September, October and November."},
])

c1, c2 = st.columns(2)
with c1:
    trend_text = (f"Revenue peaks in {peak_m:%B %Y} ({ui.fmt_money(monthly.loc[peak_m, 'Revenue'])}); "
                  "the 3-month average rises every autumn as wholesalers stock up for Christmas.")
    if partial:
        trend_text += " Light bars are partial months (the data stops on 9 Dec 2011)."
    ui.chart(charts.monthly_revenue(monthly, partial), trend_text, key="monthly")
with c2:
    if season:
        s_text = (f"Both years follow the same pattern: quiet January-February, then a climb to a "
                  f"{season['peak_month_name']} peak about {season['peak_vs_avg']:.1f}x an average month.")
    else:
        s_text = "Choose a longer date range to compare years."
    ui.chart(charts.seasonality_by_year(monthly_s, partial), s_text, key="season")

# --- Countries ---------------------------------------------------------------------
country = (tx.groupby("Country", observed=True)
           .agg(Revenue=("Revenue", "sum"), Customers=("CustomerID", "nunique"), Orders=("Invoice", "nunique"))
           .sort_values("Revenue", ascending=False).reset_index())
country["Country"] = country["Country"].astype(str)
country["Share"] = country["Revenue"] / country["Revenue"].sum()

uk_share = country.loc[country["Country"] == HOME_COUNTRY, "Share"].sum()
ui.chart(charts.country_map(country),
         f"The UK brings {uk_share:.0%} of revenue; outside the UK the money comes mostly from "
         "nearby EU markets (Ireland, the Netherlands, Germany, France) and Australia.",
         key="map")

c3, c4 = st.columns(2)
with c3:
    exclude_uk = st.toggle("Hide the UK (to compare other countries)", value=True, key="hide_uk")
    shown = country[country["Country"] != HOME_COUNTRY] if exclude_uk else country
    top_c = shown.head(10)
    if top_c.empty:
        ui.empty_state("Only the UK is in the current filter.")
    else:
        lead = top_c.iloc[0]
        ui.chart(charts.horizontal_bars(top_c["Country"], top_c["Revenue"],
                                        "Top 10 countries by revenue" + (" (excluding UK)" if exclude_uk else ""),
                                        "Revenue (£)"),
                 f"{lead['Country']} is the biggest market shown ({ui.fmt_money(lead['Revenue'])}, "
                 f"{lead['Share']:.1%} of all revenue, {int(lead['Customers']):,} customers).",
                 key="countries")

# --- Products & timing --------------------------------------------------------------
with c4:
    st.space("small")
    products = (tx.groupby("Description", observed=True)["Revenue"].sum()
                .sort_values(ascending=False).head(10))
    top10_share = products.sum() / revenue
    ui.chart(charts.horizontal_bars([nice_name(p)[:38] for p in products.index], products.values,
                                    "Top 10 products by revenue", "Revenue (£)"),
             f"The top 10 of {tx['StockCode'].nunique():,} products bring only {top10_share:.0%} of revenue – "
             "a long-tail catalogue, so segments matter more than single hero products.",
             key="products")

orders_t = tx.drop_duplicates("Invoice")[["InvoiceDate"]]
days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
grid = (orders_t.assign(Day=orders_t["InvoiceDate"].dt.day_name(), Hour=orders_t["InvoiceDate"].dt.hour)
        .pivot_table(index="Day", columns="Hour", values="InvoiceDate", aggfunc="count", fill_value=0)
        .reindex(days).fillna(0).astype(int))
busiest = grid.stack().idxmax()
sat = int(grid.loc["Saturday"].sum()) if "Saturday" in grid.index else 0
ui.chart(charts.weekday_hour_heatmap(grid),
         f"Orders cluster on weekday mornings to early afternoon (busiest: {busiest[0]} around "
         f"{busiest[1]:02d}:00); there are almost no Saturday orders ({sat:,}) – schedule e-mails "
         "for Tuesday-Thursday mornings.",
         key="weekday")

ui.table_view(country.assign(Revenue=country["Revenue"].round(0).astype(int)).rename(columns={"Share": "Revenue share"}), "Revenue by country (table)",
              hide_index=True,
              column_config={"Revenue": st.column_config.NumberColumn("Revenue (£)", format="localized"),
                             "Revenue share": st.column_config.NumberColumn(format="percent")})
st.download_button("Download the filtered order lines (CSV)",
                   data=lambda: tx.to_csv(index=False).encode("utf-8"),
                   file_name="sales_filtered.csv", mime="text/csv", icon=":material/download:",
                   on_click="ignore")

ui.how_calculated(
    "- **Monthly revenue:** order lines are summed per calendar month with `resample('MS')` and smoothed "
    "with a 3-month rolling average (`rolling(3)`).\n"
    "- **Partial months:** the data ends on 9 Dec 2011, so December 2011 is drawn lighter and left out of the "
    "seasonality comparison.\n"
    "- **Map:** colour uses a log scale because the UK alone is about 85% of revenue.\n"
    "- **When customers order:** number of orders by weekday and hour of the order time."
)
