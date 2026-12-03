import shutil
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.config import settings, VIDEO_UPLOAD_DIR
from backend.app.database.session import get_db
from backend.app.database.models import Camera, User
from backend.app.cameras.schemas import CameraCreate, CameraResponse, CameraCalibration, CameraUpdate
from backend.app.auth.dependencies import get_current_user, require_roles, get_media_user
from backend.app.governance.audit import log_audit_event

router = APIRouter(prefix="/cameras", tags=["cameras"])

@router.get("", response_model=List[CameraResponse])
def list_cameras(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    cameras = db.query(Camera).filter(Camera.is_active == True).all()
    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="LIST_CAMERAS",
        resource_accessed="cameras:all",
        details=f"Listed {len(cameras)} cameras",
        request=request,
    )
    return cameras

@router.post("", response_model=CameraResponse)
def create_camera(
    camera_in: CameraCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "INVESTIGATOR"])),
    request: Request = None,
):
    camera = Camera(
        name=camera_in.name,
        location=camera_in.location,
        coverage_description=camera_in.coverage_description,
        timezone=camera_in.timezone,
        clock_offset_ms=camera_in.clock_offset_ms,
    )
    db.add(camera)
    db.commit()
    db.refresh(camera)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="CREATE_CAMERA",
        resource_accessed=f"camera:{camera.id}",
        details=f"Created camera {camera.name} at {camera.location} with clock offset {camera.clock_offset_ms}ms",
        request=request,
    )

    return camera

@router.get("/{camera_id}", response_model=CameraResponse)
def get_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    request: Request = None,
):
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="GET_CAMERA_DETAILS",
        resource_accessed=f"camera:{camera.id}",
        request=request,
    )
    return camera

@router.put("/{camera_id}", response_model=CameraResponse)
def update_camera(
    camera_id: str,
    camera_in: CameraUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "INVESTIGATOR"])),
    request: Request = None,
):
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    old_name = camera.name
    if camera_in.name is not None:
        camera.name = camera_in.name
    if camera_in.location is not None:
        camera.location = camera_in.location
    if camera_in.coverage_description is not None:
        camera.coverage_description = camera_in.coverage_description
    if camera_in.clock_offset_ms is not None:
        camera.clock_offset_ms = camera_in.clock_offset_ms

    db.commit()
    db.refresh(camera)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="UPDATE_CAMERA",
        resource_accessed=f"camera:{camera.id}",
        details=f"Renamed camera '{old_name}' to '{camera.name}', location: '{camera.location}'",
        request=request,
    )
    return camera

@router.delete("/{camera_id}")
def delete_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "INVESTIGATOR"])),
    request: Request = None,
):
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    # Soft delete (deactivate) so historical investigation references are safely preserved
    camera.is_active = False
    db.commit()

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="DELETE_CAMERA",
        resource_accessed=f"camera:{camera.id}",
        details=f"Deactivated camera '{camera.name}' ({camera.id})",
        request=request,
    )
    return {"status": "SUCCESS", "message": f"Camera '{camera.name}' removed"}

@router.post("/{camera_id}/calibrate-clock", response_model=CameraResponse)
def calibrate_camera_clock(
    camera_id: str,
    calibration: CameraCalibration,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "INVESTIGATOR"])),
    request: Request = None,
):
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    old_offset = camera.clock_offset_ms
    camera.clock_offset_ms = calibration.clock_offset_ms
    db.commit()
    db.refresh(camera)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="CALIBRATE_CAMERA_CLOCK",
        resource_accessed=f"camera:{camera.id}",
        details=f"Updated clock offset from {old_offset}ms to {camera.clock_offset_ms}ms",
        request=request,
    )
    return camera

@router.post("/{camera_id}/upload-video", response_model=CameraResponse)
def upload_camera_video(
    camera_id: str,
    video_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "INVESTIGATOR", "RESIDENT"])),
    request: Request = None,
):
    import uuid
    import re
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    # Validate file extension
    raw_filename = video_file.filename or "video.mp4"
    ext = Path(raw_filename).suffix.lower()
    allowed_exts = [".mp4", ".avi", ".mkv", ".mov", ".webm"]
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported video format '{ext}'. Allowed: {', '.join(allowed_exts)}"
        )

    # Sanitize and generate safe server-side storage filename (never trust client filename directly)
    safe_stem = re.sub(r'[^a-zA-Z0-9_\-]', '_', Path(raw_filename).stem)[:40]
    unique_id = uuid.uuid4().hex[:10]
    save_filename = f"cctv_{camera.id[:8]}_{safe_stem}_{unique_id}{ext}"
    target_path = VIDEO_UPLOAD_DIR / save_filename

    # Save video file and verify non-empty
    total_bytes = 0
    with open(target_path, "wb") as buffer:
        while chunk := video_file.file.read(1024 * 1024):  # 1MB chunks
            total_bytes += len(chunk)
            if total_bytes > 500 * 1024 * 1024:  # 500 MB limit
                target_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="File size exceeds maximum allowed upload limit (500 MB)"
                )
            buffer.write(chunk)

    if total_bytes == 0:
        target_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes)."
        )

    camera.video_source_path = str(target_path)
    db.commit()
    db.refresh(camera)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="UPLOAD_CCTV_FOOTAGE",
        resource_accessed=f"camera:{camera.id}",
        details=f"Uploaded CCTV video '{raw_filename}' stored as '{save_filename}' ({total_bytes / (1024*1024):.2f} MB)",
        request=request,
    )
    return camera

@router.get("/{camera_id}/video")
def stream_camera_video(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_media_user),
    request: Request = None,
):
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera or not camera.video_source_path or not Path(camera.video_source_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video source not found")

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="READ_RAW_CCTV_FOOTAGE",
        resource_accessed=f"camera:{camera.id}:video",
        details=f"Streaming raw CCTV video from {camera.video_source_path}",
        request=request,
    )

    file_path = Path(camera.video_source_path)
    ext = file_path.suffix.lower()
    media_types = {
        ".mp4": "video/mp4",
        ".webm": "video/webm",
        ".mov": "video/quicktime",
        ".avi": "video/x-msvideo",
        ".mkv": "video/x-matroska",
    }
    media_type = media_types.get(ext, "video/mp4")

    # Video streaming headers: allow byte-range seeking while ensuring fresh responses
    headers = {
        "Cache-Control": "public, max-age=0, must-revalidate",
        "Accept-Ranges": "bytes",
    }

    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        content_disposition_type="inline",
        headers=headers,
    )
