from datetime import datetime
from app import db


class QuizAttempt(db.Model):
    """Student quiz attempts - tracks answers and scores"""
    __tablename__ = 'quiz_attempts'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), nullable=False, index=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    student_answer = db.Column(db.Text)
    is_correct = db.Column(db.Boolean, default=False)
    points_earned = db.Column(db.Integer, default=0)
    time_taken = db.Column(db.Integer)  # seconds taken to answer
    answered_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    semester = db.Column(db.String(20), nullable=False)
    school_year = db.Column(db.String(20), nullable=False)

    # Relationships
    student = db.relationship('Student', backref=db.backref('quiz_attempts', lazy=True))
    quiz = db.relationship('Quiz', backref=db.backref('attempts', lazy=True))

    def __repr__(self):
        return f'<QuizAttempt {self.student_id} - Quiz {self.quiz_id}>'
