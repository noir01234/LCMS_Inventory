from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models.book_model import Book
from app.models.student_model import Student
from app.models.transaction_model import Transaction
from app import db
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def dashboard():
    # Get dashboard statistics
    total_books = Book.query.filter_by(is_active=True).count()
    total_students = Student.query.filter_by(is_active=True).count()
    
    # Active borrowings (not returned)
    active_borrowings = Transaction.query.filter_by(return_date=None).count()
    
    # Overdue books
    overdue_books = Transaction.query.filter(
        Transaction.return_date.is_(None),
        Transaction.due_date < datetime.utcnow()
    ).count()
    
    # Available books
    available_books = db.session.query(db.func.sum(Book.available_copies)).scalar() or 0
    
    # Recent transactions (last 7 days)
    week_ago = datetime.utcnow() - timedelta(days=7)
    recent_transactions = Transaction.query.filter(
        Transaction.borrow_date >= week_ago
    ).order_by(Transaction.borrow_date.desc()).limit(5).all()
    
    # Most borrowed books
    popular_books = db.session.query(
        Book.title,
        Book.author,
        db.func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction).group_by(Book.book_id).order_by(
        db.func.count(Transaction.trans_id).desc()
    ).limit(5).all()
    
    stats = {
        'total_books': total_books,
        'total_students': total_students,
        'active_borrowings': active_borrowings,
        'overdue_books': overdue_books,
        'available_books': available_books
    }
    
    return render_template('dashboard.html', 
                         stats=stats, 
                         recent_transactions=recent_transactions,
                         popular_books=popular_books)