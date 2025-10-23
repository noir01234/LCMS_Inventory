from app import db
from datetime import datetime, date


class AttendanceSession(db.Model):
    __tablename__ = 'attendance_sessions'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    attendance_records = db.relationship('Attendance', backref='session', lazy=True, cascade='all, delete-orphan')

    def display_title(self):
        # e.g., "Oct 21, 2025 - Library Event" or just date if title is date-like
        try:
            d = self.date.strftime('%b %d, %Y')
            return f"{d} - {self.title}" if self.title and self.title not in d else d
        except Exception:
            return self.title or ''

    def __repr__(self):
        return f'<AttendanceSession {self.id} {self.date} {self.title!r}>'
