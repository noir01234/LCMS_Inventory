"""
Restore quantity and available_copies columns to books table.
This reverses the book_copies migration.
"""

from app import create_app, db
from sqlalchemy import text

def restore_columns():
    app, _ = create_app()
    with app.app_context():
        print("=" * 60)
        print("RESTORE BOOK COLUMNS")
        print("=" * 60)
        
        try:
            # Check if columns exist
            result = db.session.execute(text("PRAGMA table_info(books)")).fetchall()
            columns = [row[1] for row in result]
            
            print(f"\nCurrent columns: {columns}")
            
            if 'quantity' in columns and 'available_copies' in columns:
                print("\n✓ Columns already exist. No changes needed.")
                return
            
            print("\n[1/3] Adding quantity column...")
            db.session.execute(text("ALTER TABLE books ADD COLUMN quantity INTEGER DEFAULT 1 NOT NULL"))
            db.session.commit()
            print("✓ quantity column added")
            
            print("\n[2/3] Adding available_copies column...")
            db.session.execute(text("ALTER TABLE books ADD COLUMN available_copies INTEGER DEFAULT 1 NOT NULL"))
            db.session.commit()
            print("✓ available_copies column added")
            
            print("\n[3/3] Updating existing books...")
            # Set default values for existing books
            db.session.execute(text("UPDATE books SET quantity = 1, available_copies = 1 WHERE quantity IS NULL"))
            db.session.commit()
            print("✓ Existing books updated")
            
            print("\n" + "=" * 60)
            print("COLUMNS RESTORED SUCCESSFULLY!")
            print("=" * 60)
            print("\nYou can now use the old book system.")
            
        except Exception as e:
            db.session.rollback()
            print(f"\n✗ Error: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    restore_columns()
