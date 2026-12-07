"""Smoke tests for every page and the main flows.  Run:  python -m unittest discover tests -v"""
import re
import tempfile
import unittest
from pathlib import Path

from app import create_app
from app.models import Prediction, User, db
from config import Config

ANSWERS = dict(gender="Female", age="21", cgpa="6.5", degree="BSc", academic_pressure="5", study_satisfaction="2",
               financial_stress="4", study_hours="11", sleep_duration="Less than 5 hours", dietary_habits="Unhealthy",
               family_history="Yes", suicidal_thoughts="Yes")


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + str(Path(tempfile.mkdtemp()) / "test.db")
    ADMIN_EMAIL = "admin@test.local"
    ADMIN_PASSWORD = "AdminTest123"


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)

    def setUp(self):
        self.c = self.app.test_client()

    def csrf(self, url="/login"):
        html = self.c.get(url).get_data(as_text=True)
        return re.search(r'name="csrf-token" content="([^"]+)"', html).group(1)

    def login(self, email, pw):
        tok = self.csrf()
        return self.c.post("/login", data={"email": email, "password": pw, "csrf_token": tok}, follow_redirects=True)

    def register(self, email="student@test.local"):
        tok = self.csrf("/register")
        return self.c.post("/register", data={"name": "Test Student", "email": email, "password": "Student123",
                                              "confirm": "Student123", "consent": "on", "csrf_token": tok},
                           follow_redirects=True)

    # ---------------------------------------------------------------- tests
    def test_public_pages(self):
        for url in ["/", "/about", "/help", "/questionnaire", "/login", "/register", "/lang/fr", "/"]:
            self.assertEqual(self.c.get(url, follow_redirects=True).status_code, 200, url)

    def test_private_pages_need_login(self):
        for url in ["/dashboard", "/history", "/profile", "/settings", "/admin/users"]:
            self.assertEqual(self.c.get(url).status_code, 302, url)

    def test_post_without_csrf_is_rejected(self):
        self.assertEqual(self.c.post("/questionnaire", data=ANSWERS).status_code, 400)

    def test_guest_prediction(self):
        tok = self.csrf("/questionnaire")
        r = self.c.post("/questionnaire", data={**ANSWERS, "csrf_token": tok}, follow_redirects=True)
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("High risk", html)
        self.assertIn("What-if simulator", html)
        self.assertEqual(self.c.get("/result/0/pdf").mimetype, "application/pdf")
        w = self.c.post("/api/what-if", json={**ANSWERS, "sleep_duration": "7-8 hours"}, headers={"X-CSRF-Token": tok})
        self.assertIn("probability", w.get_json())

    def test_invalid_answers(self):
        tok = self.csrf("/questionnaire")
        r = self.c.post("/questionnaire", data={**ANSWERS, "age": "200", "csrf_token": tok})
        self.assertIn("missing or invalid", r.get_data(as_text=True))

    def test_student_flow(self):
        self.register("flow@test.local")
        tok = self.csrf("/questionnaire")
        r = self.c.post("/questionnaire", data={**ANSWERS, "csrf_token": tok})
        self.assertEqual(r.status_code, 302)
        for url in ["/dashboard", "/visualization", "/model-performance", "/history", "/profile", "/settings",
                    r.headers["Location"], r.headers["Location"] + "/pdf"]:
            self.assertEqual(self.c.get(url).status_code, 200, url)
        self.assertEqual(self.c.get("/admin/users").status_code, 403)
        with self.app.app_context():
            u = User.query.filter_by(email="flow@test.local").first()
            self.assertEqual(u.predictions.count(), 1)

    def test_student_cannot_see_others_results(self):
        self.register("owner@test.local")
        tok = self.csrf("/questionnaire")
        loc = self.c.post("/questionnaire", data={**ANSWERS, "csrf_token": tok}).headers["Location"]
        self.c.get("/logout")
        self.register("intruder@test.local")
        self.assertEqual(self.c.get(loc).status_code, 403)

    def test_admin_pages(self):
        self.login("admin@test.local", "AdminTest123")
        for url in ["/dashboard", "/visualization", "/model-performance", "/settings", "/admin/users",
                    "/admin/users?tab=alerts", "/admin/users?tab=messages", "/admin/dataset",
                    "/admin/dataset?q=Pune&target=1&page=2", "/admin/models", "/admin/reports",
                    "/admin/reports/predictions.csv", "/admin/dataset/download?which=clean"]:
            self.assertEqual(self.c.get(url).status_code, 200, url)
        for kind in ["full", "dataset", "models", "activity"]:
            r = self.c.get(f"/admin/reports/{kind}.pdf")
            self.assertEqual(r.mimetype, "application/pdf", kind)
            self.assertTrue(r.data.startswith(b"%PDF"))

    def test_french(self):
        self.c.get("/lang/fr")
        self.assertIn("Passer le test", self.c.get("/").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
