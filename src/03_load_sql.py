"""Step 3 - Build the SQLite database from the star schema, load the clean CSVs, run all queries
and save each result to reports/sql_results/."""
import re, sqlite3, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "returns.db"
OUT = ROOT / "reports" / "sql_results"; OUT.mkdir(parents=True, exist_ok=True)
C = ROOT / "data" / "clean"

con = sqlite3.connect(DB)
con.execute("PRAGMA foreign_keys = ON")
con.executescript((ROOT / "sql" / "schema.sql").read_text())

prod = pd.read_csv(C / "products_clean.csv")
orders = pd.read_csv(C / "orders_clean.csv")
rets = pd.read_csv(C / "returns_clean.csv")
reasons = pd.DataFrame({"reason_name": sorted(rets.reason.unique())}); reasons.insert(0, "reason_id", range(1, len(reasons) + 1))
rets["reason_id"] = rets.reason.map(dict(zip(reasons.reason_name, reasons.reason_id)))
rets = rets.drop(columns="reason")

prod.to_sql("dim_product", con, if_exists="append", index=False)
reasons.to_sql("dim_reason", con, if_exists="append", index=False)
orders.to_sql("fact_orders", con, if_exists="append", index=False)
rets[["return_id","order_id","return_date","return_qty","reason_id","refund_amount"]].to_sql("fact_returns", con, if_exists="append", index=False)
con.commit()
for t in ["dim_product","dim_reason","fact_orders","fact_returns"]:
    print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0], "rows loaded")

sql = (ROOT / "sql" / "queries.sql").read_text()
for name, body in re.findall(r"-- (Q\d+): [^\n]*\n(.*?)(?=\n-- Q\d+:|\Z)", sql, flags=re.S):
    df = pd.read_sql_query(body.strip().rstrip(";"), con)
    df.to_csv(OUT / f"{name.lower()}.csv", index=False)
    print(f"\n{name}\n{df.head(10).to_string(index=False)}")
con.close()
