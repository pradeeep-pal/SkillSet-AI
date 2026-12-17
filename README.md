# SkillSet AI — Smart Career Planner & Skill Analyzer

A portfolio-level full-stack web application built with **Python, Flask, SQLite, HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js**, and **Google Gemini AI**.

## Features
- **Authentication:** Secure user registration, login, and logout with password hashing (`Flask-Login` + `Werkzeug`).
- **Dashboard:** Career readiness score, skill proficiency chart, learning progress, and recent activities.
- **Profile & Skills:** Manage education, target role, bio, and technical skills with proficiency percentages.
- **AI Career Advisor:** Personalized IT career recommendations powered by Google Gemini API (with smart fallback).
- **Skill Gap Analyzer:** Compares user skills against target industry role requirements.
- **Learning Roadmap:** AI-generated daily & weekly tasks with completion tracking.
- **Resume Analyzer:** Upload PDF resumes (max 5 MB) for text extraction, scoring, and feedback.
- **Insights:** Interactive Chart.js visualizations for skills, tasks, and resume score trends.

## Tech Stack
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js
- **Backend:** Python, Flask, Flask-Login, SQLAlchemy
- **Database:** SQLite
- **AI & Deployment:** Google Gemini API, GitHub, Railway

## Local Setup (Windows)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py