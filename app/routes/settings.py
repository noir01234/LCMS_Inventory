"""
Settings Routes
Handles system settings management (semester, school year, etc.)
"""
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, Response
from flask_login import login_required, current_user
from app import db, socketio
from app.models.system_settings_model import SystemSettings
from app.decorators import role_required

settings_bp = Blueprint('settings', __name__, url_prefix='/settings')

@settings_bp.route('/')
@login_required
@role_required(['admin', 'librarian', 'assistant_librarian'])
def index():
    """Display settings management page"""
    current_semester = SystemSettings.get_current_semester()
    current_school_year = SystemSettings.get_current_school_year()
    
    # Get last update info
    semester_setting = SystemSettings.query.filter_by(setting_key='current_semester').first()
    school_year_setting = SystemSettings.query.filter_by(setting_key='current_school_year').first()
    
    # Generate school year options
    import datetime
    current_year = datetime.datetime.now().year
    school_year_options = []
    for year in range(current_year - 2, current_year + 5):
        sy = f"{year}-{year + 1}"
        school_year_options.append(sy)
    
    return render_template('settings/manage.html',
                         current_semester=current_semester,
                         current_school_year=current_school_year,
                         school_year_options=school_year_options,
                         semester_setting=semester_setting,
                         school_year_setting=school_year_setting)

@settings_bp.route('/update-academic-period', methods=['POST'])
@login_required
@role_required(['admin', 'librarian', 'assistant_librarian'])
def update_academic_period():
    """Update current semester and school year - AJAX UPDATE"""
    print("[SETTINGS] Received POST /settings/update-academic-period")
    
    # Check if it's an AJAX request
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.accept_json
    
    semester = request.form.get('semester')
    school_year = request.form.get('school_year')
    print(f"[SETTINGS] Form values -> semester={semester}, school_year={school_year}")
    
    if not semester or not school_year:
        if is_ajax:
            return jsonify({'success': False, 'message': 'Both semester and school year are required'}), 400
        flash('Both semester and school year are required', 'danger')
        return redirect(url_for('settings.index'))
    
    # Validate semester
    valid_semesters = ['1st Semester', '2nd Semester', 'Summer']
    if semester not in valid_semesters:
        if is_ajax:
            return jsonify({'success': False, 'message': 'Invalid semester value'}), 400
        flash('Invalid semester value', 'danger')
        return redirect(url_for('settings.index'))
    
    # Determine actor ID
    if hasattr(current_user, 'admin_id'):
        admin_id = -current_user.admin_id  # negative to distinguish admin
    elif hasattr(current_user, 'staff_id'):
        admin_id = current_user.staff_id
    else:
        admin_id = None
    print(f"[SETTINGS] Actor resolution -> class={current_user.__class__.__name__} admin_id_field={getattr(current_user,'admin_id',None)} staff_id_field={getattr(current_user,'staff_id',None)} stored_actor_id={admin_id}")
    
    try:
        # Update settings in database
        SystemSettings.update_academic_period(semester, school_year, admin_id)
        print(f"[SETTINGS] Updated academic period to {semester} {school_year} by admin_id={admin_id}")
        
        # Force commit to ensure changes are saved
        db.session.commit()
        
        # Clear any SQLAlchemy query cache
        db.session.expire_all()
        
        # Emit real-time update via SocketIO to inventory system
        username = current_user.username if hasattr(current_user, 'username') else current_user.name
        socketio.emit('inventory_settings_updated', {
            'semester': semester,
            'school_year': school_year,
            'updated_by': username
        }, namespace='/')
        
        if is_ajax:
            return jsonify({
                'success': True,
                'message': f'Academic period successfully updated to {semester}, {school_year}',
                'semester': semester,
                'school_year': school_year
            })
        
        flash(f'✅ Academic period updated to {semester}, {school_year}', 'success')
    except Exception as e:
        db.session.rollback()
        print(f"[SETTINGS] Error: {e}")
        if is_ajax:
            return jsonify({'success': False, 'message': f'Error updating settings: {str(e)}'}), 500
        flash(f'❌ Error updating settings: {str(e)}', 'danger')
    
    # Redirect with cache-busting parameter
    import time
    return redirect(url_for('settings.index', _refresh=int(time.time())))

@settings_bp.route('/simple', methods=['GET'])
@login_required
@role_required(['admin', 'librarian', 'assistant_librarian'])
def simple_settings_form():
        """Very barebones form for debugging submission issues (no JS, no styling)"""
        current_semester = SystemSettings.get_current_semester()
        current_school_year = SystemSettings.get_current_school_year()
        html = f"""
        <h3>Simple Academic Period Update (Debug)</h3>
        <p>Current: <strong>{current_semester} / {current_school_year}</strong></p>
        <form method='POST' action='/settings/update-academic-period'>
            <label>Semester:
                <select name='semester'>
                    <option value='1st Semester'>1st Semester</option>
                    <option value='2nd Semester'>2nd Semester</option>
                    <option value='Summer'>Summer</option>
                </select>
            </label><br><br>
            <label>School Year:
                <input name='school_year' value='{current_school_year}' />
            </label><br><br>
            <button type='submit'>Submit Direct</button>
        </form>
        <p><a href='/settings'>Back to full settings page</a></p>
        """
        return Response(html, mimetype='text/html')

@settings_bp.route('/update-direct', methods=['GET'])
@login_required
@role_required(['admin', 'librarian', 'assistant_librarian'])
def update_direct_get():
        """Allows updating via query params for debugging: /settings/update-direct?semester=1st%20Semester&school_year=2025-2026"""
        semester = request.args.get('semester')
        school_year = request.args.get('school_year')
        if not semester or not school_year:
                return Response("Missing semester or school_year query parameters", status=400)
        valid_semesters = ['1st Semester', '2nd Semester', 'Summer']
        if semester not in valid_semesters:
                return Response("Invalid semester value", status=400)
        if hasattr(current_user, 'admin_id'):
            admin_id = -current_user.admin_id
        elif hasattr(current_user, 'staff_id'):
            admin_id = current_user.staff_id
        else:
            admin_id = None
        SystemSettings.update_academic_period(semester, school_year, admin_id)
        db.session.commit()
        db.session.expire_all()
        return Response(f"UPDATED OK -> {semester} / {school_year}", mimetype='text/plain')

@settings_bp.route('/api/current-period', methods=['GET'])
@login_required
def get_current_period():
    """API endpoint to get current academic period"""
    return jsonify({
        'semester': SystemSettings.get_current_semester(),
        'school_year': SystemSettings.get_current_school_year()
    })
