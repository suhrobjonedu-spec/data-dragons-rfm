# Report Outline — `report.pdf` (4–6 pages)

> **AI policy reminder (handbook §2).** The report must be **written by the team**. "Submitting a report written
> entirely by an LLM" is not allowed. This outline only gives the structure, the numbers to cite and the figures to use.
> Write the sentences yourselves and check every number against the notebook output.

**Format:** A4, 11 pt, about 2,000–2,500 words plus 6–8 figures. Every figure gets a number, a title and a
one-sentence takeaway in the caption. The figures are in `reports/figures/` (exported by the notebook).

---

## 1. Problem (≈ ½ page)
- The client, their decision ("one budget — who deserves which?") and the success measure.
- The five business questions and the required method (K-means), in one short list.
- *Write in your own words why this matters: the cost of rewarding the wrong customers, the revenue at risk.*

## 2. Data (≈ ½ page)
- Source and citation (Chen, 2019, UCI), period, size: 1,067,371 raw lines → 997,159 clean; 5,839 customers.
- The cleaning-log table: a short version with the 11 steps and the rows removed. **Figure:** `01_cleaning_steps.png`.
- Two decisions worth explaining: fully cancelled orders (£673K of sales that never happened) and guest checkouts
  (13.5% of revenue, kept for sales totals, left out of RFM).

## 3. Method (≈ 1 page)
- RFM definitions and the scoring function: why rank method "min".
- The R × FM rule grid → 8 segments → 4 actions. **Figure:** `06_rfm_grid.png`.
- K-means: log + scaling, elbow + silhouette → k = 4, comparison with the rules, stability check.
  **Figure:** `12_elbow_silhouette.png`.
- Back-test and chi-square: cut-off 10 Jun 2011, 6-month test period, H0, the p-value, Cramér's V.

## 4. Key findings (≈ 2 pages) — one paragraph and one figure per question
| Question | Number to cite | Figure |
|---|---|---|
| Q1 Peak season | November = 1.8× an average month; Sep–Nov = 37% of revenue | `02_monthly_revenue.png` |
| Q2 Countries and products | UK 85%; Ireland, Netherlands, Germany lead abroad; top 10 products = 8% | `04_top_countries.png` |
| Q3 Segments | Champions 21% of customers → 68% of revenue | `07_segment_shares.png` |
| Q4 Top 20% | 77% of revenue | `10_pareto.png` |
| Q5 Retention | 23% / 23% / 25% buy again after 1 / 2 / 3 months | `11_cohort_heatmap.png` |
| K-means vs rules | 66% same action, ARI 0.42, 97% stable | `14_segments_vs_clusters.png` |
| Back-test | Champions 90% vs Lost 17% came back; χ² p < 0.001, V = 0.51 | `15_backtest_return_rate.png` |

## 5. Recommendations (≈ 1 page)
Use the five recommendations printed in notebook §7. Each needs **a finding (number) → an action → an estimated impact**:
1. Loyalty rewards for Champions and Loyal Customers (≈ £335K a year if 5% more revenue is kept).
2. Win-back for Can't Lose Them first, then At Risk (≈ £89K a year at a 10% return). This is *on top of* the 39%
   who come back with no campaign, so use a hold-out group.
3. Onboarding for the second order (≈ £27K a year).
4. Start campaigns in August–September, before the November peak (≈ £68K a year at a 2% lift).
5. Bundle products that are bought together (≈ £16K a year if 5% of single-product orders add the pair).
State clearly that the impacts are planning assumptions, not measured results.

## 6. Limitations (≈ ⅓ page)
Partial returns, guest checkouts, the Dec 2009 cohort, the partial Dec 2011, relative RFM scores, assumed uplifts,
one retailer over two years. *Add one sentence on what you would do with more time, e.g. a real A/B test or a
customer-lifetime-value model.*

## Appendix (optional, does not count towards the 6 pages)
The link to the app and the repository, and the full cleaning log.
