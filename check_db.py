import sqlite3

conn = sqlite3.connect('database.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tables in database:")
for table in tables:
    print(f"  - {table[0]}")

# Check transaksi table structure
print("\nTransaksi table structure:")
cursor.execute("PRAGMA table_info(transaksi)")
for col in cursor.fetchall():
    print(f"  {col[1]} ({col[2]})")

# Check produk table structure
print("\nProduk table structure:")
cursor.execute("PRAGMA table_info(produk)")
for col in cursor.fetchall():
    print(f"  {col[1]} ({col[2]})")

# Count records
cursor.execute("SELECT COUNT(*) FROM transaksi")
print(f"\nTotal transaksi records: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM produk")
print(f"Total produk records: {cursor.fetchone()[0]}")

conn.close()
print("\nDatabase check completed successfully!")