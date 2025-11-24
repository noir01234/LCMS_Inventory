"""
Migration: Add sanctions_waived and sanctions_waived_at columns to students table
This allows staff to manually waive sanctions for individual students without affecting others
"""

from app import db
from run import app
import sqlite3
from datetime import datetime

def column_exists(cursor, table_name, column_name):
    """Check if a column exists in a table"""
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    return column_name in columns

def migrate():
    """Add sanctions_waived columns to students table"""
    db_path = 'instance/library.db'
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("=" * 80)
        print("MIGRATION: Add sanctions_waived to students")
        print("=" * 80)
        
        # Check and add sanctions_waived column
        if not column_exists(cursor, 'students', 'sanctions_waived'):
            print("\nAdding 'sanctions_waived' column to students table...")
            cursor.execute('''
                ALTER TABLE students 
                ADD COLUMN sanctions_waived INTEGER DEFAULT 0 NOT NULL
            ''')
            print("✓ Added sanctions_waived column")
        else:
            print("\n✓ Column 'sanctions_waived' already exists")
        
        # Check and add sanctions_waived_at column
        if not column_exists(cursor, 'students', 'sanctions_waived_at'):
            print("Adding 'sanctions_waived_at' column to students table...")
            cursor.execute('''
                ALTER TABLE students 
                ADD COLUMN sanctions_waived_at DATETIME
            ''')
            print("✓ Added sanctions_waived_at column")
        else:
            print("✓ Column 'sanctions_waived_at' already exists")
        
        # Check and add sanctions_waived_by column
        if not column_exists(cursor, 'students', 'sanctions_waived_by'):
            print("Adding 'sanctions_waived_by' column to students table...")
            cursor.execute('''
                ALTER TABLE students 
                ADD COLUMN sanctions_waived_by INTEGER
            ''')
            print("✓ Added sanctions_waived_by column (staff_id who waived sanctions)")
        else:
            print("✓ Column 'sanctions_waived_by' already exists")
        
        conn.commit()
        print("\n" + "=" * 80)
        print("MIGRATION COMPLETED SUCCESSFULLY!")
        print("=" * 80)
        print("\nNew columns added:")
        print("  - sanctions_waived: Boolean flag (0 = not waived, 1 = waived)")
        print("  - sanctions_waived_at: DateTime when sanctions were waived")
        print("  - sanctions_waived_by: Staff ID who waived the sanctions")
        print("\nNow you can clear sanctions for individual students without affecting others!")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    with app.app_context():
        migrate()
