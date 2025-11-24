from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.transaction_model import Transaction
from app.models.book_model import Book, Category
from app.models.student_model import Student
from app.models.staff_model import Staff
from app.models.attendance_model import Attendance
from app.models.attendance_session_model import AttendanceSession
from app import db
from datetime import datetime, timedelta
from sqlalchemy import func

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/')
@login_required
def dashboard():
    from app.utils_legacy import get_semester_choices, generate_school_year_choices, get_current_school_year_semester
    
    # Get filter parameters
    month_str = request.args.get('month')
    selected_school_year = request.args.get('school_year', '').strip()
    selected_semester = request.args.get('semester', '').strip()
    now = datetime.utcnow()
    
    try:
        if month_str:
            start_month = datetime.strptime(month_str, '%Y-%m')
        else:
            start_month = datetime(year=now.year, month=now.month, day=1)
    except ValueError:
        start_month = datetime(year=now.year, month=now.month, day=1)
    
    # Calculate month range
    if start_month.month == 12:
        next_month = datetime(year=start_month.year + 1, month=1, day=1)
    else:
        next_month = datetime(year=start_month.year, month=start_month.month + 1, day=1)
    
    start_date = start_month.date()
    end_date = (next_month - timedelta(days=1)).date()
    end_datetime = datetime.combine(end_date, datetime.max.time())
    
    # Base query with date filter
    borrowed_query = db.session.query(func.count(Transaction.trans_id)).filter(
        Transaction.borrow_date >= start_month,
        Transaction.borrow_date <= end_datetime
    )
    # Apply school year/semester filters if provided
    if selected_school_year:
        borrowed_query = borrowed_query.filter(Transaction.school_year == selected_school_year)
    if selected_semester:
        borrowed_query = borrowed_query.filter(Transaction.semester == selected_semester)
    
    # === BOOKS BORROWED THIS MONTH ===
    total_borrowed = borrowed_query.scalar() or 0
    
    # === BOOKS RETURNED THIS MONTH ===
    returned_query = db.session.query(func.count(Transaction.trans_id)).filter(
        Transaction.return_date >= start_month,
        Transaction.return_date <= end_datetime,
        Transaction.return_date.isnot(None)
    )
    if selected_school_year:
        returned_query = returned_query.filter(Transaction.school_year == selected_school_year)
    if selected_semester:
        returned_query = returned_query.filter(Transaction.semester == selected_semester)
    
    total_returned = returned_query.scalar() or 0
    
    # === CURRENTLY OVERDUE BOOKS ===
    overdue_query = db.session.query(func.count(Transaction.trans_id)).filter(
        Transaction.return_date.is_(None),
        Transaction.due_date < now
    )
    if selected_school_year:
        overdue_query = overdue_query.filter(Transaction.school_year == selected_school_year)
    if selected_semester:
        overdue_query = overdue_query.filter(Transaction.semester == selected_semester)
    
    overdue_books = overdue_query.scalar() or 0
    
    # === TOTAL ACTIVE STUDENTS ===
    total_students = db.session.query(func.count(Student.student_id)).filter(
        Student.is_active == True
    ).scalar() or 0
    
    # === TOTAL BOOKS IN LIBRARY ===
    total_books = db.session.query(func.count(Book.book_id)).scalar() or 0
    
    # === AVAILABLE BOOKS (books with available_copies > 0) ===
    available_books = db.session.query(func.count(Book.book_id)).filter(
        Book.available_copies > 0
    ).scalar() or 0
    
    # === TOP 5 MOST BORROWED BOOKS THIS MONTH ===
    top_books_query = db.session.query(
        Book.title,
        Book.author,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction, Transaction.book_id == Book.book_id).filter(
        Transaction.borrow_date >= start_month,
        Transaction.borrow_date <= end_datetime
    )
    if selected_school_year:
        top_books_query = top_books_query.filter(Transaction.school_year == selected_school_year)
    if selected_semester:
        top_books_query = top_books_query.filter(Transaction.semester == selected_semester)
    
    top_books = top_books_query.group_by(Book.book_id, Book.title, Book.author).order_by(
        func.count(Transaction.trans_id).desc()
    ).limit(5).all()
    
    # === TOP 5 MOST ACTIVE STUDENTS THIS MONTH ===
    top_students_query = db.session.query(
        Student.student_id,
        Student.name,
        Student.course,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction, Transaction.student_id == Student.student_id).filter(
        Transaction.borrow_date >= start_month,
        Transaction.borrow_date <= end_datetime
    )
    if selected_school_year:
        top_students_query = top_students_query.filter(Transaction.school_year == selected_school_year)
    if selected_semester:
        top_students_query = top_students_query.filter(Transaction.semester == selected_semester)
    
    top_students = top_students_query.group_by(Student.student_id, Student.name, Student.course).order_by(
        func.count(Transaction.trans_id).desc()
    ).limit(5).all()
    
    # === ATTENDANCE STATS THIS MONTH ===
    total_visits_query = db.session.query(func.count(Attendance.id)).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    )
    if selected_school_year:
        total_visits_query = total_visits_query.filter(Attendance.school_year == selected_school_year)
    if selected_semester:
        total_visits_query = total_visits_query.filter(Attendance.semester == selected_semester)
    
    total_visits = total_visits_query.scalar() or 0
    
    unique_visitors_query = db.session.query(func.count(func.distinct(Attendance.student_id))).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    )
    if selected_school_year:
        unique_visitors_query = unique_visitors_query.filter(Attendance.school_year == selected_school_year)
    if selected_semester:
        unique_visitors_query = unique_visitors_query.filter(Attendance.semester == selected_semester)
    
    unique_visitors = unique_visitors_query.scalar() or 0
    
    # === TOP 5 STUDENTS BY ATTENDANCE THIS MONTH ===
    top_attendance_query = db.session.query(
        Student.student_id,
        Student.name,
        Student.course,
        func.count(Attendance.id).label('visit_count')
    ).join(Attendance, Attendance.student_id == Student.student_id).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    )
    if selected_school_year:
        top_attendance_query = top_attendance_query.filter(Attendance.school_year == selected_school_year)
    if selected_semester:
        top_attendance_query = top_attendance_query.filter(Attendance.semester == selected_semester)
    
    top_attendance = top_attendance_query.group_by(Student.student_id, Student.name, Student.course).order_by(
        func.count(Attendance.id).desc()
    ).limit(5).all()
    
    # === ATTENDANCE PERCENTAGE (EXCLUDE STAFF AND ADMINS) ===
    from app.models.staff_model import Staff
    
    # Get total number of active students (exclude staff)
    # We need to LEFT JOIN with Staff table and filter out students who have a staff record
    total_active_students = db.session.query(func.count(Student.student_id))\
        .outerjoin(Staff, Staff.student_id == Student.student_id)\
        .filter(
            Student.is_active == True,
            Staff.student_id == None  # No staff record = not a staff member
        ).scalar() or 0
    
    # Get number of attendance sessions this month
    total_sessions_query = db.session.query(func.count(AttendanceSession.id)).filter(
        AttendanceSession.date >= start_date,
        AttendanceSession.date <= end_date
    )
    if selected_school_year:
        total_sessions_query = total_sessions_query.filter(AttendanceSession.school_year == selected_school_year)
    if selected_semester:
        total_sessions_query = total_sessions_query.filter(AttendanceSession.semester == selected_semester)
    
    total_sessions = total_sessions_query.scalar() or 0
    
    # Calculate expected attendance (total students × total sessions)
    expected_attendance = total_active_students * total_sessions
    
    # Get actual attendance count (exclude staff from attendance)
    actual_attendance_query = db.session.query(func.count(Attendance.id))\
        .join(Student, Student.student_id == Attendance.student_id)\
        .outerjoin(Staff, Staff.student_id == Student.student_id)\
        .filter(
            Attendance.date >= start_date,
            Attendance.date <= end_date,
            Staff.student_id == None  # No staff record = not a staff member
        )
    if selected_school_year:
        actual_attendance_query = actual_attendance_query.filter(Attendance.school_year == selected_school_year)
    if selected_semester:
        actual_attendance_query = actual_attendance_query.filter(Attendance.semester == selected_semester)
    
    actual_attendance = actual_attendance_query.scalar() or 0
    
    # Calculate attendance percentage
    if expected_attendance > 0:
        attendance_percentage = round((actual_attendance / expected_attendance) * 100, 1)
    else:
        attendance_percentage = 0
    
    return render_template('reports/dashboard.html',
                         month_str=start_month.strftime('%Y-%m'),
                         month_display=start_month.strftime('%B %Y'),
                         start_date=start_date,
                         end_date=end_date,
                         total_borrowed=total_borrowed,
                         total_returned=total_returned,
                         overdue_books=overdue_books,
                         total_students=total_students,
                         total_books=total_books,
                         available_books=available_books,
                         top_books=top_books,
                         top_students=top_students,
                         top_attendance=top_attendance,
                         total_visits=total_visits,
                         unique_visitors=unique_visitors,
                         attendance_percentage=attendance_percentage,
                         expected_attendance=expected_attendance,
                         actual_attendance=actual_attendance,
                         total_sessions=total_sessions,
                         school_year_choices=generate_school_year_choices(),
                         semester_choices=get_semester_choices(),
                         selected_school_year=selected_school_year,
                         selected_semester=selected_semester)


@reports_bp.route('/attendance')
@login_required
def attendance_report():
    """
    Monthly attendance overview with a Top-N leaderboard of students by visits.
    Query params:
    - month: 'YYYY-MM' (defaults to current month, UTC)
    - top: int (defaults to 3)
    """
    # Parse month parameter
    month_str = request.args.get('month')
    top_n = request.args.get('top', 3, type=int)
    now = datetime.utcnow()
    try:
        if month_str:
            start_month = datetime.strptime(month_str, '%Y-%m')
        else:
            start_month = datetime(year=now.year, month=now.month, day=1)
    except ValueError:
        start_month = datetime(year=now.year, month=now.month, day=1)

    # Compute month range [start, end]
    if start_month.month == 12:
        next_month = datetime(year=start_month.year + 1, month=1, day=1)
    else:
        next_month = datetime(year=start_month.year, month=start_month.month + 1, day=1)
    # Attendance.date is a Date; include all days in month
    start_date = start_month.date()
    end_date = (next_month - timedelta(days=1)).date()

    # KPI cards
    total_attendance = db.session.query(func.count(Attendance.id)).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).scalar() or 0

    unique_students = db.session.query(func.count(func.distinct(Attendance.student_id))).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).scalar() or 0

    total_sessions = db.session.query(func.count(func.distinct(Attendance.session_id))).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).scalar() or 0

    # Daily attendance (for a simple sparkline/table)
    daily_counts = db.session.query(
        Attendance.date.label('date'),
        func.count(Attendance.id).label('count')
    ).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).group_by(Attendance.date).order_by(Attendance.date.asc()).all()

    # Top-N students by attendance within month
    top_students = db.session.query(
        Attendance.student_id,
        Student.name,
        Student.course,
        func.count(Attendance.id).label('visits')
    ).join(Student, Student.student_id == Attendance.student_id)
    top_students = top_students.filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).group_by(Attendance.student_id, Student.name, Student.course)
    top_students = top_students.order_by(func.count(Attendance.id).desc(), Student.name.asc()).limit(max(1, top_n)).all()

    # Sessions in the month (optional display)
    sessions = AttendanceSession.query.filter(
        AttendanceSession.date >= start_date,
        AttendanceSession.date <= end_date
    ).order_by(AttendanceSession.date.desc()).all()

    # Data shaping for template
    daily_series = [{'date': d.date.isoformat(), 'count': d.count} for d in daily_counts]
    leaderboard = [{
        'student_id': sid,
        'name': name,
        'course': course,
        'visits': visits
    } for (sid, name, course, visits) in top_students]

    # Keep month value in YYYY-MM for <input type="month">
    month_value = start_month.strftime('%Y-%m')

    return render_template('reports/attendance.html',
                           month=month_value,
                           start_date=start_date,
                           end_date=end_date,
                           top=top_n,
                           kpis={
                               'total_attendance': total_attendance,
                               'unique_students': unique_students,
                               'total_sessions': total_sessions,
                           },
                           daily_series=daily_series,
                           leaderboard=leaderboard,
                           sessions=sessions)

@reports_bp.route('/transactions')
@login_required
def transaction_report():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date:
        start_date = (datetime.utcnow() - timedelta(days=30)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = datetime.utcnow().strftime('%Y-%m-%d')
    
    start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
    end_datetime = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
    
    # Transaction statistics
    transactions = Transaction.query.filter(
        Transaction.borrow_date >= start_datetime,
        Transaction.borrow_date <= end_datetime
    ).all()
    
    total_borrowed = len(transactions)
    total_returned = len([t for t in transactions if t.is_returned])
    total_overdue = len([t for t in transactions if t.is_overdue and not t.is_returned])
    total_fines = sum(t.fine for t in transactions if t.fine)
    
    # Daily transaction counts
    daily_stats = db.session.query(
        func.date(Transaction.borrow_date).label('date'),
        func.count(Transaction.trans_id).label('count')
    ).filter(
        Transaction.borrow_date >= start_datetime,
        Transaction.borrow_date <= end_datetime
    ).group_by(func.date(Transaction.borrow_date)).all()
    
    stats = {
        'total_borrowed': total_borrowed,
        'total_returned': total_returned,
        'total_overdue': total_overdue,
        'total_fines': total_fines,
        'return_rate': (total_returned / total_borrowed * 100) if total_borrowed > 0 else 0
    }
    
    return render_template('reports/transactions.html',
                         stats=stats,
                         daily_stats=daily_stats,
                         transactions=transactions,
                         start_date=start_date,
                         end_date=end_date)

@reports_bp.route('/popular-books')
@login_required
def popular_books():
    days = request.args.get('days', 30, type=int)
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Most borrowed books
    popular_books = db.session.query(
        Book.book_id,
        Book.title,
        Book.author,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction).filter(
        Transaction.borrow_date >= start_date
    ).group_by(Book.book_id).order_by(
        func.count(Transaction.trans_id).desc()
    ).limit(20).all()
    
    # Category statistics (with category name)
    category_stats = db.session.query(
        Category.name.label('category_name'),
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Book, Category.category_id == Book.category_id)
    category_stats = category_stats.join(Transaction).filter(
        Transaction.borrow_date >= start_date
    ).group_by(Category.name).order_by(func.count(Transaction.trans_id).desc()).all()
    
    return render_template('reports/popular_books.html',
                         popular_books=popular_books,
                         category_stats=category_stats,
                         days=days)

@reports_bp.route('/overdue')
@login_required
def overdue_report():
    # Current overdue books
    overdue_transactions = Transaction.query.filter(
        Transaction.return_date.is_(None),
        Transaction.due_date < datetime.utcnow()
    ).order_by(Transaction.due_date.asc()).all()
    
    # Calculate statistics
    total_overdue = len(overdue_transactions)
    total_fine_amount = sum(t.calculate_fine() for t in overdue_transactions)
    
    # Group by student
    student_overdues = {}
    for trans in overdue_transactions:
        if trans.student_id not in student_overdues:
            student_overdues[trans.student_id] = {
                'student': trans.student,
                'books': [],
                'total_fine': 0
            }
        student_overdues[trans.student_id]['books'].append(trans)
        student_overdues[trans.student_id]['total_fine'] += trans.calculate_fine()
    
    stats = {
        'total_overdue': total_overdue,
        'total_fine_amount': total_fine_amount,
        'total_students': len(student_overdues)
    }
    
    return render_template('reports/overdue.html',
                         stats=stats,
                         overdue_transactions=overdue_transactions,
                         student_overdues=student_overdues)

@reports_bp.route('/student-activity')
@login_required
def student_activity():
    days = request.args.get('days', 30, type=int)
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Most active students (by borrow count)
    active_students = db.session.query(
        Student.student_id,
        Student.name,
        Student.course,
        Student.department,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction, Transaction.student_id == Student.student_id).filter(
        Transaction.borrow_date >= start_date
    ).group_by(Student.student_id, Student.name, Student.course, Student.department).order_by(
        func.count(Transaction.trans_id).desc(), Student.name.asc()
    ).limit(20).all()
    
    # Course-wise statistics
    course_stats = db.session.query(
        Student.course,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction, Transaction.student_id == Student.student_id).filter(
        Transaction.borrow_date >= start_date
    ).group_by(Student.course).order_by(func.count(Transaction.trans_id).desc()).all()
    
    return render_template('reports/student_activity.html',
                         active_students=active_students,
                         course_stats=course_stats,
                         days=days)

@reports_bp.route('/inventory')
@login_required
def inventory_report():
    # Book inventory statistics
    books = Book.query.filter_by(is_active=True).all()
    
    total_books = len(books)
    total_copies = sum(book.quantity for book in books)
    available_copies = sum(book.available_copies for book in books)
    borrowed_copies = total_copies - available_copies
    
    # Low stock books (less than 2 available copies)
    low_stock = [book for book in books if book.available_copies < 2]
    
    # Books never borrowed
    never_borrowed = [book for book in books if book.total_borrowed == 0]
    
    stats = {
        'total_books': total_books,
        'total_copies': total_copies,
        'available_copies': available_copies,
        'borrowed_copies': borrowed_copies,
        'utilization_rate': (borrowed_copies / total_copies * 100) if total_copies > 0 else 0
    }
    
    return render_template('reports/inventory.html',
                         stats=stats,
                         low_stock=low_stock,
                         never_borrowed=never_borrowed)

@reports_bp.route('/borrowing-activity')
@login_required
def borrowing_activity():
    """
    Monthly borrowing activity report.
    Query params:
    - month: 'YYYY-MM' (defaults to current month, UTC)
    - top: int (leaderboard size; defaults to 5)
    """
    month_str = request.args.get('month')
    top_n = request.args.get('top', 5, type=int)

    now = datetime.utcnow()
    try:
        if month_str:
            start_month = datetime.strptime(month_str, '%Y-%m')
        else:
            start_month = datetime(year=now.year, month=now.month, day=1)
    except ValueError:
        start_month = datetime(year=now.year, month=now.month, day=1)

    # Compute month [start, end]
    if start_month.month == 12:
        next_month = datetime(year=start_month.year + 1, month=1, day=1)
    else:
        next_month = datetime(year=start_month.year, month=start_month.month + 1, day=1)

    start_dt = start_month.replace(hour=0, minute=0, second=0, microsecond=0)
    end_dt = next_month - timedelta(seconds=1)

    # Fetch transactions in month
    tx_q = Transaction.query.filter(
        Transaction.borrow_date >= start_dt,
        Transaction.borrow_date <= end_dt
    )
    transactions = tx_q.order_by(Transaction.borrow_date.desc()).all()

    # KPIs
    total_borrowed = len(transactions)
    total_returned = sum(1 for t in transactions if t.is_returned)
    total_overdue = sum(1 for t in transactions if t.is_overdue and not t.is_returned)
    total_fines = sum((t.fine or 0) for t in transactions)
    stats = {
        'total_borrowed': total_borrowed,
        'total_returned': total_returned,
        'total_overdue': total_overdue,
        'total_fines': total_fines,
        'return_rate': (total_returned / total_borrowed * 100) if total_borrowed > 0 else 0
    }

    # Daily series
    daily_counts = db.session.query(
        func.date(Transaction.borrow_date).label('date'),
        func.count(Transaction.trans_id).label('count')
    ).filter(
        Transaction.borrow_date >= start_dt,
        Transaction.borrow_date <= end_dt
    ).group_by(func.date(Transaction.borrow_date)).order_by(func.date(Transaction.borrow_date).asc()).all()
    daily_series = [{'date': d.date.isoformat(), 'count': d.count} for d in daily_counts]

    # Leaderboards (students, books, staff)
    top_students = db.session.query(
        Student.student_id,
        Student.name,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction, Transaction.student_id == Student.student_id).filter(
        Transaction.borrow_date >= start_dt,
        Transaction.borrow_date <= end_dt
    ).group_by(Student.student_id, Student.name).order_by(
        func.count(Transaction.trans_id).desc(), Student.name.asc()
    ).limit(max(1, top_n)).all()

    top_books = db.session.query(
        Book.book_id,
        Book.title,
        Book.author,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction, Transaction.book_id == Book.book_id).filter(
        Transaction.borrow_date >= start_dt,
        Transaction.borrow_date <= end_dt
    ).group_by(Book.book_id, Book.title, Book.author).order_by(
        func.count(Transaction.trans_id).desc(), Book.title.asc()
    ).limit(max(1, top_n)).all()

    top_staff = db.session.query(
        Staff.staff_id,
        Staff.name,
        func.count(Transaction.trans_id).label('borrow_count')
    ).join(Transaction, Transaction.staff_id == Staff.staff_id).filter(
        Transaction.borrow_date >= start_dt,
        Transaction.borrow_date <= end_dt
    ).group_by(Staff.staff_id, Staff.name).order_by(
        func.count(Transaction.trans_id).desc(), Staff.name.asc()
    ).limit(max(1, top_n)).all()

    # Month value for <input type="month">
    month_value = start_month.strftime('%Y-%m')

    return render_template('reports/borrowing_activity.html',
                           month=month_value,
                           start_date=start_dt.date(),
                           end_date=end_dt.date(),
                           top=top_n,
                           stats=stats,
                           daily_series=daily_series,
                           top_students=top_students,
                           top_books=top_books,
                           top_staff=top_staff,
                           transactions=transactions)
