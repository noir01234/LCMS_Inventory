"""
Test script to verify system settings
"""
from run import app
from app.models.system_settings_model import SystemSettings

with app.app_context():
    print("=" * 80)
    print("SYSTEM SETTINGS TEST")
    print("=" * 80)
    print(f"✅ All imports successful!")
    print(f"Current Semester: {SystemSettings.get_current_semester()}")
    print(f"Current School Year: {SystemSettings.get_current_school_year()}")
    print("=" * 80)
