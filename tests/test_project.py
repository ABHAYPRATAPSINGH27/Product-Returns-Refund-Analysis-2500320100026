"""10 automated tests (TC01-TC10).  Run:  python tests/test_project.py   (also works with pytest)
Writes reports/test_results.csv.  TC05 and TC06 recompute results with the plain csv module,
independently of pandas and SQL, as the 'manual check'."""
import csv, json, sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from analytics import load_clean, order_level, kpis

P, O, R, REJ = load_clean()
LOG = pd.read_csv(ROOT / "reports" / "data_quality_log.csv")
con = sqlite3.connect(ROOT / "data" / "returns.db")
def logn(issue): return int(LOG.loc[LOG.issue == issue, "rows_affected"].iloc[0])
def rows(path): return list(csv.DictReader(open(path, newline="")))

def tc01(): return "0 duplicate order_id", f"{O.order_id.duplicated().sum()} duplicates", O.order_id.duplicated().sum() == 0
def tc02():
    n = int(O[["order_id","order_date","product_id","quantity","unit_price","region"]].isna().sum().sum() + R[["return_id","order_id","return_qty","reason","refund_amount"]].isna().sum().sum())
    return "0 nulls in key columns", f"{n} nulls", n == 0
def tc03():
    bad = int(((O.quantity <= 0) | (O.unit_price <= 0) | ~O.discount_pct.between(0, 100)).sum())
    return "no negative/zero qty or price, discount 0-100", f"{bad} bad rows", bad == 0
def tc04():
    exp = len(rows(ROOT/"data/raw/orders.csv")); act = len(O) + logn("Duplicate order_id rows") + logn("Invalid / unparseable order_date") + logn("Negative quantity")
    return f"raw orders {exp} = clean + removed", f"{act}", exp == act
def tc05():
    """Independent return-rate check for 5 products using only the csv module vs the SQL database."""
    prods = ["P012", "P014", "P001", "P020", "P033"]
    oq = {r["order_id"]: r for r in rows(ROOT/"data/clean/orders_clean.csv")}
    ru = {}
    for r in rows(ROOT/"data/clean/returns_clean.csv"): ru[r["order_id"]] = ru.get(r["order_id"], 0) + int(r["return_qty"])
    ok, out = True, []
    for pid in prods:
        d = [o for o in oq.values() if o["product_id"] == pid and o["status"] == "Delivered"]
        manual = round(100 * sum(ru.get(o["order_id"], 0) for o in d) / sum(int(o["quantity"]) for o in d), 2)
        sqlv = con.execute("SELECT ROUND(100.0*SUM(returned_units)/SUM(quantity),2) FROM v_order_returns WHERE product_id=?", (pid,)).fetchone()[0]
        out.append(f"{pid}:{manual}/{sqlv}"); ok &= abs(manual - sqlv) < 0.005
    return "manual (csv) = SQL for 5 products", "; ".join(out), ok
def tc06():
    raw_o = {r["order_id"] for r in rows(ROOT/"data/raw/orders.csv")}
    exp = sum(1 for r in rows(ROOT/"data/raw/returns.csv") if r["order_id"] not in raw_o)
    act = int((REJ.reject_reason == "orphan_no_matching_order").sum())
    return f"{exp} orphan returns reported", f"{act}", exp == act
def tc07():
    sql = con.execute("SELECT ROUND(SUM(refund_amount),2) FROM fact_returns").fetchone()[0]
    return "refund total pandas = SQL", f"{round(R.refund_amount.sum(),2)} vs {sql}", abs(round(R.refund_amount.sum(), 2) - sql) < 0.01
def tc08():
    q4 = pd.read_csv(ROOT/"reports/sql_results/q4.csv"); top = R.reason.value_counts().head(5)
    ok = len(q4) == 5 and list(q4.return_records) == list(top.values)
    return "top-5 reasons SQL = pandas", f"{list(q4.return_records)}", ok
def tc09():
    bad = con.execute("""SELECT COUNT(*) FROM (SELECT r.order_id FROM fact_returns r JOIN fact_orders o ON o.order_id=r.order_id
                         GROUP BY r.order_id, o.quantity HAVING SUM(r.return_qty) > o.quantity)""").fetchone()[0]
    early = con.execute("SELECT COUNT(*) FROM fact_returns r JOIN fact_orders o ON o.order_id=r.order_id WHERE r.return_date < o.order_date").fetchone()[0]
    return "no over-returns, no return before order", f"{bad} over-returned, {early} early", bad == 0 and early == 0
def tc10():
    k = kpis(order_level()); sqlr = con.execute("SELECT ROUND(100.0*SUM(returned_units)/SUM(quantity),2) FROM v_order_returns").fetchone()[0]
    js = json.load(open(ROOT/"reports/kpis.json"))["return_rate_pct"]
    return "KPI return rate: pandas = SQL = kpis.json", f"{k['return_rate_pct']} / {sqlr} / {js}", k["return_rate_pct"] == sqlr == js

TESTS = [tc01, tc02, tc03, tc04, tc05, tc06, tc07, tc08, tc09, tc10]
def _mk(f): 
    def t(): assert f()[2], f()[:2]
    return t
for i, f in enumerate(TESTS, 1): globals()[f"test_tc{i:02d}"] = _mk(f)

if __name__ == "__main__":
    res = []
    for i, f in enumerate(TESTS, 1):
        exp, act, ok = f(); res.append(dict(test_id=f"TC{i:02d}", check=f.__name__ + ": " + exp, actual=act, status="PASS" if ok else "FAIL"))
        print(res[-1]["test_id"], res[-1]["status"], "-", exp, "->", act)
    pd.DataFrame(res).to_csv(ROOT / "reports" / "test_results.csv", index=False)
    print("\nALL PASS" if all(r["status"] == "PASS" for r in res) else "\nSOME FAILED")
