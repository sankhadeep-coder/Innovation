# SPIDER-TRACKER: WEB-SLINGER CCTV AI
## Complete Project Summary & AI System Briefing

> **File Location:** `C:\Users\mukhe\Downloads\inovation\SUMMARY.md`  
> **Status:** Production-Ready / Fully Verified  
> **Original Name:** VigilTrack | **Theme:** Spider-Man / Stark CCTV Command Center  

---

## 1. PROJECT OVERVIEW & PURPOSE

**Spider-Tracker** is a privacy-first, multi-camera CCTV lost-item tracking and trajectory reconstruction system. It enables campus/facility security administrators and residents to track down misplaced or stolen items (e.g. backpacks, laptops, parcels, bicycles, phones, keys) across overlapping or disjoint camera networks without invasive facial recognition or unbounded manual footage scrubbing.

- **Target Users:** 
  1. *Investigators & Admins:* Scan camera feeds, calibrate sensor clock offsets, inspect multi-camera trajectories, and verify audit logs.
  2. *Residents & Citizens:* Submit natural language lost-item inquiries, upload reference photos, and inspect verified observation timelines.
- **Core Value Proposition:** Reduces hours of manual multi-camera video scanning down to seconds using automated local neural networks while strictly enforcing user privacy and chain-of-custody compliance.

---

## 2. CORE INNOVATIONS & ARCHITECTURAL INVARIANTS

1. **Anonymous Identity Protection:**
   Humans are tracked as transient spatial entities (e.g. `civilian_01`) rather than identified via facial recognition. No biometric profiles or facial crops are ever retained.

2. **Fact vs. Inference Separation (Inviolable Invariant):**
   The report engine enforces a strict mathematical boundary:
   - **Confirmed Facts (`[OBJECT_FIRST_SEEN]`):** Direct sensor detections with bounding boxes and neural confidence scores.
   - **AI Inferences (`[PERSON_PICKS_UP_OBJECT]`):** Higher-level behavioral deductions derived from spatial heuristics and temporal proximity.

3. **Multi-Camera Spatio-Temporal Fusion:**
   Tracks items across multiple disjoint cameras using **ResNet-50 visual feature embeddings** (Re-ID) constrained by **physical transit-time windows** $[T_{\min}, T_{\max}]$ across a graph topology. Non-adjacent cameras cannot be falsely associated.

4. **Cryptographic SHA-256 Audit Trail:**
   Every single CCTV feed access, evidence keyframe inspection, and case query is cryptographically hashed and chained into the **Daily Bugle Audit Log**, ensuring zero-tamper evidentiary compliance.

5. **Stark Command UI & Voice Narration:**
   Designed with a Peter Parker / Stark high-tech aesthetic (light-mode `#EEF4FF`, comic fonts, radar pulses) coupled with a 2-layer Edge-TTS Spider-Man voice narration engine with ambient commentary and volume-ducked event stingers.

6. **Built-in Onboarding Tutorial (Video & Graphic Modes):**
   Includes a live video walkthrough player with chapter jumps, plus a 6-step interactive graphic card tour that auto-presents to new users on startup with a one-click skip option.

---

## 3. TECHNOLOGY STACK

| Component | Technology | Details / Model |
|---|---|---|
| **Backend API** | FastAPI (Python 3.10+) | Uvicorn ASGI server, Pydantic schemas, REST API |
| **Database** | SQLite + SQLAlchemy | `tracking_system.db`, `vigil_track.db` |
| **Object Detection** | YOLO11 (Ultralytics) | `yolo11n.pt` (fast), `yolo11m.pt` (accurate) |
| **Single-Camera Tracking** | ByteTrack | Multi-object tracking with occlusion re-association |
| **Appearance Re-ID** | PyTorch / Torchvision | ResNet-50 visual feature embedding extraction |
| **Frontend Framework** | React 19 + Vite | Fast HMR, Lucide icons, responsive layout |
| **Audio Engine** | HTML5 Audio | 26 Edge-TTS voice clips with auto-ducking manager |
| **Test Suite** | Pytest | 58 unit & integration benchmark tests |

---

## 4. PROJECT FILE STRUCTURE

```text
C:\Users\mukhe\Downloads\inovation\
├── backend\
│   ├── app\
│   │   ├── main.py                  # FastAPI application entry point
│   │   ├── auth\                    # JWT / OAuth2 authentication
│   │   ├── cameras\                 # CCTV registry & millisecond clock offsets
│   │   ├── database\                # SQLAlchemy models & SQLite session
│   │   ├── evidence\                # Keyframe frame extraction & bounding boxes
│   │   ├── governance\              # SHA-256 cryptographic audit logging
│   │   ├── investigations\          # Case management & fusion routers
│   │   │   ├── engine.py            # SingleCameraInvestigationEngine
│   │   │   └── fusion\
│   │   │       ├── engine.py        # MultiCameraFusionEngine (Re-ID)
│   │   │       └── topology.py      # Camera topology graph & transit windows
│   │   └── vision\                  # YOLO11 detector, tracker, interaction heuristics
│   └── tests\                       # 58 automated integration & benchmark tests
├── frontend\
│   ├── src\
│   │   ├── App.jsx                  # Main command center (4 tabs, case HUD)
│   │   ├── TutorialModal.jsx        # Video & 6-step graphic onboarding tutorial
│   │   ├── voiceNarration.js        # Decoupled voice narration manager
│   │   ├── index.css                # CSS custom tokens & animation specs
│   │   └── main.jsx                 # React root mount
│   ├── public\
│   │   ├── tutorial\                # Video walkthrough (.mp4) & screenshots
│   │   ├── spidey\                  # Mascots, comic banners, crests
│   │   └── assets\audio\voice\      # 26 pre-generated Edge-TTS voice MP3s
│   └── dist\                        # Production build output
├── models\                          # YOLO11 weights (yolo11n.pt, yolo11m.pt)
├── storage\                         # Saved videos & keyframe evidence images
├── venv\                            # Dedicated Python virtual environment
├── AI_PROJECT_MEMORY.md             # 777-line authoritative technical specification
├── ARCHITECTURE.md                  # High-level architecture documentation
├── IMPLEMENTATION_PLAN.md           # 5-phase engineering implementation roadmap
├── USER_GUIDE.md                    # Detailed end-user manual
└── run.bat                          # One-click dual-server launcher
```

---

## 5. HOW TO LAUNCH AND RUN

### Option A: One-Click Launcher (Recommended)
Double-click `run.bat` in the root folder, or the Desktop shortcut `Run_Spider_Tracker.bat`.
It automatically launches the backend, the frontend, and opens the browser.

### Option B: Manual Terminal Execution
```powershell
# 1. Start Backend (Terminal 1)
cd C:\Users\mukhe\Downloads\inovation
.\venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# 2. Start Frontend (Terminal 2)
cd C:\Users\mukhe\Downloads\inovation\frontend
npm run dev -- --host 127.0.0.1 --port 5173

# 3. Access in Browser
http://127.0.0.1:5173/
```

### Running Benchmark & Unit Tests
```powershell
cd C:\Users\mukhe\Downloads\inovation
$env:PYTHONPATH="."
.\venv\Scripts\pytest.exe backend/tests/ -v
```

---

## 6. INVIOLABLE RULES FOR ANY AI ASSISTANT WORKING ON THIS PROJECT

1. **Security Context Enforcement:** Never call `SingleCameraInvestigationEngine` or `MultiCameraFusionEngine` directly without passing a verified `SecurityContext`. Direct script audit-bypasses are strictly rejected.
2. **Fact vs. Inference Invariant:** Never collapse AI deductions into confirmed observations in the database schema or UI reports.
3. **Ethics Text Invariance:** Never remove or modify the Peter Parker Code of Ethics disclaimer banner.
4. **Theme Preservation:** Maintain the Stark/Parker light-mode design tokens (`#EEF4FF` background, `#FFFFFF` cards, `#172033` typography). Do not revert to dark backgrounds.
5. **Silent Audio Fallback:** Any audio narration trigger must catch rejections silently (`catch(() => {})`) to comply with browser autoplay policies.
