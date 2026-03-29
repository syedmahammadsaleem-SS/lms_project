"""
Flask Extensions
================
Initialized here to avoid circular imports between app.py and models.py
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# Database instance - shared across the entire app
db = SQLAlchemy()

# Login manager - handles user sessions
login_manager = LoginManager()
