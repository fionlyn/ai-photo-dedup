"""CLIP embedding engine — semantic similarity detection."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import numpy as np
from PIL import Image

from ai_photo_dedup.engines.base import BaseEngine
from ai_photo_dedup.models import PhotoInfo

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class CLIPEngine(BaseEngine):
    """CLIP-based semantic similarity engine.

    Uses OpenAI CLIP (via open_clip) to generate image embeddings,
    then compares with cosine similarity. Catches semantically similar
    photos even with different crops, filters, or angles.
    """

    name = "clip"

    def __init__(
        self,
        model_name: str = "ViT-B-32",
        pretrained: str = "openai",
        device: str = "auto",
        batch_size: int = 32,
    ):
        self.model_name = model_name
        self.pretrained = pretrained
        self.batch_size = batch_size
        self._model = None
        self._preprocess = None
        self._tokenizer = None
        self._device = device

    def _ensure_model(self):
        """Lazy-load the CLIP model."""
        if self._model is not None:
            return

        import torch
        import open_clip

        if self._device == "auto":
            if torch.cuda.is_available():
                self._device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self._device = "mps"
            else:
                self._device = "cpu"

        logger.info(f"Loading CLIP model {self.model_name} on {self._device}...")
        model, _, preprocess = open_clip.create_model_and_transforms(
            self.model_name, pretrained=self.pretrained
        )
        model = model.to(self._device).eval()
        self._model = model
        self._preprocess = preprocess
        logger.info("CLIP model loaded.")

    def compute_fingerprint(self, photo: PhotoInfo) -> None:
        """Compute CLIP embedding for a single photo."""
        self._ensure_model()
        import torch

        try:
            img = Image.open(photo.path).convert("RGB")
            tensor = self._preprocess(img).unsqueeze(0).to(self._device)

            with torch.no_grad():
                embedding = self._model.encode_image(tensor)
                embedding = embedding / embedding.norm(dim=-1, keepdim=True)
                photo.embedding = embedding.cpu().numpy().flatten()
        except Exception as e:
            logger.warning(f"Failed to compute CLIP embedding for {photo.path}: {e}")
            photo.embedding = None

    def batch_fingerprint(self, photos: list[PhotoInfo]) -> None:
        """Compute CLIP embeddings in batches (GPU-optimized)."""
        self._ensure_model()
        import torch

        for i in range(0, len(photos), self.batch_size):
            batch = photos[i : i + self.batch_size]
            images = []
            valid_indices = []

            for j, photo in enumerate(batch):
                try:
                    img = Image.open(photo.path).convert("RGB")
                    tensor = self._preprocess(img)
                    images.append(tensor)
                    valid_indices.append(j)
                except Exception as e:
                    logger.warning(f"Failed to load {photo.path}: {e}")

            if not images:
                continue

            batch_tensor = torch.stack(images).to(self._device)

            with torch.no_grad():
                embeddings = self._model.encode_image(batch_tensor)
                embeddings = embeddings / embeddings.norm(dim=-1, keepdim=True)
                embeddings = embeddings.cpu().numpy()

            for idx, j in enumerate(valid_indices):
                batch[j].embedding = embeddings[idx].flatten()

    def similarity(self, a: PhotoInfo, b: PhotoInfo) -> float:
        """Compute cosine similarity between CLIP embeddings."""
        if a.embedding is None or b.embedding is None:
            return 0.0

        cos_sim = float(np.dot(a.embedding, b.embedding))
        # Clamp to [0, 1] — CLIP embeddings are normalized, but just in case
        return max(0.0, min(1.0, cos_sim))
