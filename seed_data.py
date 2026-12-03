
import random
import sqlite3

from datetime import date, datetime, timedelta
from werkzeug.security import generate_password_hash

from database import init_db, get_connection

# Generate repeatable sample data
random.seed(42)

# 50 grocery products
products = [
    ("Basmati Rice", "Grains", 120),
    ("Wheat Flour", "Grains", 55),
    ("Brown Rice", "Grains", 90),
    ("Toor Dal", "Pulses", 140),
    ("Moong Dal", "Pulses", 110),
    ("Chana Dal", "Pulses", 85),
    ("Sugar", "Grocery", 45),
    ("Salt", "Grocery", 20),
    ("Jaggery", "Grocery", 65),
    ("Sunflower Oil", "Oil", 140),
    ("Groundnut Oil", "Oil", 180),
    ("Olive Oil", "Oil", 350),
    ("Milk", "Dairy", 30),
    ("Butter", "Dairy", 55),
    ("Cheese", "Dairy", 120),
    ("Curd", "Dairy", 35),
    ("Paneer", "Dairy", 100),
    ("Eggs", "Dairy", 7),
    ("Apples", "Fruits", 150),
    ("Bananas", "Fruits", 50),
    ("Oranges", "Fruits", 80),
    ("Grapes", "Fruits", 100),
    ("Mangoes", "Fruits", 120),
    ("Tomatoes", "Vegetables", 35),
    ("Potatoes", "Vegetables", 30),
    ("Onions", "Vegetables", 40),
    ("Carrots", "Vegetables", 45),
    ("Spinach", "Vegetables", 25),
    ("Cabbage", "Vegetables", 35),
    ("Cauliflower", "Vegetables", 50),
    ("Bread", "Bakery", 40),
    ("Biscuits", "Bakery", 30),
    ("Chocolate Cake", "Bakery", 250),
    ("Cookies", "Bakery", 60),
    ("Orange Juice", "Beverages", 90),
    ("Apple Juice", "Beverages", 100),
    ("Green Tea", "Beverages", 120),
    ("Coffee Powder", "Beverages", 180),
    ("Mineral Water", "Beverages", 20),
    ("Soft Drink", "Beverages", 45),
    ("Corn Flakes", "Breakfast", 160),
    ("Oats", "Breakfast", 100),
    ("Peanut Butter", "Breakfast", 180),
    ("Jam", "Breakfast", 90),
    ("Ketchup", "Sauces", 75),
    ("Mayonnaise", "Sauces", 110),
    ("Chilli Powder", "Spices", 60),
    ("Turmeric Powder", "Spices", 45),
    ("Black Pepper", "Spices", 90),
    ("Cumin Seeds", "Spices", 70)
]

# 10 sample suppliers
suppliers = [
    ("Fresh Farm Suppliers", "9876500001", "freshfarm@example.com"),
    ("Daily Dairy Products", "9876500002", "dairy@example.com"),
    ("Green Valley Traders", "9876500003", "greenvalley@example.com"),
    ("City Wholesale Store", "9876500004", "city@example.com"),
    ("Nature Foods", "9876500005", "nature@example.com"),
    ("Sunrise Distributors", "9876500006", "sunrise@example.com"),
    ("Healthy Harvest", "9876500007", "harvest@example.com"),
    ("Golden Grain Suppliers", "9876500008", "golden@example.com"),
    ("Fresh Choice Traders", "9876500009", "choice@example.com"),
    ("Metro Food Suppliers", "9876500010", "metro@example.com")
]


def generate_sample_data():

    # Create database tables
    init_db()

    conn = get_connection()
    cursor = conn.cursor()

    # Prevent duplicate sample records
    cursor.execute("SELECT COUNT(*) FROM products")

    if cursor.fetchone()[0] > 0:
        print("Sample data already exists!")
        conn.close()
        return

    try:

        # Insert suppliers
        cursor.executemany("""
            INSERT INTO suppliers (name, phone, email)
            VALUES (?, ?, ?)
        """, suppliers)

        # Insert admin and cashier
        users = [
            ("admin", generate_password_hash("Admin@123"), "admin"),
            ("cashier", generate_password_hash("Cashier@123"), "cashier")
        ]

        cursor.executemany("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        """, users)

        # Get supplier IDs
        cursor.execute("SELECT supplier_id FROM suppliers")
        supplier_ids = [row[0] for row in cursor.fetchall()]

        # Insert products
        for name, category, price in products:

            stock = random.randint(10, 150)
            reorder_level = random.randint(10, 30)

            expiry_date = (
                date.today() +
                timedelta(days=random.randint(1, 365))
            ).isoformat()

            supplier_id = random.choice(supplier_ids)

            cursor.execute("""
                INSERT INTO products
                (name, category, unit_price, stock_qty,
                 reorder_level, expiry_date, supplier_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                name, category, price, stock,
                reorder_level, expiry_date, supplier_id
            ))

        # Get product information
        cursor.execute("""
            SELECT product_id, unit_price FROM products
        """)

        product_records = cursor.fetchall()

        # Get user IDs
        cursor.execute("SELECT user_id FROM users")
        user_ids = [row[0] for row in cursor.fetchall()]

        # Generate 500 sales bills
        start_date = date.today() - timedelta(days=180)

        for i in range(500):

            sale_date = start_date + timedelta(
                days=random.randint(0, 180)
            )

            sale_time = (
                datetime.strptime("09:00", "%H:%M") +
                timedelta(minutes=random.randint(0, 720))
            ).strftime("%H:%M:%S")

            user_id = random.choice(user_ids)

            # Select 1 to 4 products for each bill
            selected_products = random.sample(
                product_records,
                random.randint(1, 4)
            )

            bill_total = 0
            sale_items = []

            for product_id, price in selected_products:

                quantity = random.randint(1, 5)
                bill_total += price * quantity

                sale_items.append((
                    product_id, quantity, price
                ))

            discount = round(
                bill_total * random.choice([0, 0.05, 0.10]), 2
            )

            final_total = round(bill_total - discount, 2)

            # Insert sales bill
            cursor.execute("""
                INSERT INTO sales
                (sale_date, sale_time, user_id,
                 total_amount, discount)
                VALUES (?, ?, ?, ?, ?)
            """, (
                sale_date.isoformat(),
                sale_time,
                user_id,
                final_total,
                discount
            ))

            sale_id = cursor.lastrowid

            # Insert products in each bill
            for product_id, quantity, price in sale_items:

                cursor.execute("""
                    INSERT INTO sale_items
                    (sale_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, (
                    sale_id, product_id, quantity, price
                ))

        conn.commit()

        print("\nGreenLeaf sample data generated!")
        print("Products:", len(products))
        print("Suppliers:", len(suppliers))
        print("Users:", len(users))
        print("Sales: 500")

        cursor.execute("SELECT COUNT(*) FROM sale_items")
        print("Sale Items:", cursor.fetchone()[0])

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    generate_sample_data()
