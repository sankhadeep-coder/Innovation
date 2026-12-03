import cv2
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.app.core.config import KEYFRAMES_DIR
from backend.app.database.models import Investigation, Camera, Detection, Track, Event, Evidence
from backend.app.core.security_context import SecurityContext, SecurityContextError, UnauthorizedOperationError
from backend.app.vision.detection.yolo_detector import YOLODetector
from backend.app.vision.tracking.tracker import SingleCameraTracker
from backend.app.vision.interactions.heuristic import RuleBasedInteractionDetector
from backend.app.vision.visualization.annotator import FrameAnnotator
from backend.app.governance.audit import log_audit_event

class SingleCameraInvestigationEngine:
    def __init__(self, detector: Optional[YOLODetector] = None):
        self.detector = detector or YOLODetector()
        self.tracker = SingleCameraTracker()
        self.interaction_detector = RuleBasedInteractionDetector()

    def process_camera_video(
        self,
        db: Session,
        investigation_id: str,
        camera_id: str,
        security_context: SecurityContext,
        frame_stride: int = 2,  # Process every Nth frame for fast CCTV scanning
    ) -> Dict[str, Any]:
        """
        Processes camera video for an active investigation.
        MANDATES a verified SecurityContext regardless of whether invoked via FastAPI or directly in scripts.
        """
        if not security_context or not isinstance(security_context, SecurityContext):
            raise SecurityContextError(
                "Audit-Bypass Rejected: process_camera_video requires an explicit, verified SecurityContext."
            )

        # Enforce role authorization
        security_context.validate_roles(["ADMIN", "INVESTIGATOR"])

        inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
        if not inv:
            raise ValueError(f"Investigation {investigation_id} not found")

        # Initial audit log of raw CCTV access attempt
        log_audit_event(
            db=db,
            user_id=security_context.user_id,
            investigation_id=inv.id,
            action="ACCESS_RAW_CCTV_STREAM",
            resource_accessed=f"camera:{camera_id}:stream",
            details=f"User '{security_context.username}' ({security_context.role}) initiated single-camera video scan.",
        )

        camera = db.query(Camera).filter(Camera.id == camera_id).first()
        if not camera or not camera.video_source_path or not Path(camera.video_source_path).exists():
            raise ValueError(f"Valid video source not found for camera {camera_id}")

        inv.status = "ANALYZING_CAMERA"
        db.commit()

        from backend.app.video.file_source import VideoFileSource

        video_source = VideoFileSource(
            file_path=camera.video_source_path,
            camera_id=camera.id,
            clock_offset_ms=camera.clock_offset_ms
        )
        meta = video_source.get_metadata()
        duration_sec = meta.duration_sec
        fps = meta.fps

        target_classes = self.detector.get_coco_classes_for_target(inv.target_object_type)
        frame_idx = 0
        detected_events_count = 0

        for vframe in video_source.read_frames(stride=frame_stride):
            frame_idx = vframe.frame_number
            timestamp_sec = vframe.calibrated_timestamp_sec
            frame = vframe.frame

            # 1. Run real YOLO detection
            boxes = self.detector.detect(frame, target_classes=target_classes)

            # 2. Track objects and persons
            tracked_all = self.tracker.update(boxes, frame, frame_idx, timestamp_sec)

            tracked_objects = [t for t in tracked_all if t.class_name != "person"]
            tracked_persons = [t for t in tracked_all if t.class_name == "person"]

            # Save detections to DB for significant detections
            for b in boxes:
                matched_track = next((t for t in tracked_all if t.class_name == b.class_name and t.bbox.iou(b) >= 0.7), None)
                obj_id = f"{matched_track.class_name}_{matched_track.track_id:02d}" if matched_track else None
                det_record = Detection(
                    investigation_id=inv.id,
                    camera_id=camera.id,
                    frame_number=frame_idx,
                    timestamp=timestamp_sec,
                    object_type=b.class_name,
                    object_id=obj_id,
                    bbox_x=b.x,
                    bbox_y=b.y,
                    bbox_w=b.w,
                    bbox_h=b.h,
                    confidence=b.confidence,
                )
                db.add(det_record)

            # 3. Detect interactions & events
            events = self.interaction_detector.detect_interactions(
                tracked_objects=tracked_objects,
                tracked_persons=tracked_persons,
                frame_num=frame_idx,
                timestamp=timestamp_sec,
                target_class_name=inv.target_object_type
            )

            # 4. For each event, save annotated evidence keyframe & DB record
            for evt in events:
                detected_events_count += 1
                keyframe_filename = f"evid_{inv.id}_{camera.id}_f{frame_idx}_{evt['event_type']}.jpg"
                keyframe_path = str(KEYFRAMES_DIR / keyframe_filename)

                # Annotate keyframe with explicit target asset highlighting
                annotated = FrameAnnotator.draw_tracks(
                    frame=frame,
                    tracks=tracked_all,
                    timestamp_sec=timestamp_sec,
                    camera_name=camera.name,
                    event_tag=evt["event_type"],
                    target_track_id=evt.get("object_id"),
                    target_class=inv.target_object_type
                )
                FrameAnnotator.save_annotated_frame(annotated, keyframe_path)

                # Store Evidence record
                evidence = Evidence(
                    investigation_id=inv.id,
                    camera_id=camera.id,
                    frame_path=keyframe_path,
                    frame_number=frame_idx,
                    timestamp=timestamp_sec,
                )
                db.add(evidence)
                db.flush()

                # Store Event record
                event_record = Event(
                    investigation_id=inv.id,
                    camera_id=camera.id,
                    event_type=evt["event_type"],
                    timestamp=timestamp_sec,
                    frame_number=frame_idx,
                    confidence=evt["confidence"],
                    confidence_band=evt["confidence_band"],
                    observed_details=evt["observed_details"],
                    inferred_details=evt["inferred_details"],
                    evidence_id=evidence.id,
                )
                db.add(event_record)
        video_source.close()

        # Update Investigation Status
        inv.status = "COMPLETED"
        inv.completed_at = datetime.utcnow()
        db.commit()

        log_audit_event(
            db=db,
            user_id=security_context.user_id,
            investigation_id=inv.id,
            action="EXECUTE_SINGLE_CAMERA_ANALYSIS",
            resource_accessed=f"camera:{camera.id}:video",
            details=f"User '{security_context.username}' analyzed {frame_idx} frames across {duration_sec:.1f}s. Extracted {detected_events_count} events.",
        )

        return {
            "status": "COMPLETED",
            "investigation_id": inv.id,
            "camera_id": camera.id,
            "frames_analyzed": frame_idx,
            "events_detected": detected_events_count,
            "duration_sec": duration_sec,
        }
