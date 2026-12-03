import pytest
from pathlib import Path
from backend.app.database.session import SessionLocal, init_db
from backend.app.database.models import User, Camera, Investigation, Event, Evidence
from backend.app.vision.detection.yolo_detector import YOLODetector
from backend.app.vision.tracking.tracker import SingleCameraTracker
from backend.app.vision.interactions.heuristic import RuleBasedInteractionDetector
from backend.app.investigations.engine import SingleCameraInvestigationEngine
from backend.app.vision.base import BoundingBox

@pytest.fixture(autouse=True)
def setup_db():
    init_db()

def test_yolo_detector_instantiation_and_classes():
    detector = YOLODetector()
    assert detector.model is not None
    classes = detector.get_coco_classes_for_target("parcel")
    assert "person" in classes
    assert any(c in classes for c in ["suitcase", "backpack", "handbag", "book"])

def test_single_camera_tracker_association():
    tracker = SingleCameraTracker(iou_threshold=0.2)
    # Frame 1: Detection at (100, 100, 50, 50)
    det1 = [BoundingBox(100, 100, 50, 50, 0.85, "parcel", 1)]
    tracks1 = tracker.update(det1, None, 1, 0.0)
    assert len(tracks1) == 1
    track_id = tracks1[0].track_id

    # Frame 2: Same object moved slightly to (104, 102, 50, 50)
    det2 = [BoundingBox(104, 102, 50, 50, 0.88, "parcel", 1)]
    tracks2 = tracker.update(det2, None, 2, 0.05)
    assert len(tracks2) == 1
    # Track ID must be preserved
    assert tracks2[0].track_id == track_id

def test_interaction_detector_approach_and_pickup():
    detector = RuleBasedInteractionDetector(proximity_threshold_px=150.0, pickup_iou_threshold=0.1, min_sustained_frames=2)
    
    # 1. Object first seen
    obj_box = BoundingBox(300, 300, 40, 40, 0.9, "parcel", 1)
    tracker = SingleCameraTracker()
    obj_tracks = tracker.update([obj_box], None, 1, 0.0)
    events1 = detector.detect_interactions(obj_tracks, [], 1, 0.0)
    assert any(e["event_type"] == "OBJECT_FIRST_SEEN" for e in events1)

    # 2. Person approaches
    person_box_approaching = BoundingBox(220, 290, 60, 120, 0.95, "person", 0)
    person_tracks = tracker.update([person_box_approaching], None, 10, 0.5)
    # Filter by class
    p_only = [t for t in person_tracks if t.class_name == "person"]
    events2 = detector.detect_interactions(obj_tracks, p_only, 10, 0.5)
    assert any(e["event_type"] == "PERSON_APPROACHES_OBJECT" for e in events2)

    # 3. Person picks up (overlapping bounding boxes)
    person_box_pickup = BoundingBox(295, 295, 60, 120, 0.95, "person", 0)
    p_pickup_tracks = tracker.update([person_box_pickup], None, 20, 1.0)
    p_only = [t for t in p_pickup_tracks if t.class_name == "person"]
    # Run sustained frames
    detector.detect_interactions(obj_tracks, p_only, 20, 1.0)
    events3 = detector.detect_interactions(obj_tracks, p_only, 21, 1.05)
    assert any(e["event_type"] == "PERSON_PICKS_UP_OBJECT" for e in events3)

def test_end_to_end_single_camera_investigation_pipeline():
    db = SessionLocal()
    # Create test user
    admin = db.query(User).filter(User.username == "admin").first()
    assert admin is not None

    # Link video to camera 1
    cam = db.query(Camera).filter(Camera.name == "Doorstep - Floor 3").first()
    if not cam:
        cam = Camera(name="Doorstep - Floor 3", location="Floor 3 Doorstep", clock_offset_ms=0)
        db.add(cam)
        db.commit()
        db.refresh(cam)
    test_video_path = str(Path("storage/videos/cctv_laptops_table.mp4").resolve())
    cam.video_source_path = test_video_path
    db.commit()

    # Create investigation
    inv = Investigation(
        user_id=admin.id,
        user_query="Locate my lost laptop left on the workspace table",
        target_object_type="laptop",
        target_description="Silver work laptop",
        last_known_location="Doorstep - Floor 3",
        status="QUEUED"
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)

    # Execute engine with verified SecurityContext
    from backend.app.core.security_context import SecurityContext
    sec_ctx = SecurityContext.from_user(admin, ip_address="127.0.0.1")
    engine = SingleCameraInvestigationEngine()
    result = engine.process_camera_video(
        db=db,
        investigation_id=inv.id,
        camera_id=cam.id,
        security_context=sec_ctx,
        frame_stride=3
    )
    assert result["status"] == "COMPLETED"
    assert result["frames_analyzed"] > 0

    # Verify audit log was recorded at service layer
    from backend.app.database.models import AuditLog
    audit = db.query(AuditLog).filter(
        AuditLog.investigation_id == inv.id,
        AuditLog.action == "EXECUTE_SINGLE_CAMERA_ANALYSIS"
    ).first()
    assert audit is not None
    assert audit.user_id == admin.id

    # Verify DB records created
    db.refresh(inv)
    assert inv.status == "COMPLETED"
    assert inv.completed_at is not None

    events = db.query(Event).filter(Event.investigation_id == inv.id).all()
    # Ensure events were logged
    assert len(events) >= 1

    # Verify keyframe evidence files exist on disk
    evidence_list = db.query(Evidence).filter(Evidence.investigation_id == inv.id).all()
    assert len(evidence_list) >= 1
    for ev in evidence_list:
        assert Path(ev.frame_path).exists()

    db.close()
