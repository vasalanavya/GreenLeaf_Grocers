import streamlit as st
import sqlite3
import pandas as pd
import io
from datetime import date, datetime
from werkzeug.security import check_password_hash

# ============================================================
# GREENLEAF GROcers - STREAMLIT INVENTORY & SALES SYSTEM
# Uses the existing SQLite database and table structure.
# ============================================================

st.set_page_config(
    page_title="GreenLeaf Grocers",
    page_icon="🥬",
    layout="wide"
)

DATABASE_NAME = "greenleaf.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def read_query(query, params=()):
    conn = get_connection()
    try:
        df = pd.read_sql_query(query, conn, params=params)
        return df
    finally:
        conn.close()


def execute_query(query, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def require_role(*roles):
    return st.session_state.get("role") in roles


def logout():
    for key in ["logged_in", "user_id", "username", "role", "cart"]:
        st.session_state.pop(key, None)
    st.rerun()


def login_screen():
    st.title("🥬 GreenLeaf Grocers")
    st.subheader("Inventory & Sales Management System")
    st.write("Please sign in using an account already registered in your GreenLeaf database.")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", use_container_width=True)

    if submitted:
        conn = get_connection()
        user = conn.execute(
            "SELECT user_id, username, password_hash, role FROM users WHERE username = ?",
            (username.strip(),)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            st.session_state.logged_in = True
            st.session_state.user_id = user["user_id"]
            st.session_state.username = user["username"]
            st.session_state.role = user["role"]
            st.session_state.cart = []
            st.success("Login successful.")
            st.rerun()
        else:
            st.error("Invalid username or password.")

    st.info("Admin and Cashier accounts must already exist in the users table.")


def dashboard_page():
    st.title("Dashboard")
    st.write(f"Welcome, **{st.session_state.username}**.")

    products = read_query("SELECT * FROM products")
    sales = read_query("SELECT * FROM sales")

    total_products = len(products)
    total_stock = int(products["stock_qty"].fillna(0).sum()) if not products.empty else 0
    low_count = int(((products["stock_qty"] > 0) &
                     (products["stock_qty"] <= products["reorder_level"])).sum()) if not products.empty else 0
    out_count = int((products["stock_qty"] == 0).sum()) if not products.empty else 0
    revenue = float(sales["total_amount"].sum()) if not sales.empty else 0.0
    orders = len(sales)

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Products", total_products)
    c2.metric("Available Stock", f"{total_stock:,}")
    c3.metric("Total Sales", f"₹{revenue:,.2f}")

    c4, c5, c6 = st.columns(3)
    c4.metric("Low Stock Items", low_count)
    c5.metric("Out of Stock Products", out_count)
    c6.metric("Total Bills", orders)

    if st.session_state.role == "admin":
        st.subheader("Quick inventory view")
        if not products.empty:
            st.dataframe(products[["product_id", "name", "category", "stock_qty",
                                   "reorder_level", "unit_price", "expiry_date"]],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No products are available yet.")


def products_page():
    st.title("Product Management")
    if not require_role("admin"):
        st.error("Admin access only.")
        return

    tab_view, tab_add, tab_edit, tab_delete = st.tabs(
        ["View / Search", "Add Product", "Edit Product", "Delete Product"]
    )

    with tab_view:
        search = st.text_input("Search product name")
        all_categories = read_query(
            "SELECT DISTINCT category FROM products WHERE category IS NOT NULL ORDER BY category"
        )
        categories = ["All"] + all_categories["category"].dropna().tolist()
        selected_category = st.selectbox("Filter by category", categories)
        query = """
            SELECT product_id, name, category, unit_price, stock_qty,
                   reorder_level, expiry_date, supplier_id
            FROM products WHERE name LIKE ?
        """
        params = [f"%{search}%"]
        if selected_category != "All":
            query += " AND category = ?"
            params.append(selected_category)
        query += " ORDER BY name"
        df = read_query(query, tuple(params))
        st.dataframe(df, use_container_width=True, hide_index=True)

    suppliers = read_query("SELECT supplier_id, name FROM suppliers ORDER BY name")
    supplier_options = {row["name"]: int(row["supplier_id"]) for _, row in suppliers.iterrows()}
    supplier_names = list(supplier_options.keys())

    with tab_add:
        st.subheader("Add a new product")
        if not supplier_names:
            st.warning("Add a supplier record to the suppliers table before adding a product.")
        with st.form("add_product_form"):
            name = st.text_input("Product name")
            category = st.text_input("Category")
            price = st.number_input("Unit price (₹)", min_value=0.0, step=1.0)
            stock = st.number_input("Available stock", min_value=0, step=1)
            reorder = st.number_input("Reorder level", min_value=0, step=1)
            expiry = st.date_input("Expiry date (optional)", value=None)
            supplier_name = st.selectbox("Supplier", supplier_names) if supplier_names else None
            add = st.form_submit_button("Add Product")
        if add:
            if not name.strip() or not category.strip():
                st.error("Product name and category are required.")
            elif price <= 0:
                st.error("Unit price must be greater than zero.")
            else:
                expiry_value = expiry.isoformat() if expiry else None
                sid = supplier_options[supplier_name] if supplier_name else None
                execute_query(
                    """INSERT INTO products
                    (name, category, unit_price, stock_qty, reorder_level, expiry_date, supplier_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (name.strip(), category.strip(), price, int(stock), int(reorder), expiry_value, sid)
                )
                st.success("Product added successfully.")
                st.rerun()

    with tab_edit:
        df_products = read_query("SELECT * FROM products ORDER BY name")
        if df_products.empty:
            st.info("No products to edit.")
        else:
            product_map = {
                f'{int(row.product_id)} - {row["name"]}': int(row.product_id)
                for _, row in df_products.iterrows()
            }
            selected = st.selectbox("Choose product to edit", list(product_map.keys()), key="edit_product_choice")
            pid = product_map[selected]
            row = df_products[df_products["product_id"] == pid].iloc[0]
            with st.form("edit_product_form"):
                new_name = st.text_input("Product name", value=str(row["name"]))
                new_category = st.text_input("Category", value=str(row["category"]))
                new_price = st.number_input("Unit price (₹)", min_value=0.0, value=float(row["unit_price"]), step=1.0)
                new_stock = st.number_input("Available stock", min_value=0, value=int(row["stock_qty"]), step=1)
                new_reorder = st.number_input("Reorder level", min_value=0, value=int(row["reorder_level"]), step=1)
                current_expiry = None
                if pd.notna(row["expiry_date"]) and str(row["expiry_date"]).strip():
                    try:
                        current_expiry = date.fromisoformat(str(row["expiry_date"]))
                    except ValueError:
                        current_expiry = None
                new_expiry = st.date_input("Expiry date", value=current_expiry)
                supplier_index = 0
                current_sid = row["supplier_id"]
                if supplier_names and pd.notna(current_sid) and int(current_sid) in supplier_options.values():
                    supplier_index = list(supplier_options.values()).index(int(current_sid))
                new_supplier_name = st.selectbox(
                    "Supplier", supplier_names, index=supplier_index
                ) if supplier_names else None
                update = st.form_submit_button("Update Product")
            if update:
                sid = supplier_options[new_supplier_name] if new_supplier_name else None
                execute_query(
                    """UPDATE products SET name=?, category=?, unit_price=?, stock_qty=?,
                    reorder_level=?, expiry_date=?, supplier_id=? WHERE product_id=?""",
                    (new_name.strip(), new_category.strip(), new_price, int(new_stock),
                     int(new_reorder), new_expiry.isoformat() if new_expiry else None, sid, pid)
                )
                st.success("Product updated successfully.")
                st.rerun()

    with tab_delete:
        df_products = read_query("SELECT product_id, name FROM products ORDER BY name")
        if df_products.empty:
            st.info("No products to delete.")
        else:
            delete_map = {
                f'{int(row.product_id)} - {row["name"]}': int(row.product_id)
                for _, row in df_products.iterrows()
            }
            selected_delete = st.selectbox("Choose product", list(delete_map.keys()), key="delete_product_choice")
            confirm = st.checkbox("I understand that deletion cannot be undone.")
            if st.button("Delete Product", disabled=not confirm):
                pid = delete_map[selected_delete]
                used = read_query("SELECT COUNT(*) AS n FROM sale_items WHERE product_id=?", (pid,)).iloc[0]["n"]
                if int(used) > 0:
                    st.error("Cannot delete this product because it has sales history.")
                else:
                    execute_query("DELETE FROM products WHERE product_id=?", (pid,))
                    st.success("Product deleted.")
                    st.rerun()


def suppliers_page():
    st.title("Supplier Management & Report")
    if not require_role("admin"):
        st.error("Admin access only.")
        return

    suppliers = read_query("""
        SELECT s.supplier_id, s.name AS supplier_name, s.phone, s.email,
               COUNT(p.product_id) AS total_products,
               COALESCE(SUM(p.stock_qty), 0) AS total_stock
        FROM suppliers s
        LEFT JOIN products p ON s.supplier_id = p.supplier_id
        GROUP BY s.supplier_id, s.name, s.phone, s.email
        ORDER BY s.name
    """)
    st.dataframe(suppliers, use_container_width=True, hide_index=True)

    st.subheader("Supplier report download")
    st.download_button(
        "Download Supplier Report CSV",
        suppliers.to_csv(index=False).encode("utf-8"),
        file_name="GreenLeaf_Supplier_Report.csv",
        mime="text/csv"
    )

    st.divider()
    st.subheader("Add a supplier")
    with st.form("add_supplier_form"):
        supplier_name = st.text_input("Supplier name")
        supplier_phone = st.text_input("Phone")
        supplier_email = st.text_input("Email")
        add_supplier = st.form_submit_button("Add Supplier")
    if add_supplier:
        if not supplier_name.strip():
            st.error("Supplier name is required.")
        else:
            execute_query(
                "INSERT INTO suppliers (name, phone, email) VALUES (?, ?, ?)",
                (supplier_name.strip(), supplier_phone.strip(), supplier_email.strip())
            )
            st.success("Supplier added successfully.")
            st.rerun()

    st.caption("The original Flask file included supplier reporting; this Streamlit version also adds a simple supplier-creation form.")


def inventory_page():
    st.title("Inventory Management")
    if not require_role("admin"):
        st.error("Admin access only.")
        return

    products = read_query("SELECT * FROM products ORDER BY name")
    if products.empty:
        st.info("No products found.")
        return

    today = pd.Timestamp(date.today())
    expiry_dates = pd.to_datetime(products["expiry_date"], errors="coerce")
    low = products[(products["stock_qty"] > 0) & (products["stock_qty"] <= products["reorder_level"])]
    out = products[products["stock_qty"] == 0]
    expired = products[(expiry_dates < today) & expiry_dates.notna()]
    expiring = products[(expiry_dates >= today) &
                        (expiry_dates <= today + pd.Timedelta(days=30)) &
                        expiry_dates.notna()]

    a, b, c = st.columns(3)
    a.metric("Total Products", len(products))
    b.metric("Available Stock", int(products["stock_qty"].sum()))
    c.metric("Healthy Stock", int((products["stock_qty"] > products["reorder_level"]).sum()))
    d, e, f = st.columns(3)
    d.metric("Low Stock Items", len(low))
    e.metric("Out of Stock", len(out))
    f.metric("Expiring in 30 Days", len(expiring))

    st.subheader("Low stock products")
    st.dataframe(low, use_container_width=True, hide_index=True)
    st.subheader("Out of stock products")
    st.dataframe(out, use_container_width=True, hide_index=True)
    st.subheader("Products expiring within 30 days")
    st.dataframe(expiring, use_container_width=True, hide_index=True)
    st.subheader("Already expired products")
    st.dataframe(expired, use_container_width=True, hide_index=True)

    stock_chart = pd.DataFrame({
        "Stock status": ["Healthy Stock", "Low Stock", "Out of Stock"],
        "Products": [
            int((products["stock_qty"] > products["reorder_level"]).sum()),
            len(low), len(out)
        ]
    }).set_index("Stock status")
    st.subheader("Stock status chart")
    st.bar_chart(stock_chart)

    category_chart = products.groupby("category", as_index=True)["stock_qty"].sum().sort_values(ascending=False)
    st.subheader("Category-wise available stock")
    st.bar_chart(category_chart)

    st.download_button(
        "Download Inventory Report CSV",
        products[["product_id", "name", "category", "stock_qty", "reorder_level",
                  "unit_price", "expiry_date"]].to_csv(index=False).encode("utf-8"),
        file_name="GreenLeaf_Inventory_Report.csv",
        mime="text/csv"
    )


def billing_page():
    st.title("Billing")
    if not require_role("cashier"):
        st.error("Cashier access only.")
        return

    products = read_query(
        "SELECT product_id, name, unit_price, stock_qty FROM products WHERE stock_qty > 0 ORDER BY name"
    )
    if products.empty:
        st.warning("No products are currently available for sale.")
        return

    product_labels = {
        f'{int(row.product_id)} - {row["name"]} (Stock: {int(row["stock_qty"])})': int(row.product_id)
        for _, row in products.iterrows()
    }

    st.subheader("Add items to bill")
    selected_label = st.selectbox("Product", list(product_labels.keys()))
    selected_id = product_labels[selected_label]
    selected_row = products[products["product_id"] == selected_id].iloc[0]
    quantity = st.number_input(
        "Quantity", min_value=1, max_value=int(selected_row["stock_qty"]), value=1, step=1
    )

    if st.button("Add to Cart"):
        cart = st.session_state.get("cart", [])
        existing = next((item for item in cart if item["product_id"] == selected_id), None)
        if existing:
            existing["quantity"] += int(quantity)
        else:
            cart.append({
                "product_id": selected_id,
                "name": selected_row["name"],
                "price": float(selected_row["unit_price"]),
                "quantity": int(quantity)
            })
        st.session_state.cart = cart
        st.rerun()

    cart = st.session_state.get("cart", [])
    st.subheader("Current bill")
    if cart:
        cart_df = pd.DataFrame(cart)
        cart_df["line_total"] = cart_df["price"] * cart_df["quantity"]
        st.dataframe(cart_df, use_container_width=True, hide_index=True)
        subtotal = float(cart_df["line_total"].sum())
        discount = st.number_input("Discount (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
        discount_amount = subtotal * discount / 100
        final_amount = round(subtotal - discount_amount, 2)

        x, y, z = st.columns(3)
        x.metric("Subtotal", f"₹{subtotal:,.2f}")
        y.metric("Discount", f"₹{discount_amount:,.2f}")
        z.metric("Final Amount", f"₹{final_amount:,.2f}")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Complete Sale", type="primary"):
                conn = get_connection()
                try:
                    cur = conn.cursor()
                    # Recheck available stock before committing the sale.
                    for item in cart:
                        current = cur.execute(
                            "SELECT stock_qty FROM products WHERE product_id=?",
                            (item["product_id"],)
                        ).fetchone()
                        if current is None or int(item["quantity"]) > int(current["stock_qty"]):
                            raise ValueError(f"Insufficient stock for {item['name']}.")
                    now = datetime.now()
                    cur.execute(
                        """INSERT INTO sales (sale_date, sale_time, user_id, total_amount, discount)
                           VALUES (?, ?, ?, ?, ?)""",
                        (now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"),
                         st.session_state.user_id, final_amount, discount)
                    )
                    sale_id = cur.lastrowid
                    for item in cart:
                        cur.execute(
                            "INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                            (sale_id, item["product_id"], item["quantity"], item["price"])
                        )
                        cur.execute(
                            "UPDATE products SET stock_qty = stock_qty - ? WHERE product_id=?",
                            (item["quantity"], item["product_id"])
                        )
                    conn.commit()
                    st.session_state.cart = []
                    st.success(f"Bill #{sale_id} created. Final amount: ₹{final_amount:,.2f}")
                    st.rerun()
                except Exception as exc:
                    conn.rollback()
                    st.error(f"Could not complete sale: {exc}")
                finally:
                    conn.close()
        with col2:
            if st.button("Clear Cart"):
                st.session_state.cart = []
                st.rerun()
    else:
        st.info("Your cart is empty. Add a product to begin billing.")


def sales_history_page():
    st.title("Sales History")
    if not require_role("admin", "cashier"):
        st.error("Please log in.")
        return

    sales = read_query("""
        SELECT s.sale_id, s.sale_date, s.sale_time, s.total_amount, s.discount,
               GROUP_CONCAT(p.name, ', ') AS products,
               SUM(si.quantity) AS total_quantity
        FROM sales s
        LEFT JOIN sale_items si ON s.sale_id = si.sale_id
        LEFT JOIN products p ON si.product_id = p.product_id
        GROUP BY s.sale_id, s.sale_date, s.sale_time, s.total_amount, s.discount
        ORDER BY s.sale_id DESC
    """)
    st.dataframe(sales, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Sales History CSV",
        sales.to_csv(index=False).encode("utf-8"),
        file_name="GreenLeaf_Sales_History.csv",
        mime="text/csv"
    )


def sales_analytics_page():
    st.title("Sales Analytics")
    if not require_role("admin"):
        st.error("Admin access only.")
        return

    totals = read_query("""
        SELECT COALESCE(SUM(total_amount), 0) AS total_revenue,
               COUNT(*) AS total_orders
        FROM sales
    """).iloc[0]
    today = date.today().isoformat()
    month = date.today().strftime("%Y-%m")
    today_sales = read_query(
        "SELECT COALESCE(SUM(total_amount), 0) AS amount FROM sales WHERE sale_date=?",
        (today,)
    ).iloc[0]["amount"]
    month_sales = read_query(
        "SELECT COALESCE(SUM(total_amount), 0) AS amount FROM sales WHERE strftime('%Y-%m', sale_date)=?",
        (month,)
    ).iloc[0]["amount"]

    a, b, c, d = st.columns(4)
    a.metric("Total Revenue", f"₹{float(totals['total_revenue']):,.2f}")
    b.metric("Total Orders", int(totals["total_orders"]))
    c.metric("Today's Sales", f"₹{float(today_sales):,.2f}")
    d.metric("This Month's Sales", f"₹{float(month_sales):,.2f}")

    daily = read_query("""
        SELECT sale_date, COUNT(*) AS orders, SUM(total_amount) AS revenue
        FROM sales GROUP BY sale_date ORDER BY sale_date
    """)
    monthly = read_query("""
        SELECT strftime('%Y-%m', sale_date) AS month,
               COUNT(*) AS orders, SUM(total_amount) AS revenue
        FROM sales GROUP BY strftime('%Y-%m', sale_date) ORDER BY month
    """)
    top_products = read_query("""
        SELECT p.name, SUM(si.quantity) AS total_sold
        FROM sale_items si JOIN products p ON si.product_id=p.product_id
        GROUP BY p.product_id, p.name
        ORDER BY total_sold DESC LIMIT 5
    """)

    st.subheader("Daily sales")
    if not daily.empty:
        st.line_chart(daily.set_index("sale_date")["revenue"])
        st.dataframe(daily, use_container_width=True, hide_index=True)
    else:
        st.info("No sales data available yet.")

    st.subheader("Monthly sales")
    if not monthly.empty:
        st.bar_chart(monthly.set_index("month")["revenue"])
        st.dataframe(monthly, use_container_width=True, hide_index=True)

    st.subheader("Top 5 best-selling products")
    if not top_products.empty:
        st.bar_chart(top_products.set_index("name")["total_sold"])
        st.dataframe(top_products, use_container_width=True, hide_index=True)
    else:
        st.info("No product sales have been recorded yet.")

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        daily.to_excel(writer, sheet_name="Daily Sales", index=False)
        monthly.to_excel(writer, sheet_name="Monthly Sales", index=False)
        top_products.to_excel(writer, sheet_name="Top Products", index=False)
    st.download_button(
        "Download Sales Analytics Excel",
        output.getvalue(),
        file_name="GreenLeaf_Sales_Analytics.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


def reports_page():
    st.title("Sales Reports")
    if not require_role("admin"):
        st.error("Admin access only.")
        return
    sales = read_query("""
        SELECT sale_id, sale_date, sale_time, user_id, total_amount, discount
        FROM sales ORDER BY sale_id DESC
    """)
    st.dataframe(sales, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Sales Report CSV",
        sales.to_csv(index=False).encode("utf-8"),
        file_name="GreenLeaf_Sales_Report.csv",
        mime="text/csv"
    )


# ---------------- MAIN APP ----------------
if not st.session_state.get("logged_in"):
    login_screen()
else:
    st.sidebar.title("🥬 GreenLeaf Grocers")
    st.sidebar.write(f"User: **{st.session_state.username}**")
    st.sidebar.write(f"Role: **{st.session_state.role.title()}**")

    if st.session_state.role == "admin":
        pages = [
            "Dashboard", "Product Management", "Inventory Management",
            "Sales Reports", "Sales History", "Sales Analytics",
            "Supplier Management"
        ]
    else:
        pages = ["Dashboard", "Billing", "Sales History"]

    selected_page = st.sidebar.radio("Navigate", pages)
    if st.sidebar.button("Logout", use_container_width=True):
        logout()

    if selected_page == "Dashboard":
        dashboard_page()
    elif selected_page == "Product Management":
        products_page()
    elif selected_page == "Inventory Management":
        inventory_page()
    elif selected_page == "Billing":
        billing_page()
    elif selected_page == "Sales History":
        sales_history_page()
    elif selected_page == "Sales Analytics":
        sales_analytics_page()
    elif selected_page == "Sales Reports":
        reports_page()
    elif selected_page == "Supplier Management":
        suppliers_page()
