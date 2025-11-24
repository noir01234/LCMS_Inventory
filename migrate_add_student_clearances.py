"""
One-off migration to create student_clearances table.
Usage: Run within app context (e.g., flask shell) or python script execution.
"""
from app import db, create_app


def run():
    app, _ = create_app()
    with app.app_context():
        from app.models.student_clearance_model import StudentClearance  # noqa: F401
        db.create_all()
        print("Created table student_clearances (if not existing).")


if __name__ == "__main__":
    run()
