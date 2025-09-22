import sqlite3

DB_NAME = "smart_poultry.db"

def get_connection():
    """Buat koneksi ke SQLite"""
    return sqlite3.connect(DB_NAME)

def init_db():
    """Buat tabel kalau belum ada"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            ammonia REAL NOT NULL,
            lux REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()
    print("Database & tabel siap dipakai.")

