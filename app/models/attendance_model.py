from app import db
from datetime import datetime, date


class Attendance(db.Model):
    __tablename__ = 'attendance'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), nullable=False, index=True)
    session_id = db.Column(db.Integer, db.ForeignKey('attendance_sessions.id'), nullable=True, index=True)
    date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    time_in = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    school_year = db.Column(db.String(20))  # e.g., "2024-2025"
    semester = db.Column(db.String(20))  # e.g., "1st Semester", "2nd Semester", "Summer"
    is_archived = db.Column(db.Boolean, default=False, nullable=False)
    archived_at = db.Column(db.DateTime)

    __table_args__ = (
        db.UniqueConstraint('student_id', 'date', 'session_id', name='uq_attendance_student_date_session'),
    )

    def __repr__(self):
        return f'<Attendance {self.student_id} {self.date}>'
