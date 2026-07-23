import sqlite3
import os

# Try to locate the database
db_path = os.path.join('app', 'instance', 'tourism.db')
if not os.path.exists(db_path):
    db_path = os.path.join('instance', 'tourism.db')

if not os.path.exists(db_path):
    print(f"Database not found at {db_path}")
    # Fallback to current dir just in case
    db_path = 'tourism.db'

print(f"Connecting to database at {db_path}...")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check if column exists
    cursor.execute("PRAGMA table_info(trip)")
    columns = [info[1] for info in cursor.fetchall()]
    
    if 'duration' not in columns:
        print("Adding 'duration' column...")
        cursor.execute("ALTER TABLE trip ADD COLUMN duration INTEGER")
        print("Column 'duration' added.")
    else:
        print("Column 'duration' already exists.")

    if 'budget_pref' not in columns:
        print("Adding 'budget_pref' column...")
        cursor.execute("ALTER TABLE trip ADD COLUMN budget_pref FLOAT")
        print("Column 'budget_pref' added.")
        
    # --- Check User Table ---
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

        
    conn.commit()
    conn.close()
    print("Database patching completed successfully.")

except Exception as e:
    print(f"An error occurred: {e}")
