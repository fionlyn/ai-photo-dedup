"""Hybrid engine — fast hash pre-filter + CLIP verification."""

from __future__ import annotations

import logging

from ai_photo_dedup.engines.base import BaseEngine
from ai_photo_dedup.engines.clip_engine import CLIPEngine
from ai_photo_dedup.engines.hash_engine import HashEngine
from ai_photo_dedup.models import PhotoInfo

logger = logging.getLogger(__name__)


class HybridEngine(BaseEngine):
    """Two-pass hybrid engine.

    1st pass: Perceptual hash (fast filter) — finds candidates
    2nd pass: CLIP embedding (accurate verification) — confirms duplicates

    This gives the speed of hashing with the accuracy of deep learning.
    """

    name = "hybrid"

    def __init__(
        self,
        hash_threshold: float = 0.85,
        clip_threshold: float = 0.90,
        hash_engine: HashEngine | None = None,
        clip_engine: CLIPEngine | None = None,
    ):
        self.hash_threshold = hash_threshold
        self.clip_threshold = clip_threshold
        self.hash_engine = hash_engine or HashEngine()
        self.clip_engine = clip_engine or CLIPEngine()

    def compute_fingerprint(self, photo: PhotoInfo) -> None:
        """Compute both hash and CLIP fingerprint."""
        self.hash_engine.compute_fingerprint(photo)
        # CLIP is lazy — only computed when needed for verification

    def batch_fingerprint(self, photos: list[PhotoInfo]) -> None:
        """Compute hash fingerprints for all, CLIP only when needed."""
        self.hash_engine.batch_fingerprint(photos)

    def similarity(self, a: PhotoInfo, b: PhotoInfo) -> float:
        """Two-pass similarity: hash pre-filter, then CLIP verification."""
        # Pass 1: Hash similarity (fast)
        hash_sim = self.hash_engine.similarity(a, b)

        if hash_sim < self.hash_threshold:
            return hash_sim  # Too different, skip expensive CLIP check

        # Pass 2: CLIP similarity (accurate)
        # Lazy-load CLIP embeddings only for candidates
        if a.embedding is None:
            self.clip_engine.compute_fingerprint(a)
        if b.embedding is None:
            self.clip_engine.compute_fingerprint(b)

        clip_sim = self.clip_engine.similarity(a, b)

        # Weighted combination: 30% hash + 70% CLIP
        combined = 0.3 * hash_sim + 0.7 * clip_sim
        return combined
