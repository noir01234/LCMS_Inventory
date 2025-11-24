from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError

from app import db
from app.models.student_model import Student
from app.models.student_clearance_model import StudentClearance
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
	from app.models.sanction_model import SanctionRule
	from app.models.attendance_session_model import AttendanceSession
	from app.models.attendance_model import Attendance
	from datetime import datetime, timedelta, date as date_cls
	
	student = Student.query.get_or_404(student_id)

	# Period selection (defaults to current period)
	from app.utils.semester_utils import get_current_semester, get_current_school_year
	selected_semester = (request.args.get('semester') or get_current_semester()).strip()
	selected_school_year = (request.args.get('school_year') or get_current_school_year()).strip()
	
	# Get all active sanction rules and check which ones apply to this student for the SELECTED period
	active_rules = SanctionRule.query.filter_by(is_active=True).all()
	
	# Debug logging
	from flask import current_app
	current_app.logger.info(f"Checking sanctions for student {student.student_id} ({student.name})")
	current_app.logger.info(f"Found {len(active_rules)} active sanction rules")
	
	# Group applicable rules by condition type, keeping only the highest threshold for each type
	condition_groups = {}
	
	for rule in active_rules:
		current_app.logger.info(f"Checking rule: {rule.rule_name} (Type: {rule.condition_type}, Threshold: {rule.threshold}) [Period {selected_semester} {selected_school_year}]")
		applies = rule.check_student(student, semester=selected_semester, school_year=selected_school_year)
		current_app.logger.info(f"  -> Rule applies: {applies}")
		
		if applies:
			# Check if we already have a rule for this condition type
			if rule.condition_type not in condition_groups:
				condition_groups[rule.condition_type] = rule
				current_app.logger.info(f"  -> Added as first rule for {rule.condition_type}")
			else:
				# Compare thresholds - keep the one with HIGHER threshold (stricter rule)
				existing = condition_groups[rule.condition_type]
				if rule.threshold > existing.threshold:
					current_app.logger.info(f"  -> Replacing {existing.rule_name} (threshold {existing.threshold}) with {rule.rule_name} (threshold {rule.threshold})")
					condition_groups[rule.condition_type] = rule
				else:
					current_app.logger.info(f"  -> Keeping {existing.rule_name} (threshold {existing.threshold}) over {rule.rule_name} (threshold {rule.threshold})")
	
	# Convert grouped rules to list
	applicable_sanctions = list(condition_groups.values())
	
	# Check if sanctions have been cleared for the selected period
	current_semester = get_current_semester()
	current_year = get_current_school_year()
	is_viewing_current_period = (selected_semester == current_semester and selected_school_year == current_year)
	
	# Normalize strings for comparison (strip whitespace, handle None)
	cleared_semester = (student.sanctions_cleared_semester or '').strip()
	cleared_year = (student.sanctions_cleared_school_year or '').strip()
	selected_sem_normalized = selected_semester.strip()
	selected_year_normalized = selected_school_year.strip()
	
	# Debug: Log comparison values
	current_app.logger.info(f"[CLEARANCE CHECK] Selected: '{selected_sem_normalized}' '{selected_year_normalized}'")
	current_app.logger.info(f"[CLEARANCE CHECK] Cleared: '{cleared_semester}' '{cleared_year}'")
	current_app.logger.info(f"[CLEARANCE CHECK] Semester match: {cleared_semester == selected_sem_normalized}")
	current_app.logger.info(f"[CLEARANCE CHECK] Year match: {cleared_year == selected_year_normalized}")
	
	sanctions_cleared_selected_period = (
		cleared_semester == selected_sem_normalized and
		cleared_year == selected_year_normalized
	)

	if sanctions_cleared_selected_period:
		applicable_sanctions = []  # Clear all sanctions if cleared for this period
		current_app.logger.info(f"Sanctions cleared for student {student.student_id} for period {selected_semester} {selected_school_year}")
	
	total_penalty_quantity = sum(rule.quantity for rule in applicable_sanctions)
	
	current_app.logger.info(f"Total applicable sanctions after deduplication: {len(applicable_sanctions)}")
	
	# Get event participation for SELECTED semester/year (exclude archived)
	# Strict matching: only show sessions from the selected period
	all_sessions = (
		AttendanceSession.query
		.filter(
			AttendanceSession.semester == selected_semester,
			AttendanceSession.school_year == selected_school_year,
			AttendanceSession.is_archived == False
		)
		.order_by(AttendanceSession.date.desc())
		.all()
	)

	# Filter to only event sessions (custom titles, not auto-generated dates)
	event_records = []
	for session in all_sessions:
		if session.title and session.title.strip():
			try:
				# Titles that are pure dates are considered non-event auto sessions
				datetime.strptime(session.title.strip(), '%b %d, %Y')
				continue
			except ValueError:
				attended = Attendance.query.filter_by(
					session_id=session.id,
					student_id=student.student_id,
					is_archived=False
				).first()

				event_records.append({
					'session': session,
					'attended': attended is not None,
					'attendance': attended
				})
	
	# Period-scoped Transactions and Attendance
	try:
		from app.models.transaction_model import Transaction
		from app.models.attendance_model import Attendance
		transactions_period = (
			Transaction.query
			.filter(
				Transaction.student_id == student.student_id,
				Transaction.is_archived == False,
				Transaction.semester == selected_semester,
				Transaction.school_year == selected_school_year,
			)
			.order_by(Transaction.borrow_date.desc())
			.all()
		)
		attendance_period = (
			Attendance.query
			.filter(
				Attendance.student_id == student.student_id,
				Attendance.is_archived == False,
				Attendance.semester == selected_semester,
				Attendance.school_year == selected_school_year,
			)
			.order_by(Attendance.date.desc())
			.all()
		)
	except Exception as e:
		current_app.logger.exception('[VIEW STUDENT] Period queries failed: %s', e)
		transactions_period, attendance_period = [], []

	# Clearance history (all-time)
	clearance_history = (
		StudentClearance.query
		.filter_by(student_id=student.student_id)
		.order_by(StudentClearance.cleared_at.desc())
		.all()
	)

	return render_template(
		'students/view.html',
		student=student,
		applicable_sanctions=applicable_sanctions,
		total_penalty_quantity=total_penalty_quantity,
		event_records=event_records,
		selected_semester=selected_semester,
		selected_school_year=selected_school_year,
		sanctions_cleared_selected_period=sanctions_cleared_selected_period,
		transactions_period=transactions_period,
		attendance_period=attendance_period,
		clearance_history=clearance_history,
	)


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


@students_bp.route('/check-sanctions')
def public_sanctions_portal():
	"""Public sanctions portal - No login required for students to check their sanctions."""
	from app.models.sanction_model import SanctionRule
	from app.models.attendance_session_model import AttendanceSession
	from app.models.attendance_model import Attendance
	from app.models.faq_model import Quiz
	from app.models.quiz_attempt_model import QuizAttempt
	from datetime import date as date_cls, datetime, timedelta
	from app.utils.semester_utils import get_current_semester, get_current_school_year
	from sqlalchemy import func
	
	student_id = request.args.get('student_id', '').strip()
	student = None
	applicable_sanctions = []
	total_penalty_quantity = 0
	event_records = None
	quiz_attempts_today = 0
	quiz_total_score = 0
	quiz_answered_count = 0
	
	# Get current semester and school year
	current_semester = get_current_semester()
	current_school_year = get_current_school_year()
	
	if student_id:
		student = Student.query.filter_by(student_id=student_id).first()
		
		if student:
			# Check if student has been cleared for current semester
			cleared_semester = (student.sanctions_cleared_semester or '').strip().lower()
			cleared_year = (student.sanctions_cleared_school_year or '').strip()
			current_sem_normalized = (current_semester or '').strip().lower()
			current_year_normalized = (current_school_year or '').strip()
			
			sanctions_cleared_current_period = (
				cleared_semester == current_sem_normalized and
				cleared_year == current_year_normalized
			)
			
			if sanctions_cleared_current_period:
				# Student is cleared for this period - no sanctions
				applicable_sanctions = []
				total_penalty_quantity = 0
			else:
				# Get all active sanction rules and check which ones apply to this student FOR CURRENT SEMESTER
				active_rules = SanctionRule.query.filter_by(is_active=True).all()
				
				# Group applicable rules by condition type, keeping only the highest threshold for each type
				condition_groups = {}
				
				for rule in active_rules:
					# Check student for CURRENT semester
					if rule.check_student(student, semester=current_semester, school_year=current_school_year):
						# Check if we already have a rule for this condition type
						if rule.condition_type not in condition_groups:
							condition_groups[rule.condition_type] = rule
						else:
							# Compare thresholds - keep the one with HIGHER threshold (stricter rule)
							existing = condition_groups[rule.condition_type]
							if rule.threshold > existing.threshold:
								condition_groups[rule.condition_type] = rule
				
				# Convert grouped rules to list
				applicable_sanctions = list(condition_groups.values())
				total_penalty_quantity = sum(rule.quantity for rule in applicable_sanctions)
			
			# Get event attendance statistics for CURRENT semester (exclude archived)
			# Get all event sessions for current semester
			all_sessions = AttendanceSession.query.filter(
				AttendanceSession.semester == current_semester,
				AttendanceSession.school_year == current_school_year,
				AttendanceSession.is_archived == False
			).all()
			
			# Filter to only custom event titles (not auto-generated dates)
			past_events = []
			for s in all_sessions:
				if s.title and s.title.strip():
					try:
						datetime.strptime(s.title.strip(), '%b %d, %Y')
						# If parsing succeeds, it's an auto-generated date, skip it
					except ValueError:
						# If parsing fails, it's a custom event title
						past_events.append(s)
			
			# Count how many events the student attended (exclude archived attendance)
			attended_event_ids = []
			if past_events:
				event_ids = [e.id for e in past_events]
				attended = Attendance.query.filter(
					Attendance.student_id == student.student_id,
					Attendance.session_id.in_(event_ids),
					Attendance.is_archived == False
				).all()
				attended_event_ids = [a.session_id for a in attended]
			
			total_events = len(past_events)
			attended_events = len(attended_event_ids)
			missed_events = total_events - attended_events
			attendance_rate = (attended_events / total_events * 100) if total_events > 0 else 0
			
			event_records = {
				'total': total_events,
				'attended': attended_events,
				'missed': missed_events,
				'attendance_rate': attendance_rate
			}
			
			# Get quiz statistics
			today = date_cls.today()
			quiz_attempts_today = QuizAttempt.query.filter(
				QuizAttempt.student_id == student_id,
				func.date(QuizAttempt.answered_at) == today
			).count()
			
			quiz_total_score = db.session.query(func.sum(QuizAttempt.points_earned)).filter(
				QuizAttempt.student_id == student_id,
				QuizAttempt.semester == current_semester,
				QuizAttempt.school_year == current_school_year
			).scalar() or 0
			
			quiz_answered_count = QuizAttempt.query.filter(
				QuizAttempt.student_id == student_id,
				QuizAttempt.semester == current_semester,
				QuizAttempt.school_year == current_school_year
			).count()
	
	return render_template('students/public_sanctions.html',
	                     student=student,
	                     applicable_sanctions=applicable_sanctions,
	                     total_penalty_quantity=total_penalty_quantity,
	                     event_records=event_records,
	                     quiz_attempts_today=quiz_attempts_today,
	                     quiz_total_score=quiz_total_score,
	                     quiz_answered_count=quiz_answered_count,
	                     current_semester=current_semester,
	                     current_school_year=current_school_year)


@students_bp.route('/clear-sanctions/<student_id>', methods=['POST'])
@login_required
@can_manage_students_required
def clear_sanctions(student_id):
	"""Clear all sanctions for a student for the CURRENT semester (semester-scoped clearance)."""
	from app.models.sanction_model import SanctionRule
	from datetime import datetime
	
	logger = current_app.logger
	wants_json = _is_ajax(request)
	
	student = Student.query.get(student_id)
	if not student:
		return jsonify({'success': False, 'message': 'Student not found.'}), 404
	
	try:
		# Check what sanctions the student currently has
		active_rules = SanctionRule.query.filter_by(is_active=True).all()
		sanction_types = []
		
		for rule in active_rules:
			if rule.check_student(student):
				sanction_types.append(rule.condition_type)
		
		if not sanction_types:
			return jsonify({
				'success': False,
				'message': 'Student has no active sanctions to clear.'
			})
		
		# Get current semester and school year
		from app.utils.semester_utils import get_current_semester, get_current_school_year
		current_semester = get_current_semester()
		current_school_year = get_current_school_year()
		
		# Clear sanctions for THIS semester only - will auto-reset next semester!
		student.sanctions_waived = True  # Legacy flag (kept for compatibility)
		student.sanctions_cleared_semester = current_semester
		student.sanctions_cleared_school_year = current_school_year
		student.sanctions_cleared_at = datetime.utcnow()
		
		# Handle both Admin and Staff users
		# For Admin users, store admin_id as negative to distinguish from staff_id
		if hasattr(current_user, 'staff_id'):
			student.sanctions_cleared_by = current_user.staff_id
			waiver_by_text = f"Staff ID {current_user.staff_id}"
		elif hasattr(current_user, 'admin_id'):
			student.sanctions_cleared_by = -current_user.admin_id  # Negative for admin IDs
			waiver_by_text = f"Admin: {current_user.name}"
		else:
			student.sanctions_cleared_by = None
			waiver_by_text = current_user.name
		
		# Also update legacy fields for backward compatibility
		student.sanctions_waived_at = datetime.utcnow()
		student.sanctions_waived_by = student.sanctions_cleared_by
		
		# Create clearance history record (reason/method optional)
		reason = (request.form.get('reason') or '').strip() if request.form else None
		method = (request.form.get('method') or 'cleared').strip() if request.form else 'cleared'

		ch = StudentClearance(
			student_id=student.student_id,
			semester=current_semester,
			school_year=current_school_year,
			cleared_by=student.sanctions_cleared_by,
			reason=reason or None,
			method=method or 'cleared',
		)
		db.session.add(ch)

		db.session.commit()
		
		# Build success message
		sanction_names = {
			'event_absence': 'Event Absence',
			'no_borrowing': 'No Borrowing Activity',
			'zero_attendance': 'Zero Attendance',
			'overdue_books': 'Overdue Books'
		}
		
		cleared_list = [sanction_names.get(st, st) for st in sanction_types]
		
		message = f"✓ Sanctions CLEARED for {student.name}!\n\n"
		message += f"📅 Period: {current_semester}, {current_school_year}\n\n"
		message += f"Cleared {len(sanction_types)} sanction(s):\n"
		message += "\n".join([f"  • {name}" for name in cleared_list])
		message += f"\n\nCleared by: {waiver_by_text}\n"
		message += f"Date: {datetime.utcnow().strftime('%b %d, %Y at %I:%M %p')}"
		message += f"\n\n✨ Auto-Reset Feature:"
		message += f"\n• This clearance is valid for {current_semester} {current_school_year} only"
		message += f"\n• Sanctions will automatically reset when a NEW semester begins"
		message += f"\n• Student can borrow books normally this semester"
		message += f"\n• Other students are not affected"
		
		logger.info(f"Sanctions cleared for student {student_id} for {current_semester} {current_school_year} by {waiver_by_text}. Types: {sanction_types}")
        
		if wants_json:
			return jsonify({
				'success': True,
				'message': message,
				'cleared': True,
				'sanction_types': sanction_types
			})
		else:
			# Non-AJAX: redirect back to student view with simple success indicator
			flash('Sanctions cleared for this period.', 'success')
			return redirect(url_for('students.view_student', student_id=student.student_id, cleared='1'))
		
	except Exception as e:
		db.session.rollback()
		logger.exception(f"Error clearing sanctions for student {student_id}: {e}")
		return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@students_bp.route('/activate-sanctions/<student_id>', methods=['POST'])
@login_required
@can_manage_students_required
def activate_sanctions(student_id):
	"""Reset sanction waiver to allow sanctions to be enforced again (start new cycle)."""
	from datetime import datetime
	
	logger = current_app.logger
	
	student = Student.query.get(student_id)
	if not student:
		return jsonify({'success': False, 'message': 'Student not found.'}), 404
	
	try:
		if not student.sanctions_waived:
			return jsonify({
				'success': False,
				'message': 'Sanctions are already active for this student.'
			})
		
		# Reset the waiver - sanctions can now be enforced again
		student.sanctions_waived = False
		student.sanctions_waived_at = None
		student.sanctions_waived_by = None
		
		db.session.commit()
		
		# Get current user info for logging
		if hasattr(current_user, 'admin_id'):
			activated_by = f"Admin: {current_user.name}"
		else:
			activated_by = f"Staff ID {current_user.staff_id}"
		
		message = f"✓ Sanctions ACTIVATED for {student.name}!\n\n"
		message += "The waiver has been reset. Sanctions will now be enforced if the student:\n"
		message += "  • Misses library events\n"
		message += "  • Has overdue books\n"
		message += "  • Has no borrowing activity\n"
		message += "  • Has zero attendance\n\n"
		message += f"Activated by: {activated_by}\n"
		message += f"Date: {datetime.utcnow().strftime('%b %d, %Y at %I:%M %p')}\n\n"
		message += "The student can now borrow books normally. A new sanction cycle has begun."
		
		logger.info(f"Sanctions activated (waiver reset) for student {student_id} by {activated_by}")
		
		return jsonify({
			'success': True,
			'message': message
		})
		
	except Exception as e:
		db.session.rollback()
		logger.exception(f"Error activating sanctions for student {student_id}: {e}")
		return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@students_bp.route('/api/books/search')
def api_search_books():
	"""API endpoint for book search in public portal."""
	from app.models.book_model import Book
	from app.models.transaction_model import Transaction
	
	query = request.args.get('q', '').strip()
	
	if len(query) < 2:
		return jsonify({'books': [], 'message': 'Query too short'})
	
	like = f"%{query}%"
	books = Book.query.filter(
		(Book.title.ilike(like)) |
		(Book.author.ilike(like)) |
		(Book.isbn.ilike(like)) |
		(Book.book_id.ilike(like)) |
		(Book.call_number.ilike(like)) |
		(Book.edition.ilike(like)) |
		(Book.volume.ilike(like))
	).filter_by(is_active=True).limit(20).all()
	
	result = []
	for book in books:
		# Count borrowed books for this book
		borrowed_count = Transaction.query.filter_by(
			book_id=book.book_id,
			status='borrowed'
		).count()
		available = book.quantity - borrowed_count
		
		result.append({
			'id': book.book_id,
			'accession_number': book.book_id,
			'call_number': book.call_number,
			'title': book.title,
			'author': book.author,
			'edition': book.edition,
			'volume': book.volume,
			'isbn': book.isbn,
			'published_year': book.published_year,
			'total_quantity': book.quantity,
			'available': max(0, available)  # Ensure non-negative
		})
	
	return jsonify({'books': result})