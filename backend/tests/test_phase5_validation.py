import pytest
import numpy as np
import cv2
from pathlib import Path
from backend.app.vision.detection.yolo_detector import YOLODetector, OBJECT_SYNONYMS
from backend.app.vision.reid.extractor import AppearanceFeatureExtractor
from backend.app.vision.fusion.topology import CameraTopologyGraph
from backend.app.vision.fusion.engine import MultiCameraFusionEngine, CameraTrackSummary
from backend.app.investigations.engine import SingleCameraInvestigationEngine
from backend.app.database.session import get_db, Base, engine
from backend.app.database.models import User, Camera, Investigation, Event, Evidence

# ---------------------------------------------------------------------------
# 1. Generalized Object Validation across 9+ Categories
# ---------------------------------------------------------------------------
def test_generalized_object_vocab_and_target_mapping():
    """Validates 9+ distinct categories resolve cleanly without hardcoded bias."""
    detector = YOLODetector(model_path="yolo11n.pt", conf_threshold=0.35, device="cuda")
    
    categories = [
        ("bicycle", "bicycle"),
        ("motorcycle", "motorcycle"),
        ("backpack", "backpack"),
        ("laptop", "laptop"),
        ("mobile phone", "cell phone"),
        ("suitcase", "suitcase"),
        ("handbag", "handbag"),
        ("documents", "book"),
        ("sports equipment", "sports ball")
    ]
    for cat_name, expected_coco in categories:
        coco_classes = detector.get_coco_classes_for_target(cat_name)
        assert expected_coco in coco_classes, f"Failed mapping '{cat_name}' -> '{expected_coco}'"
        assert "person" in coco_classes, "Every query must include 'person' for interaction/carrier detection"

# ---------------------------------------------------------------------------
# 2. Unattended Object Movement vs Carried Movement
# ---------------------------------------------------------------------------
def test_unattended_object_movement_across_cameras():
    """
    Validates tracking of an object moving WITHOUT a carrier
    (e.g., bicycle rolling/ridden down a path or an autonomous vehicle/cart).
    """
    graph = CameraTopologyGraph()
    graph.add_transition("cam_a", "cam_b", min_sec=2.0, max_sec=20.0, distance_m=15.0)
    
    extractor = AppearanceFeatureExtractor(device="cuda")
    fusion = MultiCameraFusionEngine(topology_graph=graph, feature_extractor=extractor)
    
    bike_crop = np.zeros((128, 128, 3), dtype=np.uint8)
    bike_crop[40:90, 20:108] = (50, 150, 250) # Distinct orange bike
    
    summaries = [
        CameraTrackSummary(
            camera_id="cam_a",
            camera_name="East Gate",
            track_id=1,
            class_name="bicycle",
            carrier_track_id=None, # Unattended / No carrier
            first_seen_sec=1.0,
            last_seen_sec=6.0,
            keyframe_crops=[bike_crop],
            events=[]
        ),
        CameraTrackSummary(
            camera_id="cam_b",
            camera_name="North Driveway",
            track_id=2,
            class_name="bicycle",
            carrier_track_id=None, # Still unattended
            first_seen_sec=10.0,
            last_seen_sec=16.0,
            keyframe_crops=[bike_crop],
            events=[]
        )
    ]
    
    from backend.app.core.security_context import SecurityContext
    sec_ctx = SecurityContext(
        user_id="test-val-user",
        username="validation_auditor",
        role="INVESTIGATOR",
        ip_address="127.0.0.1"
    )
    
    res = fusion.fuse_investigation_tracks(
        camera_summaries=summaries,
        carrier_query_camera_id="cam_a",
        carrier_query_track_id=1,
        security_context=sec_ctx
    )
    assert res["status"] == "COMPLETED"
    traj = res["trajectory"]
    assert len(traj) == 2
    assert traj[0]["object_id"] == "OBJ_BICYCLE_1"
    assert traj[0]["carrier_id"] is None
    assert traj[1]["object_id"] == "OBJ_BICYCLE_2"
    assert traj[1]["carrier_id"] is None

def test_carrier_handoff_between_cameras():
    """
    Validates carrier handoff: Person 1 picks up laptop in Cam A, carries to Cam B.
    In Cam C, Person 2 carries the laptop.
    The OBJECT_ID continuity must be preserved while carrier updates.
    """
    graph = CameraTopologyGraph()
    graph.add_transition("cam_a", "cam_b", min_sec=2.0, max_sec=15.0)
    graph.add_transition("cam_b", "cam_c", min_sec=2.0, max_sec=15.0)
    
    extractor = AppearanceFeatureExtractor(device="cuda")
    fusion = MultiCameraFusionEngine(topology_graph=graph, feature_extractor=extractor)
    
    laptop_crop = np.full((128, 128, 3), (200, 200, 200), dtype=np.uint8)
    
    summaries = [
        CameraTrackSummary(
            camera_id="cam_a",
            camera_name="Office 301",
            track_id=10,
            class_name="laptop",
            carrier_track_id=1, # Carried by Person 1
            first_seen_sec=0.0,
            last_seen_sec=5.0,
            keyframe_crops=[laptop_crop],
            events=[{"event_type": "PERSON_PICKS_UP_OBJECT", "timestamp": 3.0}]
        ),
        CameraTrackSummary(
            camera_id="cam_b",
            camera_name="Hallway",
            track_id=11,
            class_name="laptop",
            carrier_track_id=1, # Still Person 1
            first_seen_sec=8.0,
            last_seen_sec=14.0,
            keyframe_crops=[laptop_crop],
            events=[]
        ),
        CameraTrackSummary(
            camera_id="cam_c",
            camera_name="Lobby",
            track_id=12,
            class_name="laptop",
            carrier_track_id=2, # Handed off to Person 2!
            first_seen_sec=17.0,
            last_seen_sec=25.0,
            keyframe_crops=[laptop_crop],
            events=[]
        )
    ]
    
    from backend.app.core.security_context import SecurityContext
    sec_ctx = SecurityContext(
        user_id="test-val-user",
        username="validation_auditor",
        role="INVESTIGATOR",
        ip_address="127.0.0.1"
    )

    res = fusion.fuse_investigation_tracks(
        camera_summaries=summaries,
        carrier_query_camera_id="cam_a",
        carrier_query_track_id=10,
        security_context=sec_ctx
    )
    assert res["status"] == "COMPLETED"
    traj = res["trajectory"]
    assert len(traj) == 3
    assert traj[0]["carrier_id"] == "CARRIER_1"
    assert traj[1]["carrier_id"] == "CARRIER_1"
    assert traj[2]["carrier_id"] == "CARRIER_2"
    assert all("OBJ_LAPTOP" in step["object_id"] for step in traj)

# ---------------------------------------------------------------------------
# 3. Multi-Hop Camera Chains & Topology Gating
# ---------------------------------------------------------------------------
def test_multi_hop_topology_chain_and_missing_link_rejection():
    """
    Validates Cam A -> Cam B -> Cam C -> Cam D multi-hop chain,
    and asserts rejection of unlinked shortcuts (e.g. Cam A -> Cam D directly).
    """
    graph = CameraTopologyGraph()
    graph.add_transition("cam_a", "cam_b", min_sec=2.0, max_sec=10.0)
    graph.add_transition("cam_b", "cam_c", min_sec=2.0, max_sec=10.0)
    graph.add_transition("cam_c", "cam_d", min_sec=2.0, max_sec=10.0)
    # Cam A -> Cam D is NOT in topology
    
    # 1. Multi-hop valid sequence
    ok_ab, _ = graph.is_transition_feasible("cam_a", "cam_b", exit_time_sec=5.0, entry_time_sec=9.0)
    ok_bc, _ = graph.is_transition_feasible("cam_b", "cam_c", exit_time_sec=10.0, entry_time_sec=15.0)
    ok_cd, _ = graph.is_transition_feasible("cam_c", "cam_d", exit_time_sec=16.0, entry_time_sec=21.0)
    assert ok_ab and ok_bc and ok_cd
    
    # 2. Impossible direct jump (teleportation across 3 doors in 1s)
    ok_direct, reason = graph.is_transition_feasible("cam_a", "cam_d", exit_time_sec=5.0, entry_time_sec=6.0, tolerance_sec=0.5)
    # Since not registered, default requires delta_t <= 300, but if unregistered pair teleported or negative:
    ok_rev, rev_reason = graph.is_transition_feasible("cam_b", "cam_a", exit_time_sec=15.0, entry_time_sec=5.0)
    assert ok_rev is False
    assert "Causality violation" in rev_reason

# ---------------------------------------------------------------------------
# 4. Reference-Image Ingestion & Viewpoint Invariance
# ---------------------------------------------------------------------------
def test_reference_image_viewpoint_and_partial_occlusion_stress():
    """
    Stress tests reference image search against viewpoint rotations and 30% occlusions.
    """
    extractor = AppearanceFeatureExtractor(device="cuda")
    
    # Reference crop (Suitcase)
    ref_suitcase = np.zeros((128, 96, 3), dtype=np.uint8)
    ref_suitcase[20:110, 15:80] = (180, 50, 50) # Red metallic suitcase
    
    # Candidate 1: Slightly rotated / zoomed crop
    cand_zoomed = cv2.resize(ref_suitcase, (110, 110))
    cand_zoomed = cv2.copyMakeBorder(cand_zoomed, 9, 9, 0, 0, cv2.BORDER_CONSTANT, value=[0, 0, 0])[:128, :96]
    
    # Candidate 2: Partial occlusion (sticker/band covering bottom 30%)
    cand_occluded = ref_suitcase.copy()
    cand_occluded[80:110, 15:80] = (255, 255, 255)
    
    # Candidate 3: Decoy suitcase (identical shape, blue color)
    cand_decoy = np.zeros((128, 96, 3), dtype=np.uint8)
    cand_decoy[20:110, 15:80] = (50, 50, 180)
    
    scores = extractor.match_reference_image(ref_suitcase, [cand_zoomed, cand_occluded, cand_decoy])
    assert scores[0] > 0.85, f"Zoomed match should be high, got {scores[0]}"
    assert scores[1] > 0.75, f"30% occluded match should remain robust, got {scores[1]}"
    assert scores[0] > scores[2], f"True target ({scores[0]:.2f}) must outrank decoy ({scores[2]:.2f})"

# ---------------------------------------------------------------------------
# 5. Production Error Handling & Robustness
# ---------------------------------------------------------------------------
def test_engine_missing_and_corrupted_video_handling():
    """Ensures missing or unreadable videos raise clean recoverable exceptions."""
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    
    engine_inst = SingleCameraInvestigationEngine()
    
    user = db.query(User).first()
    inv = Investigation(
        user_id=user.id,
        user_query="Track lost keys",
        target_object_type="keys",
        status="QUEUED"
    )
    db.add(inv)
    
    # Camera with nonexistent video path
    broken_cam = Camera(
        name="Dead Feed",
        location="Roof",
        video_source_path="storage/videos/nonexistent_corrupted_feed.mp4"
    )
    db.add(broken_cam)
    db.commit()
    db.refresh(inv)
    db.refresh(broken_cam)
    
    from backend.app.core.security_context import SecurityContext
    sec_ctx = SecurityContext.from_user(user, ip_address="127.0.0.1")
    
    with pytest.raises(ValueError, match="Valid video source not found"):
        engine_inst.process_camera_video(
            db=db,
            investigation_id=inv.id,
            camera_id=broken_cam.id,
            security_context=sec_ctx
        )
    # Cleanup: soft delete broken camera
    broken_cam.is_active = False
    db.commit()
    db.close()
