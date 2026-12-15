"""Step 4 - KPIs and charts (saved as PNG for the report and as reports/kpis.json)."""
import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from analytics import *

CH = ROOT / "reports" / "charts"; CH.mkdir(parents=True, exist_ok=True)
df = order_level(); _, _, r, rej = load_clean()
k = kpis(df); k["orphan_return_rows"] = int((rej.reject_reason == "orphan_no_matching_order").sum())
k["rejected_return_rows"] = int(len(rej))
json.dump(k, open(ROOT / "reports" / "kpis.json", "w"), indent=2); print(k)

def save(name): plt.tight_layout(); plt.savefig(CH / name, dpi=130); plt.close()
cat = rate_by(df, "category").sort_values("return_rate_pct")
plt.figure(figsize=(7, 4)); plt.barh(cat.category, cat.return_rate_pct, color="#2a6fb0")
for i, v in enumerate(cat.return_rate_pct): plt.text(v + .2, i, f"{v}%", va="center")
plt.xlabel("Return rate (% of units sold)"); plt.title("Return rate by category"); save("return_rate_by_category.png")

prod = rate_by(df, "product_name"); prod = prod[prod.units_sold >= 50].head(10).sort_values("return_rate_pct")
plt.figure(figsize=(7, 4.5)); plt.barh(prod.product_name, prod.return_rate_pct, color="#c0392b")
plt.xlabel("Return rate (%)"); plt.title("Top 10 products by return rate (min 50 units sold)"); save("top10_products_return_rate.png")

rs = r.reason.value_counts().head(5).sort_values()
plt.figure(figsize=(7, 4)); plt.barh(rs.index, rs.values, color="#e67e22")
plt.xlabel("Return records"); plt.title("Top 5 return reasons"); save("top_reasons.png")

m = rate_by(df, "order_month").sort_values("order_month")
plt.figure(figsize=(8, 4)); plt.plot(m.order_month, m.return_rate_pct, marker="o", color="#27ae60")
plt.xticks(rotation=45); plt.ylabel("Return rate (%)"); plt.title("Monthly return rate (by order month)"); save("monthly_return_rate.png")
