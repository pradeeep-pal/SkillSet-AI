import os
import json
import re
import google.generativeai as genai


def _get_gemini_model():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_google_gemini_api_key_here":
        return None
    try:
        genai.configure(api_key=api_key)
        return genai.GenerativeModel("gemini-1.5-flash")
    except Exception:
        return None


def _extract_json(text):
    match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if match:
        return json.loads(match.group(1))
    return json.loads(text)


def generate_career_advice(education, skills_list, interests, target_role=""):
    skills_str = ", ".join(skills_list) if skills_list else "Python, HTML, CSS"
    model = _get_gemini_model()

    if model:
        prompt = f"""
        You are an expert IT Career Advisor. Analyze this student profile:
        - Education: {education}
        - Current Skills: {skills_str}
        - Interests: {interests}
        - Target Role: {target_role or "Open to suggestions"}

        Return ONLY valid JSON with this exact structure:
        {{
            "summary": "2-sentence personalized career overview",
            "careers": [
                {{
                    "title": "Role Title",
                    "match_score": 85,
                    "reason": "Why this fits their skills and education",
                    "required_skills": ["Skill 1", "Skill 2", "Skill 3", "Skill 4"]
                }}
            ],
            "next_steps": ["Actionable step 1", "Actionable step 2", "Actionable step 3"]
        }}
        Provide 3 career options.
        """
        try:
            response = model.generate_content(prompt)
            return _extract_json(response.text)
        except Exception as e:
            print(f"[AI Advisor Fallback] Gemini error: {e}")

    return {
        "summary": (
            f"Based on your {education} background and skills in {skills_str}, "
            "you have a solid foundation for modern software development and web engineering roles."
        ),
        "careers": [
            {
                "title": "Full-Stack Python Developer",
                "match_score": 84,
                "reason": "Combines backend logic with web UI development, ideal for Flask/Django portfolios.",
                "required_skills": ["Python", "Flask", "SQL", "JavaScript", "REST APIs", "Git"],
            },
            {
                "title": "Backend API Engineer",
                "match_score": 78,
                "reason": "Focuses on databases, server logic, authentication, and scalable APIs.",
                "required_skills": ["Python", "SQL", "PostgreSQL", "Docker", "Authentication", "System Design"],
            },
            {
                "title": "Frontend Web Developer",
                "match_score": 72,
                "reason": "Great fit if you enjoy building responsive, clean dashboards and user interfaces.",
                "required_skills": ["HTML5", "CSS3", "JavaScript", "Bootstrap", "React", "Responsive Design"],
            },
        ],
        "next_steps": [
            "Deploy one full-stack project with authentication and database on Railway or Render.",
            "Practice 1-2 Data Structures & Algorithms problems daily in C++ or Python.",
            "Add live demo links and a clear README to your GitHub repositories.",
        ],
        "is_fallback": True,
    }


def generate_learning_roadmap(target_role, missing_skills):
    missing_str = ", ".join(missing_skills) if missing_skills else "System Design, Docker, REST APIs"
    model = _get_gemini_model()

    if model:
        prompt = f"""
        Create a practical 6-task learning roadmap for a student targeting '{target_role}'.
        Focus on these missing skills: {missing_str}.

        Return ONLY a valid JSON array of objects:
        [
            {{
                "title": "Short actionable task title",
                "description": "1-sentence clear instruction",
                "frequency": "Daily" or "Weekly",
                "skill_tag": "Skill Name"
            }}
        ]
        """
        try:
            response = model.generate_content(prompt)
            tasks = _extract_json(response.text)
            if isinstance(tasks, list) and len(tasks) > 0:
                return tasks
        except Exception as e:
            print(f"[Roadmap Fallback] Gemini error: {e}")

    tasks = []
    for i, skill in enumerate(missing_skills[:4]):
        tasks.append({
            "title": f"Learn core concepts of {skill}",
            "description": f"Study documentation and build a small mini-demo using {skill}.",
            "frequency": "Daily" if i < 2 else "Weekly",
            "skill_tag": skill,
        })
    tasks.append({
        "title": f"Build a mini project for {target_role}",
        "description": "Combine your existing skills with newly learned tools and push to GitHub.",
        "frequency": "Weekly",
        "skill_tag": "Project",
    })
    tasks.append({
        "title": "Revise interview fundamentals",
        "description": "Review SQL queries, REST API status codes, and OOP concepts for 30 minutes.",
        "frequency": "Daily",
        "skill_tag": "Interview Prep",
    })
    return tasks


def analyze_resume_with_ai(resume_text, target_role="Full-Stack Developer"):
    model = _get_gemini_model()

    if model and len(resume_text.strip()) > 30:
        prompt = f"""
        You are a senior tech recruiter. Review this resume text for a '{target_role}' role:
        \"\"\"{resume_text[:4000]}\"\"\"

        Return ONLY valid JSON:
        {{
            "score": 78,
            "strengths": ["Strength 1", "Strength 2", "Strength 3"],
            "improvements": ["Improvement 1", "Improvement 2", "Improvement 3"],
            "extracted_skills": ["Skill 1", "Skill 2", "Skill 3"]
        }}
        """
        try:
            response = model.generate_content(prompt)
            return _extract_json(response.text)
        except Exception as e:
            print(f"[Resume AI Fallback] Gemini error: {e}")

    text_lower = resume_text.lower()
    known_skills = [
        "python", "flask", "django", "javascript", "html", "css", "sql", "sqlite",
        "mysql", "mongodb", "react", "node", "git", "github", "docker", "c++", "java",
        "rest", "api", "bootstrap"
    ]
    found = [s.title() for s in known_skills if s in text_lower]
    score = min(92, 50 + len(found) * 4 + (8 if "project" in text_lower else 0) + (6 if "github" in text_lower else 0))

    strengths = []
    if found:
        strengths.append(f"Detected relevant technical skills: {', '.join(found[:6])}.")
    if "project" in text_lower:
        strengths.append("Includes a projects section demonstrating hands-on work.")
    if "github" in text_lower or "linkedin" in text_lower:
        strengths.append("Provides online profile links for recruiter verification.")
    if not strengths:
        strengths.append("Clean PDF format uploaded successfully.")

    improvements = []
    if "github" not in text_lower:
        improvements.append("Add clickable GitHub repository links next to your projects.")
    if not any(word in text_lower for word in ["%", "improved", "built", "reduced", "increased"]):
        improvements.append("Quantify your project impact using metrics or action verbs.")
    if "docker" not in text_lower and "deploy" not in text_lower:
        improvements.append("Mention deployment platforms (Railway, Render, Vercel) or Docker basics.")
    if len(found) < 5:
        improvements.append("Add a dedicated Technical Skills section categorized by Languages, Frameworks, and Tools.")

    return {
        "score": score,
        "strengths": strengths,
        "improvements": improvements,
        "extracted_skills": found if found else ["General IT"],
        "is_fallback": True,
    }
