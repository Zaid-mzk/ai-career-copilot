import io
import os
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from werkzeug.security import check_password_hash
from sqlalchemy.pool import StaticPool

with patch.dict(os.environ, {
    "FLASK_SECRET_KEY": "test-only-secret",
    "DATABASE_URL": "mysql+pymysql://localhost/test",
}):
    import db
    import app as app_module

from migrate_passwords import migrate_passwords
from models import Base, User
from security import hash_password


class TrackingSession(Session):
    instances = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.was_closed = False
        self.instances.append(self)

    def close(self):
        self.was_closed = True
        super().close()


class CareerCopilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=cls.engine)
        cls.session_factory = sessionmaker(bind=cls.engine, class_=TrackingSession)

    @classmethod
    def tearDownClass(cls):
        Base.metadata.drop_all(bind=cls.engine)
        cls.engine.dispose()

    def setUp(self):
        Base.metadata.drop_all(bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
        TrackingSession.instances.clear()
        app_module.SessionLocal = self.session_factory
        app_module.app.config.update(
            TESTING=True,
            MAX_CONTENT_LENGTH=app_module.MAX_REQUEST_SIZE,
        )
        self.client = app_module.app.test_client()

    def add_user(self, password, email="person@example.com"):
        with self.session_factory() as db_session:
            user = User(email=email, password=password)
            db_session.add(user)
            db_session.commit()
            return user.id

    def authenticate_client(self):
        with self.client.session_transaction() as user_session:
            user_session["user"] = "person@example.com"

    def test_healthz_returns_ok_without_database_or_ai_calls(self):
        with patch.object(app_module, "SessionLocal") as session_factory:
            with patch.object(app_module, "analyze_resume") as analyze_resume:
                response = self.client.get("/healthz")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})
        session_factory.assert_not_called()
        analyze_resume.assert_not_called()

    def test_signup_hashes_password_and_closes_session(self):
        session_count = len(TrackingSession.instances)
        response = self.client.post(
            "/signup",
            data={"email": "person@example.com", "password": "long-enough"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(TrackingSession.instances[session_count].was_closed)
        with self.session_factory() as db_session:
            user = db_session.query(User).filter_by(email="person@example.com").one()
            self.assertNotEqual(user.password, "long-enough")
            self.assertTrue(check_password_hash(user.password, "long-enough"))

    def test_signup_rejects_short_password(self):
        response = self.client.post(
            "/signup",
            data={"email": "person@example.com", "password": "short"},
        )
        self.assertEqual(response.status_code, 400)

    def test_login_verifies_hashed_password(self):
        self.add_user(hash_password("long-enough"))

        response = self.client.post(
            "/login",
            data={"email": "person@example.com", "password": "long-enough"},
        )

        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as user_session:
            self.assertEqual(user_session["user"], "person@example.com")

    def test_login_upgrades_legacy_plaintext_password(self):
        self.add_user("legacy-password")

        response = self.client.post(
            "/login",
            data={"email": "person@example.com", "password": "legacy-password"},
        )

        self.assertEqual(response.status_code, 302)
        with self.session_factory() as db_session:
            user = db_session.query(User).filter_by(email="person@example.com").one()
            self.assertTrue(check_password_hash(user.password, "legacy-password"))

    def test_migration_hashes_existing_plaintext_passwords(self):
        self.add_user("legacy-password", email="legacy@example.com")
        hashed_user_id = self.add_user(
            hash_password("already-hashed"),
            email="hashed@example.com",
        )

        with self.session_factory() as db_session:
            migrated = migrate_passwords(db_session)

        self.assertEqual(migrated, 1)
        with self.session_factory() as db_session:
            legacy_user = db_session.query(User).filter_by(email="legacy@example.com").one()
            hashed_user = db_session.query(User).filter_by(id=hashed_user_id).one()
            self.assertTrue(check_password_hash(legacy_user.password, "legacy-password"))
            self.assertTrue(check_password_hash(hashed_user.password, "already-hashed"))

    def test_dashboard_rejects_unsupported_upload_without_calling_ai(self):
        self.authenticate_client()
        with patch.object(app_module, "analyze_resume") as analyze_resume:
            response = self.client.post(
                "/dashboard",
                data={
                    "role": "Backend Engineer",
                    "file": (io.BytesIO(b"not a resume"), "resume.exe"),
                },
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please upload a PDF or DOCX resume.", response.data)
        analyze_resume.assert_not_called()

    def test_dashboard_rejects_oversized_upload(self):
        self.authenticate_client()
        with patch.object(app_module, "MAX_RESUME_SIZE", 16):
            response = self.client.post(
                "/dashboard",
                data={
                    "role": "Backend Engineer",
                    "file": (io.BytesIO(b"x" * 17), "resume.pdf"),
                },
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Resume files must be 5 MB or smaller.", response.data)

    def test_request_size_limit_returns_friendly_response(self):
        self.authenticate_client()
        app_module.app.config["MAX_CONTENT_LENGTH"] = 1024
        response = self.client.post(
            "/dashboard",
            data={
                "role": "Backend Engineer",
                "file": (io.BytesIO(b"x" * 2048), "resume.pdf"),
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 413)
        self.assertIn(b"Request too large.", response.data)


if __name__ == "__main__":
    unittest.main()
