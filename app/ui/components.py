"""Small reusable building blocks so every page looks and behaves the same."""
from __future__ import annotations

import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.config import ACTION_COLOR, SEGMENT_ACTION

PLOTLY_CONFIG = {
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}


def md(text: str) -> str:
    """The little markdown we use in HTML blocks: **bold**, *italic*, `code`."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def page_header(title: str, intro: str, question: str | None = None, step: str | None = None) -> None:
    """Every page starts the same way: where we are in the story, the title, one plain sentence,
    and (small) the brief's business question this page answers."""
    if step:
        st.markdown(f"<p class='dd-eyebrow'>Data Dragons &nbsp;›&nbsp; <b>{step}</b></p>", unsafe_allow_html=True)
    st.title(title, anchor=False)
    st.markdown(f"<p class='dd-lead'>{md(intro)}</p>", unsafe_allow_html=True)
    if question:
        st.markdown(f"<div class='dd-chips'><span class='dd-chip q'>{ICONS['question']}"
                    f"Question this page answers: {md(question)}</span></div>", unsafe_allow_html=True)


def in_short(points: list[str], title: str = "In short") -> None:
    """The page's answer first: two or three plain sentences with the key numbers."""
    items = "".join(f"<li>{md(p)}</li>" for p in points if p)
    st.markdown(f"<div class='dd-short'><div class='dd-short-title'>{title}</div><ul>{items}</ul></div>",
                unsafe_allow_html=True)


def how_calculated(text: str, label: str = "How this is calculated") -> None:
    """Method details stay one click away instead of in front of the findings."""
    with st.expander(label, icon=":material/calculate:"):
        st.markdown(text)


def section(title: str, sub: str | None = None) -> None:
    st.markdown(f"<div class='dd-section'>{md(title)}</div>"
                + (f"<p class='dd-section-sub'>{md(sub)}</p>" if sub else ""), unsafe_allow_html=True)


# Small line icons (inline SVG, so they need no icon font and work offline).
_SVG = ("<svg viewBox='0 0 24 24' fill='none' stroke-width='2' stroke-linecap='round' "
        "stroke-linejoin='round'>{}</svg>")
ICONS = {
    "calendar": _SVG.format("<rect x='3' y='4' width='18' height='18' rx='2'/><path d='M16 2v4M8 2v4M3 10h18'/>"),
    "globe": _SVG.format("<circle cx='12' cy='12' r='10'/><path d='M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20'/>"),
    "pound": _SVG.format("<path d='M18 7a4 4 0 0 0-7.5-2C9 7 11 11 10 14s-3 5-4 6h12M7 13h8'/>"),
    "question": _SVG.format("<circle cx='12' cy='12' r='10'/><path d='M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01'/>"),
}


def filter_note(text: str) -> None:
    """The active filters as chips: period, market, currency."""
    parts = [p.strip() for p in text.split("·")]
    period, where = parts[0], " · ".join(parts[1:]) or "all markets"
    st.markdown(
        "<div class='dd-chips'>"
        f"<span class='dd-chip'>{ICONS['calendar']}{period}</span>"
        f"<span class='dd-chip'>{ICONS['globe']}{where[:1].upper() + where[1:]}</span>"
        f"<span class='dd-chip'>{ICONS['pound']}British pound (GBP)</span>"
        "</div>", unsafe_allow_html=True)


def chart(fig: go.Figure, takeaway: str, key: str | None = None, alt: str | None = None) -> None:
    """A chart with its one-sentence takeaway underneath (rubric: 'one-line takeaway')."""
    title = fig.layout.title.text or ""
    # The title moves out of the figure into the card: it wraps on small screens and never
    # collides with the legend. The figure keeps only the room its legend needs.
    fig.update_layout(title_text="", margin_t=44 if fig.layout.showlegend else 12)
    with st.container(border=True, key=f"card_{key}"):
        if title:
            st.markdown(f"<div class='dd-card-title'>{title}</div>", unsafe_allow_html=True)
        st.plotly_chart(fig, width="stretch", theme=None, key=key, config=PLOTLY_CONFIG, alt=alt or title)
        st.markdown(f":material/lightbulb: **Takeaway:** {takeaway}")


# A KPI card without its own icon gets one from the first keyword found in its label.
KPI_ICONS = [
    ("chi-square", "science"), ("came back", "autorenew"), ("tested", "fact_check"), ("budget", "account_balance_wallet"),
    ("return", "trending_up"), ("reached", "campaign"), ("reward", "workspace_premium"), ("extra revenue", "savings"),
    ("revenue", "payments"), ("order value", "shopping_cart"), ("avg order", "shopping_cart"), ("average order", "shopping_cart"),
    ("orders", "receipt_long"), ("days", "schedule"), ("best month", "event"), ("sep", "calendar_month"),
    ("month", "calendar_month"), ("cohort", "grid_on"), ("new customers", "person_add"), ("segment size", "groups"),
    ("customers", "groups"), ("share", "pie_chart"), ("clusters", "hub"), ("silhouette", "insights"),
    ("agreement", "handshake"), ("rand", "compare_arrows"), ("stability", "verified"), ("pairs", "link"),
    ("lift", "bolt"), ("confidence", "verified"), ("spend", "payments"), ("rfm", "star"),
]


def _kpi_icon(label: str) -> str | None:
    low = label.lower()
    return next((f":material/{icon}:" for word, icon in KPI_ICONS if word in low), None)


def kpi_row(items: list[dict]) -> None:
    """items: dicts with label, value and optional help / delta / chart."""
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        with col:
            color = item.get("delta_color", "off")
            st.metric(
                item["label"], item["value"], delta=item.get("delta"),
                delta_color=color, help=item.get("help"), border=True, height="stretch",
                icon=item.get("icon") or _kpi_icon(item["label"]),
                # An arrow says "up/down is good/bad". Context notes such as "of revenue"
                # are not changes, so they get no arrow.
                delta_arrow=item.get("delta_arrow", "off" if color == "off" else "auto"),
                chart_data=item.get("chart"), chart_type=item.get("chart_type", "area"),
            )


def segment_badge(segment: str) -> str:
    """Coloured dot + name for markdown."""
    color = ACTION_COLOR[SEGMENT_ACTION[segment]]
    return f"<span style='color:{color};font-size:1.1em'>●</span> {segment}"


def action_legend() -> None:
    parts = [f"<span style='white-space:nowrap'><span style='color:{c};font-size:1.1em'>●</span> {a}</span>"
             for a, c in ACTION_COLOR.items()]
    st.markdown("Colour = action: " + " &nbsp; ".join(parts), unsafe_allow_html=True)


def table_view(df: pd.DataFrame, label: str = "Show the numbers behind this chart", **kwargs) -> None:
    with st.expander(label, icon=":material/table:"):
        st.dataframe(df, width="stretch", **kwargs)


def empty_state(message: str) -> None:
    st.info(message, icon=":material/info:")


def fmt_money(x: float) -> str:
    x = float(x)
    if abs(x) >= 1e6:
        return f"£{x / 1e6:.2f}M"
    if abs(x) >= 1e4:
        return f"£{x / 1e3:.0f}K"
    if abs(x) >= 1e3:
        return f"£{x / 1e3:.1f}K"
    return f"£{x:,.0f}"


@st.cache_data(show_spinner=False)
def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


# ---------------------------------------------------------------------------
# Customer groups page: split bars, customer table
# ---------------------------------------------------------------------------
COUNTRY_ISO2 = {
    "United Kingdom": "GB", "Ireland": "IE", "Netherlands": "NL", "Germany": "DE", "France": "FR",
    "Australia": "AU", "Switzerland": "CH", "Spain": "ES", "Sweden": "SE", "Denmark": "DK", "Belgium": "BE",
    "Norway": "NO", "Portugal": "PT", "Italy": "IT", "Finland": "FI", "Channel Islands": "JE", "Japan": "JP",
    "Austria": "AT", "Cyprus": "CY", "Poland": "PL", "Greece": "GR", "Singapore": "SG", "Iceland": "IS",
    "Israel": "IL", "United States": "US", "Canada": "CA", "Malta": "MT", "Lithuania": "LT", "Bahrain": "BH",
    "United Arab Emirates": "AE", "Czech Republic": "CZ", "Lebanon": "LB", "Brazil": "BR", "South Africa": "ZA",
    "South Korea": "KR", "Thailand": "TH", "Nigeria": "NG", "Saudi Arabia": "SA", "Hong Kong": "HK",
    "Bermuda": "BM",
}


def flag(country: str) -> str:
    """Emoji flag from the country name (a globe when the country has no single code)."""
    code = COUNTRY_ISO2.get(str(country))
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code) if code else "🌍"


def split_bars(summary: pd.DataFrame, segments: list[str]) -> None:
    """One row per segment: revenue-share bar in the action colour, with revenue and customer shares."""
    rows = []
    for seg in segments:
        r = summary.loc[seg]
        color = ACTION_COLOR[SEGMENT_ACTION[seg]]
        rows.append(
            f"<div><div class='dd-split-top'><b><span class='dd-dot' style='background:{color}'></span>{seg}</b>"
            f"<span>{r['RevenueShare']:.1%} revenue · {r['CustomerShare']:.1%} customers</span></div>"
            f"<div class='dd-split-bar'><div style='width:{max(r['RevenueShare'] * 100, 0.6):.1f}%;"
            f"background:{color}'></div></div></div>")
    st.markdown(f"<div class='dd-split'>{''.join(rows)}</div>", unsafe_allow_html=True)


def customer_table(df: pd.DataFrame) -> None:
    """Top customers as a readable table: rank badge, flag, recency, orders, spend, segment and RFM pills."""
    body = []
    for rank, row in enumerate(df.itertuples(), start=1):
        color = ACTION_COLOR[SEGMENT_ACTION[str(row.Segment)]]
        days = int(row.Recency)
        when = "today" if days == 0 else ("1 day ago" if days == 1 else f"{days:,} days ago")
        body.append(
            f"<tr><td><span class='dd-rank'>{rank}</span></td>"
            f"<td><span class='dd-id'>#{int(row.CustomerID)}</span></td>"
            f"<td>{flag(row.Country)} {row.Country}</td>"
            f"<td><span class='dd-dot' style='background:{'#3B7F55' if days <= 30 else '#D9A441' if days <= 90 else '#C8553D'}'></span>{when}</td>"
            f"<td class='r'>{int(row.Frequency):,}</td>"
            f"<td class='r'><span class='dd-money'>£{row.Monetary:,.0f}</span></td>"
            f"<td><span class='dd-pill' style='--c:{color}'>{row.Segment}</span></td>"
            f"<td><span class='dd-score'>{row.R_Score}-{row.F_Score}-{row.M_Score}</span></td></tr>")
    st.markdown(
        "<div class='dd-table-wrap'><table class='dd-table'><thead><tr><th></th><th>Customer</th><th>Country</th>"
        "<th>Last order</th><th class='r'>Orders</th><th class='r'>Total spend</th><th>Segment</th>"
        "<th>RFM score</th></tr></thead><tbody>" + "".join(body) + "</tbody></table></div>",
        unsafe_allow_html=True)
