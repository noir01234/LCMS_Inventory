from flask_socketio import emit, join_room, leave_room
from flask_login import current_user
from app import socketio
from app.models.student_model import Student
from app.models.book_model import Book
from app.models.transaction_model import Transaction
from app.models.attendance_session_model import AttendanceSession
from app.models.inventory_user_model import InventoryUser

@socketio.on('connect')
def on_connect():
    """Handle client connection"""
    if current_user.is_authenticated:
        join_room('students_room')
        join_room('books_room')
        join_room('transactions_room')
        join_room('attendance_room')
        join_room('staff_room')
        join_room('quiz_room')
        
        # Join inventory room if user is InventoryUser
        if isinstance(current_user._get_current_object(), InventoryUser):
            join_room('inventory_room')
            print(f"Inventory User {current_user.username} connected to inventory room")
        
        print(f"User {current_user.username} connected to students, books, transactions, attendance, staff, and quiz rooms")
    else:
        print("Unauthenticated user attempted to connect")

@socketio.on('disconnect')
def on_disconnect():
    """Handle client disconnection"""
    if current_user.is_authenticated:
        leave_room('students_room')
        leave_room('books_room')
        leave_room('transactions_room')
        leave_room('attendance_room')
        leave_room('staff_room')
        leave_room('quiz_room')
        leave_room('inventory_room')
        print(f"User {current_user.username} disconnected from students, books, transactions, attendance, staff, and inventory rooms")

@socketio.on('join_students')
def on_join_students():
    """Join the students room for real-time updates"""
    if current_user.is_authenticated:
        join_room('students_room')
        emit('joined_students', {'status': 'success'})

@socketio.on('leave_students')
def on_leave_students():
    """Leave the students room"""
    if current_user.is_authenticated:
        leave_room('students_room')
        emit('left_students', {'status': 'success'})

@socketio.on('join_books')
def on_join_books():
    """Join the books room for real-time updates"""
    if current_user.is_authenticated:
        join_room('books_room')
        emit('joined_books', {'status': 'success'})

@socketio.on('leave_books')
def on_leave_books():
    """Leave the books room"""
    if current_user.is_authenticated:
        leave_room('books_room')
        emit('left_books', {'status': 'success'})

@socketio.on('join_transactions')
def on_join_transactions():
    """Join the transactions room for real-time updates"""
    if current_user.is_authenticated:
        join_room('transactions_room')
        emit('joined_transactions', {'status': 'success'})

@socketio.on('leave_transactions')
def on_leave_transactions():
    """Leave the transactions room"""
    if current_user.is_authenticated:
        leave_room('transactions_room')
        emit('left_transactions', {'status': 'success'})

@socketio.on('join_attendance')
def on_join_attendance():
    """Join the attendance room for real-time updates"""
    if current_user.is_authenticated:
        join_room('attendance_room')
        emit('joined_attendance', {'status': 'success'})

@socketio.on('leave_attendance')
def on_leave_attendance():
    """Leave the attendance room"""
    if current_user.is_authenticated:
        leave_room('attendance_room')
        emit('left_attendance', {'status': 'success'})

@socketio.on('join_staff')
def on_join_staff():
    """Join the staff room for real-time updates"""
    if current_user.is_authenticated:
        join_room('staff_room')
        emit('joined_staff', {'status': 'success'})

@socketio.on('leave_staff')
def on_leave_staff():
    """Leave the staff room"""
    if current_user.is_authenticated:
        leave_room('staff_room')
        emit('left_staff', {'status': 'success'})

def broadcast_attendance_timed_in(att):
    from app.models.attendance_model import Attendance
    # Build payload
    payload = {
        'id': att.id,
        'student_id': att.student_id,
        'student_name': att.student.name if getattr(att, 'student', None) else att.student_id,
        'session_id': att.session_id,
        'date': att.date.isoformat(),
        'time_in': att.time_in.strftime('%H:%M')
    }
    socketio.emit('attendance_timed_in', payload, room='attendance_room')

def broadcast_student_added(student):
    """Broadcast when a new student is added"""
    student_data = {
        'student_id': student.student_id,
        'name': student.name,
        'first_name': student.first_name,
        'last_name': student.last_name,
        'course': student.course,
        'department': student.department,
        'contact_no': student.contact_no or '',
        'created_at': student.created_at.strftime('%B %d, %Y'),
        'is_active': student.is_active,
        'is_staff': getattr(student, 'is_staff', False),
        'active_borrowings': student.active_borrowings,
        'total_borrowings': student.total_borrowings
    }
    
    socketio.emit('student_added', student_data, room='students_room')

def broadcast_student_updated(student):
    """Broadcast when a student is updated"""
    student_data = {
        'student_id': student.student_id,
        'name': student.name,
        'first_name': student.first_name,
        'last_name': student.last_name,
        'course': student.course,
        'department': student.department,
        'contact_no': student.contact_no or '',
        'created_at': student.created_at.strftime('%B %d, %Y'),
        'is_active': student.is_active,
        'is_staff': getattr(student, 'is_staff', False),
        'active_borrowings': student.active_borrowings,
        'total_borrowings': student.total_borrowings
    }
    
    socketio.emit('student_updated', student_data, room='students_room')

def broadcast_student_deleted(student_id):
    """Broadcast when a student is deleted"""
    socketio.emit('student_deleted', {'student_id': student_id}, room='students_room')


def _book_payload(book: Book):
    return {
        'book_id': book.book_id,
        'call_number': book.call_number or '',
        'title': book.title,
        'author': book.author,
        'edition': book.edition or '',
        'volume': book.volume or '',
        'pages': book.pages or '',
        'price': float(book.price) if book.price else '',
        'published_year': book.published_year or '',
        'copyright_year': book.copyright_year or '',
        'isbn': book.isbn or '',
        'category_id': book.category_id,
        'category_name': book.category.name if getattr(book, 'category', None) else '',
        'quantity': book.quantity,
        'available_copies': book.available_copies,
        'date_received': book.date_received.strftime('%Y-%m-%d') if book.date_received else ''
    }

def broadcast_book_added(book: Book):
    """Broadcast when a new book is added"""
    socketio.emit('book_added', _book_payload(book), room='books_room')

def broadcast_book_updated(book: Book):
    """Broadcast when a book is updated"""
    socketio.emit('book_updated', _book_payload(book), room='books_room')

def broadcast_book_deleted(book_id: str):
    """Broadcast when a book is deleted"""
    socketio.emit('book_deleted', {'book_id': book_id}, room='books_room')


def _transaction_payload(t: Transaction):
    return {
        'trans_id': t.trans_id,
        'student_id': t.student_id,
        'student_name': t.student.name if getattr(t, 'student', None) else '',
        'book_id': t.book_id,
        'book_title': t.book.title if getattr(t, 'book', None) else '',
        'book_author': t.book.author if getattr(t, 'book', None) else '',
        'staff_id': t.staff_id,
        'staff_name': t.staff.name if getattr(t, 'staff', None) else '',
        'borrow_date': t.borrow_date.strftime('%Y-%m-%d %H:%M'),
        'due_date': t.due_date.strftime('%Y-%m-%d'),
        'return_date': t.return_date.strftime('%Y-%m-%d %H:%M') if t.return_date else None,
        'fine': float(t.fine or 0),
        'status': t.status,
        'school_year': t.school_year or '',
        'semester': t.semester or ''
    }

def broadcast_transaction_added(t: Transaction):
    socketio.emit('transaction_added', _transaction_payload(t), room='transactions_room')

def broadcast_transaction_returned(t: Transaction):
    socketio.emit('transaction_returned', _transaction_payload(t), room='transactions_room')

def broadcast_transaction_extended(t: Transaction):
    socketio.emit('transaction_extended', _transaction_payload(t), room='transactions_room')


def _session_payload(s: AttendanceSession):
    return {
        'id': s.id,
        'title': s.title,
        'date': s.date.isoformat(),
        'display_title': s.display_title(),
        'school_year': s.school_year or '',
        'semester': s.semester or ''
    }

def broadcast_session_added(s: AttendanceSession):
    socketio.emit('attendance_session_added', _session_payload(s), room='attendance_room')

def broadcast_session_updated(s: AttendanceSession):
    socketio.emit('attendance_session_updated', _session_payload(s), room='attendance_room')

def broadcast_session_deleted(session_id: int):
    socketio.emit('attendance_session_deleted', {'id': session_id}, room='attendance_room')


def _staff_payload(staff):
    from app.models.staff_model import Staff
    return {
        'staff_id': staff.staff_id,
        'student_id': staff.student_id,
        'name': staff.name,
        'position': staff.position,
        'email': staff.email,
        'created_at': staff.created_at.strftime('%B %d, %Y') if staff.created_at else '',
    }

def broadcast_staff_added(staff):
    """Broadcast when a new staff member is added"""
    socketio.emit('staff_added', _staff_payload(staff), room='staff_room')

def broadcast_staff_updated(staff):
    """Broadcast when a staff member is updated"""
    socketio.emit('staff_updated', _staff_payload(staff), room='staff_room')

def broadcast_staff_deleted(staff_id: int):
    """Broadcast when a staff member is deleted"""
    socketio.emit('staff_deleted', {'staff_id': staff_id}, room='staff_room')