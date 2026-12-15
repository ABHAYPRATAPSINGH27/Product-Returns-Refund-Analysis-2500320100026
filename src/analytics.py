"""Shared analysis functions used by the charts script, the notebook, the tests and the Streamlit app.
Definition: return rate % = returned units / units sold x 100, on DELIVERED orders only,
attributed to the month/product/region of the ORIGINAL order."""
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"

def load_clean():
    return (pd.read_csv(CLEAN / "products_clean.csv"), pd.read_csv(CLEAN / "orders_clean.csv"),
            pd.read_csv(CLEAN / "returns_clean.csv"), pd.read_csv(CLEAN / "rejected_returns.csv"))

def order_level():
    """One row per delivered order with product details and total returned units / refund."""
    p, o, r, _ = load_clean()
    agg = r.groupby("order_id").agg(returned_units=("return_qty", "sum"), refund_amount=("refund_amount", "sum")).reset_index()
    df = o.merge(p[["product_id", "product_name", "category"]], on="product_id").merge(agg, on="order_id", how="left")
    df[["returned_units", "refund_amount"]] = df[["returned_units", "refund_amount"]].fillna(0)
    df["order_date"] = pd.to_datetime(df.order_date)
    return df[df.status == "Delivered"].copy()

def apply_filters(df, regions=None, categories=None, months=None):
    if regions: df = df[df.region.isin(regions)]
    if categories: df = df[df.category.isin(categories)]
    if months: df = df[df.order_month.isin(months)]
    return df

def kpis(df):
    units, ret = int(df.quantity.sum()), int(df.returned_units.sum())
    sales, refund = float(df.net_sales.sum()), float(df.refund_amount.sum())
    return dict(orders=int(len(df)), units_sold=units, returned_units=ret,
                return_rate_pct=round(100 * ret / units, 2) if units else 0.0,
                net_sales=round(sales, 2), total_refund=round(refund, 2),
                refund_pct_of_sales=round(100 * refund / sales, 2) if sales else 0.0)

def rate_by(df, col):
    g = df.groupby(col).agg(units_sold=("quantity", "sum"), returned_units=("returned_units", "sum"),
                            refund=("refund_amount", "sum")).reset_index()
    g["return_rate_pct"] = (100 * g.returned_units / g.units_sold).round(2)
    return g.sort_values("return_rate_pct", ascending=False)
