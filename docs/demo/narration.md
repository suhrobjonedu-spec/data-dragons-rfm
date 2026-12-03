# Walkthrough narration (English, male voice-over)

Read this over `walkthrough.mp4`; each line starts at the time shown. About 300 seconds in total.

| Time | Section | Narration |
| --- | --- | --- |
| 0:00 | 1/10 Overview — the answer first | The app answers one question from the client: one budget — who gets a loyalty reward and who gets a win-back e-mail? The sidebar reads like a story: Overview to 1 Know the customers to 2 Sales patterns to 3 Check the groups to 4 Take action. |
| 0:10 | 1/10 Four groups, four actions | Reward is 36% of customers but 82% of revenue to loyalty budget. Win back to win-back e-mails. Nurture to low-cost automated e-mails. Let go to no paid budget. The colour of a group means the same thing on every page. |
| 0:22 | 1/10 At a glance | £19.0M revenue · the top 20% of customers bring 77% of it · and in our back-test 90% of Champions came back within 6 months. Below: why the budget follows this split, and how we know the groups are right. |
| 0:32 | 1/10 How we know the groups are right | Three steps: 1) score every customer on recency, frequency and spend, 2) let K-means check the groups without our rules, 3) test the groups on what customers really did in the next 6 months. |
| 0:43 | 1/10 Five recommendations | Five recommendations worth about £536K a year (£230K–£842K depending on the assumptions). Each one has a finding to action to estimated impact; the bar shows the conservative–optimistic range. |
| 0:53 | 1/10 From a card to its customers | Every card has a button that opens its customers. Let’s click “See the Win back customers”. |
| 1:00 | 2/10 Customer groups — Q3 and Q4 | The page opens with the Win back segments (At Risk, Can’t Lose Them) selected. Every page starts with an “In short” box: the 2–3 key findings with numbers. Method details sit in a collapsible panel. |
| 1:10 | 2/10 The brief’s KPIs | Required by the brief: the selected segment’s size, revenue share and average order value. Click any segment pill and every number and chart updates. |
| 1:20 | 2/10 Value map + action strategy | Left: the segment value map — tile size = revenue (or customers), colour = action. Right: the action strategy for the chosen segment, with a button that drafts the e-mail with AI. |
| 1:30 | 2/10 Required charts | Also required by the brief: the segment comparison (share of customers to share of revenue ) and the cohort heatmap. Below them: revenue vs customer split and monthly revenue by group. |
| 1:40 | 2/10 Top customers + CSV download | The best customers in the selection with their country, last order, orders, spend, segment and RFM score — and the brief’s download filtered data as CSV buttons. |
| 1:50 | 3/10 Customer profile — one customer | What an account manager opens before a call: the customer’s R, F, M scores, segment, K-means cluster and monthly spend. Search by Customer ID. |
| 2:00 | 3/10 What to offer next | Products that other customers usually buy together with this customer’s products, but this customer has never ordered — ready-made ideas for the next e-mail or call. |
| 2:10 | 4/10 Sales & seasons — Q1 and Q2 | Sales peak every November (1.8× an average month); September–November bring 37% of the year. So the campaigns should go out in late August–September. |
| 2:20 | 4/10 Time-based analysis | Required technique: monthly revenue with resample("MS") and a 3-month rolling average. Further down: the country map and the top products (Q2). |
| 2:30 | 5/10 Repeat buying — Q5 cohorts | Only 23% of new customers order again the next month. Each heatmap row is a first-purchase month; each column is months later. Built with pivot_table. |
| 2:41 | 6/10 Algorithm check — the required method | K-means groups the same customers without knowing our rules. Result: 4 groups, 66% of customers get the same action as from the rules, and 97% stay in their group on unseen data. |
| 2:51 | 6/10 Choosing k | The elbow bends at k = 3–4 and k = 4 has the higher silhouette — so 4 clusters, the same number as our four marketing actions. |
| 3:02 | 7/10 Proof — test on the future | Grouped with data up to 10 June 2011 only, then checked against the next 6 months: 90% of Champions came back, only 17% of Lost. Chi-square test: p < 0.001 — not chance. |
| 3:15 | 7/10 Another cut-off date | We moved the cut-off date three months back: the numbers are recalculated, but the ranking holds — Champions always come back most, Lost least. |
| 3:24 | 7/10 Segment migration | Where customers moved in 6 months: 68% of Champions stayed Champions, but about 30% of Loyal Customers slid into a win-back segment — the early-warning group. |
| 3:35 | 8/10 Budget plan — the client’s decision | Enter the budget and costs: the plan funds segments by return per £1, highest first. Lost customers get no paid budget. |
| 3:46 | 8/10 Change the budget to £50K | The summary, the KPI cards and the chart update at once. |
| 3:53 | 8/10 Excel campaign pack | “Download the campaign pack (Excel)”: the plan plus one customer list per action, with the customers this budget can pay for flagged — ready for the marketing team. |
| 4:04 | 8/10 AI e-mail — stretch goal | Claude only receives our numbers (see “What we send to Claude”) and is told not to invent facts. It also works without an API key — here it produced the offline template. |
| 4:15 | 9/10 Product bundles — stretch goal | Products bought in the same order far more often than chance. Lift = how many times more often (42× is very strong). These pairs are ready-made bundles and e-mail ideas. |
| 4:26 | 10/10 Data, method & glossary | Every term in plain English, the data source, the 11-step cleaning log (rows before/after), the methods and the limitations. |
| 4:41 | 10/10 Filters apply to every page | The sidebar filters (period, market, countries) change every page. Let’s choose International — all numbers are recalculated for customers outside the UK. |
| 4:51 | 10/10 Thank you | The cards now show international customers only. Run it yourself: streamlit run app/app.py to localhost:8501 · Team 3 · Data Dragons. |
