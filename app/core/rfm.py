"""RFM analysis: Recency, Frequency and Monetary value for every customer.

Business question 3: "Calculate R, F and M for each customer. Write a function that
scores each from 1 to 5 and assigns a segment."
Business question 4: "What share of revenue comes from the top 20% of customers?"
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import SEGMENT_ACTION, SEGMENT_GRID, SEGMENTS


def compute_rfm(tx: pd.DataFrame, snapshot_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Build one row per customer from transaction lines.

    Recency   = days between the customer's last order and the snapshot date
    Frequency = number of different invoices (orders)
    Monetary  = total revenue in pounds

    `tx` must contain only identified customers (no guest rows).
    The snapshot date defaults to the day after the last invoice in `tx`.
    """
    if snapshot_date is None:
        snapshot_date = tx["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)

    # One row per order first, so an order with 40 lines counts as one purchase.
    orders = (
        tx.groupby(["CustomerID", "Invoice"], observed=True)
        .agg(OrderDate=("InvoiceDate", "min"), OrderValue=("Revenue", "sum"))
        .reset_index()
    )
    rfm = orders.groupby("CustomerID").agg(
        LastPurchase=("OrderDate", "max"),
        FirstPurchase=("OrderDate", "min"),
        Frequency=("Invoice", "nunique"),
        Monetary=("OrderValue", "sum"),
    )
    rfm["Recency"] = (snapshot_date - rfm["LastPurchase"]).dt.days
    rfm["AvgOrderValue"] = rfm["Monetary"] / rfm["Frequency"]

    # A few wholesalers order from more than one country: keep their main one.
    main_country = (
        tx.groupby(["CustomerID", "Country"], observed=True)["Revenue"].sum()
        .reset_index()
        .sort_values("Revenue", ascending=False)
        .drop_duplicates("CustomerID")
        .set_index("CustomerID")["Country"]
    )
    rfm["Country"] = main_country.reindex(rfm.index).astype(str)
    return rfm[["Recency", "Frequency", "Monetary", "AvgOrderValue",
                "FirstPurchase", "LastPurchase", "Country"]]


def score_1_to_5(values: pd.Series, higher_is_better: bool = True) -> pd.Series:
    """Score a column from 1 (worst) to 5 (best) using quintiles.

    Each customer's score depends on the share of customers with a strictly
    LOWER value (rank method "min"), so customers with the same value always get
    the same score. This matters for Frequency: about a third of customers
    ordered only once, and a plain qcut on ranks would split identical
    customers into different scores at random.
    """
    if not higher_is_better:          # e.g. Recency: fewer days since the last order is better
        values = -values              # flip the sign so the best customers rank highest
    position = values.rank(method="min", pct=True)   # between 0 and 1, ties share a position
    return np.ceil(position * 5).clip(1, 5).astype(int)


def assign_segment(r_score: int, fm_score: int) -> str:
    """Look up the segment name for one (R score, FM score) pair in the grid."""
    return SEGMENT_GRID[int(r_score)][int(fm_score) - 1]


def add_scores_and_segments(rfm: pd.DataFrame) -> pd.DataFrame:
    """Add R, F, M scores (1-5), the combined FM score, segment and action."""
    out = rfm.copy()
    out["R_Score"] = score_1_to_5(out["Recency"], higher_is_better=False)
    out["F_Score"] = score_1_to_5(out["Frequency"])
    out["M_Score"] = score_1_to_5(out["Monetary"])
    # FM = average of F and M, rounded half up (2.5 -> 3), so spend counts too.
    out["FM_Score"] = np.floor((out["F_Score"] + out["M_Score"]) / 2 + 0.5).astype(int)
    out["RFM_Cell"] = (out["R_Score"].astype(str) + out["F_Score"].astype(str)
                       + out["M_Score"].astype(str))
    out["Segment"] = [assign_segment(r, fm) for r, fm in zip(out["R_Score"], out["FM_Score"])]
    out["Segment"] = pd.Categorical(out["Segment"], categories=SEGMENTS, ordered=True)
    out["Action"] = out["Segment"].map(SEGMENT_ACTION).astype(str)
    return out


def build_rfm_table(tx_customers: pd.DataFrame,
                    snapshot_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Convenience wrapper: compute RFM, then scores and segments."""
    return add_scores_and_segments(compute_rfm(tx_customers, snapshot_date))


def segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    """One row per segment: size, revenue, shares and typical behaviour."""
    total_customers = len(rfm)
    total_revenue = rfm["Monetary"].sum()
    summary = (
        rfm.groupby("Segment", observed=False)
        .agg(
            Customers=("Monetary", "size"),
            Revenue=("Monetary", "sum"),
            Orders=("Frequency", "sum"),
            AvgRecency=("Recency", "mean"),
            AvgFrequency=("Frequency", "mean"),
            AvgMonetary=("Monetary", "mean"),
        )
        .reindex(SEGMENTS)
        .fillna(0)
    )
    summary["CustomerShare"] = summary["Customers"] / total_customers if total_customers else 0
    summary["RevenueShare"] = summary["Revenue"] / total_revenue if total_revenue else 0
    summary["AvgOrderValue"] = np.where(summary["Orders"] > 0,
                                        summary["Revenue"] / summary["Orders"].replace(0, np.nan), 0)
    summary["Action"] = [SEGMENT_ACTION[s] for s in summary.index]
    summary.index.name = "Segment"
    return summary


def pareto_curve(monetary: pd.Series) -> pd.DataFrame:
    """Cumulative share of revenue against cumulative share of customers
    (customers sorted from biggest to smallest spender)."""
    values = np.sort(monetary.to_numpy())[::-1]
    n = len(values)
    if n == 0:
        return pd.DataFrame({"CustomerShare": [0.0], "RevenueShare": [0.0]})
    cum_rev = np.cumsum(values) / values.sum()
    cust_share = np.arange(1, n + 1) / n
    return pd.DataFrame({
        "CustomerShare": np.concatenate([[0.0], cust_share]),
        "RevenueShare": np.concatenate([[0.0], cum_rev]),
    })


def top_share_of_revenue(monetary: pd.Series, top_fraction: float = 0.2) -> float:
    """Share of total revenue that comes from the top `top_fraction` of customers."""
    values = np.sort(monetary.to_numpy())[::-1]
    if len(values) == 0 or values.sum() == 0:
        return 0.0
    k = max(1, int(round(len(values) * top_fraction)))
    return float(values[:k].sum() / values.sum())
