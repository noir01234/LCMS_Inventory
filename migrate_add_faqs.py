"""
One-off migration to create Quiz table.
Run this once: python migrate_add_faqs.py
"""

if __name__ == '__main__':
    from app import create_app
    from app import db

    flask_app, _ = create_app()
    with flask_app.app_context():
        from app.models.faq_model import Quiz  # noqa: F401
        db.create_all()
        print("Created table quizzes (if not existing).")
        print("Migration complete!")
