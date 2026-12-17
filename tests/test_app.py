import unittest
from app import create_app
from models import db

class SkillSetAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_login_page_loads(self):
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"SkillSet AI", res.data)

    def test_register_and_dashboard_redirect(self):
        res = self.client.post(
            "/register",
            data={
                "full_name": "Pradeep Pal",
                "username": "pradeep_test",
                "email": "pradeep@example.com",
                "password": "password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Career Readiness", res.data)

if __name__ == "__main__":
    unittest.main()
