from app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class InventoryUser(UserMixin, db.Model):
    __tablename__ = 'inventory_users'
    
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255))
    role = db.Column(db.String(50), default='Inventory Manager')  # Admin, Manager, Staff
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def get_id(self):
        return f"inventory_{self.user_id}"
    
    def set_password(self, password):
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password, password)
    
    def is_admin(self):
        """Check if user has Admin role"""
        return self.role and self.role.lower() == 'admin'
    
    def is_manager(self):
        """Check if user has Manager role"""
        return self.role and self.role.lower() in ['admin', 'inventory manager']
    
    def can_manage_students(self):
        """InventoryUser cannot manage students - return False"""
        return False
    
    def __repr__(self):
        return f'<InventoryUser {self.username}>'
