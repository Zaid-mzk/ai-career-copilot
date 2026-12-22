# AI Career Copilot

A Flask app that analyzes pasted or uploaded resumes against a target career role and returns Gemini-generated skills, gaps, roadmap steps, and interview questions.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1.3-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Vercel](https://img.shields.io/badge/Hosted_on-Vercel-000000?logo=vercel&logoColor=white)](https://vercel.com/)

**Live demo:** [ai-career-copilot-nine-omega.vercel.app](https://ai-career-copilot-nine-omega.vercel.app)

## Features

- Sign up, log in, and log out; passwords are hashed.
- Paste resume text or upload a PDF/DOCX file for in-memory extraction.
- Analyze a resume against a typed career goal.
- Receive Gemini-generated skills, missing skills, a roadmap, and interview questions.
- Save and revisit analysis history.
- Responsive dashboard with light/dark themes.
- `GET /healthz` endpoint for a database-independent function check.

## Tech stack

| Component | Technology |
| --- | --- |
| Web app | Flask |
| ORM | SQLAlchemy |
| Database | MySQL-compatible TiDB via PyMySQL |
| AI | Gemini via `google-genai` |
| PDF extraction | `pypdf` |
| DOCX extraction | `python-docx` |
| Tests | pytest |
| Deployment | Vercel Hobby |

## Architecture

```mermaid
flowchart LR
    Browser --> Flask[Flask routes]
    Flask --> Extract[Resume extraction<br/>pypdf / python-docx]
    Flask --> ORM[SQLAlchemy]
    ORM --> DB[(TiDB / MySQL)]
    Flask --> SDK[google-genai]
    SDK --> Gemini[Gemini API]
```

Resume files are parsed from the uploaded file object in memory. The resulting text and career goal are sent to Gemini; user accounts and saved reports use SQLAlchemy and the configured MySQL/TiDB database.

## Local setup

Run these commands in Windows PowerShell. Replace the clone URL with your repository URL:

```powershell
$repoUrl = Read-Host "Enter your repository clone URL"
git clone $repoUrl
Set-Location AI_CAREER_COPILOT
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
notepad .env
python app.py
```

Set the environment variables in `.env` before starting the app. When run directly, `app.py` creates missing tables and listens on `0.0.0.0`; the port defaults to `5000` and can be set with `PORT`. Open `http://localhost:5000`.

## Environment variables

| Variable | Description |
| --- | --- |
| `FLASK_SECRET_KEY` | Secret used to sign Flask session cookies. Use a unique, randomly generated value. |
| `DATABASE_URL` | Connection URL for the MySQL/TiDB database. Include required TLS options. |
| `GEMINI_API_KEY` | API key used by the Gemini SDK. |

Keep `.env` private and out of version control.

## Tests

The test suite currently contains **9 tests**. It uses in-memory SQLite and does not call Gemini or the configured MySQL/TiDB database.

```powershell
python -m pytest tests -q
```

## Deploy to Vercel

1. Push the repository to Git and import it in Vercel. Keep `app.py` and `requirements.txt` at the project root; Vercel detects the Flask app without a `vercel.json`.
2. In **Project Settings → Environment Variables**, configure `FLASK_SECRET_KEY`, `DATABASE_URL`, and `GEMINI_API_KEY` for the environments you use.
3. Ensure the database and required tables exist before deploying. Table creation runs only when `python app.py` is started directly; Vercel imports the Flask app without running schema creation.
4. Deploy and check `https://ai-career-copilot-nine-omega.vercel.app/healthz`.

`/healthz` returns `{"status":"ok"}` when the function responds. It intentionally does not check database or Gemini connectivity. Resume uploads are limited to 5 MB per file, and the total request limit is 6 MB.

For an existing database, back it up before widening the password column and migrating legacy plaintext passwords:

```sql
ALTER TABLE users MODIFY COLUMN password VARCHAR(255);
```

```powershell
python migrate_passwords.py
```

## Project structure

```text
.
├── ai.py
├── app.py
├── check_db.py
├── db.py
├── models.py
├── security.py
├── migrate_passwords.py
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── isrgrootx1.pem
├── static/
│   └── style.css
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── history.html
│   ├── login.html
│   └── signup.html
└── tests/
    └── test_app.py
```

## Screenshot

Add a project screenshot at `docs/screenshot.png` to display it here:

![Dashboard screenshot placeholder](docs/screenshot.png)

## Limitations and possible next steps

- Analysis is based on a typed career goal; there is no separate job-description input or JD-matching flow.
- There is no password-reset or email-verification flow.
- Request rate limiting is not implemented.
- The health endpoint checks function availability only, not downstream services.
