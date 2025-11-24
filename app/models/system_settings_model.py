"""
System Settings Model
Manages application-wide settings stored in the database
"""
from datetime import datetime
from app import db

class SystemSettings(db.Model):
    """Model for storing system-wide settings"""
    __tablename__ = 'system_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(50), unique=True, nullable=False)
    setting_value = db.Column(db.String(100), nullable=False)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_by = db.Column(db.Integer)  # Staff/Admin ID (negative for admins)
    description = db.Column(db.Text)
    
    @staticmethod
    def get_setting(key, default=None):
        """
        Get a setting value by key
        
        Args:
            key: Setting key (e.g., 'current_semester')
            default: Default value if setting not found
            
        Returns:
            Setting value or default
        """
        setting = SystemSettings.query.filter_by(setting_key=key).first()
        return setting.setting_value if setting else default
    
    @staticmethod
    def set_setting(key, value, admin_id=None, description=None):
        """
        Set a setting value
        
        Args:
            key: Setting key
            value: Setting value
            admin_id: ID of the staff/admin making the change
            description: Optional description
            
        Returns:
            Updated or created SystemSettings object
        """
        setting = SystemSettings.query.filter_by(setting_key=key).first()
        
        if setting:
            # Update existing setting
            setting.setting_value = value
            setting.updated_at = datetime.utcnow()
            setting.updated_by = admin_id
            if description:
                setting.description = description
        else:
            # Create new setting
            setting = SystemSettings(
                setting_key=key,
                setting_value=value,
                updated_at=datetime.utcnow(),
                updated_by=admin_id,
                description=description
            )
            db.session.add(setting)
        
        db.session.commit()
        return setting
    
    @staticmethod
    def get_current_semester():
        """Get the current semester from settings"""
        return SystemSettings.get_setting('current_semester', '2nd Semester')
    
    @staticmethod
    def get_current_school_year():
        """Get the current school year from settings"""
        return SystemSettings.get_setting('current_school_year', '2024-2025')
    
    @staticmethod
    def update_academic_period(semester, school_year, admin_id):
        """
        Update both semester and school year atomically
        
        Args:
            semester: New semester value
            school_year: New school year value
            admin_id: ID of the admin making the change
        """
        SystemSettings.set_setting('current_semester', semester, admin_id)
        SystemSettings.set_setting('current_school_year', school_year, admin_id)
        db.session.commit()
    
    def __repr__(self):
        return f'<SystemSettings {self.setting_key}={self.setting_value}>'
