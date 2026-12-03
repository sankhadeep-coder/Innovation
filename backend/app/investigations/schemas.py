from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class InvestigationCreate(BaseModel):
    user_query: str
    target_object_type: str = "parcel"  # generic: bicycle, motorcycle, phone, laptop, backpack, handbag, parcel, etc.
    target_description: Optional[str] = None
    target_category: Optional[str] = None
    target_color: Optional[str] = None
    target_size: Optional[str] = None
    reference_image_b64: Optional[str] = None
    last_known_location: Optional[str] = None
    last_known_time: Optional[str] = None
    camera_id: Optional[str] = None
    priority: Optional[str] = "NORMAL"

class DetectionResponse(BaseModel):
    id: str
    camera_id: str
    frame_number: int
    timestamp: float
    object_type: str
    object_id: Optional[str]
    bbox_x: float
    bbox_y: float
    bbox_w: float
    bbox_h: float
    confidence: float

    class Config:
        from_attributes = True

class EvidenceResponse(BaseModel):
    id: str
    camera_id: str
    frame_path: str
    clip_path: Optional[str] = None
    frame_number: int
    timestamp: float

    class Config:
        from_attributes = True

class EventResponse(BaseModel):
    id: str
    camera_id: str
    event_type: str
    timestamp: float
    frame_number: int
    confidence: float
    confidence_band: str  # HIGH, MEDIUM, LOW
    observed_details: str
    inferred_details: str
    evidence_id: Optional[str] = None

    class Config:
        from_attributes = True

class InvestigationUpdate(BaseModel):
    user_query: Optional[str] = None
    target_object_type: Optional[str] = None
    target_description: Optional[str] = None
    target_color: Optional[str] = None
    last_known_location: Optional[str] = None
    last_known_time: Optional[str] = None
    priority: Optional[str] = None  # CRITICAL, HIGH, NORMAL, LOW
    queue_order: Optional[int] = None
    status: Optional[str] = None

class InvestigationQueueReorder(BaseModel):
    ordered_ids: List[str]

class InvestigationResponse(BaseModel):
    id: str
    user_id: str
    user_query: str
    target_object_type: str
    target_description: Optional[str] = None
    target_color: Optional[str] = None
    last_known_location: Optional[str] = None
    last_known_time: Optional[str] = None
    priority: Optional[str] = "NORMAL"
    queue_order: Optional[int] = 0
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class FinalReportResponse(BaseModel):
    investigation_id: str
    object_type: str
    target_description: Optional[str]
    last_confirmed_location: Optional[str]
    last_confirmed_timestamp: Optional[str]
    overall_confidence_band: str
    overall_confidence_score: float
    confirmed_observations: List[str]
    probable_events: List[str]
    uncertainties_and_gaps: List[str]
    evidence_count: int
    timeline: List[EventResponse]
    disclaimer: str = (
        "Note: This report is AI-generated from CCTV analysis and should be reviewed by a "
        "human before being used as the basis for any accusation or formal action."
    )
