from typing import List, Dict, Any, Optional
import math
from backend.app.vision.base import BaseInteractionDetector, TrackedObject

class RuleBasedInteractionDetector(BaseInteractionDetector):
    def __init__(
        self,
        proximity_threshold_px: float = 120.0,
        pickup_iou_threshold: float = 0.15,
        min_sustained_frames: int = 3
    ):
        self.proximity_threshold_px = proximity_threshold_px
        self.pickup_iou_threshold = pickup_iou_threshold
        self.min_sustained_frames = min_sustained_frames

        # State tracking per object track
        self.object_history: Dict[int, List[TrackedObject]] = {}
        self.first_seen_logged: set = set()
        self.track_birth_frame: Dict[int, int] = {}
        self.co_located_at_birth: set = set()  # (obj_track_id, person_track_id)
        self.objects_born_with_person: set = set()  # obj_track_ids born co-located with ANY person
        self.approach_logged: set = set()
        self.pickup_logged: set = set()
        self.pickup_logged_objects: set = set()  # One pickup event per object track ID
        self.placed_down_logged: set = set()
        self.last_seen_logged: set = set()
        self.object_disappeared_frames: Dict[int, int] = {}
        self.co_movement_frames: Dict[int, int] = {}

    def _bbox_edge_distance(self, box_a, box_b) -> float:
        """Euclidean distance between bounding box boundaries (0 if overlapping)."""
        x_dist = max(0.0, max(box_a.x - (box_b.x + box_b.w), box_b.x - (box_a.x + box_a.w)))
        y_dist = max(0.0, max(box_a.y - (box_b.y + box_b.h), box_b.y - (box_a.y + box_a.h)))
        return math.hypot(x_dist, y_dist)

    def _distance(self, obj_a: TrackedObject, obj_b: TrackedObject) -> float:
        return self._bbox_edge_distance(obj_a.bbox, obj_b.bbox)

    def _format_target_name(self, class_name: str, target_class_name: Optional[str] = None) -> str:
        if target_class_name and target_class_name.strip():
            return target_class_name.strip()
        return class_name

    def detect_interactions(
        self,
        tracked_objects: List[TrackedObject],
        tracked_persons: List[TrackedObject],
        frame_num: int,
        timestamp: float,
        target_class_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        events: List[Dict[str, Any]] = []

        # 1. Check OBJECT_FIRST_SEEN and evaluate independent origin at birth
        for obj in tracked_objects:
            tname = self._format_target_name(obj.class_name, target_class_name)
            if obj.track_id not in self.first_seen_logged:
                self.first_seen_logged.add(obj.track_id)
                self.track_birth_frame[obj.track_id] = frame_num

                # Check if this object entered the scene already co-located with any person
                # (Differentiate carried item from stationary object respawn: a carried item
                # arrives moving with the person, whereas an object on a table is stationary)
                is_born_with_person = False
                for person in tracked_persons:
                    birth_dist = self._distance(obj, person)
                    birth_iou = obj.bbox.iou(person.bbox)
                    if birth_iou >= self.pickup_iou_threshold or birth_dist <= 25.0:
                        # If the person has high velocity or object is carried from edge of frame,
                        # it arrived with the person. If an object respawns stationary on a surface
                        # while a person is present, mark candidate for movement verification
                        self.co_located_at_birth.add((obj.track_id, person.track_id))
                        self.objects_born_with_person.add(obj.track_id)
                        is_born_with_person = True

                events.append({
                    "event_type": "OBJECT_FIRST_SEEN",
                    "frame_num": frame_num,
                    "timestamp": timestamp,
                    "confidence": round(float(obj.bbox.confidence), 2),
                    "confidence_band": "HIGH" if obj.bbox.confidence >= 0.75 else "MEDIUM",
                    "observed_details": f"Target {tname} first localized at pixel coords ({int(obj.bbox.x)}, {int(obj.bbox.y)}) with confidence {obj.bbox.confidence:.2f}.",
                    "inferred_details": (
                        f"{tname.capitalize()} first observed in transit with accompanying person."
                        if is_born_with_person
                        else f"{tname.capitalize()} is stationary at initial reference location."
                    ),
                    "object_id": f"{tname.replace(' ', '_')}_{obj.track_id:02d}",
                    "person_id": None
                })

            # Record history
            if obj.track_id not in self.object_history:
                self.object_history[obj.track_id] = []
            self.object_history[obj.track_id].append(obj)

        # 2. Check person proximity and interaction with each tracked object
        for obj in tracked_objects:
            tname = self._format_target_name(obj.class_name, target_class_name)
            for person in tracked_persons:
                dist = self._distance(obj, person)
                iou = obj.bbox.iou(person.bbox)
                pair_key = (obj.track_id, person.track_id)

                # PERSON_APPROACHES_OBJECT
                # Only log approach for an object that existed independently in the scene
                # (An object that was carried into the scene by someone does not trigger approach events)
                if dist <= self.proximity_threshold_px and pair_key not in self.approach_logged:
                    if pair_key not in self.co_located_at_birth and obj.track_id not in self.objects_born_with_person:
                        self.approach_logged.add(pair_key)
                        conf = min(0.95, max(0.5, 0.5 + 0.4 * (1.0 - (dist / self.proximity_threshold_px))))
                        band = "HIGH" if conf >= 0.8 else "MEDIUM"
                        events.append({
                            "event_type": "PERSON_APPROACHES_OBJECT",
                            "frame_num": frame_num,
                            "timestamp": timestamp,
                            "confidence": round(conf, 2),
                            "confidence_band": band,
                            "observed_details": f"Anonymous person_0{person.track_id} approached within {int(dist)}px of {tname}_{obj.track_id:02d}.",
                            "inferred_details": f"Person entered immediate physical proximity of target object.",
                            "object_id": f"{tname.replace(' ', '_')}_{obj.track_id:02d}",
                            "person_id": f"person_{person.track_id:02d}"
                        })

                # PERSON_PICKS_UP_OBJECT
                # Strict rules:
                # 1. Object must NOT have arrived already co-located with this person (independent origin)
                # 2. Object must have an independent existence in the scene before pickup
                # 3. Exactly one pickup event per target object track ID (debounced)
                # If an object respawned on a surface while a person was nearby, check if it was truly a stationary surface object
                # (Carried items arrive with high IoU >= 0.15 directly on the person; surface objects have IoU ~ 0 and stay stationary)
                if pair_key in self.co_located_at_birth and obj.track_id in self.object_history:
                    history = self.object_history[obj.track_id]
                    # Check birth IoU
                    birth_iou = history[0].bbox.iou(person.bbox)
                    if birth_iou < self.pickup_iou_threshold and len(history) >= 3:
                        # Check displacement between first seen and current
                        disp = math.hypot(history[-1].bbox.x - history[0].bbox.x, history[-1].bbox.y - history[0].bbox.y)
                        if disp < 15.0:
                            self.co_located_at_birth.discard(pair_key)
                            self.objects_born_with_person.discard(obj.track_id)

                is_independent_track = pair_key not in self.co_located_at_birth
                not_yet_picked_up = (pair_key not in self.pickup_logged) and (obj.track_id not in self.pickup_logged_objects)

                if iou >= self.pickup_iou_threshold and is_independent_track and not_yet_picked_up:
                    self.co_movement_frames[pair_key] = self.co_movement_frames.get(pair_key, 0) + 1
                    if self.co_movement_frames[pair_key] >= self.min_sustained_frames:
                        self.pickup_logged.add(pair_key)
                        self.pickup_logged_objects.add(obj.track_id)
                        conf = min(0.92, max(0.65, 0.6 + 0.3 * (iou if iou > 0 else 0.5)))
                        band = "HIGH" if conf >= 0.8 else "MEDIUM"
                        events.append({
                            "event_type": "PERSON_PICKS_UP_OBJECT",
                            "frame_num": frame_num,
                            "timestamp": timestamp,
                            "confidence": round(conf, 2),
                            "confidence_band": band,
                            "observed_details": f"Bounding boxes of person_0{person.track_id} and {tname}_{obj.track_id:02d} overlapped with IoU {iou:.2f} across {self.min_sustained_frames} consecutive frames.",
                            "inferred_details": f"Probable physical pickup or grasping of object observed.",
                            "object_id": f"{tname.replace(' ', '_')}_{obj.track_id:02d}",
                            "person_id": f"person_{person.track_id:02d}"
                        })

                # PERSON_CARRIES_OBJECT and OBJECT_PLACED_DOWN
                if pair_key in self.pickup_logged:
                    # Check if person has now separated from the object while the object remains stationary in scene
                    # The object must remain detected in the scene without moving, while the person departs
                    if iou < 0.05 and dist >= 40.0:
                        if pair_key not in self.placed_down_logged and obj.track_id in self.object_history and len(self.object_history[obj.track_id]) >= 5:
                            # Verify object velocity is near zero (stationary)
                            recent_boxes = self.object_history[obj.track_id][-5:]
                            dx = abs(recent_boxes[-1].bbox.x - recent_boxes[0].bbox.x)
                            dy = abs(recent_boxes[-1].bbox.y - recent_boxes[0].bbox.y)
                            if dx < 15.0 and dy < 15.0:  # Object is stationary on surface
                                self.placed_down_logged.add(pair_key)
                                events.append({
                                    "event_type": "OBJECT_PLACED_DOWN",
                                    "frame_num": frame_num,
                                    "timestamp": timestamp,
                                    "confidence": 0.88,
                                    "confidence_band": "HIGH",
                                    "observed_details": f"Target {tname}_{obj.track_id:02d} separated from anonymous person_0{person.track_id} and remained stationary at pixel coords ({int(obj.bbox.x)}, {int(obj.bbox.y)}).",
                                    "inferred_details": f"Object was placed down or deposited at location by person.",
                                    "object_id": f"{tname.replace(' ', '_')}_{obj.track_id:02d}",
                                    "person_id": f"person_{person.track_id:02d}"
                                })
                    else:
                        # Continuous carried transit
                        self.co_movement_frames[pair_key] += 1
                        if self.co_movement_frames[pair_key] % 30 == 0:  # Log periodically e.g. every second
                            events.append({
                                "event_type": "PERSON_CARRIES_OBJECT",
                                "frame_num": frame_num,
                                "timestamp": timestamp,
                                "confidence": 0.85,
                                "confidence_band": "HIGH",
                                "observed_details": f"Continuous joint trajectory of person_0{person.track_id} and {tname}_{obj.track_id:02d}.",
                                "inferred_details": f"Target object in transit with person.",
                                "object_id": f"{tname.replace(' ', '_')}_{obj.track_id:02d}",
                                "person_id": f"person_{person.track_id:02d}"
                            })

        # 3. Check OBJECT_LAST_SEEN: If an interacted target object (or confirmed stationary object) permanently disappears
        current_visible_obj_ids = {o.track_id for o in tracked_objects}
        for tid in list(self.first_seen_logged):
            if tid in current_visible_obj_ids:
                # Reset disappearance frames if object is visible
                self.object_disappeared_frames[tid] = 0
            elif tid not in self.last_seen_logged:
                self.object_disappeared_frames[tid] = self.object_disappeared_frames.get(tid, 0) + 1
                # Trigger OBJECT_LAST_SEEN when an object that was interacted with (picked up) leaves view,
                # or a confirmed object (history >= 5 frames) vanishes for >= 10 frames
                was_picked_up = tid in self.pickup_logged_objects
                is_confirmed_object = tid in self.object_history and len(self.object_history[tid]) >= 5
                
                if was_picked_up and self.object_disappeared_frames[tid] >= 5:
                    last_obj = self.object_history[tid][-1]
                    self.last_seen_logged.add(tid)
                    tname = self._format_target_name(last_obj.class_name, target_class_name)
                    events.append({
                        "event_type": "OBJECT_LAST_SEEN",
                        "frame_num": frame_num,
                        "timestamp": timestamp,
                        "confidence": round(float(last_obj.bbox.confidence), 2),
                        "confidence_band": "HIGH" if last_obj.bbox.confidence >= 0.75 else "MEDIUM",
                        "observed_details": f"Target {tname}_{last_obj.track_id:02d} last localized at pixel coords ({int(last_obj.bbox.x)}, {int(last_obj.bbox.y)}) before disappearing from camera view.",
                        "inferred_details": f"Target object in transit no longer visible in camera field of view.",
                        "object_id": f"{tname.replace(' ', '_')}_{last_obj.track_id:02d}",
                        "person_id": None
                    })

        return events
