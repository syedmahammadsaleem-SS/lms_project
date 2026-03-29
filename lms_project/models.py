"""
Database Models for EduFlow LMS
================================
All database tables are defined here as Python classes.
SQLAlchemy converts these into actual database tables automatically.

Tables:
  User          → stores all users (student, teacher, admin)
  Course        → courses created by teachers
  Enrollment    → links students to courses
  Lesson        → individual lessons inside a course
  LessonProgress→ tracks which lessons a student completed
  Quiz          → quizzes attached to courses
  Question      → MCQ questions in a quiz
  QuizAttempt   → student's quiz submission
  Assignment    → assignments created by teachers
  Submission    → student assignment submissions
  Review        → course ratings and reviews
  Notification  → system notifications for users
  Certificate   → certificates earned by students
"""

from extensions import db, login_manager
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash


# ─────────────────────────────────────────────────────────────────────────────
# USER MODEL
# ─────────────────────────────────────────────────────────────────────────────
class User(UserMixin, db.Model):
    """Stores all users: students, teachers, and admins"""
    __tablename__ = 'users'

    id           = db.Column(db.Integer, primary_key=True)
    username     = db.Column(db.String(50), unique=True, nullable=False)
    email        = db.Column(db.String(120), unique=True, nullable=False)
    password     = db.Column(db.String(256), nullable=False)
    full_name    = db.Column(db.String(100), nullable=False)
    role         = db.Column(db.String(20), nullable=False, default='student')
    # role can be: 'student', 'teacher', 'admin'

    bio          = db.Column(db.Text, default='')
    profile_pic  = db.Column(db.String(200), default='default_avatar.png')
    is_active    = db.Column(db.Boolean, default=True)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    last_login   = db.Column(db.DateTime)

    # Relationships
    # A teacher can create many courses
    courses_taught = db.relationship('Course', backref='teacher', lazy=True,
                                     foreign_keys='Course.teacher_id')
    # A student can enroll in many courses
    enrollments    = db.relationship('Enrollment', backref='student', lazy=True,
                                     foreign_keys='Enrollment.student_id')
    notifications  = db.relationship('Notification', backref='user', lazy=True)
    reviews        = db.relationship('Review', backref='reviewer', lazy=True)
    certificates   = db.relationship('Certificate', backref='student', lazy=True)

    def set_password(self, raw_password):
        """Encrypts the password before saving"""
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        """Checks if the provided password matches the stored hash"""
        return check_password_hash(self.password, raw_password)

    def is_enrolled_in(self, course_id):
        """Returns True if this student is enrolled in the given course"""
        return Enrollment.query.filter_by(
            student_id=self.id, course_id=course_id
        ).first() is not None

    def get_progress(self, course_id):
        """Returns completion percentage for a course (0-100)"""
        enrollment = Enrollment.query.filter_by(
            student_id=self.id, course_id=course_id
        ).first()
        if enrollment:
            return enrollment.progress_percent
        return 0

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login uses this to get the current logged-in user"""
    return User.query.get(int(user_id))


# ─────────────────────────────────────────────────────────────────────────────
# CATEGORY MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Category(db.Model):
    """Course categories like Programming, Math, Science, etc."""
    __tablename__ = 'categories'

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(50), unique=True, nullable=False)
    icon        = db.Column(db.String(50), default='📚')
    description = db.Column(db.Text, default='')

    courses = db.relationship('Course', backref='category', lazy=True)

    def __repr__(self):
        return f'<Category {self.name}>'


# ─────────────────────────────────────────────────────────────────────────────
# COURSE MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Course(db.Model):
    """A course created by a teacher"""
    __tablename__ = 'courses'

    id           = db.Column(db.Integer, primary_key=True)
    title        = db.Column(db.String(200), nullable=False)
    description  = db.Column(db.Text, nullable=False)
    thumbnail    = db.Column(db.String(200), default='default_course.png')
    level        = db.Column(db.String(20), default='Beginner')
    # level: 'Beginner', 'Intermediate', 'Advanced'

    teacher_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category_id  = db.Column(db.Integer, db.ForeignKey('categories.id'))

    is_published = db.Column(db.Boolean, default=False)
    is_active    = db.Column(db.Boolean, default=True)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at   = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    lessons     = db.relationship('Lesson', backref='course', lazy=True,
                                   cascade='all, delete-orphan',
                                   order_by='Lesson.order_num')
    enrollments = db.relationship('Enrollment', backref='course', lazy=True,
                                   cascade='all, delete-orphan')
    quizzes     = db.relationship('Quiz', backref='course', lazy=True,
                                   cascade='all, delete-orphan')
    assignments = db.relationship('Assignment', backref='course', lazy=True,
                                   cascade='all, delete-orphan')
    reviews     = db.relationship('Review', backref='course', lazy=True,
                                   cascade='all, delete-orphan')

    @property
    def avg_rating(self):
        """Calculates average star rating"""
        if not self.reviews:
            return 0
        return round(sum(r.rating for r in self.reviews) / len(self.reviews), 1)

    @property
    def student_count(self):
        """Number of enrolled students"""
        return len(self.enrollments)

    @property
    def lesson_count(self):
        """Total number of lessons"""
        return len(self.lessons)

    def __repr__(self):
        return f'<Course {self.title}>'


# ─────────────────────────────────────────────────────────────────────────────
# ENROLLMENT MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Enrollment(db.Model):
    """Links a student to a course they joined"""
    __tablename__ = 'enrollments'

    id               = db.Column(db.Integer, primary_key=True)
    student_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id        = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    enrolled_at      = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at     = db.Column(db.DateTime)
    progress_percent = db.Column(db.Float, default=0.0)
    is_completed     = db.Column(db.Boolean, default=False)

    # Prevent a student from enrolling twice
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id'),)

    def update_progress(self):
        """Recalculates progress based on completed lessons"""
        total_lessons = Lesson.query.filter_by(course_id=self.course_id).count()
        if total_lessons == 0:
            self.progress_percent = 0
            return

        completed = LessonProgress.query.filter_by(
            student_id=self.student_id,
            is_completed=True
        ).join(Lesson).filter(Lesson.course_id == self.course_id).count()

        self.progress_percent = round((completed / total_lessons) * 100, 1)

        if self.progress_percent >= 100:
            self.is_completed = True
            self.completed_at = datetime.utcnow()

        db.session.commit()

    def __repr__(self):
        return f'<Enrollment student={self.student_id} course={self.course_id}>'


# ─────────────────────────────────────────────────────────────────────────────
# LESSON MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Lesson(db.Model):
    """A single lesson/topic inside a course"""
    __tablename__ = 'lessons'

    id          = db.Column(db.Integer, primary_key=True)
    course_id   = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    content     = db.Column(db.Text, default='')         # Rich text content
    video_url   = db.Column(db.String(300))               # Uploaded video path
    pdf_url     = db.Column(db.String(300))               # PDF attachment
    order_num   = db.Column(db.Integer, default=0)        # Lesson ordering
    duration    = db.Column(db.Integer, default=0)        # Duration in minutes
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    progress_records = db.relationship('LessonProgress', backref='lesson', lazy=True)

    def __repr__(self):
        return f'<Lesson {self.title}>'


# ─────────────────────────────────────────────────────────────────────────────
# LESSON PROGRESS
# ─────────────────────────────────────────────────────────────────────────────
class LessonProgress(db.Model):
    """Tracks whether a student has completed a specific lesson"""
    __tablename__ = 'lesson_progress'

    id           = db.Column(db.Integer, primary_key=True)
    student_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    lesson_id    = db.Column(db.Integer, db.ForeignKey('lessons.id'), nullable=False)
    is_completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)

    __table_args__ = (db.UniqueConstraint('student_id', 'lesson_id'),)

    def __repr__(self):
        return f'<LessonProgress student={self.student_id} lesson={self.lesson_id}>'


# ─────────────────────────────────────────────────────────────────────────────
# QUIZ MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Quiz(db.Model):
    """A quiz attached to a course"""
    __tablename__ = 'quizzes'

    id           = db.Column(db.Integer, primary_key=True)
    course_id    = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title        = db.Column(db.String(200), nullable=False)
    description  = db.Column(db.Text, default='')
    time_limit   = db.Column(db.Integer, default=30)    # Minutes
    pass_score   = db.Column(db.Integer, default=60)    # Pass percentage
    is_active    = db.Column(db.Boolean, default=True)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    questions = db.relationship('Question', backref='quiz', lazy=True,
                                 cascade='all, delete-orphan')
    attempts  = db.relationship('QuizAttempt', backref='quiz', lazy=True)

    def __repr__(self):
        return f'<Quiz {self.title}>'


# ─────────────────────────────────────────────────────────────────────────────
# QUESTION MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Question(db.Model):
    """An MCQ question inside a quiz"""
    __tablename__ = 'questions'

    id             = db.Column(db.Integer, primary_key=True)
    quiz_id        = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    question_text  = db.Column(db.Text, nullable=False)
    option_a       = db.Column(db.String(300), nullable=False)
    option_b       = db.Column(db.String(300), nullable=False)
    option_c       = db.Column(db.String(300), nullable=False)
    option_d       = db.Column(db.String(300), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)  # 'A', 'B', 'C', or 'D'
    explanation    = db.Column(db.Text, default='')           # Explanation for the answer
    marks          = db.Column(db.Integer, default=1)

    def __repr__(self):
        return f'<Question {self.question_text[:40]}>'


# ─────────────────────────────────────────────────────────────────────────────
# QUIZ ATTEMPT
# ─────────────────────────────────────────────────────────────────────────────
class QuizAttempt(db.Model):
    """Records a student's quiz submission"""
    __tablename__ = 'quiz_attempts'

    id           = db.Column(db.Integer, primary_key=True)
    student_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    quiz_id      = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    score        = db.Column(db.Float, default=0)
    total_marks  = db.Column(db.Integer, default=0)
    percentage   = db.Column(db.Float, default=0)
    is_passed    = db.Column(db.Boolean, default=False)
    answers      = db.Column(db.Text, default='{}')  # JSON: {question_id: chosen_option}
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<QuizAttempt student={self.student_id} quiz={self.quiz_id} score={self.percentage}%>'


# ─────────────────────────────────────────────────────────────────────────────
# ASSIGNMENT MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Assignment(db.Model):
    """An assignment created by a teacher for a course"""
    __tablename__ = 'assignments'

    id          = db.Column(db.Integer, primary_key=True)
    course_id   = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    due_date    = db.Column(db.DateTime)
    max_marks   = db.Column(db.Integer, default=100)
    file_url    = db.Column(db.String(300))   # Optional reference file
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    submissions = db.relationship('Submission', backref='assignment', lazy=True,
                                   cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Assignment {self.title}>'


# ─────────────────────────────────────────────────────────────────────────────
# SUBMISSION MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Submission(db.Model):
    """A student's assignment submission"""
    __tablename__ = 'submissions'

    id              = db.Column(db.Integer, primary_key=True)
    assignment_id   = db.Column(db.Integer, db.ForeignKey('assignments.id'), nullable=False)
    student_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    file_url        = db.Column(db.String(300))
    notes           = db.Column(db.Text, default='')
    marks_obtained  = db.Column(db.Float)
    feedback        = db.Column(db.Text, default='')
    is_graded       = db.Column(db.Boolean, default=False)
    submitted_at    = db.Column(db.DateTime, default=datetime.utcnow)
    graded_at       = db.Column(db.DateTime)

    __table_args__ = (db.UniqueConstraint('assignment_id', 'student_id'),)

    def __repr__(self):
        return f'<Submission student={self.student_id} assignment={self.assignment_id}>'


# ─────────────────────────────────────────────────────────────────────────────
# REVIEW MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Review(db.Model):
    """Course rating and review by a student"""
    __tablename__ = 'reviews'

    id          = db.Column(db.Integer, primary_key=True)
    course_id   = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rating      = db.Column(db.Integer, nullable=False)   # 1 to 5 stars
    comment     = db.Column(db.Text, default='')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('course_id', 'reviewer_id'),)

    def __repr__(self):
        return f'<Review course={self.course_id} rating={self.rating}★>'


# ─────────────────────────────────────────────────────────────────────────────
# NOTIFICATION MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Notification(db.Model):
    """System notifications sent to users"""
    __tablename__ = 'notifications'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title      = db.Column(db.String(200), nullable=False)
    message    = db.Column(db.Text, nullable=False)
    icon       = db.Column(db.String(50), default='🔔')
    link       = db.Column(db.String(300))       # Optional redirect URL
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Notification user={self.user_id} title={self.title}>'


# ─────────────────────────────────────────────────────────────────────────────
# CERTIFICATE MODEL
# ─────────────────────────────────────────────────────────────────────────────
class Certificate(db.Model):
    """Certificate awarded when a student completes a course"""
    __tablename__ = 'certificates'

    id           = db.Column(db.Integer, primary_key=True)
    student_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id    = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    issued_at    = db.Column(db.DateTime, default=datetime.utcnow)
    cert_code    = db.Column(db.String(20), unique=True)  # Unique verification code

    course = db.relationship('Course', backref='certificates')

    __table_args__ = (db.UniqueConstraint('student_id', 'course_id'),)

    def __repr__(self):
        return f'<Certificate student={self.student_id} course={self.course_id}>'
