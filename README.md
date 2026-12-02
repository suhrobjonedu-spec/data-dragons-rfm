# Know Your Best Customers — Customer Segment Explorer

**Team 3 · Data Dragons** · Programming for Business Analytics (400244-001) · Final group project

An interactive Streamlit app that answers the Marketing Manager's question:

> *We have one budget for loyalty rewards and win-back e-mails. Who deserves which?*

Data: **Online Retail II** (UCI Machine Learning Repository) — every transaction of a UK online
giftware retailer that sells mainly to wholesalers, 1 Dec 2009 – 9 Dec 2011 (both years used).
Required method: **K-means clustering** (scikit-learn) on scaled R, F and M values.

---

## Key results (full period, all markets)

| Finding | Number |
|---|---|
| Clean data | 997,159 order lines · 39,251 orders · 5,839 customers · £19.04M revenue |
| Top 20% of customers bring | **77%** of customer revenue (Pareto) |
| Champions | 21% of customers → **68%** of revenue |
| Reward pool (Champions + Loyal) | 2,074 customers → 82% of revenue |
| Win-back pool (Can't Lose Them + At Risk) | 1,225 customers |
| Month-1 repeat rate of a new cohort | **23%** (flat at 19–25% for 12 months) |
| Peak season | **November** (1.8× an average month); Sep–Nov = 37% of revenue |
| K-means | k = 4 (elbow 3–4, silhouette 0.36) → 4 clusters that map to the 4 actions; 66% action agreement with the rules, ARI 0.42, 97% stable on unseen customers |

The app's **Executive summary** page turns these into five recommendations, each with a number from
the data and an estimated impact (all numbers update with the filters).

---

## What the app does (brief → app)

| Brief requirement | Where |
|---|---|
| Choose a **segment, country and date range** | Sidebar: date range (months) + market + countries; segment pills on *Segment explorer* |
| Segment's **size, revenue share, average order value** | KPI cards on *Segment explorer* |
| ≥ 4 charts incl. **segment comparison** and **cohort heatmap** | *Segment explorer*: segment comparison, cohort heatmap, customer scatter, revenue by group, rule grid, Pareto curve, treemap |
| **Table of top customers** in the chosen segment | *Segment explorer* (10–100 rows) |
| **Download filtered data as CSV** | Customers, order lines, cohorts, clusters, pairs, budget plan, cleaning log |
| Q1 monthly sales, `resample`, peak season | *Sales & seasonality* (3-month rolling average, year-on-year lines) |
| Q2 countries and products | *Sales & seasonality* (world map, top countries, top products, weekday × hour) |
| Q3 RFM, own scoring function, segments | `score_1_to_5()` and `assign_segment()` in `app/core/rfm.py`; *Segment explorer* |
| Q4 top-20% share | Pareto curve + KPI |
| Q5 cohort retention 1/2/3 months, heatmap | *Cohort retention* (built with `pivot_table`) |
| Required method: K-means, elbow, compare with rules | *K-means clustering*: elbow + silhouette, k slider, profiles, small multiples, Sankey, crosstab, agree/disagree text, train/test stability check |
| Stretch 1: products bought together | *Bought together*: support, confidence, lift, product look-up, bundle value |
| Stretch 2: LLM button drafting a marketing e-mail | *Budget planner & AI e-mail*: Claude (Anthropic API), works offline with a template |
| The client's decision | *Budget planner*: splits one budget between rewards and win-back by return per £1 |

---

## Run it

### 1. Install (once)

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### 2. Data

The cleaned file `data/processed/transactions_clean.parquet` (7 MB) is included, so the app runs
straight away. To rebuild it from the original data:

1. Download `online+retail+ii.zip` from
   <https://archive.ics.uci.edu/dataset/502/online+retail+ii> and put `online_retail_II.xlsx` in `data/raw/`.
2. Run `python scripts/prepare_data.py` (about a minute; prints the cleaning log).

### 3. Start the app

```powershell
.venv\Scripts\streamlit run app\app.py
```

Then open <http://localhost:8501>.

### 4. Tests

```powershell
.venv\Scripts\python -m pytest
```

27 tests: the scoring function, the segment grid, RFM values, every cleaning step on a small
hand-made table, cohorts, product-pair lift, K-means (finds 4 known groups, stable), the budget
planner, the e-mail brief, checks on the real cleaned file, and every app page running without errors.

### 5. AI e-mail (optional)

Without a key the button gives a template e-mail built from the same numbers. To use Claude, either

* paste an Anthropic API key into the field on the page (kept only for that browser session), or
* copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put the key there, or
* set the environment variable `ANTHROPIC_API_KEY`.

Model: `claude-opus-5-5`, streamed, low effort (short writing task), with the API's server-side
fallback switched on (`fallbacks="default"`) so a declined request is retried on a fallback model.
Claude receives only the numbers shown under *"What we send to Claude"* and is told not to invent facts.

### 6. Deploy free on Streamlit Community Cloud

1. Push this folder to a GitHub repository (the raw Excel file is git-ignored; the 7 MB parquet is committed).
2. On <https://share.streamlit.io> → *Create app* → choose the repository, main file `app/app.py`.
3. Optional: *Advanced settings → Secrets* → `ANTHROPIC_API_KEY = "..."`.

---

## Project structure

```
app/
  app.py              entry point: page navigation + global filters
  core/               analysis code (no Streamlit) - used by the app, the tests and the notebook
    config.py         paths, segment grid, colours
    cleaning.py       11-step cleaning pipeline + cleaning log
    rfm.py            RFM table, score_1_to_5(), assign_segment(), Pareto
    clustering.py     K-means: features, elbow, silhouette, naming, comparison, stability
    cohort.py         cohort tables (pivot_table) and average retention
    basket.py         product pairs: support, confidence, lift
    insights.py       recommendations + budget planner
    llm.py            Claude e-mail drafting + offline template
    charts.py         all Plotly charts (one visual style)
  ui/                 Streamlit helpers: cached data, sidebar filters, KPI cards, chart cards
  views/              one file per page
data/
  processed/          transactions_clean.parquet, cleaning_log.csv
  raw/                online_retail_II.xlsx (download, git-ignored)
scripts/prepare_data.py
tests/
```

---

## Method

**Cleaning (11 steps, logged with rows before/after).**

| Step | Cleaning step | Rows before | Rows after | Removed |
|---:|---|---:|---:|---:|
| 1 | Standardise text fields (85123a → 85123A, EIRE → Ireland) | 1,067,371 | 1,067,371 | 0 |
| 2 | Use one description per product | 1,067,371 | 1,067,371 | 0 |
| 3 | Remove overlap between the two sheets (1–9 Dec 2010 is in both) | 1,067,371 | 1,044,848 | 22,523 |
| 4 | Remove exact duplicate lines | 1,044,848 | 1,033,034 | 11,814 |
| 5 | Remove orders that were later cancelled in full (e.g. 80,995 "paper craft birds") | 1,033,034 | 1,026,701 | 6,333 |
| 6 | Remove cancellation lines (invoice starts with "C") | 1,026,701 | 1,007,597 | 19,104 |
| 7 | Remove non-positive quantities (stock write-offs) | 1,007,597 | 1,004,204 | 3,393 |
| 8 | Remove zero or negative prices | 1,004,204 | 1,001,579 | 2,625 |
| 9 | Remove non-product codes (postage, fees, manual adjustments, vouchers) | 1,001,579 | 997,159 | 4,420 |
| 10 | Add Revenue, InvoiceMonth, IsGuest | 997,159 | 997,159 | 0 |
| 11 | Set guest checkouts aside for customer analysis (kept for sales totals) | 997,159 | 770,398 | 226,761 |

**RFM.** Recency = days from the last order to the day after the window; Frequency = number of
invoices; Monetary = total revenue. `score_1_to_5()` gives quintile scores where equal values always
get equal scores (rank method "min"; important because a third of customers ordered once).
FM = average of F and M (rounded half up). `assign_segment()` maps (R, FM) to 8 segments with a
monotonic grid:

| R \ FM | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | New Customers | Potential Loyalists | Potential Loyalists | Champions | Champions |
| **4** | New Customers | Potential Loyalists | Potential Loyalists | Loyal Customers | Champions |
| **3** | Need Attention | Need Attention | Need Attention | Loyal Customers | Loyal Customers |
| **2** | Lost | At Risk | At Risk | Can't Lose Them | Can't Lose Them |
| **1** | Lost | Lost | At Risk | Can't Lose Them | Can't Lose Them |

Segments roll up into four actions: **Reward** (Champions, Loyal), **Win back** (Can't Lose Them,
At Risk), **Nurture** (Potential Loyalists, New, Need Attention), **Let go** (Lost).

**K-means.** `log1p` (R, F, M are heavily skewed) → `StandardScaler` → K-means (`n_init=10`,
`random_state=42`) for k = 1…10. The elbow bends at k = 3–4; of those two, k = 4 has the higher
silhouette (0.36 vs 0.35), and its four clusters line up with the four actions. Agreement with
the rules is measured three ways: crosstab/Sankey, share of customers whose action matches their
cluster's action (66%), and the adjusted Rand index (0.42). Stability (train/test idea for an
unsupervised model): fit on 80% of customers, assign the other 20% → 97% land in the same cluster as
with the full model. Main disagreement: K-means puts about 500 low-spend *At Risk* customers with
*Lost*, so the costly win-back offer should go first to the At Risk customers in the lapsed
high-value cluster.

**Cohorts.** Cohort = month of the first order (full history); cell = share of the cohort that
ordered k months later; cells not yet observable stay empty; averages are weighted by cohort size.

**Bought together.** Sparse invoice × product matrix of the 400 most-ordered products; pair counts
= XᵀX; support, confidence and lift.

---

## Design notes

* One visual system for every chart (`app/core/charts.py`): one y-axis per chart, thin marks,
  hairline grid, a one-sentence takeaway under every chart, numbers behind charts in expanders.
* Colour follows meaning: blue = Reward, orange = Win back, aqua = Nurture, grey = Let go — the
  same on every page. These three hues come from a colour-blind-checked palette and pass the
  all-pairs check, so they are safe even in scatter plots. Heatmaps and the map use a single blue
  ramp (light = low, dark = high).

## Limitations

* Partial cancellations (e.g. 6 of 12 units returned) cannot be matched to their order line.
* Guest checkouts (22.7% of lines, 13.5% of revenue) have no Customer ID and cannot be segmented.
* The data starts in December 2009, so the Dec 2009 cohort includes long-standing customers.
* December 2011 is partial (1–9 Dec); it is marked and left out of the seasonality comparison.
* RFM scores are relative to the customers in the chosen window, so segments change with filters.
* Impact estimates use stated planning assumptions, not results of real campaigns (A/B test them).

## Data source

Chen, D. (2019). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
<https://archive.ics.uci.edu/dataset/502/online+retail+ii> — see the UCI page for the licence.
