import uuid
from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    DateTime,
    ForeignKey,
    Text,
    Boolean,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

def generate_uuid() -> str:
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="RESIDENT")  # ADMIN, INVESTIGATOR, RESIDENT
    full_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    investigations = relationship("Investigation", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")

class Camera(Base):
    __tablename__ = "cameras"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    location = Column(String(200), nullable=False)
    coverage_description = Column(Text, nullable=True)
    video_source_path = Column(String(500), nullable=True)
    timezone = Column(String(50), default="UTC")
    clock_offset_ms = Column(Integer, default=0)  # Clock offset relative to system reference clock
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    detections = relationship("Detection", back_populates="camera")
    tracks = relationship("Track", back_populates="camera")
    events = relationship("Event", back_populates="camera")
    evidence = relationship("Evidence", back_populates="camera")

class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    user_query = Column(Text, nullable=False)
    target_object_type = Column(String(50), nullable=False, default="parcel")  # generic: bicycle, motorcycle, phone, laptop, backpack, handbag, parcel, etc.
    target_description = Column(Text, nullable=True)
    target_category = Column(String(50), nullable=True)
    target_color = Column(String(50), nullable=True)
    target_size = Column(String(50), nullable=True)
    reference_image_b64 = Column(Text, nullable=True)
    last_known_location = Column(String(200), nullable=True)
    last_known_time = Column(String(50), nullable=True)
    priority = Column(String(20), default="NORMAL")  # CRITICAL, HIGH, NORMAL, LOW
    queue_order = Column(Integer, default=0)
    status = Column(String(30), default="QUEUED")  # QUEUED, PROCESSING, ANALYZING_CAMERA, CORRELATING, COMPLETED, FAILED
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="investigations")
    detections = relationship("Detection", back_populates="investigation", cascade="all, delete-orphan")
    tracks = relationship("Track", back_populates="investigation", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="investigation", cascade="all, delete-orphan")
    evidence = relationship("Evidence", back_populates="investigation", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="investigation")

class Detection(Base):
    __tablename__ = "detections"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    investigation_id = Column(String(36), ForeignKey("investigations.id"), nullable=False, index=True)
    camera_id = Column(String(36), ForeignKey("cameras.id"), nullable=False, index=True)
    frame_number = Column(Integer, nullable=False)
    timestamp = Column(Float, nullable=False)  # Seconds into video or epoch ms
    object_type = Column(String(50), nullable=False)
    object_id = Column(String(50), nullable=True)  # E.g. anon ID person_01 or parcel_01
    bbox_x = Column(Float, nullable=False)
    bbox_y = Column(Float, nullable=False)
    bbox_w = Column(Float, nullable=False)
    bbox_h = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)

    investigation = relationship("Investigation", back_populates="detections")
    camera = relationship("Camera", back_populates="detections")

class Track(Base):
    __tablename__ = "tracks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    track_id = Column(Integer, nullable=False)
    investigation_id = Column(String(36), ForeignKey("investigations.id"), nullable=False, index=True)
    camera_id = Column(String(36), ForeignKey("cameras.id"), nullable=False, index=True)
    object_type = Column(String(50), nullable=False)
    start_time = Column(Float, nullable=False)
    end_time = Column(Float, nullable=False)
    start_frame = Column(Integer, nullable=False)
    end_frame = Column(Integer, nullable=False)

    investigation = relationship("Investigation", back_populates="tracks")
    camera = relationship("Camera", back_populates="tracks")

class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    investigation_id = Column(String(36), ForeignKey("investigations.id"), nullable=False, index=True)
    camera_id = Column(String(36), ForeignKey("cameras.id"), nullable=False, index=True)
    frame_path = Column(String(500), nullable=False)
    clip_path = Column(String(500), nullable=True)
    frame_number = Column(Integer, nullable=False)
    timestamp = Column(Float, nullable=False)

    investigation = relationship("Investigation", back_populates="evidence")
    camera = relationship("Camera", back_populates="evidence")
    events = relationship("Event", back_populates="evidence")

class Event(Base):
    __tablename__ = "events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    investigation_id = Column(String(36), ForeignKey("investigations.id"), nullable=False, index=True)
    camera_id = Column(String(36), ForeignKey("cameras.id"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)  # OBJECT_FIRST_SEEN, PERSON_APPROACHES_OBJECT, PERSON_PICKS_UP_OBJECT, etc.
    timestamp = Column(Float, nullable=False)
    frame_number = Column(Integer, nullable=False)
    confidence = Column(Float, nullable=False)
    confidence_band = Column(String(20), nullable=False)  # HIGH, MEDIUM, LOW
    observed_details = Column(Text, nullable=False)
    inferred_details = Column(Text, nullable=False)
    evidence_id = Column(String(36), ForeignKey("evidence.id"), nullable=True)

    investigation = relationship("Investigation", back_populates="events")
    camera = relationship("Camera", back_populates="events")
    evidence = relationship("Evidence", back_populates="events")

class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    investigation_id = Column(String(36), ForeignKey("investigations.id"), nullable=True, index=True)
    action = Column(String(100), nullable=False)  # START_INVESTIGATION, READ_CCTV_FOOTAGE, VIEW_EVIDENCE_KEYFRAME, etc.
    resource_accessed = Column(String(300), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="audit_logs")
    investigation = relationship("Investigation", back_populates="audit_logs")

class CameraTransition(Base):
    __tablename__ = "camera_transitions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    from_camera_id = Column(String(36), ForeignKey("cameras.id"), nullable=False, index=True)
    to_camera_id = Column(String(36), ForeignKey("cameras.id"), nullable=False, index=True)
    min_transit_sec = Column(Float, nullable=False, default=2.0)
    max_transit_sec = Column(Float, nullable=False, default=60.0)
    distance_meters = Column(Float, nullable=False, default=15.0)

class GlobalTrajectory(Base):
    __tablename__ = "global_trajectories"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    investigation_id = Column(String(36), ForeignKey("investigations.id"), nullable=False, index=True)
    target_object_type = Column(String(50), nullable=False)
    trajectory_json = Column(Text, nullable=False)  # JSON serialized trajectory list
    cross_camera_events_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

