from app import db
from app.models.book_model import Book
from datetime import date
from run import app

with app.app_context():
    # Get all books without date_received
    books = Book.query.filter(Book.date_received.is_(None)).all()
    
    if not books:
        print("No books found without date_received. All books already have dates!")
    else:
        print(f"Found {len(books)} book(s) without date_received")
        
        # Set date_received to their created_at date or today
        for book in books:
            if book.created_at:
                book.date_received = book.created_at.date()
            else:
                book.date_received = date.today()
            print(f"  - Set date_received for '{book.title}' ({book.book_id}) to {book.date_received}")
        
        db.session.commit()
        print(f"\n✓ Successfully updated {len(books)} book(s)!")
