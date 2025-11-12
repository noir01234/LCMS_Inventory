from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from app import db
from app.models.staff_model import Staff, Admin
from app.models.student_model import Student
from app.socket_events import broadcast_staff_added, broadcast_staff_deleted, broadcast_staff_updated
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import IntegrityError
from functools import wraps

staff_bp = Blueprint('staff', __name__)

def _is_ajax(req):
	return req.headers.get('X-Requested-With') == 'XMLHttpRequest'


def admin_required(f):
	@wraps(f)
	def decorated_function(*args, **kwargs):
		if not current_user.is_authenticated or not current_user.is_admin():
			message = 'Access denied. Admin privileges required.'
			content_type = request.headers.get('Content-Type', '') or ''
			if content_type.startswith('application/x-www-form-urlencoded'):
				flash(message, 'error')
				return redirect(url_for('staff.list_staff'))
			return jsonify({'success': False, 'message': message}), 403
		return f(*args, **kwargs)
	return decorated_function

@staff_bp.route('/')
@login_required
def list_staff():
	page = request.args.get('page', 1, type=int)
	search = request.args.get('search', '', type=str).strip()

	query = Staff.query
	if search:
		like = f"%{search}%"
		query = query.filter((Staff.name.ilike(like)) | (Staff.email.ilike(like)) | (Staff.position.ilike(like)))

	staff = query.order_by(Staff.created_at.desc()).paginate(page=page, per_page=10, error_out=False)

	return render_template('staff/list.html', staff=staff, search=search)

@staff_bp.route('/add', methods=['POST'])
@login_required
@admin_required
def add_staff():
	logger = current_app.logger
	content_type = request.headers.get('Content-Type', '') or ''
	is_form_request = content_type.startswith('application/x-www-form-urlencoded')
	wants_json = 'application/json' in (request.headers.get('Accept', '') or '') or _is_ajax(request)

	def reject(message, status_code=400):
		# Always return JSON (no flash message)
		return jsonify({'success': False, 'message': message}), status_code

	student_id = (request.form.get('student_id') or '').strip()
	position = (request.form.get('position') or '').strip()
	email = (request.form.get('email') or '').strip()
	password = (request.form.get('password') or '').strip()
	role = (request.form.get('role') or '').strip()

	if not student_id:
		return reject('Student ID is required.')
	if not password:
		return reject('Password is required.')
	if not role and position:
		role = position
	if not role:
		return reject('Role selection is required.')

	student = Student.query.filter_by(student_id=student_id, is_active=True).first()
	if not student:
		return reject('Student not found or inactive.', status_code=404)

	if Staff.query.filter_by(student_id=student_id).first():
		return reject('Student already in staff directory.', status_code=409)

	staff = Staff(
		student_id=student_id,
		name=student.name,
		position=position or role,
		email=email or None,
	)
	db.session.add(staff)

	elevated_roles = {'Admin', 'Librarian', 'Student Assistant', 'Librarian Assistant'}
	created_admin_username = None
	if role in elevated_roles:
		username = student_id
		existing_admin = Admin.query.filter_by(username=username).first()
		if existing_admin:
			existing_admin.name = student.name
			existing_admin.role = role
			existing_admin.is_active = True
			if password:
				existing_admin.password = generate_password_hash(password)
			created_admin_username = username
		else:
			admin_account = Admin(name=student.name, username=username, password=generate_password_hash(password))
			admin_account.role = role
			db.session.add(admin_account)
			created_admin_username = username

	try:
		db.session.commit()
	except IntegrityError:
		db.session.rollback()
		return reject('A database constraint prevented adding this staff member. Please review the inputs.', status_code=409)
	except Exception as exc:
		db.session.rollback()
		logger.exception('[ADD STAFF] Unexpected error: %s', exc)
		return reject('Error adding staff member.', status_code=500)

	try:
		broadcast_staff_added(staff)
	except Exception as exc:
		logger.exception('[ADD STAFF] Broadcast failed: %s', exc)

	response_payload = {
		'staff_id': staff.staff_id,
		'name': staff.name,
		'student_id': staff.student_id,
		'position': staff.position,
		'email': staff.email,
		'created_at': staff.created_at.strftime('%Y-%m-%d') if staff.created_at else None,
		'role': role,
		'admin_username': created_admin_username,
	}

	success_message = f'Staff {staff.name} added successfully.'
	# Always return JSON (no flash message)
	return jsonify({'success': True, 'message': success_message, 'staff': response_payload})

def _deny(message):
	# Always return JSON (no flash message)
	return jsonify({'success': False, 'message': message}), 403

@staff_bp.route('/edit/<int:staff_id>', methods=['POST'])
@login_required
@admin_required
def edit_staff(staff_id):
	"""Edit an existing staff member. Supports AJAX and direct form posts."""
	logger = current_app.logger
	logger.info(f'[EDIT STAFF] Received request for staff_id: {staff_id}')
	logger.info(f'[EDIT STAFF] Form data: {request.form}')
	
	wants_json = _is_ajax(request)

	def reject(message, status_code=400):
		logger.error(f'[EDIT STAFF] Rejecting: {message}')
		# Always return JSON (no flash message)
		return jsonify({'success': False, 'message': message}), status_code

	staff = Staff.query.get(staff_id)
	if not staff:
		return reject('Staff member not found.', status_code=404)

	logger.info(f'[EDIT STAFF] Found staff: {staff.name}')

	# Update editable fields
	position = (request.form.get('position') or '').strip()
	email = (request.form.get('email') or '').strip()
	password = (request.form.get('password') or '').strip()

	logger.info(f'[EDIT STAFF] New values - position: {position}, email: {email}, password: {"***" if password else "(unchanged)"}')

	if position:
		staff.position = position
	# Allow clearing email
	staff.email = email or None

	# Update password in Admin account if provided
	if password:
		admin_account = Admin.query.filter_by(username=staff.student_id).first()
		if admin_account:
			admin_account.password = generate_password_hash(password)
			logger.info(f'[EDIT STAFF] Updated password for admin account: {staff.student_id}')
		else:
			logger.warning(f'[EDIT STAFF] No admin account found for student_id: {staff.student_id}')

	try:
		db.session.commit()
		logger.info(f'[EDIT STAFF] Successfully updated staff {staff_id}')
	except Exception as exc:
		db.session.rollback()
		logger.exception('[EDIT STAFF] Unexpected error: %s', exc)
		return reject('Error updating staff member.', status_code=500)

	# Broadcast update
	try:
		broadcast_staff_updated(staff)
	except Exception as exc:
		logger.exception('[EDIT STAFF] Broadcast failed: %s', exc)

	# Build response payload
	payload = {
		'staff_id': staff.staff_id,
		'name': staff.name,
		'student_id': staff.student_id,
		'position': staff.position,
		'email': staff.email or '',
		'created_at': staff.created_at.strftime('%Y-%m-%d') if staff.created_at else '',
	}

	success_message = f'Staff {staff.name} updated successfully.'
	logger.info(f'[EDIT STAFF] Success: {success_message}')
	
	# Always return JSON (no flash message)
	return jsonify({'success': True, 'message': success_message, 'staff': payload})

@staff_bp.route('/delete/<int:staff_id>', methods=['POST'])
@login_required
def delete_staff(staff_id):
	is_ajax = _is_ajax(request)
	if not current_user.is_admin():
		msg = 'Admin access required.'
		return (jsonify({'success': False, 'message': msg}), 403) if is_ajax else _deny(msg)

	staff = Staff.query.get(staff_id)
	if not staff:
		msg = 'Staff member not found.'
		return (jsonify({'success': False, 'message': msg}), 404) if is_ajax else _deny(msg)

	try:
		# Check if there's an associated Admin account with the same student_id
		admin_account = Admin.query.filter_by(username=staff.student_id).first()
		if admin_account:
			db.session.delete(admin_account)
		
		# Delete the staff member
		db.session.delete(staff)
		db.session.commit()
		
		try:
			broadcast_staff_deleted(staff_id)
		except Exception:
			pass
		
		# Always return JSON (no flash message)
		return jsonify({'success': True, 'message': 'Staff member deleted successfully.'})
	except Exception as e:
		db.session.rollback()
		msg = 'Error deleting staff member.'
		return (jsonify({'success': False, 'message': msg}), 500) if is_ajax else _deny(msg)

@staff_bp.route('/api/check-student/<student_id>', methods=['GET'])
@login_required
def check_student(student_id):
	"""API endpoint to check if a student exists and return their info"""
	student = Student.query.filter_by(student_id=student_id, is_active=True).first()
	
	if not student:
		return jsonify({'success': False, 'message': 'Student not found or inactive'}), 404
	
	# Check if already in staff directory
	existing_staff = Staff.query.filter_by(student_id=student_id).first()
	if existing_staff:
		return jsonify({
			'success': False, 
			'already_staff': True,
			'message': 'This student is already in the staff directory'
		}), 409
	
	# Return student info
	return jsonify({
		'success': True,
		'student': {
			'student_id': student.student_id,
			'name': student.name,
			'course': student.course,
			'department': student.department
		}
	})

