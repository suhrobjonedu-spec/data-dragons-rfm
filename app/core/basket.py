"""Market basket analysis (stretch goal): which products are bought together?

For two products A and B:
  support    = share of all invoices that contain both A and B
  confidence = share of invoices with A that also contain B   (A -> B)
  lift       = confidence / share of invoices that contain B
               lift > 1 means A and B appear together more often than chance.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse


def product_pairs(tx: pd.DataFrame, top_n_products: int = 400, min_together: int = 30) -> pd.DataFrame:
    """Count product pairs inside the same invoice for the most popular products."""
    lines = tx[["Invoice", "StockCode"]].drop_duplicates()
    n_invoices = lines["Invoice"].nunique()
    if n_invoices == 0:
        return pd.DataFrame()

    popular = lines["StockCode"].value_counts().head(top_n_products).index
    lines = lines[lines["StockCode"].isin(popular)]

    # Invoice x product matrix of 0/1, stored sparsely (most cells are 0)
    inv_codes, inv_index = pd.factorize(lines["Invoice"])
    prod_codes, prod_index = pd.factorize(lines["StockCode"].astype(str))
    matrix = sparse.csr_matrix(
        (np.ones(len(lines), dtype=np.int32), (inv_codes, prod_codes)),
        shape=(len(inv_index), len(prod_index)),
    )
    together = (matrix.T @ matrix).tocoo()          # pair counts (product x product)
    item_count = np.asarray(matrix.sum(axis=0)).ravel()

    keep = (together.row < together.col) & (together.data >= min_together)
    a, b, n_ab = together.row[keep], together.col[keep], together.data[keep]
    if len(n_ab) == 0:
        return pd.DataFrame()

    pairs = pd.DataFrame({
        "CodeA": prod_index[a],
        "CodeB": prod_index[b],
        "Together": n_ab,
        "InvoicesA": item_count[a],
        "InvoicesB": item_count[b],
    })
    pairs["Support"] = pairs["Together"] / n_invoices
    pairs["ConfidenceAtoB"] = pairs["Together"] / pairs["InvoicesA"]
    pairs["ConfidenceBtoA"] = pairs["Together"] / pairs["InvoicesB"]
    pairs["Lift"] = pairs["ConfidenceAtoB"] / (pairs["InvoicesB"] / n_invoices)

    names = (tx[["StockCode", "Description"]].drop_duplicates("StockCode")
             .assign(StockCode=lambda d: d["StockCode"].astype(str))
             .set_index("StockCode")["Description"].astype(str))
    pairs["ProductA"] = pairs["CodeA"].map(names)
    pairs["ProductB"] = pairs["CodeB"].map(names)
    pairs.attrs["n_invoices"] = int(n_invoices)
    return pairs.sort_values("Lift", ascending=False).reset_index(drop=True)


def cross_sell_opportunity(pairs_row: pd.Series, tx: pd.DataFrame, uptake: float = 0.05) -> dict:
    """Revenue if `uptake` of the invoices that have A but not B also add B."""
    a_only = int(pairs_row["InvoicesA"] - pairs_row["Together"])
    b_lines = tx[tx["StockCode"].astype(str) == pairs_row["CodeB"]]
    avg_b_line = float(b_lines["Revenue"].mean()) if len(b_lines) else 0.0
    return {
        "invoices_a_only": a_only,
        "avg_b_line": avg_b_line,
        "extra_revenue": a_only * uptake * avg_b_line,
    }


def suggest_for_customer(pairs: pd.DataFrame, bought_codes: set[str], n: int = 5,
                         min_lift: float = 2.0) -> pd.DataFrame:
    """'Next best product': products often bought together with what this customer already buys,
    but that the customer has never ordered.

    For a pair (A, B) where the customer buys A but never B, the score is the confidence A -> B
    (share of all orders with A that also contain B). Each suggestion keeps its strongest reason.
    """
    if pairs.empty or not bought_codes:
        return pd.DataFrame(columns=["Suggested product", "Because they buy", "Confidence", "Lift"])
    strong = pairs[pairs["Lift"] >= min_lift]
    forward = strong[strong["CodeA"].isin(bought_codes) & ~strong["CodeB"].isin(bought_codes)]
    reverse = strong[strong["CodeB"].isin(bought_codes) & ~strong["CodeA"].isin(bought_codes)]
    candidates = pd.concat([
        pd.DataFrame({"Code": forward["CodeB"], "Suggested product": forward["ProductB"],
                      "Because they buy": forward["ProductA"], "Confidence": forward["ConfidenceAtoB"],
                      "Lift": forward["Lift"]}),
        pd.DataFrame({"Code": reverse["CodeA"], "Suggested product": reverse["ProductA"],
                      "Because they buy": reverse["ProductB"], "Confidence": reverse["ConfidenceBtoA"],
                      "Lift": reverse["Lift"]}),
    ])
    if candidates.empty:
        return candidates.drop(columns="Code")
    best = (candidates.sort_values("Confidence", ascending=False)
            .drop_duplicates("Code").head(n).reset_index(drop=True))
    return best.drop(columns="Code")
