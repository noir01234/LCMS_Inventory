from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models.sanction_model import SanctionRule
from app.models.student_model import Student
from app.models.staff_model import Staff
from app.models.student_sanction_model import StudentSanction
from app.utils.semester_utils import get_current_semester, get_current_school_year
from datetime import datetime
from functools import wraps

sanctions_bp = Blueprint('sanctions', __name__, url_prefix='/sanctions')

def staff_required(f):
    """Decorator to require Admin, Librarian, or Librarian Assistant role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('auth.login'))
        
        # Check if user has required role
        if not hasattr(current_user, 'role') or current_user.role not in ['Admin', 'Librarian', 'Librarian Assistant']:
            flash('Access denied. Staff privileges required.', 'error')
            return redirect(url_for('dashboard.index'))
        
        return f(*args, **kwargs)
    return decorated_function

@sanctions_bp.route('/')
@login_required
@staff_required
def list_rules():
    """List all sanction rules"""
    type_filter = request.args.get('type', '')
    
    query = SanctionRule.query
    
    if type_filter:
        query = query.filter(SanctionRule.condition_type == type_filter)
    
    rules = query.order_by(SanctionRule.created_at.desc()).all()
    
    return render_template('sanctions/list.html', 
                         rules=rules,
                         type_filter=type_filter)

@sanctions_bp.route('/students')
@login_required
@staff_required
def view_students():
    """View students and their applicable sanctions"""
    # Get all active rules
    rules = SanctionRule.query.filter_by(is_active=True).all()
    students = Student.query.filter_by(is_active=True).order_by(Student.name.asc()).all()
    
    # Calculate which students meet which sanctions
    student_sanctions = []
    for student in students:
        applicable_rules = []
        total_quantity = 0
        for rule in rules:
            if rule.check_student(student):
                applicable_rules.append(rule)
                total_quantity += rule.quantity
        
        if applicable_rules:
            student_sanctions.append({
                'student': student,
                'rules': applicable_rules,
                'total_quantity': total_quantity
            })
    
    return render_template('sanctions/students.html',
                         student_sanctions=student_sanctions)

@sanctions_bp.route('/add', methods=['POST'])
@login_required
@staff_required
def add_rule():
    """Add a new sanction rule. Supports both direct form posts and AJAX JSON responses."""
    wants_json = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    def reject(message, status_code=400):
        if wants_json:
            return jsonify({'success': False, 'message': message}), status_code
        flash(message, 'error')
        return redirect(url_for('sanctions.list_rules'))
    
    try:
        rule_name = request.form.get('rule_name', '').strip()
        condition_type = request.form.get('condition_type')
        threshold = request.form.get('threshold', 1, type=int)
        quantity = request.form.get('quantity', 1, type=int)
        unit = request.form.get('unit', 'rim').strip()
        description = request.form.get('description', '').strip() or f"{rule_name} - {quantity} {unit}"
        
        if not rule_name:
            return reject('Rule name is required.')
        if not condition_type:
            return reject('Condition type is required.')
        
        # Get current staff member
        current_staff_id = None
        if hasattr(current_user, 'role'):
            # Admin user - find matching staff
            for staff in Staff.query.all():
                if staff.position and current_user.role and staff.position.lower() == current_user.role.lower():
                    current_staff_id = staff.staff_id
                    break
        
        rule = SanctionRule(
            rule_name=rule_name,
            condition_type=condition_type,
            threshold=threshold,
            quantity=quantity,
            unit=unit,
            description=description,
            created_by=current_staff_id,
            is_active=True
        )
        
        db.session.add(rule)
        db.session.commit()
        
        if wants_json:
            return jsonify({
                'success': True,
                'message': f'Sanction rule "{rule_name}" added successfully!',
                'rule': {
                    'rule_id': rule.rule_id,
                    'rule_name': rule.rule_name
                }
            })
        
        flash(f'Sanction rule "{rule_name}" added successfully!', 'success')
        return redirect(url_for('sanctions.list_rules'))
        
    except Exception as e:
        db.session.rollback()
        if wants_json:
            return jsonify({'success': False, 'message': str(e)}), 500
        flash(f'Error adding rule: {str(e)}', 'error')
        return redirect(url_for('sanctions.list_rules'))

@sanctions_bp.route('/edit/<int:rule_id>', methods=['POST'])
@login_required
@staff_required
def edit_rule(rule_id):
    """Edit an existing sanction rule. Supports both direct form posts and AJAX JSON responses."""
    wants_json = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    try:
        rule = SanctionRule.query.get_or_404(rule_id)
        
        rule.rule_name = request.form.get('rule_name', rule.rule_name).strip()
        rule.condition_type = request.form.get('condition_type', rule.condition_type)
        rule.threshold = request.form.get('threshold', rule.threshold, type=int)
        rule.quantity = request.form.get('quantity', rule.quantity, type=int)
        rule.unit = request.form.get('unit', rule.unit).strip()
        rule.description = request.form.get('description', rule.description).strip()
        rule.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        if wants_json:
            return jsonify({
                'success': True,
                'message': f'Sanction rule "{rule.rule_name}" updated successfully!'
            })
        
        flash(f'Sanction rule "{rule.rule_name}" updated successfully!', 'success')
        return redirect(url_for('sanctions.list_rules'))
        
    except Exception as e:
        db.session.rollback()
        if wants_json:
            return jsonify({'success': False, 'message': str(e)}), 500
        flash(f'Error updating rule: {str(e)}', 'error')
        return redirect(url_for('sanctions.list_rules'))

@sanctions_bp.route('/toggle/<int:rule_id>', methods=['POST'])
@login_required
@staff_required
def toggle_rule(rule_id):
    """Toggle rule active status"""
    try:
        rule = SanctionRule.query.get_or_404(rule_id)
        rule.is_active = not rule.is_active
        rule.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        status = 'activated' if rule.is_active else 'deactivated'
        flash(f'Rule "{rule.rule_name}" {status} successfully!', 'success')
        return redirect(url_for('sanctions.list_rules'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error toggling rule: {str(e)}', 'error')
        return redirect(url_for('sanctions.list_rules'))

@sanctions_bp.route('/delete/<int:rule_id>', methods=['POST'])
@login_required
@staff_required
def delete_rule(rule_id):
    """Delete a sanction rule (Admin only)"""
    try:
        if not current_user.is_admin():
            flash('Admin privileges required to delete rules', 'error')
            return redirect(url_for('sanctions.list_rules'))
        
        rule = SanctionRule.query.get_or_404(rule_id)
        rule_name = rule.rule_name
        db.session.delete(rule)
        db.session.commit()
        
        flash(f'Sanction rule "{rule_name}" deleted successfully!', 'success')
        return redirect(url_for('sanctions.list_rules'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting rule: {str(e)}', 'error')
        return redirect(url_for('sanctions.list_rules'))

# ===== STUDENT SANCTIONS MANAGEMENT =====

@sanctions_bp.route('/records')
@login_required
@staff_required
def view_records():
    """View all student sanction records"""
    semester_filter = request.args.get('semester', '')
    year_filter = request.args.get('year', '')
    status_filter = request.args.get('status', '')
    student_filter = request.args.get('student', '')
    
    query = StudentSanction.query
    
    if semester_filter:
        query = query.filter(StudentSanction.semester == semester_filter)
    if year_filter:
        query = query.filter(StudentSanction.school_year == year_filter)
    if status_filter == 'active':
        query = query.filter(StudentSanction.is_active == True)
    elif status_filter == 'cleared':
        query = query.filter(StudentSanction.is_active == False)
    if student_filter:
        query = query.filter(StudentSanction.student_id.contains(student_filter))
    
    sanctions = query.order_by(StudentSanction.applied_at.desc()).all()
    
    # Get unique semesters and years for filters
    semesters = db.session.query(StudentSanction.semester).distinct().all()
    semesters = [s[0] for s in semesters]
    
    years = db.session.query(StudentSanction.school_year).distinct().all()
    years = [y[0] for y in years]
    
    return render_template('sanctions/records.html',
                         sanctions=sanctions,
                         semesters=semesters,
                         years=years,
                         semester_filter=semester_filter,
                         year_filter=year_filter,
                         status_filter=status_filter,
                         student_filter=student_filter)

@sanctions_bp.route('/apply', methods=['POST'])
@login_required
@staff_required
def apply_sanction():
    """Apply a sanction to a student"""
    wants_json = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    try:
        student_id = request.form.get('student_id', '').strip()
        rule_id = request.form.get('rule_id', type=int)
        reason = request.form.get('reason', '').strip()
        semester = request.form.get('semester') or get_current_semester()
        school_year = request.form.get('school_year') or get_current_school_year()
        
        if not student_id:
            raise ValueError('Student ID is required')
        if not reason:
            raise ValueError('Reason is required')
        
        # Verify student exists
        student = Student.query.get_or_404(student_id)
        
        # Get current staff ID
        current_staff_id = None
        if hasattr(current_user, 'staff_id'):
            current_staff_id = current_user.staff_id
        elif hasattr(current_user, 'role'):
            for staff in Staff.query.all():
                if staff.position and current_user.role and staff.position.lower() == current_user.role.lower():
                    current_staff_id = staff.staff_id
                    break
        
        sanction = StudentSanction(
            student_id=student_id,
            rule_id=rule_id,
            reason=reason,
            semester=semester,
            school_year=school_year,
            applied_by_staff_id=current_staff_id,
            is_active=True
        )
        
        db.session.add(sanction)
        db.session.commit()
        
        if wants_json:
            return jsonify({
                'success': True,
                'message': f'Sanction applied to {student.name}',
                'sanction_id': sanction.sanction_id
            })
        
        flash(f'Sanction applied to {student.name} successfully!', 'success')
        return redirect(url_for('sanctions.view_records'))
        
    except Exception as e:
        db.session.rollback()
        if wants_json:
            return jsonify({'success': False, 'message': str(e)}), 400
        flash(f'Error applying sanction: {str(e)}', 'error')
        return redirect(url_for('sanctions.view_records'))

@sanctions_bp.route('/clear/<int:sanction_id>', methods=['POST'])
@login_required
@staff_required
def clear_sanction(sanction_id):
    """Clear/inactivate a student sanction"""
    wants_json = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    try:
        sanction = StudentSanction.query.get_or_404(sanction_id)
        clearance_notes = request.form.get('clearance_notes', '').strip()
        
        # Get current staff ID
        current_staff_id = None
        if hasattr(current_user, 'staff_id'):
            current_staff_id = current_user.staff_id
        elif hasattr(current_user, 'role'):
            for staff in Staff.query.all():
                if staff.position and current_user.role and staff.position.lower() == current_user.role.lower():
                    current_staff_id = staff.staff_id
                    break
        
        sanction.is_active = False
        sanction.cleared_by_staff_id = current_staff_id
        sanction.cleared_at = datetime.utcnow()
        sanction.clearance_notes = clearance_notes
        
        db.session.commit()
        
        if wants_json:
            return jsonify({
                'success': True,
                'message': f'Sanction cleared for {sanction.student.name}'
            })
        
        flash(f'Sanction cleared for {sanction.student.name} successfully!', 'success')
        return redirect(url_for('sanctions.view_records'))
        
    except Exception as e:
        db.session.rollback()
        if wants_json:
            return jsonify({'success': False, 'message': str(e)}), 400
        flash(f'Error clearing sanction: {str(e)}', 'error')
        return redirect(url_for('sanctions.view_records'))
