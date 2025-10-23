from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.student_model import Student
from app import db
from functools import wraps
from app.socket_events import broadcast_student_added, broadcast_student_updated, broadcast_student_deleted

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function

students_bp = Blueprint('students', __name__)

@students_bp.route('/')
@login_required
def list_students():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    course = request.args.get('course', '', type=str)
    status = request.args.get('status', 'active', type=str)  # Default to active students
    
    # Base query - filter by status
    if status == 'all':
        query = Student.query
    elif status == 'inactive':
        query = Student.query.filter_by(is_active=False)
    else:  # active
        query = Student.query.filter_by(is_active=True)
    
    if search:
        query = query.filter(
            (Student.name.contains(search)) |
            (Student.student_id.contains(search)) |
            (Student.contact_no.contains(search))
        )
    
    if course:
        query = query.filter_by(course=course)
    
    students = query.paginate(
        page=page, per_page=10, error_out=False
    )
    
    # Get unique courses for filter (from all students, not just active)
    courses = db.session.query(Student.course).distinct().all()
    courses = [c[0] for c in courses if c[0]]
    
    return render_template('students/list.html', 
                         students=students, 
                         courses=courses,
                         search=search,
                         selected_course=course,
                         selected_status=status)

@students_bp.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_student():
    if request.method == 'POST':
        try:
            # Get form data
            student_id = request.form.get('student_id', '').strip()
            first_name = request.form.get('first_name', '').strip()
            last_name = request.form.get('last_name', '').strip()
            course = request.form.get('course', '').strip()
            contact_no = request.form.get('contact_no', '').strip()
            
            # Combine first and last name
            full_name = f"{first_name} {last_name}".strip()
            
            # Set department based on course
            department_map = {
                'BSBA': 'Business Education Department (BED)',
                'BSCS': 'Computer Education Department (CED)', 
                'BSIT': 'Computer Education Department (CED)'
            }
            department = department_map.get(course, '')
            
            # Basic validation
            if not all([student_id, first_name, last_name, course]):
                # Check if it's an AJAX request
                if request.headers.get('Content-Type') == 'application/x-www-form-urlencoded':
                    flash('All required fields must be filled!', 'error')
                    return redirect(url_for('students.list_students'))
                return jsonify({'success': False, 'message': 'All required fields must be filled!'})
            
            if not department:
                if request.headers.get('Content-Type') == 'application/x-www-form-urlencoded':
                    flash('Invalid course selected!', 'error')
                    return redirect(url_for('students.list_students'))
                return jsonify({'success': False, 'message': 'Invalid course selected!'})
            
            # Check if student ID already exists
            existing_student = Student.query.filter_by(student_id=student_id).first()
            if existing_student:
                if request.headers.get('Content-Type') == 'application/x-www-form-urlencoded':
                    flash('Student ID already exists!', 'error')
                    return redirect(url_for('students.list_students'))
                return jsonify({'success': False, 'message': 'Student ID already exists!'})
            
            # Create new student
            student = Student(
                student_id=student_id,
                name=full_name,  # Use combined name
                course=course,
                department=department,
                contact_no=contact_no
            )
            
            db.session.add(student)
            db.session.commit()
            
            # Broadcast the new student to all connected clients
            broadcast_student_added(student)
            
            # Check if it's an AJAX request
            if 'application/json' in request.headers.get('Accept', ''):
                return jsonify({'success': True, 'message': f'Student {full_name} added successfully!'})
            else:
                flash(f'Student {full_name} added successfully!', 'success')
                return redirect(url_for('students.list_students'))
            
        except Exception as e:
            db.session.rollback()
            if 'application/json' in request.headers.get('Accept', ''):
                return jsonify({'success': False, 'message': f'Error adding student: {str(e)}'})
            else:
                flash(f'Error adding student: {str(e)}', 'error')
                return redirect(url_for('students.list_students'))
    
    return redirect(url_for('students.list_students'))

@students_bp.route('/edit/<student_id>', methods=['GET', 'POST'])
@login_required
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            first_name = request.form.get('first_name', '').strip()
            last_name = request.form.get('last_name', '').strip()
            course = request.form.get('course', '').strip()
            contact_no = request.form.get('contact_no', '').strip()
            
            # Combine first and last name
            full_name = f"{first_name} {last_name}".strip()
            
            # Set department based on course
            department_map = {
                'BSBA': 'Business Education Department (BED)',
                'BSCS': 'Computer Education Department (CED)', 
                'BSIT': 'Computer Education Department (CED)'
            }
            department = department_map.get(course, '')
            
            # Basic validation
            if not all([first_name, last_name, course]):
                return jsonify({'success': False, 'message': 'All required fields must be filled!'})
            
            if not department:
                return jsonify({'success': False, 'message': 'Invalid course selected!'})
            
            # Update student
            student.name = full_name
            student.course = course
            student.department = department
            student.contact_no = contact_no
            
            db.session.commit()
            
            # Broadcast the updated student to all connected clients
            broadcast_student_updated(student)
            
            return jsonify({'success': True, 'message': f'Student "{student.name}" updated successfully!'})
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Error updating student: {str(e)}'})
    
    return redirect(url_for('students.list_students'))

@students_bp.route('/delete/<student_id>', methods=['POST'])
@login_required
def delete_student(student_id):
    if not current_user.is_admin():
        return jsonify({'success': False, 'message': 'Access denied'})
    
    student = Student.query.get_or_404(student_id)
    
    # Check if student has active borrowings
    from app.models.transaction_model import Transaction
    active_borrowings = Transaction.query.filter_by(
        student_id=student_id, 
        return_date=None
    ).count()
    
    if active_borrowings > 0:
        return jsonify({
            'success': False, 
            'message': 'Cannot delete student with active borrowings'
        })
    
    # Soft delete
    student.is_active = False
    
    try:
        db.session.commit()
        return jsonify({
            'success': True, 
            'message': f'Student "{student.name}" deleted successfully'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False, 
            'message': 'Error deleting student'
        })

@students_bp.route('/view/<student_id>')
@login_required
def view_student(student_id):
    student = Student.query.get_or_404(student_id)
    
    # Get borrowing history
    from app.models.transaction_model import Transaction
    transactions = Transaction.query.filter_by(student_id=student_id)\
        .order_by(Transaction.borrow_date.desc()).all()
    
    return render_template('students/view.html', 
                         student=student, 
                         transactions=transactions)

@students_bp.route('/toggle-status/<student_id>', methods=['POST'])
@login_required
@admin_required
def toggle_student_status(student_id):
    try:
        student = Student.query.get_or_404(student_id)
        
        # Toggle the active status
        student.is_active = not student.is_active
        
        db.session.commit()
        
        # Broadcast the update via Socket.IO
        broadcast_student_updated(student)
        
        action = "activated" if student.is_active else "deactivated"
        flash(f'Student {student.first_name} {student.last_name} has been {action}.', 'success')
        
        return jsonify({
            'success': True,
            'message': f'Student {action} successfully',
            'is_active': student.is_active
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'Error updating student status'
        }), 500

@students_bp.route('/api/check/<student_id>', methods=['GET'])
@login_required
@admin_required
def check_student_exists(student_id):
    """API endpoint to check if a student ID exists"""
    try:
        student = Student.query.filter_by(student_id=student_id).first()
        
        if student:
            return jsonify({
                'exists': True,
                'student': {
                    'student_id': student.student_id,
                    'name': student.name,
                    'course': student.course,
                    'department': student.department,
                    'contact_no': student.contact_no,
                    'is_active': student.is_active
                }
            })
        else:
            return jsonify({
                'exists': False,
                'message': 'Student not found'
            })
    except Exception as e:
        return jsonify({
            'exists': False,
            'message': f'Error checking student: {str(e)}'
        }), 500