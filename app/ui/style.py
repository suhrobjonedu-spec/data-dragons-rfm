"""One stylesheet for the whole app, so every page shares the same look.

Design: warm paper background, white cards with soft shadows, deep forest green as the
brand colour, Fraunces (serif) for headings and big numbers, Inter for text.
Action colours follow app/core/config.py: green = Reward, terracotta = Win back,
gold = Nurture, grey = Let go. Every grid collapses on tablets and phones.
"""
import streamlit as st

CSS = """
<style>
:root {
  --dd-green: #1F4D3A; --dd-green-2: #2D6A4F; --dd-green-soft: #E3EDE4;
  --dd-gold: #D9A441; --dd-terra: #C8553D; --dd-grey: #A8A196;
  --dd-paper: #F6F2EA; --dd-card: #FFFDF9; --dd-line: #E7E0D2; --dd-line-2: #EFE9DD;
  --dd-ink: #1B1F1C; --dd-ink-2: #55584F; --dd-muted: #8A877D;
  --dd-serif: 'Fraunces', Georgia, 'Times New Roman', serif;
  --dd-shadow: 0 1px 2px rgba(27,31,28,0.04), 0 6px 22px rgba(27,31,28,0.05);
}

/* ---------- page frame ---------- */
[data-testid="stMainBlockContainer"] {padding: 1.6rem 2.6rem 4rem 2.6rem; max-width: 1480px;}
[data-testid="stHeader"] {background: transparent;}
h1 {letter-spacing: -0.015em; line-height: 1.12 !important;}
h2, h3 {letter-spacing: -0.01em;}

/* ---------- cards: charts, metrics, expanders, bordered containers ---------- */
[class*="st-key-card"] {background: var(--dd-card); border: 1px solid var(--dd-line) !important;
  border-radius: 18px !important; box-shadow: var(--dd-shadow); padding: 1.05rem 1.15rem 0.9rem 1.15rem !important;}
[data-testid="stMetric"] {background: var(--dd-card); border: 1px solid var(--dd-line) !important;
  border-radius: 16px !important; box-shadow: var(--dd-shadow); padding: 0.95rem 1.1rem !important;}
[data-testid="stMetricLabel"] p {font-size: 0.84rem !important; font-weight: 600; color: var(--dd-ink-2);
  overflow-wrap: normal !important; word-break: keep-all !important; hyphens: none;}
[data-testid="stMetricLabel"] *, [data-testid="stMetricDelta"] * {
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
[data-testid="stMetricValue"] {font-family: var(--dd-serif); font-variant-numeric: tabular-nums;
  letter-spacing: -0.01em; color: var(--dd-ink);}
[data-testid="stMetric"] [data-testid="stIconMaterial"] {color: var(--dd-green);}
[data-testid="stExpander"] details {background: var(--dd-card); border: 1px solid var(--dd-line);
  border-radius: 14px; box-shadow: var(--dd-shadow);}
[data-testid="stExpander"] summary p {font-weight: 600;}
[data-testid="stTable"] td {font-variant-numeric: tabular-nums;}
[data-testid="stDataFrame"] {border-radius: 12px; overflow: hidden;}

.dd-card-title {font-family: var(--dd-serif); font-size: 1.12rem; font-weight: 600; line-height: 1.3;
  color: var(--dd-ink); margin: 0.1rem 0 0.1rem 0.15rem;}

/* ---------- buttons ---------- */
[data-testid="stBaseButton-primary"] {box-shadow: 0 6px 16px rgba(31,77,58,0.22); font-weight: 600;}
[data-testid="stBaseButton-secondary"] {background: var(--dd-card);}

/* ---------- page header: breadcrumb, title, lead, chips ---------- */
.dd-eyebrow {font-size: 0.78rem; font-weight: 500; color: var(--dd-muted); margin: 0 0 -0.35rem 0;}
.dd-eyebrow b {color: var(--dd-green); font-weight: 600;}
.dd-lead {font-size: 1.06rem; line-height: 1.6; color: var(--dd-ink-2); max-width: 60rem; margin: 0.15rem 0 0.55rem 0;}
.dd-chips {display: flex; flex-wrap: wrap; gap: 0.45rem; margin: 0.1rem 0 0.9rem 0;}
.dd-chip {display: inline-flex; align-items: center; gap: 0.35rem; font-size: 0.8rem; font-weight: 500;
  color: var(--dd-ink-2); background: var(--dd-card); border: 1px solid var(--dd-line); border-radius: 999px;
  padding: 0.28rem 0.75rem;}
.dd-chip.q {background: var(--dd-green-soft); border-color: #CFE0D2; color: var(--dd-green);}
.dd-chip svg {width: 14px; height: 14px; stroke: currentColor;}

/* ---------- "In short" ---------- */
.dd-short {background: var(--dd-card); border: 1px solid var(--dd-line); border-left: 5px solid var(--dd-green);
  border-radius: 16px; padding: 0.95rem 1.3rem 0.75rem 1.3rem; margin: 0.2rem 0 1.1rem 0; box-shadow: var(--dd-shadow);}
.dd-short-title {font-size: 0.72rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase;
  color: var(--dd-green); margin-bottom: 0.35rem;}
.dd-short ul {margin: 0; padding-left: 1.1rem;}
.dd-short li {font-size: 1rem; line-height: 1.55; margin-bottom: 0.28rem; color: var(--dd-ink);}
.dd-short li::marker {color: var(--dd-gold);}

/* ---------- hero (overview) ---------- */
.dd-hero {position: relative; overflow: hidden; color: #F4EFE4; border-radius: 22px;
  background: radial-gradient(120% 140% at 100% 0%, #2F6B50 0%, #1F4D3A 42%, #15352A 100%);
  padding: 2.3rem 2.6rem 2.1rem 2.6rem; margin-bottom: 1.5rem; box-shadow: 0 18px 40px rgba(21,53,42,0.25);}
.dd-hero::after {content: ""; position: absolute; right: -80px; top: -80px; width: 320px; height: 320px;
  border-radius: 50%; border: 1px solid rgba(233,196,106,0.25);}
.dd-hero .dd-eyebrow {color: #E9C46A; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.14em;
  text-transform: uppercase; margin: 0 0 0.75rem 0;}
.dd-hero .dd-hero-title {font-family: var(--dd-serif); font-size: 3.1rem; line-height: 1.05; font-weight: 600;
  letter-spacing: -0.02em; margin: 0;}
.dd-hero .dd-hero-lead {font-size: 1.12rem; line-height: 1.6; color: #CFE0D6; max-width: 56rem; margin: 0.9rem 0 0 0;}
.dd-hero .dd-hero-meta {display: flex; flex-wrap: wrap; gap: 0.45rem; margin-top: 1.15rem;}
.dd-hero .dd-hero-meta span {font-size: 0.8rem; color: #E8F0EA; background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.14); border-radius: 999px; padding: 0.25rem 0.75rem;}

/* ---------- section titles ---------- */
.dd-section {font-family: var(--dd-serif); font-size: 1.55rem; font-weight: 600; letter-spacing: -0.01em;
  margin: 1.7rem 0 0.15rem 0; color: var(--dd-ink);}
.dd-section-sub {color: var(--dd-ink-2); font-size: 0.98rem; margin: 0 0 0.85rem 0;}

/* ---------- action cards ---------- */
.dd-cards {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; margin: 0.4rem 0;}
.dd-card {background: var(--dd-card); border: 1px solid var(--dd-line); border-radius: 18px; box-shadow: var(--dd-shadow);
  padding: 1.1rem 1.2rem 1.1rem 1.2rem; display: flex; flex-direction: column; gap: 0.35rem; position: relative;
  min-height: 21rem;}
@media (max-width: 1100px) {.dd-card {min-height: 0;}}
.dd-card::before {content: ""; position: absolute; left: 1.2rem; right: 1.2rem; top: 0; height: 4px;
  border-radius: 0 0 6px 6px; background: var(--c);}
.dd-card-head {display: flex; justify-content: space-between; align-items: center; margin-top: 0.25rem;}
.dd-card-name {font-family: var(--dd-serif); font-size: 1.3rem; font-weight: 600; color: var(--dd-ink);}
.dd-card-budget {font-size: 0.68rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
  color: var(--c); background: color-mix(in srgb, var(--c) 12%, white); border-radius: 999px; padding: 0.2rem 0.6rem;}
.dd-card-big {font-family: var(--dd-serif); font-size: 2.15rem; font-weight: 600; line-height: 1.1;
  font-variant-numeric: tabular-nums; color: var(--dd-ink);}
.dd-card-small {font-size: 0.88rem; color: var(--dd-ink-2); line-height: 1.45;}
.dd-card-bar {height: 8px; background: var(--dd-line-2); border-radius: 99px; overflow: hidden; margin: 0.3rem 0 0.1rem 0;}
.dd-card-bar > div {height: 100%; background: var(--c); border-radius: 99px;}
.dd-card-do {font-size: 0.9rem; line-height: 1.5; border-top: 1px solid var(--dd-line-2); padding-top: 0.6rem; margin-top: 0.25rem;}

/* ---------- numbered steps ---------- */
.dd-steps {display: flex; flex-direction: column; gap: 0.8rem;}
.dd-step {display: flex; gap: 0.9rem; align-items: flex-start; background: var(--dd-card); border: 1px solid var(--dd-line);
  border-radius: 16px; padding: 0.9rem 1.1rem; box-shadow: var(--dd-shadow);}
.dd-step-n {flex: 0 0 2.1rem; height: 2.1rem; border-radius: 50%; background: var(--dd-green); color: #F4EFE4;
  font-family: var(--dd-serif); font-weight: 600; display: flex; align-items: center; justify-content: center;}
.dd-step-t {font-weight: 700; font-size: 1rem; margin-bottom: 0.15rem;}
.dd-step-d {font-size: 0.92rem; color: var(--dd-ink-2); line-height: 1.5;}
.dd-step-d b {color: var(--dd-ink);}

/* ---------- strategy card (customer groups) ---------- */
.dd-strategy {background: var(--dd-card); border: 1px solid var(--dd-line); border-radius: 18px; box-shadow: var(--dd-shadow);
  padding: 1.15rem 1.2rem 0.6rem 1.2rem;}
.dd-strategy-tag {display: inline-block; font-size: 0.72rem; font-weight: 700; color: #6B4E12; background: #F6E3B4;
  border-radius: 999px; padding: 0.22rem 0.7rem; margin-bottom: 0.55rem;}
.dd-strategy-title {font-family: var(--dd-serif); font-size: 1.45rem; font-weight: 600; margin: 0 0 0.25rem 0;}
.dd-strategy-sub {font-size: 0.9rem; color: var(--dd-ink-2); margin-bottom: 0.8rem;}
.dd-strategy-box {background: #F8F4EB; border: 1px solid var(--dd-line-2); border-radius: 12px; padding: 0.7rem 0.85rem;
  margin-bottom: 0.6rem;}
.dd-strategy-box b {display: block; font-size: 0.86rem; margin-bottom: 0.15rem;}
.dd-strategy-box span {font-size: 0.86rem; color: var(--dd-ink-2); line-height: 1.45;}
.dd-strategy-row {display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem;}

/* ---------- split bars ---------- */
.dd-split {display: flex; flex-direction: column; gap: 0.85rem; padding: 0.2rem 0 0.4rem 0;}
.dd-split-top {display: flex; justify-content: space-between; gap: 0.6rem; font-size: 0.88rem;}
.dd-split-top b {font-weight: 600;}
.dd-split-top span {color: var(--dd-ink-2); white-space: nowrap; font-variant-numeric: tabular-nums;}
.dd-split-bar {height: 10px; background: var(--dd-line-2); border-radius: 99px; overflow: hidden; margin-top: 0.3rem;}
.dd-split-bar > div {height: 100%; border-radius: 99px;}

/* ---------- customer table ---------- */
.dd-table-wrap {overflow-x: auto;}
.dd-table {width: 100%; border-collapse: collapse; font-size: 0.9rem; min-width: 760px;}
.dd-table th, .dd-table td {border: none !important; background: transparent;}
.dd-table th {font-size: 0.7rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--dd-muted);
  text-align: left; padding: 0.6rem 0.7rem; border-bottom: 1px solid var(--dd-line) !important;}
.dd-table th.r, .dd-table td.r {text-align: right;}
.dd-table td {padding: 0.75rem 0.7rem; border-bottom: 1px solid var(--dd-line-2) !important; vertical-align: middle;
  font-variant-numeric: tabular-nums;}
.dd-table tr:last-child td {border-bottom: none !important;}
.dd-table tr:hover td {background: #FBF8F1;}
.dd-rank {display: inline-flex; width: 1.9rem; height: 1.9rem; border-radius: 50%; align-items: center;
  justify-content: center; background: var(--dd-green-soft); color: var(--dd-green); font-weight: 700; font-size: 0.8rem;}
.dd-id {font-weight: 700;}
.dd-money {font-family: var(--dd-serif); font-weight: 600; font-size: 1.02rem;}
.dd-pill {display: inline-block; font-size: 0.75rem; font-weight: 700; border-radius: 999px; padding: 0.18rem 0.6rem;
  background: color-mix(in srgb, var(--c) 14%, white); color: var(--c); border: 1px solid color-mix(in srgb, var(--c) 30%, white);}
.dd-score {display: inline-block; font-size: 0.75rem; font-weight: 700; border-radius: 8px; padding: 0.18rem 0.5rem;
  background: #F6E3B4; color: #6B4E12; letter-spacing: 0.04em;}
.dd-dot {display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 0.35rem; vertical-align: middle;}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {font-size: 0.7rem; font-weight: 700;
  letter-spacing: 0.1em; text-transform: uppercase; color: var(--dd-muted);}
[data-testid="stSidebarNavLink"] {border-radius: 10px;}
[data-testid="stSidebarNavLink"][aria-current="page"] {background: var(--dd-green) !important;}
[data-testid="stSidebarNavLink"][aria-current="page"] span {color: #F4EFE4 !important;}

/* ---------- responsive: laptop, tablet, phone ---------- */
/* Columns react to the width of the content area (not the screen), so they also wrap when
   the sidebar is open on a tablet: each column needs at least ~300px, the rest goes to the next row. */
[data-testid="stMainBlockContainer"] {container-type: inline-size;}
@container (max-width: 860px) {
  [data-testid="stHorizontalBlock"] {flex-wrap: wrap !important; row-gap: 1rem;}
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {flex: 1 1 300px !important; min-width: 300px !important;}
  .dd-card {min-height: 0;}
  .dd-hero .dd-hero-title {font-size: 2.4rem;}
}
@media (max-width: 1280px) {
  [data-testid="stMainBlockContainer"] {padding-left: 1.8rem; padding-right: 1.8rem;}
  [data-testid="stMetricValue"] {font-size: 1.6rem !important;}
}
@media (max-width: 1100px) {
  .dd-cards {grid-template-columns: repeat(2, minmax(0, 1fr));}
}
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] {padding: 1rem 0.9rem 3rem 0.9rem;}
  h1 {font-size: 2rem !important;}
  .dd-hero {padding: 1.5rem 1.3rem; border-radius: 18px;}
  .dd-hero .dd-hero-title {font-size: 2.1rem;}
  .dd-hero .dd-hero-lead {font-size: 1rem;}
  .dd-cards {grid-template-columns: 1fr;}
  .dd-section {font-size: 1.3rem;}
  .dd-strategy-row {grid-template-columns: 1fr;}
  [class*="st-key-card"] {padding: 0.8rem 0.75rem 0.7rem 0.75rem !important;}
}
</style>
"""


def apply() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
