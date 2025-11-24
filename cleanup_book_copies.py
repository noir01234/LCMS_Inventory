"""
Drop book_copies table if it exists.
"""

from app import create_app, db
from sqlalchemy import text

def drop_book_copies():
    app, _ = create_app()
    with app.app_context():
        try:
            # Check if table exists
            result = db.session.execute(text(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='book_copies'"
            )).fetchone()
            
            if result:
                print("Dropping book_copies table...")
                db.session.execute(text("DROP TABLE book_copies"))
                db.session.commit()
                print("✓ book_copies table dropped")
            else:
                print("✓ book_copies table doesn't exist")
                
        except Exception as e:
            db.session.rollback()
            print(f"✗ Error: {str(e)}")

if __name__ == '__main__':
    drop_book_copies()
