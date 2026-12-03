# Presentation Guide — what to say, where, and which rubric points it earns

**12 minutes + 5 minutes Q&A.** Every member speaks (rubric 8). The order follows the handbook's suggested
structure (§5): client and question 1 min → data and cleaning 2 min → key findings 4 min → live demo 3 min →
recommendations and limitations 2 min.

Speakers: **Nuriddin** (Inoyatov Nuriddin Jobir ugli) = the opening, the live demo and the recommendations; **Suhrobjon** (Shokirov Suhrobjon Kobiljon ugli) = data, cleaning and the findings Q1–Q5; **Shukhrat** (Mamaragimov Shukhrat Akmalovich) = K-means, the proof and the limitations.
 The lines in quotes are a script to adapt, not to read word for word: the rubric
penalises "reads slides".

A 5-minute narrated walkthrough of the app (English voice-over), `docs/demo/walkthrough.mp4`, shows the same flow (the backup video for the demo).

---

## 0:00–1:00 · The client and the question — Nuriddin

**Rubric 1 · Business problem and questions (10).** Excellent = clear client, decision and success measure; every
step links back to a question.

**Show:** slide 1 (cover), then the app's **Overview** hero.

> "We work for the Marketing Manager of a UK online gift retailer that sells mainly to wholesalers. She has **one
> budget** for loyalty rewards and win-back e-mails and asks: *who deserves which?*
> Our success measure: every customer gets exactly one action, the split is backed by numbers, and we can show
> the groups would have picked the right customers in the past.
> We answer the five questions from the brief, use K-means as the required method, and turn it into a budget plan."

**Headline number to say first:** "21% of our customers bring 68% of the revenue."

---

## 1:00–3:00 · The data and how we cleaned it — Suhrobjon

**Rubric 2 · Data cleaning (10).** Excellent = 6+ steps in a cleaning-log table with reasons and row counts,
sensible handling of missing values and outliers, useful new columns.

**Show:** slide 3 (cleaning bar chart), or the app's **Data, method & glossary → Cleaning log**.

> "The raw file has 1,067,371 order lines in two Excel sheets. We logged **11 cleaning steps**, each with a reason
> and the rows before and after. The three that matter most:
> one — the two sheets overlap on 1–9 December 2010, so 22,523 lines would have been counted twice;
> two — some orders were **cancelled in full**, for example 80,995 paper craft birds. If we had only deleted the
> 'C' invoices, £673K of sales that never happened would still count;
> three — 22.7% of lines have **no customer ID**. They are real sales, so they stay in the sales totals, but they
> cannot be segmented. After cleaning: 997,159 lines and 5,839 customers."

**New columns:** Revenue, InvoiceMonth, IsGuest. **Outliers:** the huge cancelled orders. **Missing values:** guest
checkouts are flagged, not deleted.

---

## 3:00–7:00 · Key findings, 4–5 charts — Suhrobjon (Q1–Q5), then Shukhrat (model)

**Rubric 3 · Analysis depth (15)** = all questions answered; merge/reshape, time-based analysis and an own function
used well; results checked for sense.
**Rubric 5 · Visualisation (15)** = 10+ charts, 5+ types, titles, axis labels, one-line takeaway each, 2+ interactive
Plotly charts.

| Time | Speaker | Show | Say (the number is the point) | Technique to name |
|---|---|---|---|---|
| 3:00 | Suhrobjon | Slide 4 / **Customer groups** | "Every customer gets an R, F and M score from 1 to 5 with **our own function** `score_1_to_5()`; the rule grid turns the scores into 8 segments and 4 actions." (Q3) | own function |
| 3:45 | Suhrobjon | Slide 2 / Overview | "**The top 20% of customers bring 77% of revenue**; Champions are 21% of customers and 68% of revenue." (Q4) | Pareto |
| 4:15 | Suhrobjon | Slide 5 / **Sales & seasons** | "Sales peak every **November**, 1.8× an average month; September–November is 37% of the year. So campaigns go out in **late August**." (Q1) | `resample("MS")` + `rolling(3)` |
| 4:45 | Suhrobjon | **Sales & seasons** map | "The UK is 85% of revenue; Ireland, the Netherlands and Germany lead abroad; the top 10 of 4,680 products are only 8%." (Q2) | |
| 5:00 | Suhrobjon | Slide 6 / **Repeat buying** | "Only **23%** of new customers order again the next month — most are lost after the first order." (Q5) | `pivot_table` |
| 5:30 | Shukhrat | Slide 7 / **Algorithm check** | "K-means groups customers without our rules. The elbow and the silhouette both point to **4 clusters**; **66%** of customers get the same action, and **97%** of customers the model never saw land in the same cluster." | scikit-learn K-means |
| 6:15 | Shukhrat | Slide 8 / **Proof: 6 months later** | "We grouped customers using only orders before 10 June 2011 and checked the next 6 months: **90% of Champions came back, 17% of Lost**. A chi-square test says this is not chance (p < 0.001)." | SciPy chi-square |
| 6:45 | Shukhrat | Slide 9 / migration | "Early warning: **30% of Loyal Customers** slid into a win-back segment within 6 months." | |

**Rubric 4 · Required model (10).** Excellent = method set up correctly, result and its limits explained in plain
words, result used in a recommendation. Say all three:
- *Set-up:* "log(1+x), then StandardScaler, so a few huge wholesalers do not dominate; k from the elbow, checked
  with the silhouette."
- *Plain words:* "K-means has no accuracy because there are no right answers to compare with, so we measured
  agreement with the rules (66%) and stability on unseen customers (97%), and added the back-test."
- *Limits:* "You must choose k, it assumes round groups of similar size, and it depends on scaling."
- *Used in a recommendation:* "About 500 low-spend At Risk customers sit with Lost, so the costly win-back offer
  goes first to Can't Lose Them."

**Where the visualisation evidence is:** the notebook has 18 charts in 12 types, each with a computed takeaway; two
are interactive Plotly charts (§6). In the app every chart has a takeaway under it.

---

## 7:00–10:00 · Live demo — Nuriddin

**Rubric 6 · Interactive app (15)**, which also decides the **Best App** award. Excellent = runs without errors; 3+
working filters that update the KPIs and 4+ charts; the extra page from the brief works; CSV download works;
deployed online or demoed live smoothly.

Follow these steps exactly and practise them with a timer.

1. **Overview (20 s).** "The answer in four cards." Click **See the Win back customers**.
2. **Customer groups (50 s).** "The KPIs the brief asks for: size, revenue share, average order value." Click the
   **Champions** pill: everything updates. In the sidebar, switch **Market → International**: the filters work on
   every page. Scroll to **Top customers** and click **Download … (CSV)**.
3. **Proof: 6 months later (30 s).** Move the cut-off slider: "the ranking holds."
4. **Customer profile (20 s).** "What an account manager sees before a call — and *What to offer next*."
5. **Budget plan & AI e-mail (60 s).** Set the budget to £50,000: "the plan funds segments by return per £1."
   Click **Download the campaign pack (Excel)**. Draft the e-mail for *Can't Lose Them* and point to
   **What we send to Claude**: "only our numbers — it cannot invent facts."

**Before the presentation:** open the deployed link 15 minutes early, because the free app sleeps. Keep a laptop
running `streamlit run app/app.py` as a backup, and keep the walkthrough video ready.

---

## 10:00–12:00 · Recommendations and limitations — Nuriddin, then Shukhrat

**Rubric 7 · Insights and recommendations (10).** Excellent = 3+ specific, actionable recommendations, each backed
by a number and an estimated business impact.

**Show:** slide 10 / the Overview's **What to do**.

| # | Recommendation | Number behind it | Estimated impact (range) |
|---|---|---|---|
| 1 | Loyalty rewards for Champions + Loyal (2,074 customers) | 82% of revenue | ≈ £335K a year (£134K–£537K) |
| 2 | Win-back: Can't Lose Them first, then At Risk | 395 + 830 customers; 39% return on their own | ≈ £89K (£45K–£134K) |
| 3 | Launch campaigns in August–September | November = 1.8× an average month | ≈ £68K (£34K–£103K) |
| 4 | Second-order onboarding within 30 days | Only 23% come back after one month | ≈ £27K (£11K–£43K) |
| 5 | Bundles of products bought together | 20 strong pairs, lift up to 42× | ≈ £16K (£6K–£26K) |

> "Together about **£536K a year**. These are planning assumptions, so we show a range and recommend a **10%
> hold-out group** — because 39% of lapsed customers came back with no e-mail at all."

**Limitations (Shukhrat, 30 s):** assumed uplifts; guest checkouts (13.5% of revenue) cannot be segmented; partial returns
cannot be matched; one retailer over two years. **Close:** "Reward the 2,074 who carry the business. Win back the
395 we can't lose."

---

## 12:00–17:00 · Q&A — everybody

**Rubric 8 · Presentation and Q&A (10)** = members answer questions about their own code, model and results.
**Rubric 9 · Code quality and AI log (5)** = the notebook runs top to bottom, the README explains how to run it, and
the AI log is honest and names an AI mistake that was caught.

- Each member owns one area (see `docs/contribution_sheet.md`) and can open its file and explain it.
- The likely questions and short answers are in `docs/qa_prep.md`. Practise in pairs without notes.
- If asked about AI: "We used Claude as a coding assistant and reviewer. Our AI log lists the prompts, what we
  changed, and the AI mistakes we caught — for example the wrong cluster colours in a chart and a recommendation
  total that mixed yearly and two-year figures."

## Bonus (up to +5)

Both stretch goals work, so point them out: the **product pairs** (Product bundles page) and the **LLM e-mail
button** (Budget plan & AI e-mail page).
