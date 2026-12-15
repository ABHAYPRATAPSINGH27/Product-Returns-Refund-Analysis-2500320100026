"""Step 5 - Interactive dashboard.  Run:  streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import streamlit as st
from analytics import order_level, load_clean, apply_filters, kpis, rate_by

st.set_page_config(page_title="Product Returns & Refund Dashboard", layout="wide")
st.title("Product Returns and Refund Analysis")
st.caption("Return rate = returned units / units sold (delivered orders). Synthetic dataset, seed 42.")

@st.cache_data
def get_data():
    return order_level(), load_clean()[2], load_clean()[3]
df, rets, rej = get_data()

st.sidebar.header("Filters")
regions = st.sidebar.multiselect("Region", sorted(df.region.unique()))
cats = st.sidebar.multiselect("Category", sorted(df.category.unique()))
months = st.sidebar.multiselect("Order month", sorted(df.order_month.unique()))
f = apply_filters(df, regions, cats, months)
k = kpis(f)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Return rate", f"{k['return_rate_pct']}%")
c2.metric("Units returned", f"{k['returned_units']:,}")
c3.metric("Refund value", f"Rs {k['total_refund']:,.0f}")
c4.metric("Orphan return rows (all data)", int((rej.reject_reason == "orphan_no_matching_order").sum()))

a, b = st.columns(2)
with a:
    st.subheader("Return rate by category")
    st.bar_chart(rate_by(f, "category").set_index("category")["return_rate_pct"])
with b:
    st.subheader("Top 5 return reasons")
    ids = set(f.order_id)
    st.bar_chart(rets[rets.order_id.isin(ids)].reason.value_counts().head(5))
st.subheader("Monthly return rate")
st.line_chart(rate_by(f, "order_month").sort_values("order_month").set_index("order_month")["return_rate_pct"])
st.subheader("Products with highest return rate")
st.dataframe(rate_by(f, "product_name").query("units_sold >= 20").head(10), use_container_width=True)
