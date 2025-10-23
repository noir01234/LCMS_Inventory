"""
Manual Migration Script: Migrate existing staff with student_id

This script handles existing staff records by creating dummy students or linking to existing ones.
"""

import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / 'instance' / 'library.db'

def manual_migration():
    """Manually migrate existing staff records"""
    
    if not DB_PATH.exists():
        print(f"❌ Database not found at: {DB_PATH}")
        return False
    
    print("=" * 70)
    print("   Manual Staff Migration: Link existing staff to students")
    print("=" * 70)
    
    try:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        # Check existing staff
        cursor.execute("SELECT staff_id, name, username, role FROM staff")
        staff_records = cursor.fetchall()
        
        print(f"\n📋 Found {len(staff_records)} existing staff:\n")
        for s in staff_records:
            print(f"   {s[0]}. {s[1]} ({s[2]}) - Role: {s[3]}")
        
        print("\n" + "=" * 70)
        print("MIGRATION STRATEGY:")
        print("=" * 70)
        print("\nFor each staff member, we'll create a 'dummy' student record")
        print("that matches their staff username. This allows them to continue")
        print("logging in with their current credentials.\n")
        
        print("After migration, you can:")
        print("  1. Keep the dummy students, OR")
        print("  2. Link staff to real students later\n")
        
        response = input("Proceed with migration? (yes/no): ").strip().lower()
        if response != 'yes':
            print("❌ Migration cancelled.")
            conn.close()
            return False
        
        print("\n🔧 Starting migration...\n")
        
        # Step 1: Create dummy students for each staff
        for staff_id, name, username, role in staff_records:
            student_id = username  # Use username as student_id
            
            # Check if student already exists
            cursor.execute("SELECT student_id FROM students WHERE student_id = ?", (student_id,))
            existing = cursor.fetchone()
            
            if not existing:
                print(f"   📝 Creating dummy student for: {name} (ID: {student_id})")
                cursor.execute("""
                    INSERT INTO students (student_id, name, course, department, contact_no, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """, (student_id, name, 'N/A', 'Staff Account', 'N/A', 1))
            else:
                print(f"   ✓ Student {student_id} already exists, will use it")
        
        # Step 2: Create new staff table with student_id
        print("\n   🔧 Creating new staff table structure...")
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
        
        # Step 3: Copy data with student_id
        print("   📋 Migrating staff records...")
        for staff_id, name, username, role in staff_records:
            cursor.execute("""
                INSERT INTO staff_new (staff_id, student_id, name, username, password, role, created_at, is_active)
                SELECT staff_id, ?, name, username, password, role, created_at, is_active
                FROM staff
                WHERE staff_id = ?
            """, (username, staff_id))  # student_id = username
            print(f"   ✓ Migrated: {name} (linked to student: {username})")
        
        # Step 4: Replace old table
        print("\n   🔄 Replacing staff table...")
        cursor.execute("DROP TABLE staff")
        cursor.execute("ALTER TABLE staff_new RENAME TO staff")
        
        # Step 5: Create indexes
        print("   📑 Creating indexes...")
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_staff_student_id ON staff (student_id)")
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_staff_username ON staff (username)")
        
        # Commit all changes
        conn.commit()
        
        print("\n" + "=" * 70)
        print("✅ MIGRATION COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        
        # Show results
        cursor.execute("""
            SELECT s.staff_id, s.name, s.username, s.student_id, st.name as student_name
            FROM staff s
            JOIN students st ON s.student_id = st.student_id
        """)
        results = cursor.fetchall()
        
        print("\n📊 Migrated Staff Accounts:\n")
        print("   ID | Staff Name           | Username  | Student ID | Student Name")
        print("   " + "-" * 70)
        for r in results:
            print(f"   {r[0]:<3} | {r[1]:<20} | {r[2]:<9} | {r[3]:<10} | {r[4]}")
        
        print("\n✅ All staff can continue using their existing usernames and passwords.")
        print("✅ Staff are now linked to student records.")
        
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
        import traceback
        traceback.print_exc()
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

if __name__ == "__main__":
    success = manual_migration()
    
    if success:
        print("\n📝 Next Steps:")
        print("   1. Run: python3 run.py")
        print("   2. Login with existing credentials (username/password)")
        print("   3. Staff management now requires student IDs for new accounts")
        print("\n💡 Note: Dummy students were created with IDs matching usernames.")
        print("   You can update these later if needed.")
    else:
        print("\n❌ Migration failed.")
        print("   Your database has not been modified.")
