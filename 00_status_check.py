"""First-hour feasibility check: is the order-status field usable for an RTO analysis?

Usage:  python -I 00_status_check.py [path]     (default: the Kaggle zip or CSV in data/raw/)

Reads Kaggle's "E-Commerce Sales Dataset" (thedevastator), file "Amazon Sale Report.csv", and prints
only what decides the project's scope: columns, row counts, date range, the overall distribution of
Status / Courier Status / Fulfilment, where the outcome is recorded (status x fulfilment channel),
order maturity by month, and postal-code coverage. It deliberately prints NO outcome rate by
geography, size, category or promotion: those comparisons belong after the analysis plan is committed.
"""
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parent / "data" / "raw"
NAME = "Amazon Sale Report.csv"


def load(path):
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            member = next(m for m in z.namelist() if m.endswith(NAME))
            return pd.read_csv(io.BytesIO(z.read(member)), low_memory=False)
    return pd.read_csv(path, low_memory=False)


path = Path(sys.argv[1]) if len(sys.argv) > 1 else next(
    p for p in sorted(RAW.iterdir()) if p.suffix == ".zip" or p.name == NAME)
df = load(path)
pd.set_option("display.width", 160, "display.max_rows", 60, "display.max_columns", 20)

print(f"File: {path.name}   rows: {len(df):,}   columns: {len(df.columns)}")
print("Columns:", list(df.columns))
print(f"Distinct Order IDs: {df['Order ID'].nunique():,} (rows are order lines)")

date = pd.to_datetime(df["Date"], format="%m-%d-%y", errors="coerce")
print(f"Dates: {date.min():%Y-%m-%d} to {date.max():%Y-%m-%d}; unparsed: {date.isna().sum():,}")

for col in ["Status", "Courier Status", "Fulfilment", "fulfilled-by", "ship-service-level", "Sales Channel ", "B2B"]:
    if col in df:
        print(f"\n{col}:\n{df[col].value_counts(dropna=False).to_string()}")

print("\nWhere the outcome is recorded: Status x Fulfilment (row counts)")
print(pd.crosstab(df["Status"], df["Fulfilment"], dropna=False).to_string())

print("\nMaturity, merchant-fulfilled rows only (the only rows with a delivery outcome):")
OPEN = ["Pending", "Pending - Waiting for Pick Up", "Shipping", "Shipped - Picked Up",
        "Shipped - Out for Delivery", "Shipped - Returning to Seller"]
mer = df["Fulfilment"].eq("Merchant")
month = date.dt.to_period("M")
print(pd.DataFrame({"merchant rows": mer.groupby(month).sum(),
                    "share not yet final": df.loc[mer, "Status"].isin(OPEN).groupby(month[mer]).mean().round(3)}
                   ).to_string())
print("Last 14 days, merchant rows not yet final:",
      f"{df.loc[mer & (date > date.max() - pd.Timedelta(days=14)), 'Status'].isin(OPEN).mean():.1%}")

pc = df["ship-postal-code"]
print(f"\nPostal code present: {pc.notna().mean():.1%} of rows; distinct: {pc.nunique():,}")
print(f"Ship country: {df['ship-country'].value_counts(dropna=False).to_dict()}")

pin_path = RAW / "pincode.csv"
if pin_path.exists():
    pins = pd.read_csv(pin_path, dtype=str)
    known = set(pins["Pincode"].str.strip())
    codes = pc.dropna().astype("int64").astype(str)
    print(f"\nPincode directory: {len(pins):,} post offices, {len(known):,} pincodes, "
          f"{pins['District'].nunique():,} districts")
    print(f"Order pincodes found in it: {codes.drop_duplicates().isin(known).mean():.1%} of distinct, "
          f"{codes.isin(known).mean():.1%} of rows")
    print("Districts per pincode (ambiguous joins):",
          pins.groupby("Pincode")["District"].nunique().gt(1).sum(), "pincodes map to 2+ districts")
