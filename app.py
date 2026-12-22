import json
import os

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, session
from werkzeug.exceptions import RequestEntityTooLarge

from ai import analyze_resume
from db import Base, SessionLocal, engine
from models import Reports, User
from pypdf import PdfReader
from security import hash_password, verify_password
import docx


load_dotenv()

MAX_RESUME_SIZE = 5 * 1024 * 1024
MAX_REQUEST_SIZE = MAX_RESUME_SIZE + 1024 * 1024

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY must be set in the environment or .env file")
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_SIZE


@app.errorhandler(RequestEntityTooLarge)
def handle_request_too_large(_error):
    if "user" not in session:
        return redirect("/login")
    return render_template(
        "dashboard.html",
        user=session["user"],
        result={"error": "Request too large. Resume files must be 5 MB or smaller."},
    ), _error.code or 413


@app.get("/healthz")
def healthz():
    return {"status": "ok"}, 200


@app.route("/")
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        if not email or not password:
            return "Email and password are required", 400
        if len(password) < 6:
            return "Password must be at least 6 characters", 400

        with SessionLocal() as db:
            existing_user = db.query(User).filter_by(email=email).first()
            if existing_user:
                return "User already exists"

            user = User(email=email, password=hash_password(password))
            db.add(user)
            db.commit()
            return redirect("/login")

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        with SessionLocal() as db:
            user = db.query(User).filter_by(email=email).first()
            password_matches, upgraded_hash = verify_password(
                user.password if user else None,
                password,
            )

            if user and password_matches:
                if upgraded_hash:
                    user.password = upgraded_hash
                    db.commit()
                session["user"] = user.email
                return redirect("/dashboard")

        return "Invalid credentials"

    return render_template("login.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user" not in session:
        return redirect("/login")
    result = None

    if request.method == "POST":
        user_goal = request.form.get("role")
        resume_text = request.form.get("resume")
        file = request.files.get("file")

        if file and file.filename:
            file.stream.seek(0, os.SEEK_END)
            file_size = file.stream.tell()
            file.stream.seek(0)

            if file_size > MAX_RESUME_SIZE:
                result = {"error": "Resume files must be 5 MB or smaller."}
            else:
                extension = os.path.splitext(file.filename)[1].lower()
                if extension not in {".pdf", ".docx"}:
                    result = {"error": "Please upload a PDF or DOCX resume."}
                elif extension == ".pdf":
                    try:
                        pdf_reader = PdfReader(file)
                        resume_text = "".join(
                            page.extract_text() or "" for page in pdf_reader.pages
                        )
                    except Exception as e:
                        result = {"error": f"PDF error: {str(e)}"}
                else:
                    try:
                        document = docx.Document(file)
                        resume_text = "\n".join(
                            paragraph.text for paragraph in document.paragraphs
                        )
                    except Exception as e:
                        result = {"error": f"Docx error: {str(e)}"}

        if not result:
            if not user_goal:
                result = {"error": "Please enter a career goal."}
            elif not resume_text:
                result = {"error": "Please paste or upload a resume."}
            else:
                try:
                    result = analyze_resume(resume_text, user_goal)

                    with SessionLocal() as db:
                        user = db.query(User).filter_by(email=session["user"]).first()
                        if user is None:
                            session.pop("user", None)
                            return redirect("/login")

                        report = Reports(
                            user_id=user.id,
                            resume_text=resume_text,
                            result=json.dumps(result),
                        )
                        db.add(report)
                        db.commit()
                except Exception as e:
                    result = {"error": f"AI error: {str(e)}"}

    return render_template(
        "dashboard.html",
        user=session["user"],
        result=result,
    )


@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login")

    with SessionLocal() as db:
        user = db.query(User).filter_by(email=session["user"]).first()
        if user is None:
            session.pop("user", None)
            return redirect("/login")

        reports = db.query(Reports).filter_by(user_id=user.id).all()
        parsed_reports = []

        for report in reports:
            try:
                parsed_result = json.loads(report.result)
            except (json.JSONDecodeError, TypeError):
                parsed_result = {}

            parsed_reports.append({
                "resume": report.resume_text,
                "result": parsed_result,
            })

    return render_template("history.html", reports=parsed_reports)


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=False)
