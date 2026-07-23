import sqlite3
import os

# Target the specific database the app is using
db_path = os.path.join('instance', 'tourism.db')

if not os.path.exists(db_path):
    print(f"Error: {db_path} not found!")
else:
    print(f"Patching {db_path}...")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check User Table
        cursor.execute("PRAGMA table_info(user)")
        user_columns = [info[1] for info in cursor.fetchall()]
        
        new_user_cols = {
            'username': 'TEXT',
            'phone': 'TEXT',
            'avatar': 'TEXT',
            'preferences': 'TEXT',
            'settings': 'TEXT'
        }
        
        for col, dtype in new_user_cols.items():
            if col not in user_columns:
                print(f"Adding '{col}' column to 'user' table...")
                cursor.execute(f"ALTER TABLE user ADD COLUMN {col} {dtype}")
                print(f"Column '{col}' added.")
            else:
                print(f"Column '{col}' already exists.")
            
        conn.commit()
        conn.close()
        print("Database patched successfully.")
    except Exception as e:
        print(f"An error occurred: {e}")
