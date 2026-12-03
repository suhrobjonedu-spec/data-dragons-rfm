# Slides and Demo Plan — 12 minutes + 5 minutes Q&A

Structure from handbook §5. **Every member speaks** (rubric 8): Nuriddin, Suhrobjon and Shukhrat. Aim for 11:30 so there is room for the demo.
One message per slide: a headline sentence with the number, one chart, and little text.

| # | Time | Speaker | Slide headline (write it as a sentence) | Visual |
|---|---|---|---|---|
| 1 | 0:00 | Nuriddin | "One budget, 5,839 customers: who deserves a reward and who a win-back e-mail?" | Title, team, QR code to the live app |
| 2 | 0:30 | Nuriddin | "21% of our customers bring 68% of the revenue." | `07_segment_shares.png` (or the app's dumbbell) |
| 3 | 1:00 | Suhrobjon | "1.07 million raw lines → 997,159 clean: 11 cleaning steps." | `01_cleaning_steps.png` + 3 key steps |
| 4 | 2:00 | Suhrobjon | "Every customer gets an R, F and M score from 1 to 5 → 8 segments → 4 actions." | `06_rfm_grid.png` |
| 5 | 3:00 | Suhrobjon | "Sales peak every November; Sep–Nov is 37% of the year." | `02_monthly_revenue.png` |
| 6 | 3:45 | Suhrobjon | "Only 23% of new customers come back the next month." | `11_cohort_heatmap.png` (crop to 12 rows) |
| 7 | 4:30 | Shukhrat | "K-means finds the same four groups on its own: 66% agree, 97% stable." | `12_elbow_silhouette.png` + `14_segments_vs_clusters.png` |
| 8 | 5:30 | Shukhrat | "Six months later, 90% of Champions came back — and 17% of Lost (p < 0.001)." | `15_backtest_return_rate.png` |
| 9 | 6:15 | Nuriddin | **Live demo** (3 min, script below) | The app |
| 10 | 9:15 | Nuriddin | "Five recommendations, each with a number and an impact." | A table: action → who → £ impact |
| 11 | 10:30 | Shukhrat | "Limitations, and how to measure the real effect: a 10% hold-out group." | 3 bullets |
| 12 | 11:15 | All | "Thank you — questions?" | Repository link + QR |

## Live demo script (3 minutes)

1. **Overview** (20 s): read the four action-group cards; click *See the Win back customers*.
2. **Customer groups** (40 s): click *Can't Lose Them* — the KPIs and charts update. Change *Market* to
   *International* to show that the filters work. Scroll to the top-customers table and click *Download CSV*.
3. **Proof: 6 months later** (40 s): move the cut-off slider. "Whenever we cut, the segments rank customers the same way."
4. **Customer profile** (20 s): pick the top customer, show the action card and *What to offer next*.
5. **Budget plan & AI e-mail** (60 s): set the budget to £30,000 and show where it goes. Pick *Can't Lose Them* →
   *Draft the e-mail*. Point to "What we send to Claude": only our numbers.

**Backup plan:** a 60-second screen recording of the same steps on a USB stick and in the slides. The app also runs
offline from a laptop (`streamlit run app/app.py`); only the world map needs internet.

## Design tips
- Use the app's colours: blue = Reward, orange = Win back, aqua = Nurture, grey = Let go.
- Make the slide headline the takeaway (for example "90% of Champions came back"), not a topic ("Back-test").
- One chart per slide, at least 18 pt text, and numbers rounded (68%, not 68.24%).
- Rehearse with a timer twice; each speaker should know the next speaker's first sentence.
