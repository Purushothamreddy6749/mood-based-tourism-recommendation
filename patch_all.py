import sqlite3
import os
import glob

def patch_db(db_path):
    print(f"Checking database at {db_path}...")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if table exists first
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='trip'")
        if not cursor.fetchone():
            print(f"Skipping {db_path} - 'trip' table not found.")
            conn.close()
            return

        # Check columns
        cursor.execute("PRAGMA table_info(trip)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if 'duration' not in columns:
            print(f"Adding 'duration' column to {db_path}...")
            cursor.execute("ALTER TABLE trip ADD COLUMN duration INTEGER")
            print("Column 'duration' added.")
        else:
            print(f"Column 'duration' already exists in {db_path}.")

        if 'budget_pref' not in columns:
            print(f"Adding 'budget_pref' column to {db_path}...")
            cursor.execute("ALTER TABLE trip ADD COLUMN budget_pref FLOAT")
            print("Column 'budget_pref' added.")
        else:
            print(f"Column 'budget_pref' already exists in {db_path}.")
            
        conn.commit()
        conn.close()
        print(f"Finished processing {db_path}.\n")

    except Exception as e:
        print(f"Error processing {db_path}: {e}\n")

# Find all .db files recursively
root_dir = os.getcwd()
print(f"Scanning for .db files in {root_dir}...")
db_files = []
for root, dirs, files in os.walk(root_dir):
    for file in files:
        if file.endswith(".db"):
            db_files.append(os.path.join(root, file))

if not db_files:
    print("No .db files found.")
else:
    for db_file in db_files:
        patch_db(db_file)
