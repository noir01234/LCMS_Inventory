from app import db
from datetime import datetime

class StudentSanction(db.Model):
    """Track individual sanctions applied to students"""
    __tablename__ = 'student_sanctions'
    
    sanction_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), db.ForeignKey('students.student_id'), nullable=False)
    rule_id = db.Column(db.Integer, db.ForeignKey('sanction_rules.rule_id'), nullable=True)  # Can be null for manual sanctions
    
    # Period when sanction was applied
    semester = db.Column(db.String(20), nullable=False)
    school_year = db.Column(db.String(20), nullable=False)
    
    # Sanction details
    reason = db.Column(db.String(500), nullable=False)  # e.g., "Missed 3 library events"
    applied_by_staff_id = db.Column(db.String(20), db.ForeignKey('staff.staff_id'), nullable=False)
    applied_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Status
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    cleared_by_staff_id = db.Column(db.String(20), db.ForeignKey('staff.staff_id'), nullable=True)
    cleared_at = db.Column(db.DateTime, nullable=True)
    clearance_notes = db.Column(db.String(500), nullable=True)
    
    # Relationships
    student = db.relationship('Student', backref=db.backref('sanction_records', lazy='dynamic'))
    rule = db.relationship('SanctionRule', backref=db.backref('applied_sanctions', lazy='dynamic'))
    applied_by = db.relationship('Staff', foreign_keys=[applied_by_staff_id], backref='sanctions_applied')
    cleared_by = db.relationship('Staff', foreign_keys=[cleared_by_staff_id], backref='sanctions_cleared')
    
    def __repr__(self):
        return f'<StudentSanction {self.student_id} {self.reason}>'
