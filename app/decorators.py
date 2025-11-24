from functools import wraps
from flask import jsonify, flash, redirect, url_for, request
from flask_login import current_user


def _is_ajax(req) -> bool:
    return req.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in (req.headers.get('Accept') or '')


def admin_required(f):
    """Decorator for routes that require Admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            message = 'Access denied. Admin privileges required.'
            if _is_ajax(request):
                return jsonify({'success': False, 'message': message}), 403
            flash(message, 'error')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function


def librarian_or_admin_required(f):
    """Decorator for routes that require Librarian or Admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('auth.login'))
        
        if not (current_user.is_admin() or current_user.is_librarian()):
            message = 'Access denied. Librarian or Admin privileges required.'
            if _is_ajax(request):
                return jsonify({'success': False, 'message': message}), 403
            flash(message, 'error')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function


def can_manage_students_required(f):
    """Decorator for routes that require student management permission"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('auth.login'))
        
        if not current_user.can_manage_students():
            message = 'Access denied. You do not have permission to manage students.'
            if _is_ajax(request):
                return jsonify({'success': False, 'message': message}), 403
            flash(message, 'error')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function


def can_manage_books_required(f):
    """Decorator for routes that require book management permission"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('auth.login'))
        
        if not current_user.can_manage_books():
            message = 'Access denied. You do not have permission to manage books.'
            if _is_ajax(request):
                return jsonify({'success': False, 'message': message}), 403
            flash(message, 'error')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function


def can_view_reports_required(f):
    """Decorator for routes that require report viewing permission"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('auth.login'))
        
        if not current_user.can_view_reports():
            message = 'Access denied. You do not have permission to view reports.'
            if _is_ajax(request):
                return jsonify({'success': False, 'message': message}), 403
            flash(message, 'error')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function


def role_required(roles):
    """
    Decorator for routes that require specific roles
    Args:
        roles: List of allowed role strings (e.g., ['admin', 'librarian'])
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in to access this page.', 'error')
                return redirect(url_for('auth.login'))
            
            # Normalize role to lowercase for comparison
            user_role = current_user.role.lower() if hasattr(current_user, 'role') and current_user.role else None
            
            # Convert roles list to lowercase for case-insensitive comparison
            allowed_roles = [r.lower() for r in roles]
            
            if user_role not in allowed_roles:
                message = f'Access denied. This page requires one of these roles: {", ".join(roles)}.'
                if _is_ajax(request):
                    return jsonify({'success': False, 'message': message}), 403
                flash(message, 'error')
                return redirect(url_for('dashboard.index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator
