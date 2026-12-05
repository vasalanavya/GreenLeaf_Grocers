
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

# Page settings
st.set_page_config(
    page_title="GreenLeaf Grocers Dashboard",
    page_icon="🥬",
    layout="wide"
)

# Database location
DATABASE_PATH = Path(__file__).resolve().parent / "greenleaf.db"

st.title("🥬 GreenLeaf Grocers")
st.subheader("Inventory and Sales Analytics Dashboard")

# Check database
if not DATABASE_PATH.exists():
    st.error("greenleaf.db was not found in the project folder.")
    st.stop()

# Connect to database
conn = sqlite3.connect(DATABASE_PATH)

# Get database tables
tables = pd.read_sql_query(
    "SELECT name FROM sqlite_master "
    "WHERE type='table' AND name NOT LIKE 'sqlite_%'",
    conn
)

if tables.empty:
    st.warning("No tables found in the database.")
    conn.close()
    st.stop()

st.success("Connected successfully to GreenLeaf database!")

# Find Products table
product_tables = [
    name for name in tables["name"]
    if name.lower() == "products"
]

if product_tables:
    product_table = product_tables[0]

    products = pd.read_sql_query(
        f'SELECT * FROM "{product_table}"',
        conn
    )

    st.header("Inventory Overview")

    if not products.empty:
        cols = {c.lower(): c for c in products.columns}

        if all(c in cols for c in
               ["product_id", "stock_qty", "reorder_level"]):

            total_products = len(products)

            available_stock = pd.to_numeric(
                products[cols["stock_qty"]],
                errors="coerce"
            ).fillna(0).sum()

            low_stock = (
                pd.to_numeric(products[cols["stock_qty"]],
                              errors="coerce").fillna(0)
                <=
                pd.to_numeric(products[cols["reorder_level"]],
                              errors="coerce").fillna(0)
            ).sum()

            out_of_stock = (
                pd.to_numeric(products[cols["stock_qty"]],
                              errors="coerce").fillna(0) == 0
            ).sum()

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Total Products", total_products)
            c2.metric("Available Stock", int(available_stock))
            c3.metric("Low Stock Items", int(low_stock))
            c4.metric("Out of Stock", int(out_of_stock))

            st.subheader("Product Details")
            st.dataframe(products, use_container_width=True)

            # Expiry analysis if expiry_date exists
            if "expiry_date" in cols:
                expiry = pd.to_datetime(
                    products[cols["expiry_date"]],
                    errors="coerce"
                )

                today = pd.Timestamp.today().normalize()
                days_left = (expiry - today).dt.days

                expiring = (
                    days_left.notna()
                    & (days_left >= 0)
                    & (days_left <= 30)
                ).sum()

                st.metric("Expiring Within 30 Days", int(expiring))

                st.subheader("Expiry Alert Details")
                st.dataframe(
                    products.loc[
                        days_left.notna() & (days_left <= 30)
                    ],
                    use_container_width=True
                )

        else:
            st.warning("Expected inventory columns were not found.")

else:
    st.warning("Products table was not found.")

# Display database tables
st.header("Database Tables")

st.dataframe(tables, use_container_width=True)

# Select and preview any database table
selected_table = st.selectbox(
    "Select a table to view",
    tables["name"].tolist()
)

table_data = pd.read_sql_query(
    f'SELECT * FROM "{selected_table}" LIMIT 1000',
    conn
)

st.subheader(f"{selected_table} Records")
st.dataframe(table_data, use_container_width=True)

conn.close()
