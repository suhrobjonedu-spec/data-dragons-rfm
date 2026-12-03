# Contribution Sheet — Team 3 · Data Dragons

*Handbook §1.1 item 6: "Who did what, signed by all members." Peer evaluation (§4.1) is checked against this sheet
**and the repository history**, so commit your own work from your own GitHub account.*

> **Check before signing.** The areas and shares below are the team's proposed split. Each member must confirm
> that they are true; change anything that is not, then sign.

## Team

| Name | Student ID | Role |
|---|---|---|
| Inoyatov Nuriddin Jobir ugli | 26200774 | Team lead · app, recommendations, live demo |
| Shokirov Suhrobjon Kobiljon ugli | 26200776 | Data cleaning · analysis Q1–Q5 · report |
| Mamaragimov Shukhrat Akmalovich | 25200608 | K-means · back-test and chi-square · AI log and tests |

## Who owns what

Each area has one owner who can explain all of its code in the Q&A, and one backup member.

| Area | Files | Owner | Backup |
|---|---|---|---|
| Streamlit app, design, filters, KPIs | `app/app.py`, `app/views/`, `app/ui/` | Nuriddin | Suhrobjon |
| Recommendations, budget planner, Excel pack, AI e-mail, bundles | `app/core/insights.py`, `export.py`, `llm.py`, `basket.py` | Nuriddin | Shukhrat |
| Data loading and cleaning (11 steps, cleaning log) | `app/core/cleaning.py`, `scripts/prepare_data.py`, notebook §1–2 | Suhrobjon | Nuriddin |
| Sales, RFM scoring, segments, Pareto, cohorts (Q1–Q5) | `app/core/rfm.py`, `app/core/cohort.py`, notebook §3 | Suhrobjon | Nuriddin |
| K-means, back-test, chi-square test, segment migration | `app/core/clustering.py`, `app/core/validation.py`, notebook §4–5 | Shukhrat | Nuriddin |
| Report (`report.pdf`) | report draft, `reports/figures/` | Suhrobjon | Shukhrat |
| Slides and live demo (`slides.pdf`) | the slide deck, `docs/presentation_guide.md`, `docs/demo/` | Nuriddin | Suhrobjon |
| AI use log (`ai_log.pdf`) | `docs/ai_log.md` | Shukhrat | Nuriddin |
| Tests and README | `tests/`, `README.md` | Shukhrat | Nuriddin |
| Deployment | Streamlit Community Cloud (data-dragons-rfm.streamlit.app) | Nuriddin | Shukhrat |

## What each member did

| Member | Main contributions | Approx. share |
|---|---|---|
| Inoyatov Nuriddin Jobir ugli | Led the project; built the Streamlit app (10 pages, design, filters, KPI cards); recommendations and budget planner; Excel campaign pack; AI e-mail; deployment; slides and live demo | 40% |
| Shokirov Suhrobjon Kobiljon ugli | Data loading and the 11-step cleaning with its log; RFM scoring function and segments; analysis of Q1–Q5 in the notebook; report | 30% |
| Mamaragimov Shukhrat Akmalovich | K-means (elbow, silhouette, comparison with the rules, stability); back-test, chi-square test and segment migration; tests; AI use log | 30% |

## Signatures

By signing, each member confirms that the tables above are accurate.

| Name | Student ID | Signature | Date |
|---|---|---|---|
| Inoyatov Nuriddin Jobir ugli | 26200774 | | |
| Shokirov Suhrobjon Kobiljon ugli | 26200776 | | |
| Mamaragimov Shukhrat Akmalovich | 25200608 | | |
