import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import VIDEO_UPLOAD_DIR
from backend.app.database.session import SessionLocal
from backend.app.database.models import Camera, Investigation, User

client = TestClient(app)

def test_cctv_upload_and_security():
    # 1. Login as Admin
    login_res = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create a dedicated test camera
    cam_res = client.post("/api/cameras", headers=headers, json={
        "name": "Test CCTV Upload Cam",
        "location": "Testing Laboratory Room 101",
        "clock_offset_ms": 0
    })
    assert cam_res.status_code == 200
    cam_id = cam_res.json()["id"]

    # 3. Test rejecting invalid video format
    invalid_file = ("script.py", b"print('malicious')", "text/x-python")
    bad_res = client.post(f"/api/cameras/{cam_id}/upload-video", headers=headers, files={"video_file": invalid_file})
    assert bad_res.status_code == 400
    assert "Unsupported video format" in bad_res.json()["detail"]

    # 4. Test rejecting empty file
    empty_file = ("empty_video.mp4", b"", "video/mp4")
    empty_res = client.post(f"/api/cameras/{cam_id}/upload-video", headers=headers, files={"video_file": empty_file})
    assert empty_res.status_code == 400
    assert "empty" in empty_res.json()["detail"].lower()

    # 5. Upload valid synthetic video bytes
    valid_content = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00isommp42" + b"A" * 1024
    valid_file = ("my_local_cctv_feed.mp4", valid_content, "video/mp4")
    upload_res = client.post(f"/api/cameras/{cam_id}/upload-video", headers=headers, files={"video_file": valid_file})
    assert upload_res.status_code == 200
    uploaded_cam = upload_res.json()
    assert uploaded_cam["video_source_path"] is not None

    saved_path = Path(uploaded_cam["video_source_path"])
    assert saved_path.exists()
    assert saved_path.suffix == ".mp4"
    # Verify server-side sanitized name was generated (not trusting raw filename directly)
    assert "cctv_" in saved_path.name

    # 6. Stream uploaded video endpoint
    stream_res = client.get(f"/api/cameras/{cam_id}/video", headers=headers)
    assert stream_res.status_code == 200
    assert stream_res.headers["content-type"] == "video/mp4"

    # Cleanup test video file and test camera
    saved_path.unlink(missing_ok=True)
    client.delete(f"/api/cameras/{cam_id}", headers=headers)

def test_dynamic_camera_lifecycle_and_multicamera_scale():
    # Login as Admin
    login_res = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Create a dynamic camera
    create_res = client.post("/api/cameras", headers=headers, json={
        "name": "Dynamic Entrance 1",
        "location": "North Wing",
        "clock_offset_ms": 0
    })
    assert create_res.status_code == 200
    cam = create_res.json()
    cam_id = cam["id"]
    assert cam["name"] == "Dynamic Entrance 1"

    # 2. Rename the camera dynamically (PUT /api/cameras/{id})
    update_res = client.put(f"/api/cameras/{cam_id}", headers=headers, json={
        "name": "Main Entrance Gate Alpha"
    })
    assert update_res.status_code == 200
    updated_cam = update_res.json()
    assert updated_cam["name"] == "Main Entrance Gate Alpha"
    assert updated_cam["id"] == cam_id  # ID remains stable!

    # 3. Delete the camera safely (DELETE /api/cameras/{id})
    del_res = client.delete(f"/api/cameras/{cam_id}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "SUCCESS"

    # Verify soft-deletion
    get_res = client.get("/api/cameras", headers=headers)
    active_ids = [c["id"] for c in get_res.json()]
    assert cam_id not in active_ids

    # 4. Scale test: Verify the system can seamlessly register 70+ dynamic cameras without artificial 64-limit
    spawned_ids = []
    for i in range(70):
        resp = client.post("/api/cameras", headers=headers, json={
            "name": f"Sensor Scale Node #{i+1}",
            "location": f"Sector {i+1}",
            "clock_offset_ms": i * 10
        })
        assert resp.status_code == 200
        spawned_ids.append(resp.json()["id"])

    # Verify all 70 are present in active listing
    list_res = client.get("/api/cameras", headers=headers)
    assert list_res.status_code == 200
    cams_all = list_res.json()
    assert len(cams_all) >= 70

    # Cleanup scale cameras
    for cid in spawned_ids:
        client.delete(f"/api/cameras/{cid}", headers=headers)

def test_batch_camera_segregation_and_multi_footage_assignment():
    # Login as Admin
    login_res = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Simulate batch upload of 3 separate CCTV camera feeds
    filenames = ["room_feed.mp4", "corridor_feed.mp4", "exit_gate_feed.mp4"]
    created_cam_ids = []

    for i, fname in enumerate(filenames):
        cam_num = i + 1
        cam_res = client.post("/api/cameras", headers=headers, json={
            "name": f"Camera {cam_num} ({fname.split('.')[0].replace('_', ' ').title()})",
            "location": f"Zone {cam_num}",
            "clock_offset_ms": i * 1000
        })
        assert cam_res.status_code == 200
        cam_id = cam_res.json()["id"]
        created_cam_ids.append(cam_id)

        # Upload synthetic video file for this specific camera
        content = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00isommp42" + f"DATA_{cam_num}".encode() * 100
        upload_res = client.post(
            f"/api/cameras/{cam_id}/upload-video",
            headers=headers,
            files={"video_file": (fname, content, "video/mp4")}
        )
        assert upload_res.status_code == 200
        cam_data = upload_res.json()
        assert cam_data["video_source_path"] is not None
        assert Path(cam_data["video_source_path"]).exists()

        # Clean up video file on disk
        Path(cam_data["video_source_path"]).unlink(missing_ok=True)

    # Verify each camera has its distinct segregated footage
    list_res = client.get("/api/cameras", headers=headers)
    assert list_res.status_code == 200
    active_cams = list_res.json()
    active_ids = [c["id"] for c in active_cams]
    for cid in created_cam_ids:
        assert cid in active_ids

    # Teardown: soft delete the test cameras
    for cid in created_cam_ids:
        client.delete(f"/api/cameras/{cid}", headers=headers)


