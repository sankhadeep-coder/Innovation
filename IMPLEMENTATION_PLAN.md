# IMPLEMENTATION PLAN: Phase 1 & MVP v1

## Phase 1 Objectives: Project Skeleton, Auth, Database, Camera Management, Video Upload, Clock Calibration, and Audit Logging

### Task 1.1: Project Directory Structure & Virtual Environment
- Setup clean modular structure:
  - `backend/`: FastAPI application, configuration, modules.
  - `backend/app/auth/`: JWT security, password hashing, user registration, role enforcement.
  - `backend/app/governance/`: Audit logging interceptor, retention policy stubs.
  - `backend/app/database/`: SQLite engine, Base model, Session dependency, schemas.
  - `backend/app/cameras/`: Camera registry, calibration offsets, video file upload handling.
  - `backend/app/investigations/`: Investigation request models, status state machine.
  - `backend/app/vision/`: Vision interface abstractions (`Detector`, `Tracker`, `InteractionDetector`).
  - `backend/app/evidence/`: Evidence keyframe storage & retrieval.
  - `frontend/`: React 18 + Vite frontend for CCTV management, investigation query, timeline, and evidence viewer.
- Setup Python 3.10 virtual environment with `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `python-jose`, `passlib[argon2]`, `python-multipart`, `opencv-python`, `ultralytics`.

### Task 1.2: Database Models & Migrations
- Implement SQLAlchemy ORM models:
  - `User`: `id`, `username`, `hashed_password`, `role`, `full_name`, `created_at`
  - `AuditLog`: `id`, `user_id`, `investigation_id`, `action`, `resource_accessed`, `details`, `ip_address`, `timestamp`
  - `Camera`: `id`, `name`, `location`, `coverage_description`, `video_source_path`, `timezone`, `clock_offset_ms`, `is_active`, `created_at`
  - `Investigation`: `id`, `user_id`, `user_query`, `target_object_type`, `target_description`, `last_known_location`, `last_known_time`, `status`, `created_at`, `completed_at`
  - `Detection`: `id`, `investigation_id`, `camera_id`, `frame_number`, `timestamp`, `object_type`, `object_id`, `bbox_x`, `bbox_y`, `bbox_w`, `bbox_h`, `confidence`
  - `Track`: `id`, `track_id`, `investigation_id`, `camera_id`, `object_type`, `start_time`, `end_time`, `start_frame`, `end_frame`
  - `Event`: `id`, `investigation_id`, `camera_id`, `event_type`, `timestamp`, `frame_number`, `confidence`, `confidence_band`, `observed_details`, `inferred_details`, `evidence_id`
  - `Evidence`: `id`, `investigation_id`, `camera_id`, `frame_path`, `clip_path`, `frame_number`, `timestamp`
- Write database initialization script that creates tables and seeds a default admin and demo investigator account.

### Task 1.3: Authorization & Audit Logging Layer
- Enforce mandatory JWT authentication on endpoints.
- Role-based access control:
  - `ADMIN`: Camera management, user creation, full audit log inspection.
  - `INVESTIGATOR`: Create and view investigations, inspect evidence.
  - `RESIDENT`: Create an investigation for personal lost property, view personal investigation results.
- Implement an explicit `AuditService` that logs:
  - Starting an investigation
  - Reading CCTV video files
  - Fetching keyframes / evidence clips
  - Exporting reports

### Task 1.4: Camera Management, Video Upload & Clock Calibration
- Camera API:
  - `POST /api/cameras`: Register camera with name, location, timezone, clock offset (ms).
  - `GET /api/cameras`: List all registered cameras.
  - `POST /api/cameras/{id}/upload-video`: Upload CCTV video file with format validation (mp4, avi, mkv).
  - `POST /api/cameras/{id}/calibrate-clock`: Update clock offset relative to system reference clock.
  - `GET /api/cameras/{id}/stream`: Stream video source for inspection.

### Task 1.5: Frontend Initialization (React + Vite)
- Initialize modern UI dashboard:
  - Auth login modal / session manager.
  - Camera Manager view (register camera, upload CCTV footage, adjust clock offset).
  - Investigation Creator view (natural language query with editable structured breakdown).
  - Chronological Timeline & Evidence Viewer with bounding-box overlay.
  - Final Report view with clear Observed vs Inferred distinction and the required human-review disclaimer.

### Task 1.6: Verification & End-to-End Testing
- Write automated tests:
  - Auth test: valid login, token rejection, role enforcement.
  - Audit log test: ensure every sensitive read produces an immutable audit record.
  - Camera test: register camera, upload video, update clock calibration offset.
  - Verify API endpoints with running test client.
