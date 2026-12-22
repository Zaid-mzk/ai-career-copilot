# AI Career Copilot

A Flask app that uses Gemini to analyze a resume against a career goal, identify skills and gaps, and suggest a roadmap and interview questions. It supports pasted resumes and PDF/DOCX uploads, account login, saved report history, and a responsive light/dark UI.

## Setup

1. Use Python 3.10 or newer and install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and set `FLASK_SECRET_KEY`, `DATABASE_URL`, and `GEMINI_API_KEY`. Never commit `.env`.
3. Start the app locally:

   ```powershell
   python app.py
   ```

The configured database must be reachable. For a production deployment, use a production WSGI server rather than Flask's development server.

## Existing database password migration

New passwords are stored as Werkzeug password hashes. Before using the new version with an existing MySQL/TiDB database, back up the database and expand the password column:

```sql
ALTER TABLE users MODIFY COLUMN password VARCHAR(255);
```

Then hash existing plaintext passwords:

```powershell
python migrate_passwords.py
```

The login flow also upgrades a legacy plaintext password after a successful login, which preserves existing accounts if the migration command has not yet been run.

## Tests

Tests use an in-memory SQLite database and do not call Gemini or the configured MySQL/TiDB database:

```powershell
python -m unittest discover -s tests -v
```

## Security notes

- Resume uploads are limited to PDF/DOCX and 5 MB per file. The full request is capped at 6 MB.
- Debug mode is disabled when running `app.py`.
- Set a unique, randomly generated `FLASK_SECRET_KEY` and keep all credentials in environment variables.
- Resume documents contain personal information. Only upload resumes with the user's consent and review the AI provider's data-handling terms before deployment.
