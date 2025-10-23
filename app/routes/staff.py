from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from app.models.staff_model import Staff
from app import db
from functools import wraps
from app.socket_events import broadcast_staff_added, broadcast_staff_updated, broadcast_staff_deleted
from app.socket_events import broadcast_student_updated

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('dashboard.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

staff_bp = Blueprint('staff', __name__)

# -----------------------------
# Helper functions (mirror attendance patterns)
# -----------------------------
def _is_ajax(req) -> bool:
    return req.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in (req.headers.get('Accept') or '')

def _redirect_with_flash(message: str, category: str = 'error'):
    flash(message, category)
    return redirect(url_for('staff.list_staff'))

@staff_bp.route('/')
@login_required
@admin_required
def list_staff():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    department_filter = request.args.get('department', '', type=str)
    
    # Base query
    query = Staff.query
    
    if search:
        query = query.filter(
            (Staff.name.contains(search)) |
            (Staff.email.contains(search)) |
            (Staff.position.contains(search))
        )
    
    if department_filter:
        query = query.filter_by(department=department_filter)
    
    # Get unique departments for filter
    departments = db.session.query(Staff.department).distinct().filter(Staff.department.isnot(None)).all()
    departments = [d[0] for d in departments if d[0]]
    
    staff = query.order_by(Staff.name).paginate(
        page=page, per_page=10, error_out=False
    )
    
    return render_template('staff/list.html', 
                         staff=staff, 
                         search=search,
                         selected_department=department_filter,
                         departments=departments)

@staff_bp.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_staff():
    if request.method == 'POST':
        try:
            # Debug log for tracing issues
            try:
                current_app.logger.info('[STAFF][ADD] Incoming POST to /staff/add headers=%s', dict(request.headers))
            except Exception:
                pass

            student_id = request.form.get('student_id', '').strip()
            position = request.form.get('position', '').strip()
            department = request.form.get('department', '').strip()
            email = request.form.get('email', '').strip()
            contact_no = request.form.get('contact_no', '').strip()
            
            # Basic validation
            is_ajax = _is_ajax(request)

            if not student_id:
                msg = 'Student ID is required!'
                return (jsonify({'success': False, 'message': msg}), 400) if is_ajax else _redirect_with_flash(msg, 'error')
            
            # Check if student exists
            from app.models.student_model import Student
            student = Student.query.filter_by(student_id=student_id).first()
            if not student:
                msg = f'Student ID {student_id} not found in database!'
                return (jsonify({'success': False, 'message': msg}), 404) if is_ajax else _redirect_with_flash(msg, 'error')
            
            # Check if student already has a staff record
            existing_staff = Staff.query.filter_by(student_id=student_id).first()
            if existing_staff:
                msg = f'Student {student.name} is already in the staff directory!'
                return (jsonify({'success': False, 'message': msg}), 409) if is_ajax else _redirect_with_flash(msg, 'error')
            
            # Create new staff directory entry
            staff_member = Staff(
                student_id=student_id,
                name=student.name,  # Auto-populate from student record
                position=position,
                department=department,
                email=email,
                contact_no=contact_no
            )
            
            db.session.add(staff_member)
            db.session.commit()
            
            # Broadcast the new staff to all connected clients
            try:
                broadcast_staff_added(staff_member)
            except Exception as e:
                current_app.logger.warning('[STAFF][ADD] Socket broadcast failed staff_added: %s', e)
            # Also broadcast student update so student list can show staff badge in realtime
            try:
                from app.models.student_model import Student
                student_ref = Student.query.filter_by(student_id=student_id).first()
                if student_ref:
                    try:
                        broadcast_student_updated(student_ref)
                    except Exception as e:
                        current_app.logger.warning('[STAFF][ADD] Socket broadcast failed student_updated: %s', e)
            except Exception:
                pass
            
            # Check if it's an AJAX request
            if is_ajax:
                return jsonify({
                    'success': True, 
                    'message': f'Staff {staff_member.name} added successfully!',
                    'staff': {
                        'staff_id': staff_member.staff_id,
                        'student_id': staff_member.student_id,
                        'name': staff_member.name,
                        'position': staff_member.position,
                        'department': staff_member.department,
                        'email': staff_member.email,
                        'contact_no': staff_member.contact_no,
                        'created_at': staff_member.created_at.strftime('%B %d, %Y') if staff_member.created_at else ''
                    }
                }), 201
            else:
                flash(f'Staff {staff_member.name} added successfully!', 'success')
                return redirect(url_for('staff.list_staff'))
            
        except Exception as e:
            db.session.rollback()
            msg = f'Error adding staff: {str(e)}'
            return (jsonify({'success': False, 'message': msg}), 500) if _is_ajax(request) else _redirect_with_flash(msg, 'error')
    
    return redirect(url_for('staff.list_staff'))

@staff_bp.route('/edit/<int:staff_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_staff(staff_id):
    staff_member = Staff.query.get_or_404(staff_id)
    
    if request.method == 'POST':
        try:
            position = request.form.get('position', '').strip()
            department = request.form.get('department', '').strip()
            email = request.form.get('email', '').strip()
            contact_no = request.form.get('contact_no', '').strip()
            
            # Note: student_id and name cannot be changed
            # They are linked to the student record
            
            # Update directory fields
            staff_member.position = position
            staff_member.department = department
            staff_member.email = email
            staff_member.contact_no = contact_no
            
            db.session.commit()
            
            # Broadcast the updated staff to all connected clients
            try:
                broadcast_staff_updated(staff_member)
            except Exception as e:
                current_app.logger.warning('[STAFF][EDIT] Socket broadcast failed staff_updated: %s', e)
            
            return jsonify({
                'success': True, 
                'message': f'Staff "{staff_member.name}" updated successfully!',
                'staff': {
                    'staff_id': staff_member.staff_id,
                    'student_id': staff_member.student_id,
                    'name': staff_member.name,
                    'position': staff_member.position,
                    'department': staff_member.department,
                    'email': staff_member.email,
                    'contact_no': staff_member.contact_no,
                    'created_at': staff_member.created_at.strftime('%B %d, %Y') if staff_member.created_at else ''
                }
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Error updating staff: {str(e)}'}), 500
    
    return redirect(url_for('staff.list_staff'))

@staff_bp.route('/delete/<int:staff_id>', methods=['POST'])
@login_required
@admin_required
def delete_staff(staff_id):
    staff_member = Staff.query.get_or_404(staff_id)
    
    try:
        name = staff_member.name
        student_id = staff_member.student_id
        db.session.delete(staff_member)
        db.session.commit()
        try:
            broadcast_staff_deleted(staff_id)
        except Exception as e:
            current_app.logger.warning('[STAFF][DELETE] Socket broadcast failed staff_deleted: %s', e)
        # Broadcast student update to remove staff badge in realtime
        try:
            from app.models.student_model import Student
            student_ref = Student.query.filter_by(student_id=student_id).first()
            if student_ref:
                try:
                    broadcast_student_updated(student_ref)
                except Exception as e:
                    current_app.logger.warning('[STAFF][DELETE] Socket broadcast failed student_updated: %s', e)
        except Exception:
            pass
        return jsonify({
            'success': True, 
            'message': f'Staff "{name}" removed from directory'
        }), 200
            
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False, 
            'message': f'Error deleting staff: {str(e)}'
        }), 500

# Removed toggle-status route: Staff directory entries don't have is_active state

@staff_bp.route('/view/<int:staff_id>')
@login_required
@admin_required
def view_staff(staff_id):
    staff_member = Staff.query.get_or_404(staff_id)
    
    # Get transaction history
    from app.models.transaction_model import Transaction
    transactions = Transaction.query.filter_by(staff_id=staff_id)\
        .order_by(Transaction.borrow_date.desc()).all()
    
    return render_template('staff/view.html', 
                         staff=staff_member, 
                         transactions=transactions)

@staff_bp.route('/api/check-student/<student_id>', methods=['GET'])
@login_required
@admin_required
def check_student_for_staff(student_id):
    """API endpoint to check if a student ID exists and can be added to staff"""
    try:
        from app.models.student_model import Student
        student = Student.query.filter_by(student_id=student_id).first()
        
        if not student:
            return jsonify({
                'exists': False,
                'message': 'Student not found'
            })
        
        # Check if student is already in staff directory
        existing_staff = Staff.query.filter_by(student_id=student_id).first()
        
        if existing_staff:
            return jsonify({
                'exists': True,
                'already_staff': True,
                'message': f'{student.name} is already in the staff directory',
                'student': {
                    'student_id': student.student_id,
                    'name': student.name,
                    'course': student.course,
                    'department': student.department
                }
            })
        
        return jsonify({
            'exists': True,
            'already_staff': False,
            'student': {
                'student_id': student.student_id,
                'name': student.name,
                'course': student.course,
                'department': student.department,
                'contact_no': student.contact_no,
                'is_active': student.is_active
            }
        })
        
    except Exception as e:
        return jsonify({
            'exists': False,
            'message': f'Error checking student: {str(e)}'
        }), 500
