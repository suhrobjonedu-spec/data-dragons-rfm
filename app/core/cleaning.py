"""Data cleaning pipeline for the Online Retail II dataset.

Every step is a small function. `clean_transactions()` runs them in order and
records a cleaning-log row (step, reason, rows before, rows after) for each one,
which is shown in the app and saved to data/processed/cleaning_log.csv.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

# Stock codes that are not merchandise: postage, fees, manual adjustments,
# bank charges, samples, test items and gift vouchers (prepaid credit).
NON_PRODUCT_CODES = {
    "POST", "DOT", "C2", "C3", "M", "D", "S", "B", "BANK CHARGES", "AMAZONFEE",
    "CRUK", "ADJUST", "ADJUST2", "TEST001", "TEST002", "PADS", "GIFT",
}
GIFT_VOUCHER_PREFIX = "GIFT_0001_"

# Country names as recorded -> standard names (used for the map and filters).
COUNTRY_FIX = {
    "EIRE": "Ireland",
    "RSA": "South Africa",
    "USA": "United States",
    "Korea": "South Korea",
}

SHEET_OVERLAP_END = pd.Timestamp("2010-12-10")   # sheet 2 repeats 1-9 Dec 2010


def load_raw_excel(xlsx_path: Path) -> pd.DataFrame:
    """Read both yearly sheets and stack them into one table."""
    sheets = pd.read_excel(
        xlsx_path,
        sheet_name=None,                       # None = read every sheet
        dtype={"Invoice": str, "StockCode": str, "Description": str, "Country": str},
        engine="openpyxl",
    )
    frames = []
    for sheet_name, frame in sheets.items():
        frame = frame.copy()
        frame["SourceSheet"] = sheet_name
        frames.append(frame)
    raw = pd.concat(frames, ignore_index=True)
    return raw.rename(columns={"Customer ID": "CustomerID"})


# ---------------------------------------------------------------------------
# Individual cleaning steps
# ---------------------------------------------------------------------------
def standardise_text(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Upper-case product codes, trim descriptions, fix country names."""
    out = df.copy()
    old_codes = out["StockCode"].astype(str)
    out["StockCode"] = old_codes.str.strip().str.upper()
    out["Description"] = out["Description"].str.strip().str.upper()
    out["Country"] = out["Country"].replace(COUNTRY_FIX)
    changed_codes = int((old_codes != out["StockCode"]).sum())
    changed_countries = int(df["Country"].isin(COUNTRY_FIX.keys()).sum())
    return out, (f"{changed_codes:,} product codes changed case (e.g. 85123a -> 85123A); "
                 f"{changed_countries:,} country names standardised (EIRE -> Ireland, RSA, USA, Korea)")


def remove_sheet_overlap(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """The 2010-2011 sheet starts on 1 Dec 2010, but the 2009-2010 sheet already
    contains 1-9 Dec 2010. Drop those days from the second sheet."""
    in_overlap = (df["SourceSheet"] == "Year 2010-2011") & (df["InvoiceDate"] < SHEET_OVERLAP_END)
    return df[~in_overlap], f"{int(in_overlap.sum()):,} lines dated 1-9 Dec 2010 were in both sheets"


def remove_exact_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Drop lines that repeat every field (same invoice, product, qty, time, price, customer)."""
    key = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "CustomerID", "Country"]
    dup = df.duplicated(subset=key, keep="first")
    return df[~dup], f"{int(dup.sum()):,} repeated lines removed"


def remove_fully_cancelled_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Remove original order lines that were later cancelled in full.

    A cancellation line (invoice starting with "C") cancels an earlier line when
    it has the same customer and product and exactly the opposite quantity.
    Without this step, e.g. customer 16446's 80,995 "paper craft birds"
    (£168k, cancelled 12 minutes later) would count as a real sale.
    """
    is_cancel = df["Invoice"].str.startswith("C")
    cancels = df[is_cancel & df["CustomerID"].notna() & (df["Quantity"] < 0)]
    originals = df[~is_cancel & df["CustomerID"].notna() & (df["Quantity"] > 0)]

    cancel_keys = cancels[["CustomerID", "StockCode", "Quantity", "InvoiceDate"]].copy()
    cancel_keys["Quantity"] = -cancel_keys["Quantity"]          # make it positive to match
    cancel_keys = cancel_keys.rename(columns={"InvoiceDate": "CancelDate"})
    cancel_keys["CancelID"] = range(len(cancel_keys))

    candidates = (
        originals[["CustomerID", "StockCode", "Quantity", "InvoiceDate", "Revenue_tmp"]]
        .assign(OriginalIndex=originals.index)
        .merge(cancel_keys, on=["CustomerID", "StockCode", "Quantity"], how="inner")
    )
    candidates = candidates[candidates["InvoiceDate"] <= candidates["CancelDate"]]
    # Each cancellation cancels the most recent matching order before it,
    # and each order line can be cancelled only once.
    matched = (
        candidates.sort_values("InvoiceDate")
        .drop_duplicates("CancelID", keep="last")
        .drop_duplicates("OriginalIndex", keep="first")
    )
    to_drop = matched["OriginalIndex"].unique()
    value = matched["Revenue_tmp"].sum()
    return df.drop(index=to_drop), (f"{len(to_drop):,} order lines matched to a full cancellation "
                                    f"(£{value:,.0f} of sales that never happened)")


def remove_cancellation_lines(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Drop the cancellation/return lines themselves (invoice starts with "C")."""
    is_cancel = df["Invoice"].str.startswith("C")
    return df[~is_cancel], f"{int(is_cancel.sum()):,} cancellation lines removed"


def remove_non_positive_quantity(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Negative quantities outside cancellations are stock write-offs ("damages", "lost")."""
    bad = df["Quantity"] <= 0
    return df[~bad], f"{int(bad.sum()):,} stock write-off lines (quantity <= 0)"


def remove_non_positive_price(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Zero-price lines are free samples or adjustments; negative prices are bad-debt entries."""
    bad = df["Price"] <= 0
    return df[~bad], f"{int(bad.sum()):,} lines with price <= 0"


def remove_non_product_codes(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Drop postage, fees, manual adjustments, test items and gift vouchers."""
    codes = df["StockCode"]
    bad = codes.isin(NON_PRODUCT_CODES) | codes.str.startswith(GIFT_VOUCHER_PREFIX)
    top = codes[bad].value_counts().head(5)
    examples = ", ".join(f"{c} ({n:,})" for c, n in top.items())
    return df[~bad], f"{int(bad.sum()):,} non-product lines, e.g. {examples}"


def unify_descriptions(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Some products have several spellings. Use the most common one per code."""
    out = df.copy()
    most_common = (
        out.dropna(subset=["Description"])
        .groupby("StockCode")["Description"]
        .agg(lambda s: s.value_counts().index[0])
    )
    before = out.groupby("StockCode")["Description"].nunique()
    out["Description"] = out["StockCode"].map(most_common).fillna(out["Description"])
    n_products = int((before > 1).sum())
    return out, f"{n_products:,} products had more than one description"


def add_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Add useful new columns."""
    out = df.copy()
    out["Revenue"] = out["Quantity"] * out["Price"]
    out["InvoiceMonth"] = out["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    out["IsGuest"] = out["CustomerID"].isna()
    out["Invoice"] = pd.to_numeric(out["Invoice"], errors="raise").astype("int64")
    out["CustomerID"] = out["CustomerID"].astype("Int64")
    return out, "Revenue = Quantity x Price, InvoiceMonth, IsGuest (no customer ID)"


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
STEPS = [
    ("Standardise text fields", "Same product written as 85123a and 85123A; country codes like EIRE/RSA", standardise_text),
    ("Use one description per product", "Spelling variants would split one product into several and hide duplicates", unify_descriptions),
    ("Remove overlap between the two sheets", "1-9 Dec 2010 appears in both yearly sheets - would be counted twice", remove_sheet_overlap),
    ("Remove exact duplicate lines", "A line repeated with identical values is a data-entry duplicate", remove_exact_duplicates),
    ("Remove orders that were later cancelled in full", "Cancelled orders are not real sales and inflate top customers", remove_fully_cancelled_orders),
    ("Remove cancellation lines", "Invoices starting with 'C' are returns/cancellations, not sales", remove_cancellation_lines),
    ("Remove non-positive quantities", "Negative stock movements are write-offs (damages, lost), not sales", remove_non_positive_quantity),
    ("Remove zero or negative prices", "Free lines and bad-debt adjustments have no sales value", remove_non_positive_price),
    ("Remove non-product stock codes", "Postage, fees, bank charges, manual adjustments and vouchers are not products", remove_non_product_codes),
    ("Add new columns", "Revenue and month columns are needed for every analysis", add_columns),
]


def clean_transactions(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run every cleaning step and return (clean data, cleaning log)."""
    df = raw.copy()
    df["Revenue_tmp"] = df["Quantity"] * df["Price"]     # helper for the cancellation step
    log_rows = []
    for number, (name, reason, func) in enumerate(STEPS, start=1):
        rows_before = len(df)
        df, detail = func(df)
        log_rows.append({
            "Step": number,
            "Cleaning step": name,
            "Reason": reason,
            "Rows before": rows_before,
            "Rows after": len(df),
            "Rows removed": rows_before - len(df),
            "Detail": detail,
        })

    # Final step: customer-level analysis needs a Customer ID. Guest lines stay
    # in the file (they are real sales) but are flagged and left out of RFM.
    guests = int(df["IsGuest"].sum())
    log_rows.append({
        "Step": len(STEPS) + 1,
        "Cleaning step": "Set guest checkouts aside for customer analysis",
        "Reason": "RFM, clusters and cohorts need a Customer ID; guest sales still count in sales totals",
        "Rows before": len(df),
        "Rows after": len(df) - guests,
        "Rows removed": guests,
        "Detail": f"{guests:,} guest lines ({guests / len(df):.1%}) kept in the file with IsGuest = True",
    })

    keep = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price",
            "CustomerID", "Country", "Revenue", "InvoiceMonth", "IsGuest"]
    clean = df[keep].sort_values("InvoiceDate").reset_index(drop=True)
    for col in ["StockCode", "Description", "Country"]:
        clean[col] = clean[col].astype("category")
    return clean, pd.DataFrame(log_rows)
