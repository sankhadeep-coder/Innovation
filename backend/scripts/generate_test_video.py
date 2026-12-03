import cv2
import numpy as np
from pathlib import Path

def generate_corridor_scenario(output_path: str, duration_sec: int = 6, fps: int = 20):
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    width, height = 640, 480
    total_frames = duration_sec * fps

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    # Corridor floor & wall colors
    floor_color = (60, 60, 65)
    wall_color = (140, 140, 145)
    door_color = (80, 50, 40)

    # Stationary parcel position (center corridor)
    parcel_w, parcel_h = 45, 35
    parcel_x, parcel_y = 290, 320

    # Person trajectory
    # Frames 0 to 30: person not present
    # Frames 30 to 65: person walks from x=50 to x=270 (approaches parcel)
    # Frames 65 to 85: person at parcel (pickup)
    # Frames 85 to 120: person carries parcel from x=270 to x=580 (exits)
    
    person_w, person_h = 60, 140

    for f in range(total_frames):
        # Draw background corridor
        frame = np.full((height, width, 3), wall_color, dtype=np.uint8)
        # Floor perspective
        cv2.rectangle(frame, (0, 240), (width, height), floor_color, -1)
        # Doors on walls
        cv2.rectangle(frame, (100, 120), (160, 260), door_color, -1)
        cv2.rectangle(frame, (480, 120), (540, 260), door_color, -1)
        # Floor baseboard
        cv2.line(frame, (0, 240), (width, 240), (30, 30, 30), 2)

        person_visible = False
        px, py = 0, 0
        carrying = False

        if f < 25:
            # Only parcel on floor
            pass
        elif 25 <= f < 60:
            # Person approaches
            person_visible = True
            progress = (f - 25) / 35.0
            px = int(50 + progress * 220)
            py = 220
        elif 60 <= f < 80:
            # Person at parcel (pickup interaction)
            person_visible = True
            px = 270
            py = 220
            carrying = True
        else:
            # Person carries parcel away
            person_visible = True
            progress = (f - 80) / 40.0
            px = int(270 + progress * 320)
            py = 220
            carrying = True
            # Parcel moves along with person
            parcel_x = px + 15
            parcel_y = py + 60

        # Draw parcel (brown box with tape)
        if not carrying or (carrying and px < width - 20):
            cv2.rectangle(frame, (parcel_x, parcel_y), (parcel_x + parcel_w, parcel_y + parcel_h), (40, 100, 160), -1)
            cv2.rectangle(frame, (parcel_x, parcel_y), (parcel_x + parcel_w, parcel_y + parcel_h), (20, 60, 100), 2)
            cv2.line(frame, (parcel_x + parcel_w // 2, parcel_y), (parcel_x + parcel_w // 2, parcel_y + parcel_h), (100, 180, 220), 2)

        # Draw person (head + torso + legs)
        if person_visible and px < width:
            # Head
            cv2.circle(frame, (px + person_w // 2, py + 20), 18, (180, 190, 210), -1)
            # Torso (jacket)
            cv2.rectangle(frame, (px + 10, py + 38), (px + person_w - 10, py + 95), (140, 70, 40), -1)
            # Legs
            cv2.rectangle(frame, (px + 12, py + 95), (px + 26, py + person_h), (50, 40, 35), -1)
            cv2.rectangle(frame, (px + person_w - 26, py + 95), (px + person_w - 12, py + person_h), (50, 40, 35), -1)

        out.write(frame)

    out.release()
    print(f"Generated synthetic test CCTV video: {output_path} ({total_frames} frames)")

if __name__ == "__main__":
    target = "storage/videos/test_cctv_corridor.mp4"
    generate_corridor_scenario(target)
