import pytest
import numpy as np
import cv2
from backend.app.vision.reid.extractor import AppearanceFeatureExtractor
from backend.app.vision.fusion.topology import CameraTopologyGraph
from backend.app.vision.fusion.engine import MultiCameraFusionEngine, CameraTrackSummary

def test_reid_extractor_normalization_and_similarity():
    extractor = AppearanceFeatureExtractor(device="cuda")
    # Identical crops
    crop_a = np.full((128, 64, 3), 150, dtype=np.uint8)
    crop_b = np.full((128, 64, 3), 155, dtype=np.uint8)
    # Dissimilar crop
    crop_c = np.full((128, 64, 3), 10, dtype=np.uint8)

    embs = extractor.extract_features([crop_a, crop_b, crop_c])
    assert embs.shape == (3, 512)
    # Verify L2 normalization
    for i in range(3):
        norm = np.linalg.norm(embs[i])
        assert np.isclose(norm, 1.0, atol=1e-4)

    sim_similar = AppearanceFeatureExtractor.compute_similarity(embs[0], embs[1])
    sim_dissimilar = AppearanceFeatureExtractor.compute_similarity(embs[0], embs[2])

    assert sim_similar > 0.95
    assert sim_dissimilar < sim_similar

def test_camera_topology_spatio_temporal_gating():
    graph = CameraTopologyGraph()
    # Doorstep (cam1) -> Corridor (cam2): min 5s, max 30s
    graph.add_transition(
        from_camera_id="cam_doorstep",
        to_camera_id="cam_corridor",
        min_sec=5.0,
        max_sec=30.0,
        distance_m=15.0
    )

    # 1. Feasible transition at 12s
    ok, reason = graph.is_transition_feasible("cam_doorstep", "cam_corridor", exit_time_sec=10.0, entry_time_sec=22.0)
    assert ok is True
    assert "Valid transition" in reason

    # 2. Impossible transition: too fast (teleportation rejection)
    ok, reason = graph.is_transition_feasible("cam_doorstep", "cam_corridor", exit_time_sec=10.0, entry_time_sec=11.0)
    assert ok is False
    assert "teleportation" in reason

    # 3. Impossible transition: causality violation (entry before exit)
    ok, reason = graph.is_transition_feasible("cam_doorstep", "cam_corridor", exit_time_sec=20.0, entry_time_sec=10.0)
    assert ok is False
    assert "Causality violation" in reason

    # 4. Impossible transition: expired transit window
    ok, reason = graph.is_transition_feasible("cam_doorstep", "cam_corridor", exit_time_sec=10.0, entry_time_sec=55.0)
    assert ok is False
    assert "exceeded" in reason

def test_multi_camera_fusion_trajectory_linking():
    graph = CameraTopologyGraph()
    graph.add_transition("cam1", "cam2", min_sec=2.0, max_sec=20.0)
    graph.add_transition("cam2", "cam3", min_sec=2.0, max_sec=20.0)

    extractor = AppearanceFeatureExtractor(device="cuda")
    fusion_engine = MultiCameraFusionEngine(topology_graph=graph, feature_extractor=extractor, reid_similarity_threshold=0.75)

    # Shared person crop (Target carrier wearing grey coat)
    carrier_crop = np.full((128, 64, 3), 180, dtype=np.uint8)
    # Impostor crop in cam2 (different person wearing black)
    impostor_crop = np.full((128, 64, 3), 15, dtype=np.uint8)

    summaries = [
        CameraTrackSummary(
            camera_id="cam1",
            camera_name="Doorstep Cam",
            track_id=1,
            class_name="person",
            first_seen_sec=1.0,
            last_seen_sec=8.0,
            keyframe_crops=[carrier_crop],
            events=[{"event_type": "PERSON_PICKS_UP_OBJECT", "timestamp": 5.0}]
        ),
        # Impostor in cam2 (temporal fit, but visual mismatch)
        CameraTrackSummary(
            camera_id="cam2",
            camera_name="Corridor Cam",
            track_id=2,
            class_name="person",
            first_seen_sec=12.0,
            last_seen_sec=14.0,
            keyframe_crops=[impostor_crop],
            events=[]
        ),
        # Real carrier in cam2 (temporal fit + visual match)
        CameraTrackSummary(
            camera_id="cam2",
            camera_name="Corridor Cam",
            track_id=3,
            class_name="person",
            first_seen_sec=15.0,
            last_seen_sec=22.0,
            keyframe_crops=[carrier_crop],
            events=[]
        ),
        # Real carrier in cam3
        CameraTrackSummary(
            camera_id="cam3",
            camera_name="Exit Cam",
            track_id=4,
            class_name="person",
            first_seen_sec=27.0,
            last_seen_sec=35.0,
            keyframe_crops=[carrier_crop],
            events=[]
        )
    ]

    from backend.app.core.security_context import SecurityContext
    sec_ctx = SecurityContext(
        user_id="test-investigator-id",
        username="lead_investigator",
        role="INVESTIGATOR",
        ip_address="127.0.0.1"
    )

    result = fusion_engine.fuse_investigation_tracks(
        camera_summaries=summaries,
        carrier_query_camera_id="cam1",
        carrier_query_track_id=1,
        security_context=sec_ctx
    )

    assert result["status"] == "COMPLETED"
    assert result["linked_camera_count"] == 3
    # Trajectory should have followed cam1 -> cam2 (track 3) -> cam3 (track 4)
    trajectory = result["trajectory"]
    assert len(trajectory) == 3
    assert trajectory[0]["camera_id"] == "cam1"
    assert trajectory[1]["camera_id"] == "cam2"
    assert trajectory[1]["track_id"] == 3  # Correct carrier, rejected impostor!
    assert trajectory[2]["camera_id"] == "cam3"
    assert trajectory[2]["track_id"] == 4

    assert len(result["cross_camera_events"]) == 2
    assert result["cross_camera_events"][0]["event_type"] == "CARRIER_CROSS_CAMERA_MATCH"

def test_end_to_end_multi_camera_investigation_api():
    from fastapi.testclient import TestClient
    from backend.app.main import app
    from backend.app.database.session import get_db, Base, engine
    from backend.app.database.models import User, Camera, Investigation, GlobalTrajectory
    from backend.app.auth.security import create_access_token

    Base.metadata.create_all(bind=engine)
    db = next(get_db())

    # Login as admin via API
    client = TestClient(app)
    login_res = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "admin123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    user = db.query(User).filter(User.username == "admin").first()
    assert user is not None

    # Setup two cameras with video sources
    cam1 = Camera(
        name="Doorstep Cam Test",
        location="Floor 3 Doorstep",
        video_source_path="storage/videos/cctv_realistic_pickup_scenario.mp4",
        clock_offset_ms=0
    )
    cam2 = Camera(
        name="Corridor Cam Test",
        location="Floor 3 Corridor",
        video_source_path="storage/videos/cctv_people_counting.mp4",
        clock_offset_ms=5000  # 5 second calibrated offset
    )
    db.add(cam1)
    db.add(cam2)

    inv = Investigation(
        user_id=user.id,
        user_query="Track my laptop carried out of my office",
        target_object_type="laptop",
        status="QUEUED"
    )
    db.add(inv)
    db.commit()
    db.refresh(cam1)
    db.refresh(cam2)
    db.refresh(inv)

    client = TestClient(app)

    # Trigger multi-camera fusion endpoint
    res = client.post(
        f"/api/investigations/{inv.id}/process-multi-camera",
        headers=headers,
        json=[cam1.id, cam2.id]
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "COMPLETED"
    assert data["cameras_analyzed"] == 2
    assert "trajectory" in data

    # Verify trajectory GET endpoint
    traj_res = client.get(f"/api/investigations/{inv.id}/trajectory", headers=headers)
    assert traj_res.status_code == 200
    traj_data = traj_res.json()
    assert "trajectory" in traj_data
    assert "cross_camera_events" in traj_data

    # Verify GlobalTrajectory database record exists
    gt = db.query(GlobalTrajectory).filter(GlobalTrajectory.investigation_id == inv.id).first()
    assert gt is not None

    # Cleanup test cameras
    cam1.is_active = False
    cam2.is_active = False
    db.commit()

    db.close()

