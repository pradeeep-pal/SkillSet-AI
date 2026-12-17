from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, UserProfile, Skill, CareerGoal, LearningTask, ResumeAnalysis, ActivityLog
from services.ai_service import generate_career_advice, generate_learning_roadmap, analyze_resume_with_ai
from services.resume_service import allowed_file, save_uploaded_resume, extract_text_from_pdf

main_bp = Blueprint("main", __name__)

ROLE_REQUIREMENTS = {
    "Full-Stack Developer": ["Python", "Flask", "HTML5", "CSS3", "JavaScript", "SQL", "Git", "REST APIs"],
    "Backend Developer": ["Python", "Flask", "SQL", "PostgreSQL", "REST APIs", "Docker", "Git", "Authentication"],
    "Frontend Developer": ["HTML5", "CSS3", "JavaScript", "Bootstrap", "React", "Responsive Design", "Git"],
    "Data Analyst": ["Python", "SQL", "Excel", "Pandas", "Statistics", "Data Visualization", "Power BI"],
}


def log_activity(user_id, action):
    entry = ActivityLog(user_id=user_id, action=action)
    db.session.add(entry)
    db.session.commit()


def compute_skill_gap(user_skills, target_role):
    required = ROLE_REQUIREMENTS.get(target_role, ROLE_REQUIREMENTS["Full-Stack Developer"])
    user_skill_names = {s.name.strip().lower() for s in user_skills}

    matched = []
    missing = []
    for req in required:
        if any(req.lower() in us or us in req.lower() for us in user_skill_names):
            matched.append(req)
        else:
            missing.append(req)

    match_pct = int((len(matched) / len(required)) * 100) if required else 0
    return required, matched, missing, match_pct


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("main.login"))


@main_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        full_name = request.form.get("full_name", "").strip()

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("main.register"))

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return redirect(url_for("main.register"))

        if User.query.filter((User.email == email) | (User.username == username)).first():
            flash("An account with that email or username already exists.", "warning")
            return redirect(url_for("main.register"))

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        profile = UserProfile(user_id=user.id, full_name=full_name or username)
        db.session.add(profile)
        db.session.commit()

        log_activity(user.id, "Created SkillSet AI account.")
        login_user(user)
        flash("Account created successfully! Welcome to SkillSet AI.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("register.html")


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            log_activity(user.id, "Logged into dashboard.")
            flash("Welcome back!", "success")
            return redirect(url_for("main.dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@main_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    profile = current_user.profile
    skills = Skill.query.filter_by(user_id=current_user.id).all()
    tasks = LearningTask.query.filter_by(user_id=current_user.id).all()
    goals = CareerGoal.query.filter_by(user_id=current_user.id).order_by(CareerGoal.created_at.desc()).limit(3).all()
    activities = ActivityLog.query.filter_by(user_id=current_user.id).order_by(ActivityLog.created_at.desc()).limit(5).all()
    latest_resume = ResumeAnalysis.query.filter_by(user_id=current_user.id).order_by(ResumeAnalysis.created_at.desc()).first()

    target_role = profile.target_role if profile else "Full-Stack Developer"
    _, _, missing_skills, match_pct = compute_skill_gap(skills, target_role)

    completed_tasks = sum(1 for t in tasks if t.is_completed)
    total_tasks = len(tasks)
    task_pct = int((completed_tasks / total_tasks) * 100) if total_tasks else 0

    readiness_score = int((match_pct * 0.6) + (task_pct * 0.4)) if (skills or tasks) else 25

    skill_labels = [s.name for s in skills[:6]] or ["Python", "HTML5", "CSS3", "SQL"]
    skill_values = [s.proficiency for s in skills[:6]] or [0, 0, 0, 0]

    return render_template(
        "dashboard.html",
        profile=profile,
        skills=skills,
        tasks=tasks,
        completed_tasks=completed_tasks,
        total_tasks=total_tasks,
        task_pct=task_pct,
        readiness_score=readiness_score,
        goals=goals,
        activities=activities,
        latest_resume=latest_resume,
        missing_skills=missing_skills,
        skill_labels=skill_labels,
        skill_values=skill_values,
    )


@main_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_profile = current_user.profile
    if not user_profile:
        user_profile = UserProfile(user_id=current_user.id, full_name=current_user.username)
        db.session.add(user_profile)
        db.session.commit()

    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_profile":
            user_profile.full_name = request.form.get("full_name", "").strip()
            user_profile.education = request.form.get("education", "").strip()
            user_profile.qualification = request.form.get("qualification", "").strip()
            user_profile.interests = request.form.get("interests", "").strip()
            user_profile.target_role = request.form.get("target_role", "Full-Stack Developer")
            user_profile.bio = request.form.get("bio", "").strip()
            db.session.commit()
            log_activity(current_user.id, "Updated profile details.")
            flash("Profile updated successfully!", "success")

        elif action == "add_skill":
            name = request.form.get("skill_name", "").strip()
            category = request.form.get("category", "Technical")
            proficiency = int(request.form.get("proficiency", 60))
            if name:
                skill = Skill(
                    user_id=current_user.id,
                    name=name,
                    category=category,
                    proficiency=max(0, min(100, proficiency)),
                )
                db.session.add(skill)
                db.session.commit()
                log_activity(current_user.id, f"Added skill: {name} ({proficiency}%).")
                flash(f"Skill '{name}' added!", "success")

        return redirect(url_for("main.profile"))

    skills = Skill.query.filter_by(user_id=current_user.id).order_by(Skill.proficiency.desc()).all()
    return render_template("profile.html", profile=user_profile, skills=skills, roles=list(ROLE_REQUIREMENTS.keys()))


@main_bp.route("/skills/delete/<int:skill_id>", methods=["POST"])
@login_required
def delete_skill(skill_id):
    skill = Skill.query.filter_by(id=skill_id, user_id=current_user.id).first_or_404()
    db.session.delete(skill)
    db.session.commit()
    flash(f"Removed skill '{skill.name}'.", "info")
    return redirect(url_for("main.profile"))


@main_bp.route("/advisor", methods=["GET", "POST"])
@login_required
def advisor():
    profile = current_user.profile
    skills = Skill.query.filter_by(user_id=current_user.id).all()
    advice = None

    if request.method == "POST":
        education = request.form.get("education", profile.education if profile else "BCA")
        interests = request.form.get("interests", profile.interests if profile else "Web Development")
        target_role = request.form.get("target_role", profile.target_role if profile else "")
        custom_skills = request.form.get("skills", "")

        skills_list = [s.strip() for s in custom_skills.split(",") if s.strip()] if custom_skills else [s.name for s in skills]
        advice = generate_career_advice(education, skills_list, interests, target_role)

        if advice and "careers" in advice:
            for c in advice["careers"][:3]:
                goal = CareerGoal(
                    user_id=current_user.id,
                    role_title=c.get("title", "Developer"),
                    reason=c.get("reason", ""),
                    match_score=int(c.get("match_score", 70)),
                )
                db.session.add(goal)
            db.session.commit()
            log_activity(current_user.id, "Generated AI career suggestions.")

    saved_goals = CareerGoal.query.filter_by(user_id=current_user.id).order_by(CareerGoal.created_at.desc()).limit(6).all()
    return render_template("advisor.html", profile=profile, skills=skills, advice=advice, saved_goals=saved_goals)


@main_bp.route("/skill-gap")
@login_required
def skill_gap():
    profile = current_user.profile
    target_role = request.args.get("role", profile.target_role if profile else "Full-Stack Developer")
    skills = Skill.query.filter_by(user_id=current_user.id).all()
    required, matched, missing, match_pct = compute_skill_gap(skills, target_role)

    return render_template(
        "skill_gap.html",
        target_role=target_role,
        roles=list(ROLE_REQUIREMENTS.keys()),
        required=required,
        matched=matched,
        missing=missing,
        match_pct=match_pct,
        skills=skills,
    )


@main_bp.route("/roadmap", methods=["GET", "POST"])
@login_required
def roadmap():
    profile = current_user.profile
    target_role = profile.target_role if profile else "Full-Stack Developer"
    skills = Skill.query.filter_by(user_id=current_user.id).all()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "generate_ai":
            _, _, missing, _ = compute_skill_gap(skills, target_role)
            new_tasks = generate_learning_roadmap(target_role, missing)
            for t in new_tasks:
                task = LearningTask(
                    user_id=current_user.id,
                    title=t.get("title", "Study task"),
                    description=t.get("description", ""),
                    frequency=t.get("frequency", "Daily"),
                    skill_tag=t.get("skill_tag", "General"),
                    due_date=datetime.utcnow().strftime("%Y-%m-%d"),
                )
                db.session.add(task)
            db.session.commit()
            log_activity(current_user.id, f"Generated AI learning roadmap for {target_role}.")
            flash("Personalized roadmap generated!", "success")

        elif action == "add_task":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            frequency = request.form.get("frequency", "Daily")
            skill_tag = request.form.get("skill_tag", "General").strip()
            if title:
                task = LearningTask(
                    user_id=current_user.id,
                    title=title,
                    description=description,
                    frequency=frequency,
                    skill_tag=skill_tag or "General",
                    due_date=datetime.utcnow().strftime("%Y-%m-%d"),
                )
                db.session.add(task)
                db.session.commit()
                log_activity(current_user.id, f"Added learning task: {title}.")
                flash("Task added to roadmap!", "success")

        return redirect(url_for("main.roadmap"))

    tasks = LearningTask.query.filter_by(user_id=current_user.id).order_by(LearningTask.is_completed.asc(), LearningTask.created_at.desc()).all()
    completed = sum(1 for t in tasks if t.is_completed)
    total = len(tasks)
    progress_pct = int((completed / total) * 100) if total else 0

    return render_template("roadmap.html", tasks=tasks, completed=completed, total=total, progress_pct=progress_pct, target_role=target_role)


@main_bp.route("/roadmap/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = LearningTask.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    task.is_completed = not task.is_completed
    db.session.commit()
    status = "completed" if task.is_completed else "reopened"
    log_activity(current_user.id, f"Marked task '{task.title}' as {status}.")
    return redirect(url_for("main.roadmap"))


@main_bp.route("/roadmap/delete/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    task = LearningTask.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "info")
    return redirect(url_for("main.roadmap"))


@main_bp.route("/resume", methods=["GET", "POST"])
@login_required
def resume():
    profile = current_user.profile
    target_role = profile.target_role if profile else "Full-Stack Developer"

    if request.method == "POST":
        if "resume_file" not in request.files:
            flash("No file selected.", "danger")
            return redirect(url_for("main.resume"))

        file = request.files["resume_file"]
        if file.filename == "":
            flash("Please choose a PDF file.", "warning")
            return redirect(url_for("main.resume"))

        if not allowed_file(file.filename, current_app.config["ALLOWED_EXTENSIONS"]):
            flash("Only PDF files are allowed.", "danger")
            return redirect(url_for("main.resume"))

        unique_name, filepath = save_uploaded_resume(file, current_app.config["UPLOAD_FOLDER"], current_user.id)
        text = extract_text_from_pdf(filepath)
        result = analyze_resume_with_ai(text, target_role)

        analysis = ResumeAnalysis(
            user_id=current_user.id,
            filename=unique_name,
            score=int(result.get("score", 65)),
            strengths="|".join(result.get("strengths", [])),
            improvements="|".join(result.get("improvements", [])),
            extracted_skills=", ".join(result.get("extracted_skills", [])),
        )
        db.session.add(analysis)
        db.session.commit()

        log_activity(current_user.id, f"Analyzed resume ({analysis.score}/100).")
        flash("Resume analyzed successfully!", "success")
        return redirect(url_for("main.resume"))

    analyses = ResumeAnalysis.query.filter_by(user_id=current_user.id).order_by(ResumeAnalysis.created_at.desc()).all()
    return render_template("resume.html", analyses=analyses, target_role=target_role)


@main_bp.route("/insights")
@login_required
def insights():
    skills = Skill.query.filter_by(user_id=current_user.id).all()
    tasks = LearningTask.query.filter_by(user_id=current_user.id).all()
    resumes = ResumeAnalysis.query.filter_by(user_id=current_user.id).order_by(ResumeAnalysis.created_at.asc()).all()

    completed_tasks = sum(1 for t in tasks if t.is_completed)
    pending_tasks = len(tasks) - completed_tasks

    skill_labels = [s.name for s in skills] or ["Python", "Flask", "SQL", "HTML/CSS"]
    skill_values = [s.proficiency for s in skills] or [0, 0, 0, 0]

    resume_labels = [r.created_at.strftime("%b %d") for r in resumes]
    resume_scores = [r.score for r in resumes]

    return render_template(
        "insights.html",
        skills=skills,
        tasks=tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        skill_labels=skill_labels,
        skill_values=skill_values,
        resume_labels=resume_labels,
        resume_scores=resume_scores,
    )
