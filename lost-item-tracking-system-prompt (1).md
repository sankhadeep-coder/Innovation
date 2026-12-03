# Build an AI-Powered Multi-Camera Lost Item Tracking System

## 1. Project Overview

Build a production-oriented application that investigates CCTV footage to locate and track a missing physical object across multiple cameras, without requiring the user to manually review footage.

The initial example is a missing delivery parcel, but the system should be designed generically enough to support: lost phone, laptop, bag, wallet, documents, or any identifiable physical object.

User flow example:

> "My parcel was last seen at 14:32 near my apartment doorstep. Find out what happened to it."

The system parses this into a structured investigation request, searches relevant footage, tracks the object, identifies meaningful events, and produces a chronological report with supporting evidence — clearly separating **observed facts** from **AI inference**.

---

## 2. Scope, Authorization & Data Governance (read before anything else)

This system inherently tracks *people*, not just objects — to follow a parcel, it must detect, track, and re-identify whoever is carrying it. Treat this as a constraint on the whole design, not an add-on:

- **Authorization gate**: an investigation can only be started by the object's owner or an authorized building administrator. Log who started every investigation and why.
- **No identity resolution by default**: people are tracked and referenced only as anonymous IDs (`person_03`). The system must never automatically link a tracked person to a real name, apartment number, or resident record. If identity resolution is ever needed, that is a separate, explicitly authorized step outside the automated pipeline.
- **Retention limits**: define a default retention window for raw footage, embeddings, and evidence clips (e.g., 30 days) with a deletion job. Investigation reports may be retained longer only if the user chooses to save them.
- **Access control & audit log**: every read of raw footage or evidence is logged (who, when, which investigation).
- **Framing discipline**: the system may never assert a person "stole" or "took" an object. It reports observed actions and confidence-scored inferences only (see Section 11). Final reports should include a standing disclaimer that automated conclusions require human review before being treated as fact or shared with third parties (e.g., police, building management).
- **Applicable law**: before deployment, check what a facial-recognition/biometric or CCTV-analytics regulation applies in the deployment jurisdiction (e.g., GDPR, UK DPA, US state biometric statutes, local building/privacy codes) and document the compliance approach.

---

## 3. CCTV Camera Setup

Each camera needs:

- Camera ID, human-readable location, coverage description
- Video source (uploaded file for MVP; RTSP/live stream later)
- Camera timezone
- **Clock offset / calibration value relative to a system reference clock** — required, not optional. Real CCTV/DVR clocks drift; cross-camera timestamp comparisons are meaningless without this. Support either manual offset entry or automatic calibration by aligning a shared visible event across two cameras.
- Optional camera-to-camera spatial relationship (topology graph, see Section 12)

Architecture should support both pre-recorded files and live streams, but **MVP uses uploaded files only**.

---

## 4. Object Search and Tracking

Pipeline: **Find → Detect → Track → Re-identify → Correlate**

This is a combination of object detection, single-camera tracking, visual embeddings, re-identification, temporal reasoning, camera topology, spatial constraints, and confidence scoring — not one model doing everything. Do not assume a single tracking algorithm solves cross-camera continuity.

**Candidate baseline models to benchmark from (not mandates — replace if benchmarks say otherwise):**
- Detection: YOLOv8/v9 or RT-DETR
- Single-camera tracking: ByteTrack or BoT-SORT
- Re-identification embeddings: an OSNet- or TransReID-style person re-ID model; CLIP-style embeddings for generic object similarity
- Interaction/action recognition: start with heuristic rules (bounding-box proximity + hand-region overlap over N frames) before reaching for a dedicated action-recognition model — it's cheaper and easier to validate

Build a model abstraction layer (`Detector`, `Tracker`, `Embedder`, `ReIdentifier`, `InteractionDetector`) so any of these can be swapped after benchmarking.

**Starting shortlist sized for a 12GB VRAM / 32GB RAM development machine** (confirm actual VRAM via `nvidia-smi` before committing — RTX 5070 Ti ships with 16GB, RTX 5070 with 12GB):

| Task | Model | Approx. VRAM (FP16) | License |
|---|---|---|---|
| Detection | YOLO11m (Ultralytics) | ~1.5–2 GB | AGPL-3.0 — swap to RT-DETR (Apache-2.0) if AGPL conflicts with deployment plans |
| Single-camera tracking | ByteTrack | ~0 (algorithmic, no weights) | MIT |
| Person re-ID (Phase 4+) | OSNet (osnet_x1_0) | ~0.3–0.5 GB | MIT/BSD |
| Object appearance matching | DINOv2 ViT-S/14 | ~1 GB | Apache-2.0 |
| Interaction detection (MVP) | Rule-based heuristic, no model | 0 | — |
| NL parsing / reporting | Remote LLM API, not local | 0 local | — |

Estimated concurrent footprint: ~2–3GB for the Phase 1 single-camera pipeline, ~5GB once Phase 4 re-ID is added — both comfortably inside a 12GB budget with room for TensorRT FP16 engine overhead. Convert vision models to TensorRT/FP16; only drop to INT8 if it still clears the accuracy thresholds set in Section 21.

---

## 5. Event Detection

Detect meaningful events, not raw per-frame detections:

`OBJECT_FIRST_SEEN`, `OBJECT_LAST_SEEN`, `OBJECT_MOVED`, `PERSON_APPROACHES_OBJECT`, `PERSON_PICKS_UP_OBJECT`, `PERSON_CARRIES_OBJECT`, `OBJECT_PLACED_DOWN`, `OBJECT_TRANSFERRED`, `PERSON_EXITS_WITH_OBJECT`, `OBJECT_DISAPPEARS`.

Every event output must distinguish **observed** ("a person picked up an object matching the parcel's appearance") from **inferred** ("this is likely the same parcel based on visual similarity, confidence 0.72"). Never phrase output as an accusation (e.g., never "the person stole the parcel").

---

## 6. Confidence Scoring (must be well-defined, not illustrative)

Define an explicit, documented formula combining:
- Detection confidence (model output score)
- Re-identification similarity (embedding cosine similarity against the reference object/person)
- Temporal plausibility (does the elapsed time between cameras fall within the expected transition window from the camera topology graph, Section 12)

Map the combined score to `HIGH` / `MEDIUM` / `LOW` bands with documented thresholds. If cross-camera identity cannot be established above the minimum threshold, the system must explicitly say: "Tracking continuity could not be established" — never guess or hallucinate a continuation.

---

## 7. Cross-Camera Correlation & Camera Topology

Store a camera graph with directed edges and expected transition time ranges:

```
camera_A → camera_B, expected_transition_time = 5–20s
```

Use this to constrain cross-camera matching (implausible transition times lower the confidence score).

**Search strategy with fallback (important fix):** start with a narrow, cascading search — find the object in the initial camera, predict the most likely next camera from the topology graph, and search a small time window there. **If the object is not found in the predicted window, fall back to progressively widening the search** (larger time window, then sibling cameras, then all cameras) before concluding "tracking lost." Never let a failed narrow prediction silently become a false "object not found."

---

## 8. Investigation Engine

```
User Query → NL Parser → Investigation Planner → Camera/Time-Window Selection
→ Video Preprocessing → Detection → Single-Camera Tracking → Re-ID
→ Person Detection/Tracking → Interaction Detection → Cross-Camera Correlation
(with fallback search) → Temporal Reasoning → Event Extraction → Evidence Ranking
→ Investigation Timeline → Final Report (with human-review disclaimer)
```

---

## 9. LLM Layer

Use an LLM only for: parsing the user's request into structured fields, planning which cameras/time windows to search, reasoning over already-extracted structured events, generating the natural-language report, and answering follow-ups. The LLM never does frame-level detection, pixel tracking, or coordinate estimation, and never invents evidence not present in the structured event data it's given.

---

## 10. Evidence System

For every event, store: event ID, camera ID, timestamp (with calibrated offset applied), frame number, object ID, person ID, event type, confidence score + band, bounding boxes, source video reference, evidence frame path, optional short clip path, and the specific inputs that produced the confidence score (for auditability). The UI must let a user click any event and see the underlying frame/clip.

---

## 11. Uncertainty Handling

Never present a `MEDIUM`/`LOW` confidence inference as fact. Always show the confidence band and, on request, the contributing factors from Section 6. Do not fabricate or "smooth over" gaps in footage — an unexplained gap is reported as a gap.

---

## 12. Generalized Object Model

```python
InvestigationTarget(
    object_type="parcel",
    description="medium-sized brown delivery box",
    reference_image=None,  # optional, improves identification
    last_known_location="Apartment 304",
    last_known_time="14:32"
)
```

Supports parcel, phone, backpack, laptop, wallet, suitcase, or custom object types. When multiple visually similar objects may exist (e.g., several brown parcels), the system should surface the ambiguity to the user rather than silently picking one — show top-N candidate matches with similarity scores and let the user confirm.

---

## 13. Backend Architecture

```
backend/
├── api/
├── auth/                # NEW — user auth + investigation authorization
├── investigations/
├── cameras/
├── video/
├── vision/
│   ├── detection/
│   ├── tracking/
│   ├── embeddings/
│   ├── reidentification/
│   └── interactions/
├── reasoning/
├── evidence/
├── timeline/
├── models/
├── governance/           # NEW — retention jobs, audit logging, access control
├── database/
└── workers/
```

Async/background processing for CCTV analysis jobs. Status values: `QUEUED`, `PROCESSING`, `ANALYZING_CAMERA`, `CORRELATING`, `COMPLETED`, `FAILED`.

---

## 14. Database Schema (fixed)

**users** — id, name, role (owner/admin), auth credentials
**cameras** — id, name, location, video_source, timezone, clock_offset_ms, metadata
**investigations** — id, user_id (FK), user_query, target_object, start_time, end_time, status, created_at
**detections** — id, **investigation_id (FK)**, camera_id, timestamp, object_type, object_id, bounding_box, confidence
**tracks** — track_id, **investigation_id (FK)**, camera_id, start_time, end_time, embedding
**events** — event_id, investigation_id (FK), camera_id, timestamp, event_type, confidence, confidence_band, evidence_id
**evidence** — evidence_id, video_source, start_timestamp, end_timestamp, frame_path, clip_path
**audit_log** — id, user_id, investigation_id, action, resource_accessed, timestamp

Every detection/track row must be traceable back to the investigation that produced it, both for correctness and so an investigation's data can be fully deleted on request.

---

## 15. Search & Performance Optimization

Avoid processing every frame of every camera. Use the cascading + fallback search from Section 7. Batch frame processing, frame skipping, GPU inference, caching, and reuse of stored embeddings across a single investigation. Report actual measured performance (video duration, processing time, cameras analyzed, frames analyzed, objects detected, events found) — do not promise real-time performance until benchmarked.

---

## 16. UI

- **Investigation input**: free-text request box, plus an editable structured-field review step before the search starts (object, location, time, optional reference image)
- **Investigation status**: per-camera progress
- **Timeline**: chronological events with icon, timestamp, camera, and confidence band
- **Evidence viewer**: frame/clip playback with bounding boxes, confidence, and the contributing-factor breakdown from Section 6
- **Investigation map**: camera path if locations are available
- **Report view**: final report with a visible "AI-generated — confirm with human review before acting on this" notice

---

## 17. Final Report Format

```
INVESTIGATION RESULT
Object: Parcel
Last confirmed location: Building exit
Last confirmed timestamp: 14:43:03 (camera-calibrated)
Investigation path: Camera 1 → Camera 2 → Camera 3 → Camera 4
Confirmed observations: [...]
Probable events (with confidence bands): [...]
Uncertain / unresolved points: [...]
Overall confidence: HIGH / MEDIUM / LOW (numeric score optional, must be formula-derived)
Evidence: N CCTV segments (linked)
Note: This report is AI-generated from CCTV analysis and should be reviewed by a
human before being used as the basis for any accusation or formal action.
```

---

## 18. MVP (corrected scope)

**MVP v1 — single camera only:**

```
Video
 ↓
Auth check + audit log entry        ← not deferred; real footage of real people from day 1
 ↓
Object Detection
 ↓
Single-Camera Tracking
 ↓
Person/Object Interaction
 ↓
Evidence Extraction
 ↓
Timeline
 ↓
Report (with human-review notice)
```

1. Upload CCTV video, register one or more cameras with calibrated clock offsets.
2. Natural-language request → structured target object/location/time, editable by the user.
3. Detect the target object within the relevant camera and time window.
4. Track it within that single camera.
5. Detect a person approaching/picking up the object (interaction heuristic).
6. Produce a chronological single-camera timeline with evidence frames and confidence bands.
7. Final single-camera report with observed-vs-inferred separation and the human-review notice.
8. Auth gate (Section 2) and audit logging are part of MVP v1, not a later phase — the system is processing footage of real people from the first run.

**Explicitly out of MVP v1**: cross-camera correlation, camera topology graph, re-identification across cameras, live/RTSP streams. These are Phase 2+, and Phase 4 (cross-camera re-identification) specifically requires your explicit sign-off before work begins — see Section 19.

Note: numeric examples elsewhere in this document (e.g., "87% confidence," specific timestamps) are illustrative formatting only, never literal values to reproduce or hardcode.

---

## 19. Development Phases

1. Project skeleton, auth, database, camera management, video upload, clock calibration
2. Object detection + visualization
3. Single-camera tracking + interaction heuristics (MVP v1 complete here — stop and report status)
4. **CHECKPOINT: get explicit user approval before starting this phase.** Cross-camera re-identification is the most privacy-sensitive part of the system (Section 2) — do not enter it automatically just because Phase 3 passed its tests.
5. Cross-camera re-identification
6. Camera topology graph + cascading/fallback search
7. Investigation engine wiring the full pipeline together
8. LLM natural-language interface (request parsing + report generation)
9. Evidence timeline UI + final report generation
10. Governance layer hardening: retention jobs, deletion, full audit trail (basic auth/logging already exists from Phase 1)
11. Performance optimization
12. Live CCTV/RTSP support

---

## 20. Testing Strategy

Define ground truth before writing tests:
- Use an existing multi-person tracking/re-ID benchmark (e.g., MOT17/20-style data, a Market-1501/MSMT17-style re-ID set) for detector/tracker/re-ID accuracy baselines
- Supplement with your own filmed synthetic scenarios (stationary object, pickup, cross-camera handoff, person-to-person transfer, object placed down, occlusion, camera time-gap, multiple similar objects, deliberate tracking failure) for end-to-end pipeline tests
- Metrics: detection accuracy, tracking accuracy (MOTA/IDF1-style), cross-camera match accuracy, false positive/negative rates, event detection accuracy, processing time, GPU memory usage
- Add a governance test pass: confirm audit logs are written, retention deletion job works, and no identity-resolution step runs without explicit authorization

---

## 21. Agent Execution Rules

**Before touching any code:**
1. If a repository already exists, inspect its full structure — frontend, backend, database, Python/Node environments, dependencies, config files, and any existing AI/vision components. If no repository exists yet, skip straight to scaffolding a new one; don't invent a reuse analysis for code that isn't there.
2. Identify what existing functionality can be reused. Do not replace, delete, or rewrite working code without a clear technical reason.
3. Check the installed GPU/CUDA environment and determine what's realistically runnable on the available hardware.
4. **Set numeric acceptance thresholds before benchmarking models** — e.g., minimum detection mAP, minimum tracking IDF1, minimum re-ID rank-1 accuracy. "Select the simplest model that meets the target" is only enforceable once a target exists.
5. Write `ARCHITECTURE.md` (proposed system + integration with any existing project + the acceptance thresholds from step 4) and `IMPLEMENTATION_PLAN.md` (exact Phase 1 tasks).
6. Report before implementing: existing stack, existing structure, what's reused/added/changed, required dependencies, GPU/VRAM requirements, risks or blockers.

**Development loop, per component:**
```
IMPLEMENT → RUN → TEST → VERIFY → FIX → DOCUMENT
```
Never assume generated code works — actually execute the application and its tests. If a dependency, model, API, CUDA config, or external service fails, diagnose and fix the underlying problem rather than silently swapping in a mock.

**No fake AI, ever, in the real application:** no fake detections, hard-coded coordinates, fabricated CCTV events, placeholder confidence scores, or simulated tracking. Numeric examples elsewhere in this document are formatting illustrations only. If a feature isn't implemented yet, mark it clearly as unavailable rather than faking it.

**Model selection:** don't install every candidate mentioned in Section 4. Benchmark against accuracy, inference speed, VRAM/CPU usage, model size, license, and deployment ease. Select the simplest model clearing the thresholds set in step 4 above.

**Definition of done, per phase:** code runs successfully; tests pass; the feature works on real input data; errors are handled; results are inspectable in UI/API; no fake AI results anywhere; performance measured where applicable; docs updated; governance controls (auth check, audit log entry) verified working for that phase.

**Autonomy boundary:** continue automatically to the next task within a phase unless a genuine blocker needs user input — except at the Phase 3→4 transition (Section 19), which always requires explicit user approval before proceeding, regardless of how cleanly Phase 3 passed.

---

## 22. Deliverables for the first response

1. Architecture diagram/description
2. Technology stack
3. Directory structure
4. Database schema (as above, adjusted if needed)
5. Model shortlist with license notes
6. API design
7. UI wireframe
8. Confirmation of MVP v1 scope (Section 18) and phase plan
9. Then begin implementing Phase 1 — do not stop at the plan.
