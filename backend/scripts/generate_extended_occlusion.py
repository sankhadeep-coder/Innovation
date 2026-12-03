import cv2
import numpy as np

# SCENARIO: EXTENDED OCCLUSION (>25 frames) with RESPONDING TRACK RESPAWN
# Script:
# Table with laptops.
# f=0..20: Laptop 1 visible (track_id 1).
# f=20..50: Obstacle occludes laptop 1 for 30 consecutive frames (> max_disappeared_frames = 25).
#           Track 1 is permanently deleted by the tracker!
# f=50: Obstacle clears. Person approaches and stands at table (x=280).
# f=52: Laptop 1 re-appears / is re-detected as a BRAND NEW track ID (track_id 3) while person is right next to it!
# f=55..75: Person reaches over and picks up Laptop 1.
# Verification goal:
# Confirm that the stationary respawn check clears the co-located birth tag,
# so the pickup event fires successfully (no false suppression)!

cap = cv2.VideoCapture('storage/videos/cctv_laptops_table.mp4')
fps = 30.0
w, h = 1280, 720
bus = cv2.imread('bus.jpg')
person_crop = bus[399:904, 47:239]
pw, ph = 150, 390
person_resized = cv2.resize(person_crop, (pw, ph))

out_path = 'storage/videos/scenario_extended_occlusion.mp4'
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(out_path, fourcc, fps, (w, h))

for f in range(90):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    comp = frame.copy()
    
    # Extended 30-frame occlusion during f=20..50 (exceeds max_disappeared_frames=25)
    if 20 <= f <= 50:
        cv2.rectangle(comp, (180, 200), (880, 640), (70, 75, 80), -1)
        cv2.putText(comp, "EXTENDED OCCLUSION (>25 FRAMES)", (220, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (220, 220, 220), 2)
        
    if 50 <= f < 65:
        # Person standing near table as occlusion clears
        px = 250
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
    elif 65 <= f < 90:
        # Person picks up the re-acquired laptop
        px = 280
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
        
    out.write(comp)

out.release()
cap.release()
print('Created scenario_extended_occlusion.mp4 with 30-frame occlusion (>25 frames).')
