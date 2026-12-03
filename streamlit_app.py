
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# -------------------------------------------------
# PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="GreenLeaf Grocers Analytics",
    page_icon="🥬",
    layout="wide"
)

# -------------------------------------------------
# DATABASE CONNECTION
# -------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "greenleaf.db"


def get_data(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()
    return df


# -------------------------------------------------
# LOAD DATABASE TABLES
# -------------------------------------------------

if not DB_PATH.exists():
    st.error("greenleaf.db was not found in the project folder.")
    st.stop()

try:
    products = get_data("SELECT * FROM products")
    sales = get_data("SELECT * FROM sales")
    sale_items = get_data("SELECT * FROM sale_items")
    suppliers = get_data("SELECT * FROM suppliers")

except Exception as e:
    st.error(f"Database error: {e}")
    st.stop()


# -------------------------------------------------
# PREPARE DATA
# -------------------------------------------------

sales["sale_date"] = pd.to_datetime(
    sales["sale_date"], errors="coerce"
)

sales["total_amount"] = pd.to_numeric(
    sales["total_amount"], errors="coerce"
).fillna(0)

products["stock_qty"] = pd.to_numeric(
    products["stock_qty"], errors="coerce"
).fillna(0)

products["reorder_level"] = pd.to_numeric(
    products["reorder_level"], errors="coerce"
).fillna(0)

# Join sales, sale items and products
if not sale_items.empty:
    sales_details = sale_items.merge(
        sales[["sale_id", "sale_date"]],
        on="sale_id",
        how="left"
    )

    sales_details = sales_details.merge(
        products[["product_id", "name", "category"]],
        on="product_id",
        how="left"
    )
else:
    sales_details = pd.DataFrame(
        columns=[
            "sale_id", "sale_date", "quantity",
            "price", "name", "category"
        ]
    )


# -------------------------------------------------
# DASHBOARD TITLE
# -------------------------------------------------

st.title("🥬 GreenLeaf Grocers")
st.subheader("Inventory and Sales Analytics Dashboard")

st.caption("Live dashboard connected to your GreenLeaf SQLite database.")

# -------------------------------------------------
# SIDEBAR FILTER
# -------------------------------------------------

st.sidebar.header("Dashboard Filters")

if not sales.empty and sales["sale_date"].notna().any():

    valid_dates = sales["sale_date"].dropna()

    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()

    selected_dates = st.sidebar.date_input(
        "Select Sales Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
        start_date, end_date = selected_dates

        filtered_sales = sales[
            sales["sale_date"].dt.date.between(
                start_date, end_date
            )
        ]
    else:
        filtered_sales = sales.copy()

else:
    filtered_sales = sales.copy()

# -------------------------------------------------
# KPI CALCULATIONS
# -------------------------------------------------

total_revenue = filtered_sales["total_amount"].sum()

total_orders = filtered_sales["sale_id"].nunique()

total_products = len(products)

available_stock = products["stock_qty"].sum()

low_stock = products[
    products["stock_qty"] <= products["reorder_level"]
]

out_of_stock = products[
    products["stock_qty"] == 0
]

# -------------------------------------------------
# KPI CARDS
# -------------------------------------------------

st.markdown("### Business Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Sales", f"₹{total_revenue:,.2f}")
c2.metric("Total Orders", total_orders)
c3.metric("Total Products", total_products)
c4.metric("Available Stock", f"{available_stock:,.0f}")

c5, c6, c7 = st.columns(3)

c5.metric("Low Stock Products", len(low_stock))
c6.metric("Out of Stock Products", len(out_of_stock))
c7.metric("Total Suppliers", len(suppliers))

st.divider()

# -------------------------------------------------
# DAILY SALES TREND
# -------------------------------------------------

st.subheader("Daily Sales Trend")

if not filtered_sales.empty:

    daily_sales = (
        filtered_sales.groupby(
            filtered_sales["sale_date"].dt.date
        )["total_amount"]
        .sum()
        .reset_index()
    )

    daily_sales.columns = ["Date", "Sales"]

    fig = px.line(
        daily_sales,
        x="Date",
        y="Sales",
        markers=True,
        title="Daily Revenue"
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No sales records available for the selected dates.")

# -------------------------------------------------
# MONTHLY SALES
# -------------------------------------------------

st.subheader("Monthly Sales Comparison")

if not filtered_sales.empty:

    filtered_sales["Month"] = (
        filtered_sales["sale_date"].dt.to_period("M").astype(str)
    )

    monthly_sales = (
        filtered_sales.groupby("Month")["total_amount"]
        .sum()
        .reset_index()
    )

    fig = px.bar(
        monthly_sales,
        x="Month",
        y="total_amount",
        title="Monthly Revenue",
        labels={"total_amount": "Sales"}
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No monthly sales data available.")

# -------------------------------------------------
# TOP SELLING PRODUCTS
# -------------------------------------------------

st.subheader("Top Selling Products")

if not sales_details.empty:

    top_products = (
        sales_details.groupby("name")["quantity"]
        .sum()
        .reset_index()
        .sort_values("quantity", ascending=False)
        .head(10)
    )

    fig = px.bar(
        top_products,
        x="name",
        y="quantity",
        title="Top 10 Products by Quantity Sold",
        labels={
            "name": "Product",
            "quantity": "Units Sold"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No product sales details available.")

# -------------------------------------------------
# INVENTORY STATUS
# -------------------------------------------------

st.subheader("Inventory Status")

inventory_status = pd.DataFrame({
    "Stock Status": [
        "Healthy Stock",
        "Low Stock",
        "Out of Stock"
    ],
    "Products": [
        len(products[
            products["stock_qty"] > products["reorder_level"]
        ]),
        len(low_stock[low_stock["stock_qty"] > 0]),
        len(out_of_stock)
    ]
})

fig = px.pie(
    inventory_status,
    names="Stock Status",
    values="Products",
    title="Product Stock Distribution",
    hole=0.4
)

st.plotly_chart(fig, use_container_width=True)

# -------------------------------------------------
# CATEGORY-WISE STOCK
# -------------------------------------------------

st.subheader("Category-wise Inventory")

if not products.empty:

    category_stock = (
        products.groupby("category")["stock_qty"]
        .sum()
        .reset_index()
    )

    fig = px.bar(
        category_stock,
        x="category",
        y="stock_qty",
        title="Stock Available by Category",
        labels={
            "category": "Category",
            "stock_qty": "Available Stock"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

# -------------------------------------------------
# LOW STOCK PRODUCTS
# -------------------------------------------------

st.subheader("Low Stock Products")

if not low_stock.empty:
    st.dataframe(
        low_stock[
            ["product_id", "name", "stock_qty", "reorder_level"]
        ],
        use_container_width=True,
        hide_index=True
    )
else:
    st.success("No low-stock products.")

# -------------------------------------------------
# EXPIRY ANALYSIS
# -------------------------------------------------

st.subheader("Expiry Alerts")

if not products.empty:

    products["expiry_date"] = pd.to_datetime(
        products["expiry_date"], errors="coerce"
    )

    today = pd.Timestamp.today().normalize()
    next_30_days = today + pd.Timedelta(days=30)

    expired = products[
        products["expiry_date"].notna()
        & (products["expiry_date"] < today)
    ]

    expiring_soon = products[
        products["expiry_date"].notna()
        & (products["expiry_date"] >= today)
        & (products["expiry_date"] <= next_30_days)
    ]

    st.write(f"**Expired Products:** {len(expired)}")
    st.write(f"**Expiring Within 30 Days:** {len(expiring_soon)}")

    if not expiring_soon.empty:
        st.dataframe(
            expiring_soon[
                ["product_id", "name", "expiry_date", "stock_qty"]
            ],
            use_container_width=True,
            hide_index=True
        )

# -------------------------------------------------
# FOOTER
# -------------------------------------------------

st.divider()
st.caption("GreenLeaf Grocers | Inventory and Sales Analytics")
