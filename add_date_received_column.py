"""
Migration script to add date_received column to books table
"""

from app import create_app, db
from sqlalchemy import text

app, socketio = create_app()

with app.app_context():
    try:
        # Add date_received column to books table
        with db.engine.connect() as conn:
            try:
                print("Adding date_received column to books table...")
                conn.execute(text("""
                    ALTER TABLE books 
                    ADD COLUMN date_received DATE
                """))
                conn.commit()
                print("✓ Column added successfully!")
            except Exception as e:
                if "duplicate column name" in str(e).lower():
                    print("Column 'date_received' already exists.")
                else:
                    raise
        
        print("\nMigration completed successfully!")
        
    except Exception as e:
        print(f"Error during migration: {e}")
        raise
