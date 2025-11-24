"""
Migration script to add is_archived and archived_at columns to transactions, attendance, and attendance_sessions tables
"""
from app import create_app, db
from datetime import datetime

app, socketio = create_app()

def column_exists(table_name, column_name):
    """Check if a column exists in a table (SQLite-specific)"""
    result = db.session.execute(db.text(f"PRAGMA table_info({table_name})"))
    columns = [row[1] for row in result]
    return column_name in columns

def migrate():
    with app.app_context():
        print("Starting migration to add archive status columns...")
        
        try:
            # Add columns to transactions table
            print("\n1. Adding archive columns to transactions table...")
            if not column_exists('transactions', 'is_archived'):
                db.session.execute(db.text("ALTER TABLE transactions ADD COLUMN is_archived BOOLEAN DEFAULT 0 NOT NULL"))
                print("   ✓ Added is_archived column")
            else:
                print("   ⚠ is_archived column already exists")
                
            if not column_exists('transactions', 'archived_at'):
                db.session.execute(db.text("ALTER TABLE transactions ADD COLUMN archived_at DATETIME"))
                print("   ✓ Added archived_at column")
            else:
                print("   ⚠ archived_at column already exists")
            db.session.commit()
            
            # Add columns to attendance table
            print("\n2. Adding archive columns to attendance table...")
            if not column_exists('attendance', 'is_archived'):
                db.session.execute(db.text("ALTER TABLE attendance ADD COLUMN is_archived BOOLEAN DEFAULT 0 NOT NULL"))
                print("   ✓ Added is_archived column")
            else:
                print("   ⚠ is_archived column already exists")
                
            if not column_exists('attendance', 'archived_at'):
                db.session.execute(db.text("ALTER TABLE attendance ADD COLUMN archived_at DATETIME"))
                print("   ✓ Added archived_at column")
            else:
                print("   ⚠ archived_at column already exists")
            db.session.commit()
            
            # Add columns to attendance_sessions table
            print("\n3. Adding archive columns to attendance_sessions table...")
            if not column_exists('attendance_sessions', 'is_archived'):
                db.session.execute(db.text("ALTER TABLE attendance_sessions ADD COLUMN is_archived BOOLEAN DEFAULT 0 NOT NULL"))
                print("   ✓ Added is_archived column")
            else:
                print("   ⚠ is_archived column already exists")
                
            if not column_exists('attendance_sessions', 'archived_at'):
                db.session.execute(db.text("ALTER TABLE attendance_sessions ADD COLUMN archived_at DATETIME"))
                print("   ✓ Added archived_at column")
            else:
                print("   ⚠ archived_at column already exists")
            db.session.commit()
            
            print("\n✅ Migration completed successfully!")
            print("\nAll tables now have archive status tracking.")
            
        except Exception as e:
            print(f"\n❌ Migration failed: {str(e)}")
            db.session.rollback()
            raise

if __name__ == '__main__':
    migrate()
