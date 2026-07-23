import sqlite3
import os

dbs = [
    os.path.join('app', 'instance', 'tourism.db'),
    os.path.join('instance', 'tourism.db'),
    'tourism.db'
]

for db_path in dbs:
    if os.path.exists(db_path):
        print(f"\nChecking {db_path}...")
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(user)")
            columns = [info[1] for info in cursor.fetchall()]
            print(f"User columns: {columns}")
            if 'username' in columns:
                print("✅ 'username' column exists.")
            else:
                print("❌ 'username' column MISSING.")
            conn.close()
        except Exception as e:
            print(f"Error reading {db_path}: {e}")
    else:
        print(f"\nSkipping {db_path} (not found)")
