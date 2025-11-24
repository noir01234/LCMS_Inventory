"""
Check inventory_checks table structure
"""
from app import create_app, db
from sqlalchemy import text

# Create Flask app context
flask_app, socketio_instance = create_app()

with flask_app.app_context():
    result = db.session.execute(text("PRAGMA table_info(inventory_checks)"))
    columns = result.fetchall()
    
    print("Inventory Checks Table Columns:")
    print("-" * 50)
    for col in columns:
        print(f"{col[1]} - {col[2]}")
