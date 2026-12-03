# AI Use Log — Team 3 · Data Dragons

*Programming for Business Analytics (400244-001). Required by handbook §2; graded under rubric criterion 9.*
*Export to `ai_log.pdf` (1–2 pages) when final.*

**Tools used:** Claude (Anthropic) through Claude Code, as a coding assistant, reviewer and tutor.
**What we did not let the AI do:** invent or "fill in" data, or decide conclusions. Every number in the app, the
notebook and the report is computed by code in this repository from the UCI data, and we checked the key numbers
by hand (see "How we checked" below).

> **To the team — before submitting:** this is a draft. Section A records a Claude Code session that reviewed and
> extended the project (December 2026); keep only what is true for you and rewrite it in your own words. Add your own
> prompts from earlier work in Section B, so the log has 5–10 entries in total. Every member must be able to explain
> every change listed here (handbook §2: "You must understand and be able to explain every line you submit").

---

## A. Review and polishing session (Claude Code)

| # | What we asked | What the AI suggested / did | What we kept, changed or rejected — and why |
|---|---|---|---|
| 1 | "Study the project and the handbook. What would make it more professional?" | A gap list against the handbook: the notebook, report, slides, AI log and contribution sheet were missing; matplotlib and seaborn were not used, although §1.2 requires them; the git history had one commit. It also proposed a back-test, a chi-square test and a customer look-up page. | *Team: write which ideas you accepted and which you rejected, and why.* |
| 2 | "Fix the design and the other unfinished parts." | Design fixes: KPI cards of equal height with no ↑ arrow on context notes; colour = marketing action on every chart, K-means clusters included; a treemap without the dark frame; a readable cleaning-log table; en dashes in the UI text. | Kept. We checked each page in screenshots before and after the change. |
| 3 | Same request | **Back-test:** build the segments on the orders before 10 Jun 2011 only, then check the next 6 months. **Chi-square test** of segment × came back. | Kept. Leakage check: a unit test confirms that no order after the cut-off is used to build the segments (`tests/test_core.py::test_backtest_uses_only_the_past_and_scores_the_future`). |
| 4 | Same request | A notebook with 17 charts in matplotlib, seaborn and Plotly. Each chart has a takeaway sentence computed from the data, and the PNGs are exported for the report. | Kept. We ran it top to bottom; CI runs it on every push. |
| 5 | "Is our Claude e-mail call correct, and which model should it use?" | The call was correct: streaming, low effort, server-side fallback. It raised `max_tokens` from 4,000 to 16,000 because thinking tokens count against that limit. It kept the default model. | Kept. *Team: say whether you tested it with a real key.* |

### Where the AI was wrong — and how we caught it

1. **Wrong colours in the K-means scatter (notebook).** Seaborn gave out the colour list in the order the clusters
   first appear in the data, not in cluster order. The legend showed "C4 · Lapsed low-value" in blue (the Reward
   colour). **Caught** by looking at the exported PNG. **Fixed** with an explicit `hue_order` and a name → colour
   dictionary.
2. **Recommendation totals mixed units.** The bundle recommendation gave its impact "over the period" (2 years). The
   other four gave theirs "a year", and the notebook added all five together. **Caught** by reading the printed
   recommendations. **Fixed** by turning the bundle impact into a yearly figure (`app/core/insights.py`).
3. **A layout change hid table columns.** Making the *Segments* column wider on the Executive summary (now *Overview*) pushed
   *Customers* and *Revenue share* out of view. **Caught** in the screenshot review. **Fixed** with fixed pixel
   widths.
4. **A stray "trace 0" legend entry.** It appeared on the back-test chart after a reference line was added.
   **Caught** in the screenshot. **Fixed** by hiding the bar trace from the legend.
5. **Text bug.** The K-means page printed "561 Loyal Customers customers". **Caught** in the screenshot review and
   reworded.

---

## B. Our own prompts during development *(team to complete)*

| # | Member | Prompt (short) | What the AI suggested | What we changed or rejected, and why |
|---|---|---|---|---|
| 6 | | | | |
| 7 | | | | |
| 8 | | | | |
| 9 | | | | |
| 10 | | | | |

---

## How we checked the AI's work

- **Unit tests** (39): the scoring function, the segment grid, each cleaning step on a hand-made table, cohorts, lift,
  K-means on known groups, the back-test (no leakage), the chi-square test, and every app page.
- **Numbers checked by hand.** *Team: recompute 2–3 numbers yourselves and write them here, e.g. the Champions'
  revenue share with a pivot table in Excel, or the top-20% share.*
- **Data first.** The LLM e-mail feature only sees the numbers shown under "What we send to Claude", and the
  system prompt forbids invented facts. The app labels every draft "check every fact before sending".
