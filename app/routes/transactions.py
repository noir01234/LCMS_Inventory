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
from app.utils.semester_utils import get_current_semester, get_current_school_year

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
    """Main circulation desk interface"""
    from app.utils_legacy import get_semester_choices, generate_school_year_choices
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '', type=str)
    search = request.args.get('search', '', type=str)
    show_archived = request.args.get('show_archived', 'false', type=str) == 'true'
    school_year = request.args.get('school_year', '', type=str)
    semester = request.args.get('semester', '', type=str)
    
    query = Transaction.query
    
    # Filter by archive status
    if show_archived:
        query = query.filter_by(is_archived=True)
    else:
        query = query.filter_by(is_archived=False)
    
    if status == 'active':
        query = query.filter_by(return_date=None)
    elif status == 'returned':
        query = query.filter(Transaction.return_date.isnot(None))
    elif status == 'overdue':
        query = query.filter(
            Transaction.return_date.is_(None),
            Transaction.due_date < datetime.utcnow()
        )
    
    # Filter by school year
    if school_year:
        query = query.filter_by(school_year=school_year)
    
    # Filter by semester
    if semester:
        query = query.filter_by(semester=semester)
    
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
    
    # Calculate stats for dashboard
    active_count = Transaction.query.filter_by(return_date=None, is_archived=False).count()
    overdue_count = Transaction.query.filter(
        Transaction.return_date.is_(None),
        Transaction.due_date < datetime.utcnow(),
        Transaction.is_archived == False
    ).count()
    
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_count = Transaction.query.filter(
        Transaction.return_date >= today_start
    ).count()
    
    total_count = Transaction.query.filter_by(is_archived=False).count()
    
    # Get current school year and semester for defaults
    current_semester = get_current_semester()
    current_school_year = get_current_school_year()
    
    # Get staff_id for current user
    current_staff_id = None
    staff_list = Staff.query.all()
    # Don't auto-match for admin users - they'll get System Administrator
    # Only match if current_user is actually a Staff member
    if not hasattr(current_user, 'role'):
        # Regular staff user - match by name
        for staff in staff_list:
            if staff.name == current_user.name:
                current_staff_id = staff.staff_id
                break

    return render_template('transactions/list_redesign.html', 
                         transactions=transactions,
                         status=status,
                         search=search,
                         show_archived=show_archived,
                         school_year=school_year,
                         semester=semester,
                         active_count=active_count,
                         overdue_count=overdue_count,
                         today_count=today_count,
                         total_count=total_count,
                         school_year_choices=generate_school_year_choices(),
                         semester_choices=get_semester_choices(),
                         current_school_year=current_school_year,
                         current_semester=current_semester,
                         current_staff_id=current_staff_id)
@login_required
def list_transactions_redesign():
    """Preview route for the redesigned circulation system"""
    from app.utils_legacy import get_semester_choices, generate_school_year_choices
    
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '', type=str)
    search = request.args.get('search', '', type=str)
    show_archived = request.args.get('show_archived', 'false', type=str) == 'true'
    school_year = request.args.get('school_year', '', type=str)
    semester = request.args.get('semester', '', type=str)
    
    query = Transaction.query
    
    # Filter by archive status
    if show_archived:
        query = query.filter_by(is_archived=True)
    else:
        query = query.filter_by(is_archived=False)
    
    if status == 'active':
        query = query.filter_by(return_date=None)
    elif status == 'returned':
        query = query.filter(Transaction.return_date.isnot(None))
    elif status == 'overdue':
        query = query.filter(
            Transaction.return_date.is_(None),
            Transaction.due_date < datetime.utcnow()
        )
    
    # Filter by school year
    if school_year:
        query = query.filter_by(school_year=school_year)
    
    # Filter by semester
    if semester:
        query = query.filter_by(semester=semester)
    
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
    
    # Calculate stats for dashboard
    active_count = Transaction.query.filter_by(return_date=None, is_archived=False).count()
    overdue_count = Transaction.query.filter(
        Transaction.return_date.is_(None),
        Transaction.due_date < datetime.utcnow(),
        Transaction.is_archived == False
    ).count()
    
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_count = Transaction.query.filter(
        Transaction.return_date >= today_start
    ).count()
    
    total_count = Transaction.query.filter_by(is_archived=False).count()
    
    # Get current school year and semester for defaults
    current_semester = get_current_semester()
    current_school_year = get_current_school_year()

    return render_template('transactions/list_redesign.html', 
                         transactions=transactions,
                         status=status,
                         search=search,
                         show_archived=show_archived,
                         school_year=school_year,
                         semester=semester,
                         active_count=active_count,
                         overdue_count=overdue_count,
                         today_count=today_count,
                         total_count=total_count,
                         school_year_choices=generate_school_year_choices(),
                         semester_choices=get_semester_choices(),
                         current_school_year=current_school_year,
                         current_semester=current_semester)

@transactions_bp.route('/borrow', methods=['GET', 'POST'])
@login_required
def borrow_book():
    from app.utils_legacy import get_semester_choices, generate_school_year_choices
    
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        book_id = request.form.get('book_id')
        due_days = request.form.get('due_days', 14, type=int)
        notes = request.form.get('notes')
        staff_id_override = request.form.get('staff_id', type=int)
        school_year = (request.form.get('school_year') or '').strip()
        semester = (request.form.get('semester') or '').strip()
        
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

        # Get current school year and semester if not provided
        if not school_year or not semester:
            semester = get_current_semester()
            school_year = get_current_school_year()
        
        transaction = Transaction(
            student_id=student_id,
            book_id=book_id,
            staff_id=resolved_staff_id,
            due_date=due_date,
            notes=notes,
            school_year=school_year,
            semester=semester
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
    
    # GET method - pass choices for form
    current_semester = get_current_semester()
    current_school_year = get_current_school_year()
    return render_template('transactions/borrow.html',
                         school_year_choices=generate_school_year_choices(),
                         semester_choices=get_semester_choices(),
                         current_school_year=current_school_year,
                         current_semester=current_semester)


@transactions_bp.route('/scan', methods=['GET', 'POST'])
@login_required
def scan_borrow():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        book_ids_raw = request.form.get('book_ids', '')  # comma-separated book IDs
        due_days = request.form.get('due_days', 14, type=int)
        staff_id = request.form.get('staff_id', type=int)
        admin_id = request.form.get('admin_id', type=int)
        notes = request.form.get('notes') or ''
        school_year = (request.form.get('school_year') or '').strip()
        semester = (request.form.get('semester') or '').strip()

        # Parse book IDs (accession numbers)
        book_ids = [b.strip() for b in book_ids_raw.replace('\n', ',').split(',') if b.strip()]

        if not student_id or not book_ids:
            return jsonify({'success': False, 'message': 'Student ID and at least one Accession Number are required.'}), 400

        student = Student.query.get(student_id)
        if not student or not student.is_active:
            return jsonify({'success': False, 'message': 'Invalid or inactive student.'}), 400

        # If no staff_id provided, try to get first staff or use a default
        if not staff_id:
            # Try to find any staff member
            staff = Staff.query.first()
            if staff:
                staff_id = staff.staff_id
            else:
                # Create a default system staff if none exists
                # First, need to create a dummy student record for the staff
                dummy_student = Student.query.filter_by(student_id='ADMIN001').first()
                if not dummy_student:
                    dummy_student = Student(
                        student_id='ADMIN001',
                        name='System Administrator',
                        course='N/A',
                        email='admin@library.edu',
                        is_active=True
                    )
                    db.session.add(dummy_student)
                    db.session.flush()
                
                # Now create the staff record
                default_staff = Staff.query.filter_by(name='System Administrator').first()
                if not default_staff:
                    default_staff = Staff(
                        student_id='ADMIN001',
                        name='System Administrator',
                        position='Administrator',
                        email='admin@library.edu'
                    )
                    db.session.add(default_staff)
                    db.session.commit()
                staff_id = default_staff.staff_id
        
        staff = Staff.query.get(staff_id)
        if not staff:
            return jsonify({'success': False, 'message': 'Unable to find staff record.'}), 400

        # Append admin info to notes if provided
        if admin_id:
            admin = Admin.query.get(admin_id)
            if admin:
                notes = (notes + f"\nAdmin in-charge: {admin.name}").strip()

        created = []
        errors = []
        for accession_no in book_ids:
            # Look up book by accession number (book_id is the accession number)
            book = Book.query.get(accession_no)
            
            if not book or not book.is_active:
                errors.append({'accession_no': accession_no, 'error': 'Invalid or inactive book'})
                continue
            if not book.is_available:
                errors.append({'accession_no': accession_no, 'error': 'Book not available'})
                continue
            existing = Transaction.query.filter_by(student_id=student_id, book_id=book.book_id, return_date=None).first()
            if existing:
                errors.append({'accession_no': accession_no, 'error': 'Already borrowed by student'})
                continue
            # Create transaction for this book
            due_date = add_business_days(datetime.now(), due_days)
            # Get current school year and semester if not provided
            sy = school_year or get_current_school_year()
            sem = semester or get_current_semester()
            # Store the actual logged-in user's name
            processed_by_name = current_user.name if hasattr(current_user, 'name') else 'System Administrator'
            t = Transaction(student_id=student_id, book_id=book.book_id, staff_id=staff.staff_id, due_date=due_date, notes=notes, school_year=sy, semester=sem, processed_by=processed_by_name)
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

    # GET: render list view
    staff_list = Staff.query.order_by(Staff.name.asc()).all()
    admin_list = Admin.query.order_by(Admin.name.asc()).all()
    
    # Find staff_id for current user - leave None for admin users
    # They will be auto-assigned "System Administrator" staff in scan_borrow
    current_staff_id = None
    
    return render_template('transactions/list.html', 
                         staff_list=staff_list, 
                         admin_list=admin_list,
                         current_staff_id=current_staff_id)

@transactions_bp.route('/return/<int:trans_id>', methods=['POST'])
@login_required
def return_book(trans_id):
    transaction = Transaction.query.get_or_404(trans_id)
    
    if transaction.is_returned:
        return jsonify({'success': False, 'message': 'Book already returned'})
    
    # Set return date to current local time
    transaction.return_date = datetime.now()
    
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
    try:
        from sqlalchemy import or_
        search = request.args.get('q', '')
        students = Student.query.filter_by(is_active=True)
        
        if search:
            students = students.filter(
                or_(
                    Student.name.like(f'%{search}%'),
                    Student.student_id.like(f'%{search}%')
                )
            )
        
        students = students.limit(10).all()
        
        return jsonify([{
            'id': s.student_id,
            'text': f"{s.student_id} - {s.name} ({s.course})"
        } for s in students])
    except Exception as e:
        print(f"Error in api_students: {e}")
        return jsonify({'error': str(e)}), 500

@transactions_bp.route('/api/books')
@login_required
def api_books():
    try:
        from sqlalchemy import or_
        search = request.args.get('q', '')
        books = Book.query.filter_by(is_active=True).filter(Book.available_copies > 0)
        
        if search:
            books = books.filter(
                or_(
                    Book.title.like(f'%{search}%'),
                    Book.author.like(f'%{search}%'),
                    Book.book_id.like(f'%{search}%')
                )
            )
        
        books = books.limit(10).all()
        
        return jsonify([{
            'id': b.book_id,
            'text': f"{b.book_id} - {b.title} by {b.author} (Available: {b.available_copies})"
        } for b in books])
    except Exception as e:
        print(f"Error in api_books: {e}")
        return jsonify({'error': str(e)}), 500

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

@transactions_bp.route('/archive_all', methods=['POST'])
@login_required
def archive_all():
    """Archive all returned transactions"""
    try:
        # Only archive returned transactions that aren't already archived
        returned_transactions = Transaction.query.filter(
            Transaction.return_date.isnot(None),
            Transaction.is_archived == False
        ).all()
        
        count = len(returned_transactions)
        
        if count == 0:
            return jsonify({
                'success': False,
                'message': 'No returned transactions to archive'
            }), 400
        
        # Mark all as archived
        for trans in returned_transactions:
            trans.is_archived = True
            trans.archived_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully archived {count} returned transaction(s)'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@transactions_bp.route('/<int:trans_id>/archive', methods=['POST'])
@login_required
def archive_transaction(trans_id):
    """Archive a single transaction"""
    try:
        transaction = Transaction.query.get_or_404(trans_id)
        
        if transaction.is_archived:
            return jsonify({
                'success': False,
                'message': 'Transaction is already archived'
            }), 400
        
        if not transaction.is_returned:
            return jsonify({
                'success': False,
                'message': 'Can only archive returned transactions'
            }), 400
        
        transaction.is_archived = True
        transaction.archived_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Transaction archived successfully'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@transactions_bp.route('/<int:trans_id>/unarchive', methods=['POST'])
@login_required
def unarchive_transaction(trans_id):
    """Unarchive a single transaction"""
    try:
        transaction = Transaction.query.get_or_404(trans_id)
        
        if not transaction.is_archived:
            return jsonify({
                'success': False,
                'message': 'Transaction is not archived'
            }), 400
        
        transaction.is_archived = False
        transaction.archived_at = None
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Transaction unarchived successfully'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
