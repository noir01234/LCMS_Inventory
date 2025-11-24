"""
Clear only books from database
"""
from app import create_app, db
from app.models.book_model import Book

def clear_books_only():
    """Clear all books from database"""
    result = create_app()
    # create_app() returns (app, socketio) tuple
    app = result[0] if isinstance(result, tuple) else result
    
    with app.app_context():
        try:
            count = Book.query.count()
            print(f"Found {count} books in database")
            
            if count > 0:
                print("Deleting all books...")
                Book.query.delete()
                db.session.commit()
                print(f"✓ Deleted {count} books successfully")
            else:
                print("✓ No books to delete")
                
        except Exception as e:
            db.session.rollback()
            print(f"✗ Error: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    clear_books_only()
