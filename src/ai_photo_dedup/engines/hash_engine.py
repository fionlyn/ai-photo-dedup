"""Perceptual hash engine — fast duplicate detection."""

from __future__ import annotations

import imagehash
from PIL import Image

from ai_photo_dedup.engines.base import BaseEngine
from ai_photo_dedup.models import PhotoInfo


class HashEngine(BaseEngine):
    """Perceptual hashing engine using pHash + dHash.

    Fast and effective for exact and near-exact duplicates
    (resized, recompressed, slight crops).
    """

    name = "hash"

    def __init__(self, hash_size: int = 16, algorithms: list[str] | None = None):
        self.hash_size = hash_size
        self.algorithms = algorithms or ["phash", "dhash"]
        self._hash_funcs = {
            "phash": imagehash.phash,
            "dhash": imagehash.dhash,
            "ahash": imagehash.average_hash,
            "whash": imagehash.whash,
        }

    def compute_fingerprint(self, photo: PhotoInfo) -> None:
        """Compute perceptual hash for a photo."""
        try:
            img = Image.open(photo.path)
            hashes = []
            for algo in self.algorithms:
                func = self._hash_funcs.get(algo, imagehash.phash)
                h = func(img, hash_size=self.hash_size)
                hashes.append(str(h))
            photo.hash_value = "|".join(hashes)
        except Exception:
            photo.hash_value = ""

    def similarity(self, a: PhotoInfo, b: PhotoInfo) -> float:
        """Compare two photos using Hamming distance of their hashes."""
        if not a.hash_value or not b.hash_value:
            return 0.0

        a_hashes = a.hash_value.split("|")
        b_hashes = b.hash_value.split("|")

        if len(a_hashes) != len(b_hashes):
            return 0.0

        similarities = []
        for ah_str, bh_str, algo in zip(a_hashes, b_hashes, self.algorithms):
            func = self._hash_funcs.get(algo, imagehash.phash)
            ah = imagehash.hex_to_hash(ah_str)
            bh = imagehash.hex_to_hash(bh_str)
            max_bits = self.hash_size * self.hash_size
            distance = ah - bh  # Hamming distance
            sim = 1.0 - (distance / max_bits)
            similarities.append(sim)

        # Average similarity across all hash algorithms
        return sum(similarities) / len(similarities)
