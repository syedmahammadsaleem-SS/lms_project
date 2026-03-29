"""
Main Routes - Public Pages
===========================
Homepage, course browsing, course detail view
"""

from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import current_user
from models import Course, Category, Review
from extensions import db

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Homepage - shows featured courses and categories"""
    featured_courses = Course.query.filter_by(
        is_published=True, is_active=True
    ).order_by(Course.created_at.desc()).limit(6).all()

    categories = Category.query.all()

    stats = {
        'total_courses': Course.query.filter_by(is_published=True).count(),
        'total_students': db.session.execute(
            db.text("SELECT COUNT(DISTINCT student_id) FROM enrollments")
        ).scalar() or 0,
        'total_teachers': db.session.execute(
            db.text("SELECT COUNT(*) FROM users WHERE role='teacher'")
        ).scalar() or 0,
    }

    return render_template('main/index.html',
                           featured_courses=featured_courses,
                           categories=categories,
                           stats=stats)


@main_bp.route('/courses')
def courses():
    """Browse all published courses with search and filter"""
    search      = request.args.get('q', '')
    category_id = request.args.get('category', type=int)
    level       = request.args.get('level', '')
    page        = request.args.get('page', 1, type=int)

    query = Course.query.filter_by(is_published=True, is_active=True)

    if search:
        query = query.filter(Course.title.ilike(f'%{search}%'))

    if category_id:
        query = query.filter_by(category_id=category_id)

    if level:
        query = query.filter_by(level=level)

    courses_paginated = query.order_by(Course.created_at.desc()).paginate(
        page=page, per_page=9, error_out=False
    )

    categories = Category.query.all()

    return render_template('main/courses.html',
                           courses=courses_paginated,
                           categories=categories,
                           search=search,
                           selected_category=category_id,
                           selected_level=level)


@main_bp.route('/course/<int:course_id>')
def course_detail(course_id):
    """Public course detail/preview page"""
    course   = Course.query.get_or_404(course_id)
    reviews  = Review.query.filter_by(course_id=course_id).order_by(
        Review.created_at.desc()
    ).limit(10).all()

    is_enrolled = False
    if current_user.is_authenticated:
        is_enrolled = current_user.is_enrolled_in(course_id)

    return render_template('main/course_detail.html',
                           course=course,
                           reviews=reviews,
                           is_enrolled=is_enrolled)
