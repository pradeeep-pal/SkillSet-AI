import re
import random
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('main.login'))


@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()

        if not name or len(phone) != 10 or not phone.isdigit():
            flash('Please enter a valid name and 10-digit phone number.', 'danger')
            return redirect(url_for('main.register'))

        existing_user = User.query.filter_by(phone=phone).first()
        if existing_user:
            flash('Phone number already registered. Please login.', 'warning')
            return redirect(url_for('main.login'))

        new_user = User(name=name, phone=phone)
        db.session.add(new_user)
        db.session.commit()

        otp = str(random.randint(100000, 999999))
        session['otp_code'] = otp
        session['otp_phone'] = phone
        print(f"\n[SkillSet AI OTP] Phone: {phone} | OTP: {otp}\n")
        flash(f'Account created! Demo OTP: {otp}', 'info')

        return redirect(url_for('main.verify_otp'))

    return render_template('register.html')


@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()

        if len(phone) != 10 or not phone.isdigit():
            flash('Please enter a valid 10-digit phone number.', 'danger')
            return redirect(url_for('main.login'))

        user = User.query.filter_by(phone=phone).first()
        if not user:
            flash('No account found with this phone number. Please register first.', 'warning')
            return redirect(url_for('main.register'))

        otp = str(random.randint(100000, 999999))
        session['otp_code'] = otp
        session['otp_phone'] = phone
        print(f"\n[SkillSet AI OTP] Phone: {phone} | OTP: {otp}\n")
        flash(f'OTP sent! (Demo Mode OTP: {otp})', 'info')

        return redirect(url_for('main.verify_otp'))

    return render_template('login.html')


@main_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'otp_phone' not in session:
        return redirect(url_for('main.login'))

    if request.method == 'POST':
        entered_otp = request.form.get('otp', '').strip()
        if entered_otp == session.get('otp_code'):
            user = User.query.filter_by(phone=session['otp_phone']).first()
            session.pop('otp_code', None)
            session.pop('otp_phone', None)
            if user:
                login_user(user)
                flash('Login successful!', 'success')
                return redirect(url_for('main.dashboard'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')

    return render_template('verify_otp.html', phone=session.get('otp_phone'))


@main_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.login'))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    raw_skills = getattr(current_user, 'skills', '') or ''
    skills_list = [s.strip() for s in raw_skills.split(',') if s.strip()]
    total_skills = len(skills_list)

    tasks_done = 0
    total_tasks = 0
    tasks_pct = 0
    learning_progress = min(total_skills * 10, 100) if total_skills else 0
    skill_scores = [0, 0, 0, 0]

    return render_template(
        'dashboard.html',
        tasks_done=tasks_done,
        total_tasks=total_tasks,
        tasks_pct=tasks_pct,
        total_skills=total_skills,
        learning_progress=learning_progress,
        skill_scores=skill_scores,
    )


@main_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_user.name = request.form.get('name', current_user.name).strip()
        if hasattr(current_user, 'target_role'):
            current_user.target_role = request.form.get('target_role', '').strip()
        if hasattr(current_user, 'skills'):
            current_user.skills = request.form.get('skills', '').strip()
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('main.profile'))
    return render_template('profile.html')


@main_bp.route('/advisor', methods=['GET', 'POST'])
@login_required
def advisor():
    advice = None
    if request.method == 'POST':
        query = request.form.get('query', '').strip()
        if query:
            advice = f"AI Advisor response for: '{query}'\n(Connect your Gemini API key in routes.py to get live AI responses.)"
    return render_template('advisor.html', advice=advice)


@main_bp.route('/skill-gap', methods=['GET', 'POST'])
@login_required
def skill_gap():
    return render_template('skill_gap.html')


@main_bp.route('/roadmap', methods=['GET', 'POST'])
@login_required
def roadmap():
    return render_template('roadmap.html')


@main_bp.route('/resume', methods=['GET', 'POST'])
@login_required
def resume():
    analysis = None
    if request.method == 'POST':
        file = request.files.get('resume')
        target_role = (request.form.get('target_role') or '').strip()

        if not file or not file.filename:
            flash('Please upload a PDF or TXT resume file.', 'warning')
            return render_template('resume.html', analysis=None)

        text = ''
        filename = file.filename.lower()
        try:
            if filename.endswith('.pdf'):
                from pypdf import PdfReader
                reader = PdfReader(file)
                text = '\n'.join((page.extract_text() or '') for page in reader.pages)
            elif filename.endswith('.txt'):
                text = file.read().decode('utf-8', errors='ignore')
            else:
                flash('Currently PDF and TXT formats are supported.', 'warning')
                return render_template('resume.html', analysis=None)
        except Exception as e:
            flash(f'Could not read resume file: {e}', 'danger')
            return render_template('resume.html', analysis=None)

        text_clean = text.strip()
        if not text_clean:
            flash('Could not extract text from this file. Please upload a text-based PDF.', 'warning')
            return render_template('resume.html', analysis=None)

        lower = text_clean.lower()

        # 1. Detect skills
        skill_keywords = [
            'Python', 'C++', 'Java', 'JavaScript', 'TypeScript', 'HTML', 'CSS',
            'SQL', 'MySQL', 'PostgreSQL', 'MongoDB', 'Flask', 'Django', 'React',
            'Node.js', 'Express', 'Git', 'GitHub', 'Docker', 'AWS', 'Linux',
            'Machine Learning', 'Data Science', 'Pandas', 'NumPy', 'OpenCV',
            'MediaPipe', 'REST API', 'Bootstrap', 'Tailwind'
        ]
        detected_skills = [s for s in skill_keywords if s.lower() in lower]

        # 2. Calculate ATS Score & find missing items
        score = 20
        tips = []

        if '@' in text_clean:
            score += 10
        else:
            tips.append('- Email address missing: Top header mein professional email add karo.')

        if re.search(r'\d{10}', text_clean):
            score += 5
        else:
            tips.append('- Phone number missing: 10-digit contact number add karo.')

        if 'linkedin' in lower or 'github' in lower:
            score += 10
        else:
            tips.append('- Profile links missing: GitHub aur LinkedIn links add karo.')

        if 'education' in lower or 'bca' in lower or 'b.tech' in lower or 'university' in lower:
            score += 10
        else:
            tips.append('- Education section clearly heading ke saath add karo.')

        if 'project' in lower:
            score += 15
        else:
            tips.append('- Projects section add karo with tech stack aur short bullet points.')

        if 'experience' in lower or 'internship' in lower or 'open source' in lower:
            score += 10
        else:
            tips.append('- Experience / Internship / Open Source contributions mention karo.')

        skill_bonus = min(len(detected_skills) * 2, 15)
        score += skill_bonus
        if len(detected_skills) < 5:
            tips.append('- Kam technical skills detect hue: Languages, frameworks aur tools clearly list karo.')

        if re.search(r'\b(built|developed|implemented|created|improved|reduced|increased)\b', lower):
            score += 5
        else:
            tips.append('- Strong action verbs use karo (e.g., Built, Developed, Improved, Optimized).')

        if target_role:
            role_words = [w for w in target_role.lower().split() if len(w) > 2]
            matched = [w for w in role_words if w in lower]
            if not matched:
                tips.append(f'- Target role "{target_role}" se related keywords resume mein add karo.')

        if len(text_clean.split()) < 120:
            tips.append('- Resume bahut short lag raha hai: Apne projects ke impact aur metrics (numbers) add karo.')

        score = min(score, 100)
        feedback = '\n'.join(tips) if tips else '- Bahut badhiya! Resume ATS-friendly lag raha hai. Target job description ke hisaab se keywords fine-tune karte raho.'

        analysis = {
            'score': score,
            'skills': detected_skills,
            'feedback': feedback,
        }

    return render_template('resume.html', analysis=analysis)


@main_bp.route('/insights')
@login_required
def insights():
    return render_template('insights.html')