from app import db
from datetime import datetime, timedelta
from decimal import Decimal
from config import Config
from sqlalchemy.types import TypeDecorator, VARCHAR
import json

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    trans_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), nullable=False)
    book_id = db.Column(db.String(20), db.ForeignKey('books.book_id'), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.staff_id'), nullable=False)
    borrow_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    due_date = db.Column(db.DateTime, nullable=False)
    return_date = db.Column(db.DateTime)
    fine = db.Column(db.Numeric(10, 2), default=0.00)
    notes = db.Column(db.Text)
    school_year = db.Column(db.String(20))  # e.g., "2024-2025"
    semester = db.Column(db.String(20))  # e.g., "1st Semester", "2nd Semester", "Summer"
    processed_by = db.Column(db.String(100))  # Name of the person who processed the transaction
    is_archived = db.Column(db.Boolean, default=False, nullable=False)
    archived_at = db.Column(db.DateTime)
    
    # Relationships
    staff = db.relationship('Staff', backref='transactions', lazy=True, foreign_keys=[staff_id])
    
    @property
    def is_returned(self):
        return self.return_date is not None
    
    @property
    def is_overdue(self):
        if self.is_returned:
            return self.return_date > self.due_date
        return datetime.utcnow() > self.due_date
    
    @property
    def days_overdue(self):
        if not self.is_overdue:
            return 0
        
        end_date = self.return_date if self.is_returned else datetime.utcnow()
        overdue_days = (end_date - self.due_date).days
        return max(0, overdue_days)
    
    def calculate_fine(self):
        """Calculate fine based on overdue days"""
        if self.is_overdue:
            overdue_days = self.days_overdue
            self.fine = overdue_days * Config.FINE_PER_DAY
        else:
            self.fine = 0.00
        return self.fine
    
    @property
    def status(self):
        if self.is_returned:
            return 'Returned'
        elif self.is_overdue:
            return 'Overdue'
        else:
            return 'Borrowed'
    
    @classmethod
    def get_overdue_transactions(cls):
        """Get all overdue transactions"""
        return cls.query.filter(
            cls.return_date.is_(None),
            cls.due_date < datetime.utcnow()
        ).all()
    
    @classmethod
    def get_daily_transactions(cls, date=None):
        """Get transactions for a specific date"""
        if date is None:
            date = datetime.utcnow().date()
        
        start_date = datetime.combine(date, datetime.min.time())
        end_date = datetime.combine(date, datetime.max.time())
        
        return cls.query.filter(
            cls.borrow_date >= start_date,
            cls.borrow_date <= end_date
        ).all()
    
    def __repr__(self):
        return f'<Transaction {self.trans_id}: {self.student_id} - {self.book_id}>'