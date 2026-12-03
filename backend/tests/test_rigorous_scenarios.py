import pytest
import cv2
from pathlib import Path
from backend.app.vision.detection.yolo_detector import YOLODetector
from backend.app.vision.tracking.tracker import SingleCameraTracker
from backend.app.vision.interactions.heuristic import RuleBasedInteractionDetector

# Rigorous 10-Scenario CCTV Benchmark with Exact-Count Assertions
# Columns: (ID, VideoPath, Classes, ExpPickups, ExpApproaches, ExpPutdowns, ExpLastSeen)
BENCHMARK_SCENARIOS = [
    (
        "S1_REALISTIC_PICKUP",
        "storage/videos/cctv_realistic_pickup_scenario.mp4",
        ["laptop", "person"],
        1,  # expected_pickups
        1,  # expected_approaches
        0,  # expected_putdowns
        1   # expected_last_seen (picked up laptop carried out of camera sight)
    ),
    (
        "S2_NO_PICKUP_NEGATIVE",
        "storage/videos/scenario_no_pickup_passby.mp4",
        ["laptop", "person"],
        0,
        0,
        0,
        0   # object remains stationary on desk throughout
    ),
    (
        "S3_APPROACH_ONLY_NEGATIVE",
        "storage/videos/scenario_approach_only.mp4",
        ["laptop", "person"],
        0,
        1,
        0,
        0   # object remains on desk after person leaves
    ),
    (
        "S4_STATIONARY_TABLE",
        "storage/videos/cctv_laptops_table.mp4",
        ["laptop", "person"],
        0,
        0,
        0,
        0   # no departure, surveillance continues uninterrupted
    ),
    (
        "S5_TRANSIT_PASSENGERS",
        "storage/videos/cctv_people_counting.mp4",
        ["person", "backpack", "handbag", "suitcase"],
        0,
        0,
        0,
        0   # carried luggage arrives and leaves with owner; no scene object lost
    ),
    (
        "S6_BRIEF_OCCLUSION",
        "storage/videos/scenario_occlusion.mp4",
        ["laptop", "person"],
        1,
        1,
        0,
        0   # pickup occurs while person remains in frame through end of clip
    ),
    (
        "S7_PUT_DOWN",
        "storage/videos/scenario_put_down.mp4",
        ["laptop", "person"],
        1,
        1,
        1,
        0   # object was deposited onto surface, remains visible in scene
    ),
    (
        "S8_DECOY_MULTI_OBJECT",
        "storage/videos/scenario_decoy_multi_object.mp4",
        ["laptop", "person"],
        1,
        1,
        0,
        1   # target laptop was carried away; adjacent decoy laptop remains on table
    ),
    (
        "S9_TWO_PERSON_INTERACTION",
        "storage/videos/scenario_two_person_interaction.mp4",
        ["laptop", "person"],
        1,
        1,
        1,
        0   # object was placed down by Person 1, remains on surface
    ),
    (
        "S10_EXTENDED_OCCLUSION",
        "storage/videos/scenario_extended_occlusion.mp4",
        ["laptop", "person"],
        1,
        1,
        0,
        0   # target laptop picked up while person is in scene at end of clip
    ),
    (
        "S11_AMBIGUOUS_DEPARTURE",
        "storage/videos/scenario_ambiguous_departure.mp4",
        ["laptop", "person"],
        0,  # Pickups: 0 (Visual ambiguity / arm shadow without confirmed pickup)
        1,  # Approaches: 1 (Person approached within boundary threshold)
        0,  # Putdowns: 0
        0   # LastSeen: 0 (Laptop was not carried away, remains on table)
    )
]

@pytest.mark.parametrize("model_name", ["yolo11n.pt", "yolo11m.pt"])
@pytest.mark.parametrize(
    "scenario_id,video_path,target_classes,exp_pickups,exp_approaches,exp_putdowns,exp_last_seen",
    BENCHMARK_SCENARIOS
)
def test_interaction_heuristic_rigorous_benchmark(
    model_name: str,
    scenario_id: str,
    video_path: str,
    target_classes: list,
    exp_pickups: int,
    exp_approaches: int,
    exp_putdowns: int,
    exp_last_seen: int
):
    """
    Permanent regression test suite running all 10 CCTV test scenarios against both yolo11n and yolo11m.
    Asserts exact counts on Approach, Pickup, Put-Down, and Last-Seen events.
    Guarantees that no future heuristic change can reintroduce:
      - S1 spurious put-down events
      - S5 false-positive pickups on carried luggage
      - S8 ambiguous multi-object double pickups
      - S10 extended occlusion track respawn pickup suppression
      - Silent breakage of OBJECT_LAST_SEEN keyframe logging
    """
    assert Path(video_path).exists(), f"Video file {video_path} must exist on disk"
    
    detector = YOLODetector(model_path=model_name, conf_threshold=0.35, device="cuda")
    tracker = SingleCameraTracker()
    interactor = RuleBasedInteractionDetector(
        proximity_threshold_px=130.0,
        pickup_iou_threshold=0.12,
        min_sustained_frames=3
    )

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_idx = 0
    all_events = []

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        frame_idx += 1

        boxes = detector.detect(frame, target_classes=target_classes)
        tracked = tracker.update(boxes, frame, frame_idx, frame_idx / fps)
        objs = [t for t in tracked if t.class_name != "person"]
        persons = [t for t in tracked if t.class_name == "person"]

        evs = interactor.detect_interactions(objs, persons, frame_idx, frame_idx / fps)
        all_events.extend(evs)

    cap.release()

    pickups = [e for e in all_events if e["event_type"] == "PERSON_PICKS_UP_OBJECT"]
    approaches = [e for e in all_events if e["event_type"] == "PERSON_APPROACHES_OBJECT"]
    putdowns = [e for e in all_events if e["event_type"] == "OBJECT_PLACED_DOWN"]
    lasts = [e for e in all_events if e["event_type"] == "OBJECT_LAST_SEEN"]

    # Hard CI assertions with explicit failure diagnostic messages
    assert len(pickups) == exp_pickups, (
        f"[{model_name} | {scenario_id}] Exact pickup count mismatch: "
        f"expected {exp_pickups}, found {len(pickups)}: {pickups}"
    )
    assert len(approaches) == exp_approaches, (
        f"[{model_name} | {scenario_id}] Exact approach count mismatch: "
        f"expected {exp_approaches}, found {len(approaches)}: {approaches}"
    )
    assert len(putdowns) == exp_putdowns, (
        f"[{model_name} | {scenario_id}] Exact put-down count mismatch: "
        f"expected {exp_putdowns}, found {len(putdowns)}: {putdowns}"
    )
    assert len(lasts) == exp_last_seen, (
        f"[{model_name} | {scenario_id}] Exact last-seen count mismatch: "
        f"expected {exp_last_seen}, found {len(lasts)}: {lasts}"
    )
