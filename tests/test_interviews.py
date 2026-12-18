from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_create_candidate_and_interview_flow():
    candidate = client.post("/api/v1/candidates", json={"name": "  Sam  ", "target_role": "Python Developer"})
    assert candidate.status_code == 200
    data = candidate.json()
    assert data["name"] == "Sam"
    assert data["target_role"] == "Python Developer"
