import cv2
import numpy as np

cap = cv2.VideoCapture('storage/videos/cctv_laptops_table.mp4')
fps = 30.0
w, h = 1280, 720
bus = cv2.imread('bus.jpg')
person_crop = bus[399:904, 47:239]
pw, ph = 150, 390
person_resized = cv2.resize(person_crop, (pw, ph))

# ----------------------------------------------------
# 1. SCENARIO: PUT-DOWN (OBJECT_PLACED_DOWN)
# Script:
# f=0..20: Table with laptop 2 on right. Person enters from left carrying laptop 1 (x=-30..220).
# f=20..45: Person reaches table, places laptop 1 down at (222, 243) (co-located f=20..45).
# f=45..55: Person transitions and steps away from table.
# f=55..90: Person exits frame to left. Laptop 1 remains stationary on the table!
# Expected: OBJECT_PLACED_DOWN = 1, PICKUP = 0 (object entered with person).
# ----------------------------------------------------
out_putdown = 'storage/videos/scenario_put_down.mp4'
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(out_putdown, fourcc, fps, (w, h))

for f in range(90):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    comp = frame.copy()
    if f < 20:
        # Person enters from left
        progress = f / 20.0
        px = int(-50 + progress * 270)
        py = 180
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
    elif 20 <= f < 50:
        # Person at table putting down object
        px = 220
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
    elif 50 <= f < 80:
        # Person steps away and retreats to left; object remains on table
        progress = (f - 50) / 30.0
        px = int(220 - progress * 320)
        py = 180
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
    else:
        # Person completely gone, object stationary on table
        pass
    out.write(comp)
out.release()
print('Created scenario_put_down.mp4')

# ----------------------------------------------------
# 2. SCENARIO: OCCLUSION (Temporary tracker occlusion of target)
# Script:
# Table with laptops.
# f=0..30: Laptop 1 visible.
# f=30..45: A large occlusion card/person walks past, fully occluding laptop 1 for 15 frames (within max_disappeared_frames=25).
# f=45..70: Person approaches laptop 1.
# f=70..90: Person picks up laptop 1.
# Expected: Track ID preserved across the 15-frame occlusion, exactly 1 pickup detected!
# ----------------------------------------------------
out_occlusion = 'storage/videos/scenario_occlusion.mp4'
out = cv2.VideoWriter(out_occlusion, fourcc, fps, (w, h))
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

for f in range(90):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    comp = frame.copy()
    
    # Occlusion of laptop 1 during frames 28..42 (14 frames)
    if 28 <= f <= 42:
        # Draw an opaque obstacle / divider covering laptop 1 [222..865, 243..617]
        cv2.rectangle(comp, (180, 200), (880, 640), (70, 75, 80), -1)
        cv2.putText(comp, "TEMPORARY OBSTACLE / OCCLUSION", (250, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (220, 220, 220), 2)
        
    if 45 <= f < 65:
        # Person approaches after occlusion clears
        progress = (f - 45) / 20.0
        px = int(-30 + progress * 310)
        py = 180
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
    elif 65 <= f < 90:
        # Person picks up laptop 1
        px = 280
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
        
    out.write(comp)
out.release()
print('Created scenario_occlusion.mp4')

# ----------------------------------------------------
# 3. SCENARIO: DECOY (Two visually similar objects in scene)
# Script:
# Table has TWO laptops (Laptop 1 on left, Laptop 2 on right).
# Person enters, walks right past Laptop 1, and picks up Laptop 2 (decoy target).
# Expected: Both candidates tracked independently; exactly 1 approach and 1 pickup on Laptop 2,
# while Laptop 1 remains stationary and undisturbed!
# ----------------------------------------------------
out_decoy = 'storage/videos/scenario_decoy_multi_object.mp4'
out = cv2.VideoWriter(out_decoy, fourcc, fps, (w, h))
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

for f in range(90):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    comp = frame.copy()
    
    if 15 <= f < 50:
        # Person enters and walks past laptop 1 towards laptop 2 (x=865)
        progress = (f - 15) / 35.0
        px = int(300 + progress * 500) # reaches x=800 (right near laptop 2 at x=865)
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
    elif 50 <= f < 70:
        # Person at laptop 2 picking it up
        px = 800
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
    elif 70 <= f < 90:
        # Person departs to the right carrying laptop 2
        progress = (f - 70) / 20.0
        px = int(800 + progress * 400)
        py = 180
        if px < w:
            comp[py:py+ph, px:min(w, px+pw)] = person_resized[:, :min(pw, w - px)]
            
    out.write(comp)
out.release()
print('Created scenario_decoy_multi_object.mp4')

# ----------------------------------------------------
# 4. SCENARIO: TWO-PERSON CO-PRESENCE (Multi-person pair scoping)
# Script:
# Person 1 stands near table on right (bystander at x=650, edge dist ~60px from laptop 1).
# Person 2 enters from left (x=-50..280), approaches laptop 1, and picks it up!
# Expected: Tests pair-scoping: Person 1's presence does NOT block Person 2 from picking up Laptop 1.
# Exactly 1 pickup by Person 2!
# ----------------------------------------------------
out_two_person = 'storage/videos/scenario_two_person_interaction.mp4'
out = cv2.VideoWriter(out_two_person, fourcc, fps, (w, h))
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

person_bystander = cv2.resize(bus[370:780, 270:420], (130, 360))
pbw, pbh = 130, 360

for f in range(90):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    comp = frame.copy()
    
    # Bystander (Person 1) standing at x=680, y=180 throughout frames 0..90
    comp[180:180+pbh, 680:680+pbw] = person_bystander
    
    if 20 <= f < 50:
        # Person 2 enters from left
        progress = (f - 20) / 30.0
        px = int(-30 + progress * 310)
        py = 180
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
    elif 50 <= f < 75:
        # Person 2 picks up laptop 1
        px = 280
        py = 180
        comp[py:py+ph, px:px+pw] = person_resized
    elif 75 <= f < 90:
        # Person 2 exits
        progress = (f - 75) / 15.0
        px = int(280 - progress * 350)
        py = 180
        if px + pw > 0:
            comp[py:py+ph, max(0, px):px+pw] = person_resized[:, max(0, -px):]
            
    out.write(comp)
out.release()
print('Created scenario_two_person_interaction.mp4')
cap.release()
