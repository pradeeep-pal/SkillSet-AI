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
    return render_template('dashboard.html')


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
    return render_template('resume.html')


@main_bp.route('/insights')
@login_required
def insights():
    return render_template('insights.html')