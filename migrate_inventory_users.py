"""
Migration script to create inventory_users table and add default admin account
Run this script once to set up the Inventory System authentication
"""

from app import create_app, db
from app.models.inventory_user_model import InventoryUser
from werkzeug.security import generate_password_hash

def migrate():
    app, socketio = create_app()
    
    with app.app_context():
        # Create the inventory_users table
        print("Creating inventory_users table...")
        db.create_all()
        
        # Check if default admin exists
        admin = InventoryUser.query.filter_by(username='inventory_admin').first()
        
        if not admin:
            # Create default admin account
            print("Creating default inventory admin account...")
            admin = InventoryUser(
                name='Inventory Administrator',
                username='inventory_admin',
                password=generate_password_hash('admin123'),
                email='inventory@library.com',
                role='Admin',
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print("✓ Default inventory admin created successfully!")
            print("\n" + "="*50)
            print("Inventory System Login Credentials:")
            print("="*50)
            print("Username: inventory_admin")
            print("Password: admin123")
            print("="*50)
        else:
            print("✓ Inventory admin account already exists")
        
        print("\nMigration completed successfully!")

if __name__ == '__main__':
    migrate()
