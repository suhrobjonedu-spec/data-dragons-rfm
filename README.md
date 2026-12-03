# Know Your Best Customers — Customer Segment Explorer

**Team 3 · Data Dragons** · Programming for Business Analytics (400244-001) · Final group project

**Team:** Inoyatov Nuriddin Jobir ugli (team lead) · Shokirov Suhrobjon Kobiljon ugli · Mamaragimov Shukhrat Akmalovich

![CI](https://github.com/suhrobjonedu-spec/data-dragons-rfm/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%E2%80%933.13-blue)
![Streamlit](https://img.shields.io/badge/app-Streamlit-ff4b4b)

> **The client's question.** A UK online giftware retailer that sells mainly to wholesalers has **one budget** for
> loyalty rewards and win-back e-mails. *Who deserves which?*

**Our answer in one line:** give the loyalty budget to the 2,074 Champions and Loyal Customers (36% of customers,
82% of revenue), the win-back budget to *Can't Lose Them* first and *At Risk* second, cheap automated e-mails to the
newer customers, and nothing paid to *Lost* — and we show, with a back-test and a chi-square test, that these segments
would have picked the right customers six months in advance.

**Live demo:** <https://data-dragons-rfm.streamlit.app/>

![Overview](docs/screenshots/home.png)

---

## Key results (full period, all markets)

| Finding | Number |
|---|---|
| Clean data | 997,159 order lines · 39,251 orders · 5,839 customers · £19.04M revenue |
| Q1 Peak season | **November** (1.8× an average month); September–November = 37% of revenue |
| Q2 Markets and products | UK = 85% of revenue; Ireland, Netherlands, Germany lead abroad; top 10 of 4,680 products = 8% |
| Q3 Segments | Champions = 21% of customers → **68%** of revenue |
| Q4 Top 20% of customers bring | **77%** of customer revenue |
| Q5 Cohort retention | only **23%** of a new cohort buys again the next month (23% / 25% after 2 / 3 months) |
| K-means (required method) | k = 4 (elbow 3–4, silhouette 0.36); 66% same action as the rules, ARI 0.42; 97% stable on unseen customers |
| **Back-test** (segment on data before 10 Jun 2011, check the next 6 months) | **90%** of Champions came back vs **17%** of Lost; Champions brought 73% of the next 6 months' revenue |
| **Chi-square test** (segment × came back) | χ² = 1,297, p < 0.001, Cramér's V = 0.51 (very strong link) |
| Natural win-back | 39% of lapsed customers came back with no campaign → judge campaigns against a hold-out group |
| Segment migration (6 months) | 68% of Champions stayed Champions; **30% of Loyal Customers slid into win-back segments** – the early-warning group |
| Value of the 5 recommendations | ≈ £536K a year (£230K–£842K under conservative/optimistic assumptions) |

---

## What is in the repository

| Deliverable (handbook §1.1) | Where | Status |
|---|---|---|
| 1. Jupyter notebook | [`notebook/data_dragons_rfm.ipynb`](notebook/data_dragons_rfm.ipynb) — runs top to bottom (checked in CI) | ✅ |
| 2. Interactive app | [`app/`](app) — Streamlit, 10 pages told as a story (answer → evidence → plan), filters, KPIs, 25+ charts, CSV/Excel downloads | ✅ |
| 3. Short report (4–6 pages) | `report.pdf` — outline and figures ready: [`docs/report_outline.md`](docs/report_outline.md), [`reports/figures/`](reports/figures) | ✍️ team writes |
| 4. Slide deck (12 min) | `slides.pdf` — plan and demo script: [`docs/slides_outline.md`](docs/slides_outline.md) | ✍️ team writes |
| 5. AI use log | `ai_log.pdf` — draft: [`docs/ai_log.md`](docs/ai_log.md) | ✍️ team completes |
| 6. Contribution sheet | [`docs/contribution_sheet.md`](docs/contribution_sheet.md) | ✍️ team fills in and signs |
| Q&A preparation | [`docs/qa_prep.md`](docs/qa_prep.md) — likely questions and where the answer is in the code | 📌 |
| Presentation guide | [`docs/presentation_guide.md`](docs/presentation_guide.md) — minute by minute: who says what, where, and which rubric points it earns | 📌 |
| Demo video (backup) | [`docs/demo/walkthrough.mp4`](docs/demo/walkthrough.mp4) — 5-minute narrated walkthrough of every page (English voice-over) | ✅ |

### Minimum analysis standard (handbook §1.3) — where each item is

| Requirement | Where |
|---|---|
| ≥ 6 cleaning steps with a log (step, reason, rows before/after) | 11 steps — `app/core/cleaning.py`, notebook §2, app *Data, method & glossary* |
| ≥ 5 business questions | Q1–Q5 in the notebook §3 and in the app (see the table on *Data, method & glossary*) |
| ≥ 10 charts, ≥ 5 types, titles, axis labels, one-sentence takeaway | Notebook: 18 charts, 12 types, a computed takeaway under each; app: a takeaway under every chart |
| merge / pivot_table / melt | `pd.merge` (notebook Q3), `pivot_table` (cohorts, seasonality, revenue by action), `melt` (notebook Q1, Q3) |
| Time-based analysis | `resample("MS")` + `rolling(3)` (Q1) |
| Own function applied to the data | `score_1_to_5()` and `assign_segment()` in `app/core/rfm.py` (and every cleaning step) |
| One step beyond description | K-means (scikit-learn) with elbow + silhouette, compared with the rules; **plus** a chi-square test (SciPy) |
| ≥ 3 recommendations with a number and an impact | 5 recommendations — notebook §7 and the app's *Overview* |
| matplotlib, seaborn and ≥ 2 interactive Plotly charts | Notebook (matplotlib + seaborn static, 2 Plotly); the app is all Plotly |
| Stretch goals | Products bought together (support, confidence, lift) and an LLM button that drafts a segment e-mail |

---

## The app (brief → app)

The sidebar reads as a story. **Overview** gives the answer in four action groups; then
**1 · Know the customers** (Customer groups, Customer profile), **2 · Sales patterns** (Sales & seasons,
Repeat buying), **3 · Check the groups** (Algorithm check with K-means, Proof: 6 months later) and
**4 · Take action** (Budget plan & AI e-mail, Product bundles). **Data, method & glossary** explains every
term in plain English. The look follows the team's Stitch design: warm paper background, deep forest green, Fraunces serif headings, white cards with soft shadows; it adapts to laptop, tablet and phone widths. Each page opens with an *In short* box with the key numbers; the method details sit
in a *How this is calculated* panel below it.


| Brief requirement | Where in the app |
|---|---|
| Choose a **segment, country and date range** | Sidebar: date range + market + countries; segment pills on *Customer groups* |
| Segment's **size, revenue share, average order value** | KPI cards on *Customer groups* |
| ≥ 4 charts incl. **segment comparison** and **cohort heatmap** | *Customer groups*: comparison, cohort heatmap, customer scatter, revenue by group, rule grid, Pareto, treemap |
| **Table of top customers** in the chosen segment | *Customer groups* (10–100 rows) |
| **Download filtered data as CSV** | Customers, order lines, cohorts, clusters, pairs, budget plan, back-test, cleaning log |
| Required method: K-means, elbow, compare with rules | *Algorithm check (K-means)*: elbow + silhouette, k slider, profiles, Sankey, crosstab, agree/disagree, stability |
| Does it work? | *Proof: 6 months later*: segment on the past, score the next 6 months, chi-square test, segment migration |
| One customer before a call | *Customer profile*: scores, segment, cluster, monthly spend, favourite products, **what to offer next** |
| The client's decision | *Budget plan & AI e-mail*: splits one budget between rewards and win-back by return per £1; **Excel campaign pack** with one customer list per action |
| How sure are the impacts? | *Overview*: each recommendation with a conservative–optimistic range |
| Stretch 1 / 2 | *Product bundles* · *AI e-mail* (Claude via the Anthropic API; works offline with a template) |

<table>
<tr>
<td><img src="docs/screenshots/segments.png" alt="Customer groups"></td>
<td><img src="docs/screenshots/backtest.png" alt="Back-test and chi-square"></td>
</tr>
<tr>
<td><img src="docs/screenshots/kmeans.png" alt="K-means clustering"></td>
<td><img src="docs/screenshots/customer.png" alt="Customer profile"></td>
</tr>
</table>

---

## Run it

Python 3.11, 3.12 or 3.13.

### 1. Install (once)

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

(`requirements.txt` is what the app needs; `requirements-dev.txt` adds pytest and the notebook runner.)

### 2. Data

The cleaned file `data/processed/transactions_clean.parquet` (7 MB) is included, so the app and the notebook run
straight away. To rebuild it from the original data:

1. Download `online+retail+ii.zip` from <https://archive.ics.uci.edu/dataset/502/online+retail+ii> and put
   `online_retail_II.xlsx` in `data/raw/`.
2. Run `python scripts/prepare_data.py` (about a minute; prints the cleaning log). The notebook also re-runs the full
   cleaning when it finds the raw file.

### 3. Start the app

```bash
.venv/bin/streamlit run app/app.py
```

Then open <http://localhost:8501>. (Windows: `.venv\Scripts\streamlit run app\app.py`.)

### 4. Open the notebook

```bash
.venv/bin/python -m jupyter nbconvert --to notebook --execute notebook/data_dragons_rfm.ipynb --output /tmp/check.ipynb
```

or open `notebook/data_dragons_rfm.ipynb` in Jupyter / VS Code and *Run All* (about 20 seconds). The static charts are
also saved as PNG files in `reports/figures/` for the report and the slides.

### 5. Tests

```bash
.venv/bin/python -m pytest
```

39 tests: the scoring function, the segment grid, RFM values, every cleaning step on a small hand-made table, cohorts,
product-pair lift, K-means (finds 4 known groups, stable), the back-test, the chi-square test and segment migration, the budget planner, the Excel campaign pack, next-best-product suggestions,
the e-mail brief, checks on the real cleaned file, and every app page running without errors. GitHub Actions runs the
tests and the notebook on every push.

### 6. AI e-mail (optional)

Without a key the button gives a template e-mail built from the same numbers. To use Claude, either paste an Anthropic
API key into the field on the page (kept only for that browser session), copy `.streamlit/secrets.toml.example` to
`.streamlit/secrets.toml` and put the key there, or set the environment variable `ANTHROPIC_API_KEY`.

Claude receives only the numbers shown under *"What we send to Claude"* and is told not to invent facts. The request
streams, uses low effort (a short writing task) and the API's server-side fallback (`fallbacks="default"`), so a
declined request is retried on a fallback model.

### 7. Deploy free on Streamlit Community Cloud

1. On <https://share.streamlit.io> → *Create app* → choose this repository, branch and main file `app/app.py`.
2. *Advanced settings* → Python 3.13; optional *Secrets* → `ANTHROPIC_API_KEY = "..."`.
3. The app is live at <https://data-dragons-rfm.streamlit.app/>; put the link and a QR code on the first slide.

The world map on *Sales & seasons* loads its outlines from the Plotly CDN, so it needs an internet connection;
every other chart works offline. Record a 1-minute screen video of the demo as a backup for presentation day.

---

## Project structure

```
app/
  app.py              entry point: page navigation + global filters
  core/               analysis code (no Streamlit) - used by the app, the notebook and the tests
    config.py         paths, segment grid, colours
    cleaning.py       11-step cleaning pipeline + cleaning log
    rfm.py            RFM table, score_1_to_5(), assign_segment(), Pareto
    clustering.py     K-means: features, elbow, silhouette, naming, comparison, stability
    validation.py     back-test (segment on the past, score the next 6 months), chi-square test, segment migration
    export.py         Excel campaign pack (plan + one customer list per action)
    cohort.py         cohort tables (pivot_table) and average retention
    basket.py         product pairs: support, confidence, lift; next-best product per customer
    insights.py       recommendations + budget planner
    llm.py            Claude e-mail drafting + offline template
    charts.py         all Plotly charts (one visual style)
  ui/                 Streamlit helpers: cached data, sidebar filters, KPI cards, chart cards
  views/              one file per page
notebook/             data_dragons_rfm.ipynb (the analysis, executed)
reports/figures/      PNG charts exported by the notebook (for the report and slides)
data/
  processed/          transactions_clean.parquet, cleaning_log.csv
  raw/                online_retail_II.xlsx (download, git-ignored)
docs/                 report and slide outlines, AI log draft, contribution sheet, Q&A prep, screenshots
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

**RFM.** Recency = days from the last order to the day after the window; Frequency = number of invoices; Monetary =
total revenue. `score_1_to_5()` gives quintile scores where equal values always get equal scores (rank method "min";
important because a third of customers ordered once). FM = average of F and M (rounded half up). `assign_segment()`
maps (R, FM) to 8 segments with a monotonic grid:

| R \ FM | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | New Customers | Potential Loyalists | Potential Loyalists | Champions | Champions |
| **4** | New Customers | Potential Loyalists | Potential Loyalists | Loyal Customers | Champions |
| **3** | Need Attention | Need Attention | Need Attention | Loyal Customers | Loyal Customers |
| **2** | Lost | At Risk | At Risk | Can't Lose Them | Can't Lose Them |
| **1** | Lost | Lost | At Risk | Can't Lose Them | Can't Lose Them |

Segments roll up into four actions: **Reward** (Champions, Loyal), **Win back** (Can't Lose Them, At Risk),
**Nurture** (Potential Loyalists, New, Need Attention), **Let go** (Lost).

**K-means.** `log1p` (R, F, M are heavily skewed) → `StandardScaler` → K-means (`n_init=10`, `random_state=42`) for
k = 1…10. The elbow bends at k = 3–4; of those two, k = 4 has the higher silhouette (0.36 vs 0.35), and its four
clusters line up with the four actions. Agreement with the rules is measured three ways: crosstab/Sankey, share of
customers whose action matches their cluster's action (66%), and the adjusted Rand index (0.42). Stability
(train/test idea for an unsupervised model): fit on 80% of customers, assign the other 20% → 97% land in the same
cluster as with the full model. Main disagreement: K-means puts about 500 low-spend *At Risk* customers with *Lost*,
so the costly win-back offer should go first to the At Risk customers in the lapsed high-value cluster.

**Back-test and chi-square.** Pick a cut-off date (default 10 Jun 2011), build the RFM segments from the orders
before it only, and record who ordered in the next 6 months. A chi-square test of independence
(`scipy.stats.chi2_contingency`) on the 8 × 2 table *segment × came back* tests H0 "the return rate is the same in
every segment"; Cramér's V measures the strength. Smallest expected count = 62 (the test's condition, ≥ 5, holds).

**Cohorts.** Cohort = month of the first order (full history); cell = share of the cohort that ordered k months later;
cells not yet observable stay empty; averages are weighted by cohort size.

**Bought together.** Sparse invoice × product matrix of the 400 most-ordered products; pair counts = XᵀX; support,
confidence and lift.

---

## Design notes

* One visual system for every chart (`app/core/charts.py`, and the same palette in the notebook): one y-axis per
  chart, thin marks, hairline grid, a one-sentence takeaway under every chart, numbers behind charts in expanders.
* **Colour follows meaning:** forest green = Reward, terracotta = Win back, gold = Nurture, grey = Let go — the same on every page,
  including the K-means clusters (coloured by the action most of their customers get). Heatmaps and the map use a
  single blue ramp (light = low, dark = high).
* KPI cards only show an arrow when the number is a real change; context notes ("of revenue") have none.

## Limitations

* Partial cancellations (e.g. 6 of 12 units returned) cannot be matched to their order line.
* Guest checkouts (22.7% of lines, 13.5% of revenue) have no Customer ID and cannot be segmented.
* The data starts in December 2009, so the Dec 2009 cohort includes long-standing customers.
* December 2011 is partial (1–9 Dec); it is marked and left out of the seasonality comparison.
* RFM scores are relative to the customers in the chosen window, so segments change with filters.
* Impact estimates use stated planning assumptions, not results of real campaigns; the back-test shows 39% of
  lapsed customers return on their own, so campaigns must be measured against a hold-out group (A/B test).

## AI use

We used AI assistants (Claude) as a coding assistant and reviewer, as the course policy allows. Every number in the
app and notebook is computed from the data by code in this repository; the AI log
([`docs/ai_log.md`](docs/ai_log.md)) lists the important prompts, what we changed or rejected, and the AI mistakes we
caught.

## Data source

Chen, D. (2019). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
<https://archive.ics.uci.edu/dataset/502/online+retail+ii> — see the UCI page for the licence.
