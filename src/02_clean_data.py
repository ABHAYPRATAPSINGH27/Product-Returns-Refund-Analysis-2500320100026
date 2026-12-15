"""Step 2 - Clean the raw data. Every fix is counted in reports/data_quality_log.csv.
No row is dropped silently: removed rows are either logged or written to data/clean/rejected_returns.csv."""
import pandas as pd, numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, CLEAN, REP = ROOT/"data"/"raw", ROOT/"data"/"clean", ROOT/"reports"
CLEAN.mkdir(parents=True, exist_ok=True); REP.mkdir(parents=True, exist_ok=True)
log = []
def L(table, issue, rule, n): log.append(dict(table=table, issue=issue, rule_applied=rule, rows_affected=int(n)))

CATS = {"electronics":"Electronics","fashion":"Fashion","home & kitchen":"Home & Kitchen","beauty":"Beauty","sports":"Sports"}
REASONS = {"defective product":"Defective Product","wrong size":"Wrong Size","not as described":"Not As Described",
           "late delivery":"Late Delivery","changed mind":"Changed Mind","damaged in transit":"Damaged In Transit"}

# ---------------- products
p = pd.read_csv(RAW/"products.csv")
canon = p.category.str.strip().str.lower().map(CATS)
L("products","Inconsistent category text (case/spaces)","strip + map to 5 standard category names",(canon != p.category).sum())
p["category"] = canon
p.to_csv(CLEAN/"products_clean.csv", index=False)

# ---------------- orders
o = pd.read_csv(RAW/"orders.csv"); n_raw_o = len(o)
L("orders","Raw row count","(information only)",n_raw_o)
d = o.duplicated("order_id", keep="first")
L("orders","Duplicate order_id rows","keep first occurrence, drop the rest",d.sum()); o = o[~d]
dt = pd.to_datetime(o.order_date, format="%Y-%m-%d", errors="coerce")
L("orders","Invalid / unparseable order_date","drop row (cannot be placed in a month)",dt.isna().sum())
o = o[dt.notna()].copy(); o["order_date"] = dt[dt.notna()]
neg = o.quantity < 0
L("orders","Negative quantity","drop row (data-entry error)",neg.sum()); o = o[~neg].copy()
med = o.groupby("product_id").quantity.transform("median").round().clip(lower=1)
miss = o.quantity.isna()
L("orders","Missing quantity","fill with product median quantity",miss.sum())
o.loc[miss,"quantity"] = med[miss]; o["quantity"] = o.quantity.astype(int)
lp = o.product_id.map(p.set_index("product_id").list_price)
mp = o.unit_price.isna()
L("orders","Missing unit_price","fill with product list_price",mp.sum()); o.loc[mp,"unit_price"] = lp[mp]
reg = o.region.str.strip().str.title()
L("orders","Inconsistent region text","strip + title case",(reg != o.region).sum()); o["region"] = reg
o["net_sales"] = (o.quantity * o.unit_price * (1 - o.discount_pct/100)).round(2)
o["order_month"] = o.order_date.dt.strftime("%Y-%m")
o["order_date"] = o.order_date.dt.strftime("%Y-%m-%d")
o = o[["order_id","order_date","order_month","customer_id","product_id","quantity","unit_price","discount_pct","region","status","net_sales"]]
o.sort_values("order_id").to_csv(CLEAN/"orders_clean.csv", index=False)
L("orders","Clean row count","(information only)",len(o))

# ---------------- returns
r = pd.read_csv(RAW/"returns.csv"); n_raw_r = len(r)
L("returns","Raw row count","(information only)",n_raw_r)
rs = r.reason.str.strip().str.lower().map(REASONS)
L("returns","Inconsistent reason text (case/spaces)","strip + map to 6 standard reasons",(rs != r.reason).sum()); r["reason"] = rs
rejected = []
def reject(mask, why, issue):
    global r
    L("returns", issue, "move to data/clean/rejected_returns.csv (reject_reason=%s)" % why, mask.sum())
    x = r[mask].copy(); x["reject_reason"] = why; rejected.append(x); r = r[~mask].copy()

reject(~r.order_id.isin(o.order_id), "orphan_no_matching_order", "Return without matching order (orphan)")
oo = o.set_index("order_id")
for c in ["order_date","quantity","unit_price","discount_pct","status"]: r[c] = r.order_id.map(oo[c])
mr = r.refund_amount.isna()
L("returns","Missing refund_amount","recompute = return_qty x unit_price x (1 - discount%)",mr.sum())
r.loc[mr,"refund_amount"] = (r.return_qty*r.unit_price*(1-r.discount_pct/100)).round(2)[mr]
reject(r.status != "Delivered", "order_not_delivered", "Return on a cancelled order")
r["return_date"] = pd.to_datetime(r.return_date, errors="coerce")
reject(r.return_date < pd.to_datetime(r.order_date), "return_before_order", "Return date earlier than order date")
r = r.sort_values(["order_id","return_date","return_id"])
r["cum_qty"] = r.groupby("order_id").return_qty.cumsum()
reject(r.cum_qty > r.quantity, "exceeds_ordered_quantity", "Repeated / excessive returns beyond ordered quantity")
multi = r.groupby("order_id").return_id.transform("count") > 1
L("returns","Orders with more than one valid (partial) return","kept - allowed while total returned qty <= ordered qty",multi.sum())
r["return_date"] = r.return_date.dt.strftime("%Y-%m-%d")
r[["return_id","order_id","return_date","return_qty","reason","refund_amount"]].sort_values("return_id").to_csv(CLEAN/"returns_clean.csv", index=False)
rj = pd.concat(rejected)[["return_id","order_id","return_date","return_qty","reason","refund_amount","reject_reason"]]
rj.sort_values("return_id").to_csv(CLEAN/"rejected_returns.csv", index=False)
L("returns","Clean row count","(information only)",len(r))
L("returns","Rejected row count","(information only)",len(rj))
pd.DataFrame(log).to_csv(REP/"data_quality_log.csv", index=False)
print(pd.DataFrame(log).to_string(index=False))
