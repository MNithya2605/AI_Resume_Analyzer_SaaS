
from flask import Flask, render_template, request, send_file, redirect, url_for
import os
import re
import json
import datetime
import requests
from PyPDF2 import PdfReader
from docx import Document

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
REPORT_FOLDER = "reports"
DATA_FILE = "data/history.json"
ADMIN_PASSWORD = "admin123"

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
FAST_MODEL = "llama3.2:1b"
BACKUP_MODEL = "llama3"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)
os.makedirs("data", exist_ok=True)

ROLE_SKILLS = {
    "Data Analyst": ["python", "sql", "excel", "power bi", "pandas", "data visualization", "statistics"],
    "Data Scientist": ["python", "machine learning", "statistics", "pandas", "numpy", "scikit-learn", "sql"],
    "Business Analyst": ["excel", "sql", "power bi", "communication", "business analysis", "dashboard", "documentation"],
    "AI Engineer": ["python", "machine learning", "deep learning", "nlp", "tensorflow", "pytorch", "llm"],
    "Web Developer": ["html", "css", "javascript", "react", "node", "api", "bootstrap"],
    "Frontend Developer": ["html", "css", "javascript", "react", "responsive design", "bootstrap"],
    "Backend Developer": ["python", "flask", "django", "api", "sql", "database", "authentication"],
    "Full Stack Developer": ["html", "css", "javascript", "react", "python", "flask", "database"],
    "Python Developer": ["python", "oop", "flask", "django", "api", "sql", "git"],
    "Software Tester": ["manual testing", "automation testing", "selenium", "test cases", "bug reporting"],
    "Cyber Security Analyst": ["network security", "linux", "vulnerability", "firewall", "cyber security", "risk assessment"],
    "Cloud Engineer": ["aws", "azure", "cloud", "linux", "docker", "networking", "devops"],
    "DevOps Engineer": ["linux", "docker", "kubernetes", "jenkins", "git", "ci/cd", "aws"],
    "UI/UX Designer": ["figma", "wireframe", "prototype", "user research", "ui design", "ux design"],
    "Digital Marketing Analyst": ["seo", "google analytics", "excel", "dashboard", "meta ads", "campaign analysis"],
    "Database Administrator": ["sql", "mysql", "database", "backup", "normalization", "query optimization"],
    "Mobile App Developer": ["android", "flutter", "dart", "java", "kotlin", "api", "firebase"],
    "HR Recruiter": ["communication", "screening", "interview", "hr", "recruitment", "linkedin"],
    "Service Desk Analyst": ["troubleshooting", "windows", "networking", "ticketing", "communication", "technical support"],
    "IT Support Engineer": ["windows", "linux", "networking", "hardware", "software", "troubleshooting", "ticketing"],
    "Product Analyst": ["sql", "excel", "dashboard", "statistics", "product analytics", "a/b testing", "communication"]
}

ALL_SKILLS = sorted(set(skill for skills in ROLE_SKILLS.values() for skill in skills))

SECTION_KEYWORDS = {
    "contact": ["email", "phone", "linkedin", "github"],
    "summary": ["summary", "objective", "profile"],
    "skills": ["skills", "technical skills", "tools"],
    "education": ["education", "bca", "b.tech", "degree", "college", "university"],
    "experience": ["experience", "intern", "internship", "worked", "company", "employment"],
    "projects": ["project", "projects", "dashboard", "website", "application", "model"],
    "certifications": ["certification", "certificate", "course", "training"],
    "achievements": ["achievement", "award", "rank", "published", "publication"]
}

def read_pdf(path):
    text = ""
    try:
        reader = PdfReader(path)
        for page in reader.pages:
            text += page.extract_text() or ""
    except Exception:
        text = ""
    return text

def read_docx(path):
    text = ""
    try:
        doc = Document(path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    except Exception:
        text = ""
    return text

def extract_text(path):
    ext = path.lower().split(".")[-1]
    if ext == "pdf":
        return read_pdf(path)
    if ext == "docx":
        return read_docx(path)
    if ext == "txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    return ""

def clean_text(text):
    return re.sub(r"\s+", " ", text).strip().lower()

def extract_candidate(text):
    email = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone = re.findall(r"(?:\+91[-\s]?)?[6-9]\d{9}", text)
    linkedin = re.findall(r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s]+", text, flags=re.I)
    github = re.findall(r"(?:https?://)?(?:www\.)?github\.com/[^\s]+", text, flags=re.I)

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = "Unknown Candidate"
    for line in lines[:5]:
        if "@" not in line and not re.search(r"\d{6,}", line):
            name = line[:70]
            break

    return {
        "name": name,
        "email": email[0] if email else "Not found",
        "phone": phone[0] if phone else "Not found",
        "linkedin": linkedin[0] if linkedin else "Not found",
        "github": github[0] if github else "Not found"
    }

def detect_skills(text):
    lower = clean_text(text)
    found = []
    for skill in ALL_SKILLS:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, lower):
            found.append(skill)
    return sorted(set(found))

def detect_sections(text):
    lower = clean_text(text)
    result = {}
    for section, words in SECTION_KEYWORDS.items():
        result[section] = any(word in lower for word in words)
    return result

def keyword_density(text):
    words = re.findall(r"[a-zA-Z+#.]+", clean_text(text))
    total_words = len(words) or 1
    skill_words = sum(1 for skill in ALL_SKILLS if skill in clean_text(text))
    return round((skill_words / total_words) * 100, 2), total_words

def calculate_analysis(text, role):
    skills_found = detect_skills(text)
    required = ROLE_SKILLS.get(role, [])
    matched = [s for s in required if s in skills_found]
    missing = [s for s in required if s not in skills_found]
    sections = detect_sections(text)
    density, total_words = keyword_density(text)

    skill_score = int((len(matched) / len(required)) * 35) if required else 0
    section_score = sum(5 for k in ["contact", "summary", "skills", "education", "experience", "projects", "certifications"] if sections.get(k))
    section_score = min(section_score, 30)
    ats_score = 0
    ats_score += 15 if total_words >= 120 else 6
    ats_score += 10 if sections.get("contact") else 2
    ats_score += 10 if len(skills_found) >= 5 else 4

    impact_score = 0
    impact_terms = ["increased", "improved", "reduced", "created", "developed", "analyzed", "built", "automated", "%"]
    for term in impact_terms:
        if term in clean_text(text):
            impact_score += 2
    impact_score = min(impact_score, 15)

    total_score = min(100, skill_score + section_score + ats_score + impact_score)
    role_match = int((len(matched) / len(required)) * 100) if required else 0

    strengths = []
    risks = []

    if role_match >= 70:
        strengths.append("Strong alignment with selected job role.")
    else:
        risks.append("Resume needs more role-specific keywords.")

    if sections.get("projects"):
        strengths.append("Project section is available.")
    else:
        risks.append("Project section is missing or weak.")

    if sections.get("experience"):
        strengths.append("Experience or internship details are available.")
    else:
        risks.append("Experience/internship section is missing.")

    if sections.get("contact"):
        strengths.append("Contact details are present.")
    else:
        risks.append("Contact details are incomplete.")

    if total_words < 120:
        risks.append("Resume content is too short for strong ATS ranking.")

    return {
        "skills_found": skills_found,
        "required_skills": required,
        "matched_skills": matched,
        "missing_skills": missing,
        "role_match": role_match,
        "total_score": total_score,
        "keyword_density": density,
        "word_count": total_words,
        "sections": sections,
        "strengths": strengths,
        "risks": risks,
        "breakdown": {
            "Role Skills": skill_score,
            "Resume Sections": section_score,
            "ATS Quality": ats_score,
            "Impact Words": impact_score
        }
    }

def fallback_ai(analysis, role):
    score = analysis["total_score"]
    missing = analysis["missing_skills"]

    if score >= 85:
        level = "Top Candidate"
        summary = "This resume looks strong and highly relevant for the selected role."
    elif score >= 70:
        level = "Interview Ready"
        summary = "This resume is good, but improving missing keywords and project impact will increase shortlisting chances."
    elif score >= 50:
        level = "Needs Optimization"
        summary = "This resume has useful content, but needs clearer structure, stronger projects, and more role-specific skills."
    else:
        level = "Not Ready"
        summary = "This resume requires major improvement before applying for this job role."

    return {
        "ai_status": "Fast fallback AI engine used. Real AI activates when Ollama model is available.",
        "level": level,
        "summary": summary,
        "recruiter_view": f"For {role}, the candidate shows {analysis['role_match']}% role alignment with {len(analysis['matched_skills'])} matched required skills.",
        "suggestions": [
            "Add missing role keywords: " + (", ".join(missing[:6]) if missing else "No major missing skills found."),
            "Rewrite project bullets using action + tool + result format.",
            "Add measurable results like percentage improvement, accuracy, time saved, or dashboard insights.",
            "Add GitHub/LinkedIn/certification links to improve credibility.",
            "Keep resume content structured using Summary, Skills, Projects, Experience, Education, and Certifications."
        ],
        "resume_rewrite": [
            "Built a role-specific project using relevant tools and presented the outcome through measurable insights.",
            "Analyzed data, solved practical problems, and created reports/dashboards to support better decision-making.",
            "Collaborated on academic/internship tasks and improved technical understanding through hands-on implementation."
        ],
        "questions": [
            f"Why are you suitable for the {role} role?",
            "Explain your best project and the technologies used.",
            "What problem did your project solve?",
            "How did you validate or measure your project output?",
            "Which missing skill are you currently learning and why?"
        ],
        "roadmap": [
            "Week 1: Improve resume structure and add missing ATS sections.",
            "Week 2: Learn top missing skills from the selected role.",
            "Week 3: Build one role-specific project and upload it to GitHub.",
            "Week 4: Practice interview questions and update LinkedIn portfolio."
        ]
    }

def build_ai_prompt(text, role, analysis):
    return f"""
You are an expert SaaS resume screening assistant.
Analyze the resume for role: {role}.
Keep answer concise and practical.

Score: {analysis['total_score']}/100
Role match: {analysis['role_match']}%
Matched skills: {analysis['matched_skills']}
Missing skills: {analysis['missing_skills']}
Sections: {analysis['sections']}
Resume excerpt:
{text[:1400]}

Return only valid JSON:
{{
"level":"short candidate label",
"summary":"2 sentence professional summary",
"recruiter_view":"one sentence recruiter-style evaluation",
"suggestions":["5 short improvement points"],
"resume_rewrite":["3 improved bullet points for resume"],
"questions":["5 interview questions"],
"roadmap":["4 weekly learning steps"]
}}
"""

def ask_ollama(text, role, analysis):
    prompt = build_ai_prompt(text, role, analysis)
    for model in [FAST_MODEL, BACKUP_MODEL]:
        try:
            response = requests.post(
                OLLAMA_URL,
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.2, "num_predict": 450}
                },
                timeout=8
            )
            if response.status_code != 200:
                continue
            raw = response.json().get("response", "")
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start == -1 or end == 0:
                continue
            data = json.loads(raw[start:end])
            data["ai_status"] = f"Real AI generated using Ollama model: {model}"
            return data
        except Exception:
            continue
    return None

def save_history(record):
    history = []
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []
    history.append(record)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4)

def load_history():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def create_report(candidate, role, analysis, ai):
    filename = f"saas_resume_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    path = os.path.join(REPORT_FOLDER, filename)

    lines = [
        "RESUMELENS AI - CANDIDATE SCREENING REPORT",
        "=" * 55,
        f"Candidate: {candidate['name']}",
        f"Email: {candidate['email']}",
        f"Phone: {candidate['phone']}",
        f"LinkedIn: {candidate['linkedin']}",
        f"GitHub: {candidate['github']}",
        f"Target Role: {role}",
        "",
        f"Overall Resume Score: {analysis['total_score']}/100",
        f"Role Match: {analysis['role_match']}%",
        f"Keyword Density: {analysis['keyword_density']}%",
        f"Word Count: {analysis['word_count']}",
        "",
        "Matched Skills: " + ", ".join(analysis["matched_skills"]),
        "Missing Skills: " + ", ".join(analysis["missing_skills"]),
        "",
        "AI Candidate Level:",
        ai.get("level", ""),
        "",
        "AI Summary:",
        ai.get("summary", ""),
        "",
        "Recruiter View:",
        ai.get("recruiter_view", ""),
        "",
        "Improvement Suggestions:"
    ]

    for item in ai.get("suggestions", []):
        lines.append("- " + item)

    lines.append("")
    lines.append("Resume Bullet Rewrite:")
    for item in ai.get("resume_rewrite", []):
        lines.append("- " + item)

    lines.append("")
    lines.append("Interview Questions:")
    for item in ai.get("questions", []):
        lines.append("- " + item)

    lines.append("")
    lines.append("Learning Roadmap:")
    for item in ai.get("roadmap", []):
        lines.append("- " + item)

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return filename

@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    if request.method == "POST":
        role = request.form.get("role")
        resume_file = request.files.get("resume")

        if not resume_file or resume_file.filename == "":
            return render_template("index.html", roles=ROLE_SKILLS.keys(), error="Please upload a resume.")

        filename = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_") + resume_file.filename
        path = os.path.join(UPLOAD_FOLDER, filename)
        resume_file.save(path)

        text = extract_text(path)
        if not text.strip():
            return render_template("index.html", roles=ROLE_SKILLS.keys(), error="Text extraction failed. Use PDF, DOCX, or TXT.")

        candidate = extract_candidate(text)
        analysis = calculate_analysis(text, role)
        ai = ask_ollama(text, role, analysis)
        if ai is None:
            ai = fallback_ai(analysis, role)

        report_file = create_report(candidate, role, analysis, ai)

        record = {
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "name": candidate["name"],
            "role": role,
            "score": analysis["total_score"],
            "match": analysis["role_match"],
            "level": ai.get("level", "Unknown"),
            "ai_status": ai.get("ai_status", "Unknown")
        }
        save_history(record)

        result = {
            "candidate": candidate,
            "role": role,
            "analysis": analysis,
            "ai": ai,
            "report_file": report_file
        }

    return render_template("index.html", roles=ROLE_SKILLS.keys(), result=result)

@app.route("/download/<filename>")
def download(filename):
    return send_file(os.path.join(REPORT_FOLDER, filename), as_attachment=True)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    authenticated = False
    history = []
    stats = {}

    if request.method == "POST":
        password = request.form.get("password")
        if password != ADMIN_PASSWORD:
            return render_template("admin.html", authenticated=False, error="Invalid password.")

        authenticated = True
        history = load_history()
        total = len(history)
        avg_score = round(sum(x["score"] for x in history) / total, 2) if total else 0
        avg_match = round(sum(x["match"] for x in history) / total, 2) if total else 0

        role_count = {}
        level_count = {}
        for item in history:
            role_count[item["role"]] = role_count.get(item["role"], 0) + 1
            level_count[item.get("level", "Unknown")] = level_count.get(item.get("level", "Unknown"), 0) + 1

        stats = {
            "total": total,
            "avg_score": avg_score,
            "avg_match": avg_match,
            "role_count": role_count,
            "level_count": level_count
        }

    return render_template("admin.html", authenticated=authenticated, history=history, stats=stats)

if __name__ == "__main__":
    app.run(debug=True)
