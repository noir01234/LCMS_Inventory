"""
Sanction Diagnostic Script
Run this to check why students aren't getting sanctioned for missing events.
"""

from app import create_app, db
from app.models.sanction_model import SanctionRule
from app.models.attendance_session_model import AttendanceSession
from app.models.student_model import Student
from datetime import datetime, timedelta, date as date_cls

app = create_app()

with app.app_context():
    print("=" * 80)
    print("SANCTION SYSTEM DIAGNOSTIC")
    print("=" * 80)
    
    # Check 1: Are there any active sanction rules?
    print("\n1. CHECKING SANCTION RULES...")
    rules = SanctionRule.query.filter_by(is_active=True).all()
    print(f"   Total Active Rules: {len(rules)}")
    
    if not rules:
        print("   ❌ NO ACTIVE SANCTION RULES FOUND!")
        print("   → Go to /sanctions to create sanction rules")
        print("   → Example: Create 'Event Absence Penalty' rule with threshold=1")
    else:
        for rule in rules:
            print(f"\n   ✓ Rule: {rule.rule_name}")
            print(f"     - Type: {rule.condition_type}")
            print(f"     - Threshold: {rule.threshold}")
            print(f"     - Penalty: {rule.quantity} {rule.unit}(s)")
            print(f"     - Active: {rule.is_active}")
    
    # Check 2: Are there any events in the last 30 days?
    print("\n2. CHECKING EVENTS (LAST 30 DAYS)...")
    today = date_cls.today()
    thirty_days_ago = today - timedelta(days=30)
    
    all_sessions = AttendanceSession.query.filter(
        AttendanceSession.date <= today,
        AttendanceSession.date >= thirty_days_ago,
        AttendanceSession.is_archived == False
    ).all()
    
    print(f"   Total Sessions: {len(all_sessions)}")
    
    # Filter to only event sessions (custom titles)
    events = []
    for session in all_sessions:
        if session.title and session.title.strip():
            try:
                datetime.strptime(session.title.strip(), '%b %d, %Y')
                # Auto-generated date - not an event
            except ValueError:
                # Custom title - this is an event
                events.append(session)
    
    print(f"   Total Events (custom titles): {len(events)}")
    
    if not events:
        print("   ❌ NO EVENTS FOUND!")
        print("   → Go to /attendance to create event sessions")
        print("   → Use custom titles like '1st Movie Marathon', not dates")
    else:
        for event in events:
            print(f"\n   ✓ Event: {event.title}")
            print(f"     - Date: {event.date}")
            print(f"     - Attendance Count: {len(event.attendance_records)}")
            print(f"     - Session ID: {event.id}")
    
    # Check 3: Test a sample student
    if events and rules:
        print("\n3. TESTING SAMPLE STUDENT...")
        student = Student.query.first()
        
        if student:
            print(f"   Student: {student.name} ({student.student_id})")
            
            # Find event absence rule
            event_rule = next((r for r in rules if r.condition_type == 'event_absence'), None)
            
            if event_rule:
                print(f"\n   Testing Rule: {event_rule.rule_name}")
                print(f"   Threshold: {event_rule.threshold} missed events")
                
                # Check how many events student attended
                from app.models.attendance_model import Attendance
                event_ids = [e.id for e in events]
                attended_count = Attendance.query.filter(
                    Attendance.student_id == student.student_id,
                    Attendance.session_id.in_(event_ids),
                    Attendance.is_archived == False
                ).count()
                
                missed = len(events) - attended_count
                
                print(f"   Events Attended: {attended_count}/{len(events)}")
                print(f"   Events Missed: {missed}")
                print(f"   Threshold: {event_rule.threshold}")
                
                if missed >= event_rule.threshold:
                    print(f"   ✓ SANCTION APPLIES - Student missed {missed} events (threshold: {event_rule.threshold})")
                else:
                    print(f"   ✗ NO SANCTION - Student only missed {missed} events (needs {event_rule.threshold})")
            else:
                print("   ❌ NO EVENT ABSENCE RULE FOUND!")
        else:
            print("   ❌ NO STUDENTS FOUND!")
    
    # Check 4: Summary and recommendations
    print("\n" + "=" * 80)
    print("RECOMMENDATIONS:")
    print("=" * 80)
    
    if not rules:
        print("\n❌ CREATE SANCTION RULES:")
        print("   1. Go to http://localhost:5000/sanctions")
        print("   2. Click 'Create Rule'")
        print("   3. Set Rule Name: 'Event Absence Penalty'")
        print("   4. Set Condition Type: 'event_absence'")
        print("   5. Set Threshold: 1 (sanction after missing 1 event)")
        print("   6. Set Quantity: 1")
        print("   7. Set Unit: 'rim'")
        print("   8. Set Description: 'Student must submit 1 rim of bond paper'")
    
    if not events:
        print("\n❌ CREATE EVENTS:")
        print("   1. Go to http://localhost:5000/attendance")
        print("   2. Click 'Create Session'")
        print("   3. Use CUSTOM title like '1st Movie Marathon'")
        print("   4. Don't use auto-date format like 'Nov 13, 2024'")
    
    if rules and events:
        print("\n✅ SYSTEM IS CONFIGURED!")
        print("   - Sanction rules exist")
        print("   - Events are created")
        print("   - Students who miss events should get sanctioned")
        print("\n   VERIFY:")
        print("   1. Check student profiles for 'Sanctions & Penalties' section")
        print("   2. Visit http://localhost:5000/students/check-sanctions")
        print("   3. Enter a student ID who missed an event")
    
    print("\n" + "=" * 80)
    print("DIAGNOSTIC COMPLETE")
    print("=" * 80)
