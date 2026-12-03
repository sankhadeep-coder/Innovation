import cv2
import time
from backend.app.vision.detection.yolo_detector import YOLODetector
from backend.app.vision.tracking.tracker import SingleCameraTracker
from backend.app.vision.interactions.heuristic import RuleBasedInteractionDetector

# Fixed thresholds across ALL scenarios:
PROXIMITY_PX = 130.0
PICKUP_IOU = 0.12
MIN_SUSTAINED_FRAMES = 3

scenarios = [
    {
        'id': 'S1_REALISTIC_PICKUP',
        'name': 'Direct Interaction & Pickup Scenario',
        'path': 'storage/videos/cctv_realistic_pickup_scenario.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 1,
        'expected_approach': 1,
        'expected_putdown': 0
    },
    {
        'id': 'S2_NO_PICKUP_NEGATIVE',
        'name': 'Negative Control: Background Passerby (No Interaction, No Pickup)',
        'path': 'storage/videos/scenario_no_pickup_passby.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 0,
        'expected_approach': 0,
        'expected_putdown': 0
    },
    {
        'id': 'S3_APPROACH_ONLY_NEGATIVE',
        'name': 'Negative Control: Approach Only (Turns Back, No Pickup)',
        'path': 'storage/videos/scenario_approach_only.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 0,
        'expected_approach': 1,
        'expected_putdown': 0
    },
    {
        'id': 'S4_STATIONARY_TABLE',
        'name': 'Stationary Objects Surveillance (cctv_laptops_table.mp4)',
        'path': 'storage/videos/cctv_laptops_table.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 0,
        'expected_approach': 0,
        'expected_putdown': 0
    },
    {
        'id': 'S5_TRANSIT_PASSENGERS',
        'name': 'Active Transit Foot Traffic (cctv_people_counting.mp4)',
        'path': 'storage/videos/cctv_people_counting.mp4',
        'classes': ['person', 'backpack', 'handbag', 'suitcase'],
        'expected_pickups': 0,
        'expected_approach': 0,
        'expected_putdown': 0
    },
    {
        'id': 'S6_BRIEF_OCCLUSION',
        'name': 'Brief Occlusion (14 Frames < max_disappeared=25) with Pickup',
        'path': 'storage/videos/scenario_occlusion.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 1,
        'expected_approach': 1,
        'expected_putdown': 0
    },
    {
        'id': 'S7_PUT_DOWN',
        'name': 'Object Placed Down / Deposited on Table',
        'path': 'storage/videos/scenario_put_down.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 1,
        'expected_approach': 1,
        'expected_putdown': 1
    },
    {
        'id': 'S8_DECOY_MULTI_OBJECT',
        'name': 'Decoy Scenario: Two Similar Objects, One Picked Up',
        'path': 'storage/videos/scenario_decoy_multi_object.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 1,
        'expected_approach': 1,
        'expected_putdown': 0
    },
    {
        'id': 'S9_TWO_PERSON_INTERACTION',
        'name': 'Multi-Person Scenario: Bystander + Interactor',
        'path': 'storage/videos/scenario_two_person_interaction.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 1,
        'expected_approach': 1,
        'expected_putdown': 1
    },
    {
        'id': 'S10_EXTENDED_OCCLUSION',
        'name': 'Extended Occlusion (30 Frames > max_disappeared=25) with Track Respawn & Pickup',
        'path': 'storage/videos/scenario_extended_occlusion.mp4',
        'classes': ['laptop', 'person'],
        'expected_pickups': 1,
        'expected_approach': 1,
        'expected_putdown': 0
    }
]

for model_name in ['yolo11n.pt', 'yolo11m.pt']:
    print(f"\n======================================================")
    print(f"=== BENCHMARKING MODEL: {model_name} (CUDA / GPU) ===")
    print(f"======================================================")
    detector = YOLODetector(model_path=model_name, device='cuda')
    
    for sc in scenarios:
        cap = cv2.VideoCapture(sc['path'])
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        tracker = SingleCameraTracker()
        interactor = RuleBasedInteractionDetector(
            proximity_threshold_px=PROXIMITY_PX,
            pickup_iou_threshold=PICKUP_IOU,
            min_sustained_frames=MIN_SUSTAINED_FRAMES
        )
        
        frame_idx = 0
        all_events = []
        frame_times = []
        total_dets = 0
        
        t0 = time.time()
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            t_f0 = time.time()
            
            boxes = detector.detect(frame, target_classes=sc['classes'])
            total_dets += len(boxes)
            
            tracked = tracker.update(boxes, frame, frame_idx, frame_idx / fps)
            objs = [t for t in tracked if t.class_name != 'person']
            persons = [t for t in tracked if t.class_name == 'person']
            
            evs = interactor.detect_interactions(objs, persons, frame_idx, frame_idx / fps)
            all_events.extend(evs)
            
            frame_times.append(time.time() - t_f0)
            
        tot_time = time.time() - t0
        cap.release()
        
        pickups = [e for e in all_events if e['event_type'] == 'PERSON_PICKS_UP_OBJECT']
        approaches = [e for e in all_events if e['event_type'] == 'PERSON_APPROACHES_OBJECT']
        putdowns = [e for e in all_events if e['event_type'] == 'OBJECT_PLACED_DOWN']
        first_seens = [e for e in all_events if e['event_type'] == 'OBJECT_FIRST_SEEN']
        
        avg_ms = (sum(frame_times) / len(frame_times) * 1000) if frame_times else 0.0
        fps_measured = (frame_idx / tot_time) if tot_time > 0 else 0.0
        
        pickup_pass = len(pickups) == sc['expected_pickups']
        approach_pass = len(approaches) == sc['expected_approach']
        putdown_pass = len(putdowns) == sc['expected_putdown']
        
        sc_id = sc['id']
        sc_name = sc['name']
        print(f"\nScenario: [{sc_id}] {sc_name}")
        print(f"  Resolution: {w}x{h}, Frames: {frame_idx}, Duration: {frame_idx/fps:.2f}s")
        print(f"  Total Time: {tot_time:.3f}s | Avg Frame Latency: {avg_ms:.2f}ms | Throughput: {fps_measured:.2f} FPS")
        print(f"  Detections: {total_dets} | Active Tracks: {tracker.next_track_id - 1}")
        print(f"  Events Summary: FIRST_SEEN={len(first_seens)}, APPROACH={len(approaches)}, PICKUP={len(pickups)}, PUTDOWN={len(putdowns)}")
        appr_tag = 'PASS' if approach_pass else 'FAIL'
        pick_tag = 'PASS' if pickup_pass else 'FAIL'
        put_tag = 'PASS' if putdown_pass else 'FAIL'
        print(f"  Exact Validation: Appr={len(approaches)}/{sc['expected_approach']} [{appr_tag}] | Pick={len(pickups)}/{sc['expected_pickups']} [{pick_tag}] | PutDown={len(putdowns)}/{sc['expected_putdown']} [{put_tag}]")
