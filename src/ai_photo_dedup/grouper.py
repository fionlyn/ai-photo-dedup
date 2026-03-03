"""Grouping algorithm — clusters similar photos into duplicate groups."""

from __future__ import annotations

import logging
from collections import defaultdict

from ai_photo_dedup.engines.base import BaseEngine
from ai_photo_dedup.models import DuplicateGroup, PhotoInfo

logger = logging.getLogger(__name__)


class UnionFind:
    """Union-Find (Disjoint Set Union) for efficient grouping."""

    def __init__(self, n: int):
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]  # path compression
            x = self.parent[x]
        return x

    def union(self, x: int, y: int) -> None:
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return
        if self.rank[rx] < self.rank[ry]:
            rx, ry = ry, rx
        self.parent[ry] = rx
        if self.rank[rx] == self.rank[ry]:
            self.rank[rx] += 1


def group_duplicates(
    photos: list[PhotoInfo],
    engine: BaseEngine,
    threshold: float = 0.95,
    progress_callback=None,
) -> list[DuplicateGroup]:
    """Group similar photos using the given engine and threshold.

    Uses Union-Find for efficient transitive grouping:
    if A~B and B~C, then {A, B, C} form one group.

    Args:
        photos: List of photos with computed fingerprints.
        engine: Similarity engine to use.
        threshold: Minimum similarity to consider as duplicate (0.0-1.0).
        progress_callback: Optional callback(current, total) for progress.

    Returns:
        List of DuplicateGroup, each with 2+ similar photos.
    """
    n = len(photos)
    if n < 2:
        return []

    uf = UnionFind(n)
    total_comparisons = n * (n - 1) // 2
    completed = 0

    logger.info(f"Comparing {n} photos ({total_comparisons} pairs) with threshold={threshold}...")

    # For hash engine: we can use a hash-bucket pre-filter
    if engine.name == "hash":
        _group_by_hash_buckets(photos, engine, threshold, uf)
    else:
        # Brute-force pairwise comparison (with progress)
        for i in range(n):
            for j in range(i + 1, n):
                sim = engine.similarity(photos[i], photos[j])
                if sim >= threshold:
                    uf.union(i, j)
                    photos[j].similarity = max(photos[j].similarity, sim)

                completed += 1
                if progress_callback and completed % 1000 == 0:
                    progress_callback(completed, total_comparisons)

    # Collect groups
    groups_map: dict[int, list[int]] = defaultdict(list)
    for i in range(n):
        root = uf.find(i)
        groups_map[root].append(i)

    # Only keep groups with 2+ photos
    groups = []
    for indices in groups_map.values():
        if len(indices) >= 2:
            group_photos = [photos[i] for i in indices]
            groups.append(DuplicateGroup(photos=group_photos))

    logger.info(f"Found {len(groups)} duplicate groups ({sum(len(g) - 1 for g in groups)} duplicates).")
    return groups


def _group_by_hash_buckets(
    photos: list[PhotoInfo],
    engine: BaseEngine,
    threshold: float,
    uf: UnionFind,
) -> None:
    """Optimized grouping for hash engine using bucket pre-filtering.

    Photos with identical hashes are grouped immediately.
    Then only photos in the same or adjacent buckets are compared.
    """
    # Group by exact hash for instant matches
    hash_buckets: dict[str, list[int]] = defaultdict(list)
    for i, photo in enumerate(photos):
        if photo.hash_value:
            hash_buckets[photo.hash_value].append(i)

    # Exact matches
    for indices in hash_buckets.values():
        for i in range(1, len(indices)):
            uf.union(indices[0], indices[i])
            photos[indices[i]].similarity = 1.0

    # Near-matches: compare unique hashes
    unique_reps = []
    for hash_val, indices in hash_buckets.items():
        unique_reps.append(indices[0])

    n = len(unique_reps)
    for i in range(n):
        for j in range(i + 1, n):
            idx_a, idx_b = unique_reps[i], unique_reps[j]
            sim = engine.similarity(photos[idx_a], photos[idx_b])
            if sim >= threshold:
                uf.union(idx_a, idx_b)
                photos[idx_b].similarity = max(photos[idx_b].similarity, sim)
