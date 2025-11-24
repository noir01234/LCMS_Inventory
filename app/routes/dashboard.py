from flask import Blueprint, render_template
from flask_login import login_required
from app import db
from app.models.student_model import Student
from app.models.book_model import Book
from app.models.transaction_model import Transaction
from app.models.attendance_model import Attendance
from datetime import datetime, timedelta
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def dashboard():
	"""Main dashboard with statistics"""
	# Calculate statistics
	total_students = Student.query.filter_by(is_active=True).count()
	total_books = Book.query.count()
	active_borrowings = Transaction.query.filter_by(return_date=None).count()
	
	# Calculate overdue books (borrowed before today and not returned)
	today = datetime.now().date()
	overdue_books = Transaction.query.filter(
		Transaction.return_date == None,
		Transaction.due_date < today
	).count()
	
	# Calculate available books (total books - currently borrowed)
	available_books = total_books - active_borrowings if total_books > active_borrowings else 0
	
	# Recent activity
	recent_students = Student.query.order_by(Student.created_at.desc()).limit(5).all()
	recent_transactions = Transaction.query.order_by(Transaction.borrow_date.desc()).limit(5).all()
	
	# Today's attendance
	today_attendance = Attendance.query.filter_by(date=today).count()
	
	# Popular books (most borrowed)
	popular_books = db.session.query(
		Book,
		func.count(Transaction.trans_id).label('borrow_count')
	).join(Transaction).group_by(Book.book_id).order_by(
		func.count(Transaction.trans_id).desc()
	).limit(10).all()
	
	# Format popular books for template
	popular_books_list = [
		{
			'book_id': book.book_id,
			'title': book.title,
			'author': book.author,
			'borrow_count': count
		}
		for book, count in popular_books
	]
	
	# Create stats dictionary for template with ALL required fields
	stats = {
		'total_students': total_students,
		'total_books': total_books,
		'active_borrowings': active_borrowings,
		'overdue_books': overdue_books,
		'available_books': available_books,
		'today_attendance': today_attendance
	}
	
	return render_template('dashboard.html',
						   stats=stats,
						   total_students=total_students,
						   total_books=total_books,
						   active_borrows=active_borrowings,
						   today_attendance=today_attendance,
						   recent_students=recent_students,
						   recent_transactions=recent_transactions,
						   popular_books=popular_books_list,
						   current_date=datetime.now())
