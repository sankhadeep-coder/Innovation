# AI_PROJECT_MEMORY.md: AI HANDOFF & TECHNICAL SYSTEM REFERENCE

> **Primary Directive for AI Agents:**  
> Read this document first. It contains the complete, authoritative, and implementation-verified context of the entire **Spider-Tracker: Web-Slinger CCTV AI** codebase (architecture, backend services, vision/fusion pipelines, database schemas, frontend interactions, audio narration system, styling tokens, APIs, and security requirements). You can execute, debug, extend, and explain this project without needing external files or reverse-engineering.

---

## TABLE OF CONTENTS
1. [Project Overview](#1-project-overview)
2. [Complete Project Structure](#2-complete-project-structure)
3. [Application Architecture & Data Flow](#3-application-architecture--data-flow)
4. [Every Page / Tab / Screen](#4-every-page--tab--screen)
5. [Complete User Interaction Map](#5-complete-user-interaction-map)
6. [Button-by-Button Documentation](#6-button-by-button-documentation)
7. [Forms & User Inputs](#7-forms--user-inputs)
8. [Modals, Popups & Drawers](#8-modals-popups--drawers)
9. [API Endpoint Documentation](#9-api-endpoint-documentation)
10. [Backend Functions & Core Classes](#10-backend-functions--core-classes)
11. [Database Schema & Persistent Storage](#11-database-schema--persistent-storage)
12. [AI, Computer Vision & Re-ID Components](#12-ai-computer-vision--re-id-components)
13. [Configuration & Environment Variables](#13-configuration--environment-variables)
14. [Dependencies & Libraries](#14-dependencies--libraries)
15. [Current Functionality Status Matrix](#15-current-functionality-status-matrix)
16. [Known Issues, Potential Edge Cases & Limitations](#16-known-issues-potential-edge-cases--limitations)
17. [Recent Changes & Architectural Decisions](#17-recent-changes--architectural-decisions)
18. [UI Design System & Styling Conventions](#18-ui-design-system--styling-conventions)
19. [Responsive Behavior & Layout Rules](#19-responsive-behavior--layout-rules)
20. [End-to-End User Workflows](#20-end-to-end-user-workflows)
21. [Dependency & Connection Topology](#21-dependency--connection-topology)
22. [How to Run the Project](#22-how-to-run-the-project)
23. [Testing Strategy & Test Suite](#23-testing-strategy--test-suite)
24. [AI Modification & Safe Extension Guidelines](#24-ai-modification--safe-extension-guidelines)
25. [AI Troubleshooting Guide](#25-ai-troubleshooting-guide)
26. [AI Quick Context (Executive Summary)](#26-ai-quick-context)

---

## 1. PROJECT OVERVIEW

- **Project Name:** Spider-Tracker: Web-Slinger CCTV AI (formerly VigilTrack)
- **Primary Purpose:** Privacy-first, multi-camera CCTV lost-item tracking and trajectory reconstruction system. It enables authorized campus/facility investigators and building residents to locate lost items (backpacks, laptops, parcels, bicycles, phones, etc.) across overlapping or disjoint camera networks without facial recognition, personal identity capture, or unbounded manual footage scanning.
- **Target Users:**
  1. *Investigators & Security Admins:* Full access to scan camera feeds, calibrate sensor topologies, review audit logs, and trigger multi-camera spatio-temporal fusion.
  2. *Residents / Citizens:* Can query for lost items, specify last-seen parameters, upload visual reference photos, and inspect verified observation timelines.
- **Core Problem Solved:**
  - Finding lost items in multi-camera facilities typically requires hours of manual scrubbing across desynchronized camera feeds.
  - Conventional automated approaches risk severe privacy violations by recording faces or tracking human identities indefinitely.
  - **Spider-Tracker's Solution:** Anonymous tracking (e.g., `civilian_01`), strict separation between **Confirmed Facts** (`[OBJECT_FIRST_SEEN]`) and **AI Inferences** (`[PERSON_PICKS_UP_OBJECT]`), cryptographic tamper-proof SHA-256 audit logging of every query and frame view, and spatio-temporal topological constraints preventing phantom tracking associations.
- **Current Development Status:** Fully functional, end-to-end operational in development and staging. Single-camera analytics (Phases 1–3), multi-camera fusion with Re-ID (Phase 4), empirical benchmark suite with 11 scenarios (Phase 5), light-mode Spider-Man/Stark command center UI with hardware-accelerated animations, and a two-layer voice narration engine are all implemented and verified.
- **Technology Stack:**
  - **Frontend:** React 19, Vite 8, Lucide React icons, Native HTML5 Audio, Vanilla CSS design tokens with hardware-accelerated transforms.
  - **Backend:** Python 3.10+, FastAPI, Uvicorn, SQLAlchemy ORM, Pydantic v2.
  - **Computer Vision & AI:** Ultralytics YOLO11 (`yolo11n.pt` / `yolo11m.pt`), PyTorch 2.12+, Torchvision ResNet-50 visual feature extractor (512-dim embedding), OpenCV (`cv2`), Hungarian/IoU byte-tracker.
  - **Voice Narration:** Microsoft Edge Neural TTS (`edge-tts`, voice `en-US-AndrewNeural`).
  - **Database:** SQLite via SQLAlchemy (`tracking_system.db`).
  - **Storage:** Local filesystem hierarchy for uploaded videos (`storage/videos/`) and annotated keyframe crops (`storage/evidence/keyframes/`).
  - **Authentication:** OAuth2 password flow with JWT bearer tokens (`HS256`).

---

## 2. COMPLETE PROJECT STRUCTURE

```text
c:\Users\mukhe\Downloads\inovation\
├── AI_PROJECT_MEMORY.md               # [THIS FILE] Primary AI handoff & technical system reference
├── ARCHITECTURE.md                    # Core architecture design spec and invariants
├── IMPLEMENTATION_PLAN.md             # Multi-phase execution roadmap
├── PHASE4_AUDIT.md                    # Security audit and direct instantiation fix report
├── PHASE5_VALIDATION.md               # Multi-camera fusion benchmark report (11 scenarios)
├── REAL_CCTV_VALIDATION.md            # S11 edge-case empirical report (ambiguous departure)
├── generate_spidey_voice.py           # Edge-TTS script generating all 26 voice line MP3s
├── yolo11n.pt                         # YOLO11 Nano model weights (5.6 MB)
├── yolo11m.pt                         # YOLO11 Medium model weights (40.7 MB)
│
├── backend/                           # Python FastAPI application root
│   ├── app/
│   │   ├── main.py                    # Application entrypoint, CORS, router mounting, /api/health
│   │   ├── auth/                      # Authentication & RBAC subsystem
│   │   │   ├── router.py              # /api/auth/login, /api/auth/register, /api/auth/me
│   │   │   ├── schemas.py             # UserCreate, UserResponse, Token schemas
│   │   │   └── security.py            # Password hashing (bcrypt) and JWT encode/decode
│   │   ├── cameras/                   # Camera registry & topological calibration
│   │   │   ├── router.py              # /api/cameras (GET, POST), /api/cameras/{id}
│   │   │   └── schemas.py             # CameraCreate, CameraResponse
│   │   ├── core/                      # Global configuration and security context
│   │   │   ├── config.py              # Paths, database URL, retention policy, JWT settings
│   │   │   └── security_context.py    # Mandated SecurityContext model preventing audit bypass
│   │   ├── database/                  # Persistence layer
│   │   │   ├── models.py              # SQLAlchemy tables (User, Camera, Investigation, Detection, Track, Evidence, Event, AuditLog)
│   │   │   └── session.py             # Engine initialization, SessionLocal dependency
│   │   ├── evidence/                  # Evidence vault & keyframe asset server
│   │   │   └── router.py              # /api/evidence/{id}, /api/evidence/keyframes/{filename}
│   │   ├── governance/                # Compliance, ethics & tamper-proof audit trails
│   │   │   ├── audit.py               # Cryptographic SHA-256 chain log_audit_event()
│   │   │   └── router.py              # /api/governance/audit-logs
│   │   ├── investigations/            # Investigation lifecycle & coordination
│   │   │   ├── engine.py              # SingleCameraInvestigationEngine (orchestrates YOLO, Tracking, Heuristics)
│   │   │   ├── router.py              # /api/investigations (CRUD, process-camera, process-multi-camera, report)
│   │   │   └── schemas.py             # InvestigationCreate, ReportResponse, Timeline schemas
│   │   ├── video/                     # Video ingestion abstraction
│   │   │   ├── file_source.py         # VideoFileSource (frame generator, clock offset normalizer)
│   │   │   └── source.py              # VideoSource base class, VideoFrame, VideoMetadata
│   │   └── vision/                    # Computer vision & Re-ID engine
│   │       ├── base.py                # BoundingBox, FrameDetection data structures
│   │       ├── detection/
│   │       │   └── yolo_detector.py   # YOLODetector wrapper, object category to COCO mapper
│   │       ├── fusion/
│   │       │   ├── engine.py          # MultiCameraFusionEngine (multi-signal spatio-temporal fusion)
│   │       │   └── topology.py        # CameraTopologyGraph, edge travel windows [T_min, T_max]
│   │       ├── interactions/
│   │       │   └── heuristic.py       # RuleBasedInteractionDetector (approach, pickup, handoff, exit)
│   │       ├── reid/
│   │       │   └── extractor.py       # AppearanceFeatureExtractor (ResNet-50 512-dim visual embeddings)
│   │       ├── tracking/
│   │       │   └── tracker.py         # SingleCameraTracker (IoU matching, track debounce, persistence)
│   │       └── visualization/
│   │           └── annotator.py       # FrameAnnotator (draws clean, compliant bounding boxes)
│   ├── scripts/
│   │   ├── generate_test_video.py     # Deterministic synthetic CCTV benchmark video generator
│   │   └── seed_db.py                 # Initial database seeding script (users, sample cameras)
│   └── tests/                         # Pytest automated test suite (58 tests, 9 test suites)
│       ├── test_cctv_upload_workflow.py   # Real CCTV upload & camera association
│       ├── test_generalized_investigation.py # Generalized target tracking across categories
│       ├── test_multi_camera_benchmarks.py # Multi-camera topology & benchmark metrics
│       ├── test_phase1.py             # Auth, camera registry, clock offset, audit logging
│       ├── test_phase2_3.py           # Single-camera tracking, interaction heuristics, timeline
│       ├── test_phase4_fusion.py      # Cross-camera multi-signal association
│       ├── test_phase5_validation.py  # 11-scenario empirical benchmark suite
│       ├── test_rigorous_scenarios.py # Hard boundary edge cases & occlusion tests
│       └── test_video_ingestion.py    # Video file & stream ingestion abstraction tests
│
├── frontend/                          # Vite + React web client
│   ├── index.html                     # HTML root, Google Fonts (Bangers, Orbitron, Inter)
│   ├── package.json                   # React 19, Lucide React, Vite 8, Oxlint
│   ├── vite.config.js                 # Proxy config (/api -> http://127.0.0.1:8000)
│   ├── public/
│   │   ├── favicon.svg                # Spider-Man mask SVG favicon
│   │   ├── spidey/                    # Visual assets
│   │   │   ├── spiderman_avatar.png   # Spider-Man with headphones avatar
│   │   │   ├── spider_crest_final.png # Pristine perched spider crest for header
│   │   │   └── spider_emblem_red.png  # Classic spider emblem for cards and badges
│   │   └── assets/audio/voice/        # 26 normalized voice narration MP3 files
│   └── src/
│       ├── App.jsx                    # Core dashboard, tab router, state management, modal
│       ├── voiceNarration.js          # Two-layer voice narration manager (stingers + ambient loops + ducking)
│       └── index.css                  # Design system tokens, comic typography, hardware animations
│
├── storage/                           # Local filesystem persistent storage
│   ├── evidence/keyframes/            # Saved keyframe images (.jpg)
│   └── videos/                        # Ingested synthetic & CCTV benchmark videos (.mp4)
└── tracking_system.db                 # SQLite database file
```

---

## 3. APPLICATION ARCHITECTURE & DATA FLOW

### The Complete Pipeline Flow:
```mermaid
sequenceDiagram
    autonumber
    actor User as Investigator / Resident
    participant UI as React Frontend (App.jsx)
    participant Voice as Voice Manager (voiceNarration.js)
    participant API as FastAPI Router
    participant Engine as SingleCamera / Fusion Engine
    participant Vision as YOLO11 & ResNet50 & Tracker
    participant DB as SQLite (SQLAlchemy)
    participant FS as Keyframe Vault (storage/)

    User->>UI: Casts New Web Query (Target, Location, Color, Image)
    UI->>Voice: Play "investigation_queued.mp3"
    UI->>API: POST /api/investigations
    API->>DB: Insert Investigation (Status: QUEUED)
    API->>DB: Append SHA-256 Audit Log
    API-->>UI: Investigation ID & Status

    User->>UI: Clicks "Shoot Web: Scan Feed"
    UI->>Voice: Start Ambient Loop ("Scanning the feed...")
    UI->>API: POST /api/investigations/{id}/process-camera/{cam_id}
    API->>Engine: Mandate SecurityContext (role & audit check)
    Engine->>Vision: Read Frames -> YOLO11 Detect -> ByteTracker
    Vision->>Vision: RuleBasedInteractionDetector evaluates heuristics
    Vision->>FS: Save keyframe crops for critical events
    Vision->>DB: Insert Detections, Tracks, Evidence, Events
    Engine->>DB: Transition Investigation Status -> COMPLETED
    Engine->>DB: Write Tamper-Proof Audit Entry
    Engine-->>API: Processing Summary
    API-->>UI: 200 OK
    UI->>Voice: Duck ambient, play Event Stinger ("Target spotted...")
    UI->>API: GET /api/investigations/{id}/timeline
    API-->>UI: Chronological Events (Observed vs Inferred)
    UI->>User: Displays timeline cards with keyframe view modal
```

---

## 4. EVERY PAGE / TAB / SCREEN

The frontend is a unified, reactive Single Page Application (SPA) structured around four primary tabs, a global tactical header, an ethics disclaimer banner, and an evidence keyframe viewer modal.

---

### Global Header (`<header className="hero-header">`)
- **Route:** Persistent across all views.
- **Components:**
  1. *Brand Emblem:* Spider-Man headphones avatar (`/spidey/spiderman_avatar.png`) + Perched Spider graphic (`/spidey/spider_crest_final.png`) positioned atop `SPIDER-TRACKER` text + `WEB-SLINGER CCTV AI` title + Tagline: *"YOUR FRIENDLY NEIGHBORHOOD MULTI-CAMERA ASSET TRACKER!"*.
  2. *Spidey-Sense Pulse Badge:* Continuously emitting dual expanding radar rings (`.spidey-ring-1`, `.spidey-ring-2`) and pulsing red indicator (`⚡ SPIDEY-SENSE TINGLING`).
  3. *Hero Badge:* Displays authenticated user (`HERO: admin (AVENGER)`).
  4. *Voice Mute Toggle:* Interactive button displaying volume icon and `VOICE: ON` (blue border) or `VOICE: MUTED` (red border). Clicking instantly mutes or unmutes both narration layers.

---

### Peter Parker's Code of Ethics Banner
- **Location:** Below header, above tab content.
- **Content:** Mask badge + Red accent border + Verbatim ethics text:
  > *"With great power comes great responsibility!" AI-generated clues must be verified by a real human hero before taking action. People in camera feeds are tracked strictly as anonymous civilians (e.g. civilian_01). No secret identities or facial recognition are ever recorded!*
- **Inviolable Invariant:** This disclaimer text is static and never modified by voice lines or automated scripts.

---

### Tab 1: Web-Timeline & Evidence (`activeTab === 'investigations'`)
- **Purpose:** Primary investigation cockpit. Selects active cases, triggers single-camera scanning, initiates multi-camera trajectory synthesis, reviews chronological facts vs inferences, and inspects keyframes.
- **Layout:** Two-column grid (Left: `320px` Active Cases sidebar; Right: Main findings & timeline).
- **Left Sidebar Elements:**
  - Case Cards List (`.case-card`): Displays object type, target summary, and animated status pill (`QUEUED` or `COMPLETED`).
  - Selection Interaction: Clicking card triggers spring scaling (`0.975 -> 1.0`), suit-red border highlight, and corner web strand animation.
- **Main Findings Panel:**
  - Findings Report (`.findings-report-panel`):
    - Target name, last confirmed location, overall AI confidence badge (`HIGH`, `MEDIUM`, or `LOW`).
    - Two-column cards:
      - **Confirmed Observations (Facts):** Green checkmark, physical sensor observations (e.g., coordinates, confidence, frame numbers).
      - **Probable Events (AI Inferred):** Amber warning, heuristic assessments (e.g., physical pickup, person carrying object, handover).
  - Multi-Camera Trajectory Synthesis Banner:
    - Displayed when multi-camera fusion results exist. Shows ordered sequence of cameras visited, timestamps, Re-ID confidence scores, and carrier IDs.
  - **CCTV Test Mode & Dynamic Camera Workspace:**
    - Fully dynamic workspace panel (`🧪 CCTV TEST MODE — DYNAMIC CCTV CAMERA WORKSPACE`) with no artificial 64-camera limit (supports 1, 2, 10, 50, 100+ cameras).
    - Initial state starts cleanly with a single camera card (`Camera 1`) and dynamic growth controls.
    - **📁 BATCH UPLOAD FOOTAGES (AUTO-SPLIT 1, 2, 3...):** Prominent button in header and dedicated grid card allowing the user to select as many MP4/AVI/MOV/MKV video files as desired at once. Spider-Tracker automatically segregates each video into its own camera (`Camera 1`, `Camera 2`, `Camera 3`, etc.), updates or creates the camera slots, uploads all videos with live progress indicators (`Video X of Y`), and sets the cameras ready to work.
    - **+ ADD CAMERA Button & Card:** Prominently positioned at the end of the responsive grid, spawning new camera instances (`Camera 1`, `Camera 2`, etc.) with stable backend IDs.
    - **Inline Camera Renaming:** Inline text editing allowing users to rename any camera (e.g., "Main Entrance", "Corridor", "Parking") with persistent API synchronization via `PUT /api/cameras/{id}` without breaking internal ID tracking.
    - **Safe Camera Removal:** Trash icon on every card triggers soft-deletion (`DELETE /api/cameras/{id}`) with confirmation protection when footage or evidence exists.
    - **Multi-File Drag-and-Drop Auto-Spawn:** Users can also drag multiple video files directly onto the workspace; the batch handler automatically auto-segregates them into Camera 1, 2, 3...
    - **ADD CCTV FOOTAGE / REPLACE FOOTAGE:** Accessible per camera with real-time `<SpideyWebLoader>` status feedback.
  - **CCTV Video Preview Player:**
    - Integrated HTML5 video player displaying the active camera's CCTV feed (`/api/cameras/{camId}/video`).
    - Synchronized Seek: Each timeline event card includes a **Play Video (+[timestamp]s)** button that immediately seeks the video player to that exact event second and displays the active seek indicator.
  - Action Bar:
    - Camera selection dropdown (`<select>` populated with active cameras).
    - **🎯 Shoot Web: Scan Feed Button:** Compresses on click, emits radial web ripple, starts ambient audio, and executes YOLO11 single-camera analysis.
    - **🕸️ Web-Swing Across Cameras Button:** Pulls multi-camera trajectory panel laterally, starts correlating voice narration, and executes spatio-temporal Re-ID fusion.
  - Chronological Timeline:
    - Ordered cards displaying relative timestamp (`+0.1s`), frame number, event type title, confidence badge, observed facts, and inferred details.
    - **Play Video Button:** Seeks the CCTV video player to the event timestamp.
    - **View Keyframe Evidence Button:** Opens keyframe modal.
  - Empty Space Idle Radar:
    - Displayed when no further events are detected: rotating geometric web radar with status:
      > **NO FURTHER EVENTS DETECTED**  
      > *Spidey-sense is monitoring the remaining camera feeds...*

---

### Tab 2: Cast Web Search (New Target) (`activeTab === 'new'`)
- **Purpose:** Intake form for filing lost item investigations.
- **Layout:** Grid (`1fr 340px`). Form on left, Spider-Man tips card on right.
- **Form Inputs:**
  1. *Natural Language Query Textarea:* Full context description of lost item and circumstances.
  2. *Object Category Dropdown:* Parcel, Bicycle, Motorcycle, Phone, Laptop, Backpack, Suitcase, Wallet, Sports Equipment, Arbitrary Object.
  3. *Color & Visual Markings Input:* Specific color cues (e.g., "Matte Black with orange reflector").
  4. *Distinguishing Clues Input:* Zipper color, decals, textures.
  5. *Target Photograph Upload (AI Visual Matcher):* File input accepting reference image (`image/*`), converts to base64 for appearance feature Re-ID matching.
  6. *Last Known Location & Time Inputs:* E.g., "Floor 3 Doorstep" at "14:00".
- **Submit Button:** `🕷️ CAST SEARCH WEB & BEGIN TRACKING`. Submits payload, transitions to Tab 1, and triggers `investigation_queued.mp3`.

---

### Tab 3: Rooftop CCTV Web-Grid (`activeTab === 'cameras'`)
- **Purpose:** Camera inventory management, coverage map, and clock synchronization calibration.
- **Layout:** Grid (`1fr 340px`). Active camera cards on left, new camera calibration form on right.
- **Camera Card Elements:** Camera name, location, clock offset (`+0ms`), active status badge, and assigned video source path.
- **Calibration Form Inputs:**
  - Sensor Nickname (e.g., "Cam 04 - Rooftop Landing")
  - Building Zone / Intersection (e.g., "East Wing Exit")
  - Clock Offset in ms (`camOffset` for sub-second synchronization)
- **Submit Button:** `🕸️ WEB-CALIBRATE SENSOR`. Posts to `/api/cameras`.

---

### Tab 4: Daily Bugle Audit Log (`activeTab === 'audit'`)
- **Purpose:** Cryptographic chain-of-custody governance viewer and police blotter.
- **Layout:** Single column chronological table/card list with headline counter badge (`X HEADLINES LOGGED`).
- **Log Entry Elements:**
  - Action badge: `ACCESS_RAW_CCTV_STREAM`, `VIEW_EVIDENCE_KEYFRAME`, `INVESTIGATION_QUERY_CREATED`, `CROSS_CAMERA_REID_FUSED`.
  - Investigator identity: Username, user role (`ADMIN`, `INVESTIGATOR`).
  - Target resource: E.g., `camera:cam_01:stream` or `evidence:keyframe:f232`.
  - Timestamp (UTC ISO).
  - Cryptographic Hash (SHA-256 integrity digest).

---

### Keyframe Evidence Viewer Modal
- **Trigger:** Clicking "View Keyframe Evidence" on any timeline event card.
- **Display:** Centered glass modal with Spider-Blue border, high-resolution annotated keyframe showing YOLO bounding box and tracking label, and chain-of-custody notice.
- **Close Action:** Clicking "Close" button or backdrop dismisses modal.

---

## 5. COMPLETE USER INTERACTION MAP

| User Action | Frontend Behavior | Backend / API Behavior | Result / State Change |
|---|---|---|---|
| Open website | Mounts `App.jsx`, checks local token, auto-logs into demo `admin` account | `POST /api/auth/login`, then loads `/api/cameras`, `/api/investigations`, `/api/governance/audit-logs` | User authenticated, cameras and cases populated, default investigation loaded |
| Click Nav Tab | Evaluates direction (`left` vs `right`), applies 320ms slide transition and web-line flourish | None | Active tab view switches smoothly |
| Click Case Card | Card scales `0.975 -> 1.0`, suit-red border draws, corner web strand appears | `GET /api/investigations/{id}/timeline`, `GET /api/investigations/{id}/report` | Main findings, confidence badges, and timeline reload for selected case |
| Click "Voice: ON / MUTED" | Toggles button color (blue vs red) and icon (`Volume2` vs `VolumeX`) | None | `spideyVoice.setMuted(bool)` immediately stops all audio or enables playback |
| Click "Shoot Web: Scan Feed" | Button compresses, web impact ripple expands, `<SpideyWebLoader>` activates | `POST /api/investigations/{id}/process-camera/{cam_id}` | YOLO11 processes frames, saves keyframes, writes events, updates status to `COMPLETED`, plays event stinger |
| Click "Web-Swing Across Cameras" | Multi-camera panel pulls horizontally, loader spins | `POST /api/investigations/{id}/process-multi-camera` | Re-ID extractor correlates tracks across topology, writes cross-camera match stinger |
| Submit New Investigation | Validates inputs, converts reference image to Base64 | `POST /api/investigations` | New case created, status `QUEUED`, switches to Tab 1, plays `investigation_queued.mp3` |
| Add & Calibrate Camera | Validates form fields | `POST /api/cameras` | Camera inserted into SQLite, camera grid refreshed |
| Click "View Keyframe Evidence" | Opens centered evidence modal | Logged to `/api/governance/audit-logs` | Keyframe image displayed with detection overlays |

---

## 6. BUTTON-BY-BUTTON DOCUMENTATION

### 1. Header Voice Mute Toggle
- **Location:** Top-right header.
- **Visible Text:** `VOICE: ON` (or `VOICE: MUTED`).
- **Handler:** `toggleMute()` in `App.jsx`.
- **Action:** Syncs `isMuted` state and invokes `spideyVoice.setMuted(!isMuted)`.
- **Status:** **WORKING**

### 2. Main Navigation Tabs
- **Location:** Top navigation bar.
- **Visible Text:** `🕸️ WEB-TIMELINE & EVIDENCE`, `🕷️ CAST WEB SEARCH`, `📡 ROOFTOP CCTV WEB-GRID`, `📜 DAILY BUGLE AUDIT LOG`.
- **Handler:** `handleTabChange(nextTab)`.
- **Action:** Triggers directional web-swing animation and updates `activeTab`.
- **Status:** **WORKING**

### 3. Active Case Card Button
- **Location:** Tab 1 left sidebar.
- **Visible Text:** Object name (e.g., `LAPTOP`, `PARCEL`), snippet text, status pill.
- **Handler:** `loadTimeline(inv.id)`.
- **Action:** Updates `selectedInv`, scopes `spideyVoice.setActiveInvestigation(inv.id)`, fetches report and timeline.
- **Status:** **WORKING**

### 4. "Shoot Web: Scan Feed" Button
- **Location:** Tab 1 timeline header.
- **Visible Text:** `🎯 SHOOT WEB: SCAN FEED` (or `Weaving Web...` + SVG loader).
- **Handler:** `handleRunAnalysis(selectedInv, selectedCamera)`.
- **Action:** Calls `POST /api/investigations/{id}/process-camera/{cam_id}`, triggers ambient scanning loop, ducking, and completion stingers.
- **Status:** **WORKING**

### 5. "Web-Swing Across Cameras" Button
- **Location:** Tab 1 timeline header.
- **Visible Text:** `🕸️ Web-Swing Across Cameras` (or `Weaving Cameras...` + SVG loader).
- **Handler:** `handleRunMultiCameraAnalysis(selectedInv)`.
- **Action:** Calls `POST /api/investigations/{id}/process-multi-camera`, initiates Re-ID fusion.
- **Status:** **WORKING**

### 6. "View Keyframe Evidence" Button
- **Location:** On each timeline event item.
- **Visible Text:** `👁️ VIEW KEYFRAME EVIDENCE`.
- **Handler:** `setSelectedEvidenceUrl(evt.keyframe_url)`.
- **Action:** Opens keyframe modal.
- **Status:** **WORKING**

### 7. "Cast Search Web & Begin Tracking" Button
- **Location:** Tab 2 intake form bottom.
- **Visible Text:** `🕷️ CAST SEARCH WEB & BEGIN TRACKING`.
- **Handler:** `handleCreateInvestigation(e)`.
- **Action:** Calls `POST /api/investigations`, plays `investigation_queued.mp3`, switches to Tab 1.
- **Status:** **WORKING**

### 8. "Web-Calibrate Sensor" Button
- **Location:** Tab 3 camera form bottom.
- **Visible Text:** `🕸️ WEB-CALIBRATE SENSOR`.
- **Handler:** `handleAddCamera(e)`.
- **Action:** Calls `POST /api/cameras`, refreshes camera registry.
- **Status:** **WORKING**

### 9. Modal "Close" Button
- **Location:** Top-right of keyframe viewer modal.
- **Visible Text:** `Close`.
- **Handler:** `setSelectedEvidenceUrl(null)`.
- **Action:** Closes keyframe evidence modal.
- **Status:** **WORKING**

### 10. "ADD CCTV FOOTAGE" Button
- **Location:** On each camera card inside the CCTV Test Mode panel (Tab 1).
- **Visible Text:** `ADD CCTV FOOTAGE` (or `Uploading...` + SVG loader).
- **Handler:** `handleUploadCameraVideo(camId, file)`.
- **Action:** Validates file extension, uploads multipart video via `POST /api/cameras/{cam_id}/upload-video`, saves safe UUID filename, triggers voice stinger, and activates video preview.
- **Status:** **WORKING**

### 11. "Play Video (+[timestamp]s)" Button
- **Location:** On each timeline event card (Tab 1).
- **Visible Text:** `Play Video (+[timestamp]s)`.
- **Handler:** `seekVideoToTimestamp(evt.timestamp, evt.camera_id)`.
- **Action:** Seeks the CCTV video preview player directly to that event's timestamp and sets active seek status.
- **Status:** **WORKING**

---

## 7. FORMS & USER INPUTS

### Form 1: New Lost Asset Search Form (Tab 2)
- **State Variables:** `nlQuery`, `objectType`, `description`, `targetColor`, `referenceImageB64`, `lastLocation`, `isCustomLocation`, `lastTime`.
- **Fields:**
  - `user_query` (Textarea, Optional with fallback): Natural language narrative. Includes `[∅ Keep Empty]` and `[↺ Sample Text]` quick pill buttons. If kept empty, defaults intelligently to search parameters.
  - `target_object_type` (Dropdown, Required): 10 supported types. Default: `backpack`.
  - `target_color` (Text input, Optional): Visual markings.
  - `target_description` (Text input, Optional): Distinctive clues.
  - `reference_image` (File upload `image/*`, Optional): Converted via FileReader to base64.
  - `last_known_location` (Dropdown / Custom Text, Optional): Defaults to `-- Keep Empty / Scan All Cameras (Any Area) --` (`""`). Dynamically populated with all registered cameras (e.g. `Cam 1`, `Cam 2`, `Courtyard Gate`), includes an explicit `[∅ Keep Empty (All Cameras)]` one-click button, and allows switching to manual text typing via `[✏️ Type Custom]`.
  - `last_known_time` (Text input, Optional): Default: `14:00`.
- **Quick Setup Toolbar:** Includes `[🧹 Keep All Fields Empty]` and `[🕸️ Load Sample Case]` for instant 1-click form reset or template loading.
- **API Call:** `POST /api/investigations`.

### Form 2: Camera Calibration Form (Tab 3)
- **State Variables:** `camName`, `camLocation`, `camOffset`.
- **Fields:**
  - `name` (Text input, Required): E.g., `Cam 04 - East Exit`.
  - `location` (Text input, Required): E.g., `Floor 2 Corridor`.
  - `clock_offset_ms` (Number input, Default: `0`): Sub-second sync in milliseconds.
- **API Call:** `POST /api/cameras`.

---

## 8. MODALS, POPUPS & DRAWERS

### Keyframe Evidence Modal
- **Trigger:** User clicks `View Keyframe Evidence` on a timeline card.
- **Overlay:** Backdrop with `rgba(15, 23, 42, 0.65)`, backdrop blur `4px`.
- **Content:**
  - Header with `Eye` icon and title: *"Authenticated Keyframe Evidence & Bounding Boxes"*.
  - **Target Highlighting Banner & Legend:** Red target reticle banner explaining that the searched target is enclosed in a bold Stark-Red box with corner brackets, while decoy/background objects are tagged in gray, and civilians in blue.
  - Image container displaying annotated keyframe extracted from `/api/evidence/keyframes/{filename}`.
  - Chain-of-custody advisory note.
- **Dismissal:** Clicking "Close" button or backdrop. Sets `selectedEvidenceUrl(null)`.

---

## 9. API ENDPOINT DOCUMENTATION

### Authentication Endpoints (`/api/auth`)
- **`POST /api/auth/login`**: Authenticates user via OAuth2 form data (`username`, `password`). Returns JWT access token and user profile.
- **`POST /api/auth/register`**: Registers new user (`username`, `password`, `role`).
- **`GET /api/auth/me`**: Returns profile of currently authenticated token holder.

### Camera Endpoints (`/api/cameras`)
- **`GET /api/cameras`**: Lists all registered cameras, locations, and clock offsets.
- **`POST /api/cameras`**: Registers and calibrates a new camera sensor.
- **`GET /api/cameras/{id}`**: Retrieves single camera details.
- **`POST /api/cameras/{id}/upload-video`**: Uploads CCTV video footage (.mp4, .avi, .mkv, .mov, .webm) directly to camera sensor.
- **`GET /api/cameras/{id}/video`**: Streams raw CCTV video footage with media token or session authorization.

### Investigation Endpoints (`/api/investigations`)
- **`GET /api/investigations`**: Lists investigations for the authenticated user, sorted by user-prioritized `queue_order` and creation timestamp.
- **`POST /api/investigations`**: Creates a new investigation and queues it for scanning (supports priority levels `CRITICAL`, `HIGH`, `NORMAL`, `LOW`).
- **`PATCH /api/investigations/{id}`**: Updates investigation details (target object, query narrative, location, priority level) with audit logging.
- **`POST /api/investigations/reorder-queue`**: Reorders queue order (`ordered_ids`), automatically places prioritized investigations at top, pushes remaining items behind, and returns the newly ordered list.
- **`GET /api/investigations/{id}`**: Retrieves investigation metadata and status.
- **`GET /api/investigations/{id}/timeline`**: Returns chronological events (`OBJECT_FIRST_SEEN`, `PERSON_PICKS_UP_OBJECT`, etc.) with facts and inferences.
- **`GET /api/investigations/{id}/report`**: Returns confirmed facts, probable inferences, last seen camera, and overall confidence score.
- **`POST /api/investigations/{id}/process-camera/{camera_id}`**: Executes single-camera YOLO11 detection, tracking, interaction heuristics, and keyframe extraction.
- **`POST /api/investigations/{id}/process-multi-camera`**: Runs cross-camera Re-ID fusion across topology graph with multi-signal candidate scoring.

### Evidence & Governance Endpoints
- **`GET /api/evidence/keyframes/{filename}`**: Serves annotated JPEG keyframe images.
- **`GET /api/governance/audit-logs`**: Returns SHA-256 tamper-proof chain of custody logs.

---

## 10. BACKEND FUNCTIONS & CORE CLASSES

### 1. `SecurityContext` ([backend/app/core/security_context.py](file:///c:/Users/mukhe/Downloads/inovation/backend/app/core/security_context.py))
- **Purpose:** Mandated security context passed to all engine and pipeline methods to prevent direct script or API audit bypass.
- **Methods:** `validate_roles(allowed_roles)`, `from_user(user)`, `system_internal(db, reason)`.

### 2. `SingleCameraInvestigationEngine` ([backend/app/investigations/engine.py](file:///c:/Users/mukhe/Downloads/inovation/backend/app/investigations/engine.py))
- **`process_camera_video(db, investigation_id, camera_id, security_context, frame_stride)`**:
  - Validates `SecurityContext`.
  - Logs `ACCESS_RAW_CCTV_STREAM` audit entry.
  - Reads frames via `VideoFileSource`.
  - Detects target class and persons using `YOLODetector`.
  - Updates trajectories via `SingleCameraTracker`.
  - Detects physical interactions (approach, pickup, handoff, exit) using `RuleBasedInteractionDetector`.
  - Saves evidence crops to `storage/evidence/keyframes/`.
  - Commits `Detection`, `Track`, `Event`, and `Evidence` records.

### 3. `MultiCameraFusionEngine` ([backend/app/vision/fusion/engine.py](file:///c:/Users/mukhe/Downloads/inovation/backend/app/vision/fusion/engine.py))
- **`compute_multi_signal_score(appearance_sim, from_cam, to_cam, delta_t)`**:
  - Calculates composite association score: $0.50 \cdot S_{\text{app}} + 0.30 \cdot S_{\text{top}} + 0.20 \cdot S_{\text{temp}}$.
- **`fuse_investigation_tracks(...)`**:
  - Validates `SecurityContext`.
  - Tracks both `OBJECT_ID` and `CARRIER_ID` across transition boundaries.
  - Returns synthesized multi-camera trajectory.

---

## 11. DATABASE SCHEMA & PERSISTENT STORAGE

### Database: SQLite (`tracking_system.db`)

```text
+------------------+       +---------------------+       +-------------------+
|      users       |       |    investigations   |       |      cameras      |
+------------------+       +---------------------+       +-------------------+
| id (PK)          |<----->| id (PK)             |<----->| id (PK)           |
| username (UQ)    |       | user_id (FK)        |       | name              |
| hashed_password  |       | user_query          |       | location          |
| role             |       | target_object_type  |       | video_source_path |
| created_at       |       | target_color        |       | clock_offset_ms   |
+------------------+       | status              |       | is_active         |
                           +---------------------+       +-------------------+
                                      |                            |
          +---------------------------+----------------------------+
          |                           |                            |
          v                           v                            v
+-------------------+       +-------------------+        +-------------------+
|    detections     |       |      tracks       |        |     evidence      |
+-------------------+       +-------------------+        +-------------------+
| id (PK)           |       | id (PK)           |        | id (PK)           |
| investigation_id  |       | track_id          |        | frame_path        |
| camera_id         |       | start_time / frame|        | frame_number      |
| frame_number      |       | end_time / frame  |        | timestamp         |
| bbox_x, y, w, h   |       +-------------------+        +-------------------+
| confidence        |                                              |
+-------------------+                                              v
                                                         +-------------------+
                                                         |      events       |
                                                         +-------------------+
                                                         | id (PK)           |
                                                         | event_type        |
                                                         | confidence        |
                                                         | observed_details  |
                                                         | inferred_details  |
                                                         | evidence_id (FK)  |
                                                         +-------------------+
```

---

## 12. AI, COMPUTER VISION & RE-ID COMPONENTS

1. **Object Detection:** Ultralytics YOLO11 (`yolo11n.pt` for speed, `yolo11m.pt` for high-precision validation).
   - Maps user queries to COCO class IDs (e.g., `backpack` -> class 24, `laptop` -> class 63, `bicycle` -> class 1).
2. **Visual Feature Extractor (Re-ID):** Torchvision ResNet-50 truncated at `fc` layer, producing 512-dimensional normalized feature embeddings. Runs on CUDA GPU when available with automatic CPU fallback.
3. **Single-Camera Tracking:** `SingleCameraTracker` using IoU association matrix, velocity prediction, and lost-track debounce (suppressing spurious track re-initialization).
4. **Interaction Heuristics:** `RuleBasedInteractionDetector` evaluates distance between person centroids and object bounding boxes, velocity changes, and edge-of-frame exits.
5. **Target Asset Highlighting & Decoy Differentiation:** `FrameAnnotator.draw_tracks` and `draw_detections`:
   - Highlights the user's searched item with a bold Crimson Stark-Red bounding box `(30, 30, 235)` and 4 high-contrast Gold corner reticle brackets.
   - Encloses the searched asset with an explicit banner: `🎯 TARGET ASSET: {CLASS} #{TRACK_ID}`.
   - Differentiates non-target or background items (e.g., other bags, parcels) with thin muted borders and tags: `[DECOY / OTHER: {tag}]`.
   - Protects civilian privacy with anonymous blue boxes: `[CIVILIAN: person_{track_id}]`.

---

## 13. CONFIGURATION & ENVIRONMENT VARIABLES

Defined in [backend/app/core/config.py](file:///c:/Users/mukhe/Downloads/inovation/backend/app/core/config.py):
- `PROJECT_NAME`: `"AI-Powered Lost Item Tracking System"`
- `API_V1_STR`: `"/api"`
- `SECRET_KEY`: Default HMAC secret for JWT signing in dev.
- `ALGORITHM`: `"HS256"`
- `ACCESS_TOKEN_EXPIRE_MINUTES`: `1440` (24 hours).
- `DATABASE_URL`: `sqlite:///./backend/tracking_system.db`.
- `DATA_RETENTION_DAYS`: `30`.

---

## 14. DEPENDENCIES & LIBRARIES

### Backend (`requirements.txt` / Python 3.10 venv)
- `fastapi`, `uvicorn`: High-performance async API server.
- `sqlalchemy`: SQL ORM and connection manager.
- `pydantic`, `pydantic-settings`: Data validation and settings management.
- `torch`, `torchvision`: Neural network runtime for ResNet-50 Re-ID feature extraction.
- `ultralytics`: YOLO11 object detection framework.
- `opencv-python`: Video decoding, frame extraction, and annotation.
- `passlib`, `bcrypt`, `python-jose`: Security and JWT token hashing.
- `edge-tts`: Microsoft Edge Neural TTS audio generation.
- `pytest`: Automated test framework.

### Frontend (`frontend/package.json`)
- `react`, `react-dom` (v19): Modern component UI runtime.
- `vite` (v8): Rapid build tool and dev server.
- `lucide-react`: Crisp vector icon pack.
- `oxlint`: High-speed linter.

---

## 15. CURRENT FUNCTIONALITY STATUS MATRIX

| Subsystem / Feature | Status | Primary Files | Verification Notes |
|---|---|---|---|
| Single-Camera Detection & Tracking | **WORKING** | `yolo_detector.py`, `tracker.py` | Verified on synthetic and real footage |
| Interaction Heuristics (Pickup, Carry, Exit) | **WORKING** | `heuristic.py` | Verified across S1–S11 scenarios |
| Multi-Camera Spatio-Temporal Fusion | **WORKING** | `fusion/engine.py`, `topology.py` | Multi-signal weighting passing benchmarks |
| Cryptographic Audit Trail | **WORKING** | `governance/audit.py`, `models.py` | SHA-256 chain verified in `test_phase1.py` |
| Direct Script Audit-Bypass Prevention | **WORKING** | `security_context.py`, `engine.py` | Rejects calls missing `SecurityContext` |
| Light Spider-Man / Stark Command UI | **WORKING** | `index.css`, `App.jsx` | Verified in browser subagent QA |
| Tactical Animations & Micro-Interactions | **WORKING** | `index.css`, `App.jsx` | 15 motion specs verified in WebP video |
| Voice Narration System (2 Layers) | **WORKING** | `voiceNarration.js`, `generate_spidey_voice.py` | 26 voice MP3s generated, ducking active |
| Header `SPIDER-TRACKER` Branding | **WORKING** | `App.jsx`, `index.css` | Comic font + perched spider crest verified |

---

## 16. KNOWN ISSUES, POTENTIAL EDGE CASES & LIMITATIONS

1. **Re-ID Model Precision on Same-Colored Clothing:**
   - *Current Status:* Appearance extractor uses ResNet-50. It discriminates well (0.245–0.325 margin) on visually distinct individuals, but near-term upgrade to OSNet is recommended for crowded scenes where multiple individuals wear identical colors.
2. **FastAPI TestClient Deprecation Warning:**
   - *Notice:* Starlette outputs a warning regarding `httpx` vs `httpx2`. Tests pass with zero failures, but upgrading test harness is tracked.
3. **Browser Autoplay Policies:**
   - *Behavior:* Certain browsers restrict unmuted audio playback until the user interacts with the page (click/tap). The voice manager handles this gracefully by catching promise rejections and failing silently without errors.

---

## 17. RECENT CHANGES & ARCHITECTURAL DECISIONS

1. **Light Theme Conversion:** Replaced oppressive dark-navy backgrounds with a clean, high-tech Stark/Peter Parker command center aesthetic (`#EEF4FF` background, `#FFFFFF` cards, `#D5E1F2` borders, `#172033` high-contrast typography).
2. **Audio Narration Architecture:** Designed a decoupled, non-blocking HTML5 Audio manager (`spideyVoice`) supporting dynamic volume ducking ($0.85$ stingers ducking background ambient to $0.08$) and randomized interval loops ($8–15\text{s}$).
3. **Header Branding Update:** Upgraded banner title from generic text to comic-styled `SPIDER-TRACKER` with 3D drop shadows and a clean, perched spider graphic.

---

## 18. UI DESIGN SYSTEM & STYLING CONVENTIONS

### Color Tokens ([frontend/src/index.css](file:///c:/Users/mukhe/Downloads/inovation/frontend/src/index.css))
- **Primary Suit Red:** `#E53935` (Accent, alerts, primary highlights)
- **Primary Suit Blue:** `#2563EB` (Nav accents, active borders, buttons)
- **Secondary Blue / Light Glow:** `#93C5FD`, `#EAF2FF`
- **Background Main:** `#EEF4FF`
- **Card Background:** `#FFFFFF`
- **Border Default:** `#D5E1F2`
- **Primary Text:** `#172033`
- **Secondary Text:** `#536176`

### Typography
- **Comic Accent Font:** `'Bangers', cursive` (Used for headers, badges, titles)
- **Command Font:** `'Orbitron', sans-serif` (Tactical badges, counters)
- **Body Font:** `'Inter', sans-serif` (Clean readability for report text)
- **Monospace:** `'JetBrains Mono', monospace` (Timestamps, hashes, coordinates)

---

## 19. RESPONSIVE BEHAVIOR & LAYOUT RULES

- **Desktop (>1200px):** Full two-column grid on Tab 1 (`320px` active cases sidebar, flexible findings and timeline panel). Form grids in Tab 2 and Tab 3 render side-by-side with tips panels.
- **Tablet / Laptop (768px–1199px):** Sidebar remains visible; cards wrap gracefully.
- **Accessibility:** Full `@media (prefers-reduced-motion: reduce)` support instantly disables all web-swing transitions, ring pulses, and atmospheric gradient drifts.

---

## 20. END-TO-END USER WORKFLOWS

### Complete Investigation Workflow:
1. **Intake:** User navigates to Tab 2 ("Cast Web Search"), selects `Laptop`, enters description, attaches photo, and clicks `Cast Search Web`.
2. **Queueing:** Case appears in left sidebar with `QUEUED` badge; voice narrator plays *"Case is queued, I'm on it."*
3. **Feed Scanning:** User selects camera and clicks `Shoot Web: Scan Feed`. Button compresses, ripples, and ambient narrator begins *"Scanning the feed..."*.
4. **Analysis:** Engine scans frames, extracts keyframes, detects pickup, and logs to audit database.
5. **Completion:** Status changes to `COMPLETED`, celebrating with a momentary red/blue flash. Narrator ducks ambient and announces *"Target spotted, starting to track it."*
6. **Multi-Camera Web-Swing:** User clicks `Web-Swing Across Cameras`. Trajectory panel pulls horizontally, narrator announces cross-camera match, and displays reconstructed multi-stop path.
7. **Verification:** User clicks `View Keyframe Evidence` to inspect visual proof.

---

## 21. DEPENDENCY & CONNECTION TOPOLOGY

```text
React Frontend (App.jsx)
   ├── voiceNarration.js (HTML5 Audio + Edge-TTS MP3s)
   └── index.css (Design System Tokens)
         ↓ HTTP REST (/api)
FastAPI Backend (main.py)
   ├── Auth Router (JWT / OAuth2)
   ├── Cameras Router (Registry & Offsets)
   ├── Investigations Router
   │     ├── SingleCameraInvestigationEngine (engine.py)
   │     │     ├── YOLODetector (yolo11n.pt)
   │     │     ├── SingleCameraTracker (tracker.py)
   │     │     ├── RuleBasedInteractionDetector (heuristic.py)
   │     │     └── FrameAnnotator (annotator.py)
   │     └── MultiCameraFusionEngine (fusion/engine.py)
   │           ├── AppearanceFeatureExtractor (ResNet-50)
   │           └── CameraTopologyGraph (topology.py)
   └── Governance Router (audit.py SHA-256 Chain)
         ↓
Database & Storage
   ├── SQLite (tracking_system.db)
   └── Filesystem (storage/videos/, storage/evidence/keyframes/)
```

---

## 22. HOW TO RUN THE PROJECT

### 1. Prerequisites
- Windows 10/11, macOS, or Linux.
- Python 3.10+ with active virtualenv in `./venv`.
- Node.js 18+ & npm.

### 2. Start FastAPI Backend Daemon
```powershell
# From project root
.\venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Start Vite Frontend Development Server
```powershell
# From frontend directory
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

### 4. Access Application
Open `http://127.0.0.1:5173/` in any modern web browser.

---

## 23. TESTING STRATEGY & TEST SUITE

The automated test suite contains 58 unit and integration tests located in `backend/tests/`:

```powershell
# Run full suite (Mandating PYTHONPATH=".")
$env:PYTHONPATH="."
.\venv\Scripts\pytest.exe backend/tests/ -v
```

### Test Coverage Highlights:
- `test_phase1.py`: Auth flow, role authorization, camera registration, clock offsets, audit logging.
- `test_phase2_3.py`: Single-camera tracking, interaction heuristics, timeline construction.
- `test_phase4_fusion.py`: Spatio-temporal association, multi-signal candidate ranking.
- `test_phase5_validation.py`: 11 end-to-end benchmark scenarios (occlusions, handovers, decoys).
- `test_rigorous_scenarios.py`: Hard boundary edge cases, pass-bys, decoy items, and occlusion tests.
- `test_video_ingestion.py`: VideoFileSource seeking, RTSP interface telemetry, and frame generators.
- `test_cctv_upload_workflow.py`: CCTV multipart upload, camera linking, and video source paths.
- `test_generalized_investigation.py`: Multi-target category queries, object detection persistence.
- `test_multi_camera_benchmarks.py`: Cross-camera multi-signal benchmark topologies and travel windows.

---

## 24. AI MODIFICATION & SAFE EXTENSION GUIDELINES

### Inviolable Rules for Future AI Agents:
1. **DO NOT Touch Ethics Disclaimer Text:** The wording in Peter Parker's Code of Ethics banner is legally and ethically binding. Do not alter or voice-narrate this disclaimer.
2. **DO NOT Bypass `SecurityContext`:** Every call to `SingleCameraInvestigationEngine` and `MultiCameraFusionEngine` MUST receive a verified `SecurityContext`. Never remove security context checks.
3. **DO NOT Mutate Report Distinctions:** The separation between **Confirmed Facts** (`[OBJECT_FIRST_SEEN]`) and **AI Inferences** (`[PERSON_PICKS_UP_OBJECT]`) is an architectural invariant. Never merge inferences into facts.
4. **Preserve Light Theme Tokens:** Do not reintroduce dark backgrounds. Maintain the CSS custom properties in `index.css`.
5. **Silent Audio Fallback:** Audio triggers must always be wrapped in try/catch blocks with silent failures (`catch(() => {})`). Never let audio failures block UI execution.

---

## 25. AI TROUBLESHOOTING GUIDE

| Symptom | Likely Cause | Relevant Files | Recommended Fix |
|---|---|---|---|
| `ModuleNotFoundError: No module named 'backend'` during pytest | `PYTHONPATH` not set | `backend/tests/` | Run `$env:PYTHONPATH="."` before invoking pytest |
| Voice narration does not play on page load | Browser autoplay policy | `voiceNarration.js` | Audio automatically unblocks upon user's first click |
| `SecurityContextError: Audit-Bypass Rejected` | Method invoked directly without context | `engine.py`, `security_context.py` | Pass `SecurityContext.from_user(...)` or `SecurityContext.system_internal(...)` |
| Video file not found during analysis | File path missing in `Camera` record | `models.py`, `file_source.py` | Verify `video_source_path` exists in `storage/videos/` |

---

## 26. AI QUICK CONTEXT

> **Executive AI Cheat-Sheet:**
> - **App:** Multi-camera CCTV lost-item tracking system with a Spider-Man AI Command Center aesthetic.
> - **Frontend:** React 19 + Vite at `http://127.0.0.1:5173/`. Main code in `frontend/src/App.jsx`, styles in `frontend/src/index.css`.
> - **Backend:** FastAPI at `http://127.0.0.1:8000/`. Main code in `backend/app/main.py`.
> - **AI / Vision:** YOLO11 for object detection, ResNet-50 for Re-ID visual feature embeddings, ByteTracker + heuristics for interactions.
> - **Voice:** 26 Edge-TTS voice clips in `frontend/public/assets/audio/voice/` managed by `voiceNarration.js` with auto-ducking.
> - **Audit:** Cryptographic SHA-256 chain-of-custody logging in SQLite `tracking_system.db`.
> - **Critical Constraint:** Never bypass `SecurityContext` in the backend engine, never alter ethics text, and never revert light theme to dark.
