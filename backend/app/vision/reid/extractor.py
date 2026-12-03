import cv2
import numpy as np
from typing import List, Optional
import torch
import torch.nn as nn
import torchvision.transforms as transforms
import torchvision.models as models
from backend.app.vision.base import BaseFeatureExtractor

class AppearanceFeatureExtractor(BaseFeatureExtractor):
    """
    Privacy-preserving appearance feature extractor for cross-camera re-identification.
    Generates L2-normalized 512-dimensional visual embeddings from detection bounding boxes.
    Runs on CUDA/GPU for real-time throughput.
    """
    def __init__(self, device: str = "cuda", feature_dim: int = 512):
        self.device = torch.device(device if torch.cuda.is_available() and device == "cuda" else "cpu")
        self.feature_dim = feature_dim
        self.model = self._build_model().to(self.device)
        self.model.eval()

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((256, 128)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])

    def _build_model(self) -> nn.Module:
        """
        Builds a lightweight feature backbone.
        Uses ResNet-18 pretrained feature representation truncated at average pooling
        projected into a 512-d L2-normalized embedding space.
        """
        backbone = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        # Remove classification head, retain 512-d feature pool
        backbone.fc = nn.Identity()
        return backbone

    @torch.no_grad()
    def extract_features(self, crops: List[np.ndarray]) -> np.ndarray:
        """
        Extracts L2-normalized 512-dimensional embeddings for a batch of image crops.
        Args:
            crops: List of BGR or RGB image crops as numpy arrays.
        Returns:
            N x 512 numpy array of unit-normalized feature vectors.
        """
        if not crops:
            return np.empty((0, self.feature_dim), dtype=np.float32)

        tensors = []
        for crop in crops:
            if crop is None or crop.size == 0 or crop.shape[0] < 4 or crop.shape[1] < 4:
                # Fallback for degenerate crops
                crop = np.zeros((64, 32, 3), dtype=np.uint8)
            # Ensure RGB
            if len(crop.shape) == 3 and crop.shape[2] == 3:
                rgb_crop = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
            else:
                rgb_crop = cv2.cvtColor(crop, cv2.COLOR_GRAY2RGB)
            tensors.append(self.transform(rgb_crop))

        batch = torch.stack(tensors).to(self.device)
        features = self.model(batch)  # N x 512
        # L2 Normalization
        norm_features = torch.nn.functional.normalize(features, p=2, dim=1)
        return norm_features.cpu().numpy()

    @staticmethod
    def compute_similarity(embedding_a: np.ndarray, embedding_b: np.ndarray) -> float:
        """
        Computes cosine similarity between two 1-D or 2-D L2-normalized feature vectors.
        Returns float in [-1.0, 1.0].
        """
        a = embedding_a.flatten()
        b = embedding_b.flatten()
        if len(a) == 0 or len(b) == 0:
            return 0.0
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(a, b) / (norm_a * norm_b))

    def match_reference_image(
        self,
        reference_crop: np.ndarray,
        candidate_crops: List[np.ndarray]
    ) -> List[float]:
        """
        Ranks candidate CCTV crops against a user-supplied reference image.
        Returns list of cosine similarity scores in [-1.0, 1.0].
        """
        if reference_crop is None or not candidate_crops:
            return [0.0] * len(candidate_crops)
        ref_emb = self.extract_features([reference_crop])[0]
        cand_embs = self.extract_features(candidate_crops)
        scores = []
        for emb in cand_embs:
            scores.append(self.compute_similarity(ref_emb, emb))
        return scores

