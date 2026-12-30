"""Section 3 of ANALYSIS_PLAN.md: raw CSV + pincode directory -> SQLite (cod_rto.db) with a logged dq_log.

Usage:  python -I 01_build.py
Stops if either input's SHA-256 differs from the plan, if a merchant row has an unknown status, if an
order's lines disagree on date, status, pincode, ship-state or B2B, if a fallback state is not a directory
state, or if fewer than 99% of resolved in-scope orders join to the directory.
"""
import hashlib
import io
import sqlite3
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "raw"
DB = HERE / "cod_rto.db"
CSV_SHA = "ac9a366da5f3af418831fa53da9eebfc3b3838803e3774eec97dbcb291441beb"
PIN_SHA = "84af12fa29adddedfa9addcf46546000d89d2e2899b2993dc88050fafc8861e2"


def read_inputs():
    """Return (csv bytes, pincode bytes) after checking both hashes (section 2)."""
    csv = zipfile.ZipFile(RAW / "archive.zip").read("Amazon Sale Report.csv")
    pins = (RAW / "pincode.csv").read_bytes()
    assert hashlib.sha256(csv).hexdigest() == CSV_SHA, "Amazon Sale Report.csv hash differs from the plan"
    assert hashlib.sha256(pins).hexdigest() == PIN_SHA, "pincode.csv hash differs from the plan"
    return csv, pins


def main():
    csv, pins = read_inputs()
    df = pd.read_csv(io.BytesIO(csv), dtype={"ship-postal-code": str}, low_memory=False)
    lines = pd.DataFrame({
        "line_no": range(len(df)),
        "order_id": df["Order ID"],
        "date": pd.to_datetime(df["Date"], format="%m-%d-%y").dt.strftime("%Y-%m-%d"),
        "status": df["Status"],
        "fulfilment": df["Fulfilment"],
        "category": df["Category"],
        "qty": df["Qty"].astype(int),
        "amount": df["Amount"],
        "ship_state": df["ship-state"],
        "ship_postal_code": df["ship-postal-code"],
        "b2b": df["B2B"].astype(bool).astype(int),
    })
    pin_dir = pd.read_csv(io.BytesIO(pins), dtype=str)

    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    lines.to_sql("lines_raw", con, index=False)
    pin_dir.to_sql("pin_dir_raw", con, index=False)
    con.executescript((HERE / "sql" / "01_clean.sql").read_text(encoding="utf-8"))
    con.commit()

    q = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
    assert q("SELECT COUNT(*) FROM lines WHERE outcome IS NULL") == 0, "unknown merchant Status string"
    for col in ["date", "status", "pin", "ship_state", "b2b"]:
        bad = q(f"SELECT COUNT(*) FROM (SELECT order_id FROM lines GROUP BY order_id "
                f"HAVING COUNT(DISTINCT COALESCE({col}, '~')) > 1)")
        assert bad == 0, f"{bad} orders whose lines disagree on {col}"
    bad_states = [r[0] for r in con.execute(
        "SELECT DISTINCT state FROM orders WHERE state <> 'UNKNOWN' "
        "AND state NOT IN (SELECT DISTINCT state FROM pin_pairs)")]
    assert not bad_states, f"fallback states not in the directory list: {bad_states}"
    resolved = q("SELECT COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1")
    joined = q("SELECT COUNT(*) FROM orders WHERE in_window = 1 AND resolved = 1 AND dir_state IS NOT NULL")
    assert joined / resolved >= 0.99, f"directory join rate {joined / resolved:.4f} < 0.99"
    con.execute("INSERT INTO dq_log VALUES ('rule 3: directory join rate of resolved in-scope orders (x10000)', ?)",
                (round(joined / resolved * 10000),))
    con.commit()

    for rule, rows in con.execute("SELECT rule, rows FROM dq_log"):
        print(f"{rows:>9,}  {rule}")
    named = q("SELECT COUNT(*) FROM (SELECT state, district FROM orders WHERE in_window = 1 AND resolved = 1 "
              "AND district IS NOT NULL GROUP BY 1, 2 HAVING COUNT(*) >= 30)")
    days = q("SELECT COUNT(DISTINCT date) FROM orders WHERE in_window = 1")
    print(f"Districts with 30+ resolved in-scope orders: {named}; dates in window: {days}; "
          f"resolved orders per day: {resolved / days:.1f}")
    print(f"Wrote {DB.name}")


if __name__ == "__main__":
    main()
