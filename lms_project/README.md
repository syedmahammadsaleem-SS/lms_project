# 🎓 EduFlow LMS — Complete Project Guide

> A fully functional Learning Management System built with Flask, SQLite, and Bootstrap 5.
> Built as a college project. Ready for deployment on Render (free hosting).

---

## 📋 TABLE OF CONTENTS

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Database Design](#3-database-design)
4. [Project Folder Structure](#4-project-folder-structure)
5. [Step-by-Step Setup Guide](#5-step-by-step-setup-guide)
6. [Running the Project in VS Code](#6-running-the-project-in-vs-code)
7. [Demo Accounts](#7-demo-accounts)
8. [Feature Walkthrough](#8-feature-walkthrough)
9. [Deploy to Render (Free)](#9-deploy-to-render-free)
10. [Git & GitHub Guide](#10-git--github-guide)
11. [Future AI Enhancements](#11-future-ai-enhancements)
12. [Best Practices Used](#12-best-practices-used)

---

## 1. PROJECT OVERVIEW

EduFlow LMS is a web application where:
- **Students** can enroll in courses, watch video lessons, take quizzes, submit assignments, and earn certificates.
- **Teachers** can create courses, add lessons (with videos & PDFs), create MCQ quizzes, and grade student assignments.
- **Admins** can manage all users, publish/unpublish courses, add categories, send announcements, and view reports.

### Technology Stack
| Layer      | Technology                        |
|------------|-----------------------------------|
| Frontend   | HTML5, CSS3, Bootstrap 5, JavaScript |
| Backend    | Python 3.10+, Flask 3.0           |
| Database   | SQLite (via SQLAlchemy ORM)       |
| Auth       | Flask-Login (session-based)       |
| Deployment | Render.com (free tier)            |
| Version Control | Git + GitHub                 |

---

## 2. SYSTEM ARCHITECTURE

```
┌─────────────────────────────────────────────────────┐
│                    BROWSER (User)                    │
└────────────────────────┬────────────────────────────┘
                         │ HTTP Requests
┌────────────────────────▼────────────────────────────┐
│              Flask Web Application                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │  Routes  │  │  Models  │  │    Templates     │  │
│  │ (auth,   │  │ (User,   │  │   (Jinja2 HTML)  │  │
│  │  student,│  │  Course, │  │                  │  │
│  │  teacher,│  │  Lesson, │  │  Bootstrap CSS   │  │
│  │  admin)  │  │  Quiz…)  │  │  Custom JS       │  │
│  └────┬─────┘  └────┬─────┘  └──────────────────┘  │
│       │             │                                │
│  ┌────▼─────────────▼─────────────────────────────┐ │
│  │          SQLAlchemy ORM                         │ │
│  └────────────────────┬────────────────────────────┘ │
└───────────────────────│────────────────────────────  │
                        │
┌───────────────────────▼────────────────────────────┐
│               SQLite Database File                   │
│                 (eduflow.db)                         │
└─────────────────────────────────────────────────────┘
```

**How a Request Flows (Example: Student watches a lesson):**
1. Student clicks a lesson link in browser
2. Browser sends `GET /student/lesson/5` to Flask
3. Flask router (`routes/student.py`) handles it
4. Route queries the database through the `Lesson` model
5. Data is passed to `lesson_view.html` Jinja2 template
6. Flask renders the HTML and sends it back
7. Browser displays the lesson page

---

## 3. DATABASE DESIGN

### Tables and Relationships

```
users ──────────────────────────────────────────────┐
  id, username, email, password, full_name,          │
  role, bio, profile_pic, is_active, created_at      │
                │                                    │
                │ teacher_id                         │ reviewer_id
                ▼                                    ▼
           courses ◄────────────── categories    reviews
  id, title, description,   id, name, icon       id, course_id,
  thumbnail, level,                               reviewer_id,
  teacher_id, category_id,                        rating, comment
  is_published
                │
      ┌─────────┼─────────────────┐
      │         │                 │
      ▼         ▼                 ▼
  lessons   quizzes          assignments
  id, title,  id, title,     id, title,
  content,    time_limit,    description,
  video_url,  pass_score     due_date,
  pdf_url,       │           max_marks
  order_num      │                │
      │          ▼                ▼
      ▼       questions       submissions
  lesson_    id, quiz_id,    id, assignment_id,
  progress   question_text,  student_id,
  (tracks    option_a/b/c/d, file_url,
  completion) correct_option  marks_obtained

  enrollments                notifications
  id, student_id,            id, user_id,
  course_id,                 title, message,
  progress_percent,          is_read
  is_completed

  quiz_attempts              certificates
  id, student_id,            id, student_id,
  quiz_id, score,            course_id,
  percentage, is_passed,     cert_code,
  answers (JSON)             issued_at
```

---

## 4. PROJECT FOLDER STRUCTURE

```
lms_project/
│
├── app.py                  ← Main entry point. Creates the Flask app.
├── config.py               ← All configuration (DB, uploads, secret key)
├── models.py               ← All database tables defined here
├── extensions.py           ← db and login_manager (prevents circular imports)
├── requirements.txt        ← Python packages needed
├── Procfile                ← For Render deployment
├── .env.example            ← Template for environment variables
├── .gitignore              ← Files to exclude from Git
│
├── routes/                 ← URL routing (like controllers)
│   ├── __init__.py
│   ├── auth.py             ← /auth/login, /auth/register, /auth/logout
│   ├── main.py             ← /, /courses, /course/<id>
│   ├── student.py          ← /student/dashboard, /student/enroll, etc.
│   ├── teacher.py          ← /teacher/dashboard, course/lesson/quiz CRUD
│   └── admin.py            ← /admin/dashboard, users, reports
│
├── templates/              ← HTML pages (Jinja2 templates)
│   ├── shared/
│   │   ├── base.html       ← Navbar + footer (all pages extend this)
│   │   └── course_card.html← Reusable course card component (macro)
│   ├── auth/
│   │   ├── login.html
│   │   └── register.html
│   ├── main/
│   │   ├── index.html      ← Homepage
│   │   ├── courses.html    ← Browse all courses
│   │   └── course_detail.html
│   ├── student/
│   │   ├── dashboard.html
│   │   ├── course_view.html
│   │   ├── lesson_view.html
│   │   ├── quiz.html
│   │   ├── quiz_result.html
│   │   ├── certificates.html
│   │   ├── profile.html
│   │   └── submit_assignment.html
│   ├── teacher/
│   │   ├── dashboard.html
│   │   ├── create_course.html
│   │   ├── edit_course.html
│   │   ├── manage_course.html
│   │   ├── add_lesson.html
│   │   ├── create_quiz.html
│   │   ├── manage_quiz.html
│   │   ├── create_assignment.html
│   │   ├── submissions.html
│   │   └── student_progress.html
│   └── admin/
│       ├── dashboard.html
│       ├── users.html
│       ├── courses.html
│       ├── categories.html
│       ├── announce.html
│       ├── reports.html
│       └── create_user.html
│
└── static/                 ← CSS, JS, Images, Uploads
    ├── css/
    │   └── style.css       ← All custom styles
    ├── js/
    │   └── main.js         ← Quiz timer, progress, interactions
    ├── images/
    └── uploads/
        ├── videos/         ← Teacher-uploaded video lessons
        ├── pdfs/           ← Teacher-uploaded PDFs & student submissions
        └── notes/          ← Additional study materials
```

---

## 5. STEP-BY-STEP SETUP GUIDE

### Step 1 — Install Python
Download Python 3.10 or higher from https://python.org/downloads
Make sure to check "Add Python to PATH" during installation.

Verify it works:
```bash
python --version     # Should show Python 3.10+
pip --version        # Package installer
```

### Step 2 — Create Project Folder
```bash
# Open terminal / command prompt
mkdir lms_project
cd lms_project
```

### Step 3 — Create Virtual Environment
A virtual environment keeps your project's packages separate from other projects.
```bash
python -m venv venv

# Activate it:
# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate

# You'll see (venv) in your terminal when it's active
```

### Step 4 — Install Dependencies
```bash
pip install -r requirements.txt
```

This installs: Flask, SQLAlchemy, Flask-Login, Werkzeug, Pillow, etc.

### Step 5 — Copy the Project Files
Copy all the project files from this guide into your `lms_project/` folder.
Make sure the folder structure matches the one shown in Section 4.

### Step 6 — Set Up Environment Variables
```bash
# Copy the example file
cp .env.example .env

# Edit .env and set a proper SECRET_KEY
# (Any long random string works for local development)
```

### Step 7 — Run the Application
```bash
python app.py
```

You should see:
```
✅ Default admin created: admin@eduflow.com / Admin@123
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

Open your browser at: **http://localhost:5000**

---

## 6. RUNNING THE PROJECT IN VS CODE

1. **Open VS Code**
2. Go to `File → Open Folder` → select your `lms_project` folder
3. Open the **Terminal** (`Ctrl + `` ` `` ` or Terminal menu)
4. Activate your virtual environment:
   ```bash
   # Windows:
   venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   ```
5. Run the app:
   ```bash
   python app.py
   ```
6. Click the link `http://127.0.0.1:5000` in the terminal (Ctrl+Click)

**Recommended VS Code Extensions:**
- Python (by Microsoft)
- Pylance
- Jinja (for template syntax highlighting)
- SQLite Viewer (to inspect your database)

---

## 7. DEMO ACCOUNTS

After running the app, these accounts are created automatically:

| Role    | Email                   | Password     |
|---------|-------------------------|--------------|
| Admin   | admin@eduflow.com       | Admin@123    |
| Teacher | teacher@eduflow.com     | Teacher@123  |
| Student | student@eduflow.com     | Student@123  |

**Try this flow to test everything:**
1. Log in as **Teacher** → Create a course → Add lessons → Add a quiz
2. Log in as **Student** → Browse courses → Enroll → Watch lessons → Take quiz
3. Log in as **Admin** → Manage users → Publish courses → View reports

---

## 8. FEATURE WALKTHROUGH

### For Students:
- **Register/Login** → Choose "Student" role on signup
- **Browse Courses** → /courses page with search & filters
- **Enroll** → Click "Enroll for Free" on course detail page
- **Watch Lessons** → Video player + text content + PDF download
- **Mark Complete** → Click "Mark Complete" after each lesson (updates progress %)
- **Take Quiz** → Timer countdown + MCQ selection + auto-grading
- **See Results** → Detailed answer review with explanations
- **Submit Assignment** → Upload file + add notes
- **Earn Certificate** → Auto-generated when course = 100% complete
- **View Certificates** → /student/certificates with unique cert code

### For Teachers:
- **Create Course** → Title, description, level, category, thumbnail
- **Publish Course** → Toggle in Edit Course (makes it visible to students)
- **Add Lessons** → Title, content, video upload, PDF upload
- **Create Quiz** → Title, time limit, pass score → then add MCQ questions
- **Create Assignment** → Title, description, due date, max marks
- **Grade Submissions** → View all student submissions → assign marks + feedback
- **Monitor Progress** → See each student's completion % per course

### For Admins:
- **Dashboard** → System stats at a glance
- **Manage Users** → Search, filter by role, suspend/activate, delete
- **Manage Courses** → Publish/unpublish, delete courses
- **Categories** → Add/delete course categories with emoji icons
- **Announcements** → Send notifications to all/students/teachers
- **Reports** → Top courses by enrollment, quiz pass rates

---

## 9. DEPLOY TO RENDER (FREE)

Render.com offers free web hosting for Flask apps. Here's how:

### Step 1 — Push to GitHub (see Section 10 first)

### Step 2 — Create Render Account
Go to https://render.com and sign up with your GitHub account.

### Step 3 — Create New Web Service
1. Click **New → Web Service**
2. Connect your GitHub repository
3. Configure:
   - **Name:** eduflow-lms (or any name)
   - **Environment:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Instance Type:** Free

### Step 4 — Add Environment Variables
In Render dashboard → Environment tab, add:
```
SECRET_KEY = your-super-secret-random-key-here-make-it-long
FLASK_ENV = production
```

### Step 5 — Deploy
Click **Create Web Service**. Render will automatically build and deploy.
Your app will be live at: `https://your-app-name.onrender.com`

**Important Notes for Production:**
- SQLite file is lost on each deploy → Consider upgrading to PostgreSQL (also free on Render)
- Static file uploads won't persist → Consider using Cloudinary for file storage
- First load may be slow (free tier "spins down" after inactivity)

---

## 10. GIT & GITHUB GUIDE

### First Time Setup
```bash
git config --global user.name "Your Name"
git config --global user.email "your@email.com"
```

### Initialize Repository
```bash
cd lms_project
git init
git add .
git commit -m "Initial commit: EduFlow LMS complete project"
```

### Push to GitHub
1. Create a new repo at https://github.com/new (don't initialize with README)
2. Copy the repo URL
3. Run:
```bash
git remote add origin https://github.com/yourusername/eduflow-lms.git
git branch -M main
git push -u origin main
```

### Daily Workflow
```bash
# After making changes:
git add .
git commit -m "Add: quiz timer feature"
git push
```

### Good Commit Message Examples:
- `Add: student dashboard with progress charts`
- `Fix: quiz submission error for unanswered questions`
- `Update: improved navbar responsive design`
- `Docs: add setup instructions to README`

---

## 11. FUTURE AI ENHANCEMENTS

This LMS can be upgraded with AI features to make it even more impressive:

### 🤖 AI Course Recommender
**What it does:** Suggests courses to students based on their enrollment history.
**How to build:** Use collaborative filtering (Python `surprise` library) or
content-based filtering using course tags/categories.
```python
# Simple approach: recommend courses similar to what you've taken
# Advanced: Use OpenAI API to match student interests to course descriptions
```

### 💬 AI Chatbot Tutor
**What it does:** Students can ask questions about course content.
**How to build:**
1. Install `openai` package
2. Store lesson content in a vector database (like ChromaDB or Pinecone)
3. Use RAG (Retrieval Augmented Generation) to answer questions from course material
```python
import openai
response = openai.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": f"Based on this course: {course_content}\n\nQ: {student_question}"}]
)
```

### 📊 AI Analytics Dashboard
**What it does:** Predicts which students might drop out or struggle.
**How to build:** Train a simple ML model (scikit-learn) on:
- Login frequency, lesson completion rate, quiz scores, time between sessions
- Predict "at risk" students and alert teachers

### 🧠 Auto Quiz Generator
**What it does:** Teachers paste lesson content → AI generates MCQ questions automatically.
**How to build:** Use OpenAI API with a prompt like:
```
"Generate 5 MCQ questions from this text: {lesson_content}
Return as JSON: [{question, option_a, option_b, option_c, option_d, correct, explanation}]"
```

### 📝 Essay Auto-Grading
**What it does:** AI grades written assignment submissions.
**How to build:** Use OpenAI API to score based on rubric criteria provided by teacher.

### 🗣️ Text-to-Speech Lessons
**What it does:** Convert lesson text to audio for accessibility.
**How to build:** Use Python `gTTS` (Google Text-to-Speech) library — completely free.

---

## 12. BEST PRACTICES USED

This project follows professional coding standards:

### Code Organization
- **Blueprints** — Routes are split into modules (auth, student, teacher, admin)
- **Application Factory** — `create_app()` pattern for testability
- **Separation of Concerns** — Models, Routes, and Templates are in separate files
- **DRY Principle** — Reusable templates with Jinja2 macros

### Security
- **Password Hashing** — Passwords are never stored in plain text (Werkzeug)
- **Role-Based Access Control** — Custom decorators (`@student_required`, `@teacher_required`, `@admin_required`)
- **CSRF Protection** — Flask-WTF (enabled in config)
- **Input Validation** — Server-side validation for all forms

### Database
- **ORM** — SQLAlchemy models instead of raw SQL
- **Relationships** — Proper foreign keys and cascade deletes
- **Unique Constraints** — Prevent duplicate enrollments, reviews, etc.

### Frontend
- **Responsive Design** — Bootstrap 5 grid, works on mobile/tablet/desktop
- **Progressive Enhancement** — Works without JavaScript, JS adds interactivity
- **CSS Variables** — Easy theming via `:root` variables
- **Accessible** — Proper semantic HTML, ARIA labels

---

## 📞 QUICK REFERENCE

| Action                        | URL                              |
|-------------------------------|----------------------------------|
| Homepage                      | /                                |
| Browse Courses                | /courses                         |
| Login                         | /auth/login                      |
| Register                      | /auth/register                   |
| Student Dashboard             | /student/dashboard               |
| Teacher Dashboard             | /teacher/dashboard               |
| Admin Dashboard               | /admin/dashboard                 |
| Create Course (teacher)       | /teacher/course/create           |
| Manage Users (admin)          | /admin/users                     |

---

*EduFlow LMS — Built with ❤️ using Flask, SQLite, and Bootstrap 5*
*College Project | Ready for Resume | Open Source*
