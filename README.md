
# ResumeLens AI - Industry Level SaaS Demo

ResumeLens AI is an industry-style AI Resume Analyzer built as a final-year project demo.

## Features

- Premium SaaS-style landing page
- Resume screening workspace
- PDF, DOCX, and TXT upload
- Candidate extraction: name, email, phone, LinkedIn, GitHub
- ATS score calculation
- Role-based skill matching
- Missing skill detection
- Keyword density and word count
- Strength and risk flag generation
- AI recruiter-style feedback using Ollama
- Resume bullet rewrite suggestions
- Interview questions
- 4-week learning roadmap
- Downloadable screening report
- Admin dashboard
- Role distribution analytics
- Candidate level distribution analytics

## Real AI

The project uses Ollama locally.

Recommended fast model:

```powershell
ollama pull llama3.2:1b
```

If Ollama is already running, do not run `ollama serve` again.

To check:

```powershell
ollama list
ollama run llama3.2:1b
```

## Run Project

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

Admin:

```text
http://127.0.0.1:5000/admin
Password: admin123
```

## Viva Explanation

This project solves the problem of manual resume screening. It helps students, recruiters, and placement teams evaluate resumes faster by comparing candidate skills with job role requirements. It generates ATS score, role match percentage, missing skills, AI feedback, interview questions, and improvement roadmap.
