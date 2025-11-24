from app import db
from datetime import datetime

class Category(db.Model):
    __tablename__ = 'categories'
    
    category_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    books = db.relationship('Book', backref='category', lazy=True)
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Book(db.Model):
    __tablename__ = 'books'
    
    book_id = db.Column(db.String(20), primary_key=True)  # Used as Accession Number
    call_number = db.Column(db.String(50))  # Call Number (e.g., Dewey Decimal)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    edition = db.Column(db.String(50))  # Edition (e.g., "1st Edition", "2nd Edition")
    volume = db.Column(db.String(50))  # Volume number if part of a series
    pages = db.Column(db.Integer)  # Number of pages
    price = db.Column(db.Numeric(10, 2))  # Price (e.g., 599.99)
    published_year = db.Column(db.Integer)  # Year published
    copyright_year = db.Column(db.Integer)  # Copyright year
    isbn = db.Column(db.String(20), unique=True)  # ISBN (kept for compatibility)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.category_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    available_copies = db.Column(db.Integer, nullable=False, default=1)
    date_received = db.Column(db.Date)  # Date when book was received/acquired
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='book', lazy=True)
    
    @property
    def borrowed_copies(self):
        return self.quantity - self.available_copies
    
    @property
    def is_available(self):
        return self.available_copies > 0
    
    @property
    def total_borrowed(self):
        from app.models.transaction_model import Transaction
        return Transaction.query.filter_by(book_id=self.book_id).count()
    
    def borrow_book(self):
        """Decrease available copies when borrowed"""
        if self.available_copies > 0:
            self.available_copies -= 1
            return True
        return False
    
    def return_book(self):
        """Increase available copies when returned"""
        if self.available_copies < self.quantity:
            self.available_copies += 1
            return True
        return False
    
    def __repr__(self):
        return f'<Book {self.book_id}: {self.title}>'