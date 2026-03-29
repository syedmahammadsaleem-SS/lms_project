"""
Configuration Settings for EduFlow LMS
=======================================
All app settings are defined here. Easy to change for different environments.
"""

import os
from datetime import timedelta

class Config:
    # ─── Security ──────────────────────────────────────────────────────────────
    SECRET_KEY = os.environ.get('SECRET_KEY', 'eduflow-secret-key-change-in-production-2024')

    # ─── Database ──────────────────────────────────────────────────────────────
    # SQLite database stored in the project folder
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f"sqlite:///{os.path.join(BASE_DIR, 'eduflow.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ─── File Uploads ──────────────────────────────────────────────────────────
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100 MB max file size

    # Allowed file types for uploads
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm'}
    ALLOWED_DOC_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'txt'}
    ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}

    # ─── Session ───────────────────────────────────────────────────────────────
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_SECURE = False  # Set True in production with HTTPS
    WTF_CSRF_ENABLED = True

    # ─── App Settings ──────────────────────────────────────────────────────────
    APP_NAME = 'EduFlow LMS'
    APP_VERSION = '1.0.0'
    COURSES_PER_PAGE = 9
    NOTIFICATIONS_PER_PAGE = 10
