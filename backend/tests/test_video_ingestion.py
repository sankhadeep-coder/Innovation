import pytest
import numpy as np
import cv2
from pathlib import Path
from backend.app.video.source import VideoSource, VideoMetadata, VideoFrame
from backend.app.video.file_source import VideoFileSource
from backend.app.video.rtsp_source import RTSPSource
from backend.app.vision.detection.yolo_detector import YOLODetector
from backend.app.vision.tracking.tracker import SingleCameraTracker
from backend.app.vision.interactions.heuristic import RuleBasedInteractionDetector

def test_video_file_source_valid_mp4_metadata_and_iteration():
    """Validates real CCTV file opening, metadata extraction, and frame streaming."""
    vid_path = "storage/videos/cctv_realistic_pickup_scenario.mp4"
    source = VideoFileSource(file_path=vid_path, camera_id="CAM_CCTV_01", clock_offset_ms=500)
    meta = source.get_metadata()
    
    assert meta.width == 1280
    assert meta.height == 720
    assert abs(meta.fps - 30.0) < 0.1
    assert meta.total_frames == 90
    assert abs(meta.duration_sec - 3.0) < 0.1
    
    frames = list(source.read_frames(stride=10))
    # 90 frames / stride 10 = 9 sampled frames
    assert len(frames) == 9
    first_frame = frames[0]
    assert first_frame.frame_number == 10
    assert first_frame.source_id == "cctv_realistic_pickup_scenario.mp4"
    assert first_frame.camera_id == "CAM_CCTV_01"
    # Offset is 500ms (0.5s), raw time is 10/30 = 0.333s -> calibrated = 0.833s
    assert abs(first_frame.calibrated_timestamp_sec - (first_frame.timestamp_sec + 0.5)) < 1e-4
    assert first_frame.frame.shape == (720, 1280, 3)
    source.close()

def test_video_file_source_seeking():
    """Validates frame seeking capabilities."""
    vid_path = "storage/videos/cctv_laptops_table.mp4"
    source = VideoFileSource(file_path=vid_path, camera_id="CAM_SEEK")
    assert source.seek_frame(50) is True
    frames = list(source.read_frames(stride=1))
    assert len(frames) > 0
    # First frame read after seek to 50 should be >= 50
    assert frames[0].frame_number >= 50
    source.close()

def test_video_file_source_error_handling():
    """Validates exceptions for missing, empty, and invalid video files."""
    # 1. Nonexistent file
    missing = VideoFileSource(file_path="storage/videos/ghost_cctv.mp4", camera_id="CAM_ERR")
    with pytest.raises(FileNotFoundError):
        missing.open()
        
    # 2. Empty file (0 bytes)
    empty_path = Path("storage/videos/empty_zero_byte.mp4")
    empty_path.touch()
    try:
        empty_source = VideoFileSource(file_path=str(empty_path), camera_id="CAM_ERR")
        with pytest.raises(ValueError, match="0 bytes"):
            empty_source.open()
    finally:
        if empty_path.exists():
            empty_path.unlink()

def test_rtsp_source_interface_and_telemetry():
    """Validates that RTSPSource implements the VideoSource interface identically."""
    rtsp = RTSPSource(
        rtsp_url="rtsp://fake.test.cctv/stream1",
        camera_id="CAM_RTSP_01",
        max_reconnect_attempts=1,
        connection_timeout_sec=0.5
    )
    assert rtsp.camera_id == "CAM_RTSP_01"
    assert issubclass(RTSPSource, VideoSource)
    # Check stream health telemetry structure
    health = rtsp.get_stream_health()
    assert "is_connected" in health
    assert "dropped_frames" in health
    assert "drop_rate" in health
    assert health["is_connected"] is False

def test_real_cctv_end_to_end_pipeline_integration():
    """
    Connects real CCTV VideoFileSource directly into the full vision pipeline:
    VideoFileSource -> YOLO -> ByteTrack -> InteractionDetector -> Event Generation
    """
    vid_path = "storage/videos/cctv_realistic_pickup_scenario.mp4"
    source = VideoFileSource(file_path=vid_path, camera_id="CAM_GATE")
    
    detector = YOLODetector(model_path="yolo11n.pt", device="cuda")
    tracker = SingleCameraTracker()
    interaction_detector = RuleBasedInteractionDetector()
    target_classes = detector.get_coco_classes_for_target("laptop")
    
    events_found = []
    frames_processed = 0
    
    for vframe in source.read_frames(stride=2):
        frames_processed += 1
        boxes = detector.detect(vframe.frame, target_classes=target_classes)
        tracks = tracker.update(boxes, vframe.frame, vframe.frame_number, vframe.calibrated_timestamp_sec)
        objs = [t for t in tracks if t.class_name != "person"]
        persons = [t for t in tracks if t.class_name == "person"]
        evts = interaction_detector.detect_interactions(objs, persons, vframe.frame_number, vframe.calibrated_timestamp_sec)
        events_found.extend(evts)
        
    assert frames_processed == 45
    assert len(events_found) > 0
    event_types = [e["event_type"] for e in events_found]
    assert "OBJECT_FIRST_SEEN" in event_types
    source.close()
