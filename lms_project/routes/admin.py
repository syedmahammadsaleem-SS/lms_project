"""
Admin Routes
============
User management, course oversight, system reports, category management
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime
from extensions import db
from models import User, Course, Enrollment, Category, Notification, QuizAttempt

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator: only admins can access these routes"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with system overview"""
    total_users    = User.query.count()
    total_students = User.query.filter_by(role='student').count()
    total_teachers = User.query.filter_by(role='teacher').count()
    total_courses  = Course.query.count()
    published_courses = Course.query.filter_by(is_published=True).count()
    total_enrollments = Enrollment.query.count()

    # Recent users
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()

    # Recent courses
    recent_courses = Course.query.order_by(Course.created_at.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_students=total_students,
                           total_teachers=total_teachers,
                           total_courses=total_courses,
                           published_courses=published_courses,
                           total_enrollments=total_enrollments,
                           recent_users=recent_users,
                           recent_courses=recent_courses)


# ─── USER MANAGEMENT ──────────────────────────────────────────────────────────

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """List all users"""
    role   = request.args.get('role', '')
    search = request.args.get('q', '')
    page   = request.args.get('page', 1, type=int)

    query = User.query
    if role:
        query = query.filter_by(role=role)
    if search:
        query = query.filter(
            db.or_(
                User.full_name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.username.ilike(f'%{search}%')
            )
        )

    users_paginated = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    return render_template('admin/users.html',
                           users=users_paginated,
                           role_filter=role,
                           search=search)


@admin_bp.route('/user/<int:user_id>/toggle-status', methods=['POST'])
@login_required
@admin_required
def toggle_user_status(user_id):
    """Block or unblock a user"""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot change your own status.', 'warning')
        return redirect(url_for('admin.users'))

    user.is_active = not user.is_active
    db.session.commit()
    status = 'activated' if user.is_active else 'suspended'
    flash(f'User {user.full_name} has been {status}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/user/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Delete a user account"""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'warning')
        return redirect(url_for('admin.users'))

    db.session.delete(user)
    db.session.commit()
    flash(f'User {user.full_name} deleted.', 'info')
    return redirect(url_for('admin.users'))


@admin_bp.route('/user/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_user():
    """Admin creates a new user"""
    if request.method == 'POST':
        from werkzeug.security import generate_password_hash

        full_name = request.form.get('full_name')
        username  = request.form.get('username')
        email     = request.form.get('email')
        password  = request.form.get('password')
        role      = request.form.get('role', 'student')

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('admin/create_user.html')

        user = User(
            full_name=full_name,
            username=username,
            email=email,
            password=generate_password_hash(password),
            role=role,
            is_active=True
        )
        db.session.add(user)
        db.session.commit()
        flash(f'User {full_name} created as {role}.', 'success')
        return redirect(url_for('admin.users'))

    return render_template('admin/create_user.html')


# ─── COURSE MANAGEMENT ────────────────────────────────────────────────────────

@admin_bp.route('/courses')
@login_required
@admin_required
def courses():
    """List all courses"""
    page = request.args.get('page', 1, type=int)
    courses_paginated = Course.query.order_by(
        Course.created_at.desc()
    ).paginate(page=page, per_page=15, error_out=False)

    return render_template('admin/courses.html', courses=courses_paginated)


@admin_bp.route('/course/<int:course_id>/toggle-publish', methods=['POST'])
@login_required
@admin_required
def toggle_course_publish(course_id):
    """Publish or unpublish a course"""
    course = Course.query.get_or_404(course_id)
    course.is_published = not course.is_published
    db.session.commit()
    status = 'published' if course.is_published else 'unpublished'
    flash(f'Course "{course.title}" {status}.', 'success')
    return redirect(url_for('admin.courses'))


@admin_bp.route('/course/<int:course_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_course(course_id):
    """Delete a course"""
    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()
    flash('Course deleted.', 'info')
    return redirect(url_for('admin.courses'))


# ─── CATEGORY MANAGEMENT ──────────────────────────────────────────────────────

@admin_bp.route('/categories')
@login_required
@admin_required
def categories():
    """Manage course categories"""
    cats = Category.query.all()
    return render_template('admin/categories.html', categories=cats)


@admin_bp.route('/category/add', methods=['POST'])
@login_required
@admin_required
def add_category():
    """Add a new category"""
    name = request.form.get('name', '').strip()
    icon = request.form.get('icon', '📚')
    desc = request.form.get('description', '')

    if not name:
        flash('Category name is required.', 'danger')
        return redirect(url_for('admin.categories'))

    if Category.query.filter_by(name=name).first():
        flash('Category already exists.', 'warning')
        return redirect(url_for('admin.categories'))

    cat = Category(name=name, icon=icon, description=desc)
    db.session.add(cat)
    db.session.commit()
    flash(f'Category "{name}" added!', 'success')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/category/<int:cat_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_category(cat_id):
    """Delete a category"""
    cat = Category.query.get_or_404(cat_id)
    db.session.delete(cat)
    db.session.commit()
    flash(f'Category deleted.', 'info')
    return redirect(url_for('admin.categories'))


# ─── ANNOUNCEMENTS ────────────────────────────────────────────────────────────

@admin_bp.route('/announce', methods=['GET', 'POST'])
@login_required
@admin_required
def announce():
    """Send announcement to all users or specific role"""
    if request.method == 'POST':
        title    = request.form.get('title')
        message  = request.form.get('message')
        target   = request.form.get('target', 'all')  # all, student, teacher

        query = User.query.filter_by(is_active=True)
        if target != 'all':
            query = query.filter_by(role=target)

        users = query.all()
        for user in users:
            notif = Notification(
                user_id=user.id,
                title=f'📢 {title}',
                message=message,
                icon='📢'
            )
            db.session.add(notif)

        db.session.commit()
        flash(f'Announcement sent to {len(users)} users!', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/announce.html')


# ─── REPORTS ──────────────────────────────────────────────────────────────────

@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    """System activity reports"""
    # Top courses by enrollment
    top_courses = db.session.query(
        Course, db.func.count(Enrollment.id).label('enroll_count')
    ).join(Enrollment).group_by(Course.id).order_by(
        db.desc('enroll_count')
    ).limit(10).all()

    # Quiz pass rates
    quiz_stats = db.session.query(
        db.func.count(QuizAttempt.id).label('total'),
        db.func.sum(db.case((QuizAttempt.is_passed == True, 1), else_=0)).label('passed')
    ).first()

    return render_template('admin/reports.html',
                           top_courses=top_courses,
                           quiz_stats=quiz_stats)
