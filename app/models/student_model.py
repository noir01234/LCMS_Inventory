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
    
    # Sanction clearing fields (semester-based)
    sanctions_waived = db.Column(db.Boolean, default=False, nullable=False)  # Legacy - kept for compatibility
    sanctions_cleared_semester = db.Column(db.String(20))  # e.g., '1st Semester', '2nd Semester'
    sanctions_cleared_school_year = db.Column(db.String(20))  # e.g., '2024-2025'
    sanctions_cleared_at = db.Column(db.DateTime)  # When sanctions were cleared
    sanctions_cleared_by = db.Column(db.Integer)  # Staff/Admin who cleared (negative for admins)
    
    # Legacy fields (kept for backward compatibility)
    sanctions_waived_at = db.Column(db.DateTime)
    sanctions_waived_by = db.Column(db.Integer, db.ForeignKey('staff.staff_id'))
    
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
            return_date=None,
            is_archived=False
        ).count()
    
    @property
    def total_borrowings(self):
        # Only count non-archived transactions
        from app.models.transaction_model import Transaction
        return Transaction.query.filter_by(
            student_id=self.student_id,
            is_archived=False
        ).count()

    @property
    def attendance_count(self):
        try:
            from app.models.attendance_model import Attendance
            return Attendance.query.filter_by(
                student_id=self.student_id,
                is_archived=False
            ).count()
        except Exception:
            return 0
    
    @property
    def sanctions_cleared_this_semester(self):
        """
        Check if sanctions have been cleared for the CURRENT semester/school year
        This automatically resets when a new semester begins!
        """
        if not self.sanctions_cleared_semester or not self.sanctions_cleared_school_year:
            return False
        
        from app.utils.semester_utils import get_current_semester, get_current_school_year
        current_semester = get_current_semester()
        current_year = get_current_school_year()
        
        # Sanctions are only cleared if they were cleared in THIS semester and year
        return (self.sanctions_cleared_semester == current_semester and 
                self.sanctions_cleared_school_year == current_year)
    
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