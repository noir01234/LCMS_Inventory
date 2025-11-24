"""
One-off migration to normalize clearance history method values.
- Convert 'waive'/'waived' to 'cleared'

Usage:
  python migrate_update_clearance_methods.py
"""
from app import create_app, db


def run():
    app, _ = create_app()
    with app.app_context():
        from app.models.student_clearance_model import StudentClearance

        # Count before
        total = StudentClearance.query.count()
        to_fix = (
            StudentClearance.query
            .filter(StudentClearance.method.in_(['waive', 'waived']))
            .all()
        )
        print(f"Total clearance rows: {total}")
        print(f"Rows to update (waive/waived -> cleared): {len(to_fix)}")

        updated = 0
        for row in to_fix:
            row.method = 'cleared'
            updated += 1
        if updated:
            db.session.commit()
        print(f"Updated rows: {updated}")
        print("Done.")


if __name__ == "__main__":
    run()
