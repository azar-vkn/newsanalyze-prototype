import sqlite3
import os

DB_FILE = 'newsanalyze.db'

def check_user(email):
    if not os.path.exists(DB_FILE):
        print(f"Database {DB_FILE} not found!")
        return

    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
        if not cursor.fetchone():
            print("Table 'users' does NOT exist.")
            return

        # Check column info
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        print("Columns:", [col[1] for col in columns])

        # Check for user
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()
        
        if user:
            print(f"User found: {user}")
        else:
            print(f"User with email {email} NOT found.")
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_user('azarvkn@gmail.com')
