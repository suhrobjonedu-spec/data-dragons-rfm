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
        st.markdown(f"<p class='dd-eyebrow'>{step}</p>", unsafe_allow_html=True)
    st.title(title, anchor=False)
    st.markdown(f"<p class='dd-lead'>{md(intro)}</p>", unsafe_allow_html=True)
    if question:
        st.markdown(f"<span class='dd-question'>Question this page answers: {md(question)}</span>",
                    unsafe_allow_html=True)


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


def filter_note(text: str) -> None:
    st.caption(f":material/filter_alt: {text}")


def chart(fig: go.Figure, takeaway: str, key: str | None = None, alt: str | None = None) -> None:
    """A chart with its one-sentence takeaway underneath (rubric: 'one-line takeaway')."""
    with st.container(border=True):
        st.plotly_chart(fig, width="stretch", theme=None, key=key, config=PLOTLY_CONFIG,
                        alt=alt or fig.layout.title.text)
        st.markdown(f":material/lightbulb: **Takeaway:** {takeaway}")


def kpi_row(items: list[dict]) -> None:
    """items: dicts with label, value and optional help / delta / chart."""
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        with col:
            color = item.get("delta_color", "off")
            st.metric(
                item["label"], item["value"], delta=item.get("delta"),
                delta_color=color, help=item.get("help"), border=True, height="stretch",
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
