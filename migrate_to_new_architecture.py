"""
Migration script to update database architecture:
1. Create new 'admins' table for system login
2. Recreate 'staff' table with new directory fields
3. Migrate existing admin account to admins table
"""

import sys
import os
import sqlite3

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from werkzeug.security import generate_password_hash

app = create_app()
DB_PATH = 'instance/library.db'

def migrate():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        print("Starting migration...")
        
        # Step 1: Create admins table
        print("\n1. Creating admins table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS admins (
                admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("   ✓ Admins table created")
        
        # Step 2: Check if there's an existing admin in staff table
        print("\n2. Migrating admin account...")
        
        # Check if admin already exists in admins table
        cursor.execute("SELECT COUNT(*) FROM admins WHERE username='admin'")
        admin_exists = cursor.fetchone()[0] > 0
        
        if not admin_exists:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='staff'")
            staff_table_exists = cursor.fetchone()
            
            if staff_table_exists:
                # Check for admin user in old staff table
                cursor.execute("SELECT name, username, password FROM staff WHERE role='admin' LIMIT 1")
                admin_data = cursor.fetchone()
                
                if admin_data:
                    name, username, password = admin_data
                    # Insert into admins table
                    cursor.execute('''
                        INSERT INTO admins (name, username, password, is_active)
                        VALUES (?, ?, ?, 1)
                    ''', (name, username, password))
                    print(f"   ✓ Migrated admin: {name} ({username})")
                else:
                    # Create default admin
                    default_password = generate_password_hash('admin')
                    cursor.execute('''
                        INSERT INTO admins (name, username, password, is_active)
                        VALUES (?, ?, ?, 1)
                    ''', ('Administrator', 'admin', default_password))
                    print("   ✓ Created default admin (username: admin, password: admin)")
            else:
                # Create default admin
                default_password = generate_password_hash('admin')
                cursor.execute('''
                    INSERT INTO admins (name, username, password, is_active)
                    VALUES (?, ?, ?, 1)
                ''', ('Administrator', 'admin', default_password))
                print("   ✓ Created default admin (username: admin, password: admin)")
        else:
            print("   ✓ Admin account already exists")
        
        # Check if staff table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='staff'")
        staff_table_exists = cursor.fetchone()
        
        # Step 3: Backup existing staff data (if needed)
        print("\n3. Backing up staff data...")
        if staff_table_exists:
            cursor.execute("SELECT COUNT(*) FROM staff WHERE role='staff'")
            staff_count = cursor.fetchone()[0]
            
            if staff_count > 0:
                cursor.execute("ALTER TABLE staff RENAME TO staff_backup")
                print(f"   ✓ Backed up {staff_count} staff records to 'staff_backup' table")
            else:
                cursor.execute("DROP TABLE IF EXISTS staff")
                print("   ✓ Dropped empty staff table")
        
        # Step 4: Create new staff table with directory fields
        print("\n4. Creating new staff table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS staff (
                staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id VARCHAR(20) UNIQUE NOT NULL,
                name VARCHAR(100) NOT NULL,
                position VARCHAR(100),
                department VARCHAR(100),
                email VARCHAR(100),
                contact_no VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students (student_id) ON DELETE CASCADE
            )
        ''')
        print("   ✓ New staff table created with directory fields")
        
        # Commit all changes
        conn.commit()
        
        print("\n" + "="*60)
        print("✅ Migration completed successfully!")
        print("="*60)
        print("\nNew structure:")
        print("  - 'admins' table: For system login (admin accounts)")
        print("  - 'staff' table: Directory entries (position, department, email)")
        print("  - 'staff_backup' table: Old staff data (if any existed)")
        print("\nYou can now:")
        print("  1. Log in with admin account")
        print("  2. Add staff members from the student list")
        print("  3. Students list will show staff badges")
        
        if staff_table_exists and cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='staff_backup'").fetchone():
            print("\nNote: Old staff records are in 'staff_backup' table.")
            print("      You may need to manually re-add staff members.")
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Migration failed: {str(e)}")
        raise
    
    finally:
        conn.close()

if __name__ == '__main__':
    print("="*60)
    print("DATABASE MIGRATION: Staff Architecture Update")
    print("="*60)
    print("\nThis will:")
    print("  - Create 'admins' table for system login")
    print("  - Recreate 'staff' table as directory (no auth fields)")
    print("  - Backup existing staff data")
    print("  - Migrate admin account")
    print("\n⚠️  WARNING: This will modify your database!")
    
    response = input("\nDo you want to continue? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        migrate()
    else:
        print("\nMigration cancelled.")
