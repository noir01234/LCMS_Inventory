from app import db
from datetime import datetime

class Student(db.Model):
    __tablename__ = 'students'
    
    student_id = db.Column(db.String(20), primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    course = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    contact_no = db.Column(db.String(15))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='student', lazy=True)
    attendance_records = db.relationship('Attendance', backref='student', lazy=True, cascade='all, delete-orphan')
    
    @property
    def is_staff(self):
        """Check if this student is also a staff member"""
        # staff_info is configured as a scalar via uselist=False; if misconfigured, bool(list) will still be safe
        return bool(getattr(self, 'staff_info', None))
    
    @property
    def active_borrowings(self):
        from app.models.transaction_model import Transaction
        return Transaction.query.filter_by(
            student_id=self.student_id,
            return_date=None
        ).count()
    
    @property
    def total_borrowings(self):
        return len(self.transactions)

    @property
    def attendance_count(self):
        try:
            from app.models.attendance_model import Attendance
            return Attendance.query.filter_by(student_id=self.student_id).count()
        except Exception:
            return 0
    
    @property
    def first_name(self):
        """Split name into first name (all words except last)"""
        if not self.name:
            return ""
        name_parts = self.name.strip().split()
        if len(name_parts) == 1:
            return name_parts[0]
        return " ".join(name_parts[:-1])
    
    @property
    def last_name(self):
        """Split name into last name (last word)"""
        if not self.name:
            return ""
        name_parts = self.name.strip().split()
        if len(name_parts) == 1:
            return ""
        return name_parts[-1]
    
    def __repr__(self):
        return f'<Student {self.student_id}: {self.name}>'