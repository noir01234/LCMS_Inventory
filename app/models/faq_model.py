from datetime import datetime
from app import db


class Quiz(db.Model):
    """Library Quiz Questions - scoped by semester and school year"""
    __tablename__ = 'quizzes'

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=False)
    semester = db.Column(db.String(20), nullable=False)
    school_year = db.Column(db.String(20), nullable=False)
    points = db.Column(db.Integer, default=1)  # Points for correct answer
    order = db.Column(db.Integer, default=0)  # For custom ordering
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_archived = db.Column(db.Boolean, default=False, nullable=False)
    created_by = db.Column(db.Integer)  # Staff/Admin ID
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Quiz {self.id}: {self.question[:50]}...>'
