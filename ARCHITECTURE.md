# ARCHITECTURE: AI-Powered Multi-Camera Lost Item Tracking System

## 1. System Overview & Principles

The system investigates CCTV footage to locate and track physical objects across camera views, identifying key interaction events while maintaining strict privacy boundaries and governance:
- **Zero Default Identity Resolution**: People are tracked purely as anonymous tracking IDs (`person_01`, `person_02`). No automatic facial recognition or linkage to resident directories.
- **Strict Separation of Observation vs Inference**: Facts observed (e.g. "bounding box overlaps parcel") are logged separately from inferences (e.g. "likely same parcel, confidence 0.82"). No accusatory statements ("stole", "took without permission") are ever generated.
- **Full Auditability**: Every access to raw CCTV footage, evidence frame, or report is logged with user identity and rationale.
- **Calibrated Clocks**: Multi-camera and single-camera events rely on a unified reference clock offset per camera.

---

## 2. Target Hardware & Runtime Budget

- **Host GPU**: NVIDIA GeForce RTX 5070 Ti Laptop GPU (12,227 MiB / ~12 GB VRAM, sm_120 Blackwell)
- **CUDA & PyTorch Target**:
  - Currently pinned to exact nightly: `torch==2.12.0.dev20260408+cu128` and `torchvision==0.27.0.dev20260407+cu128` (providing native `sm_120` CUDA 12.8 kernels).
  - *Tracked Technical Debt*: Pinned explicitly in `requirements.txt`. Revisit and migrate to an official stable PyTorch release as soon as stable builds ship Blackwell `sm_120` support.
- **Host Memory**: 32 GB RAM
- **Concurrent VRAM Budget Target**:
  - Phase 1–3 (Single camera pipeline): ~2.0 – 2.5 GB VRAM
  - Phase 4–7 (Cross-camera Re-ID & Topology): ~4.5 – 5.0 GB VRAM
  - Headroom remaining: >6 GB VRAM

---

## 3. Technology Stack

- **Backend Framework**: Python 3.10 + FastAPI (asynchronous endpoints, streaming video endpoints, OpenAPI specs)
- **Database / ORM**: SQLite (MVP) via SQLAlchemy async / Alembic, structured for seamless migration to PostgreSQL + pgvector
- **Vision & ML Pipeline**:
  - Detection: YOLOv8 / YOLO11 (Ultralytics FP16)
  - Single-Camera Tracking: ByteTrack (algorithmic, low CPU/GPU footprint)
  - Re-Identification (Phase 4+ with signoff): OSNet (`osnet_x1_0`) for persons; DINOv2 (`dinov2_vits14`) for object similarity
  - Interaction Detection: Spatial proximity + IoU heuristic (bounding-box overlap over sustained frame window)
- **Frontend / UI**:
  - React 18 + Vite (SPA)
  - Modern Dark / Sleek Glassmorphism CSS design system
  - Lucide icons, responsive timeline, interactive video & evidence viewer with bounding box overlay
- **Authentication & Security**:
  - JWT (JSON Web Tokens) with Argon2 / bcrypt password hashing
  - Role-Based Access Control: `admin`, `investigator`, `resident_owner`
  - Comprehensive Audit Logger capturing all footage reads and investigation queries

---

## 4. Numeric Acceptance Thresholds

Before adopting models or declaring components complete, the following minimum thresholds must be satisfied:

| Component | Metric | Target Threshold | Rationale |
|---|---|---|---|
| **Object Detection** | mAP@0.5:0.95 (COCO / target classes) | $\ge 0.50$ (parcel/bag/phone) | Reliable localization without excessive false alarms |
| **Detection Speed** | Frame rate (FP16, 720p/1080p) | $\ge 30$ FPS on RTX 5070 | Faster-than-realtime batch processing for CCTV backlog |
| **Single-Camera Tracking** | MOTA / IDF1 | $\ge 65\%$ IDF1 | Consistency across short occlusions without identity switching |
| **Interaction Detection** | Precision / Recall on pickup events | Precision $\ge 80\%$, Recall $\ge 85\%$ | Minimized false accusations or missed departures |
| **Cross-Camera Re-ID (Phase 4+)** | Rank-1 Accuracy / mAP | Rank-1 $\ge 75\%$, mAP $\ge 60\%$ | Prevents linking wrong persons across cameras |
| **Clock Calibration** | Max synchronization error | $\le 500$ ms | Temporal ordering preservation across transitions |

---

## 5. System Architecture Diagram

```
+-----------------------------------------------------------------------------------+
|                                Client Browser (UI)                                |
|  - Request Input (NL / Structured)    - Investigation Progress & Map              |
|  - Interactive Chronological Timeline - Evidence Frame/Clip Viewer (with bboxes)  |
+------------------------------------------+----------------------------------------+
                                           | HTTP / REST + SSE / WebSockets
                                           v
+-----------------------------------------------------------------------------------+
|                              FastAPI Backend Service                              |
|                                                                                   |
|  +-------------------------+  +----------------------------+  +----------------+  |
|  | Auth & Access Control   |  | Audit Logger               |  | Camera Manager |  |
|  | (JWT, Roles, Scopes)    |  | (Captures every read/view) |  | (Clock Calib.) |  |
|  +-------------------------+  +----------------------------+  +----------------+  |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  |                           Investigation Engine                              |  |
|  |  - NL Parser / Query Normalizer                                             |  |
|  |  - Investigation Planner (Camera / Time window pruning)                    |  |
|  |  - Event Extraction & Temporal Reasoning                                    |  |
|  |  - Report Generator (Observed vs Inferred + Human Review Disclaimer)         |  |
|  +-------------------------------------+---------------------------------------+  |
|                                        |
|  +-------------------------------------v---------------------------------------+  |
|  |                             Vision Subsystem                                |  |
|  |  +------------------+  +--------------------+  +-------------------------+  |  |
|  |  | Detector (YOLO)  |  | Tracker (ByteTrack)|  | Interaction Detector    |  |  |
|  |  +------------------+  +--------------------+  | (Spatial/IoU Heuristic) |  |  |
|  |  +------------------------------------------+  +-------------------------+  |  |
|  |  | Re-ID / Embeddings (Phase 4+ with signoff)|                               |  |
|  |  +------------------------------------------+                               |  |
|  +-------------------------------------+---------------------------------------+  |
+----------------------------------------|------------------------------------------+
                                         v
+-----------------------------------------------------------------------------------+
|                                 Storage Layer                                     |
|  - Relational DB: Users, Cameras, Investigations, Detections, Tracks, Events, Logs |
|  - File Storage: Raw CCTV uploads, Evidence keyframes (JPEG), Extracted clips (MP4)|
+-----------------------------------------------------------------------------------+
```

---

## 6. Database Schema

- **`users`**: `id` (PK, UUID), `username`, `hashed_password`, `role` (ADMIN, INVESTIGATOR, RESIDENT), `full_name`, `created_at`
- **`cameras`**: `id` (PK, UUID), `name`, `location`, `coverage_description`, `video_source_path`, `timezone`, `clock_offset_ms`, `is_active`, `created_at`
- **`investigations`**: `id` (PK, UUID), `user_id` (FK `users.id`), `user_query`, `target_object_type`, `target_description`, `last_known_location`, `last_known_time`, `status` (`QUEUED`, `PROCESSING`, `ANALYZING_CAMERA`, `COMPLETED`, `FAILED`), `created_at`, `completed_at`
- **`detections`**: `id` (PK, UUID), `investigation_id` (FK `investigations.id`), `camera_id` (FK `cameras.id`), `frame_number`, `timestamp`, `object_type`, `object_id`, `bbox_x`, `bbox_y`, `bbox_w`, `bbox_h`, `confidence`
- **`tracks`**: `id` (PK, UUID), `track_id` (int), `investigation_id` (FK `investigations.id`), `camera_id` (FK `cameras.id`), `object_type`, `start_time`, `end_time`, `start_frame`, `end_frame`
- **`events`**: `id` (PK, UUID), `investigation_id` (FK `investigations.id`), `camera_id` (FK `cameras.id`), `event_type` (`OBJECT_FIRST_SEEN`, `PERSON_APPROACHES_OBJECT`, `PERSON_PICKS_UP_OBJECT`, etc.), `timestamp`, `frame_number`, `confidence`, `confidence_band` (`HIGH`, `MEDIUM`, `LOW`), `observed_details`, `inferred_details`, `evidence_id` (FK `evidence.id`)
- **`evidence`**: `id` (PK, UUID), `investigation_id` (FK `investigations.id`), `camera_id` (FK `cameras.id`), `frame_path`, `clip_path`, `frame_number`, `timestamp`
- **`audit_log`**: `id` (PK, UUID), `user_id` (FK `users.id`), `investigation_id` (FK optional), `action` (e.g., `START_INVESTIGATION`, `VIEW_EVIDENCE_FRAME`, `VIEW_RAW_VIDEO`), `resource_accessed`, `details`, `ip_address`, `timestamp`

---

## 7. Model Shortlist & License Audit

1. **Detection**:
   - Primary: YOLO11m / YOLOv8m (Ultralytics, AGPL-3.0) - fast, highly accurate on common lost items (backpack, handbag, suitcase, bottle, cell phone, laptop, book) and persons.
   - Non-AGPL Alternative: RT-DETR (Apache-2.0).
2. **Single-Camera Tracking**:
   - ByteTrack (MIT License) - high MOTA/IDF1, lightweight algorithmic association without extra VRAM weights.
3. **Re-Identification (Phase 4+, requires explicit user signoff)**:
   - OSNet `osnet_x1_0` (Torchreid / MIT) for anonymous person re-identification.
   - DINOv2 ViT-S/14 (Apache-2.0) for visual appearance embeddings of lost objects.
4. **Interaction Recognition (MVP)**:
   - Heuristic bounding-box proximity and sustained IoU overlap over continuous frame window (Rule-based, 0 VRAM, deterministic, fully auditable).
