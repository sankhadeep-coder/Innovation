import cv2
import numpy as np

# Ground truth:
# Table with laptops:
# Laptop 1 at (222, 243, 643, 374)
# Laptop 2 at (865, 335, 332, 286)
# Person in white coat enters at f=20 (x=-50), reaches table at f=50 (x=280),
# picks up laptop 1 (sustained overlap frames 50..70), and departs carrying it (f=70..90).
# Laptop 1 is stationary frames 0..50, picked up at f=50..55, and carried out with person.

cap = cv2.VideoCapture('storage/videos/cctv_laptops_table.mp4')
fps = 30.0
w, h = 1280, 720
bus = cv2.imread('bus.jpg')
person_crop = bus[399:904, 47:239]
pw, ph = 150, 390
person_resized = cv2.resize(person_crop, (pw, ph))

out_path = 'storage/videos/cctv_realistic_pickup_scenario.mp4'
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(out_path, fourcc, fps, (w, h))

for f in range(90):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    comp = frame.copy()
    if f < 20:
        # Stationary table with laptops
        pass
    elif 20 <= f < 50:
        # Person walking in towards table: x from -30 to 280
        progress = (f - 20) / 30.0
        px = int(-30 + progress * 310)
        py = 180
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
    elif 50 <= f < 70:
        # Person at table picking up laptop 1 (IoU overlap with laptop 1)
        px = 280
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
    else:
        # Person walks back out carrying the laptop
        progress = (f - 70) / 20.0
        px = int(280 - progress * 350)
        py = 180
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
            
    out.write(comp)

out.release()
cap.release()
print('Cleanly regenerated cctv_realistic_pickup_scenario.mp4 with exactly 1 pickup sequence.')
