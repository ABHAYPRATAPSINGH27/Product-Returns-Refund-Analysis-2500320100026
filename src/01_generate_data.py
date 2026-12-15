"""Step 1 - Generate the synthetic e-commerce dataset (fixed seed 42).
Creates data/raw/products.csv, orders.csv, returns.csv with deliberately injected
data-quality problems so that the cleaning step has real work to do."""
import numpy as np, pandas as pd
from pathlib import Path

SEED = 42
rng = np.random.default_rng(SEED)
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

CATALOG = {
 "Electronics": [("Wireless Earbuds",1999),("Bluetooth Speaker",2499),("Smart Watch",3999),("Power Bank 20000mAh",1499),
                 ("USB-C Charger 65W",1299),("Webcam HD",1799),("Gaming Mouse",999),("Mechanical Keyboard",2799)],
 "Fashion": [("Cotton T-Shirt",599),("Slim Fit Jeans",1499),("Running Shoes",2499),("Hooded Sweatshirt",1299),
             ("Formal Shirt",1199),("Leather Wallet",799),("Sunglasses",999),("Laptop Backpack",1599)],
 "Home & Kitchen": [("Non-Stick Pan",899),("Electric Kettle",1099),("Mixer Grinder",3299),("Bedsheet Set",1399),
                    ("Storage Container Set",699),("Air Fryer",5999),("Table Lamp",799),("Steel Water Bottle",499)],
 "Beauty": [("Face Wash",249),("Vitamin C Serum",599),("Sunscreen SPF 50",449),("Hair Dryer",1299),
            ("Lipstick Set",699),("Beard Trimmer",1199),("Body Lotion",349),("Perfume 100ml",899)],
 "Sports": [("Yoga Mat",699),("Dumbbell Set 10kg",1499),("Cricket Bat",1899),("Football",799),
            ("Skipping Rope",199),("Badminton Racket",1099),("Resistance Bands",449),("Gym Gloves",399)],
}
RET_P = {"Electronics":0.09,"Fashion":0.19,"Home & Kitchen":0.07,"Beauty":0.06,"Sports":0.11}
REASONS = ["Defective Product","Wrong Size","Not As Described","Late Delivery","Changed Mind","Damaged In Transit"]
REASON_W = {
 "Electronics":[.40,.00,.20,.10,.15,.15], "Fashion":[.08,.45,.20,.05,.17,.05],
 "Home & Kitchen":[.25,.00,.20,.08,.17,.30], "Beauty":[.15,.00,.30,.10,.30,.15],
 "Sports":[.20,.20,.20,.10,.20,.10]}
REGIONS = ["North","South","East","West"]

# ---- products
rows, pid = [], 1
for cat, items in CATALOG.items():
    for name, price in items:
        rows.append(dict(product_id=f"P{pid:03d}", product_name=name, category=cat, list_price=price)); pid += 1
products = pd.DataFrame(rows)
prod_mult = {p: rng.uniform(0.6, 1.6) for p in products.product_id}

# ---- orders (one row per order line)
N = 6000
day_w = np.array([1.6 if (d.month in (10, 11, 12)) else 1.0 for d in pd.date_range("2025-01-01", "2025-12-31")])
day_idx = rng.choice(len(day_w), N, p=day_w/day_w.sum())
orders = pd.DataFrame({
    "order_id": [f"ORD-{i:06d}" for i in range(1, N+1)],
    "order_date": pd.to_datetime("2025-01-01") + pd.to_timedelta(day_idx, unit="D"),
    "customer_id": [f"C{c:04d}" for c in rng.integers(1, 801, N)],
    "product_id": rng.choice(products.product_id, N),
    "quantity": rng.choice([1,2,3,4], N, p=[.55,.25,.14,.06]),
    "discount_pct": rng.choice([0,5,10,15,20], N, p=[.40,.20,.20,.12,.08]),
    "region": rng.choice(REGIONS, N),
    "status": rng.choice(["Delivered","Cancelled"], N, p=[.93,.07]),
})
orders = orders.merge(products[["product_id","list_price","category"]], on="product_id")
orders["unit_price"] = orders["list_price"]
orders = orders.sort_values("order_id").reset_index(drop=True)

# ---- returns (only delivered orders are returned, plus injected bad rows later)
ret = []
for r in orders[orders.status == "Delivered"].itertuples():
    if rng.random() < RET_P[r.category] * prod_mult[r.product_id]:
        q = int(rng.integers(1, r.quantity + 1))
        ret.append(dict(order_id=r.order_id, return_date=r.order_date + pd.Timedelta(days=int(rng.integers(2, 26))),
                        return_qty=q, reason=rng.choice(REASONS, p=REASON_W[r.category]),
                        refund_amount=round(q * r.unit_price * (1 - r.discount_pct/100), 2)))
returns = pd.DataFrame(ret)
has_ret = set(returns.order_id)

# ---- inject data-quality problems ------------------------------------------------
orders = orders.drop(columns=["list_price","category"])
orders["order_date"] = orders["order_date"].dt.strftime("%Y-%m-%d")
noret = orders[(~orders.order_id.isin(has_ret))].index.to_numpy()
pick = rng.choice(noret, 80, replace=False)
neg_i, miss_q_i, bad_d_i = pick[:15], pick[15:55], pick[55:80]
orders.loc[neg_i, "quantity"] = -orders.loc[neg_i, "quantity"]
orders["quantity"] = orders["quantity"].astype(float)
orders.loc[miss_q_i, "quantity"] = np.nan
orders["order_date"] = orders["order_date"].astype(object)
bad_dates = ["31/02/2025", "2025-13-45", "not available", "00-00-0000", "2025/99/01"]
for k, i in enumerate(bad_d_i): orders.loc[i, "order_date"] = bad_dates[k % len(bad_dates)]
orders["unit_price"] = orders["unit_price"].astype(float)
orders.loc[rng.choice(orders.index, 20, replace=False), "unit_price"] = np.nan
mess = rng.choice(orders.index, 300, replace=False)
orders.loc[mess, "region"] = [rng.choice([" north", "SOUTH", "East ", "west", " West"]) for _ in mess]
orders = pd.concat([orders, orders.sample(60, random_state=SEED)], ignore_index=True)       # exact duplicates
orders = orders.sample(frac=1, random_state=SEED).reset_index(drop=True)

returns["return_date"] = returns["return_date"].dt.strftime("%Y-%m-%d")
od = dict(zip(orders.order_id, orders.order_date))
valid = returns[returns.order_id.map(od).str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)]
early = rng.choice(valid.index, 12, replace=False)                                               # return before order
returns.loc[early, "return_date"] = [(pd.Timestamp(od[returns.at[i, "order_id"]]) - pd.Timedelta(days=int(rng.integers(1, 6)))).strftime("%Y-%m-%d") for i in early]
big = rng.choice(returns.index.difference(early), 10, replace=False)                              # more than ordered
oq = orders.drop_duplicates("order_id").set_index("order_id")["quantity"]
returns.loc[big, "return_qty"] = [int(abs(oq.get(returns.at[i, "order_id"], 1)) if oq.get(returns.at[i, "order_id"], 1) == oq.get(returns.at[i, "order_id"], 1) else 1) + int(rng.integers(1, 3)) for i in big]
rep = returns.sample(25, random_state=SEED).copy()                                                # repeated returns
rep["return_date"] = (pd.to_datetime(rep["return_date"]) + pd.Timedelta(days=3)).dt.strftime("%Y-%m-%d")
canc = orders[(orders.status == "Cancelled") & orders.order_date.str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)].head(10)
cret = pd.DataFrame(dict(order_id=canc.order_id, return_date=canc.order_date, return_qty=1,
                         reason="Changed Mind", refund_amount=canc.unit_price.fillna(500)))      # returns on cancelled orders
orph = pd.DataFrame(dict(order_id=[f"ORD-{x}" for x in rng.integers(900000, 999999, 30)],
                         return_date=["2025-06-15"]*30, return_qty=rng.integers(1, 3, 30),
                         reason=rng.choice(REASONS, 30), refund_amount=np.round(rng.uniform(200, 3000, 30), 2)))  # orphans
returns = pd.concat([returns, rep, cret, orph], ignore_index=True)
returns.loc[rng.choice(returns.index, 20, replace=False), "refund_amount"] = np.nan
mr = rng.choice(returns.index, 200, replace=False)
returns["reason"] = returns["reason"].astype(object)
returns.loc[mr, "reason"] = [str(returns.at[i, "reason"]).lower() if rng.random() < .5 else " " + str(returns.at[i, "reason"]).upper() for i in mr]
returns = returns.sample(frac=1, random_state=SEED).reset_index(drop=True)
returns.insert(0, "return_id", [f"RET-{i:05d}" for i in range(1, len(returns)+1)])

products_raw = products.copy()
vm = rng.choice(products_raw.index, 10, replace=False)
products_raw.loc[vm, "category"] = [rng.choice([c.lower(), c.upper(), c + " "]) for c in products_raw.loc[vm, "category"]]

products_raw.to_csv(RAW / "products.csv", index=False)
orders.to_csv(RAW / "orders.csv", index=False)
returns.to_csv(RAW / "returns.csv", index=False)
print(f"products={len(products_raw)} orders={len(orders)} returns={len(returns)}  (seed {SEED})")
