"""Plotly chart builders. Every function returns a ready-to-show figure.

Design rules used everywhere (see README "Design notes"):
- one y-axis per chart (never two scales on one plot);
- colour follows the entity: a segment keeps its action colour on every chart;
- sequential data (heatmaps, maps) uses one blue ramp, light = low, dark = high;
- thin marks, hairline grid, value labels only where they carry the message.
"""
from __future__ import annotations

import string

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

from .config import (ACTION_COLOR, ACTIONS, AXIS, BLUE_RAMP, CARD, DIMMED, GRID, HIGHLIGHT, INK,
                     INK_2, MUTED, SEGMENT_ACTION, SEGMENT_COLOR, SEGMENTS, SERIES)

FONT = 'Inter, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
HEADING_FONT = 'Fraunces, Georgia, "Times New Roman", serif'
BLUE_SCALE = [[i / (len(BLUE_RAMP) - 1), c] for i, c in enumerate(BLUE_RAMP)]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

COUNTRY_ISO3 = {
    "Australia": "AUS", "Austria": "AUT", "Bahrain": "BHR", "Belgium": "BEL", "Bermuda": "BMU",
    "Brazil": "BRA", "Canada": "CAN", "Cyprus": "CYP", "Czech Republic": "CZE", "Denmark": "DNK",
    "Finland": "FIN", "France": "FRA", "Germany": "DEU", "Greece": "GRC", "Hong Kong": "HKG",
    "Iceland": "ISL", "Ireland": "IRL", "Israel": "ISR", "Italy": "ITA", "Japan": "JPN",
    "Lebanon": "LBN", "Lithuania": "LTU", "Malta": "MLT", "Netherlands": "NLD", "Nigeria": "NGA",
    "Norway": "NOR", "Poland": "POL", "Portugal": "PRT", "Saudi Arabia": "SAU", "Singapore": "SGP",
    "South Africa": "ZAF", "South Korea": "KOR", "Spain": "ESP", "Sweden": "SWE",
    "Switzerland": "CHE", "Thailand": "THA", "United Arab Emirates": "ARE",
    "United Kingdom": "GBR", "United States": "USA",
}  # Channel Islands, European Community, Unspecified and West Indies have no single map code


def _register_template() -> None:
    axis = dict(
        showline=True, linecolor=AXIS, linewidth=1, ticks="outside", tickcolor=AXIS, ticklen=4,
        tickfont=dict(color=INK_2, size=12), title=dict(font=dict(color=INK_2, size=12), standoff=10),
        gridcolor=GRID, gridwidth=1, zeroline=False, automargin=True,
    )
    pio.templates["dragons"] = go.layout.Template(layout=go.Layout(
        font=dict(family=FONT, size=13, color=INK),
        title=dict(font=dict(size=18, color=INK, family=HEADING_FONT, weight=600), x=0.005, xanchor="left",
                   y=0.98, yanchor="top"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=SERIES,
        xaxis=dict(axis, showgrid=False),
        yaxis=dict(axis, showgrid=True, showline=False, ticks=""),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0,
                    font=dict(color=INK_2, size=12), title=dict(text="")),
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(color=INK, family=FONT, size=12)),
        margin=dict(l=8, r=16, t=72, b=8),
        barcornerradius=4,
        bargap=0.35,
        colorscale=dict(sequential=BLUE_SCALE),
        hovermode="closest",
    ))


_register_template()
TEMPLATE = "dragons"


def _base(fig: go.Figure, title: str, height: int = 380, legend: bool = True) -> go.Figure:
    fig.update_layout(template=TEMPLATE, title=dict(text=title), height=height, showlegend=legend)
    return fig


def compact_money(x: float) -> str:
    x = float(x)
    if abs(x) >= 1e6:
        return f"£{x / 1e6:.2f}M"
    if abs(x) >= 1e3:
        return f"£{x / 1e3:.0f}K"
    return f"£{x:,.0f}"


# ---------------------------------------------------------------------------
# Sales overview
# ---------------------------------------------------------------------------
def monthly_revenue(monthly: pd.DataFrame, partial: list[pd.Timestamp]) -> go.Figure:
    """Columns = monthly revenue (resample 'MS'), line = 3-month rolling average."""
    colors = [BLUE_RAMP[2] if m in partial else HIGHLIGHT for m in monthly.index]
    fig = go.Figure()
    fig.add_bar(x=monthly.index, y=monthly["Revenue"], name="Monthly revenue", marker_color=colors,
                hovertemplate="%{x|%b %Y}<br>Revenue £%{y:,.0f}<extra></extra>")
    fig.add_scatter(x=monthly.index, y=monthly["Rolling3"], name="3-month average",
                    mode="lines", line=dict(color=SERIES[1], width=2),
                    hovertemplate="%{x|%b %Y}<br>3-month average £%{y:,.0f}<extra></extra>")
    if len(monthly):
        peak = monthly["Revenue"].idxmax()
        fig.add_annotation(x=peak, y=monthly.loc[peak, "Revenue"], text=f"Peak {peak:%b %Y}",
                           showarrow=False, yshift=12, font=dict(size=12, color=INK_2))
    if any(m in monthly.index for m in partial):
        # legend-only entry that explains the light bars (no text on top of the bars)
        fig.add_bar(x=[None], y=[None], name="Partial month",
                    marker_color=BLUE_RAMP[2], hoverinfo="skip")
    fig.update_yaxes(title_text="Revenue (£)", tickprefix="£", tickformat="~s")
    fig.update_xaxes(title_text="Month", dtick="M3", tickformat="%b<br>%Y", tickangle=0)
    return _base(fig, "Monthly revenue with 3-month rolling average")


def seasonality_by_year(monthly: pd.Series, partial: list[pd.Timestamp]) -> go.Figure:
    """Same calendar month, one line per year - shows the repeating autumn peak."""
    df = monthly.drop(index=[m for m in partial if m in monthly.index]).to_frame("Revenue")
    df["Year"] = df.index.year
    df["Month"] = df.index.month
    fig = go.Figure()
    year_colors = {2009: SERIES[2], 2010: SERIES[0], 2011: SERIES[1]}
    for year, part in df.groupby("Year"):
        fig.add_scatter(x=[MONTHS[m - 1] for m in part["Month"]], y=part["Revenue"], name=str(year),
                        mode="lines+markers", line=dict(width=2, color=year_colors.get(year, SERIES[3])),
                        marker=dict(size=8, line=dict(width=2, color="white")),
                        hovertemplate=f"{year} " + "%{x}<br>£%{y:,.0f}<extra></extra>")
    fig.update_xaxes(title_text="Calendar month", categoryorder="array", categoryarray=MONTHS)
    fig.update_yaxes(title_text="Revenue (£)", tickprefix="£", tickformat="~s")
    return _base(fig, "Seasonality: revenue by calendar month and year")


def horizontal_bars(labels: list[str], values: list[float], title: str, x_title: str,
                    money: bool = True, height: int | None = None,
                    highlight: list[bool] | None = None) -> go.Figure:
    """Ranked horizontal bars, one colour, value at the bar tip."""
    labels = list(labels)[::-1]
    values = list(values)[::-1]
    colors = HIGHLIGHT
    if highlight is not None:
        colors = [HIGHLIGHT if h else BLUE_RAMP[2] for h in list(highlight)[::-1]]
    text = [compact_money(v) if money else f"{v:,.0f}" for v in values]
    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation="h", marker_color=colors, text=text,
        textposition="outside", cliponaxis=False, textfont=dict(color=INK_2, size=12),
        hovertemplate="%{y}<br>" + ("£%{x:,.0f}" if money else "%{x:,.0f}") + "<extra></extra>",
    ))
    fig.update_xaxes(title_text=x_title, tickprefix="£" if money else "", tickformat="~s",
                     showgrid=True, range=[0, max(values) * 1.18 if values else 1])
    fig.update_yaxes(showgrid=False, ticks="", tickfont=dict(color=INK, size=12))
    return _base(fig, title, height=height or max(300, 34 * len(labels) + 110), legend=False)


def country_map(country: pd.DataFrame) -> go.Figure:
    """Choropleth of revenue by country. Colour uses a log scale because the UK
    alone is about 85% of revenue - on a linear scale every other country looks the same."""
    df = country.copy()
    df["iso3"] = df["Country"].map(COUNTRY_ISO3)
    df = df.dropna(subset=["iso3"])
    df = df[df["Revenue"] > 0]
    z = np.log10(df["Revenue"])
    ticks = [v for v in [1e3, 1e4, 1e5, 1e6, 1e7] if z.min() - 0.5 <= np.log10(v) <= z.max() + 0.5]
    fig = go.Figure(go.Choropleth(
        locations=df["iso3"], z=z, colorscale=BLUE_SCALE, marker_line_color="white",
        marker_line_width=0.6,
        customdata=np.stack([df["Country"], df["Revenue"], df["Customers"], df["Share"]], axis=1),
        hovertemplate=("%{customdata[0]}<br>Revenue £%{customdata[1]:,.0f}<br>"
                       "Customers %{customdata[2]:,}<br>Share %{customdata[3]:.1%}<extra></extra>"),
        colorbar=dict(title=dict(text="Revenue", font=dict(color=INK_2, size=12)),
                      tickvals=[np.log10(t) for t in ticks], ticktext=[compact_money(t) for t in ticks],
                      thickness=10, len=0.75, outlinewidth=0, tickfont=dict(color=INK_2, size=11)),
    ))
    fig.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False,
                    showcountries=True, countrycolor="white", landcolor="#E9E3D6", bgcolor="rgba(0,0,0,0)",
                    lataxis_range=[-45, 72], lonaxis_range=[-130, 160])
    fig.update_layout(margin=dict(l=0, r=0, t=56, b=0))
    return _base(fig, "Where the revenue comes from (colour on a log scale)", height=480, legend=False)


def weekday_hour_heatmap(counts: pd.DataFrame) -> go.Figure:
    """Number of orders by weekday (rows) and hour of day (columns)."""
    fig = go.Figure(go.Heatmap(
        z=counts.to_numpy(), x=[f"{h:02d}:00" for h in counts.columns], y=list(counts.index),
        colorscale=BLUE_SCALE, xgap=2, ygap=2,
        colorbar=dict(title=dict(text="Orders", font=dict(color=INK_2, size=12)), thickness=10,
                      outlinewidth=0, tickfont=dict(color=INK_2, size=11)),
        hovertemplate="%{y} %{x}<br>%{z:,} orders<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", title_text="Day of week")
    fig.update_xaxes(showgrid=False, title_text="Hour of day (order time)", showline=False)
    return _base(fig, "When customers place orders", height=330, legend=False)


# ---------------------------------------------------------------------------
# Segments
# ---------------------------------------------------------------------------
def segment_dumbbell(summary: pd.DataFrame, selected: list[str],
                     title: str = "Segment comparison: customers vs revenue",
                     revenue_label: str = "Share of revenue") -> go.Figure:
    """Share of customers vs share of revenue for every segment."""
    s = summary.reindex(SEGMENTS)
    y = list(s.index)
    has_sel = bool(selected) and set(selected) != set(SEGMENTS)
    opacity = [1.0 if (not has_sel or seg in selected) else 0.28 for seg in y]
    fig = go.Figure()
    for seg, c, r, op in zip(y, s["CustomerShare"], s["RevenueShare"], opacity):
        fig.add_scatter(x=[c, r], y=[seg, seg], mode="lines", line=dict(color=AXIS, width=2),
                        opacity=op, hoverinfo="skip", showlegend=False)
    fig.add_scatter(x=s["CustomerShare"], y=y, mode="markers", name="Share of customers",
                    marker=dict(size=11, color="white", opacity=opacity, line=dict(width=2, color=MUTED)),
                    hovertemplate="%{y}<br>%{x:.1%} of customers<extra></extra>")
    fig.add_scatter(x=s["RevenueShare"], y=y, mode="markers", name=revenue_label,
                    marker=dict(size=13, color=[SEGMENT_COLOR[seg] for seg in y], opacity=opacity,
                                line=dict(width=2, color="white")),
                    hovertemplate="%{y}<br>%{x:.1%} of revenue<extra></extra>")
    # One label per row, to the right of both dots: "customers % → revenue %"
    right_end = np.maximum(s["CustomerShare"], s["RevenueShare"])
    fig.add_scatter(x=right_end, y=y, mode="text", showlegend=False, hoverinfo="skip",
                    text=[f"   {c:.0%} → {r:.0%}" for c, r in zip(s["CustomerShare"], s["RevenueShare"])],
                    textposition="middle right", textfont=dict(color=INK_2, size=12))
    top = max(s["CustomerShare"].max(), s["RevenueShare"].max())
    fig.update_xaxes(title_text="Share of customers (○) → share of revenue (●)", tickformat=".0%",
                     range=[-0.01, top * 1.5 + 0.04], showgrid=True)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", tickfont=dict(color=INK, size=12))
    return _base(fig, title, height=420)


def _tint(hex_color: str, keep: float) -> str:
    """Mix a colour with white: keep=1 is the colour itself, keep=0 is white."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#{:02x}{:02x}{:02x}".format(*(round(255 - (255 - c) * keep) for c in (r, g, b)))


def segment_value_map(summary: pd.DataFrame, size_by: str = "Revenue",
                      selected: list[str] | None = None) -> go.Figure:
    """Treemap: action groups contain their segments; tile size = revenue or customers.
    Colour = the action; segments that are not selected are drawn lighter."""
    s = summary[summary["Customers"] > 0].reset_index()
    selected = selected or list(s["Segment"])
    root = "All customers"
    labels, parents, values, colors, texts = [root], [""], [0], [CARD], [""]
    for action in ACTIONS:
        part = s[s["Segment"].map(SEGMENT_ACTION) == action]
        if part.empty:
            continue
        labels.append(action)
        parents.append(root)
        values.append(0)
        colors.append(_tint(ACTION_COLOR[action], 0.16))
        texts.append(f"{part['RevenueShare'].sum():.0%} of revenue")
        for _, row in part.iterrows():
            labels.append(row["Segment"])
            parents.append(action)
            values.append(float(row["Revenue"] if size_by == "Revenue" else row["Customers"]))
            colors.append(_tint(ACTION_COLOR[action], 1.0 if row["Segment"] in selected else 0.45))
            texts.append(f"{compact_money(row['Revenue'])} · {row['RevenueShare']:.0%} of revenue<br>"
                         f"{int(row['Customers']):,} customers")
    def text_on(hex_color: str) -> str:              # light text on dark tiles, dark text on light ones
        h = hex_color.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return "#FFFDF9" if 0.299 * r + 0.587 * g + 0.114 * b < 0.6 else INK

    fig = go.Figure(go.Treemap(
        labels=labels, parents=parents, values=values, branchvalues="remainder", text=texts,
        textinfo="label+text", textposition="top left", marker=dict(colors=colors, line=dict(width=3, color=CARD)),
        textfont=dict(size=14, color=[text_on(c) for c in colors]), pathbar=dict(visible=False), tiling=dict(pad=4),
        hovertemplate="%{label}<br>%{text}<extra></extra>",
    ))
    fig.update_layout(margin=dict(l=0, r=0, t=56, b=0))
    title = "Segment value map: tile size = " + ("revenue" if size_by == "Revenue" else "number of customers")
    return _base(fig, title, height=470, legend=False)


def rfm_grid(rfm: pd.DataFrame) -> go.Figure:
    """The rule grid: customers in every (R score, FM score) cell, labelled with the segment."""
    from .config import SEGMENT_GRID, SEGMENT_SHORT
    counts = pd.crosstab(rfm["R_Score"], rfm["FM_Score"]).reindex(index=[5, 4, 3, 2, 1],
                                                                     columns=[1, 2, 3, 4, 5], fill_value=0)
    text = [[f"{SEGMENT_SHORT[SEGMENT_GRID[r][fm - 1]]}<br>{counts.loc[r, fm]:,}" for fm in counts.columns]
            for r in counts.index]
    full = [[SEGMENT_GRID[r][fm - 1] for fm in counts.columns] for r in counts.index]
    z = counts.to_numpy()
    fig = go.Figure(go.Heatmap(
        z=z, x=[f"FM {c}" for c in counts.columns], y=[f"R {r}" for r in counts.index],
        text=text, texttemplate="%{text}", textfont=dict(size=11), customdata=full,
        colorscale=BLUE_SCALE, xgap=3, ygap=3, showscale=False,
        hovertemplate="%{y} / %{x}: %{customdata}<br>%{z:,} customers<extra></extra>",
    ))
    fig.update_xaxes(title_text="FM score (average of frequency and monetary scores) →",
                     showgrid=False, side="bottom", showline=False)
    fig.update_yaxes(title_text="Recency score (5 = most recent)", showgrid=False, ticks="",
                     autorange="reversed")
    return _base(fig, "The segment rules: R score x FM score (customers per cell)", height=430, legend=False)


def rfm_scatter(rfm: pd.DataFrame, selected: list[str]) -> go.Figure:
    """Each dot is a customer. Selected segments in blue, everyone else grey."""
    df = rfm.reset_index()
    is_sel = df["Segment"].astype(str).isin(selected) if selected else pd.Series(True, index=df.index)
    size = np.clip(np.sqrt(df["Frequency"]) * 3, 4, 18)
    fig = go.Figure()
    for mask, name, color, opacity in [(~is_sel, "Other customers", DIMMED, 0.55),
                                       (is_sel, "Selected segment(s)", HIGHLIGHT, 0.75)]:
        part = df[mask]
        if part.empty:
            continue
        fig.add_scattergl(
            x=part["Recency"], y=part["Monetary"], mode="markers", name=name,
            marker=dict(size=size[mask], color=color, opacity=opacity, line=dict(width=0.5, color="white")),
            customdata=np.stack([part["CustomerID"], part["Segment"].astype(str), part["Frequency"]], axis=1),
            hovertemplate=("Customer %{customdata[0]}<br>%{customdata[1]}<br>Last order %{x} days ago<br>"
                           "%{customdata[2]} orders, £%{y:,.0f}<extra></extra>"),
        )
    fig.update_xaxes(title_text="Recency: days since last order", showgrid=True)
    fig.update_yaxes(title_text="Monetary: total spend (£, log scale)", type="log", tickprefix="£")
    return _base(fig, "Every customer: recency vs spend", height=430)


def pareto_chart(curve: pd.DataFrame, top_share: float) -> go.Figure:
    """Cumulative revenue share vs cumulative customer share (biggest spenders first)."""
    fig = go.Figure()
    fig.add_scatter(x=[0, 1], y=[0, 1], mode="lines", name="If every customer spent the same",
                    line=dict(color=AXIS, width=1.5), hoverinfo="skip")
    fig.add_scatter(x=curve["CustomerShare"], y=curve["RevenueShare"], mode="lines",
                    name="Actual (biggest spenders first)", line=dict(color=HIGHLIGHT, width=2),
                    fill="tozeroy", fillcolor="rgba(36,88,63,0.10)",
                    hovertemplate="Top %{x:.0%} of customers<br>bring %{y:.0%} of revenue<extra></extra>")
    fig.add_scatter(x=[0.2], y=[top_share], mode="markers", showlegend=False,
                    marker=dict(size=11, color=SERIES[1], line=dict(width=2, color="white")),
                    hovertemplate="Top 20% → %{y:.1%} of revenue<extra></extra>")
    fig.add_annotation(x=0.2, y=top_share, text=f"Top 20% of customers → {top_share:.0%} of revenue",
                       showarrow=True, arrowhead=0, arrowcolor=MUTED, ax=110, ay=40,
                       font=dict(size=12, color=INK))
    fig.update_xaxes(title_text="Share of customers (sorted by spend)", tickformat=".0%", range=[0, 1])
    fig.update_yaxes(title_text="Cumulative share of revenue", tickformat=".0%", range=[0, 1.02])
    return _base(fig, "Pareto curve: how concentrated is revenue?", height=400)


def revenue_by_action(monthly_action: pd.DataFrame) -> go.Figure:
    """Stacked monthly revenue, split by the customer's CURRENT action group."""
    fig = go.Figure()
    for action in ACTIONS:
        if action not in monthly_action.columns:
            continue
        fig.add_bar(x=monthly_action.index, y=monthly_action[action], name=action,
                    marker_color=ACTION_COLOR[action], marker_line=dict(width=1, color="white"),
                    hovertemplate=f"{action}" + "<br>%{x|%b %Y}: £%{y:,.0f}<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.25)
    fig.update_yaxes(title_text="Revenue (£)", tickprefix="£", tickformat="~s")
    fig.update_xaxes(title_text="Month", dtick="M3", tickformat="%b<br>%Y", tickangle=0)
    return _base(fig, "Monthly revenue by today's customer group", height=400)


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------
def action_split(summary: pd.DataFrame) -> go.Figure:
    """Two 100% bars: how customers and how revenue split across the four action groups."""
    by_action = summary.groupby("Action")[["CustomerShare", "RevenueShare"]].sum().reindex(ACTIONS).fillna(0)
    fig = go.Figure()
    for action in ACTIONS:
        vals = [by_action.loc[action, "RevenueShare"], by_action.loc[action, "CustomerShare"]]
        fig.add_bar(y=["Share of revenue", "Share of customers"], x=vals, orientation="h", name=action,
                    marker=dict(color=ACTION_COLOR[action], line=dict(width=2, color="white")),
                    text=[f"{v:.0%}" if v >= 0.06 else "" for v in vals], textposition="inside", textangle=0,
                    insidetextanchor="middle", textfont=dict(color="white", size=14),
                    hovertemplate=f"{action}<br>" + "%{y}: %{x:.1%}<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.35, legend=dict(traceorder="normal"))
    fig.update_xaxes(tickformat=".0%", range=[0, 1], showgrid=False, showticklabels=False, showline=False, ticks="")
    fig.update_yaxes(showgrid=False, ticks="", tickfont=dict(color=INK, size=13))
    return _base(fig, "Customers vs revenue, by action group", height=270)


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------
def impact_range_chart(recs: list) -> go.Figure:
    """Estimated yearly impact of each recommendation: base value with a conservative-optimistic range."""
    recs = sorted(recs, key=lambda r: r.impact_value)
    labels = [r.short or r.title for r in recs]
    fig = go.Figure()
    for r, label in zip(recs, labels):
        fig.add_scatter(x=[r.low, r.high], y=[label, label], mode="lines", line=dict(color=BLUE_RAMP[2], width=10),
                        hoverinfo="skip", showlegend=False)
    fig.add_scatter(x=[r.impact_value for r in recs], y=labels, mode="markers+text", name="Base estimate",
                    marker=dict(size=14, color=HIGHLIGHT, line=dict(width=2, color="white")),
                    text=[compact_money(r.impact_value) for r in recs], textposition="top center",
                    textfont=dict(size=11, color=INK_2),
                    customdata=np.stack([[r.low for r in recs], [r.high for r in recs]], axis=1),
                    hovertemplate="%{y}<br>Base £%{x:,.0f} a year<br>Range £%{customdata[0]:,.0f} – "
                                  "£%{customdata[1]:,.0f}<extra></extra>")
    fig.add_scatter(x=[None], y=[None], mode="lines", line=dict(color=BLUE_RAMP[2], width=10),
                    name="Conservative – optimistic")
    top = max(r.high for r in recs) if recs else 1
    fig.update_xaxes(title_text="Estimated extra revenue per year (£)", tickprefix="£", tickformat="~s",
                     range=[-top * 0.06, top * 1.06], showgrid=True)   # room for labels near £0
    fig.update_yaxes(showgrid=False, ticks="", tickfont=dict(color=INK, size=12),
                     range=[-0.5, len(recs) - 0.25])          # room for the label above the top bar
    return _base(fig, "What each recommendation could be worth", height=340)


# ---------------------------------------------------------------------------
# Customer look-up
# ---------------------------------------------------------------------------
def customer_timeline(monthly: pd.Series, color: str) -> go.Figure:
    """One customer's spend per month over the whole window (empty months = 0)."""
    fig = go.Figure(go.Bar(x=monthly.index, y=monthly.values, marker_color=color,
                           hovertemplate="%{x|%b %Y}<br>£%{y:,.0f}<extra></extra>"))
    fig.update_yaxes(title_text="Spend (£)", tickprefix="£", tickformat="~s")
    fig.update_xaxes(title_text="Month", dtick="M3", tickformat="%b<br>%Y", tickangle=0)
    fig.update_layout(bargap=0.2)
    return _base(fig, "Spend per month", height=320, legend=False)


# ---------------------------------------------------------------------------
# Back-test
# ---------------------------------------------------------------------------
def return_rate_bars(by_segment: pd.DataFrame, overall: float) -> go.Figure:
    """Share of each segment that ordered again in the next period, with the overall rate."""
    s = by_segment[by_segment["Customers"] > 0].reindex([x for x in SEGMENTS if x in by_segment.index])
    s = s[s["Customers"] > 0]
    fig = go.Figure(go.Bar(
        x=s["ReturnRate"][::-1], y=list(s.index)[::-1], orientation="h", showlegend=False,
        marker_color=[SEGMENT_COLOR[x] for x in s.index][::-1],
        text=[f"{r:.0%}" for r in s["ReturnRate"][::-1]], textposition="outside", cliponaxis=False,
        textfont=dict(color=INK_2, size=12),
        customdata=np.stack([s["CameBack"][::-1], s["Customers"][::-1]], axis=1),
        hovertemplate="%{y}<br>%{customdata[0]:,.0f} of %{customdata[1]:,.0f} came back (%{x:.1%})<extra></extra>",
    ))
    # dotted reference line for all customers, explained in the legend
    fig.add_scatter(x=[overall, overall], y=[list(s.index)[-1], list(s.index)[0]], mode="lines",
                    line=dict(color=INK_2, width=1.2, dash="dot"), name=f"All customers ({overall:.0%})",
                    hoverinfo="skip")
    fig.update_xaxes(title_text="Share who ordered again in the next 6 months", tickformat=".0%",
                     range=[0, 1.08], showgrid=True)
    fig.update_yaxes(showgrid=False, ticks="", tickfont=dict(color=INK, size=12))
    return _base(fig, "Who actually came back?", height=420, legend=True)


def migration_heatmap(row_share: pd.DataFrame, counts: pd.DataFrame) -> go.Figure:
    """Row = segment on the cut-off date, column = segment 6 months later (rows add to 100%)."""
    from .config import SEGMENT_SHORT
    z = row_share.to_numpy() * 100
    fig = go.Figure(go.Heatmap(
        z=z, x=[SEGMENT_SHORT[c] for c in row_share.columns], y=list(row_share.index),
        colorscale=BLUE_SCALE, zmin=0, zmax=100, xgap=2, ygap=2,
        texttemplate="%{z:.0f}", textfont=dict(size=11), customdata=counts.to_numpy(),
        colorbar=dict(title=dict(text="% of row", font=dict(color=INK_2, size=11)), ticksuffix="%",
                      thickness=10, outlinewidth=0, tickfont=dict(color=INK_2, size=11)),
        hovertemplate="%{y} → %{x}<br>%{z:.0f}% (%{customdata:,} customers)<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", title_text="Segment on the cut-off date")
    fig.update_xaxes(showgrid=False, showline=False, side="top", tickangle=-35, tickfont=dict(size=11),
                     title_text="Segment 6 months later")
    fig.update_layout(margin=dict(t=110))
    return _base(fig, "Where did each segment go in 6 months? (each row = 100%)", height=440, legend=False)


# ---------------------------------------------------------------------------
# Cohorts
# ---------------------------------------------------------------------------
def cohort_heatmap(retention: pd.DataFrame, sizes: pd.Series, max_months: int = 12,
                   compact: bool = False) -> go.Figure:
    """Share of each cohort (first-purchase month) that bought again k months later.
    compact=True: fixed height for a side-by-side layout (values in the tooltip only)."""
    cols = [c for c in retention.columns if 1 <= c <= max_months]
    data = retention[cols] * 100
    ylabels = [f"{d:%b %Y} (n={int(n):,})" for d, n in zip(data.index, sizes)]
    show_text = len(cols) <= 12 and not compact
    values = data.to_numpy()
    top = float(np.nanmax(values)) if np.isfinite(values).any() else 50.0
    fig = go.Figure(go.Heatmap(
        z=values, x=[f"+{c}" for c in cols], y=ylabels, colorscale=BLUE_SCALE,
        zmin=0, zmax=max(50.0, top), xgap=2, ygap=1 if compact else 2,
        texttemplate="%{z:.0f}" if show_text else None, textfont=dict(size=10),
        colorbar=dict(title=dict(text="% buying", font=dict(color=INK_2, size=12)), ticksuffix="%",
                      thickness=10, outlinewidth=0, tickfont=dict(color=INK_2, size=11)),
        hovertemplate="Cohort %{y}<br>%{x} months: %{z:.1f}% bought again<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="", title_text="First-purchase month (cohort)",
                     tickfont=dict(size=10 if compact else 12))
    fig.update_xaxes(showgrid=False, title_text="Months after first purchase", showline=False)
    height = 440 if compact else max(420, 22 * len(ylabels) + 140)
    return _base(fig, "Cohort retention: % of each cohort buying again", height=height, legend=False)


def retention_curve(avg: pd.Series) -> go.Figure:
    """Average retention by months since first purchase; months 1-3 labelled."""
    fig = go.Figure()
    fig.add_scatter(x=avg.index, y=avg.values, mode="lines+markers", name="All cohorts (weighted)",
                    line=dict(color=HIGHLIGHT, width=2),
                    marker=dict(size=8, color=HIGHLIGHT, line=dict(width=2, color="white")),
                    hovertemplate="Month +%{x}: %{y:.1%}<extra></extra>")
    for k in (1, 2, 3):
        if k in avg.index:
            fig.add_annotation(x=k, y=avg[k], text=f"{avg[k]:.0%}", showarrow=False, yshift=14,
                               font=dict(size=12, color=INK))
    fig.update_xaxes(title_text="Months after first purchase", dtick=1)
    fig.update_yaxes(title_text="Customers buying again", tickformat=".0%",
                     range=[0, max(0.5, float(avg.max()) * 1.25) if len(avg) else 0.5])
    return _base(fig, "Average retention curve", height=360, legend=False)


# ---------------------------------------------------------------------------
# K-means
# ---------------------------------------------------------------------------
def elbow_chart(elbow: pd.DataFrame, k: int) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(x=elbow["k"], y=elbow["Inertia"], mode="lines+markers", name="Inertia",
                    line=dict(color=HIGHLIGHT, width=2),
                    marker=dict(size=8, color=HIGHLIGHT, line=dict(width=2, color="white")),
                    hovertemplate="k = %{x}<br>Inertia %{y:,.0f}<extra></extra>")
    row = elbow[elbow["k"] == k]
    if not row.empty:
        fig.add_scatter(x=row["k"], y=row["Inertia"], mode="markers", showlegend=False,
                        marker=dict(size=14, color=SERIES[1], line=dict(width=2, color="white")),
                        hoverinfo="skip")
        fig.add_annotation(x=k, y=float(row["Inertia"].iloc[0]), text=f"k = {k} used",
                           showarrow=True, arrowhead=0, arrowcolor=MUTED, ax=50, ay=-40,
                           font=dict(size=12, color=INK))
    fig.update_xaxes(title_text="Number of clusters (k)", dtick=1)
    fig.update_yaxes(title_text="Inertia (within-cluster spread)", tickformat="~s")
    return _base(fig, "Elbow method: where does adding clusters stop helping?", height=360, legend=False)


def silhouette_chart(elbow: pd.DataFrame, k: int) -> go.Figure:
    df = elbow.dropna(subset=["Silhouette"])
    colors = [SERIES[1] if v == k else BLUE_RAMP[3] for v in df["k"]]
    fig = go.Figure(go.Bar(x=df["k"], y=df["Silhouette"], marker_color=colors,
                           text=[f"{v:.2f}" for v in df["Silhouette"]], textposition="outside",
                           textfont=dict(size=11, color=INK_2), cliponaxis=False,
                           hovertemplate="k = %{x}<br>Silhouette %{y:.3f}<extra></extra>"))
    fig.update_xaxes(title_text="Number of clusters (k)", dtick=1)
    fig.update_yaxes(title_text="Silhouette score",
                     range=[0, float(df["Silhouette"].max()) * 1.2 if len(df) else 1])
    return _base(fig, "Silhouette score by k", height=360, legend=False)


def cluster_colors(prof: pd.DataFrame) -> list[str]:
    """Colour of each cluster = colour of the marketing action most of its customers get."""
    if "Action" in prof.columns:
        return [ACTION_COLOR.get(a, MUTED) for a in prof["Action"]]
    return [SERIES[(c - 1) % len(SERIES)] for c in prof.index]


def cluster_profile(prof: pd.DataFrame) -> go.Figure:
    """Typical customer per cluster - three small charts, each with its own unit."""
    fig = make_subplots(rows=1, cols=3, subplot_titles=(
        "Days since last order (median)", "Orders (median)", "Total spend £ (median)"),
        horizontal_spacing=0.08)
    names = [f"C{c} · {n}" for c, n in zip(prof.index, prof["Name"])]
    colors = cluster_colors(prof)
    for col, metric, fmt in [(1, "Recency", "{:,.0f}"), (2, "Frequency", "{:,.0f}"), (3, "Monetary", "£{:,.0f}")]:
        fig.add_bar(x=[f"C{c}" for c in prof.index], y=prof[metric], marker_color=colors,
                    text=[fmt.format(v) for v in prof[metric]], textposition="outside", cliponaxis=False,
                    textfont=dict(size=11, color=INK_2), customdata=names, showlegend=False,
                    hovertemplate="%{customdata}<br>%{y:,.0f}<extra></extra>", row=1, col=col)
        fig.update_yaxes(showticklabels=False, showgrid=False, row=1, col=col,
                         range=[0, float(prof[metric].max()) * 1.25])
    for ann in fig.layout.annotations:
        ann.font = dict(size=12, color=INK_2)
    return _base(fig, "Typical customer in each cluster", height=340, legend=False)


def cluster_facets(rfm: pd.DataFrame, prof: pd.DataFrame) -> go.Figure:
    """Small multiples: one panel per cluster (in its colour) over all customers in grey."""
    k = len(prof)
    cols = min(4, k)
    rows = int(np.ceil(k / cols))
    titles = [f"C{c} · {n} ({int(prof.loc[c, 'Customers']):,})" for c, n in zip(prof.index, prof["Name"])]
    fig = make_subplots(rows=rows, cols=cols, subplot_titles=titles, shared_xaxes=True, shared_yaxes=True,
                        horizontal_spacing=0.03, vertical_spacing=0.12)
    colors = cluster_colors(prof)
    for i, c in enumerate(prof.index):
        r, col = i // cols + 1, i % cols + 1
        fig.add_scattergl(x=rfm["Recency"], y=rfm["Monetary"], mode="markers",
                          marker=dict(size=3, color=DIMMED, opacity=0.5), hoverinfo="skip",
                          showlegend=False, row=r, col=col)
        part = rfm[rfm["Cluster"] == c]
        fig.add_scattergl(x=part["Recency"], y=part["Monetary"], mode="markers",
                          marker=dict(size=4, color=colors[i], opacity=0.7),
                          showlegend=False, row=r, col=col,
                          hovertemplate=f"C{c}<br>" + "%{x} days, £%{y:,.0f}<extra></extra>")
        fig.update_yaxes(type="log", row=r, col=col, tickprefix="£", showgrid=True)
        fig.update_xaxes(row=r, col=col, showgrid=False)
    fig.update_xaxes(title_text="Days since last order", row=rows)
    fig.update_yaxes(title_text="Spend (log)", col=1)
    for ann in fig.layout.annotations:
        ann.font = dict(size=12, color=INK_2)
    return _base(fig, "Where each cluster sits (recency vs spend)", height=300 * rows + 80, legend=False)


def crosstab_heatmap(crosstab: pd.DataFrame, prof: pd.DataFrame) -> go.Figure:
    """% of each rule-based segment that lands in each cluster (columns add up to 100%)."""
    from .config import SEGMENT_SHORT
    col_pct = crosstab.div(crosstab.sum(axis=0).replace(0, np.nan), axis=1) * 100
    ylabels = [f"C{c} · {prof.loc[c, 'Name']}" for c in col_pct.index]
    fig = go.Figure(go.Heatmap(
        z=col_pct.to_numpy(), x=[SEGMENT_SHORT.get(s, s) for s in col_pct.columns], y=ylabels,
        colorscale=BLUE_SCALE, zmin=0, zmax=100,
        texttemplate="%{z:.0f}%", textfont=dict(size=11), xgap=2, ygap=2,
        customdata=crosstab.to_numpy(),
        colorbar=dict(title=dict(text="% of<br>segment", font=dict(color=INK_2, size=11)), ticksuffix="%",
                      thickness=10, outlinewidth=0, tickfont=dict(color=INK_2, size=11)),
        hovertemplate="%{x} → %{y}<br>%{z:.0f}% of the segment (%{customdata:,} customers)<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticks="")
    fig.update_xaxes(showgrid=False, tickangle=0, showline=False, tickfont=dict(size=11),
                     title_text="Rule-based segment")
    return _base(fig, "Segments vs clusters (each column = 100%)", height=380, legend=False)


def segment_cluster_sankey(rfm: pd.DataFrame, prof: pd.DataFrame) -> go.Figure:
    flows = rfm.groupby(["Segment", "Cluster"], observed=True).size().reset_index(name="n")
    segs = [s for s in SEGMENTS if s in set(flows["Segment"].astype(str))]
    clusters = list(prof.index)
    seg_counts = rfm["Segment"].astype(str).value_counts()
    labels = [f"{s} ({seg_counts.get(s, 0):,})" for s in segs] + \
             [f"C{c} · {prof.loc[c, 'Name']} ({int(prof.loc[c, 'Customers']):,})" for c in clusters]
    node_colors = [SEGMENT_COLOR[s] for s in segs] + cluster_colors(prof)
    seg_idx = {s: i for i, s in enumerate(segs)}
    clu_idx = {c: len(segs) + i for i, c in enumerate(clusters)}

    def rgba(hex_color: str, alpha: float) -> str:
        h = hex_color.lstrip("#")
        return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"

    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(label=labels, color=node_colors, pad=14, thickness=14, line=dict(width=0)),
        link=dict(source=[seg_idx[str(s)] for s in flows["Segment"]],
                  target=[clu_idx[c] for c in flows["Cluster"]],
                  value=flows["n"],
                  color=[rgba(SEGMENT_COLOR[str(s)], 0.35) for s in flows["Segment"]],
                  hovertemplate="%{source.label} → %{target.label}<br>%{value:,} customers<extra></extra>"),
        textfont=dict(color=INK, size=12, family=FONT),
    ))
    fig.update_layout(margin=dict(l=8, r=8, t=56, b=8))
    return _base(fig, "Flow of customers: rule-based segment → K-means cluster", height=460, legend=False)


# ---------------------------------------------------------------------------
# Market basket & budget
# ---------------------------------------------------------------------------
def pairs_chart(pairs: pd.DataFrame, metric: str = "Lift", n: int = 12) -> go.Figure:
    top = pairs.head(n)
    def short(s: str, k: int = 30) -> str:
        s = string.capwords(str(s).lower())
        return s if len(s) <= k else s[: k - 1] + "…"
    labels = [f"{short(a)} + {short(b)}" for a, b in zip(top["ProductA"], top["ProductB"])]
    values = top[metric].tolist()
    fmt = {"Lift": "{:.1f}x", "Together": "{:,.0f}", "ConfidenceAtoB": "{:.0%}"}[metric]
    title = {"Lift": "Product pairs bought together far more often than chance",
             "Together": "Most frequent product pairs",
             "ConfidenceAtoB": "Strongest 'if A then B' product pairs"}[metric]
    xt = {"Lift": "Lift (1 = no link)", "Together": "Orders containing both",
          "ConfidenceAtoB": "Confidence A → B"}[metric]
    fig = go.Figure(go.Bar(
        x=values[::-1], y=labels[::-1], orientation="h", marker_color=HIGHLIGHT,
        text=[fmt.format(v) for v in values[::-1]], textposition="outside", cliponaxis=False,
        textfont=dict(color=INK_2, size=12),
        customdata=np.stack([top["Together"][::-1], top["ConfidenceAtoB"][::-1], top["Lift"][::-1]], axis=1),
        hovertemplate=("%{y}<br>Together in %{customdata[0]:,} orders<br>"
                       "Confidence A→B %{customdata[1]:.0%}<br>Lift %{customdata[2]:.1f}<extra></extra>"),
    ))
    fig.update_xaxes(title_text=xt, showgrid=True, range=[0, max(values) * 1.15 if values else 1],
                     tickformat=".0%" if metric == "ConfidenceAtoB" else None)
    fig.update_yaxes(showgrid=False, ticks="", tickfont=dict(size=11, color=INK))
    return _base(fig, title, height=max(320, 34 * len(labels) + 110), legend=False)


def budget_chart(plan: pd.DataFrame) -> go.Figure:
    df = plan[plan["Budget"] > 0].sort_values("Budget")
    fig = go.Figure(go.Bar(
        x=df["Budget"], y=df["Segment"], orientation="h",
        marker_color=[ACTION_COLOR[a] for a in df["Action"]],
        text=[f"{compact_money(b)} → {compact_money(e)}" for b, e in zip(df["Budget"], df["Expected revenue"])],
        textposition="outside", cliponaxis=False, textfont=dict(color=INK_2, size=12),
        customdata=np.stack([df["Action"], df["Customers funded"], df["Expected revenue"]], axis=1),
        hovertemplate=("%{y} (%{customdata[0]})<br>Budget £%{x:,.0f} for %{customdata[1]:,} customers"
                       "<br>Expected extra revenue £%{customdata[2]:,.0f}<extra></extra>"),
    ))
    fig.update_xaxes(title_text="Budget (£) · label: budget → extra revenue per year",
                     tickprefix="£", tickformat="~s",
                     range=[0, float(df["Budget"].max()) * 1.45 if len(df) else 1])
    fig.update_yaxes(showgrid=False, ticks="", tickfont=dict(color=INK, size=12))
    return _base(fig, "Where the budget goes", height=max(260, 44 * len(df) + 110), legend=False)
