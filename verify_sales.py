from database import get_connection

conn = get_connection()
cursor = conn.cursor()

print("LATEST SALES RECORDS")

cursor.execute("""
    SELECT sale_id, sale_date, sale_time,
           user_id, total_amount
    FROM sales
    ORDER BY sale_id DESC
    LIMIT 5
""")

for row in cursor.fetchall():
    print(row)

print("\nLATEST SOLD PRODUCTS")

cursor.execute("""
    SELECT sale_item_id, sale_id,
           product_id, quantity, price
    FROM sale_items
    ORDER BY sale_item_id DESC
    LIMIT 10
""")

for row in cursor.fetchall():
    print(row)

conn.close()