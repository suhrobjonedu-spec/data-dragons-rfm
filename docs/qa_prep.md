# Q&A Preparation — 5 minutes, any member can be asked about any line

Each answer is a starting point. Open the file it points to and make sure you can explain the code **in your own
words**. Practise in pairs: one asks, one answers without notes.

## Data and cleaning

| Likely question | Short answer | Where |
|---|---|---|
| Why did you remove whole orders and not only the "C" lines? | A "C" invoice cancels an earlier order. If we only drop the "C" line, the original order still counts as a sale (e.g. one order of 80,995 paper craft birds; £673K of such sales in total). We match each full cancellation to its order (same customer, product and quantity) and drop both. | `app/core/cleaning.py:79` |
| Why are the two sheets overlapping? | Sheet 2010-2011 starts on 1 Dec 2010, but sheet 2009-2010 already has 1–9 Dec 2010. Without step 3, those 22,523 lines would be counted twice. | `cleaning.py:65` |
| Why not delete rows without a Customer ID? | They are real sales (13.5% of revenue), so they stay in the sales totals (Q1, Q2). RFM, cohorts and clusters need a customer, so only those analyses leave them out. | `cleaning.py:184`, step 11 |
| What are POST, DOT, M, C2? | Postage (POST, DOT = dotcom postage), carriage (C2) and manual adjustments (M) — not products. Bank charges, Amazon fees, samples, tests and gift vouchers are removed too. They would distort product rankings and pairs. | `cleaning.py:133` |
| Why do you not count partial returns? | A return of 6 of 12 units has no link to its order line, so we cannot match it safely. This is a stated limitation. | README › Limitations |

## RFM and segments

| Likely question | Short answer | Where |
|---|---|---|
| How is Recency calculated? | Days between the customer's last order and the day after the last date in the window (the "snapshot date"). | `app/core/rfm.py:15` |
| Why `rank(method="min")` and not `pd.qcut`? | About a third of customers ordered once. With qcut on ranks, identical customers could get different F scores at random. With "min", equal values always share a score. | `rfm.py:56` |
| Why combine F and M into one FM score? | They are strongly correlated (more orders, more spend). A 5 × 5 grid (R × FM) is easy to explain and to act on; 125 R-F-M cells are not. | `rfm.py:76` |
| How do you know the segments are right? | We test them on the future: built on data before 10 Jun 2011, 90% of Champions and 17% of Lost came back in the next 6 months (chi-square p < 0.001). | `app/core/validation.py:31` |

## Q1–Q5 techniques

| Likely question | Short answer | Where |
|---|---|---|
| What does `resample("MS")` do? | It groups a date-indexed series into calendar months ("MS" = month start) and sums the revenue. `rolling(3).mean()` is the average of each month and the two before it. | `app/ui/state.py` › `monthly_revenue`, notebook Q1 |
| Where do you use merge / pivot_table / melt? | `pd.merge` joins order lines to segments (notebook Q3). `pivot_table` builds the cohort table and the year × month table. `melt` reshapes for seaborn's grouped bars. | notebook §3, `app/core/cohort.py:23` |
| How is cohort retention computed? | Cohort = month of a customer's first order. For each later month k: customers of the cohort who ordered in month k ÷ cohort size. Months not yet observable stay empty. | `cohort.py:23` |

## K-means (required method)

| Likely question | Short answer | Where |
|---|---|---|
| Why the log transform and the scaler? | R, F and M are very skewed (a few customers spend 100× the median). K-means uses distances, so without log + scaling, Monetary would dominate. | `app/core/clustering.py:27` |
| How did you choose k = 4? | The elbow (the point farthest from the line joining the first and last inertia points) is at 3–4. Of those, k = 4 has the higher silhouette (0.36). It also matches the four actions. | `clustering.py:48`, `:62` |
| What is inertia? What is silhouette? | Inertia: the total squared distance of customers to their cluster centre (lower = tighter). Silhouette: how much closer a customer is to its own cluster than to the next one, from −1 to 1. | notebook §4 |
| What is your model's "accuracy"? | K-means has no labels, so there is no accuracy. We measure (1) agreement with the rules: 66% same action, ARI 0.42; (2) stability: 97% of unseen customers land in the same cluster (train/test split); (3) the back-test. | `clustering.py:128`, `:167` |
| Why do the rules and K-means disagree? | The rules cut at fixed quintile boundaries; K-means draws its boundaries where the data is thin. Example: about 500 low-spend At Risk customers sit with Lost. We use that to prioritise inside the win-back group. | K-means page |
| What are K-means' limits? | You must choose k. It assumes round groups of similar size, is sensitive to scaling, and the result depends on the random start (we fix `random_state=42`, `n_init=10`). | — |

## Back-test and chi-square

| Likely question | Short answer | Where |
|---|---|---|
| What is H0? | The share of customers who come back is the same in every segment. | `validation.py:86` |
| Explain the p-value in one sentence. | If the segments made no difference, a gap this large would happen by chance far less than 1 time in 1,000. | back-test page |
| What is Cramér's V? | The strength of the link, from 0 (none) to 1 (perfect). Ours is 0.51: very strong. A p-value alone only says the link is not chance. | `validation.py:86` |
| Is the chi-square test valid here? | Its condition is an expected count of at least 5 in every cell; our smallest is 62. | back-test page |
| Could the back-test "cheat"? | No. The segments use only orders before the cut-off, and a unit test checks that nothing after it leaks in. | `tests/test_core.py` |

## Recommendations, app and AI

| Likely question | Short answer | Where |
|---|---|---|
| Where does "£335K a year" come from? | Champions + Loyal yearly revenue (£6.71M) × an assumed 5% more kept. It is a planning assumption, stated on the page; it should be tested with a hold-out group. | `app/core/insights.py:99` |
| Why a hold-out group? | The back-test shows 39% of lapsed customers come back with no campaign. Only the extra above that is the campaign's effect. | back-test page |
| How does the budget planner decide? | Expected gain per customer = yearly revenue per customer × uplift. Return per £1 = gain ÷ cost. Segments are funded from the highest return per £1 until the budget runs out. | `insights.py:238` |
| What is lift? | How many times more often two products are bought together than if they were unrelated (1 = no link). | `app/core/basket.py` |
| Can the AI e-mail invent facts? | It only gets the numbers in the brief (shown on the page). The system prompt forbids invented figures or offers, and a person must check the draft before sending. Without a key the app uses a template. | `app/core/llm.py` |
| Why is the app fast? | The cleaned data is a 7 MB parquet loaded once (`st.cache_resource`); RFM, cohorts and clusters are cached for each filter combination (`st.cache_data`). | `app/ui/state.py` |
| What is the range next to each impact? | The impact is proportional to one assumption, so we recompute it with a conservative and an optimistic value (e.g. win-back 5%–15% instead of 10%). Total: £230K–£842K a year. | `insights.py` › `ASSUMPTION_RANGE` |
| What is segment migration? | We segment customers on the cut-off date and again 6 months later and count the moves. 68% of Champions stayed; 30% of Loyal Customers slid into win-back segments, so they are the group to watch. | `app/core/validation.py` › `segment_migration` |
| How does "What to offer next" work? | It takes product pairs with lift ≥ 2 and keeps the products that customers usually buy together with this customer's products, which this customer has never ordered, ranked by confidence. | `app/core/basket.py` › `suggest_for_customer` |
| What is in the Excel campaign pack? | The plan and its assumptions, then one sheet per action with the customer list (highest spend first) and an "In budget" flag for the customers this budget can pay for. | `app/core/export.py` |
