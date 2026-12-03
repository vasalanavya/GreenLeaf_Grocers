
import sqlite3

conn = sqlite3.connect("greenleaf.db")
cursor = conn.cursor()

tables = [
    "users",
    "products",
    "suppliers",
    "sales",
    "sale_items"
]

print("\nGREENLEAF GROCERS DATABASE REPORT")
print("----------------------------------")

for table in tables:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]

    print(table, ":", count, "records")

conn.close()
