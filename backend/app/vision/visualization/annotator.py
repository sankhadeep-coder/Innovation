import cv2
import numpy as np
from pathlib import Path
from typing import List, Optional
from backend.app.vision.base import TrackedObject, BoundingBox

class FrameAnnotator:
    @staticmethod
    def draw_detections(
        frame: np.ndarray,
        boxes: List[BoundingBox],
        timestamp_sec: Optional[float] = None,
        camera_name: Optional[str] = None,
        target_class: Optional[str] = None,
    ) -> np.ndarray:
        annotated = frame.copy()
        h, w = annotated.shape[:2]

        for b in boxes:
            x1, y1 = int(b.x), int(b.y)
            x2, y2 = int(b.x + b.w), int(b.y + b.h)

            is_person = (b.class_name == "person")
            is_target = False
            if not is_person and target_class is not None:
                tc_lower = target_class.lower()
                bc_lower = b.class_name.lower()
                if tc_lower == bc_lower:
                    is_target = True
                elif any(kw in tc_lower for kw in ["parcel", "cardboard", "box", "package", "delivery"]) and bc_lower in ["parcel", "box", "suitcase", "backpack", "handbag", "book"]:
                    is_target = True
                elif any(kw in tc_lower for kw in ["cycle", "bike", "bicycle"]) and bc_lower in ["bicycle", "motorcycle"]:
                    is_target = True

            if is_target:
                # Stark Red prominent target box with gold reticles
                color = (30, 30, 235)  # Crimson Stark Red (BGR)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 3)
                corner_len = max(8, min(int(b.w * 0.22), int(b.h * 0.22), 20))
                reticle_color = (0, 235, 255)  # Gold reticle (BGR)
                cv2.line(annotated, (x1, y1), (x1 + corner_len, y1), reticle_color, 3)
                cv2.line(annotated, (x1, y1), (x1, y1 + corner_len), reticle_color, 3)
                cv2.line(annotated, (x2, y1), (x2 - corner_len, y1), reticle_color, 3)
                cv2.line(annotated, (x2, y1), (x2, y1 + corner_len), reticle_color, 3)
                cv2.line(annotated, (x1, y2), (x1 + corner_len, y2), reticle_color, 3)
                cv2.line(annotated, (x1, y2), (x1, y2 - corner_len), reticle_color, 3)
                cv2.line(annotated, (x2, y2), (x2 - corner_len, y2), reticle_color, 3)
                cv2.line(annotated, (x2, y2), (x2, y2 - corner_len), reticle_color, 3)

                label = f"TARGET ASSET: {b.class_name.upper()} ({b.confidence:.2f})"
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
                badge_y1 = max(0, y1 - th - 8)
                cv2.rectangle(annotated, (x1 - 1, badge_y1), (x1 + tw + 8, y1), color, -1)
                cv2.rectangle(annotated, (x1 - 1, badge_y1), (x1 + tw + 8, y1), reticle_color, 1)
                cv2.putText(annotated, label, (x1 + 3, y1 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
            elif is_person:
                color = (255, 140, 0)  # Blue for civilian person (BGR)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                label = f"civilian ({b.confidence:.2f})"
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                badge_y1 = max(0, y1 - th - 6)
                cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 4, y1), color, -1)
                cv2.putText(annotated, label, (x1 + 2, y1 - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
            else:
                color = (150, 150, 150)  # Gray for other/decoy items
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
                label = f"{b.class_name} ({b.confidence:.2f})"
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                badge_y1 = max(0, y1 - th - 6)
                cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 4, y1), (80, 80, 80), -1)
                cv2.putText(annotated, label, (x1 + 2, y1 - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1, cv2.LINE_AA)

        # Header with Camera info and timestamp
        header_text = []
        if camera_name:
            header_text.append(camera_name)
        if timestamp_sec is not None:
            header_text.append(f"T+{timestamp_sec:.2f}s")
        if target_class:
            header_text.append(f"SEARCH TARGET: {target_class.upper()}")

        if header_text:
            text = " | ".join(header_text)
            cv2.rectangle(annotated, (8, 8), (320, 36), (20, 20, 20), -1)
            cv2.putText(
                annotated,
                text,
                (14, 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 200),
                1,
                cv2.LINE_AA
            )

        return annotated

    @staticmethod
    def draw_tracks(
        frame: np.ndarray,
        tracks: List[TrackedObject],
        timestamp_sec: Optional[float] = None,
        camera_name: Optional[str] = None,
        event_tag: Optional[str] = None,
        target_track_id: Optional[object] = None,
        target_class: Optional[str] = None,
    ) -> np.ndarray:
        annotated = frame.copy()
        target_id_str = str(target_track_id).strip() if target_track_id is not None else None

        for t in tracks:
            b = t.bbox
            x1, y1 = int(b.x), int(b.y)
            x2, y2 = int(b.x + b.w), int(b.y + b.h)

            is_person = (t.class_name == "person")
            is_target = False

            if not is_person:
                t_tag = f"{t.class_name}_{t.track_id:02d}"
                if target_id_str is not None:
                    # Match exact track id number or tag string (e.g. "backpack_01", "1", 1)
                    if (
                        str(t.track_id) == target_id_str
                        or t_tag == target_id_str
                        or target_id_str.endswith(f"_{t.track_id:02d}")
                        or target_id_str.endswith(str(t.track_id))
                    ):
                        is_target = True
                elif target_class is not None:
                    target_lower = target_class.lower()
                    t_lower = t.class_name.lower()
                    if t_lower == target_lower:
                        is_target = True
                    elif any(kw in target_lower for kw in ["parcel", "cardboard", "box", "package", "delivery"]) and t_lower in ["parcel", "box", "suitcase", "backpack", "handbag", "book"]:
                        is_target = True
                    elif any(kw in target_lower for kw in ["cycle", "bike", "bicycle"]) and t_lower in ["bicycle", "motorcycle"]:
                        is_target = True
                    elif any(kw in target_lower for kw in ["bag", "backpack", "luggage", "suitcase"]) and t_lower in ["backpack", "suitcase", "handbag"]:
                        is_target = True

            if is_target:
                # 🎯 Prominent Stark Red target box with corner brackets & reticle
                box_color = (30, 30, 235)  # Crimson Red (BGR)
                reticle_color = (0, 235, 255)  # Bright Gold / Yellow accent (BGR)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 3)

                # Draw 4 corner reticle brackets
                corner_len = max(8, min(int(b.w * 0.25), int(b.h * 0.25), 22))
                cv2.line(annotated, (x1, y1), (x1 + corner_len, y1), reticle_color, 4)
                cv2.line(annotated, (x1, y1), (x1, y1 + corner_len), reticle_color, 4)
                cv2.line(annotated, (x2, y1), (x2 - corner_len, y1), reticle_color, 4)
                cv2.line(annotated, (x2, y1), (x2, y1 + corner_len), reticle_color, 4)
                cv2.line(annotated, (x1, y2), (x1 + corner_len, y2), reticle_color, 4)
                cv2.line(annotated, (x1, y2), (x1, y2 - corner_len), reticle_color, 4)
                cv2.line(annotated, (x2, y2), (x2 - corner_len, y2), reticle_color, 4)
                cv2.line(annotated, (x2, y2), (x2 - corner_len, y2), reticle_color, 4)

                # High-contrast banner on top of the target asset
                display_asset = target_class.upper() if (target_class and is_target) else t.class_name.upper()
                label = f"TARGET ASSET: {display_asset} #{t.track_id:02d} ({b.confidence:.2f})"
                (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.52, 2)
                badge_y1 = max(0, y1 - th - 10)
                cv2.rectangle(annotated, (x1 - 1, badge_y1), (x1 + tw + 10, y1), box_color, -1)
                cv2.rectangle(annotated, (x1 - 1, badge_y1), (x1 + tw + 10, y1), reticle_color, 1)
                cv2.putText(
                    annotated,
                    label,
                    (x1 + 4, y1 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.52,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA
                )
            elif is_person:
                # Anonymous civilian track
                color = (255, 140, 0)  # Blue (BGR)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                label = f"civilian_{t.track_id:02d} ({b.confidence:.2f})"
                (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                badge_y1 = max(0, y1 - th - 6)
                cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 4, y1), color, -1)
                cv2.putText(
                    annotated,
                    label,
                    (x1 + 2, y1 - 3),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (0, 0, 0),
                    1,
                    cv2.LINE_AA
                )
            else:
                # Decoy / other object (non-target bag or background object)
                color = (150, 150, 150)  # Subdued Slate Gray (BGR)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
                label = f"DECOY/OTHER: {t.class_name}_{t.track_id:02d}"
                (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
                badge_y1 = max(0, y1 - th - 6)
                cv2.rectangle(annotated, (x1, badge_y1), (x1 + tw + 4, y1), (70, 70, 70), -1)
                cv2.putText(
                    annotated,
                    label,
                    (x1 + 2, y1 - 3),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    (220, 220, 220),
                    1,
                    cv2.LINE_AA
                )

        # Header with Camera info, timestamp, and target class
        header_text = []
        if camera_name:
            header_text.append(camera_name)
        if timestamp_sec is not None:
            header_text.append(f"T+{timestamp_sec:.2f}s")
        if target_class:
            header_text.append(f"SEARCH TARGET: {target_class.upper()}")

        if header_text:
            text = " | ".join(header_text)
            cv2.rectangle(annotated, (8, 8), (min(500, int(len(text) * 12 + 20)), 36), (20, 20, 20), -1)
            cv2.putText(
                annotated,
                text,
                (14, 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 200),
                1,
                cv2.LINE_AA
            )

        if event_tag:
            # Draw event banner at bottom with prominent target highlight tag
            h, w = annotated.shape[:2]
            cv2.rectangle(annotated, (0, h - 38), (w, h), (15, 20, 80), -1)
            cv2.line(annotated, (0, h - 38), (w, h - 38), (30, 30, 235), 2)
            event_display = f"EVENT: {event_tag}"
            if target_class:
                event_display += f" | TARGET ASSET: {target_class.upper()} HIGHLIGHTED"
            cv2.putText(
                annotated,
                event_display,
                (16, h - 14),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )

        return annotated

    @staticmethod
    def save_annotated_frame(annotated_frame: np.ndarray, output_path: str) -> str:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(output_path, annotated_frame)
        return output_path
