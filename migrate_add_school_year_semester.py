"""
Migration script to add school_year and semester columns to transactions, attendance, and attendance_sessions tables
"""
from app import create_app, db
from datetime import datetime

app, socketio = create_app()

def get_current_school_year_semester():
    """Get current school year and semester based on current date"""
    now = datetime.now()
    year = now.year
    month = now.month
    
    # Determine school year (June-May cycle)
    if month >= 6:  # June onwards - start of new school year
        school_year = f"{year}-{year + 1}"
    else:  # January-May - still in previous school year
        school_year = f"{year - 1}-{year}"
    
    # Determine semester
    if month >= 6 and month <= 10:  # June-October
        semester = "1st Semester"
    elif month >= 11 or month <= 3:  # November-March
        semester = "2nd Semester"
    else:  # April-May
        semester = "Summer"
    
    return school_year, semester

def column_exists(table_name, column_name):
    """Check if a column exists in a table (SQLite-specific)"""
    result = db.session.execute(db.text(f"PRAGMA table_info({table_name})"))
    columns = [row[1] for row in result]
    return column_name in columns

def migrate():
    with app.app_context():
        print("Starting migration to add school_year and semester columns...")
        
        try:
            # Get current school year and semester
            current_school_year, current_semester = get_current_school_year_semester()
            print(f"Current School Year: {current_school_year}")
            print(f"Current Semester: {current_semester}")
            
            # Add columns to transactions table
            print("\n1. Adding columns to transactions table...")
            if not column_exists('transactions', 'school_year'):
                db.session.execute(db.text("ALTER TABLE transactions ADD COLUMN school_year VARCHAR(20)"))
                print("   ✓ Added school_year column")
            else:
                print("   ⚠ school_year column already exists")
                
            if not column_exists('transactions', 'semester'):
                db.session.execute(db.text("ALTER TABLE transactions ADD COLUMN semester VARCHAR(20)"))
                print("   ✓ Added semester column")
            else:
                print("   ⚠ semester column already exists")
            db.session.commit()
            
            # Update existing transactions with current school year/semester
            print("   Updating existing transactions...")
            result = db.session.execute(db.text("""
                UPDATE transactions 
                SET school_year = :school_year, semester = :semester
                WHERE school_year IS NULL OR semester IS NULL
            """), {"school_year": current_school_year, "semester": current_semester})
            db.session.commit()
            print(f"   ✓ Updated {result.rowcount} transaction records")
            
            # Add columns to attendance table
            print("\n2. Adding columns to attendance table...")
            if not column_exists('attendance', 'school_year'):
                db.session.execute(db.text("ALTER TABLE attendance ADD COLUMN school_year VARCHAR(20)"))
                print("   ✓ Added school_year column")
            else:
                print("   ⚠ school_year column already exists")
                
            if not column_exists('attendance', 'semester'):
                db.session.execute(db.text("ALTER TABLE attendance ADD COLUMN semester VARCHAR(20)"))
                print("   ✓ Added semester column")
            else:
                print("   ⚠ semester column already exists")
            db.session.commit()
            
            # Update existing attendance with current school year/semester
            print("   Updating existing attendance records...")
            result = db.session.execute(db.text("""
                UPDATE attendance 
                SET school_year = :school_year, semester = :semester
                WHERE school_year IS NULL OR semester IS NULL
            """), {"school_year": current_school_year, "semester": current_semester})
            db.session.commit()
            print(f"   ✓ Updated {result.rowcount} attendance records")
            
            # Add columns to attendance_sessions table
            print("\n3. Adding columns to attendance_sessions table...")
            if not column_exists('attendance_sessions', 'school_year'):
                db.session.execute(db.text("ALTER TABLE attendance_sessions ADD COLUMN school_year VARCHAR(20)"))
                print("   ✓ Added school_year column")
            else:
                print("   ⚠ school_year column already exists")
                
            if not column_exists('attendance_sessions', 'semester'):
                db.session.execute(db.text("ALTER TABLE attendance_sessions ADD COLUMN semester VARCHAR(20)"))
                print("   ✓ Added semester column")
            else:
                print("   ⚠ semester column already exists")
            db.session.commit()
            
            # Update existing sessions with current school year/semester
            print("   Updating existing attendance sessions...")
            result = db.session.execute(db.text("""
                UPDATE attendance_sessions 
                SET school_year = :school_year, semester = :semester
                WHERE school_year IS NULL OR semester IS NULL
            """), {"school_year": current_school_year, "semester": current_semester})
            db.session.commit()
            print(f"   ✓ Updated {result.rowcount} session records")
            
            print("\n✅ Migration completed successfully!")
            print(f"\nAll existing records have been set to:")
            print(f"  School Year: {current_school_year}")
            print(f"  Semester: {current_semester}")
            
        except Exception as e:
            print(f"\n❌ Migration failed: {str(e)}")
            db.session.rollback()
            raise

if __name__ == '__main__':
    migrate()
