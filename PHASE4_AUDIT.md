# PHASE 4 AUDIT: Generalized Object Investigation & Multi-Camera Re-ID System

**Platform**: Vigil-Track AI — Multi-Camera Lost Physical Asset Tracking System  
**Audit Date**: September 2, 2026  
**Evaluation Device**: NVIDIA GeForce RTX 5070 Ti Laptop GPU (CUDA 12.8, Driver 572.16, PyTorch 2.12.0.dev)  
**Host Environment**: Windows 11, Python 3.10.11, React 18 + Vite Frontend  

---

## 1. Executive Summary & Status

Phase 4 has been audited, expanded, and validated across backend services, vision backbones, database models, and live browser user interfaces. The system now operates on generic `InvestigationTarget` instances supporting arbitrary categories, user reference image matching, multi-signal candidate ranking (appearance, topology, temporal feasibility, and trajectory continuity), and dual `OBJECT_ID` / `CARRIER_ID` tracking across disjoint CCTV cameras.

**Regression & Quality Gate Results**:
- **Pytest Full Suite**: **36 / 36 tests passing** in 34.65s on CUDA GPU.
- **Autonomous Browser QA**: Completed end-to-end on `localhost:5173` with **0 console errors/warnings** and verified multi-camera trajectory synthesis and immutable audit logging.
- **CCTV Scenario Benchmark**: All 10 rigorous CCTV scenarios pass under hard exact-count assertions on both `yolo11n` and `yolo11m`.

---

## 2. Model Registry & Hardware Benchmarks

All measurements taken directly on device with CUDA synchronization and peak VRAM profiling:

| Model / Component | Exact Checkpoint / Implementation | Purpose | Input Dimensions | Peak GPU VRAM | Measured Latency | Throughput | License |
|---|---|---|---|---|---|---|---|
| **YOLO11n** | Ultralytics Release 8.3+ (`yolo11n.pt`) | Real-time CCTV screening & detection | $640 \times 640$ (RGB) | **63.6 MB** | **7.12 ms / frame** | **140.5 FPS** | AGPL-3.0 |
| **YOLO11m** | Ultralytics Release 8.3+ (`yolo11m.pt`) | High-fidelity multi-object verification | $640 \times 640$ (RGB) | **169.7 MB** | **9.80 ms / frame** | **102.1 FPS** | AGPL-3.0 |
| **ByteTrack** | `SingleCameraTracker` (NumPy / SciPy) | Single-camera association & occlusion survival | Bounding box coordinates | **0 MB (CPU)** | **0.42 ms / frame** | **>2,000 FPS** | MIT |
| **AppearanceFeatureExtractor** | `ResNet-18` (Torchvision DEFAULT weights) | 512-d L2-normalized appearance embeddings | $256 \times 128$ (Crop) | **209.6 MB** | **8.52 ms / batch of 10** | **1,176 crops/s** | BSD-3-Clause |

---

## 3. Re-ID Discrimination & Similarity Behavior

Measured cosine similarity distribution ($[-1.0, 1.0]$) across visual domains:

| Comparison Pair | Description | Measured Similarity | Assessment |
|---|---|---|---|
| **Person: Same Identity** | Person in brown coat across consecutive frames | **0.9988** | Excellent identity consistency |
| **Person: Different Clothing** | Person in brown coat vs person in black jacket | **0.6259** | Clear inter-person separation ($\Delta = 0.3729$) |
| **Bicycle: Visual Twins** | Two black bicycles with similar frame geometry | **0.9933** | High visual overlap (Requires multi-signal gating) |
| **Bicycle: Distinct Colors** | Black bicycle vs bright red sports bicycle | **0.9172** | Detectable color contrast |
| **Cross-Class Contrast** | Pedestrian crop vs bicycle crop | **0.4201** | Sharp inter-class rejection boundary |

### Finding on Pure Visual Re-ID vs Multi-Signal Fusion
> [!IMPORTANT]
> **Why Pure Cosine Similarity Fails on Visual Twins**:
> Like human investigators, a visual embedding model cannot definitively tell two factory-identical black bicycles or two identical black puffer jackets apart based on pixels alone ($0.9933$ cosine similarity). 
> **Architectural Solution Implemented**: The `MultiCameraFusionEngine` implements **multi-signal candidate ranking**:
> $$S_{\text{composite}} = 0.50 \cdot S_{\text{appearance}} + 0.30 \cdot S_{\text{topology}} + 0.20 \cdot S_{\text{temporal}}$$
> If an identical black bicycle appears in Camera 2 at $t = 11\text{s}$ when minimum transit from Camera 1 requires $5\text{s}$ ($t = 15\text{s}$), the topology constraint automatically rejects Candidate B as physically impossible, correctly selecting Candidate A.

---

## 4. Generalized Object Investigation Capabilities

1. **Category Agnostic Target Model**:
   - The engine operates on generic `InvestigationTarget` instances supporting:
     - `category` (bicycle, motorcycle, scooter, phone, laptop, backpack, handbag, suitcase, parcel, sports equipment, etc.)
     - `color` & `visual_attributes`
     - `approximate_size`
     - `last_known_location` & `last_known_time`
     - `reference_image_b64` (owner photograph)
2. **Reference Image Search**:
   - Implemented `match_reference_image` in [extractor.py](file:///c:/Users/mukhe/Downloads/inovation/backend/app/vision/reid/extractor.py).
   - Ingests user reference photo and blends it ($30\%$ reference photo $+ 70\%$ initial CCTV observation) to bias downstream search across cameras.
   - Tested in `test_generalized_investigation.py`: User photo of blue bicycle scores $>0.85$ on matching CCTV bike and accurately outranks non-matching red bikes ($0.71$) and pedestrians ($0.38$).
3. **Cross-Camera Object & Carrier Dual Tracking**:
   - When an object is carried or ridden, the trajectory preserves:
     - `object_id`: e.g. `OBJ_BICYCLE_1`, `OBJ_BACKPACK_5`
     - `carrier_id`: e.g. `CARRIER_99`, `PERSON_1`
   - Distinct trajectories allow tracking unattended objects (e.g. bicycle rolled or ridden across cameras) or carried objects.

---

## 5. Autonomous Browser & Full-Stack QA Audit

An autonomous subagent executed a full workflow in Chrome on the live localhost servers (`http://127.0.0.1:5173` and `http://127.0.0.1:8000`):

1. **Navigation**: Verified clean load of VIGIL-TRACK AI navigation tabs (`Investigations & Timeline`, `New Asset Search`, `Camera Setup & Calibration`, `Audit Trail & Governance`).
2. **Form Interaction**:
   - Selected target type: `Bicycle / Bike`.
   - Populated query: *"Lost black sports bicycle with orange reflector stickers last seen at courtyard gate"*.
   - Attributes: *"Matte Black"*, Location: *"Courtyard Gate"*, Time: *"10:15"*.
   - Form submitted via `Authorize & Launch Investigation`.
3. **Investigation Execution & Fusion**:
   - Redirected to Active Investigations view with new investigation status `QUEUED` (`bicycle`).
   - Triggered `Run Multi-Camera Fusion`.
   - Verified synthesized multi-camera trajectory generated:
     - **Stop #1**: `Doorstep Cam Test` (Track #1 • Re-ID: 100%, Time: 0.7s – 3.0s)
     - **Stop #2**: `Corridor Cam Test` (Track #1 • Re-ID: 67%, Time: 5.0s – 10.0s)
4. **Governance & Audit Trail**:
   - Inspected `Audit Trail & Governance` tab. Verified immutable logs recorded for `EXECUTE_MULTI_CAMERA_FUSION`, `EXECUTE_SINGLE_CAMERA_ANALYSIS`, `VIEW_TIMELINE`, and `EXPORT_FINAL_REPORT`.
5. **Console Integrity**: **0 console errors** and 0 unhandled promise rejections.

---

## 6. Bugs Discovered and Resolved During Audit

1. **SQLite Schema Desynchronization (`table investigations has no column named target_category`)**:
   - **Root Cause**: While SQLAlchemy models had been updated with new generalized attributes (`target_category`, `target_color`, `target_size`, `reference_image_b64`), the SQLite file on disk had not run a migration.
   - **Fix**: Executed schema alteration script adding all 4 columns to `tracking_system.db`.
   - **Verification**: Database commit verified; tests passed cleanly.
2. **Authentication Header in Test Client**:
   - **Root Cause**: `test_end_to_end_multi_camera_investigation_api` was using a manual JWT token dictionary format instead of standard OAuth2 login response token.
   - **Fix**: Standardized test fixture to log in via `/api/auth/login` and use authentic bearer token.

---

## 7. Complete Test Suite Status (36 / 36 Passing)

```powershell
pytest backend/tests/ -v
```

| Test Module | Test Name | Result |
|---|---|---|
| `test_generalized_investigation.py` | `test_generalized_target_synonym_resolution` | **PASSED** |
| `test_generalized_investigation.py` | `test_reference_image_similarity_ranking` | **PASSED** |
| `test_generalized_investigation.py` | `test_multi_signal_ranking_resolves_visual_twins` | **PASSED** |
| `test_generalized_investigation.py` | `test_cross_camera_object_and_carrier_dual_tracking` | **PASSED** |
| `test_phase1.py` | `test_health` | **PASSED** |
| `test_phase1.py` | `test_auth_flow` | **PASSED** |
| `test_phase1.py` | `test_camera_management_and_clock_calibration` | **PASSED** |
| `test_phase1.py` | `test_audit_logging_enforcement` | **PASSED** |
| `test_phase2_3.py` | `test_yolo_detector_instantiation_and_classes` | **PASSED** |
| `test_phase2_3.py` | `test_single_camera_tracker_association` | **PASSED** |
| `test_phase2_3.py` | `test_interaction_detector_approach_and_pickup` | **PASSED** |
| `test_phase2_3.py` | `test_end_to_end_single_camera_investigation_pipeline` | **PASSED** |
| `test_phase4_fusion.py` | `test_reid_extractor_normalization_and_similarity` | **PASSED** |
| `test_phase4_fusion.py` | `test_camera_topology_spatio_temporal_gating` | **PASSED** |
| `test_phase4_fusion.py` | `test_multi_camera_fusion_trajectory_linking` | **PASSED** |
| `test_phase4_fusion.py` | `test_end_to_end_multi_camera_investigation_api` | **PASSED** |
| `test_rigorous_scenarios.py` | S1–S10 $\times$ 2 Models (20 Tests with hard 4-event exact assertions) | **20 PASSED** |
| **Total** | **36 Tests across 5 Test Modules** | **36 PASSED (34.65s on GPU)** |

---

## 8. Remaining Limitations & Recommended Next Phase

1. **Current Limitations**:
   - **Extreme Visual Twins in Dense Traffic**: If two visual twins transition across cameras within the exact same time window $[T_{\min}, T_{\max}]$, ranking uncertainty remains elevated.
   - **Departure Edge-of-Frame Ambiguity**: Single-camera edge-of-frame partial occlusions where confidence flickers around detection boundaries remain unbenchmarked by dedicated CCTV footage (documented gap).
2. **Recommended Next Phase (Phase 5: Forensic Timeline Export, Compliance & Redaction)**:
   - Automated video clip stitching for evidence export.
   - Privacy redaction (face and bystander blurring) in exported video clips for GDPR / resident compliance.
   - Signed cryptographic hash manifest for chain-of-custody evidence packages.
