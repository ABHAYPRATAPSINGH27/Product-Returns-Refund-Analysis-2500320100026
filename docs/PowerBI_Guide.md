# Power BI guide (optional route)

1. Power BI Desktop -> Get Data -> Text/CSV: load `data/clean/products_clean.csv`, `orders_clean.csv`, `returns_clean.csv`, `rejected_returns.csv`.
2. Model view relationships: `products_clean[product_id]` 1->* `orders_clean[product_id]`; `orders_clean[order_id]` 1->* `returns_clean[order_id]`.
3. Add a measure table with these DAX measures:

```
Units Sold      = CALCULATE(SUM(orders_clean[quantity]), orders_clean[status] = "Delivered")
Units Returned  = SUM(returns_clean[return_qty])
```
(`returns_clean` already holds only valid returns on delivered orders.) To slice returns by month/region/category, add a column on `returns_clean`, e.g. `Order Month = LOOKUPVALUE(orders_clean[order_month], orders_clean[order_id], returns_clean[order_id])`, or let the relationship filter from `orders_clean`.
```
Return Rate %   = DIVIDE([Units Returned], [Units Sold]) * 100
Refund Value    = SUM(returns_clean[refund_amount])
Net Sales       = CALCULATE(SUM(orders_clean[net_sales]), orders_clean[status] = "Delivered")
Refund % Sales  = DIVIDE([Refund Value], [Net Sales]) * 100
Orphan Returns  = COUNTROWS(FILTER(rejected_returns, rejected_returns[reject_reason] = "orphan_no_matching_order"))
```
4. Visuals: 4 KPI cards (Return Rate %, Units Returned, Refund Value, Orphan Returns); bar chart return rate by category; top-10 products table; reason bar chart; monthly line chart.
5. Slicers: Region, Category (from products), Order Month. Add drill-through from category to product.
6. Check: total Return Rate % must show 9.32 with no slicer selected (same as `reports/kpis.json`).
7. Save as `reports/Returns_Dashboard.pbix`.
