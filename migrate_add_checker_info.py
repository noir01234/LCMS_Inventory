"""
Migration: Add checker_type and checker_name columns to inventory_checks table
"""
from app import create_app, db
from sqlalchemy import text

# Create Flask app context
flask_app, socketio_instance = create_app()

with flask_app.app_context():
    try:
        # Add checker_type column
        db.session.execute(text('''
            ALTER TABLE inventory_checks 
            ADD COLUMN checker_type VARCHAR(20)
        '''))
        print('✓ Added checker_type column')
        
        # Add checker_name column
        db.session.execute(text('''
            ALTER TABLE inventory_checks 
            ADD COLUMN checker_name VARCHAR(100)
        '''))
        print('✓ Added checker_name column')
        
        db.session.commit()
        print('✓ Migration completed successfully')
        
    except Exception as e:
        db.session.rollback()
        print(f'Error: {e}')
