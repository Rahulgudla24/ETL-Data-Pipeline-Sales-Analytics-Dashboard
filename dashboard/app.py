import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import get_engine  # noqa: E402
from style import (  # noqa: E402
    NEGATIVE, PALETTE, POSITIVE, card, hero, inject_css, kpi_card, money, section, style_fig,
)

st.set_page_config(
    page_title="Sales Analytics Dashboard", page_icon="📊",
    layout="wide", initial_sidebar_state="expanded",
)
inject_css()


# ============================================================
# DATA
# ============================================================

@st.cache_resource
def engine():
    return get_engine()


@st.cache_data(ttl=3600)
def load_data() -> pd.DataFrame:
    query = """
        SELECT row_id, order_id, order_date, ship_date, ship_mode, customer_id,
               customer_name, segment, country_region, city, state_province,
               postal_code, region, product_id, category, sub_category,
               product_name, sales, quantity, discount, profit, shipping_days,
               is_returned
        FROM fact_sales
    """
    df = pd.read_sql(query, engine())
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["ship_date"] = pd.to_datetime(df["ship_date"])
    for col in ["sales", "profit", "discount"]:
        df[col] = df[col].astype(float)
    return df


try:
    df = load_data()
except Exception as e:
    st.error("Could not load data from fact_sales. Did you run `python run_pipeline.py`?")
    st.exception(e)
    st.stop()

if df.empty:
    st.warning("fact_sales is empty. Run `python run_pipeline.py` first.")
    st.stop()


# ============================================================
# SIDEBAR FILTERS
# ============================================================

st.sidebar.markdown('<div class="side-brand">📊 Sales Analytics</div>'
                    '<div class="side-sub">Filter the whole dashboard</div>',
                    unsafe_allow_html=True)

min_date, max_date = df["order_date"].min().date(), df["order_date"].max().date()
date_range = st.sidebar.date_input(
    "Order date", value=(min_date, max_date), min_value=min_date, max_value=max_date
)


def multiselect(label: str, column: str):
    options = sorted(df[column].dropna().unique())
    return st.sidebar.multiselect(label, options, default=options)


regions = multiselect("Region", "region")
categories = multiselect("Category", "category")
segments = multiselect("Customer segment", "segment")
ship_modes = multiselect("Ship mode", "ship_mode")
exclude_returns = st.sidebar.checkbox("Exclude returned orders")

if st.sidebar.button("🔄 Reload data from MySQL"):
    load_data.clear()
    st.rerun()

if not (isinstance(date_range, (tuple, list)) and len(date_range) == 2):
    st.info("Pick both a start and an end date in the sidebar to continue.")
    st.stop()

start_date, end_date = date_range
mask = (
    (df["order_date"].dt.date >= start_date) & (df["order_date"].dt.date <= end_date)
    & df["region"].isin(regions) & df["category"].isin(categories)
    & df["segment"].isin(segments) & df["ship_mode"].isin(ship_modes)
)
if exclude_returns:
    mask &= df["is_returned"] == 0
f = df[mask]

hero(
    "Sales Analytics Dashboard",
    "Sales, profit, customers, products and shipping performance from the Superstore ETL pipeline.",
    [f"📅 {start_date:%b %d, %Y} → {end_date:%b %d, %Y}",
     f"🧾 {len(f):,} of {len(df):,} records",
     "↩️ Returns excluded" if exclude_returns else "↩️ Returns included"],
)

if f.empty:
    st.warning("No data matches the selected filters. Please change your selections.")
    st.stop()


# ============================================================
# KPI VALUES
# ============================================================

monthly = (
    f.assign(month=f["order_date"].dt.to_period("M").astype(str))
    .groupby("month", as_index=False)
    .agg(sales=("sales", "sum"), profit=("profit", "sum"))
)


def mom(col: str):
    if len(monthly) < 2 or monthly[col].iloc[-2] == 0:
        return None
    last, prev = monthly[col].iloc[-1], monthly[col].iloc[-2]
    return (last - prev) / abs(prev) * 100


total_sales, total_profit = f["sales"].sum(), f["profit"].sum()
orders = f["order_id"].nunique()
margin = total_profit / total_sales * 100 if total_sales else 0


# ============================================================
# TABS
# ============================================================

tab_overview, tab_products, tab_people, tab_data = st.tabs(
    ["📈 Overview", "🛍️ Products", "👥 Customers & Shipping", "📋 Data"]
)

# ---------------- OVERVIEW ----------------
with tab_overview:
    cols = st.columns(4)
    with cols[0]:
        kpi_card("Total sales", money(total_sales), "💰", PALETTE[0], mom("sales"))
    with cols[1]:
        kpi_card("Total profit", money(total_profit), "📈", POSITIVE if total_profit >= 0 else NEGATIVE, mom("profit"))
    with cols[2]:
        kpi_card("Profit margin", f"{margin:.1f}%", "🎯", PALETTE[2])
    with cols[3]:
        kpi_card("Orders", f"{orders:,}", "🧾", PALETTE[1])

    cols = st.columns(4)
    with cols[0]:
        kpi_card("Customers", f"{f['customer_id'].nunique():,}", "👤", PALETTE[5])
    with cols[1]:
        kpi_card("Units sold", f"{f['quantity'].sum():,}", "📦", PALETTE[3])
    with cols[2]:
        kpi_card("Avg. order value", money(total_sales / orders), "🛒", PALETTE[4])
    with cols[3]:
        kpi_card("Avg. shipping days", f"{f['shipping_days'].mean():.1f}", "🚚", PALETTE[1])

    with card("trend"):
        section("Monthly trend", "Sales and profit by order month")
        choice = st.radio("Metric", ["Sales & Profit", "Sales", "Profit"], horizontal=True,
                          label_visibility="collapsed")
        ycols = {"Sales & Profit": ["sales", "profit"], "Sales": ["sales"], "Profit": ["profit"]}[choice]
        fig = px.area(monthly, x="month", y=ycols, markers=True,
                      labels={"value": "Amount ($)", "month": "", "variable": ""})
        fig.update_traces(line_width=2.5, opacity=0.85)
        fig.update_layout(hovermode="x unified")
        st.plotly_chart(style_fig(fig, 380, legend=len(ycols) > 1), width="stretch")

    c1, c2 = st.columns(2)
    with c1, card("category"):
        section("Sales by category", "Share of total sales")
        d = f.groupby("category", as_index=False)["sales"].sum()
        fig = px.pie(d, names="category", values="sales", hole=0.62, color_discrete_sequence=PALETTE)
        fig.update_traces(textinfo="percent", textfont_size=13, marker_line_color="#fff", marker_line_width=3)
        st.plotly_chart(style_fig(fig, 340, legend=True), width="stretch")
    with c2, card("region"):
        section("Sales & profit by region")
        d = f.groupby("region", as_index=False).agg(sales=("sales", "sum"), profit=("profit", "sum"))
        fig = px.bar(d, x="region", y=["sales", "profit"], barmode="group", text_auto=".2s",
                     labels={"value": "Amount ($)", "region": "", "variable": ""})
        fig.update_traces(marker_cornerradius=6)
        st.plotly_chart(style_fig(fig, 340, legend=True), width="stretch")

# ---------------- PRODUCTS ----------------
with tab_products:
    prod = f.groupby("product_name", as_index=False).agg(
        sales=("sales", "sum"), profit=("profit", "sum"), quantity=("quantity", "sum"))

    c1, c2 = st.columns(2)
    with c1, card("top"):
        section("🏆 Top 10 products", "By total sales")
        d = prod.nlargest(10, "sales").sort_values("sales")
        d["label"] = d["product_name"].str.slice(0, 38)
        fig = px.bar(d, x="sales", y="label", orientation="h", text_auto=".2s",
                     hover_data={"product_name": True, "label": False},
                     labels={"sales": "Sales ($)", "label": ""})
        fig.update_traces(marker_color=PALETTE[0], marker_cornerradius=6)
        st.plotly_chart(style_fig(fig, 430), width="stretch")
    with c2, card("loss"):
        section("📉 Top 10 loss-making products", "By total loss")
        d = prod[prod["profit"] < 0].nsmallest(10, "profit")
        if d.empty:
            st.info("No loss-making products for the selected filters.")
        else:
            d = d.sort_values("profit", ascending=False)
            d["label"] = d["product_name"].str.slice(0, 38)
            fig = px.bar(d, x="profit", y="label", orientation="h", text_auto=".2s",
                         hover_data={"product_name": True, "label": False},
                         labels={"profit": "Profit ($)", "label": ""})
            fig.update_traces(marker_color=NEGATIVE, marker_cornerradius=6)
            st.plotly_chart(style_fig(fig, 430), width="stretch")

    c1, c2 = st.columns(2)
    with c1, card("submargin"):
        section("🧮 Profit margin by sub-category", "Red = losing money")
        sub = f.groupby("sub_category", as_index=False).agg(sales=("sales", "sum"), profit=("profit", "sum"))
        sub["margin_pct"] = (sub["profit"] / sub["sales"] * 100).round(1)
        sub = sub.sort_values("margin_pct")
        fig = px.bar(sub, x="margin_pct", y="sub_category", orientation="h", text_auto=".1f",
                     labels={"margin_pct": "Profit margin (%)", "sub_category": ""})
        fig.update_traces(marker_color=[NEGATIVE if v < 0 else POSITIVE for v in sub["margin_pct"]],
                          marker_cornerradius=6)
        st.plotly_chart(style_fig(fig, 480), width="stretch")
    with c2, card("discount"):
        section("🏷️ Discounts vs profit", "Heavy discounts are where profit disappears")
        banded = f.assign(band=pd.cut(f["discount"], [-0.01, 0, 0.2, 0.4, 1.0],
                                      labels=["0%", "1-20%", "21-40%", "40%+"]))
        d = banded.groupby("band", observed=True, as_index=False).agg(profit=("profit", "sum"))
        fig = px.bar(d, x="band", y="profit", text_auto=".2s",
                     labels={"band": "Discount band", "profit": "Total profit ($)"})
        fig.update_traces(marker_color=[NEGATIVE if v < 0 else PALETTE[0] for v in d["profit"]],
                          marker_cornerradius=8)
        st.plotly_chart(style_fig(fig, 480), width="stretch")

# ---------------- CUSTOMERS & SHIPPING ----------------
with tab_people:
    c1, c2 = st.columns(2)
    with c1, card("segment"):
        section("Customer segments", "Sales by segment")
        d = f.groupby("segment", as_index=False).agg(
            sales=("sales", "sum"), profit=("profit", "sum"),
            orders=("order_id", "nunique"), customers=("customer_id", "nunique"))
        fig = px.bar(d, x="segment", y="sales", color="segment", text_auto=".2s",
                     color_discrete_sequence=PALETTE, labels={"sales": "Sales ($)", "segment": ""})
        fig.update_traces(marker_cornerradius=8)
        st.plotly_chart(style_fig(fig, 340), width="stretch")
    with c2, card("customers"):
        section("🥇 Top 10 customers", "By total sales")
        d = f.groupby("customer_name", as_index=False)["sales"].sum().nlargest(10, "sales").sort_values("sales")
        fig = px.bar(d, x="sales", y="customer_name", orientation="h", text_auto=".2s",
                     labels={"sales": "Sales ($)", "customer_name": ""})
        fig.update_traces(marker_color=PALETTE[5], marker_cornerradius=6)
        st.plotly_chart(style_fig(fig, 340), width="stretch")

    with card("shipping"):
        section("🚚 Shipping performance", "Average days from order to ship, by ship mode")
        ship = f.groupby("ship_mode", as_index=False).agg(
            orders=("order_id", "nunique"), avg_days=("shipping_days", "mean"),
            sales=("sales", "sum"), profit=("profit", "sum")).sort_values("avg_days")
        c1, c2 = st.columns([1, 1.3])
        with c1:
            fig = px.bar(ship, x="ship_mode", y="avg_days", text_auto=".1f",
                         labels={"avg_days": "Avg. days", "ship_mode": ""})
            fig.update_traces(marker_color=PALETTE[1], marker_cornerradius=8)
            st.plotly_chart(style_fig(fig, 300), width="stretch")
        with c2:
            st.dataframe(
                ship, hide_index=True, width="stretch",
                column_config={
                    "ship_mode": "Ship mode", "orders": "Orders",
                    "avg_days": st.column_config.NumberColumn("Avg. days", format="%.2f"),
                    "sales": st.column_config.NumberColumn("Sales", format="$%.0f"),
                    "profit": st.column_config.NumberColumn("Profit", format="$%.0f"),
                },
            )

# ---------------- DATA ----------------
with tab_data:
    cols = [
        "order_id", "order_date", "ship_date", "ship_mode", "customer_name", "segment",
        "region", "category", "sub_category", "product_name", "sales", "quantity",
        "discount", "profit", "shipping_days", "is_returned",
    ]
    with card("data"):
        section("Filtered records", f"{len(f):,} rows match the current filters")
        st.dataframe(
            f[cols], hide_index=True, width="stretch", height=480,
            column_config={
                "order_date": st.column_config.DateColumn("Order date"),
                "ship_date": st.column_config.DateColumn("Ship date"),
                "sales": st.column_config.NumberColumn("Sales", format="$%.2f"),
                "profit": st.column_config.NumberColumn("Profit", format="$%.2f"),
                "discount": st.column_config.NumberColumn("Discount", format="%.2f"),
                "is_returned": st.column_config.CheckboxColumn("Returned"),
            },
        )
        st.download_button("⬇️ Download filtered data (CSV)",
                           f[cols].to_csv(index=False).encode("utf-8"),
                           "filtered_sales_data.csv", "text/csv")

st.caption("ETL Data Pipeline & Sales Analytics  |  Python • Pandas • MySQL • SQLAlchemy • Plotly • Streamlit")
