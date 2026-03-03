"""Base engine interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from ai_photo_dedup.models import PhotoInfo


class BaseEngine(ABC):
    """Abstract base class for similarity engines."""

    name: str = "base"

    @abstractmethod
    def compute_fingerprint(self, photo: PhotoInfo) -> None:
        """Compute the fingerprint (hash or embedding) for a photo.

        Mutates the PhotoInfo in-place (sets hash_value or embedding).
        """

    @abstractmethod
    def similarity(self, a: PhotoInfo, b: PhotoInfo) -> float:
        """Return similarity score between two photos (0.0 - 1.0)."""

    def batch_fingerprint(self, photos: list[PhotoInfo]) -> None:
        """Compute fingerprints for a batch (override for GPU batching)."""
        for photo in photos:
            self.compute_fingerprint(photo)
