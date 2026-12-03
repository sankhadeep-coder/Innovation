import asyncio
import os
import shutil
import edge_tts

# Layer 1 - Event Stingers
EVENT_STINGERS = {
    "object_first_seen.mp3": "Target spotted, starting to track it.",
    "person_approaches_object.mp3": "Someone's closing in on it.",
    "person_picks_up_object.mp3": "Looks like it just got picked up.",
    "person_carries_object.mp3": "It's on the move, someone's carrying it.",
    "object_placed_down.mp3": "Set back down, still in the picture.",
    "object_transferred.mp3": "Changed hands, new person's got it now.",
    "person_exits_with_object.mp3": "Heads up, they're leaving the frame with it.",
    "object_last_seen.mp3": "That's the last clean look we've got.",
    "object_disappears.mp3": "It's gone from view, can't say why yet.",
    "investigation_queued.mp3": "Case is queued, I'm on it.",
    "investigation_complete_clear.mp3": "All clear, nothing suspicious here.",
    "investigation_complete_found.mp3": "Got some leads, check the timeline.",
    "tracking_lost.mp3": "Lost the trail, can't confirm what happened next.",
    "cross_camera_match.mp3": "Got a match on the next camera, following the trail.",
    "error_processing_failed.mp3": "Something snagged, this one didn't process. Try again.",
}

# Layer 2 - Ambient Narration
AMBIENT_NARRATION = {
    "ambient_parsing_1.mp3": "Let me figure out what we're looking for...",
    "ambient_parsing_2.mp3": "Piecing together the details...",
    "ambient_scanning_1.mp3": "Scanning the feed...",
    "ambient_scanning_2.mp3": "Eyes on the footage...",
    "ambient_scanning_3.mp3": "Working through the frames...",
    "ambient_correlating_1.mp3": "Checking the next camera...",
    "ambient_correlating_2.mp3": "Cross-referencing the cameras...",
    "ambient_building_report_1.mp3": "Putting the pieces together...",
    "ambient_building_report_2.mp3": "Building out the timeline...",
    "ambient_long_wait_1.mp3": "Still on it, this one's taking a bit...",
    "ambient_long_wait_2.mp3": "Hang tight, still tracking...",
}

VOICE = "en-US-AndrewNeural"
RATE = "+6%"
PITCH = "+3Hz"

OUT_DIRS = [
    r"c:\Users\mukhe\Downloads\inovation\frontend\public\assets\audio\voice",
    r"c:\Users\mukhe\Downloads\inovation\assets\audio\voice",
]

async def generate_file(filename, text):
    primary_dir = OUT_DIRS[0]
    out_path = os.path.join(primary_dir, filename)
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    await communicate.save(out_path)
    print(f"Generated: {filename} -> {text}")
    for other_dir in OUT_DIRS[1:]:
        other_path = os.path.join(other_dir, filename)
        shutil.copyfile(out_path, other_path)

async def main():
    for d in OUT_DIRS:
        os.makedirs(d, exist_ok=True)
    
    all_items = list(EVENT_STINGERS.items()) + list(AMBIENT_NARRATION.items())
    for filename, text in all_items:
        await generate_file(filename, text)
    
    print(f"\nSuccessfully generated all {len(all_items)} voice line MP3s!")

if __name__ == "__main__":
    asyncio.run(main())
