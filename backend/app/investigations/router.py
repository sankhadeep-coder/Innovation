from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.database.session import get_db
from backend.app.database.models import Investigation, Event, Evidence, Detection, Track, User, Camera
from backend.app.investigations.schemas import (
    InvestigationCreate,
    InvestigationUpdate,
    InvestigationQueueReorder,
    InvestigationResponse,
    EventResponse,
    FinalReportResponse,
)
from backend.app.auth.dependencies import get_current_user
from backend.app.governance.audit import log_audit_event

router = APIRouter(prefix="/investigations", tags=["investigations"])

@router.post("", response_model=InvestigationResponse)
def create_investigation(
    inv_in: InvestigationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    """
    Initiate an investigation.
    Requires authorization: Resident can initiate for their lost item;
    Admin/Investigator can initiate on behalf of a resident.
    """
    # Newly created investigation becomes priority #1 in queue
    db.query(Investigation).update({Investigation.queue_order: Investigation.queue_order + 1})
    db.flush()
    next_order = 0

    investigation = Investigation(
        user_id=current_user.id,
        user_query=inv_in.user_query,
        target_object_type=inv_in.target_object_type,
        target_description=inv_in.target_description,
        target_category=inv_in.target_category,
        target_color=inv_in.target_color,
        target_size=inv_in.target_size,
        reference_image_b64=inv_in.reference_image_b64,
        last_known_location=inv_in.last_known_location,
        last_known_time=inv_in.last_known_time,
        priority=inv_in.priority or "NORMAL",
        queue_order=next_order,
        status="QUEUED",
    )
    db.add(investigation)
    db.commit()
    db.refresh(investigation)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=investigation.id,
        action="START_INVESTIGATION",
        resource_accessed=f"investigation:{investigation.id}",
        details=f"Created investigation for object: {inv_in.target_object_type}, query: '{inv_in.user_query}'",
        request=request,
    )

    return investigation

@router.post("/{inv_id}/process-camera/{camera_id}")
def process_investigation_camera(
    inv_id: str,
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    from backend.app.investigations.engine import SingleCameraInvestigationEngine
    
    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    if current_user.role == "RESIDENT" and inv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    engine = SingleCameraInvestigationEngine()
    from backend.app.core.security_context import SecurityContext
    client_ip = request.client.host if (request and request.client) else None
    sec_ctx = SecurityContext.from_user(current_user, ip_address=client_ip)
    result = engine.process_camera_video(
        db=db,
        investigation_id=inv_id,
        camera_id=camera_id,
        security_context=sec_ctx
    )
    return result

@router.post("/{inv_id}/process-multi-camera")
def process_multi_camera_investigation(
    inv_id: str,
    camera_ids: Optional[List[str]] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    """
    Executes multi-camera investigation:
    Processes footage across selected cameras (or all registered cameras),
    calibrates timestamps, associates carrier/target tracks via Re-ID + spatio-temporal graph,
    and returns synthesized cross-camera trajectory.
    """
    import cv2
    import json
    from backend.app.investigations.engine import SingleCameraInvestigationEngine
    from backend.app.vision.fusion.engine import MultiCameraFusionEngine, CameraTrackSummary
    from backend.app.vision.fusion.topology import CameraTopologyGraph
    from backend.app.database.models import GlobalTrajectory

    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    if current_user.role == "RESIDENT" and inv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Fetch target cameras
    if camera_ids and len(camera_ids) > 0:
        cams = db.query(Camera).filter(Camera.id.in_(camera_ids), Camera.is_active == True).all()
    else:
        cams = db.query(Camera).filter(Camera.is_active == True).all()

    if not cams:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active cameras available for analysis")

    single_engine = SingleCameraInvestigationEngine()
    per_camera_results = []
    camera_summaries: List[CameraTrackSummary] = []
    origin_carrier_info = None

    from backend.app.core.security_context import SecurityContext
    client_ip = request.client.host if (request and request.client) else None
    sec_ctx = SecurityContext.from_user(current_user, ip_address=client_ip)

    for cam in cams:
        if not cam.video_source_path:
            continue
        res = single_engine.process_camera_video(
            db=db,
            investigation_id=inv.id,
            camera_id=cam.id,
            security_context=sec_ctx
        )
        per_camera_results.append(res)

        # Build track summaries for fusion
        cap = cv2.VideoCapture(cam.video_source_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        clock_offset_sec = cam.clock_offset_ms / 1000.0

        # Query all events and detections for this camera
        cam_events = db.query(Event).filter(Event.investigation_id == inv.id, Event.camera_id == cam.id).all()
        cam_dets = db.query(Detection).filter(Detection.investigation_id == inv.id, Detection.camera_id == cam.id).all()

        # Group crops by object_type/person
        person_dets = [d for d in cam_dets if d.object_type == "person"]
        if person_dets:
            # Sample up to 5 keyframe crops
            sample_crops = []
            for d in person_dets[::max(1, len(person_dets) // 5)]:
                cap.set(cv2.CAP_PROP_POS_FRAMES, d.frame_number - 1)
                ret, frame = cap.read()
                if ret:
                    x, y, w, h = int(d.bbox_x), int(d.bbox_y), int(d.bbox_w), int(d.bbox_h)
                    crop = frame[max(0, y):min(frame.shape[0], y + h), max(0, x):min(frame.shape[1], x + w)]
                    if crop.size > 0:
                        sample_crops.append(crop)

            first_seen = (min(d.frame_number for d in person_dets) / fps) + clock_offset_sec
            last_seen = (max(d.frame_number for d in person_dets) / fps) + clock_offset_sec

            summary = CameraTrackSummary(
                camera_id=cam.id,
                camera_name=cam.name,
                track_id=1,
                class_name="person",
                first_seen_sec=first_seen,
                last_seen_sec=last_seen,
                keyframe_crops=sample_crops,
                events=[{"event_type": e.event_type, "timestamp": e.timestamp} for e in cam_events]
            )
            camera_summaries.append(summary)

            # Check if this camera had the pickup event (origin carrier)
            for e in cam_events:
                if e.event_type == "PERSON_PICKS_UP_OBJECT" and origin_carrier_info is None:
                    origin_carrier_info = (cam.id, 1)

        cap.release()

    # If no pickup was found, fallback to first camera with person detections
    if not origin_carrier_info and camera_summaries:
        origin_carrier_info = (camera_summaries[0].camera_id, 1)

    # Optional reference image decoding
    reference_crop = None
    if inv.reference_image_b64:
        try:
            import base64
            img_bytes = base64.b64decode(inv.reference_image_b64.split(",")[-1])
            nparr = np.frombuffer(img_bytes, np.uint8)
            reference_crop = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        except Exception:
            reference_crop = None

    fusion_engine = MultiCameraFusionEngine()
    if origin_carrier_info:
        fusion_result = fusion_engine.fuse_investigation_tracks(
            camera_summaries=camera_summaries,
            carrier_query_camera_id=origin_carrier_info[0],
            carrier_query_track_id=origin_carrier_info[1],
            reference_crop=reference_crop,
            security_context=sec_ctx,
            db=db,
            investigation_id=inv.id
        )
    else:
        fusion_result = {"status": "NO_CARRIER_DETECTED", "trajectory": [], "cross_camera_events": []}

    # Save GlobalTrajectory record
    traj_record = GlobalTrajectory(
        investigation_id=inv.id,
        target_object_type=inv.target_object_type,
        trajectory_json=json.dumps(fusion_result.get("trajectory", [])),
        cross_camera_events_json=json.dumps(fusion_result.get("cross_camera_events", []))
    )
    db.add(traj_record)
    db.commit()

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=inv.id,
        action="EXECUTE_MULTI_CAMERA_FUSION",
        resource_accessed=f"investigation:{inv.id}:multi_camera",
        details=f"Fused tracks across {len(cams)} cameras. Trajectory length: {len(fusion_result.get('trajectory', []))}",
        request=request,
    )

    return {
        "status": "COMPLETED",
        "investigation_id": inv.id,
        "cameras_analyzed": len(cams),
        "trajectory": fusion_result.get("trajectory", []),
        "cross_camera_events": fusion_result.get("cross_camera_events", [])
    }

@router.get("/{inv_id}/trajectory")
def get_investigation_trajectory(
    inv_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    import json
    from backend.app.database.models import GlobalTrajectory

    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    if current_user.role == "RESIDENT" and inv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    traj = db.query(GlobalTrajectory).filter(GlobalTrajectory.investigation_id == inv_id).order_by(GlobalTrajectory.created_at.desc()).first()
    if not traj:
        return {"trajectory": [], "cross_camera_events": []}

    return {
        "investigation_id": inv.id,
        "trajectory": json.loads(traj.trajectory_json),
        "cross_camera_events": json.loads(traj.cross_camera_events_json)
    }



@router.get("", response_model=List[InvestigationResponse])
def list_investigations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    # Admins and investigators can see all investigations; residents see only their own
    # Ordered by user-defined queue_order asc, then created_at desc
    if current_user.role in ["ADMIN", "INVESTIGATOR"]:
        investigations = db.query(Investigation).order_by(Investigation.queue_order.asc(), Investigation.created_at.desc()).all()
    else:
        investigations = db.query(Investigation).filter(Investigation.user_id == current_user.id).order_by(Investigation.queue_order.asc(), Investigation.created_at.desc()).all()

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="LIST_INVESTIGATIONS",
        resource_accessed="investigations:list",
        details=f"Retrieved {len(investigations)} investigations",
        request=request,
    )
    return investigations

@router.patch("/{inv_id}", response_model=InvestigationResponse)
def update_investigation(
    inv_id: str,
    inv_update: InvestigationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    if current_user.role == "RESIDENT" and inv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    updated_fields = []
    if inv_update.user_query is not None:
        inv.user_query = inv_update.user_query
        updated_fields.append("user_query")
    if inv_update.target_object_type is not None:
        inv.target_object_type = inv_update.target_object_type
        updated_fields.append("target_object_type")
    if inv_update.target_description is not None:
        inv.target_description = inv_update.target_description
        updated_fields.append("target_description")
    if inv_update.target_color is not None:
        inv.target_color = inv_update.target_color
        updated_fields.append("target_color")
    if inv_update.last_known_location is not None:
        inv.last_known_location = inv_update.last_known_location
        updated_fields.append("last_known_location")
    if inv_update.last_known_time is not None:
        inv.last_known_time = inv_update.last_known_time
        updated_fields.append("last_known_time")
    if inv_update.priority is not None:
        inv.priority = inv_update.priority
        updated_fields.append("priority")
    if inv_update.queue_order is not None:
        inv.queue_order = inv_update.queue_order
        updated_fields.append("queue_order")
    if inv_update.status is not None:
        inv.status = inv_update.status
        updated_fields.append("status")

    db.commit()
    db.refresh(inv)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=inv.id,
        action="UPDATE_INVESTIGATION",
        resource_accessed=f"investigation:{inv.id}",
        details=f"Updated investigation fields: {', '.join(updated_fields)}",
        request=request,
    )
    return inv

@router.post("/reorder-queue", response_model=List[InvestigationResponse])
def reorder_investigations_queue(
    reorder_in: InvestigationQueueReorder,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    """
    Persists user's custom queue prioritization order.
    """
    for index, inv_id in enumerate(reorder_in.ordered_ids):
        db.query(Investigation).filter(Investigation.id == inv_id).update({"queue_order": index})
    
    # Ensure any unmentioned investigations follow behind the explicitly ordered set
    other_invs = db.query(Investigation).filter(~Investigation.id.in_(reorder_in.ordered_ids)).order_by(Investigation.queue_order.asc(), Investigation.created_at.desc()).all()
    for idx, inv in enumerate(other_invs):
        inv.queue_order = len(reorder_in.ordered_ids) + idx
    db.commit()

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="REORDER_INVESTIGATION_QUEUE",
        resource_accessed="investigations:queue",
        details=f"Reordered {len(reorder_in.ordered_ids)} investigations in queue",
        request=request,
    )
    if current_user.role in ["ADMIN", "INVESTIGATOR"]:
        return db.query(Investigation).order_by(Investigation.queue_order.asc(), Investigation.created_at.desc()).all()
    else:
        return db.query(Investigation).filter(Investigation.user_id == current_user.id).order_by(Investigation.queue_order.asc(), Investigation.created_at.desc()).all()

@router.get("/{inv_id}", response_model=InvestigationResponse)
def get_investigation(
    inv_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")
    
    if current_user.role == "RESIDENT" and inv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=inv.id,
        action="GET_INVESTIGATION",
        resource_accessed=f"investigation:{inv.id}",
        request=request,
    )
    return inv

@router.get("/{inv_id}/timeline", response_model=List[EventResponse])
def get_investigation_timeline(
    inv_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    if current_user.role == "RESIDENT" and inv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    events = db.query(Event).filter(Event.investigation_id == inv_id).order_by(Event.timestamp.asc()).all()

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=inv.id,
        action="VIEW_TIMELINE",
        resource_accessed=f"investigation:{inv.id}:timeline",
        details=f"Viewed {len(events)} timeline events",
        request=request,
    )

    return events

@router.get("/{inv_id}/report", response_model=FinalReportResponse)
def get_investigation_report(
    inv_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found")

    if current_user.role == "RESIDENT" and inv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    events = db.query(Event).filter(Event.investigation_id == inv_id).order_by(Event.timestamp.asc()).all()
    evidence_count = db.query(Evidence).filter(Evidence.investigation_id == inv_id).count()

    confirmed_obs = []
    probable_evts = []
    uncertainties = []

    total_conf = 0.0
    for evt in events:
        total_conf += evt.confidence
        if evt.confidence_band == "HIGH":
            confirmed_obs.append(f"[{evt.event_type}] {evt.observed_details}")
        elif evt.confidence_band == "MEDIUM":
            probable_evts.append(f"[{evt.event_type}] {evt.inferred_details} (Confidence: {evt.confidence:.2f})")
        else:
            uncertainties.append(f"[{evt.event_type}] {evt.inferred_details} (Low Confidence: {evt.confidence:.2f})")

    avg_conf = (total_conf / len(events)) if events else 0.0
    overall_band = "HIGH" if avg_conf >= 0.8 else ("MEDIUM" if avg_conf >= 0.5 else "LOW")

    last_loc = inv.last_known_location
    last_time = inv.last_known_time
    if events:
        last_evt = events[-1]
        cam = db.query(Camera).filter(Camera.id == last_evt.camera_id).first()
        if cam:
            last_loc = cam.location
            # Calibrated timestamp
            calibrated_time_sec = last_evt.timestamp + (cam.clock_offset_ms / 1000.0)
            last_time = f"{calibrated_time_sec:.1f}s (calibrated)"

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=inv.id,
        action="EXPORT_FINAL_REPORT",
        resource_accessed=f"investigation:{inv.id}:report",
        details="Generated final investigation report with human review disclaimer",
        request=request,
    )

    return FinalReportResponse(
        investigation_id=inv.id,
        object_type=inv.target_object_type,
        target_description=inv.target_description,
        last_confirmed_location=last_loc,
        last_confirmed_timestamp=last_time,
        overall_confidence_band=overall_band,
        overall_confidence_score=round(avg_conf, 2),
        confirmed_observations=confirmed_obs,
        probable_events=probable_evts,
        uncertainties_and_gaps=uncertainties,
        evidence_count=evidence_count,
        timeline=[EventResponse.model_validate(e) for e in events],
    )
