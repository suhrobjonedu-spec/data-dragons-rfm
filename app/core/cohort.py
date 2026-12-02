"""Cohort retention (business question 5).

A cohort is the group of customers whose FIRST purchase was in the same month.
Retention in month k = share of the cohort that bought again k months later.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def month_number(dates) -> np.ndarray:
    """Turn a month into a running number (year * 12 + month) so months can be subtracted."""
    dates = pd.DatetimeIndex(dates)
    return dates.year.to_numpy() * 12 + dates.month.to_numpy()


def first_purchase_month(tx_customers: pd.DataFrame) -> pd.Series:
    """Month of each customer's first order (from the full history)."""
    return tx_customers.groupby("CustomerID")["InvoiceMonth"].min()


def cohort_tables(tx_customers: pd.DataFrame, first_month: pd.Series,
                  last_month: pd.Timestamp) -> dict:
    """Customer counts and retention per cohort (rows) and months since first purchase (columns).

    Cells that cannot be observed yet (cohort month + k is after `last_month`)
    stay empty; observable cells with nobody buying are 0.
    """
    active = tx_customers[["CustomerID", "InvoiceMonth"]].drop_duplicates()
    active = active.assign(Cohort=active["CustomerID"].map(first_month))
    active = active[active["Cohort"].notna()]
    active["MonthsSince"] = month_number(active["InvoiceMonth"]) - month_number(active["Cohort"])

    # Required technique: pivot_table (reshape long -> wide)
    counts = active.pivot_table(index="Cohort", columns="MonthsSince",
                                values="CustomerID", aggfunc="nunique")
    if counts.empty or 0 not in counts.columns:
        empty = pd.DataFrame()
        return {"counts": empty, "sizes": pd.Series(dtype=float), "retention": empty}

    counts = counts[counts[0].notna()]                        # cohorts that start in the window
    max_offset = int(month_number([last_month])[0] - month_number(counts.index).min())
    counts = counts.reindex(columns=range(0, max_offset + 1))

    # observable[c, k] is True when cohort c can already be seen k months later
    cohort_num = month_number(counts.index)[:, None]
    offsets = np.arange(counts.shape[1])[None, :]
    observable = cohort_num + offsets <= month_number([last_month])[0]
    counts = counts.fillna(0).where(observable)

    sizes = counts[0]
    retention = counts.div(sizes, axis=0)
    return {"counts": counts, "sizes": sizes, "retention": retention}


def average_retention(counts: pd.DataFrame, max_offset: int = 12) -> pd.Series:
    """Size-weighted average retention per month offset, using only the cohorts
    that are old enough to be observed at that offset."""
    if counts.empty:
        return pd.Series(dtype=float, name="Retention")
    sizes = counts[0]
    result = {}
    for k in range(1, max_offset + 1):
        if k not in counts.columns:
            break
        observed = counts[k].notna()
        if not observed.any():
            break
        result[k] = counts.loc[observed, k].sum() / sizes[observed].sum()
    return pd.Series(result, name="Retention", dtype=float)
