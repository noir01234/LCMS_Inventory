"""
Add System Administrator to Staff Directory
This script creates a dummy student record and staff entry for the System Administrator
so that admin transactions can be properly tracked.
"""
from app import create_app, db
from app.models.staff_model import Staff, Admin
from app.models.student_model import Student
from datetime import datetime

app, socketio = create_app()

with app.app_context():
    # Check if System Administrator staff entry already exists
    existing_staff = Staff.query.filter_by(name='System Administrator').first()
    if existing_staff:
        print(f"✓ System Administrator already exists in staff (ID: {existing_staff.staff_id})")
    else:
        # Check if there's a dummy student for system admin
        dummy_student_id = 'ADMIN001'
        student = Student.query.get(dummy_student_id)
        
        if not student:
            # Create dummy student record for System Administrator
            student = Student(
                student_id=dummy_student_id,
                name='System Administrator',
                course='N/A',
                department='Administration',
                contact_no='N/A',
                is_active=True
            )
            db.session.add(student)
            print(f"✓ Created dummy student record: {dummy_student_id}")
        
        # Create staff entry for System Administrator
        staff = Staff(
            student_id=dummy_student_id,
            name='System Administrator',
            position='Admin',
            email='admin@library.local'
        )
        db.session.add(staff)
        
        try:
            db.session.commit()
            print(f"✓ Successfully added System Administrator to staff directory (ID: {staff.staff_id})")
            print(f"  - Position: {staff.position}")
            print(f"  - Linked to student ID: {staff.student_id}")
        except Exception as e:
            db.session.rollback()
            print(f"✗ Error: {e}")
    
    # Verify the admin account exists
    admin = Admin.query.filter_by(role='Admin').first()
    if admin:
        print(f"\n✓ Admin account found: {admin.name} (Role: {admin.role})")
        print(f"  The system will now auto-match this admin to the staff record.")
    else:
        print(f"\n⚠ No admin account found with role 'Admin'")
