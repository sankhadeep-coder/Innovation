import cv2
import numpy as np

# Let's inspect scenario_approach_only:
# Laptop 1 is at x=220..860, y=240..620
# In scenario_approach_only.mp4, person walking to x=170, with width 150 -> right edge is 170+150=320, which physically overlaps x=220 by 100px!
# That is why there was an IoU of 0.134.
# For a true approach-only scenario (person stops 40px away from the laptop boundary without overlapping):
# Laptop left edge is ~220. Person width is 150.
# If person stops at x=30, right edge is 30+150=180 -> edge distance to laptop is 220 - 180 = 40px.
# Edge distance 40px is <= PROXIMITY_PX (120px) -> APPROACH=True, but IoU=0.0 -> PICKUP=False.

cap = cv2.VideoCapture('storage/videos/cctv_laptops_table.mp4')
fps = 30.0
w, h = 1280, 720
bus = cv2.imread('bus.jpg')
person_crop = bus[399:904, 47:239]
pw, ph = 150, 390
person_resized = cv2.resize(person_crop, (pw, ph))

out_approach_only = 'storage/videos/scenario_approach_only.mp4'
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(out_approach_only, fourcc, fps, (w, h))

for f in range(90):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    comp = frame.copy()
    if 15 <= f < 50:
        # Approaches from left (x=-100) to x=30 (edge distance 40px to laptop)
        progress = (f - 15) / 35.0
        px = int(-50 + progress * 80)
        py = 170
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
    elif 50 <= f < 65:
        # Stays at x=30 (40px edge distance) looking at table
        px = 30
        py = 170
        comp[py:py+ph, px:px+pw] = person_resized
    elif 65 <= f < 90:
        # Retreats back to left
        progress = (f - 65) / 25.0
        px = int(30 - progress * 100)
        py = 170
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
    out.write(comp)

out.release()
cap.release()
print('Regenerated scenario_approach_only.mp4 with precise 40px non-overlapping approach.')
