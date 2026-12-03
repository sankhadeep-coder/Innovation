from abc import ABC, abstractmethod
from typing import Generator, Optional, Dict, Any, Tuple
import cv2
import numpy as np
from pathlib import Path
from dataclasses import dataclass

@dataclass
class VideoMetadata:
    source_id: str
    camera_id: str
    width: int
    height: int
    fps: float
    total_frames: int
    duration_sec: float
    codec: str

@dataclass
class VideoFrame:
    source_id: str
    camera_id: str
    frame_number: int
    timestamp_sec: float
    calibrated_timestamp_sec: float
    frame: np.ndarray
    original_resolution: Tuple[int, int]  # (width, height)

class VideoSource(ABC):
    """
    Abstract Video Source interface.
    Both local files (VideoFileSource) and live network streams (RTSPSource)
    implement this interface to produce consistent VideoFrames.
    """
    def __init__(self, source_id: str, camera_id: str, clock_offset_ms: int = 0):
        self.source_id = source_id
        self.camera_id = camera_id
        self.clock_offset_sec = clock_offset_ms / 1000.0
        self._is_opened = False

    @abstractmethod
    def open(self) -> bool:
        """Opens video stream or file."""
        pass

    @abstractmethod
    def close(self):
        """Closes stream / releases video handle."""
        pass

    @abstractmethod
    def get_metadata(self) -> VideoMetadata:
        """Returns video source metadata."""
        pass

    @abstractmethod
    def read_frames(self, stride: int = 1) -> Generator[VideoFrame, None, None]:
        """Yields VideoFrame instances with calibrated timing."""
        pass

    @abstractmethod
    def seek_frame(self, frame_number: int) -> bool:
        """Seeks to specific frame number."""
        pass

    @property
    def is_opened(self) -> bool:
        return self._is_opened
