"""
Migration: Add system settings table for school year and semester management
"""

from app import db
from run import app
import sqlite3
from datetime import datetime

def migrate():
    """Create system_settings table"""
    with app.app_context():
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            print("=" * 80)
            print("MIGRATION: Create System Settings Table")
            print("=" * 80)
            print()
            
            # Check if table exists
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='system_settings'
            """)
            
            if cursor.fetchone():
                print("⊘ system_settings table already exists")
            else:
                print("Creating 'system_settings' table...")
                cursor.execute("""
                    CREATE TABLE system_settings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        setting_key VARCHAR(50) UNIQUE NOT NULL,
                        setting_value VARCHAR(100) NOT NULL,
                        updated_at DATETIME NOT NULL,
                        updated_by INTEGER,
                        description TEXT
                    )
                """)
                
                # Insert default values
                current_time = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
                
                cursor.execute("""
                    INSERT INTO system_settings (setting_key, setting_value, updated_at, description)
                    VALUES 
                        ('current_school_year', '2024-2025', ?, 'Current active school year'),
                        ('current_semester', '2nd Semester', ?, 'Current active semester (1st Semester, 2nd Semester, or Summer)')
                """, (current_time, current_time))
                
                print("✓ Created system_settings table")
                print("✓ Inserted default settings (2nd Semester, 2024-2025)")
            
            conn.commit()
            print()
            print("=" * 80)
            print("MIGRATION COMPLETED SUCCESSFULLY!")
            print("=" * 80)
            print()
            print("System settings table created with:")
            print("  - current_school_year: '2024-2025'")
            print("  - current_semester: '2nd Semester'")
            print()
            print("Admin can now manage these settings via the Settings page.")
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
