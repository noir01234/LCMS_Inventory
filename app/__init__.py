from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, AnonymousUserMixin
from flask_socketio import SocketIO
from config import Config

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
socketio = SocketIO()

# Custom AnonymousUser with is_admin method for template compatibility
class AnonymousUser(AnonymousUserMixin):
    def is_admin(self):
        return False

def create_app():
    flask_app = Flask(__name__)
    flask_app.config.from_object(Config)
    
    # Initialize extensions with app
    db.init_app(flask_app)
    login_manager.init_app(flask_app)
    login_manager.anonymous_user = AnonymousUser
    socketio.init_app(flask_app, cors_allowed_origins="*")
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    # User loader for Flask-Login
    from app.models.staff_model import Admin
    
    @login_manager.user_loader
    def load_user(user_id):
        return Admin.query.get(int(user_id))
    
    # Context processor to provide current date
    from datetime import datetime
    
    @flask_app.context_processor
    def inject_current_date():
        return {
            'current_date': datetime.now(),
            'current_year': datetime.now().year
        }
    
        # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.students import students_bp
    from app.routes.books import books_bp
    from app.routes.transactions import transactions_bp
    from app.routes.reports import reports_bp
    from app.routes.staff import staff_bp
    from app.routes.attendance import attendance_bp
    
    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(dashboard_bp)
    flask_app.register_blueprint(students_bp, url_prefix='/students')
    flask_app.register_blueprint(books_bp, url_prefix='/books')
    flask_app.register_blueprint(transactions_bp, url_prefix='/transactions')
    flask_app.register_blueprint(reports_bp, url_prefix='/reports')
    flask_app.register_blueprint(staff_bp, url_prefix='/staff')
    flask_app.register_blueprint(attendance_bp, url_prefix='/attendance')
    
    # Import socket events
    import app.socket_events
    
    # Create database tables
    with flask_app.app_context():
        # Ensure all model modules are imported so SQLAlchemy can resolve
        # string-based relationships like 'Attendance' referenced from Student
        from app.models import attendance_model  # noqa: F401
        from app.models import attendance_session_model  # noqa: F401
        from app.models import student_model  # noqa: F401
        from app.models import book_model  # noqa: F401
        from app.models import transaction_model  # noqa: F401
        db.create_all()
        
        # Create default admin user if not exists
        from app.models.staff_model import Admin
        from werkzeug.security import generate_password_hash
        
        admin = Admin.query.filter_by(username='admin').first()
        if not admin:
            admin_user = Admin(
                name='System Administrator',
                username='admin',
                password=generate_password_hash('admin123'),
                role='Admin'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Default admin user created: admin/admin123 (Role: Admin)")
        elif not admin.role:
            # Update existing admin without role
            admin.role = 'Admin'
            db.session.commit()
            print("Updated existing admin user with role: Admin")
    
    return flask_app, socketio