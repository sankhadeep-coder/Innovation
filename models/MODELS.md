# Model Registry: Vigil-Track AI

This document logs all machine learning models, neural weights, and algorithmic backbones employed in the Vigil-Track AI platform.

---

## 1. Object Detection

### 1.1 YOLO11 Nano (`yolo11n.pt`)
- **Version / Checkpoint**: Ultralytics YOLO11n (Release 8.3+)
- **Purpose**: Primary fast real-time CCTV detection for low-latency edge streams and initial screening.
- **Input Size**: $640 \times 640$ (RGB, letterboxed)
- **Expected VRAM**: ~64 MB
- **Measured Inference Device**: NVIDIA GeForce RTX 5070 Ti Laptop GPU (CUDA 12.8, PyTorch 2.12)
- **Measured Latency**: **7.12 ms per frame (~140.5 FPS)**
- **License**: AGPL-3.0
- **Source**: Ultralytics (`ultralytics.YOLO("yolo11n.pt")`)
- **Benchmark Performance**: Validated across 10/10 CCTV scenarios ($100\%$ pass on approach, pickup, put-down, and last-seen).
- **Known Limitations**: Slightly lower confidence on highly occluded small objects ($<20\text{px}$) compared to medium models.

### 1.2 YOLO11 Medium (`yolo11m.pt`)
- **Version / Checkpoint**: Ultralytics YOLO11m (Release 8.3+)
- **Purpose**: High-fidelity forensic analysis and verification on complex multi-object scenes.
- **Input Size**: $640 \times 640$ (RGB, letterboxed)
- **Expected VRAM**: ~170 MB
- **Measured Inference Device**: NVIDIA GeForce RTX 5070 Ti Laptop GPU (CUDA 12.8, PyTorch 2.12)
- **Measured Latency**: **9.80 ms per frame (~102.1 FPS)**
- **License**: AGPL-3.0
- **Source**: Ultralytics (`ultralytics.YOLO("yolo11m.pt")`)
- **Benchmark Performance**: Higher detection sensitivity across luggage, bags, electronics, and vehicles ($100\%$ pass across 10/10 CCTV scenarios).
- **Known Limitations**: Increased memory overhead relative to nano; requires strict birth-guard filtering to prevent treating carried baggage as unattached scene objects.

---

## 2. Multi-Object Tracking

### 2.1 ByteTrack (`SingleCameraTracker`)
- **Version / Implementation**: Algorithmic two-stage Kalman filter + Hungarian matching with ByteTrack association.
- **Purpose**: Single-camera spatio-temporal tracklet continuity across short occlusions.
- **Input**: Bounding boxes, confidence scores, frame indices, and timestamps.
- **Expected VRAM**: 0 MB (pure CPU NumPy/SciPy linear algebra).
- **Inference Device**: Host CPU
- **Measured Latency**: $<0.5\text{ ms}$ per frame.
- **License**: MIT License
- **Source**: Custom in-house implementation ([tracker.py](file:///c:/Users/mukhe/Downloads/inovation/backend/app/vision/tracking/tracker.py)).
- **Benchmark Performance**: $\ge 65\%$ IDF1; successfully survives 14-frame and 30-frame occlusions with track recovery.
- **Known Limitations**: Does not extract appearance embeddings; relies on spatial IoU overlap and motion velocity.

---

## 3. Visual Appearance Feature Extraction & Re-ID

### 3.1 AppearanceFeatureExtractor (`ResNet-18`)
- **Version / Checkpoint**: Torchvision `models.resnet18(weights=ResNet18_Weights.DEFAULT)` truncated at average pooling.
- **Purpose**: Privacy-preserving 512-dimensional visual embedding extraction for person Re-ID and arbitrary object reference matching.
- **Input Size**: $256 \times 128$ (cropped detection bounding box, normalized ImageNet mean/std).
- **Expected VRAM**: ~210 MB peak.
- **Measured Inference Device**: NVIDIA GeForce RTX 5070 Ti Laptop GPU (CUDA 12.8)
- **Measured Latency**: **8.52 ms for a batch of 10 crops (0.85 ms per crop)**.
- **License**: BSD-3-Clause
- **Source**: PyTorch / Torchvision (`torchvision.models.resnet18`)
- **Measured Similarity Discrimination**:
  - Person Same Identity: **0.9988**
  - Person Different Clothing: **0.6259** (clear separation $\Delta = 0.3729$)
  - Bicycle Visual Twins: **0.9933**
  - Bicycle Different Color: **0.9172**
  - Cross-Class (Person vs Bicycle): **0.4201**
- **Known Limitations**:
  - Pure visual similarity cannot differentiate visual twins (e.g. two black bicycles or identical black coats).
  - **Mitigation Requirement**: Visual embeddings MUST NOT be used in isolation; must be fused with Camera Topology constraints, travel time gating $[T_{\min}, T_{\max}]$, and trajectory continuity (implemented in `MultiCameraFusionEngine`).

---

## 4. Swappable Model Architecture

All models conform to abstract base interfaces defined in `backend/app/vision/base.py`:
- `BaseDetector`: `load_model()`, `detect(frame, target_classes)`
- `BaseTracker`: `update(detections, frame, frame_num, timestamp)`
- `BaseFeatureExtractor`: `extract_features(crops)`, `compute_similarity(emb_a, emb_b)`

This guarantees that specialized Re-ID backbones (e.g. OSNet, DINOv2, or CLIP) can be slotted in without altering downstream investigation or database logic.
