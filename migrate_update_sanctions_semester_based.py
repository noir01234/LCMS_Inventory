"""
Migration: Update sanctions_waived system to be semester-based
Changes:
- Rename sanctions_waived_at to sanctions_cleared_at
- Add sanctions_cleared_semester (e.g., '1st Semester')
- Add sanctions_cleared_school_year (e.g., '2024-2025')
- Keep sanctions_waived as computed property based on current semester

This allows sanctions to automatically reset each semester.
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
    """Perform the migration"""
    with app.app_context():
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            print("=" * 80)
            print("MIGRATION: Update Sanctions to Semester-Based System")
            print("=" * 80)
            print()
            
            # Add new semester tracking columns
            if not column_exists(cursor, 'students', 'sanctions_cleared_semester'):
                print("Adding 'sanctions_cleared_semester' column to students table...")
                cursor.execute("""
                    ALTER TABLE students 
                    ADD COLUMN sanctions_cleared_semester VARCHAR(20)
                """)
                print("✓ Added sanctions_cleared_semester column")
            else:
                print("⊘ sanctions_cleared_semester column already exists")
            
            if not column_exists(cursor, 'students', 'sanctions_cleared_school_year'):
                print("Adding 'sanctions_cleared_school_year' column to students table...")
                cursor.execute("""
                    ALTER TABLE students 
                    ADD COLUMN sanctions_cleared_school_year VARCHAR(20)
                """)
                print("✓ Added sanctions_cleared_school_year column")
            else:
                print("⊘ sanctions_cleared_school_year column already exists")
            
            # Rename sanctions_waived_at to sanctions_cleared_at for clarity
            if column_exists(cursor, 'students', 'sanctions_waived_at') and not column_exists(cursor, 'students', 'sanctions_cleared_at'):
                print("Renaming 'sanctions_waived_at' to 'sanctions_cleared_at'...")
                # SQLite doesn't support RENAME COLUMN directly in older versions
                # We'll add new column and copy data
                cursor.execute("""
                    ALTER TABLE students 
                    ADD COLUMN sanctions_cleared_at DATETIME
                """)
                cursor.execute("""
                    UPDATE students 
                    SET sanctions_cleared_at = sanctions_waived_at
                    WHERE sanctions_waived_at IS NOT NULL
                """)
                print("✓ Copied data to sanctions_cleared_at")
                # Note: We'll keep old column for backward compatibility
            elif column_exists(cursor, 'students', 'sanctions_cleared_at'):
                print("⊘ sanctions_cleared_at column already exists")
            
            # Rename sanctions_waived_by to sanctions_cleared_by for clarity
            if not column_exists(cursor, 'students', 'sanctions_cleared_by'):
                print("Adding 'sanctions_cleared_by' column...")
                cursor.execute("""
                    ALTER TABLE students 
                    ADD COLUMN sanctions_cleared_by INTEGER
                """)
                cursor.execute("""
                    UPDATE students 
                    SET sanctions_cleared_by = sanctions_waived_by
                    WHERE sanctions_waived_by IS NOT NULL
                """)
                print("✓ Added and populated sanctions_cleared_by column")
            else:
                print("⊘ sanctions_cleared_by column already exists")
            
            conn.commit()
            print()
            print("=" * 80)
            print("MIGRATION COMPLETED SUCCESSFULLY!")
            print("=" * 80)
            print()
            print("New columns added:")
            print("  - sanctions_cleared_semester: Semester when sanctions were cleared")
            print("  - sanctions_cleared_school_year: School year when sanctions were cleared")
            print("  - sanctions_cleared_at: DateTime when cleared (renamed from sanctions_waived_at)")
            print("  - sanctions_cleared_by: Staff/Admin who cleared (renamed from sanctions_waived_by)")
            print()
            print("How it works:")
            print("  1. When sanctions are cleared, system records current semester and school year")
            print("  2. Sanctions automatically reset when a NEW semester begins")
            print("  3. Students start fresh each semester without manual intervention")
            print()
            
        except Exception as e:
            conn.rollback()
            print()
            print("=" * 80)
            print("❌ MIGRATION FAILED!")
            print("=" * 80)
            print(f"Error: {str(e)}")
            raise
        finally:
            conn.close()

if __name__ == '__main__':
    migrate()
