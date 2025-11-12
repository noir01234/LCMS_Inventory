from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError

from app import db
from app.models.student_model import Student
from app.socket_events import (
	broadcast_student_added,
	broadcast_student_updated,
	broadcast_student_deleted,
)
from app.decorators import can_manage_students_required


students_bp = Blueprint('students', __name__)


def _is_ajax(req) -> bool:
	return req.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in (req.headers.get('Accept') or '')


@students_bp.route('/')
@login_required
def list_students():
	"""List students - View access for all, CRUD for Admin/Librarian/Librarian Assistant only."""
	page = request.args.get('page', 1, type=int)
	search = (request.args.get('search') or '').strip()

	query = Student.query
	if search:
		like = f"%{search}%"
		query = query.filter(
			(Student.student_id.ilike(like)) |
			(Student.name.ilike(like)) |
			(Student.course.ilike(like)) |
			(Student.department.ilike(like))
		)

	students = query.order_by(Student.created_at.desc()).paginate(page=page, per_page=10, error_out=False)

	return render_template('students/list.html', students=students, search=search)


@students_bp.route('/view/<student_id>')
@login_required
def view_student(student_id):
	"""View student profile - accessible to all authenticated users."""
	student = Student.query.get_or_404(student_id)
	return render_template('students/view.html', student=student)


@students_bp.route('/add', methods=['POST'])
@login_required
@can_manage_students_required
def add_student():
	"""Add a new student. Supports both direct form posts and AJAX JSON responses."""
	logger = current_app.logger
	wants_json = _is_ajax(request)

	def reject(message, status_code=400):
		if wants_json:
			return jsonify({'success': False, 'message': message}), status_code
		# flash(message, 'error')  # Disabled - using modals
		return jsonify({'success': False, 'message': message}), status_code

	student_id = (request.form.get('student_id') or '').strip()
	name = (request.form.get('name') or '').strip()
	course = (request.form.get('course') or '').strip()
	department = (request.form.get('department') or '').strip()
	contact_no = (request.form.get('contact_no') or '').strip()

	# Basic validation
	if not student_id:
		return reject('Student ID is required.')
	if not name:
		return reject('Name is required.')
	if not course:
		return reject('Course is required.')
	if not department:
		return reject('Department is required.')

	# Uniqueness
	if Student.query.get(student_id):
		return reject('A student with this ID already exists.', status_code=409)

	s = Student(
		student_id=student_id,
		name=name,
		course=course,
		department=department,
		contact_no=contact_no or None,
		is_active=True,
	)
	db.session.add(s)

	try:
		db.session.commit()
	except IntegrityError:
		db.session.rollback()
		return reject('Database constraint prevented adding this student. Please review the inputs.', status_code=409)
	except Exception as exc:
		db.session.rollback()
		logger.exception('[ADD STUDENT] Unexpected error: %s', exc)
		return reject('Error adding student.', status_code=500)

	# Best-effort broadcast
	try:
		broadcast_student_added(s)
	except Exception as exc:
		logger.exception('[ADD STUDENT] Broadcast failed: %s', exc)

	# Build response payload mirroring socket event fields
	payload = {
		'student_id': s.student_id,
		'name': s.name,
		'first_name': s.first_name,
		'last_name': s.last_name,
		'course': s.course,
		'department': s.department,
		'contact_no': s.contact_no or '',
		'created_at': s.created_at.strftime('%B %d, %Y') if s.created_at else '',
		'is_active': s.is_active,
		'is_staff': getattr(s, 'is_staff', False),
		'active_borrowings': s.active_borrowings,
		'total_borrowings': s.total_borrowings,
	}

	success_message = f'Student {s.name} added successfully.'
	# Always return JSON (no flash message)
	return jsonify({'success': True, 'message': success_message, 'student': payload})


@students_bp.route('/edit/<student_id>', methods=['POST'])
@login_required
@can_manage_students_required
def edit_student(student_id):
    """Edit an existing student. Supports AJAX and direct form posts."""
    logger = current_app.logger
    logger.info(f'[EDIT STUDENT] Received request for student_id: {student_id}')
    logger.info(f'[EDIT STUDENT] Form data: {request.form}')
    
    wants_json = _is_ajax(request)

    def reject(message, status_code=400):
        logger.error(f'[EDIT STUDENT] Rejecting: {message}')
        # Always return JSON (no flash message)
        return jsonify({'success': False, 'message': message}), status_code

    s = Student.query.get(student_id)
    if not s:
        return reject('Student not found.', status_code=404)

    logger.info(f'[EDIT STUDENT] Found student: {s.name}')

    # Update editable fields
    name = (request.form.get('name') or '').strip()
    course = (request.form.get('course') or '').strip()
    department = (request.form.get('department') or '').strip()
    contact_no = (request.form.get('contact_no') or '').strip()

    logger.info(f'[EDIT STUDENT] New values - name: {name}, course: {course}, dept: {department}, contact: {contact_no}')

    if name:
        s.name = name
    if course:
        s.course = course
    if department:
        s.department = department
    # Allow clearing contact_no
    s.contact_no = contact_no or None

    try:
        db.session.commit()
        logger.info(f'[EDIT STUDENT] Successfully updated student {student_id}')
    except Exception as exc:
        db.session.rollback()
        logger.exception('[EDIT STUDENT] Unexpected error: %s', exc)
        return reject('Error updating student.', status_code=500)

    # Broadcast update
    try:
        broadcast_student_updated(s)
    except Exception as exc:
        logger.exception('[EDIT STUDENT] Broadcast failed: %s', exc)

    # Build response payload
    payload = {
        'student_id': s.student_id,
        'name': s.name,
        'first_name': s.first_name,
        'last_name': s.last_name,
        'course': s.course,
        'department': s.department,
        'contact_no': s.contact_no or '',
        'created_at': s.created_at.strftime('%B %d, %Y') if s.created_at else '',
        'is_active': s.is_active,
        'is_staff': getattr(s, 'is_staff', False),
        'active_borrowings': s.active_borrowings,
        'total_borrowings': s.total_borrowings,
    }

    success_message = f'Student {s.name} updated successfully.'
    logger.info(f'[EDIT STUDENT] Success: {success_message}')
    
    # Always return JSON (no flash message)
    return jsonify({'success': True, 'message': success_message, 'student': payload})


@students_bp.route('/delete/<student_id>', methods=['POST'])
@login_required
@can_manage_students_required
def delete_student(student_id):
    """Delete a student. Supports AJAX and direct form posts."""
    logger = current_app.logger
    wants_json = _is_ajax(request)

    def reject(message, status_code=400):
        # Always return JSON (no flash message)
        return jsonify({'success': False, 'message': message}), status_code

    s = Student.query.get(student_id)
    if not s:
        return reject('Student not found.', status_code=404)

    try:
        db.session.delete(s)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        logger.exception('[DELETE STUDENT] Error: %s', exc)
        return reject('Error deleting student.', status_code=500)

    # Broadcast deletion
    try:
        broadcast_student_deleted(student_id)
    except Exception as exc:
        logger.exception('[DELETE STUDENT] Broadcast failed: %s', exc)

    success_message = f'Student {student_id} deleted successfully.'
    # Always return JSON (no flash message)
    return jsonify({'success': True, 'message': success_message})


@students_bp.route('/toggle/<student_id>', methods=['POST'])
@login_required
@can_manage_students_required
def toggle_student(student_id):
    """Toggle student active status. AJAX only."""
    logger = current_app.logger
    wants_json = _is_ajax(request)

    s = Student.query.get(student_id)
    if not s:
        return jsonify({'success': False, 'message': 'Student not found.'}), 404

    s.is_active = not s.is_active

    try:
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        logger.exception('[TOGGLE STUDENT] Error: %s', exc)
        return jsonify({'success': False, 'message': 'Error toggling status.'}), 500

    # Broadcast update
    try:
        broadcast_student_updated(s)
    except Exception as exc:
        logger.exception('[TOGGLE STUDENT] Broadcast failed: %s', exc)

    payload = {
        'student_id': s.student_id,
        'name': s.name,
        'first_name': s.first_name,
        'last_name': s.last_name,
        'course': s.course,
        'department': s.department,
        'contact_no': s.contact_no or '',
        'created_at': s.created_at.strftime('%B %d, %Y') if s.created_at else '',
        'is_active': s.is_active,
        'is_staff': getattr(s, 'is_staff', False),
        'active_borrowings': s.active_borrowings,
        'total_borrowings': s.total_borrowings,
    }

    return jsonify({
        'success': True,
        'message': f'Student status toggled to {"Active" if s.is_active else "Inactive"}.',
        'student': payload
    })