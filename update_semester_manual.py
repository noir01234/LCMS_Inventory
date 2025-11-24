"""
Script to manually update semester for testing
"""
from run import app
from app.models.system_settings_model import SystemSettings

with app.app_context():
    print("=" * 80)
    print("MANUAL SEMESTER UPDATE TEST")
    print("=" * 80)
    
    # Show current values
    print("\nCURRENT VALUES:")
    print(f"  Semester: {SystemSettings.get_current_semester()}")
    print(f"  School Year: {SystemSettings.get_current_school_year()}")
    
    # Update to 1st Semester 2025-2026
    print("\nUPDATING TO: 1st Semester 2025-2026")
    SystemSettings.update_academic_period('1st Semester', '2025-2026', admin_id=-1)
    
    print("\nNEW VALUES:")
    print(f"  Semester: {SystemSettings.get_current_semester()}")
    print(f"  School Year: {SystemSettings.get_current_school_year()}")
    
    print("\n" + "=" * 80)
    print("✅ Update complete! Try accessing the settings page now.")
    print("=" * 80)
