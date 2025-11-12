from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from app.models.staff_model import Admin, Staff
from app import db
from werkzeug.security import generate_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def portal():
	# System selection homepage
	if current_user.is_authenticated:
		return redirect(url_for('dashboard.dashboard'))
	return render_template('home.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
	if current_user.is_authenticated:
		return redirect(url_for('dashboard.dashboard'))

	roles = ['Admin', 'Librarian', 'Student Assistant', 'Librarian Assistant', 'Staff']

	if request.method == 'POST':
		identifier = (request.form.get('identifier') or '').strip()  # could be username or student_id or email
		password = (request.form.get('password') or '').strip()
		role = (request.form.get('role') or '').strip()
		remember = bool(request.form.get('remember'))

		if not identifier or not password or not role:
			flash('Identifier, password, and role are required.', 'error')
			return render_template('auth/login.html', roles=roles)

		# Find admin by username (simplified; extend for email later)
		admin = Admin.query.filter_by(username=identifier).first()
		if not admin:
			flash('Account not found.', 'error')
			return render_template('auth/login.html', roles=roles)

		if not admin.is_active:
			flash('Account is inactive.', 'error')
			return render_template('auth/login.html', roles=roles)

		if not admin.check_password(password):
			flash('Invalid password.', 'error')
			return render_template('auth/login.html', roles=roles)

		# Ensure stored role matches selected (or update if blank)
		if admin.role and admin.role.lower() != role.lower():
			flash('Role mismatch for this account.', 'error')
			return render_template('auth/login.html', roles=roles)
		if not admin.role:
			admin.role = role
			db.session.commit()

		login_user(admin, remember=remember)
		flash(f'Welcome, {admin.name}!', 'success')
		return redirect(url_for('dashboard.dashboard'))

	return render_template('auth/login.html', roles=roles)

@auth_bp.route('/logout')
@login_required
def logout():
	logout_user()
	flash('Logged out successfully.', 'info')
	return redirect(url_for('auth.login'))

