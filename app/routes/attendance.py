from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required
from datetime import datetime, date as date_cls
from app import db
from app.models.attendance_session_model import AttendanceSession
from app.models.attendance_model import Attendance
from app.models.student_model import Student
from app.socket_events import (
    broadcast_session_added,
    broadcast_session_updated,
    broadcast_session_deleted,
    broadcast_attendance_timed_in,
)


# ✅ Only ONE Blueprint declaration
attendance_bp = Blueprint('attendance', __name__)

# -----------------------------
# HELPER FUNCTIONS
# -----------------------------
def _is_ajax(req) -> bool:
    return req.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in (req.headers.get('Accept') or '')

def _session_payload(s: AttendanceSession) -> dict:
    return {
        'id': s.id,
        'title': s.title,
        'date': s.date.isoformat(),
        'display_title': s.display_title(),
    }

def _redirect_with_flash(message: str, category: str = 'error'):
    flash(message, category)
    return redirect(url_for('attendance.list_sessions'))

# -----------------------------
# STUDENT PROFILE FETCH
# -----------------------------
@attendance_bp.route('/student-profile/<student_id>')
@login_required
def student_profile(student_id):
    student = Student.query.filter_by(student_id=student_id).first()
    if not student:
        return jsonify({'success': False, 'message': 'Student not found.'}), 404

    payload = {
        'student_id': student.student_id,
        'name': student.name,
        'course': student.course,
        'department': student.department,
        'contact_no': student.contact_no or '',
        'is_active': student.is_active,
    }
    return jsonify({'success': True, 'student': payload})


# -----------------------------
# LIST SESSIONS
# -----------------------------
@attendance_bp.route('/')
@login_required
def list_sessions():
    search = request.args.get('search', '', type=str).strip()
    date_str = request.args.get('date', '', type=str).strip()

    query = AttendanceSession.query
    if search:
        query = query.filter(AttendanceSession.title.contains(search))
    if date_str:
        try:
            d = datetime.strptime(date_str, '%Y-%m-%d').date()
            query = query.filter(AttendanceSession.date == d)
        except ValueError:
            flash('Invalid date format. Use YYYY-MM-DD.', 'error')

    sessions = query.order_by(AttendanceSession.date.desc(), AttendanceSession.id.desc()).all()
    return render_template('attendance/list.html', sessions=sessions, search=search, selected_date=date_str)


# -----------------------------
# SCAN-ONLY UI (optional convenience)
# -----------------------------
@attendance_bp.route('/scan')
@login_required
def scan_only():
    """
    A focused scan UI for attendance: pick a session (defaults to most recent),
    scan student IDs, and insert records.
    """
    session_id = request.args.get('session_id', type=int)
    sessions = AttendanceSession.query.order_by(AttendanceSession.date.desc(), AttendanceSession.id.desc()).all()
    if not sessions:
        flash('Create an attendance session first.', 'warning')
        return redirect(url_for('attendance.list_sessions'))

    # Default to the most recent session if none specified
    if session_id:
        current = AttendanceSession.query.get(session_id) or sessions[0]
    else:
        current = sessions[0]

    # Load a few recent records for context
    records = Attendance.query.filter_by(session_id=current.id).order_by(Attendance.time_in.desc()).limit(25).all()
    return render_template('attendance/scan.html', sessions=sessions, current=current, records=records)


# -----------------------------
# FULLSCREEN KIOSK (scan-only)
# -----------------------------
@attendance_bp.route('/kiosk')
@attendance_bp.route('/kiosk/<int:session_id>')
@login_required
def kiosk(session_id=None):
    """
    Minimal, fullscreen scan-only page for students to time-in.
    No side nav or tables; shows only session title, input, and feedback.
    """
    sessions = AttendanceSession.query.order_by(AttendanceSession.date.desc(), AttendanceSession.id.desc()).all()
    if not sessions:
        flash('Create an attendance session first.', 'warning')
        return redirect(url_for('attendance.list_sessions'))
    current = None
    if session_id:
        current = AttendanceSession.query.get(session_id)
    current = current or sessions[0]
    return render_template('attendance/kiosk.html', session=current)


# -----------------------------
# CREATE SESSION
# -----------------------------
@attendance_bp.route('/create', methods=['POST'])
@login_required
def create_session():
    is_ajax = _is_ajax(request)
    try:
        title = (request.form.get('title') or '').strip()
        date_str = (request.form.get('date') or '').strip()
        try:
            session_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else date_cls.today()
        except ValueError:
            msg = 'Invalid date format. Use YYYY-MM-DD.'
            if is_ajax:
                return jsonify({'success': False, 'message': msg}), 400
            flash(msg, 'error')
            return redirect(url_for('attendance.list_sessions'))

        if not title:
            title = session_date.strftime('%b %d, %Y')

        s = AttendanceSession(title=title, date=session_date)
        db.session.add(s)
        db.session.commit()

        try:
            broadcast_session_added(s)
        except Exception as e:
            current_app.logger.exception('Socket broadcast failed for session create: %s', e)

        if is_ajax:
            return jsonify({'success': True, 'session': _session_payload(s)})
        flash('Attendance session created successfully.', 'success')
        return redirect(url_for('attendance.list_sessions'))

    except Exception as e:
        db.session.rollback()
        msg = f'Error creating session: {str(e)}'
        if is_ajax:
            return jsonify({'success': False, 'message': msg}), 500
        flash(msg, 'error')
        return redirect(url_for('attendance.list_sessions'))


# -----------------------------
# EDIT SESSION
# -----------------------------
@attendance_bp.route('/<int:session_id>/edit', methods=['POST'])
@login_required
def edit_session(session_id):
    is_ajax = _is_ajax(request)
    s = AttendanceSession.query.get_or_404(session_id)
    try:
        title = (request.form.get('title') or '').strip()
        date_str = (request.form.get('date') or '').strip()

        if title:
            s.title = title
        if date_str:
            try:
                s.date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                msg = 'Invalid date format. Use YYYY-MM-DD.'
                if is_ajax:
                    return jsonify({'success': False, 'message': msg}), 400
                flash(msg, 'error')
                return redirect(url_for('attendance.list_sessions'))

        db.session.commit()

        try:
            broadcast_session_updated(s)
        except Exception as e:
            current_app.logger.warning('Socket broadcast failed for session update %s: %s', s.id, e)

        if is_ajax:
            return jsonify({'success': True, 'session': _session_payload(s)})
        flash('Attendance session updated successfully.', 'success')
        return redirect(url_for('attendance.list_sessions'))

    except Exception as e:
        db.session.rollback()
        msg = f'Error updating session: {str(e)}'
        if is_ajax:
            return jsonify({'success': False, 'message': msg}), 500
        flash(msg, 'error')
        return redirect(url_for('attendance.list_sessions'))


# -----------------------------
# DELETE SESSION
# -----------------------------
@attendance_bp.route('/<int:session_id>/delete', methods=['POST'])
@login_required
def delete_session(session_id):
    is_ajax = _is_ajax(request)
    s = AttendanceSession.query.get_or_404(session_id)
    try:
        db.session.delete(s)
        db.session.commit()
        try:
            broadcast_session_deleted(session_id)
        except Exception as e:
            current_app.logger.warning('Socket broadcast failed for session delete %s: %s', session_id, e)
        if is_ajax:
            return jsonify({'success': True})
        flash('Attendance session deleted successfully.', 'success')
        return redirect(url_for('attendance.list_sessions'))
    except Exception as e:
        db.session.rollback()
        msg = f'Error deleting session: {str(e)}'
        if is_ajax:
            return jsonify({'success': False, 'message': msg}), 500
        flash(msg, 'error')
        return redirect(url_for('attendance.list_sessions'))


# -----------------------------
# VIEW SESSION
# -----------------------------
@attendance_bp.route('/<int:session_id>')
@login_required
def view_session(session_id):
    s = AttendanceSession.query.get_or_404(session_id)
    records = Attendance.query.filter_by(session_id=session_id).order_by(Attendance.time_in.desc()).all()
    return render_template('attendance/session_detail.html', session=s, records=records)


# -----------------------------
# TIME-IN STUDENT
# -----------------------------
@attendance_bp.route('/<int:session_id>/time-in', methods=['POST'])
@login_required
def time_in(session_id):
    is_ajax = _is_ajax(request)
    s = AttendanceSession.query.get_or_404(session_id)
    try:
        student_id = (request.form.get('student_id') or '').strip()
        if not student_id:
            msg = 'Student ID is required.'
            return (jsonify({'success': False, 'message': msg}), 400) if is_ajax else _redirect_with_flash(msg, 'error')

        student = Student.query.filter_by(student_id=student_id).first()
        if not student or not student.is_active:
            msg = 'Student not found or inactive.'
            return (jsonify({'success': False, 'message': msg}), 404) if is_ajax else _redirect_with_flash(msg, 'error')

        att = Attendance.query.filter_by(student_id=student_id, session_id=session_id, date=s.date).first()
        if att:
            msg = 'Student already timed in for this session.'
            return (jsonify({'success': False, 'message': msg}), 409) if is_ajax else _redirect_with_flash(msg, 'error')

        att = Attendance(student_id=student_id, session_id=session_id, date=s.date)
        db.session.add(att)
        db.session.commit()

        try:
            broadcast_attendance_timed_in(att)
        except Exception as e:
            current_app.logger.warning('Socket broadcast failed for time-in %s/%s: %s', session_id, student_id, e)

        payload = {
            'id': att.id,
            'student_id': att.student_id,
            'student_name': student.name,
            'student_course': student.course,
            'session_id': att.session_id,
            'date': att.date.isoformat(),
            'time_in': att.time_in.strftime('%H:%M'),
        }
        if is_ajax:
            return jsonify({'success': True, 'attendance': payload})
        flash('Time-in recorded successfully.', 'success')
        return redirect(url_for('attendance.view_session', session_id=session_id))
    except Exception as e:
        db.session.rollback()
        msg = f'Error recording time-in: {str(e)}'
        if is_ajax:
            return jsonify({'success': False, 'message': msg}), 500
        flash(msg, 'error')
        return redirect(url_for('attendance.view_session', session_id=session_id))
