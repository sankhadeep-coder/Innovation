import pytest
import numpy as np
import cv2
from backend.app.vision.detection.yolo_detector import YOLODetector, OBJECT_SYNONYMS
from backend.app.vision.reid.extractor import AppearanceFeatureExtractor
from backend.app.vision.fusion.topology import CameraTopologyGraph
from backend.app.vision.fusion.engine import MultiCameraFusionEngine, CameraTrackSummary

def test_generalized_target_synonym_resolution():
    detector = YOLODetector(model_path="yolo11n.pt", conf_threshold=0.35, device="cuda")
    
    # Test arbitrary targets map correctly to detector target classes
    targets_to_test = [
        ("bicycle", "bicycle"),
        ("bike", "bicycle"),
        ("motorcycle", "motorcycle"),
        ("scooter", "motorcycle"),
        ("phone", "cell phone"),
        ("laptop", "laptop"),
        ("backpack", "backpack"),
        ("suitcase", "suitcase"),
        ("sports equipment", "skateboard")
    ]
    for user_term, expected_coco in targets_to_test:
        classes = detector.get_coco_classes_for_target(user_term)
        assert expected_coco in classes, f"Target '{user_term}' must resolve to '{expected_coco}', got {classes}"
        assert "person" in classes, "Always include 'person' for carrier interaction detection"

def test_reference_image_similarity_ranking():
    extractor = AppearanceFeatureExtractor(device="cuda")
    
    # User uploads reference photo of a blue sports bicycle
    ref_bike = np.zeros((128, 128, 3), dtype=np.uint8)
    ref_bike[30:90, 20:108] = (220, 100, 20)  # Distinctive blue frame
    
    # CCTV Candidate 1: Same blue bicycle in Camera A
    cctv_cand_match = np.zeros((128, 128, 3), dtype=np.uint8)
    cctv_cand_match[32:88, 22:106] = (215, 95, 25)
    
    # CCTV Candidate 2: Red bicycle
    cctv_cand_other_bike = np.zeros((128, 128, 3), dtype=np.uint8)
    cctv_cand_other_bike[30:90, 20:108] = (10, 10, 220)
    
    # CCTV Candidate 3: Pedestrian in black
    cctv_cand_person = np.full((128, 64, 3), (20, 20, 20), dtype=np.uint8)
    
    scores = extractor.match_reference_image(
        reference_crop=ref_bike,
        candidate_crops=[cctv_cand_match, cctv_cand_other_bike, cctv_cand_person]
    )
    assert len(scores) == 3
    # Matching bicycle must have highest similarity score
    assert scores[0] > scores[1], f"Matched bike ({scores[0]:.3f}) must beat red bike ({scores[1]:.3f})"
    assert scores[1] > scores[2], f"Red bike ({scores[1]:.3f}) must beat person ({scores[2]:.3f})"
    assert scores[0] >= 0.85

def test_multi_signal_ranking_resolves_visual_twins():
    """
    Scenario: Two identical black bicycles (visual twins) are present in the facility.
    Bicycle 1 left Bike Rack (Cam 1) at t=10s.
    In Corridor (Cam 2), two candidate black bicycles appear:
      - Candidate A appears at t=18s (within transit window [5s, 30s])
      - Candidate B appears at t=11s (physically impossible teleportation: min transit is 5s)
    Multi-signal ranking must select Candidate A and reject Candidate B despite identical appearance.
    """
    graph = CameraTopologyGraph()
    graph.add_transition("cam1_rack", "cam2_corridor", min_sec=5.0, max_sec=30.0, distance_m=20.0)
    
    extractor = AppearanceFeatureExtractor(device="cuda")
    fusion = MultiCameraFusionEngine(topology_graph=graph, feature_extractor=extractor, reid_similarity_threshold=0.65)
    
    black_bike_crop = np.zeros((128, 128, 3), dtype=np.uint8)
    black_bike_crop[40:90, 20:108] = (30, 30, 30)
    
    summaries = [
        CameraTrackSummary(
            camera_id="cam1_rack",
            camera_name="Bike Rack Cam",
            track_id=1,
            class_name="bicycle",
            first_seen_sec=1.0,
            last_seen_sec=10.0,
            keyframe_crops=[black_bike_crop],
            events=[]
        ),
        # Candidate B: Appears at t=11s (only 1s transit, physically rejected by topology)
        CameraTrackSummary(
            camera_id="cam2_corridor",
            camera_name="Corridor Cam",
            track_id=10,
            class_name="bicycle",
            first_seen_sec=11.0,
            last_seen_sec=13.0,
            keyframe_crops=[black_bike_crop],
            events=[]
        ),
        # Candidate A: Appears at t=18s (8s transit, feasible)
        CameraTrackSummary(
            camera_id="cam2_corridor",
            camera_name="Corridor Cam",
            track_id=20,
            class_name="bicycle",
            first_seen_sec=18.0,
            last_seen_sec=25.0,
            keyframe_crops=[black_bike_crop],
            events=[]
        )
    ]
    
    from backend.app.core.security_context import SecurityContext
    sec_ctx = SecurityContext(
        user_id="test-user-id",
        username="investigator_test",
        role="INVESTIGATOR",
        ip_address="127.0.0.1"
    )
    
    result = fusion.fuse_investigation_tracks(
        camera_summaries=summaries,
        carrier_query_camera_id="cam1_rack",
        carrier_query_track_id=1,
        security_context=sec_ctx
    )
    
    assert result["status"] == "COMPLETED"
    trajectory = result["trajectory"]
    # Should contain origin + Candidate A (Track 20), Candidate B (Track 10) must be rejected
    assert len(trajectory) == 2
    assert trajectory[0]["track_id"] == 1
    assert trajectory[1]["track_id"] == 20
    assert trajectory[1]["composite_score"] >= 0.70

def test_cross_camera_object_and_carrier_dual_tracking():
    """
    Scenario: Target object (Backpack) is picked up by a Carrier in Cam 1,
    and then seen in Cam 2. System must maintain both OBJECT_ID and CARRIER_ID.
    """
    graph = CameraTopologyGraph()
    graph.add_transition("cam1", "cam2", min_sec=3.0, max_sec=25.0)
    
    extractor = AppearanceFeatureExtractor(device="cuda")
    fusion = MultiCameraFusionEngine(topology_graph=graph, feature_extractor=extractor)
    
    backpack_crop = np.full((128, 64, 3), (40, 120, 40), dtype=np.uint8)
    
    summaries = [
        CameraTrackSummary(
            camera_id="cam1",
            camera_name="Lobby Cam",
            track_id=5,
            class_name="backpack",
            carrier_track_id=99,  # Person 99 is carrying the backpack
            first_seen_sec=2.0,
            last_seen_sec=10.0,
            keyframe_crops=[backpack_crop],
            events=[{"event_type": "PERSON_PICKS_UP_OBJECT", "timestamp": 6.0}]
        ),
        CameraTrackSummary(
            camera_id="cam2",
            camera_name="Exit Gate Cam",
            track_id=8,
            class_name="backpack",
            carrier_track_id=99,
            first_seen_sec=16.0,
            last_seen_sec=24.0,
            keyframe_crops=[backpack_crop],
            events=[]
        )
    ]
    
    from backend.app.core.security_context import SecurityContext
    sec_ctx = SecurityContext(
        user_id="test-user-id",
        username="investigator_test",
        role="INVESTIGATOR",
        ip_address="127.0.0.1"
    )

    result = fusion.fuse_investigation_tracks(
        camera_summaries=summaries,
        carrier_query_camera_id="cam1",
        carrier_query_track_id=5,
        security_context=sec_ctx
    )
    assert result["status"] == "COMPLETED"
    traj = result["trajectory"]
    assert len(traj) == 2
    assert traj[0]["object_id"] == "OBJ_BACKPACK_5"
    assert traj[0]["carrier_id"] == "CARRIER_99"
    assert traj[1]["object_id"] == "OBJ_BACKPACK_8"
    assert traj[1]["carrier_id"] == "CARRIER_99"
