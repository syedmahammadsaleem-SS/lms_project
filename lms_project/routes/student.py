"""
Student Routes
==============
Dashboard, enrollment, lesson access, quizzes, assignments, certificates
"""

import json
import random
import string
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import (Course, Enrollment, Lesson, LessonProgress, Quiz, Question,
                    QuizAttempt, Assignment, Submission, Review, Notification,
                    Certificate, Category)

student_bp = Blueprint('student', __name__)


def student_required(f):
    """Decorator: only students can access these routes"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if current_user.role not in ['student', 'admin']:
            flash('Access denied. Students only.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    """Student's main dashboard"""
    enrollments = Enrollment.query.filter_by(student_id=current_user.id).all()

    # Get enrolled courses with progress
    enrolled_courses = []
    for enroll in enrollments:
        enrolled_courses.append({
            'course': enroll.course,
            'progress': enroll.progress_percent,
            'enrolled_at': enroll.enrolled_at,
            'is_completed': enroll.is_completed
        })

    # Stats
    completed = sum(1 for e in enrollments if e.is_completed)
    in_progress = len(enrollments) - completed

    # Recent notifications
    notifications = Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).order_by(Notification.created_at.desc()).limit(5).all()

    # Recent quiz attempts
    recent_attempts = QuizAttempt.query.filter_by(
        student_id=current_user.id
    ).order_by(QuizAttempt.submitted_at.desc()).limit(5).all()

    return render_template('student/dashboard.html',
                           enrolled_courses=enrolled_courses,
                           completed=completed,
                           in_progress=in_progress,
                           notifications=notifications,
                           recent_attempts=recent_attempts)


@student_bp.route('/enroll/<int:course_id>', methods=['POST'])
@login_required
@student_required
def enroll(course_id):
    """Enroll a student in a course"""
    course = Course.query.get_or_404(course_id)

    if not course.is_published:
        flash('This course is not available for enrollment.', 'warning')
        return redirect(url_for('main.course_detail', course_id=course_id))

    existing = Enrollment.query.filter_by(
        student_id=current_user.id, course_id=course_id
    ).first()

    if existing:
        flash('You are already enrolled in this course.', 'info')
        return redirect(url_for('student.course_view', course_id=course_id))

    # Create enrollment
    enrollment = Enrollment(student_id=current_user.id, course_id=course_id)
    db.session.add(enrollment)

    # Send notification
    notif = Notification(
        user_id=current_user.id,
        title='Enrollment Successful! 🎉',
        message=f'You have successfully enrolled in "{course.title}". Start learning now!',
        icon='📚',
        link=url_for('student.course_view', course_id=course_id)
    )
    db.session.add(notif)
    db.session.commit()

    flash(f'Successfully enrolled in "{course.title}"! 🎉', 'success')
    return redirect(url_for('student.course_view', course_id=course_id))


@student_bp.route('/course/<int:course_id>')
@login_required
@student_required
def course_view(course_id):
    """Student's course learning page with all lessons"""
    course = Course.query.get_or_404(course_id)
    enrollment = Enrollment.query.filter_by(
        student_id=current_user.id, course_id=course_id
    ).first()

    if not enrollment and current_user.role != 'admin':
        flash('You need to enroll in this course first.', 'warning')
        return redirect(url_for('main.course_detail', course_id=course_id))

    # Get lessons and their completion status
    lessons = Lesson.query.filter_by(course_id=course_id).order_by(Lesson.order_num).all()
    lesson_status = {}
    for lesson in lessons:
        prog = LessonProgress.query.filter_by(
            student_id=current_user.id, lesson_id=lesson.id
        ).first()
        lesson_status[lesson.id] = prog.is_completed if prog else False

    quizzes = Quiz.query.filter_by(course_id=course_id, is_active=True).all()
    assignments = Assignment.query.filter_by(course_id=course_id).all()

    # Check which assignments are submitted
    submitted_assignments = {
        s.assignment_id for s in Submission.query.filter_by(
            student_id=current_user.id
        ).filter(
            Submission.assignment_id.in_([a.id for a in assignments])
        ).all()
    }

    return render_template('student/course_view.html',
                           course=course,
                           lessons=lessons,
                           lesson_status=lesson_status,
                           quizzes=quizzes,
                           assignments=assignments,
                           enrollment=enrollment,
                           submitted_assignments=submitted_assignments)


@student_bp.route('/lesson/<int:lesson_id>')
@login_required
@student_required
def lesson_view(lesson_id):
    """View a specific lesson"""
    lesson = Lesson.query.get_or_404(lesson_id)
    course = lesson.course

    # Check enrollment
    enrollment = Enrollment.query.filter_by(
        student_id=current_user.id, course_id=course.id
    ).first()
    if not enrollment and current_user.role != 'admin':
        flash('Enroll in this course to access lessons.', 'warning')
        return redirect(url_for('main.course_detail', course_id=course.id))

    # Get all lessons for sidebar navigation
    all_lessons = Lesson.query.filter_by(course_id=course.id).order_by(Lesson.order_num).all()

    # Lesson completion status
    progress = LessonProgress.query.filter_by(
        student_id=current_user.id, lesson_id=lesson_id
    ).first()
    is_completed = progress.is_completed if progress else False

    return render_template('student/lesson_view.html',
                           lesson=lesson,
                           course=course,
                           all_lessons=all_lessons,
                           is_completed=is_completed)


@student_bp.route('/lesson/<int:lesson_id>/complete', methods=['POST'])
@login_required
@student_required
def mark_complete(lesson_id):
    """Mark a lesson as completed"""
    lesson = Lesson.query.get_or_404(lesson_id)
    enrollment = Enrollment.query.filter_by(
        student_id=current_user.id, course_id=lesson.course_id
    ).first()

    if not enrollment:
        return jsonify({'error': 'Not enrolled'}), 403

    # Create or update progress
    progress = LessonProgress.query.filter_by(
        student_id=current_user.id, lesson_id=lesson_id
    ).first()

    if not progress:
        progress = LessonProgress(student_id=current_user.id, lesson_id=lesson_id)
        db.session.add(progress)

    progress.is_completed = True
    progress.completed_at = datetime.utcnow()
    db.session.commit()

    # Update enrollment progress %
    enrollment.update_progress()

    # Check if course completed → issue certificate
    if enrollment.is_completed:
        existing_cert = Certificate.query.filter_by(
            student_id=current_user.id, course_id=lesson.course_id
        ).first()
        if not existing_cert:
            cert_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
            cert = Certificate(
                student_id=current_user.id,
                course_id=lesson.course_id,
                cert_code=cert_code
            )
            db.session.add(cert)

            notif = Notification(
                user_id=current_user.id,
                title='🏆 Course Completed!',
                message=f'Congratulations! You completed "{lesson.course.title}". Your certificate is ready!',
                icon='🏆',
                link=url_for('student.certificates')
            )
            db.session.add(notif)
            db.session.commit()

    return jsonify({
        'success': True,
        'progress': enrollment.progress_percent,
        'is_course_completed': enrollment.is_completed
    })


@student_bp.route('/quiz/<int:quiz_id>')
@login_required
@student_required
def take_quiz(quiz_id):
    """Take a quiz"""
    quiz = Quiz.query.get_or_404(quiz_id)

    # Check if already attempted
    attempt = QuizAttempt.query.filter_by(
        student_id=current_user.id, quiz_id=quiz_id
    ).first()

    # Check enrollment
    enrollment = Enrollment.query.filter_by(
        student_id=current_user.id, course_id=quiz.course_id
    ).first()
    if not enrollment and current_user.role != 'admin':
        flash('Enroll in the course to take quizzes.', 'warning')
        return redirect(url_for('main.index'))

    questions = Question.query.filter_by(quiz_id=quiz_id).all()

    return render_template('student/quiz.html',
                           quiz=quiz,
                           questions=questions,
                           previous_attempt=attempt)


@student_bp.route('/quiz/<int:quiz_id>/submit', methods=['POST'])
@login_required
@student_required
def submit_quiz(quiz_id):
    """Submit quiz answers and calculate score"""
    quiz = Quiz.query.get_or_404(quiz_id)
    questions = Question.query.filter_by(quiz_id=quiz_id).all()

    score = 0
    total_marks = sum(q.marks for q in questions)
    answers = {}

    for question in questions:
        chosen = request.form.get(f'q_{question.id}', '')
        answers[str(question.id)] = chosen
        if chosen == question.correct_option:
            score += question.marks

    percentage = round((score / total_marks) * 100, 1) if total_marks > 0 else 0
    is_passed = percentage >= quiz.pass_score

    # Remove old attempt if exists
    old = QuizAttempt.query.filter_by(student_id=current_user.id, quiz_id=quiz_id).first()
    if old:
        db.session.delete(old)

    attempt = QuizAttempt(
        student_id=current_user.id,
        quiz_id=quiz_id,
        score=score,
        total_marks=total_marks,
        percentage=percentage,
        is_passed=is_passed,
        answers=json.dumps(answers)
    )
    db.session.add(attempt)
    db.session.commit()

    return redirect(url_for('student.quiz_result', quiz_id=quiz_id))


@student_bp.route('/quiz/<int:quiz_id>/result')
@login_required
@student_required
def quiz_result(quiz_id):
    """Show quiz result with detailed breakdown"""
    quiz = Quiz.query.get_or_404(quiz_id)
    attempt = QuizAttempt.query.filter_by(
        student_id=current_user.id, quiz_id=quiz_id
    ).first_or_404()

    questions = Question.query.filter_by(quiz_id=quiz_id).all()
    answers = json.loads(attempt.answers)

    return render_template('student/quiz_result.html',
                           quiz=quiz,
                           attempt=attempt,
                           questions=questions,
                           answers=answers)


@student_bp.route('/assignment/<int:assignment_id>/submit', methods=['GET', 'POST'])
@login_required
@student_required
def submit_assignment(assignment_id):
    """Submit an assignment"""
    assignment = Assignment.query.get_or_404(assignment_id)

    existing = Submission.query.filter_by(
        assignment_id=assignment_id, student_id=current_user.id
    ).first()

    if request.method == 'POST':
        notes = request.form.get('notes', '')
        file = request.files.get('file')
        file_url = None

        if file and file.filename:
            import os
            from werkzeug.utils import secure_filename
            filename = secure_filename(file.filename)
            upload_path = os.path.join('static', 'uploads', 'pdfs', filename)
            file.save(os.path.join('/home/claude/lms_project', upload_path))
            file_url = filename

        if existing:
            existing.notes = notes
            if file_url:
                existing.file_url = file_url
            existing.submitted_at = datetime.utcnow()
            existing.is_graded = False
        else:
            submission = Submission(
                assignment_id=assignment_id,
                student_id=current_user.id,
                notes=notes,
                file_url=file_url
            )
            db.session.add(submission)

        db.session.commit()
        flash('Assignment submitted successfully! ✅', 'success')
        return redirect(url_for('student.course_view', course_id=assignment.course_id))

    return render_template('student/submit_assignment.html',
                           assignment=assignment,
                           existing=existing)


@student_bp.route('/certificates')
@login_required
@student_required
def certificates():
    """View all earned certificates"""
    certs = Certificate.query.filter_by(student_id=current_user.id).all()
    return render_template('student/certificates.html', certificates=certs)


@student_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Student profile page"""
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name', current_user.full_name)
        current_user.bio = request.form.get('bio', '')
        db.session.commit()
        flash('Profile updated successfully!', 'success')

    return render_template('student/profile.html')


@student_bp.route('/notifications/mark-read', methods=['POST'])
@login_required
def mark_notifications_read():
    """Mark all notifications as read"""
    from models import Notification
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'success': True})


@student_bp.route('/review/<int:course_id>', methods=['POST'])
@login_required
@student_required
def add_review(course_id):
    """Add or update a course review"""
    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment', '')

    if not rating or rating < 1 or rating > 5:
        flash('Please provide a valid rating (1-5 stars).', 'danger')
        return redirect(url_for('student.course_view', course_id=course_id))

    existing = Review.query.filter_by(
        course_id=course_id, reviewer_id=current_user.id
    ).first()

    if existing:
        existing.rating = rating
        existing.comment = comment
    else:
        review = Review(
            course_id=course_id,
            reviewer_id=current_user.id,
            rating=rating,
            comment=comment
        )
        db.session.add(review)

    db.session.commit()
    flash('Review submitted! Thank you. ⭐', 'success')
    return redirect(url_for('student.course_view', course_id=course_id))
