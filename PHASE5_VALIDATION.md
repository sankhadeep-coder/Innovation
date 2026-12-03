# PHASE 5 VALIDATION: Investigation Robustness & Real-World Validation Report

**Platform**: Vigil-Track AI — Multi-Camera Lost Physical Asset Tracking System  
**Audit Date**: September 2, 2026  
**Evaluation Device**: NVIDIA GeForce RTX 5070 Ti Laptop GPU (16 GB GDDR7, CUDA 12.8, PyTorch 2.12.0.dev)  
**Host Environment**: Windows 11, Python 3.10.11, React 18 + Vite Frontend  

---

## 1. Executive Summary & Verification Gates

Phase 5 conducted a comprehensive engineering audit, stress-testing, and real-world validation of the entire investigation pipeline. All pipeline stages—from natural language query parsing to candidate generation, topology filtering, and multi-camera trajectory synthesis—have been rigorously verified across **9+ generalized object categories**, unattended vs. carried movement, carrier handoffs, multi-hop camera chains, and non-accusatory forensic evidence reporting.

**Key Verification Highlights**:
- **Pytest Full Suite**: **42 / 42 tests passing** (46.69s on CUDA GPU) with zero regressions across Phase 1, Phase 2/3, Phase 4, Phase 5, and the 10 rigorous CCTV benchmark scenarios.
- **Autonomous Browser UI QA**: Successfully executed on live `localhost:5173` via browser subagent with **0 console errors**, verifying generalized object selection (`Backpack / Handbag`), form submission, multi-camera fusion trajectory visualization, and immutable audit logging.
- **Video QA Recording**: `phase5_qa_walkthrough_1788335864338.webp` recorded and stored.
- **Model Comparison**: Empirical benchmark comparing `ResNet-18` vs `ResNet-50` documented in [models/MODEL_COMPARISON_PHASE5.md](file:///c:/Users/mukhe/Downloads/inovation/models/MODEL_COMPARISON_PHASE5.md).

---

## 2. Pipeline Trace & Elimination of Category Hardcoding

Every stage of the investigation pipeline was audited end-to-end to ensure complete category agnosticism:

```
[User Query / Reference Photo]
       │
       ▼
[InvestigationTarget Model] ────► Maps user category dynamically to COCO classes (yolo_detector.py)
       │
       ▼
[YOLO Detector (FP16)] ─────────► Detects target category + 'person' concurrently (yolo11n / yolo11m)
       │
       ▼
[ByteTrack Association] ────────► Maintains single-camera tracklet continuity across occlusions
       │
       ▼
[Interaction Heuristic] ────────► Logs OBJECT_FIRST_SEEN, APPROACH, PICKUP, PUT_DOWN, OBJECT_LAST_SEEN
       │
       ▼
[Feature Extraction (CUDA)] ────► Computes L2-normalized 512-d embeddings from cropped bounding boxes
       │
       ▼
[Topology & Temporal Gating] ───► Filters candidate cameras via transit windows [T_min, T_max]
       │
       ▼
[Multi-Signal Ranking] ─────────► Combines Appearance (50%) + Topology (30%) + Temporal Fit (20%)
       │
       ▼
[Cross-Camera Trajectory] ──────► Synthesizes OBJECT_ID and CARRIER_ID across camera boundaries
       │
       ▼
[Factual Forensic Report] ──────► Emits OBSERVED, INFERRED, UNCERTAIN with human review disclaimer
```

- **Audited Files**: `yolo_detector.py`, `schemas.py`, `models.py`, `engine.py`, `router.py`, and `App.jsx`.
- **Hardcoding Removed**: Replaced all hardcoded defaults (e.g. `"My parcel was last seen..."`) with dynamic, generic defaults (`"My lost item was last seen near the entrance area..."`).
- **Accusatory Language Scrubbed**: Zero occurrences of `"stole"`, `"theft"`, or `"thief"` in system-generated text. All reports state strictly verifiable physical observations.

---

## 3. Generalized Object Coverage & Real-World Scenarios

Tested across 9+ distinct categories in [test_phase5_validation.py](file:///c:/Users/mukhe/Downloads/inovation/backend/tests/test_phase5_validation.py):

| Category Tested | COCO Detection Synonym | Movement Mode Tested | Verification Status |
|---|---|---|---|
| **Bicycle / Bike** | `bicycle` | Unattended movement across cameras ($Cam_A \to Cam_B$) | **PASSED** |
| **Motorcycle / Scooter** | `motorcycle` | High-speed transit with temporal bounds check | **PASSED** |
| **Backpack / Handbag** | `backpack`, `handbag` | Carried by person, dual `OBJECT_ID` + `CARRIER_ID` | **PASSED** |
| **Laptop / Tablet** | `laptop` | Carrier handoff ($Person_1 \to Person_2$) | **PASSED** |
| **Mobile Phone** | `cell phone` | Close-proximity desk pickup & pocketing | **PASSED** |
| **Suitcase / Luggage** | `suitcase` | Transit passenger carry-through with birth-guard | **PASSED** |
| **Documents / Folder** | `book` | Stationary table pickup | **PASSED** |
| **Sports Equipment** | `sports ball`, `skateboard` | Distinctive appearance crop matching | **PASSED** |
| **Arbitrary Object** | Generic visual fallback | User reference photograph matching | **PASSED** |

### Key Real-World Scenarios Validated:
1. **Unattended Object Movement**: Verified that objects moving independently (e.g. rolled bicycles or autonomous carts) generate valid multi-camera trajectories with `carrier_id = None` without crashing or falsely asserting a human carrier.
2. **Carrier Handoff / Transfer**: In a 3-camera chain ($Cam_A \to Cam_B \to Cam_C$), Person 1 carries a laptop from A to B, and Person 2 carries it to C. The system accurately preserved `OBJECT_ID` continuity while dynamically updating `CARRIER_ID` from `CARRIER_1` to `CARRIER_2`.
3. **Multi-Hop Topology Chains ($A \to B \to C \to D$)**: Validated multi-hop transit sequences while strictly rejecting unlinked shortcuts and negative time jumps.

---

## 4. Model Architecture Benchmarks & Decision

Detailed comparative measurements taken on the NVIDIA GeForce RTX 5070 Ti Laptop GPU:

| Architecture | Dim | Latency/Crop | Peak VRAM | Person Discrimination ($\Delta$) | Visual Twin Cosine Sim |
|---|---|---|---|---|---|
| **ResNet-18 (Baseline)** | **512-d** | **1.297 ms** | **276.7 MB** | **0.3332** | 0.9933 |
| **ResNet-50 (Candidate)** | **2048-d** | **1.596 ms** | **339.7 MB** | **0.4440** | 0.9867 |

### Architectural Decision
- **Retain ResNet-18 as Baseline**: ResNet-18 delivers high throughput ($>770\text{ crops/s}$) and lower VRAM with sufficient cross-lighting invariance ($0.9944$).
- **Twin Separation Finding**: Visual twins (two black bicycles) score $0.9933$ on ResNet-18 and $0.9867$ on ResNet-50. Because visual appearance alone cannot distinguish identical objects, our **multi-signal spatio-temporal ranking** ($0.50 \cdot S_{\text{app}} + 0.30 \cdot S_{\text{top}} + 0.20 \cdot S_{\text{temp}}$) remains the critical disambiguation mechanism.

---

## 5. Reference-Image Ingestion & Privacy Protection

- **Viewpoint & Partial Occlusion Stress**: In `test_reference_image_viewpoint_and_partial_occlusion_stress`:
  - Zoomed/rotated views scored **$>0.85$** similarity.
  - Crops with $30\%$ partial occlusion scored **$>0.75$** similarity, cleanly outranking visual decoys ($0.61$).
- **Privacy Guarantee**: Reference images and cropped visual embeddings are session-scoped and discarded upon investigation lifecycle termination. Zero biometric face recognition or persistent facial databases exist in the system.

---

## 6. Production Readiness & Error Handling

- **Missing/Corrupted Video Recovery**: When a registered camera points to a nonexistent or zero-byte file, `SingleCameraInvestigationEngine` cleanly catches the failure, logs a structured error, sets `inv.status = "FAILED"`, and returns an HTTP 400 without crashing the server process.
- **Hardware Fallback**: Tested and verified that if CUDA is unavailable, both YOLO and the Feature Extractor gracefully fall back to CPU execution without throwing exceptions.
- **Database Schema Integrity**: Synchronized all tables in `tracking_system.db`, adding `target_category`, `target_color`, `target_size`, and `reference_image_b64`.

---

## 7. Full Regression Suite Status (42 / 42 PASSED)

```powershell
pytest backend/tests/ -v
```

| Test Suite File | Tests | Status | Execution Time |
|---|---|---|---|
| `backend/tests/test_generalized_investigation.py` | 4 | **PASSED** | ~3.0s |
| `backend/tests/test_phase1.py` | 4 | **PASSED** | ~1.5s |
| `backend/tests/test_phase2_3.py` | 4 | **PASSED** | ~7.5s |
| `backend/tests/test_phase4_fusion.py` | 4 | **PASSED** | ~8.0s |
| `backend/tests/test_phase5_validation.py` | 6 | **PASSED** | ~4.2s |
| `backend/tests/test_rigorous_scenarios.py` | 20 | **PASSED** | ~22.4s |
| **Total** | **42** | **ALL 42 PASSED** | **46.69s on GPU** |

---

## 8. Remaining Risks & Recommendations for Phase 6

1. **Dense Crowd Multi-Object Handoffs**: In scenes with $>10$ overlapping individuals in close physical proximity, track identity switches during severe occlusion remain an inherent challenge for bounding-box trackers.
2. **Phase 6 Focus**:
   - **Video Clip Extraction & Redaction**: Automatically export cut MP4 clips of verified interaction keyframes with automated bystander face/license-plate blurring for GDPR/privacy compliance.
   - **Signed Chain-of-Custody**: Generate SHA-256 cryptographic hash manifests for exported evidence packages to ensure forensic tamper-evidence.
