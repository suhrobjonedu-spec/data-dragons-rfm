"""Back-test: do the segments predict what customers do next?

The segments are built from the past, so the fair test is to go back in time:
1. pretend today is the cut-off date (for example 9 June 2011) and build the
   RFM segments from the orders before it only;
2. look at the next 6 months (the "future" the model never saw) and record
   who ordered again and how much they spent;
3. compare the segments: if the rules are useful, Champions should come back
   far more often and spend far more than Lost customers.

A chi-square test (SciPy) checks whether "segment" and "came back" are related
or whether the differences could be chance.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

from .config import SEGMENT_ACTION, SEGMENTS
from .rfm import build_rfm_table

HORIZON_MONTHS = 6


def default_cutoff(data_end: pd.Timestamp, months: int = HORIZON_MONTHS) -> pd.Timestamp:
    """Cut-off date that leaves exactly `months` of data after it."""
    return (data_end.normalize() + pd.Timedelta(days=1)) - pd.DateOffset(months=months)


def backtest(tx_customers: pd.DataFrame, cutoff: pd.Timestamp,
             months: int = HORIZON_MONTHS) -> dict:
    """Segment customers on the data before `cutoff`, then score the next `months`.

    `tx_customers` must contain identified customers only (no guest rows).
    Returns the per-customer table, a per-segment summary and the chi-square test.
    """
    horizon_end = cutoff + pd.DateOffset(months=months)
    past = tx_customers[tx_customers["InvoiceDate"] < cutoff]
    future = tx_customers[(tx_customers["InvoiceDate"] >= cutoff)
                          & (tx_customers["InvoiceDate"] < horizon_end)]
    if past.empty:
        return {"customers": pd.DataFrame(), "by_segment": pd.DataFrame(), "test": None,
                "cutoff": cutoff, "horizon_end": horizon_end}

    rfm = build_rfm_table(past, snapshot_date=cutoff)
    nxt = future.groupby("CustomerID").agg(NextOrders=("Invoice", "nunique"),
                                           NextRevenue=("Revenue", "sum"))
    customers = rfm.join(nxt)
    customers[["NextOrders", "NextRevenue"]] = customers[["NextOrders", "NextRevenue"]].fillna(0)
    customers["CameBack"] = customers["NextOrders"] > 0

    by_segment = summarise_by_segment(customers)
    return {
        "customers": customers,
        "by_segment": by_segment,
        "test": chi_square_test(customers),
        "cutoff": cutoff,
        "horizon_end": horizon_end,
        "new_customers_after": int(future.loc[~future["CustomerID"].isin(rfm.index), "CustomerID"].nunique()),
    }


def segment_migration(tx_customers: pd.DataFrame, cutoff: pd.Timestamp,
                      months: int = HORIZON_MONTHS) -> dict:
    """Where did each segment move? Segment on the cut-off date vs segment `months` later.

    Both segmentations use the same rules; the later one uses all orders up to the
    end of the test period. Only customers who already existed on the cut-off date
    are counted (rows = segment then, columns = segment later).
    """
    end = cutoff + pd.DateOffset(months=months)
    before = build_rfm_table(tx_customers[tx_customers["InvoiceDate"] < cutoff], snapshot_date=cutoff)
    after_tx = tx_customers[tx_customers["InvoiceDate"] < end]
    after_snapshot = min(end, after_tx["InvoiceDate"].max().normalize() + pd.Timedelta(days=1))
    after = build_rfm_table(after_tx, snapshot_date=after_snapshot)
    counts = (pd.crosstab(before["Segment"], after.loc[before.index, "Segment"])
              .reindex(index=SEGMENTS, columns=SEGMENTS, fill_value=0))
    counts.index.name, counts.columns.name = "Segment then", "Segment later"
    row_share = counts.div(counts.sum(axis=1).replace(0, np.nan), axis=0)

    then_action = before["Segment"].astype(str).map(SEGMENT_ACTION)
    later_action = after.loc[before.index, "Segment"].astype(str).map(SEGMENT_ACTION)
    action_moves = pd.crosstab(then_action, later_action)
    return {"counts": counts, "row_share": row_share, "action_moves": action_moves,
            "stayed": float(np.trace(counts.to_numpy()) / max(counts.to_numpy().sum(), 1))}


def summarise_by_segment(customers: pd.DataFrame) -> pd.DataFrame:
    """One row per segment: how many came back and what they spent in the next period."""
    total_next = customers["NextRevenue"].sum()
    out = (
        customers.groupby("Segment", observed=False)
        .agg(Customers=("CameBack", "size"),
             CameBack=("CameBack", "sum"),
             NextRevenue=("NextRevenue", "sum"),
             PastRevenue=("Monetary", "sum"))
        .reindex(SEGMENTS)
        .fillna(0)
    )
    out["ReturnRate"] = np.where(out["Customers"] > 0, out["CameBack"] / out["Customers"].replace(0, np.nan), 0)
    out["NextRevenuePerCustomer"] = np.where(out["Customers"] > 0,
                                             out["NextRevenue"] / out["Customers"].replace(0, np.nan), 0)
    out["CustomerShare"] = out["Customers"] / out["Customers"].sum()
    out["NextRevenueShare"] = out["NextRevenue"] / total_next if total_next else 0.0
    out["Action"] = [SEGMENT_ACTION[s] for s in out.index]
    out.index.name = "Segment"
    return out


def chi_square_test(customers: pd.DataFrame) -> dict | None:
    """Chi-square test of independence: segment (8 groups) x came back (yes / no).

    H0: the share of customers who come back is the same in every segment.
    A p-value below 0.05 means the differences are too large to be chance.
    Cramer's V (0 = no link, 1 = perfect link) says how STRONG the link is.
    """
    table = pd.crosstab(customers["Segment"], customers["CameBack"])
    table = table.loc[table.sum(axis=1) > 0]
    if table.shape[0] < 2 or table.shape[1] < 2:
        return None
    chi2, p_value, dof, expected = chi2_contingency(table)
    n = table.to_numpy().sum()
    cramers_v = float(np.sqrt(chi2 / (n * (min(table.shape) - 1))))
    return {
        "chi2": float(chi2),
        "p_value": float(p_value),
        "dof": int(dof),
        "n": int(n),
        "cramers_v": cramers_v,
        "observed": table,
        "expected": pd.DataFrame(expected, index=table.index, columns=table.columns),
        "min_expected": float(expected.min()),
    }


def describe_p_value(p: float) -> str:
    """p-value in words a manager understands."""
    if p < 0.001:
        return "far below 0.05 (p < 0.001)"
    if p < 0.05:
        return f"below 0.05 (p = {p:.3f})"
    return f"above 0.05 (p = {p:.2f})"


def describe_strength(v: float) -> str:
    """Usual rule of thumb for Cramer's V."""
    if v >= 0.5:
        return "very strong"
    if v >= 0.3:
        return "strong"
    if v >= 0.1:
        return "moderate"
    return "weak"
