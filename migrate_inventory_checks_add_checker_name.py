"""
Migration script to add checker_type and checker_name columns to inventory_checks table
"""
from app import create_app, db
from sqlalchemy import text

# Create Flask app context
flask_app, socketio_instance = create_app()

with flask_app.app_context():
    print("Adding new columns to inventory_checks table...")
    
    try:
        # Add checker_type column
        db.session.execute(text("""
            ALTER TABLE inventory_checks 
            ADD COLUMN checker_type VARCHAR(20) DEFAULT 'inventory'
        """))
        print("✓ Added checker_type column")
    except Exception as e:
        if "Duplicate column name" in str(e):
            print("✓ checker_type column already exists")
        else:
            print(f"Error adding checker_type: {e}")
    
    try:
        # Add checker_name column
        db.session.execute(text("""
            ALTER TABLE inventory_checks 
            ADD COLUMN checker_name VARCHAR(100)
        """))
        print("✓ Added checker_name column")
    except Exception as e:
        if "Duplicate column name" in str(e):
            print("✓ checker_name column already exists")
        else:
            print(f"Error adding checker_name: {e}")
    
    try:
        # Remove foreign key constraint on checked_by if it exists
        db.session.execute(text("""
            ALTER TABLE inventory_checks 
            DROP FOREIGN KEY IF EXISTS inventory_checks_ibfk_2
        """))
        print("✓ Removed foreign key constraint")
    except Exception as e:
        print(f"Note: {e}")
    
    db.session.commit()
    print("\n✓ Migration completed successfully!")
