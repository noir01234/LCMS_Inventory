"""
Migration script to add processed_by column to transactions table
This stores the name of the person who processed the transaction
"""

from app import create_app, db
from sqlalchemy import text

app, socketio = create_app()

with app.app_context():
    try:
        # Add processed_by column to transactions table
        with db.engine.connect() as conn:
            # For SQLite, we'll just try to add the column
            # If it fails, the column already exists
            try:
                print("Adding processed_by column to transactions table...")
                conn.execute(text("""
                    ALTER TABLE transactions 
                    ADD COLUMN processed_by VARCHAR(100)
                """))
                conn.commit()
                print("✓ Column added successfully!")
            except Exception as e:
                if "duplicate column name" in str(e).lower():
                    print("Column 'processed_by' already exists.")
                else:
                    raise
        
        print("\nMigration completed successfully!")
        
    except Exception as e:
        print(f"Error during migration: {e}")
        raise
