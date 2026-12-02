"""One stylesheet for the whole app, so every page shares the same look.

Colours follow app/core/config.py: blue = Reward, orange = Win back,
aqua = Nurture, grey = Let go; navy for the hero; warm off-white background.
"""
import streamlit as st

CSS = """
<style>
/* ---------- page frame ---------- */
[data-testid="stMainBlockContainer"] {padding-top: 2.2rem; padding-bottom: 4rem;
                                      padding-left: 3rem; padding-right: 3rem; max-width: 1500px;}
@media (max-width: 1440px) {
  [data-testid="stMainBlockContainer"] {padding-left: 2rem; padding-right: 2rem;}
}
h1 {letter-spacing: -0.02em; font-weight: 700 !important;}
h2, h3 {letter-spacing: -0.01em;}

/* ---------- KPI cards ---------- */
[data-testid="stMetricValue"] {font-size: 1.65rem; font-variant-numeric: tabular-nums;}
[data-testid="stMetricLabel"] p {font-size: 0.85rem;}
[data-testid="stMetricLabel"] *, [data-testid="stMetricDelta"] * {
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
@media (max-width: 1440px) {[data-testid="stMetricValue"] {font-size: 1.45rem;}}
[data-testid="stTable"] td {font-variant-numeric: tabular-nums;}

/* ---------- page header ---------- */
.dd-eyebrow {font-size: 0.78rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase;
             color: #2a78d6; margin: 0 0 -0.4rem 0;}
.dd-lead {font-size: 1.12rem; line-height: 1.55; color: #52514e; max-width: 62rem; margin: 0.2rem 0 0.6rem 0;}
.dd-question {display: inline-block; font-size: 0.85rem; color: #184f95; background: #eef4fc;
              border-radius: 999px; padding: 0.25rem 0.8rem; margin: 0 0 0.4rem 0;}

/* ---------- "In short" box ---------- */
.dd-short {background: #ffffff; border: 1px solid #e1e0d9; border-left: 5px solid #2a78d6;
           border-radius: 0.6rem; padding: 0.9rem 1.25rem 0.7rem 1.25rem; margin: 0.3rem 0 1rem 0;}
.dd-short-title {font-size: 0.75rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase;
                 color: #2a78d6; margin-bottom: 0.35rem;}
.dd-short ul {margin: 0; padding-left: 1.1rem;}
.dd-short li {font-size: 1.02rem; line-height: 1.5; margin-bottom: 0.3rem; color: #0b0b0b;}

/* ---------- hero (overview) ---------- */
.dd-hero {background: linear-gradient(120deg, #13263a 0%, #1f3b57 100%); color: #f3f1ea;
          border-radius: 1rem; padding: 2.1rem 2.4rem 1.9rem 2.4rem; margin-bottom: 1.4rem;}
.dd-hero .dd-eyebrow {color: #8fbdf2; margin: 0 0 0.7rem 0;}
.dd-hero .dd-hero-title {font-size: 2.9rem; line-height: 1.08; font-weight: 700; letter-spacing: -0.02em; margin: 0;}
.dd-hero .dd-hero-lead {font-size: 1.18rem; line-height: 1.55; color: #c9d8e6; max-width: 58rem; margin: 0.8rem 0 0 0;}
.dd-hero .dd-hero-meta {font-size: 0.85rem; color: #9fb6cc; margin-top: 1rem;}

/* ---------- section titles ---------- */
.dd-section {font-size: 1.45rem; font-weight: 700; letter-spacing: -0.01em; margin: 1.6rem 0 0.2rem 0;}
.dd-section-sub {color: #52514e; font-size: 1rem; margin: 0 0 0.8rem 0;}

/* ---------- action cards ---------- */
.dd-cards {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; margin: 0.4rem 0 0.4rem 0;}
@media (max-width: 1100px) {.dd-cards {grid-template-columns: repeat(2, minmax(0, 1fr));}}
.dd-card {background: #ffffff; border: 1px solid #e1e0d9; border-top: 6px solid var(--c);
          border-radius: 0.75rem; padding: 1rem 1.15rem 1.05rem 1.15rem; display: flex; flex-direction: column; gap: 0.35rem;}
.dd-card-name {font-size: 1.2rem; font-weight: 700; color: var(--c);}
.dd-card-budget {font-size: 0.72rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #52514e;}
.dd-card-big {font-size: 2rem; font-weight: 700; line-height: 1.1; font-variant-numeric: tabular-nums; color: #0b0b0b;}
.dd-card-small {font-size: 0.9rem; color: #52514e; line-height: 1.4;}
.dd-card-bar {height: 8px; background: #f0efe9; border-radius: 99px; overflow: hidden; margin: 0.25rem 0 0.1rem 0;}
.dd-card-bar > div {height: 100%; background: var(--c); border-radius: 99px;}
.dd-card-do {font-size: 0.92rem; line-height: 1.45; border-top: 1px solid #ecebe6; padding-top: 0.55rem; margin-top: 0.2rem;}

/* ---------- numbered steps ---------- */
.dd-steps {display: flex; flex-direction: column; gap: 0.9rem;}
.dd-step {display: flex; gap: 0.9rem; align-items: flex-start; background: #ffffff; border: 1px solid #e1e0d9;
          border-radius: 0.75rem; padding: 0.9rem 1.1rem;}
.dd-step-n {flex: 0 0 2.1rem; height: 2.1rem; border-radius: 50%; background: #eef4fc; color: #2a78d6;
            font-weight: 700; display: flex; align-items: center; justify-content: center;}
.dd-step-t {font-weight: 700; font-size: 1.02rem; margin-bottom: 0.15rem;}
.dd-step-d {font-size: 0.93rem; color: #52514e; line-height: 1.45;}
.dd-step-d b {color: #0b0b0b;}

/* ---------- sidebar ---------- */
[data-testid="stSidebarNavSeparator"] {margin: 0.4rem 0;}
</style>
"""


def apply() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
