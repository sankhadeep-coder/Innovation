from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import numpy as np

class BoundingBox:
    def __init__(self, x: float, y: float, w: float, h: float, confidence: float, class_name: str, class_id: int):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.confidence = confidence
        self.class_name = class_name
        self.class_id = class_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "x": self.x,
            "y": self.y,
            "w": self.w,
            "h": self.h,
            "confidence": self.confidence,
            "class_name": self.class_name,
            "class_id": self.class_id,
        }

    def iou(self, other: 'BoundingBox') -> float:
        x1 = max(self.x, other.x)
        y1 = max(self.y, other.y)
        x2 = min(self.x + self.w, other.x + other.w)
        y2 = min(self.y + self.h, other.y + other.h)

        intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
        area_a = self.w * self.h
        area_b = other.w * other.h
        union = area_a + area_b - intersection

        if union <= 0:
            return 0.0
        return intersection / union

class TrackedObject:
    def __init__(self, track_id: int, bbox: BoundingBox, class_name: str, frame_num: int, timestamp: float):
        self.track_id = track_id
        self.bbox = bbox
        self.class_name = class_name
        self.frame_num = frame_num
        self.timestamp = timestamp

class BaseDetector(ABC):
    @abstractmethod
    def load_model(self):
        pass

    @abstractmethod
    def detect(self, frame: np.ndarray, target_classes: Optional[List[str]] = None) -> List[BoundingBox]:
        pass

class BaseTracker(ABC):
    @abstractmethod
    def update(self, detections: List[BoundingBox], frame: np.ndarray, frame_num: int, timestamp: float) -> List[TrackedObject]:
        pass

class BaseInteractionDetector(ABC):
    @abstractmethod
    def detect_interactions(
        self,
        tracked_objects: List[TrackedObject],
        tracked_persons: List[TrackedObject],
        frame_num: int,
        timestamp: float
    ) -> List[Dict[str, Any]]:
        pass

class BaseFeatureExtractor(ABC):
    @abstractmethod
    def extract_features(self, crops: List[np.ndarray]) -> np.ndarray:
        pass

    @staticmethod
    @abstractmethod
    def compute_similarity(embedding_a: np.ndarray, embedding_b: np.ndarray) -> float:
        pass

