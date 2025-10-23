"""
Database Migration Script: Add student_id to Staff table

This script migrates the staff table to include student_id foreign key.
Run this script ONCE after updating the Staff model.

WARNING: This will affect the staff table structure. Backup your database first!
"""

import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent / 'instance' / 'library.db'

def migrate_database():
    """Add student_id column to staff table"""
    
    if not DB_PATH.exists():
        print(f"❌ Database not found at: {DB_PATH}")
        print("   Please ensure the database exists first by running the Flask app.")
        return False
    
    print(f"📂 Database: {DB_PATH}")
    print("⚠️  This will modify your staff table structure.")
    
    # Ask for confirmation
    response = input("   Continue? (yes/no): ").strip().lower()
    if response != 'yes':
        print("❌ Migration cancelled.")
        return False
    
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        print("\n🔍 Checking current staff table structure...")
        cursor.execute("PRAGMA table_info(staff)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        print(f"   Current columns: {', '.join(column_names)}")
        
        if 'student_id' in column_names:
            print("✅ student_id column already exists. No migration needed.")
            conn.close()
            return True
        
        print("\n🔧 Starting migration...")
        
        # Step 1: Create new staff table with student_id
        print("   1. Creating new staff table structure...")
        cursor.execute("""
            CREATE TABLE staff_new (
                staff_id INTEGER NOT NULL PRIMARY KEY,
                student_id VARCHAR(20) NOT NULL UNIQUE,
                name VARCHAR(100) NOT NULL,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(10) NOT NULL DEFAULT 'staff',
                created_at DATETIME,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY(student_id) REFERENCES students (student_id)
            )
        """)
        
        # Step 2: Check if there are existing staff records
        cursor.execute("SELECT COUNT(*) FROM staff")
        staff_count = cursor.fetchone()[0]
        
        if staff_count > 0:
            print(f"   ⚠️  Found {staff_count} existing staff record(s).")
            print(f"   ❗ Cannot auto-migrate existing staff without student_id values.")
            print(f"   Please follow these steps manually:")
            print(f"")
            print(f"   Option 1 - Delete all staff and recreate:")
            print(f"     1. Backup your database")
            print(f"     2. Delete all records from staff table")
            print(f"     3. Run this script again")
            print(f"     4. Create new staff accounts linked to student IDs")
            print(f"")
            print(f"   Option 2 - Manual migration:")
            print(f"     For each staff member, you need to:")
            print(f"     1. Identify which student_id they should be linked to")
            print(f"     2. Manually update the staff_new table with that student_id")
            print(f"")
            
            # Drop the new table
            cursor.execute("DROP TABLE staff_new")
            conn.rollback()
            conn.close()
            return False
        
        # Step 3: Copy data if no existing records (fresh installation)
        print("   2. No existing staff records found. Safe to proceed.")
        
        # Step 4: Drop old table and rename new one
        print("   3. Replacing staff table...")
        cursor.execute("DROP TABLE staff")
        cursor.execute("ALTER TABLE staff_new RENAME TO staff")
        
        # Step 5: Create indexes
        print("   4. Creating indexes...")
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_staff_student_id ON staff (student_id)")
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_staff_username ON staff (username)")
        
        # Commit changes
        conn.commit()
        print("\n✅ Migration completed successfully!")
        print("   - student_id column added to staff table")
        print("   - Foreign key constraint to students table created")
        print("   - Indexes created for performance")
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        print(f"\n❌ Database error: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("   Staff Table Migration: Add student_id Foreign Key")
    print("=" * 60)
    
    success = migrate_database()
    
    if success:
        print("\n📝 Next steps:")
        print("   1. Run your Flask application")
        print("   2. Add staff accounts using existing student IDs")
        print("   3. Test the staff management functionality")
        sys.exit(0)
    else:
        print("\n❌ Migration failed or was cancelled.")
        print("   Your database has not been modified.")
        sys.exit(1)
