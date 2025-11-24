from datetime import datetime
from app import db


class StudentClearance(db.Model):
    __tablename__ = 'student_clearances'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), nullable=False, index=True)
    semester = db.Column(db.String(20), nullable=False)
    school_year = db.Column(db.String(20), nullable=False)
    cleared_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    cleared_by = db.Column(db.Integer)  # Staff/Admin ID (negative for admins)
    reason = db.Column(db.String(255))
    method = db.Column(db.String(50))  # e.g., 'waive', 'submission', 'admin_override'
    notes = db.Column(db.Text)

    # Soft archive support if needed later
    is_archived = db.Column(db.Boolean, default=False, nullable=False)
    archived_at = db.Column(db.DateTime)

    student = db.relationship('Student', backref=db.backref('clearance_history', lazy=True))

    def __repr__(self):
        return f'<StudentClearance {self.student_id} {self.semester} {self.school_year}>'
