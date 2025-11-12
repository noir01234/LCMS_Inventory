from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.transaction_model import Transaction
from app.models.book_model import Book
from app.models.student_model import Student
from app.models.staff_model import Staff, Admin
from app import db
from app.socket_events import (
    broadcast_transaction_added,
    broadcast_transaction_returned,
    broadcast_transaction_extended,
    broadcast_book_updated,
)
from datetime import datetime, timedelta

transactions_bp = Blueprint('transactions', __name__)


def add_business_days(start_dt: datetime, days: int) -> datetime:
    """Add business days (Mon-Fri) to a datetime, skipping weekends."""
    if days <= 0:
        return start_dt
    current = start_dt
    remaining = days
    while remaining > 0:
        current += timedelta(days=1)
        if current.weekday() < 5:  # 0=Mon, 6=Sun
            remaining -= 1
    return current

@transactions_bp.route('/')
@login_required
def list_transactions():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '', type=str)
    search = request.args.get('search', '', type=str)
    
    query = Transaction.query
    
    if status == 'active':
        query = query.filter_by(return_date=None)
    elif status == 'returned':
        query = query.filter(Transaction.return_date.isnot(None))
    elif status == 'overdue':
        query = query.filter(
            Transaction.return_date.is_(None),
            Transaction.due_date < datetime.utcnow()
        )
    
    if search:
        query = query.join(Student).join(Book).filter(
            (Student.name.contains(search)) |
            (Student.student_id.contains(search)) |
            (Book.title.contains(search)) |
            (Book.author.contains(search))
        )
    
    transactions = query.order_by(Transaction.borrow_date.desc()).paginate(
        page=page, per_page=10, error_out=False
    )

    # Provide staff/admin lists for the in-page Scan Borrow modal
    staff_list = Staff.query.order_by(Staff.name.asc()).all()
    admin_list = Admin.query.order_by(Admin.name.asc()).all()

    return render_template('transactions/list.html', 
                         transactions=transactions,
                         status=status,
                         search=search,
                         staff_list=staff_list,
                         admin_list=admin_list)

@transactions_bp.route('/borrow', methods=['GET', 'POST'])
@login_required
def borrow_book():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        book_id = request.form.get('book_id')
        due_days = request.form.get('due_days', 14, type=int)
        notes = request.form.get('notes')
        staff_id_override = request.form.get('staff_id', type=int)
        
        # Validation
        if not all([student_id, book_id]):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': 'Student and Book are required.'}), 400
            flash('Student and Book are required.', 'error')
            return render_template('transactions/borrow.html')
        
        student = Student.query.get(student_id)
        book = Book.query.get(book_id)
        
        if not student or not student.is_active:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': 'Invalid student selected.'}), 400
            flash('Invalid student selected.', 'error')
            return render_template('transactions/borrow.html')
        
        if not book or not book.is_active:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': 'Invalid book selected.'}), 400
            flash('Invalid book selected.', 'error')
            return render_template('transactions/borrow.html')
        
        if not book.is_available:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': 'Book is not available for borrowing.'}), 400
            flash('Book is not available for borrowing.', 'error')
            return render_template('transactions/borrow.html')
        
        # Check if student already has this book
        existing = Transaction.query.filter_by(
            student_id=student_id,
            book_id=book_id,
            return_date=None
        ).first()
        
        if existing:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': 'Student already has this book borrowed.'}), 400
            flash('Student already has this book borrowed.', 'error')
            return render_template('transactions/borrow.html')
        
        # Create transaction
        # Calculate due date excluding weekends
        due_date = add_business_days(datetime.utcnow(), due_days)
        # Determine staff in charge: prefer explicit staff_id from form; otherwise try to infer or default to first staff
        resolved_staff_id = None
        if staff_id_override:
            resolved_staff_id = staff_id_override if Staff.query.get(staff_id_override) else None
        if not resolved_staff_id:
            # Try to map current user to a staff if possible (optional; may not exist since admins authenticate)
            try:
                resolved_staff_id = getattr(current_user, 'staff_id', None)
            except Exception:
                resolved_staff_id = None
        if not resolved_staff_id:
            # Fallback: pick any active staff to satisfy FK (Last resort). Prefer stable ordering.
            fallback_staff = Staff.query.order_by(Staff.staff_id.asc()).first()
            if not fallback_staff:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': 'No staff available to assign as in-charge.'}), 400
                flash('No staff available to assign as in-charge. Please add staff first.', 'error')
                return render_template('transactions/borrow.html')
            resolved_staff_id = fallback_staff.staff_id

        transaction = Transaction(
            student_id=student_id,
            book_id=book_id,
            staff_id=resolved_staff_id,
            due_date=due_date,
            notes=notes
        )
        
        # Update book availability
        book.borrow_book()
        
        try:
            db.session.add(transaction)
            db.session.commit()
            # Broadcast events
            try:
                broadcast_transaction_added(transaction)
                broadcast_book_updated(book)
            except Exception:
                pass
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                from app.socket_events import _transaction_payload
                return jsonify({'success': True, 'transaction': _transaction_payload(transaction)})
            flash(f'Book "{book.title}" borrowed to {student.name} successfully!', 'success')
            return redirect(url_for('transactions.list_transactions'))
        except Exception as e:
            db.session.rollback()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': 'Error processing borrow transaction.'}), 500
            flash('Error processing borrow transaction. Please try again.', 'error')
    
    return render_template('transactions/borrow.html')


@transactions_bp.route('/scan', methods=['GET', 'POST'])
@login_required
def scan_borrow():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        book_ids_raw = request.form.get('book_ids', '')  # legacy: comma-separated IDs
        book_isbns_raw = request.form.get('book_isbns', '')  # new: comma-separated ISBNs
        due_days = request.form.get('due_days', 14, type=int)
        staff_id = request.form.get('staff_id', type=int)
        admin_id = request.form.get('admin_id', type=int)
        notes = request.form.get('notes') or ''

        # Determine scan mode: prefer ISBNs if provided
        book_isbns = [b.strip() for b in book_isbns_raw.replace('\n', ',').split(',') if b.strip()]
        book_ids = [b.strip() for b in book_ids_raw.replace('\n', ',').split(',') if b.strip()]
        mode = 'isbn' if book_isbns else 'id'

        if not student_id or (not book_isbns and not book_ids):
            return jsonify({'success': False, 'message': 'Student ID and at least one Book (by ISBN) are required.'}), 400

        student = Student.query.get(student_id)
        if not student or not student.is_active:
            return jsonify({'success': False, 'message': 'Invalid or inactive student.'}), 400

        staff = Staff.query.get(staff_id) if staff_id else None
        if not staff:
            return jsonify({'success': False, 'message': 'Please select a staff in-charge.'}), 400

        # Append admin info to notes if provided
        if admin_id:
            admin = Admin.query.get(admin_id)
            if admin:
                notes = (notes + f"\nAdmin in-charge: {admin.name}").strip()

        created = []
        errors = []
        tokens = book_isbns if mode == 'isbn' else book_ids
        for token in tokens:
            if mode == 'isbn':
                book = Book.query.filter_by(isbn=token).first()
            else:
                book = Book.query.get(token)
            if not book or not book.is_active:
                errors.append({'book_' + ('isbn' if mode=='isbn' else 'id'): token, 'error': 'Invalid or inactive book'})
                continue
            if not book.is_available:
                errors.append({'book_' + ('isbn' if mode=='isbn' else 'id'): token, 'error': 'Book not available'})
                continue
            existing = Transaction.query.filter_by(student_id=student_id, book_id=book.book_id, return_date=None).first()
            if existing:
                errors.append({'book_' + ('isbn' if mode=='isbn' else 'id'): token, 'error': 'Already borrowed by student'})
                continue
            # Create transaction for this book
            due_date = add_business_days(datetime.utcnow(), due_days)
            t = Transaction(student_id=student_id, book_id=book.book_id, staff_id=staff.staff_id, due_date=due_date, notes=notes)
            db.session.add(t)
            try:
                book.borrow_book()
            except Exception:
                pass
            created.append(t)

        if not created and errors:
            db.session.rollback()
            return jsonify({'success': False, 'message': 'No transactions created', 'errors': errors}), 400

        try:
            db.session.commit()
            # Broadcast for each created transaction
            try:
                for t in created:
                    broadcast_transaction_added(t)
                # Update books via one-by-one emit to keep it simple
                for bid in [c.book_id for c in created]:
                    b = Book.query.get(bid)
                    if b:
                        broadcast_book_updated(b)
            except Exception:
                pass
            from app.socket_events import _transaction_payload
            return jsonify({'success': True, 'created': [_transaction_payload(t) for t in created], 'errors': errors})
        except Exception:
            db.session.rollback()
            return jsonify({'success': False, 'message': 'Error saving transactions'}), 500

    # GET: render scanner UI with staff/admin lists
    staff_list = Staff.query.order_by(Staff.name.asc()).all()
    admin_list = Admin.query.order_by(Admin.name.asc()).all()
    return render_template('transactions/scan.html', staff_list=staff_list, admin_list=admin_list)

@transactions_bp.route('/return/<int:trans_id>', methods=['POST'])
@login_required
def return_book(trans_id):
    transaction = Transaction.query.get_or_404(trans_id)
    
    if transaction.is_returned:
        return jsonify({'success': False, 'message': 'Book already returned'})
    
    # Set return date
    transaction.return_date = datetime.utcnow()
    
    # Calculate fine if overdue
    transaction.calculate_fine()
    
    # Update book availability
    book = Book.query.get(transaction.book_id)
    book.return_book()
    
    try:
        db.session.commit()
        # Broadcast updates
        try:
            broadcast_transaction_returned(transaction)
            broadcast_book_updated(book)
        except Exception:
            pass
        message = f'Book returned successfully'
        if transaction.fine > 0:
            message += f' with fine: ₱{transaction.fine:.2f}'
        return jsonify({'success': True, 'message': message, 'fine': float(transaction.fine)})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': 'Error processing return'})

@transactions_bp.route('/extend/<int:trans_id>', methods=['POST'])
@login_required
def extend_due_date(trans_id):
    if not current_user.is_admin():
        return jsonify({'success': False, 'message': 'Access denied'})
    
    transaction = Transaction.query.get_or_404(trans_id)
    
    if transaction.is_returned:
        return jsonify({'success': False, 'message': 'Cannot extend returned book'})
    
    extend_days = request.form.get('extend_days', 7, type=int)
    # Extend due date by business days (skip weekends)
    transaction.due_date = add_business_days(transaction.due_date, extend_days)
    
    try:
        db.session.commit()
        try:
            broadcast_transaction_extended(transaction)
        except Exception:
            pass
        return jsonify({
            'success': True, 
            'message': f'Due date extended by {extend_days} days',
            'new_due_date': transaction.due_date.strftime('%Y-%m-%d')
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': 'Error extending due date'})

@transactions_bp.route('/overdue')
@login_required
def overdue_books():
    overdue_transactions = Transaction.get_overdue_transactions()
    
    # Calculate total fines
    total_fine = sum(t.calculate_fine() for t in overdue_transactions)
    
    return render_template('transactions/overdue.html', 
                         transactions=overdue_transactions,
                         total_fine=total_fine)

# API endpoints for AJAX calls
@transactions_bp.route('/api/students')
@login_required
def api_students():
    search = request.args.get('q', '')
    students = Student.query.filter_by(is_active=True)
    
    if search:
        students = students.filter(
            (Student.name.contains(search)) |
            (Student.student_id.contains(search))
        )
    
    students = students.limit(10).all()
    
    return jsonify([{
        'id': s.student_id,
        'text': f"{s.student_id} - {s.name} ({s.grade}{s.section})"
    } for s in students])

@transactions_bp.route('/api/books')
@login_required
def api_books():
    search = request.args.get('q', '')
    books = Book.query.filter_by(is_active=True).filter(Book.available_copies > 0)
    
    if search:
        books = books.filter(
            (Book.title.contains(search)) |
            (Book.author.contains(search)) |
            (Book.book_id.contains(search))
        )
    
    books = books.limit(10).all()
    
    return jsonify([{
        'id': b.book_id,
        'text': f"{b.book_id} - {b.title} by {b.author} (Available: {b.available_copies})"
    } for b in books])

@transactions_bp.route('/clear-all', methods=['POST'])
@login_required
def clear_all():
    """Admin-only route to clear all transactions and reset book availability"""
    # Check if user is admin
    if not current_user.is_admin():
        return jsonify({'success': False, 'message': 'Unauthorized: Admin access required'}), 403
    
    try:
        # Get count before deletion
        count = Transaction.query.count()
        
        # Get all unreturned transactions to update book availability
        unreturned = Transaction.query.filter_by(return_date=None).all()
        
        # Update book availability for unreturned books
        for trans in unreturned:
            book = Book.query.get(trans.book_id)
            if book:
                book.available_copies = min(book.available_copies + 1, book.quantity)
        
        # Delete all transactions
        Transaction.query.delete()
        
        # Commit changes
        db.session.commit()
        
        # Broadcast book updates
        for trans in unreturned:
            book = Book.query.get(trans.book_id)
            if book:
                broadcast_book_updated(book)
        
        return jsonify({
            'success': True, 
            'message': f'Successfully cleared {count} transaction(s) and updated book availability'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
