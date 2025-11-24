"""
Script to delete all inventory check records
"""
from app import create_app, db
from app.models.inventory_check_model import InventoryCheck

# Create Flask app context
flask_app, socketio_instance = create_app()

with flask_app.app_context():
    # Count existing records
    count = InventoryCheck.query.count()
    print(f'Found {count} inventory check records')
    
    if count > 0:
        # Delete all records
        InventoryCheck.query.delete()
        db.session.commit()
        print('✓ All inventory check records deleted successfully')
    else:
        print('No records to delete')
