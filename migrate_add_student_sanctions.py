"""
Migration script to add student_sanctions table
Run this script once to create the new table
"""
from app import create_app, db

def migrate():
    result = create_app()
    app = result[0] if isinstance(result, tuple) else result
    
    with app.app_context():
        # Import the model to ensure it's registered
        from app.models.student_sanction_model import StudentSanction  # noqa: F401
        
        print("Creating student_sanctions table...")
        db.create_all()
        print("✅ Migration complete!")
        print("   - student_sanctions table created")

if __name__ == '__main__':
    migrate()
