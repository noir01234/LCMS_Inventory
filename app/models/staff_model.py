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
    email = db.Column(db.String(255))
    role = db.Column(db.String(50), default='Admin')  # Admin, Librarian, Student Assistant, etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def get_id(self):
        return str(self.admin_id)
    
    def set_password(self, password):
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password, password)
    
    def is_admin(self):
        """Check if user has Admin role"""
        return self.role and self.role.lower() == 'admin'
    
    def is_librarian(self):
        """Check if user has Librarian role"""
        return self.role and self.role.lower() == 'librarian'
    
    def is_librarian_assistant(self):
        """Check if user has Librarian Assistant role"""
        return self.role and self.role.lower() == 'librarian assistant'
    
    def is_student_assistant(self):
        """Check if user has Student Assistant role"""
        return self.role and self.role.lower() == 'student assistant'
    
    def can_manage_students(self):
        """Check if user can manage students (Admin, Librarian, Librarian Assistant)"""
        return self.role and self.role.lower() in ['admin', 'librarian', 'librarian assistant']
    
    def can_manage_books(self):
        """Check if user can manage books (Admin, Librarian, Librarian Assistant)"""
        return self.role and self.role.lower() in ['admin', 'librarian', 'librarian assistant']
    
    def can_view_reports(self):
        """Check if user can view reports (Admin, Librarian, Librarian Assistant)"""
        return self.role and self.role.lower() in ['admin', 'librarian', 'librarian assistant']
    
    def can_manage_staff(self):
        """Check if user can manage staff (Admin only)"""
        return self.is_admin()
    
    def __repr__(self):
        return f'<Admin {self.username}>'

# Staff directory - just information, not for login
class Staff(db.Model):
    __tablename__ = 'staff'
    
    staff_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(100))  # e.g., "Librarian", "Assistant"
    email = db.Column(db.String(100))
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