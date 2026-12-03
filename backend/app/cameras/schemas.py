from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CameraBase(BaseModel):
    name: str
    location: str
    coverage_description: Optional[str] = None
    timezone: str = "UTC"
    clock_offset_ms: int = 0

class CameraCreate(CameraBase):
    pass

class CameraUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    coverage_description: Optional[str] = None
    clock_offset_ms: Optional[int] = None

class CameraCalibration(BaseModel):
    clock_offset_ms: int  # +/- ms relative to master system clock

class CameraResponse(CameraBase):
    id: str
    video_source_path: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
