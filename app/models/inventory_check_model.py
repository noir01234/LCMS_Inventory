from app import db
from datetime import datetime

class InventoryCheck(db.Model):
    __tablename__ = 'inventory_checks'
    
    check_id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.book_id'), nullable=False)
    checked_by = db.Column(db.Integer, nullable=False)  # Can be inventory_user.user_id or admin.admin_id
    checker_type = db.Column(db.String(20), default='inventory')  # 'inventory' or 'admin'
    checker_name = db.Column(db.String(100))  # Store name directly to avoid relationship issues
    check_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    semester = db.Column(db.String(20))  # e.g., "1st Semester", "2nd Semester"
    school_year = db.Column(db.String(20))  # e.g., "2024-2025"
    remarks = db.Column(db.Text)
    condition = db.Column(db.String(50))  # Good, Fair, Damaged, etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    book = db.relationship('Book', backref=db.backref('inventory_checks', lazy=True))
    
    @property
    def checker(self):
        """Return a mock object with username/name for backward compatibility"""
        class CheckerInfo:
            def __init__(self, name):
                self.username = name
                self.name = name
        return CheckerInfo(self.checker_name) if self.checker_name else None
    
    def __repr__(self):
        return f'<InventoryCheck {self.check_id} - Book {self.book_id}>'