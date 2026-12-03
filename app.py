from flask import flash
from datetime import date
from datetime import datetime
import sqlite3
from flask import render_template, session, redirect, url_for
from database import get_connection
import csv
import io
from flask import Response
from flask import (
    Flask, render_template, request,
    redirect, url_for, session
)

from werkzeug.security import check_password_hash

from database import get_connection


app = Flask(__name__)

# Development secret key.
# Replace with a secure environment-based key before deployment.
app.secret_key = "greenleaf-development-secret"


# Login page
@app.route("/", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT user_id, username, password_hash, role
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()
        conn.close()

        # Verify password
        if user and check_password_hash(user[2], password):

            session["user_id"] = user[0]
            session["username"] = user[1]
            session["role"] = user[3]

            return redirect(url_for("dashboard"))

        else:
            error = "Invalid username or password!"

    return render_template("login.html", error=error)


# Dashboard page
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        username=session["username"],
        role=session["role"]
    )



# Check whether the logged-in user is an admin
def admin_required():

    if "user_id" not in session:
        return False

    if session.get("role") != "admin":
        return False

    return True


# View, search and filter products
@app.route("/products")
def products_page():

    if not admin_required():
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT product_id, name, category, unit_price,
               stock_qty, reorder_level, expiry_date
        FROM products
        WHERE 1=1
    """

    params = []

    if search:
        query += " AND name LIKE ?"
        params.append("%" + search + "%")

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY name"

    cursor.execute(query, params)
    products = cursor.fetchall()

    cursor.execute("""
        SELECT DISTINCT category
        FROM products
        ORDER BY category
    """)

    categories = [row[0] for row in cursor.fetchall()]

    conn.close()

    return render_template(
        "products.html",
        products=products,
        categories=categories,
        search=search,
        category=category
    )


# Add a new product
@app.route("/products/add", methods=["GET", "POST"])
def add_product():

    if not admin_required():
        return redirect(url_for("login"))

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT supplier_id, name FROM suppliers
        ORDER BY name
    """)

    suppliers = cursor.fetchall()
    conn.close()

    error = None

    if request.method == "POST":

        try:
            name = request.form["name"].strip()
            category = request.form["category"].strip()
            price = float(request.form["unit_price"])
            stock = int(request.form["stock_qty"])
            reorder = int(request.form["reorder_level"])
            expiry = request.form.get("expiry_date") or None
            supplier_id = int(request.form["supplier_id"])

            if not name or not category:
                raise ValueError("Name and category are required.")

            if price <= 0 or stock < 0 or reorder < 0:
                raise ValueError("Enter valid price and stock values.")

            if expiry:
                date.fromisoformat(expiry)

            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO products
                (name, category, unit_price, stock_qty,
                 reorder_level, expiry_date, supplier_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                name, category, price, stock,
                reorder, expiry, supplier_id
            ))

            conn.commit()
            conn.close()

            flash("Product added successfully!")
            return redirect(url_for("products_page"))

        except (ValueError, TypeError, KeyError) as e:
            error = str(e)

        except Exception:
            error = "Unable to add product. Please check the details."

    return render_template(
        "product_form.html",
        title="Add New Product",
        button_text="Add Product",
        product=None,
        suppliers=suppliers,
        error=error
    )


# Edit an existing product
@app.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    if not admin_required():
        return redirect(url_for("login"))

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT product_id, name, category, unit_price,
               stock_qty, reorder_level, expiry_date, supplier_id
        FROM products
        WHERE product_id = ?
    """, (product_id,))

    product = cursor.fetchone()

    cursor.execute("""
        SELECT supplier_id, name FROM suppliers
        ORDER BY name
    """)

    suppliers = cursor.fetchall()
    conn.close()

    if not product:
        return "Product not found", 404

    error = None

    if request.method == "POST":

        try:
            name = request.form["name"].strip()
            category = request.form["category"].strip()
            price = float(request.form["unit_price"])
            stock = int(request.form["stock_qty"])
            reorder = int(request.form["reorder_level"])
            expiry = request.form.get("expiry_date") or None
            supplier_id = int(request.form["supplier_id"])

            if not name or not category:
                raise ValueError("Name and category are required.")

            if price <= 0 or stock < 0 or reorder < 0:
                raise ValueError("Enter valid price and stock values.")

            if expiry:
                date.fromisoformat(expiry)

            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE products
                SET name = ?, category = ?, unit_price = ?,
                    stock_qty = ?, reorder_level = ?,
                    expiry_date = ?, supplier_id = ?
                WHERE product_id = ?
            """, (
                name, category, price, stock,
                reorder, expiry, supplier_id, product_id
            ))

            conn.commit()
            conn.close()

            flash("Product updated successfully!")
            return redirect(url_for("products_page"))

        except (ValueError, TypeError, KeyError) as e:
            error = str(e)

        except Exception:
            error = "Unable to update product. Please check the details."

    return render_template(
        "product_form.html",
        title="Edit Product",
        button_text="Update Product",
        product=product,
        suppliers=suppliers,
        error=error
    )


# Delete a product
@app.route("/products/delete/<int:product_id>", methods=["POST"])
def delete_product(product_id):

    if not admin_required():
        return redirect(url_for("login"))

    conn = get_connection()
    cursor = conn.cursor()

    # Do not delete products already used in sales
    cursor.execute("""
        SELECT COUNT(*)
        FROM sale_items
        WHERE product_id = ?
    """, (product_id,))

    used_in_sales = cursor.fetchone()[0]

    if used_in_sales > 0:
        conn.close()
        flash("Cannot delete this product because it has sales history.")
        return redirect(url_for("products_page"))

    cursor.execute("""
        DELETE FROM products
        WHERE product_id = ?
    """, (product_id,))

    conn.commit()
    conn.close()

    flash("Product deleted successfully!")

    return redirect(url_for("products_page"))
# Admin-only reports page example
@app.route("/reports")
def reports_page():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "admin":
        return "Access denied! Admin only.", 403

    return "Sales Reports - Coming in a later step"

@app.route("/inventory")
def inventory_page():

    # Admin-only access
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return "Access denied! Admin only.", 403

    conn = get_connection()
    cursor = conn.cursor()

    # 1. Total products
    cursor.execute("""
        SELECT COUNT(*)
        FROM products
    """)
    total_products = cursor.fetchone()[0]

    # 2. Low stock products
    cursor.execute("""
        SELECT product_id, name, category,
               stock_qty, reorder_level
        FROM products
        WHERE stock_qty <= reorder_level
        ORDER BY stock_qty ASC
    """)
    low_stock = cursor.fetchall()

    # 3. Products expiring within 15 days
    cursor.execute("""
        SELECT product_id, name, stock_qty, expiry_date
        FROM products
        WHERE expiry_date IS NOT NULL
        AND date(expiry_date) >= date('now')
        AND date(expiry_date) <= date('now', '+15 days')
        AND stock_qty > 0
        ORDER BY expiry_date ASC
    """)
    expiring_soon = cursor.fetchall()

    # 4. Expired products still in stock
    cursor.execute("""
        SELECT product_id, name, stock_qty, expiry_date
        FROM products
        WHERE expiry_date IS NOT NULL
        AND date(expiry_date) < date('now')
        AND stock_qty > 0
        ORDER BY expiry_date ASC
    """)
    expired_products = cursor.fetchall()

    conn.close()

    return render_template(
        "inventory.html",
        total_products=total_products,
        low_stock=low_stock,
        low_count=len(low_stock),
        expiring_soon=expiring_soon,
        expiry_count=len(expiring_soon),
        expired_products=expired_products,
        expired_count=len(expired_products)
    )


@app.route("/billing", methods=["GET", "POST"])
def billing_page():

    # Only logged-in cashiers can access billing
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "cashier":
        return "Access denied! Cashier only.", 403

    conn = get_connection()
    cursor = conn.cursor()

    # Get products that are available for sale
    cursor.execute("""
        SELECT product_id, name, unit_price, stock_qty
        FROM products
        WHERE stock_qty > 0
        ORDER BY name
    """)

    products = cursor.fetchall()

    if request.method == "POST":

        product_ids = request.form.getlist("product_id[]")
        quantities = request.form.getlist("quantity[]")
        discount = request.form.get("discount", "0")

        try:
            discount = float(discount)

            if not 0 <= discount <= 100:
                raise ValueError("Discount must be between 0 and 100.")

            # Combine repeated products in the bill
            cart = {}

            for pid, qty in zip(product_ids, quantities):

                if not pid or not qty:
                    continue

                pid = int(pid)
                qty = int(qty)

                if qty <= 0:
                    raise ValueError("Quantity must be greater than zero.")

                cart[pid] = cart.get(pid, 0) + qty

            if not cart:
                raise ValueError("Please select at least one product.")

            subtotal = 0
            bill_items = []

            # Validate stock and calculate subtotal
            for pid, qty in cart.items():

                cursor.execute("""
                    SELECT name, unit_price, stock_qty
                    FROM products
                    WHERE product_id = ?
                """, (pid,))

                product = cursor.fetchone()

                if product is None:
                    raise ValueError("Selected product does not exist.")

                name, price, stock = product

                if qty > stock:
                    raise ValueError(
                        f"Insufficient stock for {name}. Available: {stock}"
                    )

                subtotal += float(price) * qty

                bill_items.append((pid, qty, float(price)))

            discount_amount = subtotal * discount / 100
            final_amount = round(subtotal - discount_amount, 2)

            # Start database transaction
            cursor.execute("""
                INSERT INTO sales
                (sale_date, sale_time, user_id, total_amount)
                VALUES (?, ?, ?, ?)
            """, (
                datetime.now().strftime("%Y-%m-%d"),
                datetime.now().strftime("%H:%M:%S"),
                session["user_id"],
                final_amount
            ))

            sale_id = cursor.lastrowid

            # Save items and deduct stock
            for pid, qty, price in bill_items:

                cursor.execute("""
                    INSERT INTO sale_items
                    (sale_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, (sale_id, pid, qty, price))

                cursor.execute("""
                    UPDATE products
                    SET stock_qty = stock_qty - ?
                    WHERE product_id = ?
                """, (qty, pid))

            conn.commit()

            flash(
                f"Bill #{sale_id} created successfully! "
                f"Final amount: Rs. {final_amount:.2f}",
                "success"
            )

            conn.close()
            return redirect(url_for("billing_page"))

        except (ValueError, TypeError) as e:

            conn.rollback()
            flash(str(e), "error")

        except Exception as e:

         conn.rollback()

        print("BILLING ERROR:", repr(e))

        flash(f"Billing Error: {e}", "error")

            
        conn.close()

    return render_template(
        "billing.html",
        products=products
    )


@app.route("/sales-history")
def sales_history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_connection()
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            s.sale_id,
            s.sale_date,
            s.sale_time,
            s.total_amount,
            GROUP_CONCAT(p.name, ', ') AS products,
            SUM(si.quantity) AS total_quantity
        FROM sales s
        LEFT JOIN sale_items si
            ON s.sale_id = si.sale_id
        LEFT JOIN products p
            ON si.product_id = p.product_id
        GROUP BY
            s.sale_id,
            s.sale_date,
            s.sale_time,
            s.total_amount
        ORDER BY s.sale_id DESC
    """)

    sales = cursor.fetchall()
    conn.close()

    return render_template(
        "sales_history.html",
        sales=sales
    )

from datetime import date

@app.route("/sales-analytics")
def sales_analytics():
    if not admin_required():
     return redirect(url_for("dashboard"))

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    today = date.today().isoformat()
    current_month = date.today().strftime("%Y-%m")

    # Total revenue and orders
    cursor.execute("""
        SELECT
            COALESCE(SUM(total_amount), 0) AS total_revenue,
            COUNT(*) AS total_orders
        FROM sales
    """)
    totals = cursor.fetchone()

    # Today's sales
    cursor.execute("""
        SELECT COALESCE(SUM(total_amount), 0)
        FROM sales
        WHERE sale_date = ?
    """, (today,))
    today_sales = cursor.fetchone()[0]

    # Current month's sales
    cursor.execute("""
        SELECT COALESCE(SUM(total_amount), 0)
        FROM sales
        WHERE strftime('%Y-%m', sale_date) = ?
    """, (current_month,))
    monthly_sales = cursor.fetchone()[0]

    # Daily sales summary
    cursor.execute("""
        SELECT sale_date,
               COUNT(*) AS orders,
               SUM(total_amount) AS revenue
        FROM sales
        GROUP BY sale_date
        ORDER BY sale_date ASC
    """)
    daily_summary = cursor.fetchall()
    print("DAILY SALES DATA:", daily_summary)
    # Monthly sales summary
    cursor.execute("""
        SELECT strftime('%Y-%m', sale_date) AS month,
               COUNT(*) AS orders,
               SUM(total_amount) AS revenue
        FROM sales
        GROUP BY strftime('%Y-%m', sale_date)
        ORDER BY month DESC
    """)
    monthly_summary = cursor.fetchall()

    # Best-selling products
    cursor.execute("""
        SELECT p.name,
               SUM(si.quantity) AS total_sold
        FROM sale_items si
        JOIN products p
        ON si.product_id = p.product_id
        GROUP BY p.product_id, p.name
        ORDER BY total_sold DESC
        LIMIT 5
    """)
    top_products = cursor.fetchall()
    daily_summary = [dict(row) for row in daily_summary]

    monthly_summary = [dict(row) for row in monthly_summary]

    top_products = [dict(row) for row in top_products]
    conn.close()


    return render_template(
        "sales_analytics.html",
        totals=totals,
        today_sales=today_sales,
        monthly_sales=monthly_sales,
        daily_summary=daily_summary,
        monthly_summary=monthly_summary,
        top_products=top_products
    )

@app.route("/inventory-dashboard")
def inventory_dashboard():
    if not admin_required():
     return redirect(url_for("dashboard"))

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 1. Total products and available stock
    cursor.execute("""
        SELECT
            COUNT(*) AS total_products,
            COALESCE(SUM(stock_qty), 0) AS total_stock
        FROM products
    """)
    totals = cursor.fetchone()

    # 2. Low stock products
    cursor.execute("""
        SELECT *
        FROM products
        WHERE stock_qty > 0
          AND stock_qty <= reorder_level
        ORDER BY stock_qty ASC
    """)
    low_stock_products = cursor.fetchall()

    # 3. Out of stock products
    cursor.execute("""
        SELECT *
        FROM products
        WHERE stock_qty = 0
        
    """)
    out_of_stock_products = cursor.fetchall()

    # 4. Products expiring in the next 30 days
    cursor.execute("""
        SELECT *
        FROM products
        WHERE expiry_date IS NOT NULL
          AND expiry_date != ''
          AND date(expiry_date) >= date('now')
          AND date(expiry_date) <= date('now', '+30 days')
        ORDER BY date(expiry_date)
    """)
    expiring_products = cursor.fetchall()

    # 5. Already expired products
    cursor.execute("""
        SELECT *
        FROM products
        WHERE expiry_date IS NOT NULL
          AND expiry_date != ''
          AND date(expiry_date) < date('now')
        ORDER BY date(expiry_date)
    """)
    expired_products = cursor.fetchall()
    # 6. Healthy stock count
    cursor.execute("""
        SELECT COUNT(*) AS healthy_stock
        FROM products
        WHERE stock_qty > reorder_level
    """)
    healthy_stock_count = cursor.fetchone()["healthy_stock"]

    # 7. Category-wise stock
    cursor.execute("""
        SELECT
            COALESCE(category, 'Uncategorized') AS category,
            SUM(stock_qty) AS total_stock
        FROM products
        GROUP BY category
        ORDER BY total_stock DESC
    """)
    category_stock = cursor.fetchall()

    # 8. Products expiring after 30 days
    cursor.execute("""
        SELECT COUNT(*) AS beyond_30_days
        FROM products
        WHERE expiry_date IS NOT NULL
          AND expiry_date != ''
          AND date(expiry_date) > date('now', '+30 days')
    """)
    beyond_30_days_count = cursor.fetchone()["beyond_30_days"]

    # Chart data
    stock_labels = ["Healthy Stock", "Low Stock", "Out of Stock"]
    stock_values = [
        healthy_stock_count,
        len(low_stock_products),
        len(out_of_stock_products)
    ]

    category_labels = [row["category"] for row in category_stock]
    category_values = [row["total_stock"] for row in category_stock]

    expiry_labels = ["Expired", "Expiring Soon", "Beyond 30 Days"]
    expiry_values = [
        len(expired_products),
        len(expiring_products),
        beyond_30_days_count
    ]
    conn.close()
    return render_template(
        "inventory_dashboard.html",
        totals=totals,
        low_stock_products=low_stock_products,
        out_of_stock_products=out_of_stock_products,
        expiring_products=expiring_products,
        expired_products=expired_products,
        stock_labels=stock_labels,
        stock_values=stock_values,
        category_labels=category_labels,
        category_values=category_values,
        expiry_labels=expiry_labels,
        expiry_values=expiry_values
    )

@app.route("/export-inventory")
def export_inventory():

    if not admin_required():
      return redirect(url_for("dashboard"))

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            product_id,
            name,
            category,
            stock_qty,
            reorder_level,
            unit_price,
            expiry_date
        FROM products
        ORDER BY name
    """)

    products = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Product ID",
        "Product Name",
        "Category",
        "Available Stock",
        "Reorder Level",
        "Unit Price",
        "Expiry Date"
    ])

    for product in products:
        writer.writerow([
            product["product_id"],
            product["name"],
            product["category"],
            product["stock_qty"],
            product["reorder_level"],
            product["unit_price"],
            product["expiry_date"]
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=GreenLeaf_Inventory_Report.csv"
        }
    )

@app.route("/supplier-report")
def supplier_report():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            s.supplier_id,
            s.name AS supplier_name,
            s.phone,
            s.email,
            COUNT(p.product_id) AS total_products,
            COALESCE(SUM(p.stock_qty), 0) AS total_stock
        FROM suppliers s
        LEFT JOIN products p
            ON s.supplier_id = p.supplier_id
        GROUP BY s.supplier_id, s.name, s.phone, s.email
        ORDER BY s.name
    """)

    suppliers = cursor.fetchall()
    conn.close()

    return render_template(
        "supplier_report.html",
        suppliers=suppliers
    )

@app.route("/export-supplier-report")
def export_supplier_report():

    if not admin_required():
     return redirect(url_for("dashboard"))

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            s.supplier_id,
            s.name AS supplier_name,
            s.phone,
            s.email,
            p.product_id,
            p.name AS product_name,
            p.stock_qty,
            p.reorder_level
        FROM suppliers s
        LEFT JOIN products p
            ON s.supplier_id = p.supplier_id
        ORDER BY s.name, p.name
    """)

    records = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Supplier ID",
        "Supplier Name",
        "Phone",
        "Email",
        "Product ID",
        "Product Name",
        "Available Stock",
        "Reorder Level"
    ])

    for record in records:
        writer.writerow([
            record["supplier_id"],
            record["supplier_name"],
            record["phone"] or "Not Available",
            record["email"] or "Not Available",
            record["product_id"] or "Not Available",
            record["product_name"] or "Not Available",
            record["stock_qty"] if record["stock_qty"] is not None else 0,
            record["reorder_level"] if record["reorder_level"] is not None else 0
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=GreenLeaf_Supplier_Report.csv"
        }
    )




# Logout
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
