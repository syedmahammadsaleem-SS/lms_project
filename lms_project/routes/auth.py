"""
Authentication Routes
=====================
Handles: Register, Login, Logout
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from datetime import datetime
from extensions import db
from models import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """New user registration page"""
    if current_user.is_authenticated:
        return redirect_to_dashboard()

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        username  = request.form.get('username', '').strip().lower()
        email     = request.form.get('email', '').strip().lower()
        password  = request.form.get('password', '')
        confirm   = request.form.get('confirm_password', '')
        role      = request.form.get('role', 'student')

        # ── Validation ─────────────────────────────────────────────────────────
        errors = []

        if not all([full_name, username, email, password]):
            errors.append('All fields are required.')

        if len(username) < 3:
            errors.append('Username must be at least 3 characters.')

        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')

        if password != confirm:
            errors.append('Passwords do not match.')

        if role not in ['student', 'teacher']:
            errors.append('Invalid role selected.')

        if User.query.filter_by(username=username).first():
            errors.append('Username already taken.')

        if User.query.filter_by(email=email).first():
            errors.append('Email already registered.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register.html', form_data=request.form)

        # ── Create User ────────────────────────────────────────────────────────
        new_user = User(
            full_name = full_name,
            username  = username,
            email     = email,
            password  = generate_password_hash(password),
            role      = role,
            is_active = True
        )
        db.session.add(new_user)
        db.session.commit()

        flash(f'Account created! Welcome to EduFlow, {full_name}! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if current_user.is_authenticated:
        return redirect_to_dashboard()

    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash('Invalid email or password. Please try again.', 'danger')
            return render_template('auth/login.html', email=email)

        if not user.is_active:
            flash('Your account has been suspended. Contact admin.', 'warning')
            return render_template('auth/login.html')

        # ── Successful Login ───────────────────────────────────────────────────
        login_user(user, remember=remember)
        user.last_login = datetime.utcnow()
        db.session.commit()

        flash(f'Welcome back, {user.full_name}! 👋', 'success')

        # Redirect to the page they were trying to access, or dashboard
        next_page = request.args.get('next')
        if next_page:
            return redirect(next_page)
        return redirect_to_dashboard()

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Log out the current user"""
    name = current_user.full_name
    logout_user()
    flash(f'Goodbye, {name}! See you soon. 👋', 'info')
    return redirect(url_for('auth.login'))


def redirect_to_dashboard():
    """Sends user to the correct dashboard based on their role"""
    role_map = {
        'student': 'student.dashboard',
        'teacher': 'teacher.dashboard',
        'admin':   'admin.dashboard'
    }
    return redirect(url_for(role_map.get(current_user.role, 'main.index')))
