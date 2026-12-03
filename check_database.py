import sqlite3

conn = sqlite3.connect("greenleaf.db")
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(products)")

print("PRODUCTS TABLE COLUMNS:")

for column in cursor.fetchall():
    print(column[1])

conn.close()