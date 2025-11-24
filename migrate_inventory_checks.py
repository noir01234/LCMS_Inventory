"""
Migration script to create inventory_checks table
Run this script to enable inventory checking functionality
"""

from app import create_app, db
from app.models.inventory_check_model import InventoryCheck

def migrate():
    app, socketio = create_app()
    
    with app.app_context():
        # Create the inventory_checks table
        print("Creating inventory_checks table...")
        db.create_all()
        
        print("✓ inventory_checks table created successfully!")
        print("\nInventory Check System is now ready to use!")
        print("You can now:")
        print("1. Search for books in the Inventory Check page")
        print("2. View book details and availability")
        print("3. Add check remarks with semester/school year")
        print("4. View check history for each book")

if __name__ == '__main__':
    migrate()
