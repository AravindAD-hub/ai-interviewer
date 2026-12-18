from fastapi.testclient import TestClient
from uuid import uuid4
from app.main import app


client = TestClient(app)


def test_signup_rejects_duplicate_email():
    email = f"duplicate-{uuid4().hex}@example.com"
    first = client.post(
        "/api/v1/auth/signup",
        json={"name": "Account One", "email": email, "password": "Password123"},
    )
    assert first.status_code == 200
    duplicate = client.post(
        "/api/v1/auth/signup",
        json={"name": "Account Two", "email": email, "password": "Password456"},
    )
    assert duplicate.status_code == 409


def test_login_requires_correct_password():
    client.post(
        "/api/v1/auth/signup",
        json={"name": "Login Test", "email": "login-test@example.com", "password": "Correct123"},
    )
    wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "login-test@example.com", "password": "Incorrect123"},
    )
    assert wrong.status_code == 401
    correct = client.post(
        "/api/v1/auth/login",
        json={"email": "login-test@example.com", "password": "Correct123"},
    )
    assert correct.status_code == 200
    assert correct.json()["account"]["email"] == "login-test@example.com"


def test_demo_creates_interview_context():
    response = client.post("/api/v1/auth/demo")
    assert response.status_code == 200
    data = response.json()
    assert data["account"]["name"] == "Demo Candidate"
    assert data["candidate_id"].startswith("candidate_")
    assert data["resume_id"].startswith("resume_")
