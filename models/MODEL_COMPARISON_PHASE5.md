# Phase 5 Model Architecture Comparison: Appearance Embeddings & Re-ID

**Evaluation Hardware**: NVIDIA GeForce RTX 5070 Ti Laptop GPU (16 GB GDDR7, CUDA 12.8, PyTorch 2.12.0.dev)  
**Host OS**: Windows 11  
**Batch Size**: 30 crops ($256 \times 128$ normalized)  
**Date**: September 2, 2026  

---

## 1. Quantitative Benchmark Measurements

| Model Architecture | Embedding Dim | Per-Crop Latency (ms) | Peak GPU VRAM (MB) | Same Person (Lighting Variation) | Different Person Similarity | Person Separation ($\Delta$) | Bicycle Visual Twins | Bicycle vs Motorcycle |
|---|---|---|---|---|---|---|---|---|
| **ResNet-18 (Current Baseline)** | **512-d** | **1.297 ms** | **276.7 MB** | 0.9944 | 0.6612 | 0.3332 | 0.9933 | 0.9484 |
| **ResNet-50 (Deeper Candidate)** | **2048-d** | **1.596 ms** | **339.7 MB** | 0.9936 | 0.5497 | **0.4440** | 0.9867 | 0.9638 |

---

## 2. In-Depth Analysis

### 2.1 Person Re-Identification Discrimination
- **Inter-Person Separation**: ResNet-50 achieves higher separation between different persons ($\Delta = 0.4440$ vs $\Delta = 0.3332$) due to higher-capacity semantic feature representations in the deeper layers.
- **Cross-Lighting Invariance**: Both architectures demonstrate excellent robustness to illumination shifts ($>0.993$ cosine similarity under $\pm 10\%$ intensity variations).

### 2.2 Generic Object Appearance & Visual Twins
- **Visual Twins (Two Black Bicycles)**: Both models yield near-identical visual embeddings ($0.9933$ for ResNet-18 vs $0.9867$ for ResNet-50).
- **Core Engineering Finding**: *No visual appearance extractor in isolation can reliably distinguish factory-identical objects with identical finish and geometry.*
- **System Defense**: This strongly validates the Phase 4/5 architectural decision: **never rely on appearance cosine similarity alone**. Multi-signal candidate ranking ($0.50 \cdot S_{\text{app}} + 0.30 \cdot S_{\text{top}} + 0.20 \cdot S_{\text{temp}}$) enforces travel feasibility $[T_{\min}, T_{\max}]$ and causality, preventing misidentifications.

---

## 3. Decision & Architectural Recommendation

1. **Retain ResNet-18 as Default Edge Baseline**:
   - ResNet-18 delivers **1.297 ms/crop** latency (over 770 crops/sec) and minimal VRAM consumption (276.7 MB), ideal for concurrent multi-camera CCTV streams on modest edge nodes.
2. **Abstract Interface Preservation**:
   - Both models conform identically to `BaseFeatureExtractor` (`extract_features(crops)`, `compute_similarity(a, b)`).
   - Higher-capacity backbones (ResNet-50, OSNet, or DINOv2) can be plugged in seamlessly via configuration without touching downstream single-camera tracking or multi-camera fusion code.
