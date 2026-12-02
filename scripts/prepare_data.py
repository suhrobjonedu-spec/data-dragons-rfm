"""Build the clean dataset the app uses.

Run once from the project root:
    python scripts/prepare_data.py

Input : data/raw/online_retail_II.xlsx   (UCI Online Retail II, both sheets)
Output: data/processed/transactions_clean.parquet
        data/processed/cleaning_log.csv
Reading the Excel file takes about a minute; a parquet copy of the raw data is
kept in data/interim/ so later runs are fast.
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

import pandas as pd  # noqa: E402

from core.cleaning import clean_transactions, load_raw_excel  # noqa: E402
from core.config import CLEAN_PARQUET, CLEANING_LOG_CSV, RAW_XLSX  # noqa: E402

RAW_CACHE = ROOT / "data" / "interim" / "raw_combined.parquet"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    start = time.time()
    if RAW_CACHE.exists():
        print(f"Reading cached raw data: {RAW_CACHE.relative_to(ROOT)}")
        raw = pd.read_parquet(RAW_CACHE).rename(columns={"Customer ID": "CustomerID"})
    else:
        if not RAW_XLSX.exists():
            sys.exit(f"Missing {RAW_XLSX}. Download it from "
                     "https://archive.ics.uci.edu/dataset/502/online+retail+ii (see README).")
        print("Reading the Excel file (about a minute)...")
        raw = load_raw_excel(RAW_XLSX)
        RAW_CACHE.parent.mkdir(parents=True, exist_ok=True)
        raw.to_parquet(RAW_CACHE, index=False)
    print(f"Raw lines: {len(raw):,}")

    clean, log = clean_transactions(raw)

    CLEAN_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    clean.to_parquet(CLEAN_PARQUET, index=False, compression="zstd")
    log.to_csv(CLEANING_LOG_CSV, index=False)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_colwidth", 70)
    print(log[["Step", "Cleaning step", "Rows before", "Rows after", "Rows removed"]].to_string(index=False))
    print(f"\nClean lines: {len(clean):,} | customers: {clean['CustomerID'].nunique():,} "
          f"| revenue: £{clean['Revenue'].sum():,.0f}")
    print(f"Period: {clean['InvoiceDate'].min():%d %b %Y} - {clean['InvoiceDate'].max():%d %b %Y}")
    size_mb = CLEAN_PARQUET.stat().st_size / 1e6
    print(f"Saved {CLEAN_PARQUET.relative_to(ROOT)} ({size_mb:.1f} MB) in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()
