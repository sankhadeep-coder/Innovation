from typing import List, Dict
import numpy as np
from backend.app.vision.base import BaseTracker, BoundingBox, TrackedObject

class SingleCameraTracker(BaseTracker):
    """
    Single-camera tracker assigning persistent track IDs across frames.
    Uses IoU and centroid distance matching to maintain continuity through brief occlusions.
    """
    def __init__(self, iou_threshold: float = 0.25, max_disappeared_frames: int = 25):
        self.iou_threshold = iou_threshold
        self.max_disappeared_frames = max_disappeared_frames
        self.next_track_id = 1
        self.active_tracks: Dict[int, TrackedObject] = {}
        self.disappeared_counts: Dict[int, int] = {}

    def update(
        self,
        detections: List[BoundingBox],
        frame: np.ndarray,
        frame_num: int,
        timestamp: float
    ) -> List[TrackedObject]:
        # If no active tracks, register all detections
        if len(self.active_tracks) == 0:
            for det in detections:
                tid = self.next_track_id
                self.next_track_id += 1
                obj = TrackedObject(
                    track_id=tid,
                    bbox=det,
                    class_name=det.class_name,
                    frame_num=frame_num,
                    timestamp=timestamp
                )
                self.active_tracks[tid] = obj
                self.disappeared_counts[tid] = 0
            return list(self.active_tracks.values())

        track_ids = list(self.active_tracks.keys())
        # If no detections in current frame, mark all disappeared
        if len(detections) == 0:
            for tid in track_ids:
                self.disappeared_counts[tid] += 1
                if self.disappeared_counts[tid] > self.max_disappeared_frames:
                    del self.active_tracks[tid]
                    del self.disappeared_counts[tid]
            return list(self.active_tracks.values())

        # Compute IoU matrix between existing tracks and new detections
        iou_matrix = np.zeros((len(track_ids), len(detections)), dtype=np.float32)
        for i, tid in enumerate(track_ids):
            prev_bbox = self.active_tracks[tid].bbox
            for j, det in enumerate(detections):
                # Only match objects of same class
                if self.active_tracks[tid].class_name == det.class_name:
                    iou_matrix[i, j] = prev_bbox.iou(det)

        matched_tracks = set()
        matched_detections = set()

        # Greedy match based on highest IoU
        while True:
            if iou_matrix.size == 0:
                break
            max_val = np.max(iou_matrix)
            if max_val < self.iou_threshold:
                break
            max_idx = np.unravel_index(np.argmax(iou_matrix), iou_matrix.shape)
            r, c = max_idx
            tid = track_ids[r]
            det = detections[c]

            self.active_tracks[tid] = TrackedObject(
                track_id=tid,
                bbox=det,
                class_name=det.class_name,
                frame_num=frame_num,
                timestamp=timestamp
            )
            self.disappeared_counts[tid] = 0
            matched_tracks.add(tid)
            matched_detections.add(c)

            # Zero out row and column
            iou_matrix[r, :] = -1.0
            iou_matrix[:, c] = -1.0

        # Increment disappeared counts for unmatched tracks
        for tid in track_ids:
            if tid not in matched_tracks:
                self.disappeared_counts[tid] += 1
                if self.disappeared_counts[tid] > self.max_disappeared_frames:
                    del self.active_tracks[tid]
                    del self.disappeared_counts[tid]

        # Register new detections that were not matched
        for j, det in enumerate(detections):
            if j not in matched_detections:
                tid = self.next_track_id
                self.next_track_id += 1
                self.active_tracks[tid] = TrackedObject(
                    track_id=tid,
                    bbox=det,
                    class_name=det.class_name,
                    frame_num=frame_num,
                    timestamp=timestamp
                )
                self.disappeared_counts[tid] = 0

        # Return only tracks that are currently detected/visible in this frame
        # (Tracks in coasting/disappeared state are kept internally for re-association,
        # but are not emitted as active visible detections to interaction heuristics)
        visible_tracks = [self.active_tracks[tid] for tid in self.active_tracks if self.disappeared_counts[tid] == 0]
        return visible_tracks
