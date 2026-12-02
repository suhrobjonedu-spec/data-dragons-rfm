"""Unit tests for the analysis code (run: python -m pytest)."""
import numpy as np
import pandas as pd
import pytest
from sklearn.datasets import make_blobs

from core import basket, clustering, cohort, export, insights, llm, rfm, validation
from core.cleaning import clean_transactions
from core.config import CLEAN_PARQUET, SEGMENT_ACTION, SEGMENT_GRID, SEGMENTS


# ---------------------------------------------------------------------------
# RFM scoring
# ---------------------------------------------------------------------------
def test_scores_are_1_to_5_and_ties_share_a_score():
    values = pd.Series([1, 1, 1, 1, 2, 3, 5, 8, 13, 21])
    scores = rfm.score_1_to_5(values)
    assert scores.between(1, 5).all()
    assert scores.iloc[:4].nunique() == 1          # four customers with 1 order -> same score
    assert scores.is_monotonic_increasing          # more orders never gives a lower score
    assert scores.iloc[-1] == 5


def test_recency_score_rewards_recent_customers():
    recency = pd.Series([1, 10, 100, 300, 700])
    scores = rfm.score_1_to_5(recency, higher_is_better=False)
    assert scores.iloc[0] == 5 and scores.iloc[-1] == 1
    assert scores.is_monotonic_decreasing


def test_segment_grid_examples():
    assert rfm.assign_segment(5, 5) == "Champions"
    assert rfm.assign_segment(1, 1) == "Lost"
    assert rfm.assign_segment(2, 5) == "Can't Lose Them"
    assert rfm.assign_segment(5, 1) == "New Customers"
    assert rfm.assign_segment(3, 2) == "Need Attention"


def test_segment_grid_is_monotonic():
    """Moving to a better R or FM score must never give a worse segment."""
    goodness = {"Champions": 8, "Loyal Customers": 7, "Potential Loyalists": 6, "New Customers": 5,
                "Need Attention": 4, "Can't Lose Them": 3, "At Risk": 2, "Lost": 1}
    for r in range(1, 6):
        for fm in range(1, 6):
            here = goodness[SEGMENT_GRID[r][fm - 1]]
            if r < 5:
                assert goodness[SEGMENT_GRID[r + 1][fm - 1]] >= here
            if fm < 5:
                assert goodness[SEGMENT_GRID[r][fm]] >= here
    assert set(SEGMENT_ACTION) == set(SEGMENTS)


def _toy_transactions():
    rows = [
        # customer 1: 2 orders, last on 10 Jan
        (100, 1, "2011-01-01", 10.0), (100, 1, "2011-01-01", 5.0), (101, 1, "2011-01-10", 20.0),
        # customer 2: 1 order on 1 Jan
        (102, 2, "2011-01-01", 7.0),
        # customer 3: 3 orders
        (103, 3, "2010-12-01", 1.0), (104, 3, "2010-12-15", 1.0), (105, 3, "2011-01-05", 1.0),
    ]
    df = pd.DataFrame(rows, columns=["Invoice", "CustomerID", "InvoiceDate", "Revenue"])
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["Country"] = "United Kingdom"
    df["InvoiceMonth"] = df["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    return df


def test_compute_rfm_values():
    table = rfm.compute_rfm(_toy_transactions(), snapshot_date=pd.Timestamp("2011-01-11"))
    assert table.loc[1, "Recency"] == 1
    assert table.loc[1, "Frequency"] == 2                 # two invoices, not three lines
    assert table.loc[1, "Monetary"] == pytest.approx(35.0)
    assert table.loc[2, "Recency"] == 10
    assert table.loc[3, "Frequency"] == 3
    assert table.loc[1, "AvgOrderValue"] == pytest.approx(17.5)


def test_pareto_share():
    spend = pd.Series([80, 5, 5, 5, 5])
    assert rfm.top_share_of_revenue(spend, 0.2) == pytest.approx(0.8)
    curve = rfm.pareto_curve(spend)
    assert curve["RevenueShare"].iloc[-1] == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------
def _raw_line(invoice, code, qty, date, price, cust, sheet="Year 2010-2011", country="United Kingdom"):
    return {"Invoice": invoice, "StockCode": code, "Description": f"ITEM {code}", "Quantity": qty,
            "InvoiceDate": pd.Timestamp(date), "Price": price, "CustomerID": cust, "Country": country,
            "SourceSheet": sheet}


def test_cleaning_steps():
    raw = pd.DataFrame([
        _raw_line("500001", "85123a", 6, "2011-02-01 10:00", 2.5, 1.0, country="EIRE"),  # kept, code fixed
        _raw_line("500001", "85123a", 6, "2011-02-01 10:00", 2.5, 1.0, country="EIRE"),  # exact duplicate
        _raw_line("500002", "22000", 1000, "2011-02-02 10:00", 1.0, 2.0),                 # cancelled later
        _raw_line("C500003", "22000", -1000, "2011-02-02 10:05", 1.0, 2.0),               # the cancellation
        _raw_line("500004", "22001", -5, "2011-02-03 10:00", 0.0, np.nan),                # write-off
        _raw_line("500005", "22002", 3, "2011-02-03 11:00", 0.0, 3.0),                    # free line
        _raw_line("500006", "POST", 1, "2011-02-03 12:00", 18.0, 3.0),                    # postage
        _raw_line("500007", "22003", 2, "2010-12-05 09:00", 3.0, 4.0),                    # overlap (sheet 2)
        _raw_line("500007", "22003", 2, "2010-12-05 09:00", 3.0, 4.0, sheet="Year 2009-2010"),
        _raw_line("500008", "22004", 4, "2011-03-01 09:00", 1.5, np.nan),                 # guest, kept
    ])
    clean, log = clean_transactions(raw)
    assert len(log) >= 6
    assert set(clean["Invoice"]) == {500001, 500007, 500008}
    assert (clean["Quantity"] > 0).all() and (clean["Price"] > 0).all()
    assert "85123A" in set(clean["StockCode"].astype(str))
    assert "Ireland" in set(clean["Country"].astype(str))
    assert clean["IsGuest"].sum() == 1
    assert (log["Rows after"] <= log["Rows before"]).all()
    assert clean.loc[clean["Invoice"] == 500001, "Revenue"].iloc[0] == pytest.approx(15.0)


# ---------------------------------------------------------------------------
# Cohorts, basket, clustering, budget, e-mail
# ---------------------------------------------------------------------------
def test_cohort_retention():
    tx = _toy_transactions()
    first = cohort.first_purchase_month(tx)
    tables = cohort.cohort_tables(tx, first, pd.Timestamp("2011-01-01"))
    ret = tables["retention"]
    assert ret.loc[pd.Timestamp("2010-12-01"), 0] == pytest.approx(1.0)
    assert ret.loc[pd.Timestamp("2010-12-01"), 1] == pytest.approx(1.0)   # customer 3 came back in Jan
    assert np.isnan(ret.loc[pd.Timestamp("2011-01-01"), 1])               # not observable yet
    avg = cohort.average_retention(tables["counts"])
    assert avg[1] == pytest.approx(1.0)


def test_product_pairs_lift():
    tx = pd.DataFrame({
        "Invoice": [1, 1, 2, 2, 3, 4],
        "StockCode": ["A", "B", "A", "B", "A", "C"],
        "Description": ["Apple", "Bread", "Apple", "Bread", "Apple", "Cheese"],
        "Revenue": [1.0] * 6,
    })
    pairs = basket.product_pairs(tx, top_n_products=10, min_together=1)
    row = pairs[(pairs["CodeA"].isin(["A", "B"])) & (pairs["CodeB"].isin(["A", "B"]))].iloc[0]
    assert row["Together"] == 2
    assert row["Support"] == pytest.approx(0.5)
    conf_a_to_b = row["ConfidenceAtoB"] if row["CodeA"] == "A" else row["ConfidenceBtoA"]
    assert conf_a_to_b == pytest.approx(2 / 3)
    assert row["Lift"] == pytest.approx((2 / 3) / (2 / 4))


def test_kmeans_finds_clear_groups_and_is_stable():
    X, _ = make_blobs(n_samples=800, centers=4, cluster_std=0.6, random_state=0)
    elbow = clustering.elbow_table(X, range(1, 9))
    knee, recommended = clustering.recommend_k(elbow)
    assert recommended == 4
    assert clustering.stability_check(X, 4)["same_cluster_share"] > 0.95


def test_clusters_are_numbered_by_value():
    rfm_table = pd.DataFrame({"Recency": [5, 6, 300, 310], "Frequency": [20, 22, 1, 1],
                              "Monetary": [5000, 5200, 50, 60]})
    labels = np.array([1, 1, 0, 0])
    ordered = clustering.order_clusters_by_value(rfm_table, labels)
    assert list(ordered) == [1, 1, 2, 2]


def test_budget_plan_respects_budget():
    summary = pd.DataFrame({
        "Customers": [100, 50, 0, 0, 0, 80, 40, 200],
        "Revenue": [100000, 30000, 0, 0, 0, 20000, 30000, 5000],
    }, index=SEGMENTS)
    cost = {"Reward": 25, "Win back": 8, "Nurture": 0, "Let go": 0}
    uplift = {"Reward": 0.05, "Win back": 0.10, "Nurture": 0, "Let go": 0}
    plan = insights.plan_budget(summary, years=1.0, budget=2000, cost=cost, uplift=uplift)
    assert plan["Budget"].sum() <= 2000
    assert plan.loc[plan["Segment"] == "Lost", "Budget"].sum() == 0
    assert plan["Return per £1"].is_monotonic_decreasing


def test_email_template_and_brief_use_our_numbers():
    stats = {"segment": "At Risk", "description": "x", "goal": "bring them back", "action": "Win back",
             "customers": 830, "median_recency": 357, "median_frequency": 2, "avg_order_value": 314.0,
             "main_country": "United Kingdom", "top_products": ["Jumbo Bag Red Retrospot"]}
    brief = llm.build_brief(stats, "15% off", "Friendly", "English")
    assert "830" in brief and "£314" in brief and "15% off" in brief
    mail = llm.template_email(stats, "15% off", "Friendly")
    assert "**Subject:**" in mail and "15% off" in mail and "Jumbo Bag Red Retrospot" in mail


def test_friendly_error_for_missing_key():
    msg = llm.friendly_error(TypeError("Could not resolve authentication method"))
    assert "API key" in msg


def test_nice_name_keeps_apostrophes():
    assert insights.nice_name("POPPY'S PLAYHOUSE BEDROOM") == "Poppy's Playhouse Bedroom"


# ---------------------------------------------------------------------------
# Back-test and chi-square
# ---------------------------------------------------------------------------
def test_backtest_uses_only_the_past_and_scores_the_future():
    rows = []
    # 30 loyal customers: an order every month, also after the cut-off
    for c in range(1, 31):
        for m in range(1, 13):
            rows.append((c * 100 + m, c, f"2011-{m:02d}-05", 50.0))
    # 30 one-off customers: one order in January, never again
    for c in range(31, 61):
        rows.append((c * 100, c, "2011-01-05", 5.0))
    tx = pd.DataFrame(rows, columns=["Invoice", "CustomerID", "InvoiceDate", "Revenue"])
    tx["InvoiceDate"] = pd.to_datetime(tx["InvoiceDate"])
    tx["Country"] = "United Kingdom"

    result = validation.backtest(tx, pd.Timestamp("2011-07-01"), months=6)
    cust = result["customers"]
    assert len(cust) == 60
    # nothing after the cut-off leaks into the segment inputs
    assert cust["Frequency"].max() == 6
    assert cust.loc[1, "NextOrders"] == 6 and cust.loc[31, "NextOrders"] == 0
    assert cust.loc[range(1, 31), "CameBack"].all() and not cust.loc[range(31, 61), "CameBack"].any()
    # segment and coming back are clearly linked
    test = result["test"]
    assert test["p_value"] < 0.001
    assert 0.9 <= test["cramers_v"] <= 1.0
    assert result["by_segment"]["Customers"].sum() == 60


def test_segment_migration_rows_add_up():
    tx = pd.read_parquet(CLEAN_PARQUET) if CLEAN_PARQUET.exists() else None
    if tx is None:
        pytest.skip("run scripts/prepare_data.py first")
    customers = tx[~tx["IsGuest"]]
    cutoff = validation.default_cutoff(tx["InvoiceDate"].max())
    mig = validation.segment_migration(customers, cutoff)
    before = customers[customers["InvoiceDate"] < cutoff]["CustomerID"].nunique()
    assert mig["counts"].to_numpy().sum() == before          # every existing customer counted once
    rows = mig["row_share"].dropna(how="all").sum(axis=1)
    assert np.allclose(rows, 1.0)
    assert 0 < mig["stayed"] < 1
    # Lost customers rarely come back to the top segments
    assert mig["row_share"].loc["Lost", "Champions"] < 0.05


def test_campaign_pack_flags_the_funded_customers():
    from io import BytesIO
    toy = rfm.build_rfm_table(_toy_transactions())
    summary = rfm.segment_summary(toy)
    plan = insights.plan_budget(summary, 1.0, 1_000, {"Reward": 10, "Win back": 5, "Nurture": 0, "Let go": 0},
                                {"Reward": 0.05, "Win back": 0.1, "Nurture": 0, "Let go": 0})
    lists = export.customer_lists(toy, plan)
    assert sum(len(t) for t in lists.values()) == len(toy)              # every customer in exactly one list
    funded = plan.set_index("Segment")["Customers funded"]
    flagged = pd.concat(lists.values()).groupby("Segment")["In budget"].sum()
    for seg, n in flagged.items():
        assert n == funded.get(seg, 0)
    book = pd.read_excel(BytesIO(export.campaign_workbook(toy, plan, {"Budget": "£1,000"}, "toy")), sheet_name=None)
    assert {"Plan", "Reward", "Win back", "Nurture", "Let go"} <= set(book)


def test_recommendations_have_a_range():
    rec = insights.Recommendation("t", "f", "a", "Impact.", 100.0, key="winback").add_range()
    assert rec.low < rec.impact_value < rec.high
    assert rec.low == pytest.approx(50.0) and rec.high == pytest.approx(150.0)


def test_next_best_product_skips_what_the_customer_already_buys():
    pairs = pd.DataFrame({
        "CodeA": ["A", "A", "C"], "CodeB": ["B", "C", "D"], "ProductA": ["a", "a", "c"],
        "ProductB": ["b", "c", "d"], "ConfidenceAtoB": [0.6, 0.4, 0.9], "ConfidenceBtoA": [0.5, 0.3, 0.2],
        "Lift": [5.0, 3.0, 8.0], "Together": [50, 40, 60]})
    offer = basket.suggest_for_customer(pairs, {"A", "C"})
    assert set(offer["Suggested product"]) == {"b", "d"}       # never suggests A or C, already bought
    assert offer.iloc[0]["Suggested product"] == "d"           # highest confidence first


def test_default_cutoff_leaves_six_months():
    end = pd.Timestamp("2011-12-09 12:50")
    assert validation.default_cutoff(end) == pd.Timestamp("2011-06-10")


def test_p_value_words():
    assert "0.001" in validation.describe_p_value(1e-9)
    assert validation.describe_strength(0.51) == "very strong"
    assert validation.describe_strength(0.05) == "weak"


# ---------------------------------------------------------------------------
# Checks on the real cleaned file (skipped if it has not been built yet)
# ---------------------------------------------------------------------------
real = pytest.mark.skipif(not CLEAN_PARQUET.exists(), reason="run scripts/prepare_data.py first")


@real
def test_real_data_is_clean():
    tx = pd.read_parquet(CLEAN_PARQUET)
    assert (tx["Quantity"] > 0).all()
    assert (tx["Price"] > 0).all()
    assert tx["Invoice"].dtype.kind == "i"                       # no "C..." invoices left
    assert not tx.duplicated().any()                             # no exact duplicate lines
    # the 74,215-unit order of customer 12346 was cancelled and must be gone
    assert tx.loc[tx["CustomerID"] == 12346, "Quantity"].max() < 1000
    assert tx["InvoiceDate"].min() >= pd.Timestamp("2009-12-01")
    assert tx["InvoiceDate"].max() <= pd.Timestamp("2011-12-10")


@real
def test_real_rfm_segments_cover_everyone():
    tx = pd.read_parquet(CLEAN_PARQUET)
    table = rfm.build_rfm_table(tx[~tx["IsGuest"]])
    assert len(table) == tx["CustomerID"].nunique()
    assert table["Segment"].notna().all()
    assert table["Monetary"].sum() == pytest.approx(tx.loc[~tx["IsGuest"], "Revenue"].sum())


@real
def test_real_backtest_ranks_segments():
    tx = pd.read_parquet(CLEAN_PARQUET)
    result = validation.backtest(tx[~tx["IsGuest"]], validation.default_cutoff(tx["InvoiceDate"].max()))
    seg = result["by_segment"]
    assert seg.loc["Champions", "ReturnRate"] > seg.loc["Loyal Customers", "ReturnRate"] > seg.loc["Lost", "ReturnRate"]
    assert result["test"]["p_value"] < 0.001
    assert result["test"]["min_expected"] >= 5            # the chi-square condition holds
