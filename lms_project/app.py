"""
EduFlow LMS - Main Application Entry Point
==========================================
A fully functional Learning Management System built with Flask
"""

from flask import Flask
from extensions import db, login_manager
from config import Config
import os

def create_app():
    """Application Factory Pattern - creates and configures the Flask app"""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    # Register blueprints (modular routing)
    from routes.auth import auth_bp
    from routes.student import student_bp
    from routes.teacher import teacher_bp
    from routes.admin import admin_bp
    from routes.main import main_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(student_bp, url_prefix='/student')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(main_bp)

    # Create database tables if they don't exist
    with app.app_context():
        db.create_all()
        seed_admin()  # Create default admin on first run

    return app


def seed_admin():
    """Creates a default admin account if none exists"""
    from models import User
    from werkzeug.security import generate_password_hash

    admin = User.query.filter_by(role='admin').first()
    if not admin:
        admin_user = User(
            username='admin',
            email='admin@eduflow.com',
            password=generate_password_hash('Admin@123'),
            full_name='System Administrator',
            role='admin',
            is_active=True
        )
        db.session.add(admin_user)
        db.session.commit()
        print("✅ Default admin created: admin@eduflow.com / Admin@123")


# Create the app instance
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
