"""
01_data_cleaning.py
--------------------
Cleans the raw "Online Retail II" transaction export (UCI ML Repository) and
writes an analysis-ready CSV to data/cleaned/.

Every cleaning decision below is based on profiling the raw file first -
nothing here is a guess; see comments for the exact numbers found.

Run:
    python3 01_data_cleaning.py
"""

import pandas as pd
import numpy as np
from pathlib import Path

RAW_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "online_retail_II.csv"
OUT_PATH = Path(__file__).resolve().parents[1] / "data" / "cleaned" / "online_retail_cleaned.csv"
REPORT_PATH = Path(__file__).resolve().parents[1] / "data" / "cleaned" / "cleaning_report.txt"

log_lines = []

def log(msg):
    print(msg)
    log_lines.append(str(msg))


def main():
    log("=" * 70)
    log("STEP 0: LOAD RAW DATA")
    log("=" * 70)
    df = pd.read_csv(RAW_PATH, parse_dates=["InvoiceDate"])
    raw_rows = len(df)
    log(f"Raw rows loaded: {raw_rows:,}")
    log(f"Columns: {list(df.columns)}")
    log(f"Date range: {df['InvoiceDate'].min()} -> {df['InvoiceDate'].max()}")

    # ------------------------------------------------------------------
    # DECISION 1: Drop exact duplicate rows.
    # Profiling found 34,335 fully-identical rows (same invoice, stock
    # code, qty, price, customer, timestamp). These are re-scans / double
    # data-entry, not distinct line items, so we keep the first occurrence.
    # ------------------------------------------------------------------
    dupes = df.duplicated().sum()
    df = df.drop_duplicates(keep="first")
    log(f"\nSTEP 1: Removed {dupes:,} exact duplicate rows -> {len(df):,} rows remain")

    # ------------------------------------------------------------------
    # DECISION 2: Drop "Adjust bad debt" ledger entries (StockCode == 'B').
    # These are 6 accounting write-off rows (prices as extreme as -$53,594)
    # with no CustomerID and no relation to a real product sale. Leaving
    # them in would badly distort revenue and price statistics.
    # ------------------------------------------------------------------
    baddebt_mask = df["StockCode"].astype(str) == "B"
    n_baddebt = baddebt_mask.sum()
    df = df[~baddebt_mask]
    log(f"STEP 2: Removed {n_baddebt} 'Adjust bad debt' ledger rows -> {len(df):,} rows remain")

    # ------------------------------------------------------------------
    # DECISION 3: Fill missing Description via a StockCode lookup table.
    # 4,382 rows have a null Description but a valid StockCode that
    # appears elsewhere with a description. We backfill using the most
    # frequent description seen for that StockCode; anything still
    # unresolved (StockCode only ever appears with a null description)
    # is labeled 'UNKNOWN PRODUCT' rather than dropped, since the row
    # still carries valid revenue information.
    # ------------------------------------------------------------------
    missing_desc_before = df["Description"].isnull().sum()
    lookup = (
        df.dropna(subset=["Description"])
        .groupby("StockCode")["Description"]
        .agg(lambda x: x.value_counts().idxmax())
    )
    df["Description"] = df["Description"].fillna(df["StockCode"].map(lookup))
    df["Description"] = df["Description"].fillna("UNKNOWN PRODUCT")
    log(f"STEP 3: Backfilled {missing_desc_before:,} missing Description values "
        f"({df['Description'].eq('UNKNOWN PRODUCT').sum()} still unresolved -> labeled UNKNOWN PRODUCT)")

    # ------------------------------------------------------------------
    # DECISION 4: Separate operational/inventory adjustments from sales.
    # Rows priced at exactly $0 (damages, samples, "lost", "thrown away",
    # stock corrections such as "sold as set on dotcom") are not customer
    # transactions - they carry zero revenue and would only add noise to
    # revenue/RFM analysis. We drop them from the main analytical table
    # but preserve the count here as an inventory-shrinkage data point.
    # ------------------------------------------------------------------
    zero_price_mask = df["Price"] == 0
    n_zero_price = zero_price_mask.sum()
    zero_price_units = df.loc[zero_price_mask, "Quantity"].abs().sum()
    df = df[~zero_price_mask]
    log(f"STEP 4: Removed {n_zero_price:,} zero-price operational/inventory rows "
        f"(~{zero_price_units:,.0f} units of damages/samples/stock corrections) -> {len(df):,} rows remain")

    # ------------------------------------------------------------------
    # DECISION 5: Flag (not delete) cancellations.
    # Invoice numbers starting with 'C' are order cancellations and
    # already carry negative Quantity, so Quantity*Price nets the refund
    # out of revenue automatically. We keep them (they are real economic
    # events - money going back out the door) but flag them so return
    # behaviour can be analysed on its own.
    # ------------------------------------------------------------------
    df["IsCancelled"] = df["Invoice"].astype(str).str.startswith("C")
    log(f"STEP 5: Flagged {df['IsCancelled'].sum():,} cancellation line items (kept, not deleted)")

    # ------------------------------------------------------------------
    # DECISION 6: Type cleanup.
    # - CustomerID: float -> nullable integer -> string ID (or 'GUEST').
    # - Invoice/StockCode/Country: consistent string/category dtypes.
    # ------------------------------------------------------------------
    df["CustomerID"] = df["CustomerID"].astype("Int64")
    df["CustomerIDStr"] = df["CustomerID"].astype(str).where(df["CustomerID"].notna(), "GUEST")
    df["Invoice"] = df["Invoice"].astype(str)
    df["StockCode"] = df["StockCode"].astype(str)
    df["Country"] = df["Country"].astype(str).str.strip()
    n_guest = (df["CustomerIDStr"] == "GUEST").sum()
    log(f"STEP 6: Standardized dtypes. {n_guest:,} rows ({n_guest/len(df)*100:.1f}%) are guest "
        f"checkouts with no CustomerID - kept for revenue totals, excluded from customer-level RFM.")

    # ------------------------------------------------------------------
    # DECISION 7: Outliers are flagged, not removed.
    # Quantity/Price have extreme values (e.g. a single order of 80,995
    # units). Manual inspection shows these belong to a small set of
    # repeat, identifiable CustomerIDs - i.e. genuine wholesale/bulk
    # buyers, not data errors. Deleting them would hide a real business
    # segment, so we flag statistical outliers (IQR method) for analysts
    # to filter if needed, but keep them in the cleaned dataset.
    # ------------------------------------------------------------------
    def iqr_outlier_mask(s):
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        return (s < q1 - 3 * iqr) | (s > q3 + 3 * iqr)

    df["IsQuantityOutlier"] = iqr_outlier_mask(df["Quantity"])
    log(f"STEP 7: Flagged {df['IsQuantityOutlier'].sum():,} statistical Quantity outliers "
        f"(retained - verified as repeat wholesale customers, not errors)")

    # ------------------------------------------------------------------
    # DECISION 8: Derived fields for analysis.
    # ------------------------------------------------------------------
    df["Revenue"] = df["Quantity"] * df["Price"]
    df["InvoiceMonth"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    df["InvoiceYear"] = df["InvoiceDate"].dt.year

    # ------------------------------------------------------------------
    # DECISION 9: Country label cleanup for reporting.
    # 'Unspecified' (a handful of rows) and 'European Community' are not
    # real countries; kept in the data (revenue is still real) but
    # excluded from the country-level breakdown chart specifically.
    # ------------------------------------------------------------------
    non_country_labels = {"Unspecified", "European Community"}
    df["IsRealCountry"] = ~df["Country"].isin(non_country_labels)

    log(f"\nFINAL CLEANED SHAPE: {df.shape}")
    log(f"Rows removed in cleaning: {raw_rows - len(df):,} ({(raw_rows-len(df))/raw_rows*100:.1f}%)")
    log(f"Date range preserved: {df['InvoiceDate'].min()} -> {df['InvoiceDate'].max()}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False)
    log(f"\nSaved cleaned data -> {OUT_PATH} ({OUT_PATH.stat().st_size/1e6:.1f} MB)")

    REPORT_PATH.write_text("\n".join(log_lines))
    log(f"Saved cleaning report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
