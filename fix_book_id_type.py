"""
Fix book_id column type from INTEGER to VARCHAR(20)
"""

from app import create_app, db
from sqlalchemy import text

def fix_book_id_type():
    app, _ = create_app()
    with app.app_context():
        print("=" * 60)
        print("FIX BOOK_ID DATATYPE")
        print("=" * 60)
        
        try:
            print("\n[1/4] Creating new books table with correct schema...")
            db.session.execute(text("""
                CREATE TABLE books_new (
                    book_id VARCHAR(20) PRIMARY KEY,
                    call_number VARCHAR(50),
                    title VARCHAR(200) NOT NULL,
                    author VARCHAR(100) NOT NULL,
                    edition VARCHAR(50),
                    volume VARCHAR(50),
                    pages INTEGER,
                    price DECIMAL(10, 2),
                    published_year INTEGER,
                    copyright_year INTEGER,
                    isbn VARCHAR(20),
                    category_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 1,
                    available_copies INTEGER NOT NULL DEFAULT 1,
                    created_at DATETIME,
                    is_active BOOLEAN,
                    FOREIGN KEY (category_id) REFERENCES categories (category_id)
                )
            """))
            db.session.commit()
            print("✓ New table created")
            
            print("\n[2/4] Copying data from old table...")
            # Copy any existing data
            db.session.execute(text("""
                INSERT INTO books_new 
                SELECT book_id, call_number, title, author, edition, volume, pages, 
                       price, published_year, copyright_year, isbn, category_id,
                       quantity, available_copies, created_at, is_active
                FROM books
            """))
            db.session.commit()
            print("✓ Data copied")
            
            print("\n[3/4] Dropping old table...")
            db.session.execute(text("DROP TABLE books"))
            db.session.commit()
            print("✓ Old table dropped")
            
            print("\n[4/4] Renaming new table...")
            db.session.execute(text("ALTER TABLE books_new RENAME TO books"))
            db.session.commit()
            print("✓ Table renamed")
            
            print("\n" + "=" * 60)
            print("BOOK_ID DATATYPE FIXED!")
            print("=" * 60)
            print("\nbook_id is now VARCHAR(20) as expected.")
            
        except Exception as e:
            db.session.rollback()
            print(f"\n✗ Error: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    fix_book_id_type()
