"""Volume counts quoted in ANALYSIS_PLAN.md, run before the plan was committed.

Usage:  python -I 00b_volumes.py
Prints order and line counts, and RESOLVED-order counts (delivered + RTO together, never split)
by month, district and state. It prints no RTO rate or RTO count by any segment.
District = the (StateName, District) pair held by most of a pincode's post offices
(ties: alphabetically first), as in the plan's rule 3.
"""
import io
import zipfile
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parent / "data" / "raw"
RESOLVED = ["Shipped - Delivered to Buyer", "Shipped - Returned to Seller",
            "Shipped - Returning to Seller", "Shipped - Rejected by Buyer"]

df = pd.read_csv(io.BytesIO(zipfile.ZipFile(RAW / "archive.zip").read("Amazon Sale Report.csv")), low_memory=False)
df["date"] = pd.to_datetime(df["Date"], format="%m-%d-%y")
m = df[df["Fulfilment"].eq("Merchant")]

lines = m.groupby("Order ID").size()
print(f"Merchant orders: {len(lines):,}; single-line: {(lines == 1).mean():.1%}; "
      f"orders whose lines carry 2+ statuses: {(m.groupby('Order ID')['Status'].nunique() > 1).sum()}")

o = m[m["Status"].isin(RESOLVED) & (m["date"] <= "2022-05-31")].drop_duplicates("Order ID").copy()
print(f"Resolved orders 31 Mar - 31 May: {len(o):,} "
      f"(31 Mar - 30 Apr: {(o['date'] < '2022-05-01').sum():,}; May: {(o['date'] >= '2022-05-01').sum():,})")

pins = pd.read_csv(RAW / "pincode.csv", dtype=str).drop_duplicates()
top = (pins.groupby(["Pincode", "StateName", "District"]).size().rename("offices").reset_index()
       .sort_values(["Pincode", "offices", "District", "StateName"], ascending=[True, False, True, True])
       .drop_duplicates("Pincode").set_index("Pincode"))
o["pin"] = o["ship-postal-code"].astype("Int64").astype(str).str.zfill(6)
o = o.join(top[["StateName", "District"]], on="pin")
print(f"Orders with no directory match: {o['District'].isna().sum()} ({o['District'].isna().mean():.1%})")

d = o.groupby(["StateName", "District"]).size()
print(f"Districts with a resolved order: {len(d)}; median orders: {int(d.median())}; "
      f"with 30+: {(d >= 30).sum()} holding {d[d >= 30].sum() / len(o):.1%} of resolved orders")
s = o["StateName"].value_counts()
print(f"States with 300+ resolved orders: {(s >= 300).sum()}:", ", ".join(s[s >= 300].index))
print(f"Orders per pincode, median: {int(o['pin'].value_counts().median())}")
