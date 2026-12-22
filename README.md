# AI Career Copilot

**Live demo:** `https://<your-vercel-project>.vercel.app` (replace with your deployment URL)

AI Career Copilot analyzes a resume against a career goal and returns tailored skills, skill gaps, a roadmap, and interview questions.

## Features

- Resume analysis from pasted text or PDF/DOCX uploads
- Gemini-powered career insights
- User accounts and saved analysis history
- Responsive dashboard with light/dark themes
- In-memory upload processing with a 5 MB file limit
- Database-independent `GET /healthz` endpoint

## Tech stack

- Python, Flask, SQLAlchemy
- Google Gemini via `google-genai`
- MySQL/TiDB via PyMySQL
- `pypdf` and `python-docx` for resume extraction

## Local setup

1. Use Python 3.10 or newer and install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and set `FLASK_SECRET_KEY`, `DATABASE_URL`, and `GEMINI_API_KEY`. Never commit `.env`.
3. Start the app:

   ```powershell
   python app.py
   ```

When run directly, the app creates missing tables and listens on `0.0.0.0` using `PORT` (default `5000`). The health endpoint is available at `http://localhost:5000/healthz`.

## Deploy to Vercel Hobby

1. Push the project to a Git repository and import it into Vercel.
2. Keep the project root at the repository root. Vercel auto-detects the Flask app from `app.py` and `requirements.txt`; no `vercel.json` is needed.
3. Add these environment variables in **Project Settings → Environment Variables** for each environment you deploy:
   - `FLASK_SECRET_KEY` — a unique, randomly generated secret
   - `DATABASE_URL` — the MySQL/TiDB connection URL, including any required TLS options
   - `GEMINI_API_KEY` — your Gemini API key
4. Ensure the database and tables already exist before deploying. The app does not create or migrate tables during Vercel imports. For an existing database, back it up and follow the schema/password migration notes below.
5. Deploy, then check `https://<your-vercel-project>.vercel.app/healthz`. This endpoint confirms the function is responding; it intentionally does not test database or Gemini connectivity.

Vercel's filesystem is not used for uploaded resumes: PDF and DOCX content is processed from the uploaded file object in memory. Keep the request within the configured 6 MB total limit.

## Existing database password migration

New passwords are stored as Werkzeug password hashes. Before deploying to an existing MySQL/TiDB database, back it up and expand the password column:

```sql
ALTER TABLE users MODIFY COLUMN password VARCHAR(255);
```

Then hash existing plaintext passwords:

```powershell
python migrate_passwords.py
```

The login flow also upgrades a legacy plaintext password after a successful login if the migration command has not yet been run.

## Tests

Install pytest if it is not already available, then run the tests (they use in-memory SQLite and do not call Gemini or the configured database):

```powershell
python -m pip install pytest
python -m pytest tests -q
```
