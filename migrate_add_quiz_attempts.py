"""
One-off migration to create QuizAttempt table.
Run this once: python migrate_add_quiz_attempts.py
"""

if __name__ == '__main__':
    from app import create_app
    from app import db

    flask_app, _ = create_app()
    with flask_app.app_context():
        from app.models.quiz_attempt_model import QuizAttempt  # noqa: F401
        db.create_all()
        print("Created table quiz_attempts (if not existing).")
        print("Migration complete!")
