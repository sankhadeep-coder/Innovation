import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database.session import SessionLocal, init_db
from backend.app.database.models import User, Camera, AuditLog

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    init_db()

def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"

def test_auth_flow():
    # Login as admin
    login_res = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "admin123"},
    )
    assert login_res.status_code == 200
    token_data = login_res.json()
    assert "access_token" in token_data
    assert token_data["role"] == "ADMIN"

    # Access protected route /api/auth/me
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "admin"

def test_camera_management_and_clock_calibration():
    # Login as admin
    login_res = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "admin123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Register new camera
    cam_data = {
        "name": "Courtyard Gate",
        "location": "Main Entrance Walkway",
        "coverage_description": "Perimeter camera pointing at main gate",
        "timezone": "UTC",
        "clock_offset_ms": 350
    }
    create_res = client.post("/api/cameras", json=cam_data, headers=headers)
    assert create_res.status_code == 200
    camera = create_res.json()
    assert camera["name"] == "Courtyard Gate"
    assert camera["clock_offset_ms"] == 350
    camera_id = camera["id"]

    # Calibrate clock offset to 420 ms
    calib_res = client.post(
        f"/api/cameras/{camera_id}/calibrate-clock",
        json={"clock_offset_ms": 420},
        headers=headers,
    )
    assert calib_res.status_code == 200
    assert calib_res.json()["clock_offset_ms"] == 420

    # Cleanup test camera
    client.delete(f"/api/cameras/{camera_id}", headers=headers)

def test_audit_logging_enforcement():
    # Login as investigator
    login_res = client.post(
        "/api/auth/login",
        data={"username": "investigator", "password": "investigator123"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # List cameras which triggers an audit log
    client.get("/api/cameras", headers=headers)

    # Check audit logs
    audit_res = client.get("/api/governance/audit-logs", headers=headers)
    assert audit_res.status_code == 200
    logs = audit_res.json()
    assert len(logs) > 0
    actions = [l["action"] for l in logs]
    assert "LIST_CAMERAS" in actions or "USER_LOGIN" in actions
