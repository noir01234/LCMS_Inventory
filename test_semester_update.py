"""
Test script to verify semester updates
"""
from run import app
from app.models.system_settings_model import SystemSettings
from app.utils.semester_utils import get_current_semester, get_current_school_year

with app.app_context():
    print("=" * 80)
    print("SEMESTER UPDATE TEST")
    print("=" * 80)
    
    # Check database directly
    print("\n1. DATABASE VALUES:")
    semester_setting = SystemSettings.query.filter_by(setting_key='current_semester').first()
    school_year_setting = SystemSettings.query.filter_by(setting_key='current_school_year').first()
    
    if semester_setting:
        print(f"   Semester in DB: {semester_setting.setting_value}")
        print(f"   Updated at: {semester_setting.updated_at}")
        print(f"   Updated by: {semester_setting.updated_by}")
    else:
        print("   ⚠️ No semester setting found in database!")
    
    if school_year_setting:
        print(f"   School Year in DB: {school_year_setting.setting_value}")
        print(f"   Updated at: {school_year_setting.updated_at}")
        print(f"   Updated by: {school_year_setting.updated_by}")
    else:
        print("   ⚠️ No school year setting found in database!")
    
    # Check what the utility functions return
    print("\n2. UTILITY FUNCTIONS RETURN:")
    print(f"   get_current_semester(): {get_current_semester()}")
    print(f"   get_current_school_year(): {get_current_school_year()}")
    
    # Check what SystemSettings model methods return
    print("\n3. MODEL METHODS RETURN:")
    print(f"   SystemSettings.get_current_semester(): {SystemSettings.get_current_semester()}")
    print(f"   SystemSettings.get_current_school_year(): {SystemSettings.get_current_school_year()}")
    
    print("\n" + "=" * 80)
