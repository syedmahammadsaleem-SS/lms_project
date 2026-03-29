"""
Teacher Routes
==============
Course management, lesson upload, quiz creation, assignment grading
"""

import os
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import (Course, Category, Lesson, Quiz, Question, Assignment,
                    Enrollment, Submission, Notification, QuizAttempt, User)

teacher_bp = Blueprint('teacher', __name__)


def teacher_required(f):
    """Decorator: only teachers (and admins) can access these routes"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if current_user.role not in ['teacher', 'admin']:
            flash('Access denied. Teachers only.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def save_file(file, subfolder):
    """Save uploaded file and return the filename"""
    filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
    filename = timestamp + filename
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], subfolder, filename)
    file.save(path)
    return filename


@teacher_bp.route('/dashboard')
@login_required
@teacher_required
def dashboard():
    """Teacher dashboard"""
    if current_user.role == 'teacher':
        courses = Course.query.filter_by(teacher_id=current_user.id).all()
    else:
        courses = Course.query.all()

    total_students = 0
    for course in courses:
        total_students += course.student_count

    total_courses = len(courses)
    published = sum(1 for c in courses if c.is_published)

    # Recent enrollments
    course_ids = [c.id for c in courses]
    recent_enrollments = []
    if course_ids:
        recent_enrollments = Enrollment.query.filter(
            Enrollment.course_id.in_(course_ids)
        ).order_by(Enrollment.enrolled_at.desc()).limit(8).all()

    return render_template('teacher/dashboard.html',
                           courses=courses,
                           total_students=total_students,
                           total_courses=total_courses,
                           published=published,
                           recent_enrollments=recent_enrollments)


# ─── COURSE CRUD ──────────────────────────────────────────────────────────────

@teacher_bp.route('/course/create', methods=['GET', 'POST'])
@login_required
@teacher_required
def create_course():
    """Create a new course"""
    categories = Category.query.all()

    if request.method == 'POST':
        title       = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        level       = request.form.get('level', 'Beginner')
        category_id = request.form.get('category_id', type=int)

        if not title or not description:
            flash('Title and description are required.', 'danger')
            return render_template('teacher/create_course.html', categories=categories)

        thumbnail = 'default_course.png'
        if 'thumbnail' in request.files:
            file = request.files['thumbnail']
            if file and file.filename:
                thumbnail = save_file(file, 'images')

        course = Course(
            title=title,
            description=description,
            level=level,
            category_id=category_id,
            teacher_id=current_user.id,
            thumbnail=thumbnail,
            is_published=False
        )
        db.session.add(course)
        db.session.commit()

        flash(f'Course "{title}" created! Now add lessons.', 'success')
        return redirect(url_for('teacher.manage_course', course_id=course.id))

    return render_template('teacher/create_course.html', categories=categories)


@teacher_bp.route('/course/<int:course_id>')
@login_required
@teacher_required
def manage_course(course_id):
    """Course management page for teacher"""
    course = Course.query.get_or_404(course_id)

    # Security: teacher can only manage their own courses
    if current_user.role == 'teacher' and course.teacher_id != current_user.id:
        flash('You can only manage your own courses.', 'danger')
        return redirect(url_for('teacher.dashboard'))

    lessons     = Lesson.query.filter_by(course_id=course_id).order_by(Lesson.order_num).all()
    quizzes     = Quiz.query.filter_by(course_id=course_id).all()
    assignments = Assignment.query.filter_by(course_id=course_id).all()
    enrollments = Enrollment.query.filter_by(course_id=course_id).all()

    return render_template('teacher/manage_course.html',
                           course=course,
                           lessons=lessons,
                           quizzes=quizzes,
                           assignments=assignments,
                           enrollments=enrollments)


@teacher_bp.route('/course/<int:course_id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_course(course_id):
    """Edit course details"""
    course = Course.query.get_or_404(course_id)
    categories = Category.query.all()

    if current_user.role == 'teacher' and course.teacher_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('teacher.dashboard'))

    if request.method == 'POST':
        course.title = request.form.get('title', course.title).strip()
        course.description = request.form.get('description', course.description).strip()
        course.level = request.form.get('level', course.level)
        course.category_id = request.form.get('category_id', type=int)
        course.is_published = request.form.get('is_published') == 'on'

        if 'thumbnail' in request.files:
            file = request.files['thumbnail']
            if file and file.filename:
                course.thumbnail = save_file(file, 'images')

        db.session.commit()
        flash('Course updated successfully!', 'success')
        return redirect(url_for('teacher.manage_course', course_id=course_id))

    return render_template('teacher/edit_course.html', course=course, categories=categories)


@teacher_bp.route('/course/<int:course_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_course(course_id):
    """Delete a course"""
    course = Course.query.get_or_404(course_id)
    if current_user.role == 'teacher' and course.teacher_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('teacher.dashboard'))

    db.session.delete(course)
    db.session.commit()
    flash('Course deleted.', 'info')
    return redirect(url_for('teacher.dashboard'))


# ─── LESSON CRUD ──────────────────────────────────────────────────────────────

@teacher_bp.route('/course/<int:course_id>/lesson/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_lesson(course_id):
    """Add a lesson to a course"""
    course = Course.query.get_or_404(course_id)

    if request.method == 'POST':
        title       = request.form.get('title', '').strip()
        description = request.form.get('description', '')
        content     = request.form.get('content', '')
        duration    = request.form.get('duration', 0, type=int)

        lesson_count = Lesson.query.filter_by(course_id=course_id).count()

        lesson = Lesson(
            course_id=course_id,
            title=title,
            description=description,
            content=content,
            duration=duration,
            order_num=lesson_count + 1
        )

        # Handle video upload
        if 'video' in request.files:
            video = request.files['video']
            if video and video.filename:
                lesson.video_url = save_file(video, 'videos')

        # Handle PDF upload
        if 'pdf' in request.files:
            pdf = request.files['pdf']
            if pdf and pdf.filename:
                lesson.pdf_url = save_file(pdf, 'pdfs')

        db.session.add(lesson)
        db.session.commit()

        # Notify enrolled students
        enrollments = Enrollment.query.filter_by(course_id=course_id).all()
        for enrollment in enrollments:
            notif = Notification(
                user_id=enrollment.student_id,
                title='New Lesson Added! 📖',
                message=f'"{title}" has been added to {course.title}.',
                icon='📖',
                link=url_for('student.lesson_view', lesson_id=lesson.id)
            )
            db.session.add(notif)
        db.session.commit()

        flash(f'Lesson "{title}" added successfully!', 'success')
        return redirect(url_for('teacher.manage_course', course_id=course_id))

    return render_template('teacher/add_lesson.html', course=course)


@teacher_bp.route('/lesson/<int:lesson_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_lesson(lesson_id):
    """Delete a lesson"""
    lesson = Lesson.query.get_or_404(lesson_id)
    course_id = lesson.course_id
    db.session.delete(lesson)
    db.session.commit()
    flash('Lesson deleted.', 'info')
    return redirect(url_for('teacher.manage_course', course_id=course_id))


# ─── QUIZ CRUD ────────────────────────────────────────────────────────────────

@teacher_bp.route('/course/<int:course_id>/quiz/create', methods=['GET', 'POST'])
@login_required
@teacher_required
def create_quiz(course_id):
    """Create a quiz for a course"""
    course = Course.query.get_or_404(course_id)

    if request.method == 'POST':
        quiz = Quiz(
            course_id=course_id,
            title=request.form.get('title'),
            description=request.form.get('description', ''),
            time_limit=request.form.get('time_limit', 30, type=int),
            pass_score=request.form.get('pass_score', 60, type=int)
        )
        db.session.add(quiz)
        db.session.commit()

        flash('Quiz created! Now add questions.', 'success')
        return redirect(url_for('teacher.manage_quiz', quiz_id=quiz.id))

    return render_template('teacher/create_quiz.html', course=course)


@teacher_bp.route('/quiz/<int:quiz_id>')
@login_required
@teacher_required
def manage_quiz(quiz_id):
    """Manage quiz questions"""
    quiz = Quiz.query.get_or_404(quiz_id)
    questions = Question.query.filter_by(quiz_id=quiz_id).all()
    return render_template('teacher/manage_quiz.html', quiz=quiz, questions=questions)


@teacher_bp.route('/quiz/<int:quiz_id>/question/add', methods=['POST'])
@login_required
@teacher_required
def add_question(quiz_id):
    """Add a question to a quiz"""
    quiz = Quiz.query.get_or_404(quiz_id)

    question = Question(
        quiz_id=quiz_id,
        question_text=request.form.get('question_text'),
        option_a=request.form.get('option_a'),
        option_b=request.form.get('option_b'),
        option_c=request.form.get('option_c'),
        option_d=request.form.get('option_d'),
        correct_option=request.form.get('correct_option'),
        explanation=request.form.get('explanation', ''),
        marks=request.form.get('marks', 1, type=int)
    )
    db.session.add(question)
    db.session.commit()

    flash('Question added!', 'success')
    return redirect(url_for('teacher.manage_quiz', quiz_id=quiz_id))


@teacher_bp.route('/question/<int:question_id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_question(question_id):
    """Delete a question"""
    question = Question.query.get_or_404(question_id)
    quiz_id = question.quiz_id
    db.session.delete(question)
    db.session.commit()
    flash('Question deleted.', 'info')
    return redirect(url_for('teacher.manage_quiz', quiz_id=quiz_id))


# ─── ASSIGNMENT CRUD ──────────────────────────────────────────────────────────

@teacher_bp.route('/course/<int:course_id>/assignment/create', methods=['GET', 'POST'])
@login_required
@teacher_required
def create_assignment(course_id):
    """Create an assignment"""
    course = Course.query.get_or_404(course_id)

    if request.method == 'POST':
        due_str = request.form.get('due_date')
        due_date = datetime.strptime(due_str, '%Y-%m-%dT%H:%M') if due_str else None

        assignment = Assignment(
            course_id=course_id,
            title=request.form.get('title'),
            description=request.form.get('description'),
            due_date=due_date,
            max_marks=request.form.get('max_marks', 100, type=int)
        )
        db.session.add(assignment)
        db.session.commit()

        flash('Assignment created!', 'success')
        return redirect(url_for('teacher.manage_course', course_id=course_id))

    return render_template('teacher/create_assignment.html', course=course)


@teacher_bp.route('/assignment/<int:assignment_id>/submissions')
@login_required
@teacher_required
def view_submissions(assignment_id):
    """View all submissions for an assignment"""
    assignment = Assignment.query.get_or_404(assignment_id)
    submissions = Submission.query.filter_by(assignment_id=assignment_id).all()
    return render_template('teacher/submissions.html',
                           assignment=assignment,
                           submissions=submissions)


@teacher_bp.route('/submission/<int:submission_id>/grade', methods=['POST'])
@login_required
@teacher_required
def grade_submission(submission_id):
    """Grade a student's assignment"""
    submission = Submission.query.get_or_404(submission_id)
    submission.marks_obtained = request.form.get('marks', type=float)
    submission.feedback = request.form.get('feedback', '')
    submission.is_graded = True
    submission.graded_at = datetime.utcnow()

    # Notify student
    student = User.query.get(submission.student_id)
    notif = Notification(
        user_id=submission.student_id,
        title='Assignment Graded! 📝',
        message=f'Your submission for "{submission.assignment.title}" has been graded. Marks: {submission.marks_obtained}/{submission.assignment.max_marks}',
        icon='📝'
    )
    db.session.add(notif)
    db.session.commit()

    flash('Submission graded!', 'success')
    return redirect(url_for('teacher.view_submissions',
                             assignment_id=submission.assignment_id))


@teacher_bp.route('/course/<int:course_id>/students')
@login_required
@teacher_required
def student_progress(course_id):
    """View all student progress for a course"""
    course = Course.query.get_or_404(course_id)
    enrollments = Enrollment.query.filter_by(course_id=course_id).all()
    return render_template('teacher/student_progress.html',
                           course=course,
                           enrollments=enrollments)
