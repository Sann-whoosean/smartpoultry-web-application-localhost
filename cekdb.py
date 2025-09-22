import sqlite3

conn = sqlite3.connect("smart_poultry.db")  # ganti sesuai nama db
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute("SELECT * FROM sensor_data ORDER BY id DESC")
rows = cursor.fetchall()

for row in rows:
    print(dict(row))

conn.close()
