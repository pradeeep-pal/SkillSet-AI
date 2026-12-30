import os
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
            api_key = os.getenv('GEMINI_API_KEY', '').strip()
            if not api_key:
                advice = 'GEMINI_API_KEY Railway Variables mein set nahi hai.'
            else:
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel('models/gemini-3.5-flash-lite')
                    prompt = (
                        "You are SkillSet-AI Career Advisor. Give a clear, practical, structured answer "
                        "with short bullet points for the user's career/tech question:\n"
                        + query
                    )
                    resp = model.generate_content(prompt)
                    advice = resp.text.strip() if resp and resp.text else 'AI se response nahi mila.'
                except Exception as e:
                    advice = f'AI Error: {e}'
    return render_template('advisor.html', advice=advice)


@main_bp.route('/skill-gap', methods=['GET', 'POST'])
@login_required
def skill_gap():
    target_role = ''
    current_skills = ''
    matched_skills = []
    missing_skills = []
    match_score = None

    if request.method == 'POST':
        target_role = request.form.get('target_role', '').strip()
        current_skills = request.form.get('current_skills', '').strip()

        if not target_role or not current_skills:
            flash('Please enter both your target role and current skills.', 'warning')
        else:
            api_key = os.getenv('GEMINI_API_KEY', '').strip()
            if api_key:
                try:
                    import json
                    import google.generativeai as genai
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel('models/gemini-3.5-flash-lite')
                    prompt = (
                        f"You are SkillSet-AI Skill Gap Analyzer.\n"
                        f"Target Role: {target_role}\n"
                        f"Current Skills: {current_skills}\n\n"
                        "Return ONLY valid JSON (no markdown, no extra text) with these exact keys:\n"
                        '{"match_score": <integer 0-100>, "matched_skills": ["..."], "missing_skills": ["..."]}\n'
                        "Keep matched_skills and missing_skills concise (max 8 items each)."
                    )
                    resp = model.generate_content(prompt)
                    raw = (resp.text or '').strip()
                    m = re.search(r'\{[\s\S]*\}', raw)
                    if m:
                        data = json.loads(m.group(0))
                        match_score = max(0, min(100, int(data.get('match_score', 0))))
                        matched_skills = [str(s).strip() for s in data.get('matched_skills', []) if str(s).strip()]
                        missing_skills = [str(s).strip() for s in data.get('missing_skills', []) if str(s).strip()]
                except Exception as e:
                    flash(f'AI Error: {e}', 'danger')
            else:
                flash('GEMINI_API_KEY Railway Variables mein set nahi hai.', 'warning')

    kwargs = {
        'target_role': target_role,
        'current_skills': current_skills,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
    }
    if match_score is not None:
        kwargs['match_score'] = match_score

    return render_template('skill_gap.html', **kwargs)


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
        words = text_clean.split()
        word_count = len(words)

        # 1. Detect general technical skills
        skill_keywords = [
            'Python', 'C++', 'Java', 'JavaScript', 'TypeScript', 'HTML', 'CSS',
            'SQL', 'MySQL', 'PostgreSQL', 'MongoDB', 'Flask', 'Django', 'FastAPI',
            'React', 'Next.js', 'Node.js', 'Express', 'Git', 'GitHub', 'Docker',
            'Kubernetes', 'AWS', 'Linux', 'CI/CD', 'Redis', 'Unit Testing',
            'Machine Learning', 'Data Science', 'Pandas', 'NumPy', 'OpenCV',
            'MediaPipe', 'REST API', 'Bootstrap', 'Tailwind', 'System Design'
        ]
        detected_skills = [s for s in skill_keywords if s.lower() in lower]

        # 2. Strict ATS Scoring (Total: 100)
        score = 0
        tips = []

        # A. Contact & Links (15 pts)
        if re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text_clean):
            score += 5
        else:
            tips.append('- [Contact] Valid email address missing hai.')
        if re.search(r'\d{10}', text_clean):
            score += 5
        else:
            tips.append('- [Contact] 10-digit phone number missing hai.')
        if 'linkedin' in lower and 'github' in lower:
            score += 5
        elif 'linkedin' in lower or 'github' in lower:
            score += 3
            tips.append('- [Contact] LinkedIn aur GitHub dono links hone chahiye.')
        else:
            tips.append('- [Contact] LinkedIn aur GitHub links add karo.')

        # B. Core Sections (20 pts)
        for label, keys, pts in [
            ('Education', ('education', 'bca', 'b.tech', 'bachelor', 'university'), 5),
            ('Projects', ('project',), 5),
            ('Experience / Open Source', ('experience', 'internship', 'open source', 'contributor'), 5),
            ('Skills', ('skills', 'technical skills', 'technologies'), 5),
        ]:
            if any(k in lower for k in keys):
                score += pts
            else:
                tips.append(f'- [Section] Clear "{label}" heading missing hai.')

        # C. Quantified Impact / Metrics (15 pts)
        metrics = re.findall(r'\b\d+\s*(%|\+|x|k|ms|sec|hours|days|pr|prs|users|downloads)\b', lower)
        if len(metrics) >= 4:
            score += 15
        elif len(metrics) >= 2:
            score += 9
            tips.append('- [Impact] Aur numbers/metrics add karo (e.g., "reduced load time by 35%", "3+ merged PRs").')
        else:
            score += 3
            tips.append('- [Impact] Bullet points mein measurable numbers missing hain (%, users, PR count, latency).')

        # D. Action Verbs (10 pts)
        verbs = ['built', 'developed', 'implemented', 'designed', 'optimized', 'deployed', 'reduced', 'improved', 'automated', 'created', 'integrated', 'engineered']
        matched_verbs = [v for v in verbs if re.search(rf'\b{v}\b', lower)]
        if len(matched_verbs) >= 5:
            score += 10
        elif len(matched_verbs) >= 3:
            score += 6
            tips.append('- [Writing] Aur strong action verbs use karo (e.g., Deployed, Optimized, Engineered, Automated).')
        else:
            score += 2
            tips.append('- [Writing] Kam action verbs hain. Har bullet point action verb se start karo.')

        # E. Length / Density (10 pts)
        if 300 <= word_count <= 750:
            score += 10
        elif 180 <= word_count < 300:
            score += 6
            tips.append(f'- [Length] Resume thoda short hai ({word_count} words). Ideal 1-page range 300-750 words hai.')
        elif word_count > 750:
            score += 6
            tips.append(f'- [Length] Resume thoda lamba hai ({word_count} words). Crisp aur relevant rakho.')
        else:
            score += 2
            tips.append(f'- [Length] Resume bahut chhota hai ({word_count} words). Projects aur experience detail karo.')

        # F. Role-Specific Keyword Matching (30 pts)
        role_map = {
            'python': ['python', 'django', 'flask', 'fastapi', 'sql', 'postgresql', 'rest api', 'docker', 'git', 'pytest', 'unit testing'],
            'full stack': ['javascript', 'react', 'node.js', 'express', 'sql', 'postgresql', 'mongodb', 'rest api', 'html', 'css', 'docker', 'git'],
            'frontend': ['html', 'css', 'javascript', 'typescript', 'react', 'next.js', 'tailwind', 'responsive', 'git', 'rest api'],
            'backend': ['python', 'node.js', 'sql', 'postgresql', 'mongodb', 'rest api', 'docker', 'redis', 'linux', 'aws', 'system design'],
            'data': ['python', 'sql', 'pandas', 'numpy', 'machine learning', 'matplotlib', 'statistics', 'jupyter', 'scikit-learn'],
        }
        r_low = target_role.lower()
        target_kws = None
        for k, v in role_map.items():
            if k in r_low:
                target_kws = v
                break

        if target_kws:
            matched_kws = [kw for kw in target_kws if kw in lower]
            missing_kws = [kw for kw in target_kws if kw not in lower]
            role_score = int(round((len(matched_kws) / len(target_kws)) * 30))
            score += role_score
            if missing_kws:
                tips.append(f'- [Missing Keywords for "{target_role}"]: {", ".join(missing_kws)}')
        else:
            # No specific target role given -> evaluate depth of detected skills
            depth_score = min(len(detected_skills) * 2, 24)
            score += depth_score
            if not target_role:
                tips.append('- [Tip] Exact ATS score ke liye upar "Target Role" field bharo (e.g., Python Developer, Full Stack).')

        score = max(0, min(score, 100))

        # 3. Optional Gemini AI Deep Critique (only if GEMINI_API_KEY is configured)
        ai_note = ''
        api_key = os.getenv('GEMINI_API_KEY', '').strip()
        if api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-3.5-flash-lite')
                prompt = (
                    f"Act as a strict senior technical recruiter. Target role: {target_role or 'Software Developer'}. "
                    "In 3 concise bullet points (max 15 words each), list the biggest real weaknesses in this resume text:\n"
                    + text_clean[:3500]
                )
                resp = model.generate_content(prompt)
                if resp and resp.text:
                    ai_note = '\n\nAI Recruiter Review:\n' + resp.text.strip()
            except Exception:
                ai_note = ''

        feedback = ('\n'.join(tips) if tips else '- Resume strong aur ATS-ready hai! Har job description ke hisaab se keywords tweak karte rehna.') + ai_note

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

@main_bp.route("/settings", methods=["GET", "POST"])
def settings():
    message = None
    if request.method == "POST":
        session["full_name"] = request.form.get("full_name", "").strip()
        session["email"] = request.form.get("email", "").strip()
        session["target_role"] = request.form.get("target_role", "").strip()
        message = "Settings saved successfully!"
    return render_template("settings.html", message=message)
