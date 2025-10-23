from app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# Admin model for system login (separate from Staff directory)
class Admin(UserMixin, db.Model):
    __tablename__ = 'admins'
    
    admin_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def get_id(self):
        return str(self.admin_id)
    
    def set_password(self, password):
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password, password)
    
    def is_admin(self):
        return True
    
    def __repr__(self):
        return f'<Admin {self.username}>'

# Staff directory - just information, not for login
class Staff(db.Model):
    __tablename__ = 'staff'
    
    staff_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(100))  # e.g., "Librarian", "Assistant"
    department = db.Column(db.String(100))
    email = db.Column(db.String(100))
    contact_no = db.Column(db.String(15))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    # One-to-one: each Staff row links to exactly one Student, and a Student has at most one Staff record.
    # Use uselist=False on the backref so Student.staff_info is a scalar (None or Staff), not a list.
    student = db.relationship(
        'Student',
        backref=db.backref('staff_info', uselist=False),
        lazy=True,
        foreign_keys=[student_id]
    )
    
    def __repr__(self):
        return f'<Staff {self.name}>'